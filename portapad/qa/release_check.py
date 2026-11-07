#!/usr/bin/env python3
from __future__ import annotations

import ast
import hashlib
import json
import re
import xml.etree.ElementTree as ET
from pathlib import Path

APP_NAME = "Portapad"
APP_ID = "portapad"
APP_VERSION = "1.1.2"
PROGRAM_ROOT = Path(__file__).resolve().parents[1]
PROJECT_ROOT = PROGRAM_ROOT.parent
MANIFEST = PROGRAM_ROOT / "SOURCE_MANIFEST.sha256"


def fail(message: str) -> None:
    raise SystemExit(f"release check failed: {message}")


def require_file(path: Path) -> None:
    if not path.is_file():
        fail(f"required file missing: {path.relative_to(PROJECT_ROOT)}")


def manifest_files() -> list[Path]:
    return sorted(
        path
        for path in PROJECT_ROOT.rglob("*")
        if path.is_file()
        and path != MANIFEST
        and ".git" not in path.parts
        and "build" not in path.parts
        and "dist" not in path.parts
        and "__pycache__" not in path.parts
        and path.suffix not in {".pyc", ".pyo"}
    )


def check_manifest() -> None:
    if not MANIFEST.is_file():
        fail("portapad/SOURCE_MANIFEST.sha256 is missing")
    expected: dict[str, str] = {}
    for raw in MANIFEST.read_text(encoding="utf-8").splitlines():
        if not raw.strip():
            continue
        try:
            digest, relative = raw.split("  ", 1)
        except ValueError:
            fail("malformed SOURCE_MANIFEST.sha256 entry")
        if not re.fullmatch(r"[0-9a-f]{64}", digest):
            fail(f"invalid manifest digest: {relative}")
        if relative in expected:
            fail(f"duplicate manifest entry: {relative}")
        expected[relative] = digest
    actual = manifest_files()
    names = {f"./{p.relative_to(PROJECT_ROOT).as_posix()}" for p in actual}
    if set(expected) != names:
        fail(
            "source manifest file list mismatch; "
            f"missing={sorted(names - set(expected))[:3]} extra={sorted(set(expected) - names)[:3]}"
        )
    for path in actual:
        rel = f"./{path.relative_to(PROJECT_ROOT).as_posix()}"
        digest = hashlib.sha256(path.read_bytes()).hexdigest()
        if expected.get(rel) != digest:
            fail(f"source manifest digest mismatch: {rel}")


def source_region(source: str, start: str, end: str) -> str:
    try:
        return source[source.index(start):source.index(end, source.index(start))]
    except ValueError as exc:
        fail(f"source region missing: {start} -> {end}: {exc}")


def main() -> int:
    root_entries = {p.name for p in PROJECT_ROOT.iterdir()}
    if root_entries != {"README.md", "main.py", "suite-pythoine-component.json", "portapad"}:
        fail(f"portable root must contain exactly README.md, main.py, suite-pythoine-component.json and portapad/; found {sorted(root_entries)}")

    symlinks = [p for p in PROJECT_ROOT.rglob("*") if p.is_symlink()]
    if symlinks:
        fail(f"source tree must not contain symlinks: {symlinks[0].relative_to(PROJECT_ROOT)}")

    generated = [
        p for p in PROJECT_ROOT.rglob("*")
        if "build" not in p.parts and "dist" not in p.parts
        and (p.name == "__pycache__" or p.suffix in {".pyc", ".pyo"})
    ]
    if generated:
        fail(f"generated Python cache remains: {generated[0].relative_to(PROJECT_ROOT)}")

    required = [
        PROJECT_ROOT / "main.py",
        PROJECT_ROOT / "README.md",
        PROJECT_ROOT / "suite-pythoine-component.json",
        PROGRAM_ROOT / "portapad.py",
        PROGRAM_ROOT / "pdf_join.py",
        PROGRAM_ROOT / "requirements.txt",
        PROGRAM_ROOT / "requirements-optional-pdf-join.txt",
        PROGRAM_ROOT / "LICENSE",
        PROGRAM_ROOT / "README.md",
        PROGRAM_ROOT / "docs/1.1.0_RELEASE_QA.md",
        PROGRAM_ROOT / "docs/SECURITY_AND_OPTIMISATION_REVIEW.md",
        PROGRAM_ROOT / "docs/TEST_CHECKLIST.md",
        PROGRAM_ROOT / "assets/icons/portapad.png",
        PROGRAM_ROOT / "assets/icons/portapad.svg",
        PROGRAM_ROOT / "assets/icons/portapad.ico",
        PROGRAM_ROOT / "qa/run-qa.sh",
        PROGRAM_ROOT / "packaging/appimage/AppRun",
        PROGRAM_ROOT / "packaging/appimage/portapad.desktop",
        PROGRAM_ROOT / "packaging/appimage/io.github.brunonlinespace.portapad.metainfo.xml",
        PROGRAM_ROOT / "packaging/fedora/build-appimage.sh",
        PROGRAM_ROOT / "packaging/fedora/test-appimage.sh",
        PROGRAM_ROOT / "packaging/pyinstaller/portapad.spec",
        PROGRAM_ROOT / "packaging/pyinstaller/build-requirements.txt",
        PROGRAM_ROOT / "windows/build-windows-portable.ps1",
    ]
    for path in required:
        require_file(path)

    for removed_doc in (
        PROGRAM_ROOT / "docs/EXP4_FRESH_CONTINUOUS_QA.md",
        PROGRAM_ROOT / "docs/EXP6_ELASTIC_RESIZE_QA.md",
        PROGRAM_ROOT / "docs/RC9_TOUCH_QA.md",
        PROGRAM_ROOT / "docs/RC10_TOUCH_QA.md",
    ):
        if removed_doc.exists():
            fail(f"withdrawn Continuous/touch QA document remains: {removed_doc.name}")

    for path in (
        PROJECT_ROOT / "main.py",
        PROGRAM_ROOT / "portapad.py",
        PROGRAM_ROOT / "pdf_join.py",
        PROGRAM_ROOT / "qa/release_check.py",
    ):
        try:
            ast.parse(path.read_text(encoding="utf-8"), filename=str(path))
        except SyntaxError as exc:
            fail(f"Python syntax error in {path.relative_to(PROJECT_ROOT)}: {exc}")

    main_source = (PROJECT_ROOT / "main.py").read_text(encoding="utf-8")
    for fragment in ('root / "portapad"', 'program_root / "portapad.py"', 'runpy.run_path'):
        if fragment not in main_source:
            fail(f"location-independent main.py missing: {fragment}")
    if "Path.cwd()" in main_source or "os.getcwd" in main_source:
        fail("main.py must not depend on current working directory")

    suite_manifest_path = PROJECT_ROOT / "suite-pythoine-component.json"
    try:
        suite_manifest = json.loads(suite_manifest_path.read_text(encoding="utf-8"))
    except (OSError, UnicodeDecodeError, json.JSONDecodeError) as exc:
        fail(f"invalid suite-pythoine-component.json: {exc}")
    expected_manifest = {
        "id": "portapad",
        "name": "Portapad",
        "component_kind": "reader",
        "extensions": [".pdf"],
        "portable_command": ["main.py"],
        "version": APP_VERSION,
        "publisher": "brunonlinespace",
        "desktop_id": "io.github.brunonlinespace.portapad",
        "tagline": "Friendly. Fast. Focused.",
        "publisher_id": "brunonlinespace",
        "capabilities": {"routing": True, "open": True, "create": False},
    }
    for key, value in expected_manifest.items():
        if suite_manifest.get(key) != value:
            fail(f"Suite component manifest mismatch for {key}: {suite_manifest.get(key)!r}")

    source = (PROGRAM_ROOT / "portapad.py").read_text(encoding="utf-8")
    for literal in (
        'APP_NAME = "Portapad"',
        'APP_ID = "portapad"',
        'APP_VERSION = "1.1.2"',
        '# Source revision: 1.1.2',
        'GITHUB_URL = "https://github.com/brunonlinespace/portapad"',
        '--portapad-smoke-test',
        'GUI smoke test passed.',
    ):
        if literal not in source:
            fail(f"1.1.2 identity/smoke fragment missing: {literal}")

    # Perennial reader invariant: runtime SinglePage only; all withdrawn
    # Continuous/anchor/elastic/touch machinery must be gone, not dormant.
    if source.count('self.pdf_view.setPageMode(QPdfView.PageMode.SinglePage)') < 2:
        fail("Single Page must be asserted both at viewer construction and document readiness")
    for withdrawn in (
        'QPdfView.PageMode.MultiPage',
        '"reader_mode"',
        'data.get("page_mode")',
        'self.page_mode',
        'Continuous Mode',
        'toggle_reader_mode',
        'set_reader_mode',
        'reader_mode_button',
        'continuous_mode_action',
        'capture_document_anchor',
        'restore_document_anchor',
        '_continuous_vertical_layout',
        '_continuous_page_at_document_y',
        '_repair_continuous_gap_page',
        '_elastic_resize',
        'setup_elastic_resize',
        'QScroller',
        'WA_AcceptTouchEvents',
        'WA_TouchPadAcceptSingleTouchEvents',
        'PinchGesture',
        'NativeGesture',
        '_touch_scroller',
        '_pinch_start_zoom',
        '_panning',
        'Ctrl+left-button drag',
    ):
        if withdrawn in source:
            fail(f"withdrawn Continuous/touch runtime fragment remains: {withdrawn}")

    # Find/Search remains intentionally absent from the 1.0 reader.
    for withdrawn_search in (
        'QPdfSearchModel', 'search_model', 'find_action', 'find_next_action',
        'find_previous_action', 'Match Case', 'Find Next', 'Find Previous',
    ):
        if withdrawn_search in source:
            fail(f"withdrawn Search/Find runtime fragment remains: {withdrawn_search}")

    drop_view = source_region(source, 'class DropPdfView', 'class ZoomSelector')
    for expected in (
        'owner.open_dropped_files(files, modifiers=event.modifiers())',
        'event.key() in (Qt.Key.Key_Left, Qt.Key.Key_Right)',
        'def wheelEvent(self, event):',
        'Qt.KeyboardModifier.ControlModifier',
    ):
        if expected not in drop_view:
            fail(f"desktop Single Page viewer feature missing: {expected}")

    # Contents is a first-class 1.0 feature and its toolbar button is permanent.
    for literal in (
        'from PyQt6.QtPdf import QPdfBookmarkModel, QPdfDocument',
        'self.contents_model = QPdfBookmarkModel(self)',
        'self.contents_model.setDocument(self.document)',
        'self.contents_tree.clicked.connect(self.navigate_to_contents_index)',
        'self.reader_splitter = QSplitter(Qt.Orientation.Horizontal, self)',
        'self.reader_splitter.setOpaqueResize(False)',
        'self.contents_action = QAction("Contents", self, checkable=True)',
        'self.contents_button = QToolButton(self.toolbar)',
        'self.contents_button.setText("Contents")',
        'self.contents_button.setCheckable(True)',
        'self.contents_button.toggled.connect(self.set_contents_visible)',
        'def update_contents_surfaces(self):',
        '"This PDF has no table of contents."',
        'navigator.jump(page, location, navigator.currentZoom())',
    ):
        if literal not in source:
            fail(f"1.0 Contents fragment missing: {literal}")
    if 'index.data(int(QPdfBookmarkModel.Role.Zoom))' in source:
        fail("Contents must not rewrite the reader zoom from bookmark-provided zoom")

    toolbar_region = source_region(source, 'self.menu_buttons = []', 'self.zoom_controls = QWidget(self.toolbar)')
    if toolbar_region.index('("Help", self.help_menu)') > toolbar_region.index('self.contents_button = QToolButton'):
        fail("Contents toolbar button must be created after the Help menu button group")
    arrange = source_region(source, '    def arrange_toolbar_controls(self):', '    def set_layout_mode(self, mode):')
    if arrange.index('self.menu_buttons_container') > arrange.index('self.contents_button'):
        fail("Contents toolbar button must sit immediately after the menu-button group")
    menu_style = source_region(source, '    def apply_menu_style(self):', '    def toggle_status_bar')
    if 'self.menu_buttons_container.setVisible(not self.use_app_menu)' not in menu_style:
        fail("Menu Only must hide only the menu-button container")
    if 'contents_button' in menu_style:
        fail("Menu Only must not hide the permanent Contents button")

    # Page/navigation regression fixes remain intact.
    ready = source_region(source, '    def on_document_ready(self):', '    def handle_document_error')
    for literal in (
        'page_count = self.document.pageCount()',
        'self.on_page_count_changed(page_count)',
        'self.on_current_page_changed(current_page)',
        'self.pdf_view.setPageMode(QPdfView.PageMode.SinglePage)',
    ):
        if literal not in ready:
            fail(f"page-ready invariant missing: {literal}")
    goto = source_region(source, '    def go_to_page(self):', '    def go_back(self):')
    if 'navigator.jump(page - 1, QPointF(), navigator.currentZoom())' not in goto:
        fail("Go To Page must navigate directly through QPdfPageNavigator.jump")
    if 'self.page_selector.setValue(page)' in goto:
        fail("Go To Page must not rely on page-selector valueChanged")

    # Join lifecycle and candidate-document hardening from exp3-r2/r2 remain.
    join_dialog = source_region(source, 'class JoinPdfsDialog', 'class DropPdfView')
    for literal in (
        'class PdfJoinWorker(QThread):',
        'self._join_outcome = None',
        'worker.finished.connect(self._join_finished)',
        'progress.canceled.disconnect(worker.requestInterruption)',
        'worker.deleteLater()',
    ):
        target = source if literal == 'class PdfJoinWorker(QThread):' else join_dialog
        if literal not in target:
            fail(f"Join lifecycle hardening missing: {literal}")
    if 'QApplication.processEvents()' in join_dialog or 'pump_events=' in join_dialog:
        fail("Join PDFs must not use processEvents pseudo-asynchrony")

    for literal in (
        'candidate = QPdfDocument(self)',
        'self.document = candidate',
        'def _wait_for_document_terminal(self, document, timeout_ms=10000):',
        'def print_page_sequence(self, printer):',
        'QPrinter.PrintRange.CurrentPage',
        'QPrinter.PageOrder.LastPageFirst',
        'create_atomic_output_temp(',
        'install_atomic_output(temporary_output, final_output)',
        '"PYTHONHOME", "PYTHONPATH", "PYTHONNOUSERSITE", "PYTHONUSERBASE",',
        'def tint_icon(icon, colour):',
        'def portable_icon(self, theme_name, fallback):',
    ):
        if literal not in source:
            fail(f"retained hardening fragment missing: {literal}")
    if 'Path.cwd() / "README.md"' in source:
        fail("documentation lookup must not trust the current working directory")

    # Ctrl > Shift > saved App Drag and Drop default.
    drop = source_region(source, '    def open_dropped_files', '    def closeEvent')
    for literal in (
        'control_pressed = bool(modifiers & Qt.KeyboardModifier.ControlModifier)',
        'shift_pressed = bool(modifiers & Qt.KeyboardModifier.ShiftModifier)',
        'if control_pressed:',
        'effective_mode = "join_pdfs"',
        'elif shift_pressed:',
        '"new_window" if self.drop_open_mode == "active_window" else "active_window"',
        'effective_mode = self.drop_open_mode',
    ):
        if literal not in drop:
            fail(f"drop modifier routing missing: {literal}")
    if drop.index('if control_pressed:') > drop.index('elif shift_pressed:'):
        fail("Ctrl must have precedence over Shift for dropped PDFs")

    # Packaging identity / safety.
    desktop = (PROGRAM_ROOT / 'packaging/appimage/portapad.desktop').read_text(encoding='utf-8')
    for literal in ('Name=Portapad', 'Exec=portapad %F', 'MimeType=application/pdf;', 'X-AppImage-Version=1.1.2'):
        if literal not in desktop:
            fail(f"desktop metadata missing: {literal}")
    metainfo_path = PROGRAM_ROOT / 'packaging/appimage/io.github.brunonlinespace.portapad.metainfo.xml'
    try:
        ET.parse(metainfo_path)
    except ET.ParseError as exc:
        fail(f"invalid AppStream XML: {exc}")
    metainfo = metainfo_path.read_text(encoding='utf-8')
    if '<release version="1.1.2" date="2026-11-07" />' not in metainfo:
        fail("AppStream 1.1.2 release missing")
    if '<release version="1.1.1" date="2026-11-07" />' not in metainfo:
        fail("AppStream 1.1.1 release history missing")
    if '<release version="1.1.0" date="2026-09-23" />' not in metainfo:
        fail("AppStream 1.1.0 history missing")
    if '<release version="1.0.0" date="2026-08-25" />' not in metainfo:
        fail("AppStream 1.0.0 history missing")
    if 'Continuous Pages' in metainfo:
        fail("AppStream still advertises withdrawn Continuous Pages")

    builder = (PROGRAM_ROOT / 'packaging/fedora/build-appimage.sh').read_text(encoding='utf-8')
    for literal in (
        'APP_VERSION="1.1.2"',
        'Unsafe BUILD_ROOT outside',
        'rm -rf "$BUILD_ROOT"',
        'PYINSTALLER_SPEC="${PROGRAM_ROOT}/packaging/pyinstaller/portapad.spec"',
        'BUILD_REQUIREMENTS="${PROGRAM_ROOT}/packaging/pyinstaller/build-requirements.txt"',
        'COMPONENT_MANIFEST="${PROJECT_ROOT}/suite-pythoine-component.json"',
        'PUBLIC_README="${PROJECT_ROOT}/README.md"',
        '"$SOURCE_ENTRY" "$PUBLIC_README" "$COMPONENT_MANIFEST"',
    ):
        if literal not in builder:
            fail(f"AppImage builder invariant missing: {literal}")
    if builder.index('Unsafe BUILD_ROOT outside') > builder.index('rm -rf "$BUILD_ROOT"'):
        fail("BUILD_ROOT safety check must appear before destructive cleanup")

    runtime_requirements = (PROGRAM_ROOT / "requirements.txt").read_text(encoding="utf-8")
    windows_requirements = (PROGRAM_ROOT / "windows/build-requirements.txt").read_text(encoding="utf-8")
    for name, requirements in (("runtime", runtime_requirements), ("Windows", windows_requirements)):
        if "PyQt6>=6.6,<6.12" not in requirements.splitlines():
            fail(f"{name} requirements must constrain PyQt6 to the Qt PDF bundled series (<6.12)")
    for fragment in (
        'log "Verifying Qt PDF modules before PyInstaller"',
        'from PyQt6.QtPdf import QPdfBookmarkModel, QPdfDocument',
        'from PyQt6.QtPdfWidgets import QPdfView',
        'Qt PDF imports passed',
    ):
        if fragment not in builder:
            fail(f"AppImage PDF-module preflight missing: {fragment}")
    prepare_environment = builder[builder.index('prepare_environment() {'):builder.index('freeze_application() {')]
    if prepare_environment.index('Verifying Qt PDF modules before PyInstaller') < prepare_environment.index('"$VENV/bin/python" -m pip check'):
        fail("Qt PDF preflight must follow dependency installation and pip check")

    if (PROGRAM_ROOT / "packaging/fedora/requirements-build.txt").exists():
        fail("legacy Fedora build-requirements location remains")

    windows = (PROGRAM_ROOT / 'windows/build-windows-portable.ps1').read_text(encoding='utf-8')
    for literal in (
        '$AppVersion = "1.1.2"',
        'packaging\\pyinstaller\\portapad.spec',
        '--portapad-smoke-test',
    ):
        if literal not in windows:
            fail(f"Windows packaging invariant missing: {literal}")

    public_readme = (PROJECT_ROOT / "README.md").read_text(encoding="utf-8")
    internal_readme = (PROGRAM_ROOT / "README.md").read_text(encoding="utf-8")
    if "Current release: **1.1.2**" not in public_readme:
        fail("public root README must declare the 1.1.2 release")
    if not internal_readme.startswith("# Portapad 1.1.0"):
        fail("existing internal Portapad README must be retained")
    check_manifest()
    count = len(manifest_files()) + 1
    print(f"Portapad {APP_VERSION} static release checks passed ({count} tracked files).")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
