#!/usr/bin/env bash
set -Eeuo pipefail
SCRIPT_DIR="$(CDPATH= cd -- "$(dirname -- "${BASH_SOURCE[0]}")" && pwd)"
export PYTHONDONTWRITEBYTECODE=1
python3 "$SCRIPT_DIR/release_check.py"
python3 "$SCRIPT_DIR/test_dialog_theme_117.py"

python3 "$SCRIPT_DIR/test_interface_119.py"

python3 "$SCRIPT_DIR/test_theme_120.py"

python3 "$SCRIPT_DIR/test_join_windows_121.py"

python3 "$SCRIPT_DIR/test_qtpdf_validation_122.py"

python3 "$SCRIPT_DIR/test_documentation_123.py"

python3 "$SCRIPT_DIR/test_entrypoint_127.py"
