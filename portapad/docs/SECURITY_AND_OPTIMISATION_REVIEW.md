# Portapad 1.0.0 security, stability, and optimisation review

## Scope

This review describes the 1.0.0 perennial Single Page source: PDF loading, native Contents/bookmarks, page navigation/zoom, printing, Join PDFs, file operations, drag/drop routing, preferences, external launching, and Linux/Windows packaging.

## Reader simplification

1.0.0 deliberately removes the experimental Continuous/MultiPage stack and its document-layout reconstruction/resize coordination. It also removes QScroller, touch/pinch/native-gesture handling, kinetic scrolling, and Ctrl-drag panning. The runtime QPdfView is forced to SinglePage. This materially reduces event-order, relayout, and input-state complexity while preserving the stable desktop reader path.

Native Contents uses `QPdfBookmarkModel` as a model/view feature outside the PDF renderer. The sidebar splitter keeps non-opaque resizing to avoid repeated expensive viewport resizes while the divider is being dragged.

## Retained hardening

- New PDFs are loaded/validated in a candidate QPdfDocument and only replace the current document after readiness, page-count/dimension checks, and password handling succeed.
- Reader limits remain 512 MiB / 10,000 pages with bounded page dimensions.
- Join PDFs runs in a worker thread; terminal UI handling occurs after `QThread.finished` to avoid the earlier nested-event-loop/deleted-worker race.
- `pdfunite` does not use undrained stdout/stderr pipes and child processes are reaped on cancellation.
- Runtime pypdf must satisfy the declared supported range (`>=6.10,<7`).
- Join output is verified before atomic installation; new-file mode respects umask and replaced-file mode is preserved.
- Print-to-file uses a temporary destination plus atomic replacement and explicitly handles Current Page, ranges, and reverse page order.
- External host launches strip AppImage/Qt/Python bundle environment variables.
- Documentation lookup does not trust the current working directory.
- AppImage BUILD_ROOT is constrained to the project build area before destructive cleanup.
- Linux and Windows use the canonical PyInstaller spec; packaged builds include the real GUI smoke-test path.

## Architectural boundary

QPdfDocument still parses untrusted PDF data in-process through Qt PDF. File/page limits protect Portapad’s own resource policy but are not a sandbox for the native PDF parser. A future Portapad 2.x renderer may choose a separate/sandboxed rendering architecture; 1.0.0 does not claim that isolation.

## Reproducibility

Development builders can resolve Python dependencies from configured requirements. Formal releases should pin/hash toolchain and application dependencies and pin the external AppImage tooling checksum. Build metadata and Python locks remain useful evidence but are not substitutes for hash-locked inputs.
