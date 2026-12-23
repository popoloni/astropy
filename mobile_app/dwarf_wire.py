"""Small bounded protobuf / binary WebSocket transport for local DWARF schedules."""
import base64
import hashlib
import ipaddress
import secrets
import socket
import struct
import time
from contextlib import contextmanager

LIMIT = 2 ** 20


def local_address(value):
    ip = ipaddress.IPv4Address(str(value))
    if not any(ip in ipaddress.ip_network(net) for net in
               ('10.0.0.0/8', '172.16.0.0/12', '192.168.0.0/16')):
        raise ValueError('Enter the private IPv4 address of your telescope.')
    return str(ip)


def varint(n):
    if not 0 <= n < 2**64:
        raise ValueError('Invalid unsigned value')
    encoded = bytearray()
    while n >= 128:
        encoded.append((n & 127) | 128)
        n >>= 7
    return bytes(encoded) + bytes([n])


def pack(*pairs):
    out = bytearray()
    for tag, value in pairs:
        if isinstance(value, int):
            out += varint(tag << 3) + varint(value)
        else:
            data = value.encode() if isinstance(value, str) else value
            out += varint(tag << 3 | 2) + varint(len(data)) + data
    return bytes(out)


def fields(data):
    """Keep repeated fields; protobuf default scalars can be omitted."""
    pos = 0

    def number():
        nonlocal pos
        value = 0
        for shift in range(0, 70, 7):
            if pos >= len(data):
                break
            b = data[pos]
            pos += 1
            value |= (b & 127) << shift
            if b < 128 and value < 2**64:
                return value
        raise ValueError('Invalid protobuf integer')

    result = {}
    while pos < len(data):
        tag, kind = divmod(number(), 8)
        if not tag or kind not in (0, 1, 2, 5):
            raise ValueError('Invalid protobuf field')
        if not kind:
            value = number()
        else:
            size = number() if kind == 2 else (8 if kind == 1 else 4)
            if pos + size > len(data):
                raise ValueError('Truncated response')
            value = data[pos:pos+size]
            pos += size
        result.setdefault(tag, []).append(value)
    return result


def one(msg, tag, default=0):
    values = msg.get(tag, [default])
    if len(values) != 1 or not isinstance(values[0], type(default)):
        raise ValueError('Invalid response field')
    return values[0]


def check(msg, tag):
    code = one(msg, tag)
    if code:
        raise ValueError('Mini refused request: ' + str((code + 2**31) % 2**32 - 2**31))


class Link:
    def __init__(self, sock):
        self.socket = sock
        self.client = secrets.token_hex(16)
        self.deadline = time.monotonic() + 18

    def read(self, size):
        out = bytearray()
        while len(out) < size:
            remaining = self.deadline - time.monotonic()
            if remaining <= 0:
                raise TimeoutError()
            self.socket.settimeout(min(remaining, 4))
            chunk = self.socket.recv(size-len(out))
            if not chunk:
                raise ConnectionError()
            out += chunk
        return bytes(out)

    def handshake(self, host):
        key = base64.b64encode(secrets.token_bytes(16))
        self.socket.sendall((f'GET /?client_id={self.client} HTTP/1.1\r\nHost: {host}:9900\r\n'
                             'Upgrade: websocket\r\nConnection: Upgrade\r\nSec-WebSocket-Version: 13\r\n'
                             f'Sec-WebSocket-Key: {key.decode()}\r\n\r\n').encode())
        head = bytearray()
        while not head.endswith(b'\r\n\r\n'):
            if len(head) > 8192:
                raise ValueError('Excessive response headers')
            head += self.read(1)
        status, *lines = bytes(head).split(b'\r\n')
        headers = {k.lower(): v.strip() for k, v in
                   (line.split(b':', 1) for line in lines if b':' in line)}
        accept = hashlib.sha1(key + b'258EAFA5-E914-47DA-95CA-C5AB0DC85B11').digest()
        if (status.split()[1:2] != [b'101'] or headers.get(b'upgrade', b'').lower() != b'websocket'
                or headers.get(b'sec-websocket-accept') != base64.b64encode(accept)):
            raise ValueError('Not a WebSocket endpoint')

    def send(self, data, opcode=2):
        n = len(data)
        if n > LIMIT:
            raise ValueError('Packet too large')
        length = (bytes([128+n]) if n < 126 else struct.pack('!BH', 254, n)
                  if n <= 65535 else struct.pack('!BQ', 255, n))
        mask = secrets.token_bytes(4)
        self.socket.sendall(bytes([128+opcode]) + length + mask +
                            bytes(x ^ mask[i % 4] for i, x in enumerate(data)))

    def receive(self):
        message = bytearray()
        first = True
        while True:
            flags, length = self.read(2)
            op = flags & 15
            if flags & 112 or length >= 128 or op == 8:
                raise ConnectionError('Invalid or closed WebSocket')
            if length >= 126:
                length = int.from_bytes(self.read(2 if length == 126 else 8), 'big')
            if length + len(message) > LIMIT:
                raise ValueError('Response too large')
            if op in (9, 10) and length <= 125 and flags & 128:
                ping = self.read(length)
                if op == 9:
                    self.send(ping, 10)
                continue
            if op != (2 if first else 0):
                raise ValueError('Expected binary message')
            first = False
            message += self.read(length)
            if flags & 128:
                return fields(bytes(message))

    def request(self, cmd, payload=b''):
        module = 14 if cmd == 16405 else 13
        self.send(pack((1, 3), (2, 2), (3, 4), (4, module), (5, cmd), (6, 0),
                       (7, payload), (8, self.client)))
        while True:
            msg = self.receive()
            if one(msg, 5) != cmd or one(msg, 6) != 1:
                continue
            if one(msg, 3) != 4 or one(msg, 4) != module or one(msg, 1) != 3:
                raise ValueError('Unexpected instrument or protocol')
            return fields(one(msg, 7, b''))


@contextmanager
def connect(host, client):
    host = local_address(host)
    with socket.create_connection((host, 9900), timeout=4) as sock:
        link = Link(sock)
        link.client = client
        link.handshake(host)
        yield link
