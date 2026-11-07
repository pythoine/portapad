# Portapad 0.0.2-r2 packaging QA

This packaging-only refresh ports the current Suite Pythoine generic AppImage hygiene into Portapad without changing PDF-reader behavior.

## Required checks

1. Extract the source ZIP and confirm the outer root contains only `main.py` and `portapad/`.
2. Run `bash portapad/qa/run-qa.sh`; no source `__pycache__`, `.pyc`, or `.pyo` files may remain.
3. From `portapad/packaging/fedora/`, run `./build-appimage.sh` on Fedora 43 or 44 without sudo/root.
4. Confirm the builder runs source/static/security QA before creating the venv.
5. Confirm pre-freeze compileall redirects bytecode into `portapad/build/.../pycache`, not the portable source tree.
6. Confirm `pip check` succeeds in the isolated build venv.
7. Confirm AppDir contains XCB, Qt PDF and Qt PrintSupport; Qt WebEngine must be absent.
8. Confirm generated `.DirIcon` points to `portapad.png` and no `.DirIcon` exists in the source tree.
9. Confirm AppDir GUI smoke probes pass in system, dark, and light modes and emit `GUI smoke test passed.`.
10. Confirm AppDir `--version` probes pass in system, dark, and light modes.
11. Confirm the finished AppImage passes the same GUI and version probes in all three theme modes.
12. Confirm `Portapad-0.0.2-r2-<arch>.AppImage`, checksum, build-info, and Python lock are created under `portapad/dist/`.
13. Inspect build-info for Fedora release, non-privileged policy, source/manifest/requirements/spec/builder/appimagetool/output hashes, and smoke-test summary.
14. For formal release builds, confirm `PORTAPAD_RELEASE_BUILD=1` refuses to proceed without `APPIMAGETOOL_SHA256`.
15. Confirm source Python caches are removed again when the builder exits.
