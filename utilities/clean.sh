#!/bin/sh
set -eu
exec python3 "$(dirname "$0")/clean_cache.py" "$@"
