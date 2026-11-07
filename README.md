<p align="center">
  <a href="https://github.com/brunonlinespace/portapad">
    <img
      src="portapad/assets/icons/portapad.png"
      alt="Portapad"
      width="256"
    >
  </a>
</p>

# Portapad

**Friendly. Fast. Focused.**

Portapad is a lightweight, read-only desktop PDF reader for Linux and Windows. It focuses on straightforward Single Page reading, native PDF Contents/bookmarks, practical navigation and zoom controls, printing, file actions, and optional PDF joining without introducing PDF editing, annotations, OCR, JavaScript execution, or an embedded browser.

Current release: **1.1.2**

Repository: <https://github.com/brunonlinespace/portapad>

## What Portapad is

Portapad is designed for people who want a small desktop reader for ordinary PDF documents without the weight of a document editor or full PDF workstation.

PDF files remain authoritative on disk. Portapad opens them read-only through Qt PDF and provides focused reading and file-management workflows around them. The 1.x reader is deliberately **Single Page only**; Continuous / MultiPage reading, Find / Search, touchscreen navigation, kinetic scrolling, pinch zoom, native touch gestures, and Ctrl-drag panning are outside this release.

Portapad accepts regular `.pdf` files up to **512 MiB** and documents up to **10,000 pages**. Candidate documents are validated before replacing the currently open PDF so a failed open does not unnecessarily discard the active document.

## Highlights

- Focused **Single Page PDF reading** using Qt PDF.
- Native embedded PDF **Contents / bookmarks** through `QPdfBookmarkModel`.
- Permanent **Contents** toolbar toggle plus **View → Contents**.
- Non-opaque Contents splitter: dragging moves a guide first and resizes the PDF viewport once on release.
- **Previous / Next Page**, direct page selector, **Go To Page**, and navigation **Back / Forward**.
- **Actual Size**, **Fit Width**, **Fit Page**, editable percentage zoom, Zoom In / Out, and `Ctrl+mouse-wheel` zoom.
- Native **Status Bar** with file path, current page / total pages, and current zoom.
- **Print** through Qt's print system, including current-page and page-range handling.
- Read-only **Properties** plus Rename, Delete, Duplicate, Open Externally, and Open Containing Folder.
- Optional **Join PDFs** workflow with background processing, cancellation, validation, and atomic destination installation.
- Configurable **App Drag and Drop** for the active window or a new window.
- Momentary drag modifiers: **Shift** uses the opposite Active/New destination; **Ctrl** opens the dropped PDFs in Join PDFs.
- **New Window** and multi-file command-line / drop workflows.
- Native application menu or compact toolbar menu buttons through **Menu Only**.
- Toolbar placement at the **Top** or **Bottom**.
- Linux AppImage-only **Dark / Light** application styling.
- Bundled documentation, Keyboard Shortcuts dialog, GitHub link, issue link, and release QA.
- No PDF editing, annotations, forms editing, OCR, Search / Find, Continuous reading, JavaScript execution, or embedded browser.

## Interface

Portapad keeps its command structure compact:

**File · Navigate · View · Help**

The same command model is available through the native application menu and the toolbar menu buttons. **View → Menu Only** switches between those presentations without changing the commands themselves.

A permanent **Contents** toolbar button remains available even when Menu Only hides the File / Navigate / View / Help toolbar menu buttons.

### File

- **Close Document**
- **Open…**
- **Properties**
- **More Actions**
  - Open Externally
  - Rename…
  - Delete File
  - Duplicate File
  - Open Containing Folder
- **Join PDFs…**
- **Print…**
- **New Window**
- **Exit**

### Navigate

- **Back**
- **Forward**
- **Previous Page**
- **Next Page**
- **Go To Page…**

Back and Forward use Qt PDF's navigation history and remain separate from ordinary Previous / Next Page movement.

### View

- **Status Bar**
- **Contents**
- **Zoom In**
- **Zoom Out**
- **Actual Size**
- **Fit Width**
- **Fit Page**
- **Menu Only**
- **Layout**
  - Toolbar — Top
  - Toolbar — Bottom
- **App Drag and Drop**
  - Opens on Active Window
  - Opens on New Window
- **Dark Mode** — Linux AppImage only

### Help

- **Documentation**
- **Keyboard Shortcuts**
- **GitHub Repository**
- **Report an Issue**
- **About Portapad**

## Contents

**View → Contents** and the permanent **Contents** toolbar button show or hide the left Contents pane.

The pane displays the bookmark / outline hierarchy embedded in the PDF through Qt PDF's `QPdfBookmarkModel`. Portapad does not infer headings from page text and does not manufacture a table of contents for documents that do not contain one.

Clicking a Contents entry navigates to its PDF destination while retaining the reader's active zoom behavior.

Contents visibility and width are remembered. The splitter uses non-opaque resizing, so dragging the divider moves a guide and commits the expensive PDF viewport resize only when the divider is released.

## Navigation and zoom

Portapad's reader remains intentionally page-oriented.

The toolbar provides Previous / Next Page controls, a direct editable page selector, Zoom Out / In, an editable zoom selector, and the permanent Contents toggle.

Available zoom choices include:

- **Actual Size** — 100%;
- **Fit Width**;
- **Fit Page**;
- explicit percentage zoom;
- bounded `Ctrl+mouse-wheel` zoom.

The normal zoom range is **10% to 800%**.

The status bar displays the active file path on the left and the current page / total pages plus zoom percentage on the right.

## Join PDFs

Use **File → Join PDFs…** or `Ctrl+J`.

Join PDFs arranges selected source PDFs and writes a new destination PDF. Source PDFs are not modified.

Portable source prefers a supported optional **pypdf** backend (`>=6.10,<7`) when installed and can fall back to the host `pdfunite` command when available. Packaged AppImage and Windows builds include and test the pypdf path.

The join workflow:

- runs outside the GUI thread;
- supports cancellation;
- validates source PDFs before joining;
- verifies the completed output before installation;
- installs the destination atomically;
- keeps backend diagnostics bounded;
- safely terminates and reaps the external `pdfunite` process when that backend is used.

Current join limits are:

- up to **64 PDFs**;
- up to **10,000 pages** in total;
- up to **512 MiB** aggregate input;
- up to **512 MiB** joined output.

Encrypted / password-protected PDFs are not supported by Join PDFs.

Hold **Ctrl while dropping PDFs** onto Portapad to open the same Join PDFs organiser for that drop.

## File handling and safety

Portapad is a reader and does not modify PDF page content.

Normal PDF opening is limited to regular `.pdf` files up to **512 MiB**, at most **10,000 pages**, with an additional bound on unreasonable page dimensions.

A newly selected PDF is loaded and validated before Portapad replaces the current document. Invalid, unsupported, oversized, or cancelled candidate documents therefore leave the current PDF available.

File-management commands are explicit:

- **Rename…** avoids silently replacing an existing destination;
- **Duplicate File** creates a separate copy without overwriting an existing file;
- **Delete File** requires confirmation;
- **Open Externally** and **Open Containing Folder** hand the request to the host operating system.

Portapad also sanitizes its packaged Qt / Python environment before launching host applications so AppImage or frozen-runtime settings are not unnecessarily inherited by the external program.

## Drag and drop

**View → App Drag and Drop** provides two persistent ordinary behaviors:

- **Opens on Active Window**
- **Opens on New Window**

Dropped items still pass through Portapad's normal PDF and filesystem checks.

Modifier behavior is temporary and does not change the saved preference:

- **Shift** — use the opposite Active/New destination for that drop;
- **Ctrl** — open the PDFs in **Join PDFs**;
- **Ctrl+Shift** — Join PDFs, because Ctrl takes precedence.

When several PDFs are opened through the active-window behavior, the first uses the current window and additional accepted files can open in separate Portapad windows.

## Printing

**File → Print…** (`Ctrl+P`) uses Qt's native print dialog.

Portapad supports normal print ranges including Current Page and explicit page ranges, and honours reverse page order where selected by the printer configuration.

Print-to-file output is prepared through a destination-side temporary file and installed only after the print operation succeeds, reducing the chance of leaving a partial destination or replacing an existing output with an incomplete file.

## Appearance

Source-portable Linux and Windows builds follow the host Qt appearance.

The Linux AppImage additionally includes lightweight Breeze-inspired dark and light application styles. Use:

**View → Dark Mode**

- checked — dark AppImage theme;
- unchecked — light AppImage theme.

One-launch AppImage theme overrides are available:

```bash
./Portapad-1.1.2-x86_64.AppImage --appimage-theme=dark
./Portapad-1.1.2-x86_64.AppImage --appimage-theme=light
./Portapad-1.1.2-x86_64.AppImage --appimage-theme=system
```

## Useful keyboard shortcuts

| Shortcut | Action |
| --- | --- |
| `Ctrl+N` | Close Document |
| `Ctrl+O` | Open PDF |
| `Ctrl+J` | Join PDFs |
| `Ctrl+P` | Print |
| `Ctrl+Shift+N` | New Window |
| `Ctrl+Q` | Exit |
| `Alt+Return` | Properties |
| `Ctrl+E` | Open Externally |
| `Ctrl+R` | Rename |
| `Ctrl+Delete` | Delete File |
| `Ctrl+D` | Duplicate File |
| `Ctrl+F` | Open Containing Folder |
| `Left Arrow` | Previous Page |
| `Right Arrow` | Next Page |
| `G` | Go To Page |
| `Alt+Left` | Back |
| `Alt+Right` | Forward |
| `Ctrl+=` | Zoom In |
| `Ctrl+-` | Zoom Out |
| `Ctrl+0` | Actual Size |
| `P` | Fit Page |
| `W` | Fit Width |
| `Ctrl+mouse wheel` | Zoom |
| `F1` | Documentation |

The current shortcut inventory is also available from **Help → Keyboard Shortcuts**.

## Running from source

Portapad uses the common source-portable layout:

```text
README.md
main.py
suite-pythoine-component.json
portapad/
```

Core runtime requirement:

- Python 3
- PyQt6 `>=6.6,<7`

From the extracted source root:

```bash
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -r portapad/requirements.txt
python3 main.py
```

Optional portable Join PDFs backend:

```bash
python -m pip install -r portapad/requirements-optional-pdf-join.txt
```

Useful checks:

```bash
bash portapad/qa/run-qa.sh
python3 main.py --version
python3 main.py --portapad-smoke-test
python3 main.py --portapad-pdf-join-self-test
```

`--disable-pdf-join` hides Join PDFs for that launch.

## Building the Linux AppImage

The Fedora AppImage builder is:

```bash
bash portapad/packaging/fedora/build-appimage.sh
```

The current builder is validated for **Fedora 43 / 44** on native **x86_64** and **aarch64**. Cross-building is not supported.

The builder is intentionally non-privileged. It creates an isolated Python environment, runs Portapad QA, freezes the application with the canonical PyInstaller specification, assembles the AppDir, validates desktop/AppStream and bundled Qt components, runs GUI/version/PDF-join smoke tests, and records build provenance.

Formal release mode requires the configured appimagetool integrity pin documented by the builder.

## Building the Windows portable package

The Windows portable builder is:

```powershell
.\portapad\windows\build-windows-portable.ps1
```

It creates a self-contained **Portapad** folder under `portapad/dist/` using the same canonical PyInstaller specification as the Linux packaging path.

The build runs source QA, dependency checks, the PDF-join self-test, an off-screen GUI smoke test, and a version check before reporting the portable folder as complete.

## Configuration

Linux:

```text
~/.config/brunonlinespace/portapad/portapad.json
```

Windows:

```text
%APPDATA%\brunonlinespace\Portapad\portapad.json
```

Preferences include:

- Status Bar visibility;
- Menu Only / native menu presentation;
- toolbar Top / Bottom layout;
- App Drag and Drop destination;
- default zoom mode;
- Contents visibility and width;
- AppImage dark / light theme choice where available.

## Scope

Portapad 1.1.2 is a **read-only Single Page PDF reader**.

It intentionally does not provide:

- Continuous / MultiPage reading;
- Find / Search;
- PDF page-content editing;
- annotations or annotation editing;
- OCR;
- touchscreen / kinetic scrolling;
- pinch or native touch-gesture zoom;
- Ctrl-drag panning;
- JavaScript execution;
- embedded browser functionality.

That limited scope is intentional. Portapad 1.x is meant to remain a focused desktop reader for ordinary PDF documents.

## License

Portapad is licensed under the **GNU General Public License v3.0 or later**.

See `portapad/LICENSE` for the complete licence text.

## Links

- Portapad: <https://github.com/brunonlinespace/portapad>
- Issues: <https://github.com/brunonlinespace/portapad/issues>
- GitHub profile: <https://github.com/brunonlinespace/>

Copyright © 2026 Bruno Machado.
