#!/usr/bin/env python3
"""Portable and freezer-compatible public PortaPad entry point.

Keep this file beside the ``portapad`` package.  Application resources are
resolved relative to the package, never the working directory.
"""
from __future__ import annotations

import sys

from portapad.version import APP_NAME, APP_VERSION


def main() -> int:
    if "--version" in sys.argv[1:]:
        print(f"{APP_NAME} {APP_VERSION}")
        return 0

    # Explicit package import for generic freezer analysis.
    # Delaying Qt imports until here keeps --version dependency-free.
    from portapad.portapad import main as application_main

    return application_main()


if __name__ == "__main__":
    raise SystemExit(main())
