# Portapad 1.1.2 test checklist

## Startup / identity

- `python3 main.py --version` → `Portapad 1.1.2`.
- Start with no document, a valid PDF, an invalid PDF, an oversized file, and a password-protected PDF.
- Failed candidate opens must leave the previously open PDF intact.

## Single Page reader

- Confirm View has no Continuous option and the toolbar has no Continuous/Single control.
- Navigate by Left/Right, page selector, G, Back/Forward.
- Resize, maximize and restore at 100%, custom zoom, Fit Width and Fit Page; logical page must remain selected.
- Test Ctrl+mouse-wheel zoom; ordinary wheel scrolling remains native.
- Confirm no touch/pinch/kinetic/Ctrl-drag gesture behavior is advertised or active.

## Contents

- Toggle Contents from View and the permanent Contents toolbar button; both surfaces stay synchronized.
- Toggle Menu Only; Contents toolbar button remains visible.
- Open PDFs with nested bookmarks and no bookmarks.
- Click nested entries; navigation works without changing zoom choice.
- Drag the Contents splitter; non-opaque rubber-band movement should avoid continuous PDF viewport resize.
- Close with ×, reopen, restart, and confirm visibility/width persistence.

## Join PDFs

- Ctrl+J, Ctrl+drop, Ctrl+Shift+drop.
- Reorder sources, cancel, join successfully, overwrite an existing destination, and test an invalid source.
- Confirm output verification/page count and no worker/progress lifecycle exceptions.

## App Drag and Drop

- Saved Active Window + normal drop → active; Shift → new.
- Saved New Window + normal drop → new; Shift → active.
- Ctrl always → Join PDFs and never rewrites the saved preference.

## Printing / file actions

- All Pages, Current Page, range, reverse order, Print to PDF, cancellation/failure.
- Properties, rename, duplicate, delete, external open, containing folder, new window.

## Packaging

- Run static QA from a clean source extraction.
- Run GUI smoke test on Linux and Windows package targets.
- Run PDF Join self-test where pypdf is bundled.
- Build AppImage only with a safe project-local BUILD_ROOT.
