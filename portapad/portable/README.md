# Portapad 1.1.0 portable source launchers

The preferred entry point is the outer `main.py`. It resolves
`portapad/portapad.py` from its own location, so the complete extracted folder
can be moved or renamed and launched from a different working directory.

Platform helpers are also available here:

- `run-portapad.sh`
- `run-portapad.ps1`
- `run-portapad.cmd`

Keep the outer `main.py` beside the complete `portapad/` directory.
