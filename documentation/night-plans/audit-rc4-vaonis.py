"""Audit RC4 riproducibile, non installato su iOS. Nessun dispositivo o profilo utente."""
import argparse
from collections import Counter
from contextlib import redirect_stdout
from io import StringIO
import json
import math
from pathlib import Path
import sys
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[2]
ASSETS = ROOT.parent / "vaonis/resources/com.vaonis.barnard.apk/assets/catalog"
NIGHT = dict(location="milano", position="main", mount="altaz", date="2026-12-17",
             twilight="civil", frame=10, overhead=120, multi="1", dedup="1")


def signatures(path):
    rows = json.loads(path.read_text(encoding="utf-8"))
    by_id = {r["id"]: (r.get("ra"), r.get("de"), r.get("type")) for r in rows}
    if len(by_id) != len(rows):
        raise ValueError(f"ID duplicati: {path}")
    return by_id


def catalog_audit(assets, objects):
    base = signatures(ROOT / "catalogs/objects.json")
    native = signatures(assets / "objects.json")
    common = base.keys() & native.keys()
    print("Cataloghi: base, APK, ID comuni, anche AR/Dec/tipo uguali:",
          len(base), len(native), len(common), sum(base[i] == native[i] for i in common))
    # Diagnostica di copertura, NON risoluzione di identità.
    centers = Counter((round(ra % 360, 6), round(de, 6))
                      for ra, de, _ in native.values() if ra is not None and de is not None)
    matches = Counter(centers[round(math.degrees(o.ra) % 360, 6),
                              round(math.degrees(o.dec), 6)] for o in objects)
    print(f"Planner: {len(objects)}; centri unici {matches[1]}, assenti {matches[0]}, "
          f"ambigui {sum(n for k, n in matches.items() if k > 1)}")
    rules = json.loads((assets / "observation_rules.json").read_text(encoding="utf-8"))
    for name in ("NONE", "CLS", "DUAL"):
        query = dict(model="vespera1ed", filter=name, objectId="M42", objectType=native["M42"][2])
        params = {}
        for rule in rules:
            if all(rule.get(k) in (None, v) for k, v in query.items()):
                params.update((k, v) for k, v in rule.items() if v is not None)
        print("M42", name, {k: params.get(k) for k in ("gain", "exposure", "backgroundPolyorder")})


def schedule_audit(ios, export):
    for scope in (export.MINI, export.PASSENGER):
        with redirect_stdout(StringIO()):
            result = ios.calculate(dict(NIGHT, scope=scope))
        print(scope, result["timezone"], result.get("deep", "profilo standard"))
        limit = 600 if scope == export.MINI else 300
        for strategy, snapshot in result.snapshots.items():
            rows = export.review(snapshot)
            short = sum(r["seconds"] < limit for r in rows)
            losses = []
            for row in rows:
                # Ipotesi di una griglia al minuto, non un vincolo firmware.
                a = math.ceil(row["startUTC"] / 60)
                b = math.floor(row["endUTC"] / 60)
                if max(0, b - a) * 60 < limit <= row["seconds"]:
                    losses.append((row["name"], row["local"], row["seconds"], max(0, b-a)*60))
            print(f"{strategy:22} blocchi={len(rows):2} brevi={short} "
                  f"ID presenti={sum(bool(r['catalogId']) for r in rows)} "
                  f"altri brevi dopo arrotondamento={len(losses)}")
            for loss in losses:
                print(" ", loss)


def status_audit(files):
    plan = dict(type="PLAN", planName="Demo", planId="p", planVersion="v",
                state="WAITING_FOR_RETRY", targets=[])
    # Stessa cattura nelle due prove: non basta a dimostrare la programmazione.
    sample = Path(__file__).with_name("vaonis-m45-attesa.json")
    waiting = json.loads(sample.read_text(encoding="utf-8"))["result"]
    samples = {
        "M45 solo archivio": dict(waiting, otherCurrentOperations=[]),
        "M45 programma in attesa": waiting,
        "mancante": {}, "corrente": dict(otherCurrentOperations=[plan]),
        "testo": dict(otherCurrentOperations=json.dumps([plan])),
        "precedente": dict(previousOperations=dict(plan=dict(plan, state="FINISHED"))),
        "forma errata": dict(otherCurrentOperations="{}"), "altro modello": dict(model="vespera2"),
    }
    for name, changes in samples.items():
        status = {"model": "vespera1ed", **changes}
        with patch.object(files, "HTTPConnection") as http:
            response = http.return_value.getresponse.return_value.__enter__.return_value
            response.status = 200
            response.read.return_value = json.dumps(dict(success=True, result=status)).encode()
            try:
                message = files.passenger("10.0.0.1")["message"]
            except ValueError as exc:
                if name.startswith("M45"):
                    raise
                print(name, str(exc))
            else:
                if name.startswith("M45") and ("WAITING_UNTIL_START" in message) != bool(status["otherCurrentOperations"]):
                    raise AssertionError(f"{name}: stato M45 inatteso")
                print(name, message.replace("\n", " / "))
            http.return_value.request.assert_called_once_with("GET", "/v1/app/status")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--catalog", type=Path, help="Cartella assets/catalog di Singularity")
    args = parser.parse_args()
    sys.path.insert(0, str(ROOT))
    from config import session
    from mobile_app import ios_app, night_files
    from analysis import plan_export
    with patch.object(session, "read_store", side_effect=lambda: dict(version=1, revision=0, setups={})), \
            patch("socket.create_connection", side_effect=AssertionError("Rete disattivata")):
        schedule_audit(ios_app, plan_export)
        if args.catalog or ASSETS.is_dir():
            with redirect_stdout(StringIO()), session.selection(dict(NIGHT, scope=plan_export.PASSENGER), active=True):
                objects = ios_app.night_plan.get_objects_from_catalog()
            catalog_audit(args.catalog or ASSETS, objects)
        else:
            print("Confronto APK non eseguito: fornire --catalog.")
        status_audit(night_files)


if __name__ == "__main__":
    main()
