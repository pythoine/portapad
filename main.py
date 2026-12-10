#!/usr/bin/env python3
"""Portable Portapad source launcher.

Keep this file beside the ``portapad`` directory.  The application module,
assets, documentation, QA and packaging tools all live inside that directory.
The launcher resolves them from its own location rather than the shell's
current working directory.
"""
from __future__ import annotations

import runpy
import sys
from pathlib import Path


def main() -> None:
    root = Path(__file__).resolve().parent
    program_root = root / "portapad"
    entry_point = program_root / "portapad.py"

    if not entry_point.is_file():
        raise SystemExit(
            "PortaPad's program folder is incomplete: "
            f"{entry_point} was not found. Keep main.py beside the portapad folder."
        )

    sys.path.insert(0, str(program_root))
    runpy.run_path(str(entry_point), run_name="__main__")


if __name__ == "__main__":
    main()
