#!/usr/bin/env bash

set -e

APP_DIR="$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")" && pwd)"

cd "$APP_DIR"

exec python3 "$APP_DIR/BlueCore_Archon.py" "$@"
