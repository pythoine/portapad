# Portapad packaging

Portapad follows the Pad-family normalized packaging layout:

- `appimage/` — AppImage payload metadata, icon and themes (not a prebuilt AppDir)
- `fedora/` — non-privileged AppImage builder and tester
- `pyinstaller/` — PyInstaller specification and isolated build requirements

Generated scratch and output data belongs only under `portapad/build/` and
`portapad/dist/`. The builder does not install host desktop launchers and never
runs a system package manager or privilege-elevation command.

Build from the extracted source tree with:

```bash
cd portapad/packaging/fedora
./build-appimage.sh
```

The AppDir is assembled dynamically. In particular, `.DirIcon` is created only
inside generated build output and is not shipped as a source-tree symlink.

The portable root `suite-pythoine-component.json` is the authoritative Suite Pythoine package identity/version contract; the builder validates it against the application and AppImage metadata.

The Fedora builder also performs source-cache cleanup, redirected pre-freeze compileall, dependency checks, built-in desktop/AppStream validation, Portapad-specific Qt PDF/PrintSupport/WebEngine bundle checks, and isolated GUI plus version smoke tests of both AppDir and final AppImage in system/dark/light theme modes. Formal release mode requires a pinned `APPIMAGETOOL_SHA256`.
