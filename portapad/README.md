# Portapad 1.1.0 — perennial Single Page PDF reader

Portapad 1.1.0 preserves the 1.0.0 perennial Single Page reader without application-behaviour changes. This release standardizes the portable/AppImage packaging contract for Suite Pythoine and corrects the Pad-family slogan to **Friendly. Fast. Focused.**

The extracted portable source keeps a minimal portable root with explicit Suite Pythoine component metadata:

```text
Portapad-1.1.0-source/
├── main.py
├── suite-pythoine-component.json
└── portapad/
```

## Reader scope

Portapad 1.1.0 provides:

- stable Qt PDF **Single Page** reading only;
- native embedded PDF **Contents** / bookmark hierarchy through `QPdfBookmarkModel`;
- a permanent **Contents** toolbar toggle that remains visible when **Menu Only** hides File / Navigate / View / Help toolbar buttons;
- draggable Contents sidebar with non-opaque (rubber-band / elastic) resize so the expensive PDF viewport is resized once on release;
- Previous / Next Page, direct page selector, Go To Page, Back / Forward navigation;
- Fit Width, Fit Page, Actual Size, custom percentage zoom, and Ctrl+mouse-wheel zoom;
- printing, properties, rename, duplicate, delete, external opening, containing-folder access, and multi-window support;
- Join PDFs with the hardened worker/lifecycle, verification, cancellation, permissions, and backend-selection work from the 0.1.1 experimental line;
- App Drag and Drop preferences: normal drop uses the saved Active/New Window choice, **Shift** temporarily inverts it, and **Ctrl** always opens Join PDFs (Ctrl takes precedence over Shift);
- hardened candidate-document loading so a failed new PDF does not destroy the current document;
- AppImage and Windows packaging QA and GUI startup smoke testing.

Portapad 1.1.0 intentionally does **not** provide:

- Continuous / MultiPage reading;
- Find / Search;
- touchscreen scrolling, kinetic scrolling, pinch zoom, native touch gestures, or Ctrl-drag panning;
- PDF editing, annotations, OCR, JavaScript execution, or an embedded browser.

Those richer-reader concerns are reserved for a future Portapad 2.x architecture rather than being layered back onto the 1.0 reader.

## Contents

**View → Contents** and the permanent **Contents** toolbar button show or hide the left bookmark pane. The pane exposes only outline/bookmark data embedded in the PDF; Portapad does not infer headings from page text. Clicking an entry navigates to the bookmark destination while preserving the user's active zoom semantics.

Contents visibility and width are persisted. The splitter uses non-opaque resizing so dragging the divider moves a guide first and commits the PDF viewport resize only when released.

## Navigation and zoom

- Previous Page: **Left Arrow**
- Next Page: **Right Arrow**
- Go To Page: **G**
- Back / Forward: **Alt+Left / Alt+Right**
- Zoom In / Out: **Ctrl+= / Ctrl+-**
- Actual Size: **Ctrl+0**
- Fit Width: **W**
- Fit Page: **P**
- Ctrl+mouse-wheel: bounded custom zoom

## Join PDFs

Use **File → Join PDFs…** or **Ctrl+J**. Portable source prefers a supported optional `pypdf` (`>=6.10,<7`) and can fall back to system `pdfunite`. AppImage and Windows packaging bundle/test pypdf.

Joining runs outside the GUI thread. The destination is installed atomically only after verification. Join limits are aligned with the reader: at most 10,000 pages and 512 MiB aggregate input/output policy. Cancellation terminates/reaps the backend safely.

Hold **Ctrl while dropping PDF files** anywhere on Portapad to open those files in the Join PDFs organiser. Hold **Shift** without Ctrl to temporarily use the opposite of the saved App Drag and Drop destination.

## Running from source

Core dependency:

```bash
python3 -m pip install -r portapad/requirements.txt
python3 main.py
```

Optional portable Join PDFs backend:

```bash
python3 -m pip install -r portapad/requirements-optional-pdf-join.txt
```

Useful checks:

```bash
./portapad/qa/run-qa.sh
python3 main.py --version
python3 main.py --portapad-smoke-test
python3 main.py --portapad-pdf-join-self-test
```

`--disable-pdf-join` hides/disables Join PDFs for that launch.

## Packaging

Linux AppImage builder:

```bash
./portapad/packaging/fedora/build-appimage.sh
```

Windows portable builder:

```powershell
./portapad/windows/build-windows-portable.ps1
```

Both packaging paths use the canonical PyInstaller spec and validate the resulting executable/application image. Official release builds should follow the hash/pinning requirements documented under `portapad/docs/`.

## License

Portapad is licensed under the GNU General Public License v3 or later.

Copyright © 2026 Bruno Machado.
