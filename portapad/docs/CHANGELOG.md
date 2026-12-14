## 1.2.8 — Portable source manifest path corrective

- Corrected all authoritative source-manifest entries to canonical source-root-relative POSIX paths, without a leading `./`, after Factory 10X-05 rejected the 1.2.7 manifest's `./LICENSE` entry before building.
- Strengthened source QA to reject absolute, parent, dot-prefixed, empty-segment, Windows-style, and noncanonical manifest paths, while preserving full SHA-256 coverage.
- Updated only normal release versions in the protected root README, component/runtime identity, and the approved nine-page documentation PDF. No PDF reader, theme, assets, launcher logic, licensing, or packaging factory changes.
- Source checks do not constitute a successful Factory 10X AppImage build; that native packaging test remains pending.


## 1.2.7 — Universal entry-point and source-contract corrective

- Added a root `LICENSE` as a byte-identical copy of the existing `portapad/LICENSE`; original licence remains untouched.
- Replaced the root `runpy` launcher with a conventional package-import entry point; `--version` uses an import-safe identity module without Qt or other runtime dependencies.
- Made package-internal imports work from both the public launcher and supported direct internal execution; preserved reader and PDF-join behaviour.
- Aligned Qt's desktop-file name with the unchanged Suite component `desktop_id`, and preserved the executable bit on root `main.py`.
- Updated source QA, release manifests and the bundled documentation's release version without changing approved appearance assets or reader functionality.
- No AppImage factory, external packaging profile or application-owned themes changed. Native target verification remains outstanding.

## 1.2.6 — Minimal Python package initialiser (2026-12-12)

- Adds `portapad/__init__.py` as a minimal, import-free package marker. No launcher, imports, reader behaviour, themes, or packaging profiles change.
- Advances release metadata to 1.2.6, updates only version references in the locked public README and existing nine-page PDF documentation, and refreshes source QA and SHA-256 manifest.

## 1.2.5 — Public README and bundled PDF identity corrective (2026-12-10)

- Corrects the 1.2.4 public root README rebrand omission: updates the application name throughout public-facing prose, heading and logo alt text; updates both the introductory repository URL and the logo hyperlink to `github.com/pythoine/portapad`.
- Preserves the exact four-link order (PortaPad, Issues, Suite Pythoine, Publisher), original README structure and content, publisher attribution, and literal technical paths such as the existing Windows configuration directory.
- Regenerates and rebundles the nine-page A4 PDF documentation from the corrected 1.2.5 root README; validates document text and external hyperlinks. Help → Documentation / F1 still opens it through the existing separate-window PDF reader path.
- No PDF reader, Join PDFs, file-management, theme, artwork, packaging, application ID, desktop ID, or other behavioural changes.

## 1.2.4 — PortaPad identity and repository update (2026-12-10)

- Changes the public application display name to **PortaPad** and the repository/issue URLs to `github.com/pythoine/portapad`; preserves the original publisher `brunonlinespace`, component ID, desktop ID and logo.
- Updates the locked root README **only** for version references and its expressly approved Links section (PortaPad, Issues, Suite Pythoine, Publisher). All other root README wording and structure are retained.
- Updates the bundled nine-page PDF documentation to reflect those exact README changes while preserving its approved A4 presentation and the separate-window F1 workflow.
- Retains the existing PDF reading, zoom, navigation, joining, printing, themes, menus, shortcuts, file handling and external packaging policy unchanged.

## 1.2.3 — Bundled PDF Documentation in Portapad (2026-12-04)

- Bundles the user-approved A4 PDF documentation, produced from the locked public source-root README with its original print layout; only 1.2.3 version references and the approved Documentation description are updated.
- Help → Documentation / F1 now opens the bundled PDF in a separate Portapad window through the existing New Window / PDF validation path, keeping the current reader document untouched.
- Retains the public root README and separate internal README; no document-conversion runtime, external viewer, new PDF renderer or packaging workflow is added.
- Preserves Qt PDF reader, zoom, navigation, Join PDFs, printing, file operations and both modern/retro themes.

## 1.2.2 — Join PDFs QPdfDocument constructor correction (2026-12-03)

- Corrects the 1.2.1 Join PDFs regression: Qt PDF validation now constructs its independent verification document with the explicit required null-parent argument (`QPdfDocument(None)`), restoring Add PDFs and joined-output page-count validation with the affected PyQt6 binding.
- Retains the 1.2.1 deterministic Qt document destruction, Windows-only lock retries and verified-output recovery without changing the Linux atomic install path or any PDF reader/printing code.
- Adds regression coverage for the exact constructor-argument contract and cleanup, plus an optional real Qt Add PDFs integration test for hosts with PyQt6 QtPdf installed. The real Qt test must be run on Windows before live acceptance.
- Public root README receives version-number replacements only; no existing source files are removed.

## 1.2.1 — Windows Join PDFs installation compatibility (2026-12-03)

- Creates Qt page-count verification documents without dialog ownership and destroys each Qt PDF document synchronously before output installation, ensuring verification handles do not outlive the check.
- Retains the original atomic `os.replace()` installation. Only Windows sharing/lock violations (WinError 32/33) receive three short bounded retries; Linux remains a single immediate replacement attempt.
- Preserves the already verified temporary joined PDF for recovery when installation fails, and reports its location and intended destination instead of deleting the completed output.
- Retains PDF joining backends, page-count checks, source-file safeguards, printing, reading, themes, menus, shortcuts and source-portable packaging unchanged.
- Public root README receives version-number replacements only.

## 1.2.0 — Theme engine convergence (2026-12-02)

- Converges host palette/font refresh, guarded shell events, shutdown timer and placeholder contrast with Beespector 1.0.0.
- Rebuilds explicit-theme combo popup palettes on opening, preserves disabled foreground and popup ownership, and themes the Keyboard Shortcuts category selector while retaining editable zoom and Retro bevels.
- Separates the Raleigh stylesheet from Chicago95, documents intentionally shared original artwork, and removes unused Beespector-specific stylesheet rules.
- Retains the reader, toolbar geometry, PDF rendering, native choosers, legacy launch overrides, and internal README; updates only release numbers in the public README.

## 1.1.9 — Toolbar consistency, Retro dropdown and Properties (2026-12-02)

- Standardises all primary toolbar controls to a 32 px outer height in all four themes, without modifying the independent Contents Close button.
- Ports Beespector 0.2.3's original raised Retro zoom dropdown-button bevel painting and corresponding QSS edge corrections; retains editable zoom, popup selection and modern Qt rendering.
- Ports MaqaronyPad 1.2.10's two-group, read-only Properties layout with existing PDF metadata plus filesystem fields. F4 is unchanged.
- Corrects the About attribution so only the word `brunonlinespace` is linked, with parentheses unlinked.
- Rewires Help → Documentation / F1 to the source-root public README while retaining the internal README.
- Surgically updates only version references, public Documentation description and the existing PyQt6 dependency range in the locked root README; retains reader and file workflows.

## 1.1.8 — Menu ordering, shortcuts and About text separation (2026-12-02)

- File begins Open… → Close Document → Join PDFs… without intervening separators; Close Document is Ctrl+W, Rename F2, Properties F4, and Delete File has no shortcut.
- Navigate groups Previous/Next Page, then Back/Forward history, then Go To Page; View separates Fit Width/Fit Page from the preceding zoom commands.
- Restores “Retro appearance” as a separate single-line About statement beneath the GPL licence text; retains existing credits and attribution links.
- Updates only the agreed public README menu/shortcut lines and version references. Reader, navigation/zoom semantics, themes, packaging, printing, joining and remaining files are unchanged.

## 1.1.7 — Dialog theme consistency and About refinements (2026-12-02)

- Reproduces Beespector 0.2.2's window-owned dialog appearance propagation, show-time theme filter, standard-button icon contrast handling, and Retro Keyboard Shortcuts alternate-row palettes.
- Keeps Keyboard Shortcuts table alternation consistent under all four shell themes and light/dark host palettes.
- Adjusts only the agreed About attribution link and paragraph formatting.
- All reader, file operations, printing, PDF joining, menus, shortcuts, source-portable runtime, and externalised packaging remain unchanged.

## 1.1.6 — Keyboard Shortcuts and menu organisation (2026-12-02)

- Ported Beespector 0.2.1's modeless searchable two-column Keyboard Shortcuts dialog, its token-aware shortcut matching, and LinSpectacles Dark/Light dialog-specific QSS styling.
- Added C to toggle Contents within the PDF reader, and Ctrl+Shift+/ to open the shortcuts dialog.
- Reordered File → More Actions to match MaqaronyPad 1.2.10, retaining existing file-operation shortcuts.
- Reorganised the flat View menu; Toolbar now offers persistent Top/Bottom/Disabled choices, with native-menu restoration access when disabled; corrected the label to App Drag-and-Drop.
- Retained existing PDF reader, joining, printing, file handling, theme resources and externalised packaging, with only requested root README updates.

## 1.1.5 — Zoom popup selection and page-selector geometry (2026-12-02)

- Corrected the Chicago95/Raleigh zoom popup by painting each text-only option with one selection background, removing the nested native highlight without changing its choices or navigation behaviour.
- Normalised the height of zoom and page-navigation controls in LinSpectacles Dark/Light as well as Retro, and removed the nested QLineEdit frame/padding from the modern page selector.
- Preserved all reader, file, print, join and menu workflows, all source files and theme assets; the locked source-root README has version-only replacements.

## 1.1.4 — Retro interface, attribution and external packaging (2026-12-02)

- Added original Chicago95/Raleigh zoom, navigation and Contents-close icons to the Retro appearances, with retained credits and licences.
- Matched Retro zoom/page compound-control geometry and corrected opaque zoom-popup painting; LinSpectacles themes retain their prior appearance.
- Added Beespector-style theme attribution links to About; relabelled its Preferences path to Configuration and View → App Drag and Drop to App-Drag-and-Drop.
- Removed only the AppImage/PyInstaller and Windows packaging trees; source-portable launchers and runtime dependencies remain.
- Updated the locked root README surgically for version, theme/menu terminology and external packaging; reader/PDF functionality is unchanged.

## 1.1.3 — Application shell themes (2026-12-01)

- Ported Beespector 0.1.6's window-scoped LinSpectacles Dark/Light and Chicago95/Raleigh retro shell themes; View → App Theme chooses Dark/Light and toggles Retro independently.
- Theme selection persists independently from reader settings, propagates between open windows, and defers restyling while a Qt popup is active.
- Added original theme attributions/licences, and bundled resources in PyInstaller, AppImage and Windows portable packaging.
- Retained the existing reader, Single Page mode, page zoom controls, file operations, PDF joining, printing and safety checks; no PDF-page recolouring.
- Kept the public root README frozen except version references.

# Changelog

## 1.1.3 — Qt PDF dependency / AppImage packaging correction

- Constrains PyQt6 to `>=6.6,<6.12` in the portable runtime and Windows packaging requirements, avoiding the separately packaged Qt PDF modules introduced in PyQt6 6.12.
- Adds an early Fedora AppImage build preflight that imports `PyQt6.QtPdf` and `PyQt6.QtPdfWidgets` inside the isolated environment before PyInstaller starts.
- Extends source QA to check the dependency constraint and PDF preflight; regenerates the SHA-256 source manifest.
- Preserves the separate internal README, the version-locked public root README (version references updated only), and all existing source files.
- No PDF reader, printing, joining, navigation, appearance, file workflow, or shortcut behavior is changed.

## 1.1.1 — public root README / packaging-only release

- Adds the approved, version-locked public `README.md` at the source root.
- Retains the existing internal `portapad/README.md` and all existing source files.
- Updates source QA, the SHA-256 source manifest, and the Fedora AppImage input checks for the additional root file.
- Advances release metadata to 1.1.1 without changing reader behavior.

## 1.1.0 — AppImage/portable packaging normalization

- Preserves Portapad 1.0.0 reader behaviour unchanged.
- Adds authoritative root `suite-pythoine-component.json` metadata for Suite Pythoine portable/AppImage inspection.
- Standardizes PyInstaller build requirements at `packaging/pyinstaller/build-requirements.txt`.
- Keeps the hardened non-privileged Fedora AppImage builder, theme smoke matrix, PDF-join self-test, AppStream/Desktop validation, appimagetool pinning, final-AppImage verification, checksums and build provenance.
- Corrects the Pad-family slogan to **Friendly. Fast. Focused.**

## 1.0.0 — perennial Single Page + Contents release

- Crystallized Portapad as a desktop-oriented, read-only Single Page PDF reader.
- Purged all runtime Continuous/MultiPage reader code, `reader_mode` persistence, Continuous UI/actions/shortcut, document-anchor reconstruction, and exp6 window-resize coordination.
- Purged touchscreen/kinetic scrolling, pinch/native gesture zoom, and Ctrl-drag panning from the PDF viewer; ordinary wheel scrolling and Ctrl+mouse-wheel zoom remain.
- Promoted native PDF Contents/bookmarks to the perennial feature set.
- Replaced the old dynamic Continuous/Single toolbar control with a permanent checkable **Contents** show/hide button that remains visible under Menu Only.
- Retained the non-opaque Contents splitter so sidebar resizing uses a rubber-band guide and commits one PDF viewport resize on release.
- Retained Join PDFs worker/lifecycle hardening, candidate-document safety, page-indicator/Go To Page fixes, atomic printing, packaging hardening, and Ctrl/Shift App Drag and Drop routing.
- Search/Find remains intentionally absent. Richer Continuous/Search/touch functionality is deferred to a new Portapad 2.x reader architecture.

# Portapad changelog

## 0.1.1-exp6-r2 — maximize/restore anchor-fraction hotfix

- Keeps the protected Continuous/zoom engine unchanged.
- Fixes resize-only anchor semantics: pre-resize absolute viewport Y is converted through a preserved viewport-Y fraction after maximize/restore or splitter resize settles.
- Refreshes the last-known-good idle anchor synchronously on idle reader movement, with the existing 75 ms delayed confirmation retained.
- Keeps settle-only behavior: no live anchor restoration while Qt is rebuilding MultiPage geometry.

## 0.1.1-exp6-r1 — Elastic Resize settle-only hotfix

- Keeps the exp5/r3 `DropPdfView` Continuous engine and reader-mode/anchored-zoom region byte-for-byte unchanged.
- Removes exp6's throttled live anchor corrections after target testing showed document-dependent shaking and large page jumps during maximize/restore.
- Maintains a last-known-good idle document-space anchor so maximize/restore can start from the pre-transition reading location even when the first resize event arrives after native window-state geometry has begun changing.
- Window and Contents-splitter resize now perform no reader restoration while Qt is rebuilding MultiPage geometry. A 50 ms probe watches viewport size, zoom state, and both scrollbar ranges/values; three consecutive identical samples establish settle before one authoritative anchor restoration.
- A bounded 80-probe fallback guarantees repainting is restored even if a pathological PDF never presents perfectly stable geometry.
- Contents remains non-opaque while dragging and enters the same settle-only restore path after release. Search/Find remains absent.

## 0.1.1-exp6 — Elastic Resize experiment

- Branched from the working exp5 Contents experiment while keeping exp4-r3 frozen as the main/canonical baseline.
- Protected `DropPdfView` and reader-mode/anchored-zoom switching remain byte-for-byte unchanged from exp5/r3.
- Continuous window resizing now captures one document-space anchor for the entire resize gesture, throttles corrections from that original anchor, and performs one settled restore after resizing stops.
- PDF viewport painting is temporarily suppressed during an active Continuous window resize and restored at settle to reduce repeated image-heavy rendering work.
- Contents splitter resizing is now non-opaque: the handle uses a rubber-band guide during drag and commits one real PDF viewport resize on release, followed by restoration of the original reading anchor.
- Contents, Join PDFs, drag/drop routing, navigation, zoom semantics, and Search/Find absence are otherwise unchanged.

## 0.1.1-exp5 — native Contents experiment

- Branched from frozen `0.1.1-exp4-r3`; the working Continuous/Single anchor and zoom engine is unchanged.
- Added an opt-in left **Contents** sidebar backed by Qt PDF `QPdfBookmarkModel`.
- A single click navigates to the bookmark page/location using the existing navigator while preserving the current Portapad zoom semantics. Bookmark-provided zoom is intentionally ignored.
- Contents defaults off, has a close ×, remembers visibility and splitter width, and reports when a PDF has no embedded table of contents.
- No automatic current-section highlighting/following is included in this first experiment. Search/Find remains absent.

## 0.1.1-exp4-r2 — UI and regression hotfix

- Kept the exp4-r1 Continuous anchor/zoom engine unchanged. Replaced the View radio pair with one checkable **Continuous Mode** item; unchecked means Single Page.
- Moved **Status Bar** directly below Continuous Mode, then a separator before the remaining View options.
- Added a compact toolbar mode shortcut immediately after Help: **Continuous** activates Continuous mode and changes to **Single** while Continuous is active.
- Renamed **Behaviour** to **App Drag and Drop** and reduced it to **Opens on Active Window** / **Opens on New Window**. The old persisted drag-to-join option is retired.
- Added momentary **Ctrl+drag/drop** joining: holding Ctrl while dropping PDFs opens the existing Join PDFs organiser, retaining active-PDF-first ordering and duplicate suppression without changing the saved ordinary drop preference. Legacy saved `drop_open_mode=join_pdfs` now normalizes to Active Window.
- Fixed the Join PDFs success cleanup race reported on exp4-r1. Worker outcome signals now record state only; verification, atomic installation, progress cleanup, and success/error presentation run only after `QThread.finished`. The progress cancel connection is disconnected before the nested Qt validation loop and the worker is deleted only after terminal UI handling.
- Fixed **Go To Page** by navigating directly with `QPdfPageNavigator.jump()` instead of relying on a toolbar spinbox `valueChanged` side effect. Added a Navigate separator before Go To Page.
- Search/Find remains absent; application version stays `0.1.1-exp4`.

## 0.1.1-exp4-r1 — Continuous position-retention hotfix

- Fixed Single Page → Continuous Pages returning to page 1 by preserving a document-space anchor captured before Qt rebuilds the MultiPage layout.
- Fixed Continuous zoom changes losing or unpredictably changing pagination. Custom zoom, toolbar zoom, Ctrl+wheel, pinch, Fit Width, and Fit Page now preserve the page and vertical PDF point under the Continuous current-page anchor.
- The anchor is page + PDF-point location, not a raw scrollbar ratio and not Qt's post-relayout `currentPage()`. Portapad reconstructs native MultiPage vertical page geometry from public QPdfDocument/QPdfView state and restores the document point after relayout.
- Anchor restoration runs immediately and once on the next event-loop turn so late scrollbar-range settling cannot overwrite the retained position. The queued pass reuses the original pre-relayout anchor rather than sampling Qt's potentially reset state.
- Works around Qt PDF's MultiPage spacing-gap edge case: when Qt's 40%-height current-page line falls between pages and transiently reports page 0, Portapad resolves the nearest actual page and updates navigator/UI state without snapping the scrollbar or adding history.
- Removed exp4's deferred `_finish_reader_mode_switch`/corrective-jump strategy and the older scrollbar-ratio zoom-restoration remnants.
- The fresh `reader_mode` schema, Single Page default/fallback, Search/Find removal, and all exp3-r2 hardening remain unchanged.

## 0.1.1-exp4 — fresh Continuous Pages implementation

- Introduced Continuous Pages afresh on the exp3-r2 stabilized single-page/no-search baseline; no withdrawn Continuous code was copied back.
- Uses Qt PDF's native `QPdfView.PageMode.MultiPage` for the scrolling document and retains `SinglePage` as the default/fallback.
- Added a new `reader_mode` preference (`single` / `continuous`) and deliberately continues to ignore/remove legacy `page_mode` state from the withdrawn implementation.
- View now exposes an exclusive **Single Page** / **Continuous Pages** pair. `C`, scoped to the PDF view, toggles the two modes without becoming a global typing shortcut.
- Mode changes preserve the active zoom mode/factor and logical current page. Portapad trusts Qt's normal page retention and performs a deferred corrective jump only if relayout unexpectedly changes the current page, avoiding unnecessary navigation-history pollution.
- Existing page selector, Previous/Next Page, Go To Page, Back/Forward, ordinary scrolling, Ctrl+wheel zoom, Ctrl+drag panning, touchscreen scrolling, and pinch zoom all continue to use the same stabilized `QPdfView`/navigator path in both reader modes.
- Extended GUI smoke testing to switch Single Page → Continuous Pages → Single Page and assert the corresponding Qt page modes.
- Search/Find remains fully absent. Join PDFs and all exp3-r2 hardening remain unchanged.

## 0.1.1-exp3-r2 — stabilization hardening

- Moved PDF joining off the GUI thread with a dedicated `QThread` worker; cancellation now interrupts the worker instead of relying on GUI event pumping.
- Fixed the `pdfunite` pipe deadlock by removing undrained stdout/stderr pipes and guaranteed child-process reaping after terminate/kill.
- Aligned Join PDFs with the reader limits: 10,000 pages, 512 MiB aggregate input, and a 512 MiB joined-output ceiling.
- Enforced the declared optional pypdf range (`>=6.10,<7`) at runtime; unsupported installed versions no longer become the preferred backend.
- Joined-output temporary files now use ordinary `0666`+umask permissions; replacing an existing destination preserves its file mode.
- Opening a candidate PDF now validates it before replacing the current document, so invalid/oversized PDFs and cancelled password prompts leave the existing PDF open.
- Replaced Join/page-count `QApplication.processEvents()` loops with bounded Qt event loops; the hidden GUI smoke-test remains the only intentional `processEvents()` use.
- Printing now explicitly honours Current Page, page ranges, and reverse page order; Print-to-File uses destination-side temporary output and atomic replacement so failed jobs do not leave partial output or corrupt an existing file.
- Hardened host launching by removing Python bundle variables as well as Qt/AppImage/PyInstaller variables. Removed the current-working-directory README fallback and escaped file-path tooltips.
- AppImage builds now reject `BUILD_ROOT` values outside `portapad/build/`. Windows packaging now consumes the same PyInstaller spec as Linux and runs the real off-screen GUI smoke test.
- Corrected current About/AppStream/security documentation so Search/Find is not advertised in the exp3 no-search branch.

## 0.1.1-exp3-r1 — startup hotfix

- Restored `tint_icon()` and `portable_icon()` after the exp3 Search/Find purge accidentally deleted those unrelated toolbar icon helpers, causing startup to fail in `bind_portable_icon()`.
- Added release-QA guards so these helpers cannot be silently removed again.
- No other application behavior changed from exp3.

## 0.1.1-exp3 — Single Page / no Search stabilization

- Purged Search/Find completely from the experimental reader: no search bars, QPdfSearchModel, Find actions, Match Case, result navigation, result overlays, or search shortcuts.
- Removed search-specific split layouts; Layout now offers Toolbar — Top and Toolbar — Bottom. Existing split preferences migrate to the equivalent toolbar edge.
- Continuous Pages remains fully removed.
- Join PDFs, zoom/page navigation, branding, dependencies, and packaging policy are otherwise unchanged.

## 0.1.1-exp3 — single-page Find positioning experiment

- Retains the exp1 Single Page-only stabilization baseline; Continuous Pages remains fully purged.
- Restores/retains Enter in the active Find field as an explicit Find trigger alongside the magnifying-glass button.
- Native Qt search results now navigate with `QPdfPageNavigator.jump(QPdfLink)` as recommended for search-result rectangles, without forcing a non-zero zoom value.
- After page layout, the active result is vertically centred in the Single Page viewport when scrolling permits, including Fit Width.
- Portapad paints an additional translucent yellow/amber overlay over the active result so it is clearly distinct from Qt's other blue search-result highlights.
- Manual extracted-text fallback hits use the same centring and yellow active-result overlay when selection geometry is available.

## 0.1.1-exp1 — single-page stabilization experiment

- Withdrew Continuous Pages from the experimental stabilization line and force QPdfView to SinglePage mode only.
- Removed the Continuous Pages View action, C shortcut, `page_mode` preference persistence, and all runtime MultiPage/toggle paths.
- Existing stale `page_mode` preference values are ignored; normalized preference writes no longer preserve the key.
- Restored Enter-to-Find when a search field itself has focus; F remains the PDF-view shortcut for focusing Find.
- Join PDFs, toolbar structure, branding, dependencies, and packaging/backend policy are otherwise unchanged from 0.1.0-r5.

## 0.1.0-r5 — toolbar zoom simplification

- Removed the dedicated Fit Width and Fit Page push buttons from the main toolbar.
- Fit Width and Fit Page remain available in the zoom selector, View menu, and the existing W/P shortcuts.
- Retained the r4 toolbar grouping/order unchanged: Menus → Search → Zoom → Page inline, and Menus → stretch → Zoom → Page in split layouts.
- No PDF reader, Join PDFs, dependency, shortcut, icon, packaging-model, or source-tree layout changes.

## 0.1.0-r5 — toolbar control ordering hotfix

- Page navigation controls now remain the right-most toolbar group in every layout.
- Inline layouts are ordered Menus → Search → Zoom → Page.
- Split layouts keep the search bar separate and order the toolbar Menus → right-aligned Zoom → Page.
- No PDF reader, Join PDFs, shortcut, packaging-tree, icon, dependency, or backend changes.

## 0.1.0-r3 — keyboard shortcut map hotfix

- Previous Page is now Left Arrow; Next Page is Right Arrow.
- Go To Page is now G; Continuous Pages is C; Fit Page is P; Fit Width is W.
- Join PDFs is now Ctrl+J and Close Document is Ctrl+N.
- Find is now F only; Enter is no longer connected or documented as a Find shortcut.
- Open Externally is Ctrl+E; Rename is Ctrl+R; Duplicate File is Ctrl+D; Open Containing Folder is Ctrl+F.
- Unmodified single-letter shortcuts are scoped to the PDF view so they do not intercept ordinary typing in the search field.
- No PDF reader, Join PDFs backend, packaging-layout, icon, or dependency changes.

## 0.1.0-r2 — portable Join PDFs backend preference hotfix

- Portable source now prefers optional user-installed pypdf when Join PDFs is invoked; system pdfunite is used only as the dependency-free fallback.
- The Join PDFs organiser clearly labels pdfunite as a fallback and explains that large/complex jobs may take longer or differ in output compatibility, while recommending optional pypdf as the preferred backend.
- pypdf remains lazy and optional for portable source: core requirements stay PyQt6-only, and `--disable-pdf-join` still prevents backend probing and hides Join PDFs for that launch.
- AppImage and Windows continue to install, bundle, self-test, and use pypdf only; they do not switch to host pdfunite.
- Retains the r1 explicit-English Page Up/Page Down menu fix and pypdf malformed-annotation compatibility recovery.

## 0.1.0-r1 — Navigate shortcut and packaged Join PDFs hotfix

- Replaced QAction-native Page Up/Page Down shortcut rendering with explicit English `Page Up` / `Page Down` menu labels plus independent window shortcuts, preventing platform/locale key glyphs from appearing as unrelated CJK-looking characters.
- Hardened the bundled pypdf Join PDFs backend against malformed page annotations/action dictionaries. Portapad first preserves annotations; if pypdf cannot safely clone a source's annotations, it rebuilds the merge and omits annotations only from that source while preserving page content and order.
- Added a packaged pypdf regression self-test using a deliberately malformed Link annotation and retained exact output page-count verification.
- Portable source remains unchanged in policy: host `pdfunite` is preferred and pypdf stays optional. AppImage/Windows continue to bundle pypdf.
- No return of the abandoned Highlight/Annotate experiment.

## 0.1.0 — canonical PDF reader + optional Join PDFs

- Promoted the tested 0.0.3-exp6 PDF-joining branch to the canonical release line after verifying the 0.0.2-r2 mainline archive remained unchanged.
- Retained the PDF-only reader scope and deliberately excluded the abandoned highlighter/Annotate experiment.
- Retained optional hybrid Join PDFs: portable source prefers host `pdfunite`, then optional user-installed `pypdf`; AppImage and Windows bundle/test pypdf.
- Retained **Drag and drop to join PDFs…**, including active-PDF-first preloading and duplicate suppression.
- Retained `--disable-pdf-join` for users who do not want the optional feature exposed for a launch.
- Removed the small built-in up/down arrow buttons from the `Page X / Y` selector; the dedicated Previous/Next page controls remain beside it.
- Carried forward the 0.0.2-r2 Suite-derived AppImage hardening and release QA.

## 0.0.3-exp6 — drag-to-join includes active PDF

- Changed **Drag and drop to join PDFs…** so the currently active PDF is preloaded first, followed by the PDFs dropped onto Portapad in drop order.
- De-duplicates the active document if the same PDF is included in the drop.
- With no active PDF, drag-to-join continues to preload only the dropped PDFs.
- The combined active+dropped list remains subject to the existing Join PDFs safety limit.
- The exp4 hybrid pdfunite/pypdf backend and removal of the highlighter remain unchanged.

## 0.0.3-exp5 — drag and drop to Join PDFs

- Keeps the exp4 optional hybrid Join PDFs backend: portable prefers host `pdfunite` and falls back to optional pypdf; AppImage/Windows bundle pypdf.
- Adds a third View → Behaviour radio choice: **Drag and drop to join PDFs…**.
- Dropped PDFs open the existing Join PDFs organiser already populated in drop order; the currently open PDF is deliberately not auto-added.
- A single dropped PDF still opens the organiser so more PDFs can be added there; Join remains disabled until two PDFs are present.
- Mixed drops ignore non-PDF files and preserve the existing informational warning.
- `--disable-pdf-join` hides the third Behaviour choice and temporarily treats a persisted drag-to-join preference as normal open-on-active-window without overwriting the preference.
- No PDF merge-backend changes and no return of the removed highlighter/Annotate experiment.

## 0.0.3-exp4 — optional hybrid PDF joining, no highlighter

- Rebased the experiment on stable 0.0.2-r2 and removed the highlighter/Annotate experiment entirely.
- Keeps File → Join PDFs… with ordering, totals, safe temporary output, exact Qt PDF page-count verification, and optional open-after-join.
- Portable source prefers an existing host `pdfunite`; when absent it lazily uses pypdf only if the user installed the optional fallback.
- `requirements.txt` remains core-only; `requirements-optional-pdf-join.txt` documents the voluntary pypdf fallback.
- `--disable-pdf-join` hides the feature for a launch and skips backend resolution.
- AppImage and Windows builds deliberately install/bundle pypdf and run a functional merge self-test.

## 0.0.2-r2 — AppImage QA/provenance hardening

- Ported the latest generic Suite Pythoine AppImage build hygiene while preserving Portapad-specific PDF packaging checks.
- Added source Python cache cleanup before QA/build and at exit, plus `PYTHONDONTWRITEBYTECODE=1`.
- Added pre-freeze compileall with `PYTHONPYCACHEPREFIX` redirected into the build tree and `pip check`.
- Added hidden `--portapad-smoke-test` GUI startup probe and require it for both AppDir and final AppImage in system, dark, and light theme modes.
- Strengthened source-manifest, icon, desktop, AppStream, host, download, and release-mode validation.
- Changed generated AppDir `.DirIcon` to point at the PNG icon while retaining scalable and hicolor icon installation.
- Expanded build-info provenance with Fedora release, privilege policy, source-manifest, runtime requirements, PyInstaller spec, builder, appimagetool, and final-output hashes.
- No PDF reader feature or UI behavior changes.

## 0.0.2-r1 — official e-reader logo refresh

- Promoted the approved black e-reader logo as the new official Portapad identity.
- The screen now shows the Portapad name with supporting document/image placeholder content in dark pink and purple.
- Regenerated packaged PNG, SVG, ICO, hicolor, AppImage, About, title-bar, and desktop icon assets for testing in the release tree.

## 0.0.2 — stable PDF-only packaging refresh

- Promoted the corrected RC10 two-item portable source tree as the 0.0.2 stable baseline.
- Discontinued the separate EPUB experimental line from the canonical branch so Portapad again focuses exclusively on PDF reading.
- Adopted the approved refreshed closed black-notebook logo with larger dark-pink uppercase "PORTA" / "PAD" text and no glow or reflections.
- Updated bundled icon assets, AppImage assets, Windows icon, desktop/AppStream metadata, QA version checks, and packaging scripts to 0.0.2-r1.

## 0.0.1-rc10 — portable-tree/AppImage normalization

- Reorganized the complete source package to the Pad-family two-item outer root: `main.py` + `portapad/`.
- Moved canonical `portapad.py` to the program root and grouped QA/packaging as `qa/` and `packaging/{appimage,fedora,pyinstaller}/`.
- Replaced the shipped AppDir template with dynamic AppDir assembly, so `.DirIcon` is generated only in build output and cannot be corrupted by ZIP symlink extraction.
- Applied the latest Ricopad non-privileged builder, downloader nounset, QA-interpreter, final-AppImage smoke-test, and integrity lessons.
- Application PDF behavior remains RC10, including RC9 one-finger touch scrolling and RC10 pinch zoom.

## 0.0.1-rc10

- Added explicit two-finger pinch zoom on the PDF viewport using Qt pinch gestures
- Added native zoom-gesture handling for compositor/touchpad environments where Qt exposes it
- Anchored gesture zoom approximately beneath the touch midpoint and kept zoom bounded to 10%–800%
- Retained RC9 one-finger kinetic touch scrolling, mouse/touchpad scrolling, Ctrl+mouse-wheel zoom, Ctrl+left-drag panning, and Page Up/Page Down navigation
- Reconstituted RC10 as a complete release source tree rather than a three-file delta
- Adopted the two-item portable root: location-independent `main.py` plus the complete `portapad/` program directory
- Restored AppImage, Windows, portable, licence, requirements, QA, checksum, and release tooling from the complete RC8 baseline
- Moved all build scratch and distributable output beneath `portapad/`
- Added AppStream metadata and final finished-AppImage smoke testing while preserving Portapad's controlled appimagetool cache/override/hash checks
- Added `--version` for deterministic AppDir, AppImage, and Windows portable smoke tests

## 0.0.1-rc9

- Enabled touch events on the internal PDF viewport
- Added one-finger touchscreen scrolling/panning through `QScroller`, including kinetic movement
- Retained existing mouse-wheel scrolling, Ctrl+mouse-wheel zoom, Ctrl+left-drag panning, and keyboard page navigation

## 0.0.1-rc8

- Adopted the approved dark charcoal spiral-notebook icon with bold red PDF lettering
- Added a 1024-pixel PNG master, standard Linux hicolor PNG sizes, an embedded-image SVG compatibility asset, and a multi-resolution Windows ICO
- Updated source, portable, Windows, and AppImage icon discovery and packaging to use the new asset set
- Made Page Up and Page Down explicitly navigate to the previous and next PDF page while the document view has focus, avoiding Qt PDF view shortcut interception
- Retained menu-visible Page Up/Page Down shortcuts and documented them in the keyboard reference

## 0.0.1-rc7

- Added Ctrl+left-button drag panning directly over the PDF view
- Moved Continuous Pages to the top of View and added Ctrl+Shift+C
- Added the requested separator after Actual Size
- Moved Print after More Actions and ported robust painter cleanup, page fitting, page-range handling, bounded raster rendering, and empty failed-output cleanup
- Replaced locale-dependent StandardKey shortcuts with explicit Latin key sequences
- Rebuilt Keyboard Shortcuts as a modeless three-column Pytshpad-style dialog
- Placed Close Document before Open and Back/Forward before page-navigation actions
- Reworked search to be case-insensitive by default, optional Match Case, asynchronous-model safe, and equipped with a bounded extracted-text fallback
- Added Documentation (F1) and Report an Issue to Help
- Fixed About icon discovery in source, PyInstaller portable, and AppImage layouts
- Bundled README.md with Windows and AppImage frozen builds
- Added timer shutdown and dialog cleanup during window close

## 0.0.1-rc6

- Added Ctrl+mouse-wheel zoom with high-resolution wheel/touchpad delta accumulation
- Changed Layout and Behaviour to exclusive radio-choice submenus matching Pytshpad
- Reworked About to the Pytshpad alignment, Preferences line, and official Portapad GitHub link
- Added the Pytshpad-style More Actions submenu: Open Externally, Rename, Delete File, Duplicate File, and Open Containing Folder
- Corrected Previous/Next icons to horizontal back/forward orientation
- Applied the `Window name — Portapad` convention to application-owned windows and dialogs
- Made Inline Find icon-only and Split Find explicitly labelled
- Removed menu-button dropdown indicators while retaining whole-button menu activation
- Deferred and coalesced Qt PDF document/search signal handling to reduce re-entrant crash risk
- Reset failed documents before modal error dialogs and hardened password retry sequencing
- Added a private bounded runtime error log for uncaught Python callback exceptions
- Corrected high-DPI print scaling when the render raster is capped
- Bounded displayed metadata and limited a single launch/drop batch to 64 PDFs
- Added `tools/release_check.py` for reproducible source, metadata, and checksum validation
- Updated Fedora AppImage and Windows build metadata to produce 0.0.1-rc6 artifacts

## 0.0.1 r5

- Renamed the application and complete release tree from **Porta** to **Portapad**
- Renamed the source, executable, desktop files, icons, portable launchers, AppDir paths, Windows output, AppImage output, cache folder, documentation, and packaging metadata
- Added a multi-resolution `portapad.ico` and wired it into the Windows PyInstaller build so the executable carries the Portapad icon
- Moved preferences to `~/.config/brunonlinespace/portapad/portapad.json` on Linux and the equivalent Portapad folder on Windows
- Added a one-time, non-destructive import from the former Porta preferences when the new Portapad file does not yet exist
- Hardened preference parsing with a precise 64 KiB byte cap and recursion handling, always writes a complete preference schema, and uses restrictive permissions on POSIX systems
- Rejects relative `XDG_CONFIG_HOME` values rather than writing preferences relative to the process working directory
- Prevented PDF metadata and file paths from being interpreted as rich text in labels
- Forced all message boxes to plain-text rendering and sanitised invisible control characters in displayed filenames
- Preserved the host library path in `AppRun` and cleaned bundled Qt/library and PyInstaller variables before opening a PDF in a host desktop application
- Replaced separate file-existence/size checks with a guarded `stat()` inspection
- Made filesystem rename no-overwrite at the operation itself, closing the check/rename race that could otherwise replace a newly created destination on POSIX
- Added a 20,000-point page-dimension limit, a 1,024-character search-query limit, a best-effort 10,000-result search cap, and reduced maximum rasterised print dimensions from 6,000 to 4,096 pixels to bound memory use
- Fixed stale document title/path state after failed, cancelled, or rejected PDF loads
- Guarded document-properties size lookup when a file disappears after loading
- Avoided redundant preference writes when applying the saved zoom mode during startup and document loading
- Changed preference updates to merge only the modified key, preventing a stale secondary window from overwriting newer settings when it later changes or closes
- Removed stale imports and completed a new static source/build review

## 0.0.1 r4

- Fixed the false **No Matches** dialog caused by reading `QPdfSearchModel` before Qt had asynchronously populated its results
- The first result is now selected automatically when it arrives, so the counter changes directly to `1/<total>` rather than remaining at `0/<total>`
- Removed modal no-match popups from search navigation; a genuine empty search remains represented by the `0/0` counter
- Added `countChanged` handling on Qt 6.8 and later while retaining model-signal compatibility with earlier PyQt6 builds

## 0.0.1 r3

- Changed the Fedora AppImage builder from an AppDir-only preparer into a complete one-script AppImage build
- The script downloads and caches the official `appimagetool`, invokes it automatically, and creates `dist/Porta-0.0.1-<architecture>.AppImage`
- Added an AppImage SHA-256 file, build-environment report, and resolved Python dependency lock
- Added bundle checks for the Qt XCB plugin, Qt PDF libraries, Qt Print Support, and accidental Qt WebEngine inclusion
- Added an off-screen AppDir smoke test and support for running `appimagetool` without FUSE

## 0.0.1 r2

- Changed PDF text search so typing in the search box does not begin searching
- Search starts only when **Find** or **Enter** is used; F3 and Shift+F3 navigate only an already-run search
- Changing a completed query clears its old highlights and result counter without launching the replacement query

## 0.0.1 r1

- Fixed **New Window** crashing when an existing preferences file did not contain the optional AppImage-only theme setting
- Made preference loading backward-compatible with configuration files written by the first 0.0.1 test build
- Removed icons from every application menu action while retaining compact navigation and search-control icons in the toolbar

## 0.0.1

- Initial Nuxpad-derived Porta test build
- Replaced text editing with Qt PDF document/view widgets
- Added local-PDF validation, password handling, page navigation, zoom, fit modes, continuous/single-page display, text-layer search, printing, properties, rename, external opening, multi-file drag-and-drop, and command-line opening
- Retained Nuxpad-style layouts, menu presentation, status bar, multi-window registry, atomic preferences, portable icons, and AppImage themes
