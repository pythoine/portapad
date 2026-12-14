#!/usr/bin/env python3
from __future__ import annotations

import ast
import hashlib
import json
import re
import os
import stat
import subprocess
import sys
import tempfile
from pathlib import Path

APP_NAME = "PortaPad"
APP_ID = "portapad"
APP_VERSION = "1.2.8"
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
        # Mandatory portable manifest syntax: no ./, ../, absolute, empty
        # segments, backslashes or Windows-drive/URI prefixes.
        segments = relative.split("/")
        if (not relative or relative.startswith("/")
                or "\\" in relative or ":" in segments[0]
                or any(segment in ("", ".", "..") for segment in segments)
                or Path(relative).as_posix() != relative):
            fail(f"unsafe or non-portable source-relative path: {relative!r}")
        if relative in expected:
            fail(f"duplicate manifest entry: {relative}")
        expected[relative] = digest
    actual = manifest_files()
    names = {p.relative_to(PROJECT_ROOT).as_posix() for p in actual}
    if set(expected) != names:
        fail(
            "source manifest file list mismatch; "
            f"missing={sorted(names - set(expected))[:3]} extra={sorted(set(expected) - names)[:3]}"
        )
    for path in actual:
        rel = path.relative_to(PROJECT_ROOT).as_posix()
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
    if root_entries != {"LICENSE", "README.md", "main.py", "suite-pythoine-component.json", "portapad"}:
        fail(f"portable root must contain exactly LICENSE, README.md, main.py, suite-pythoine-component.json and portapad/; found {sorted(root_entries)}")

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
        PROJECT_ROOT / "LICENSE",
        PROJECT_ROOT / "README.md",
        PROJECT_ROOT / "suite-pythoine-component.json",
        PROGRAM_ROOT / "portapad.py",
        PROGRAM_ROOT / "__init__.py",
        PROGRAM_ROOT / "version.py",
        PROGRAM_ROOT / "pdf_join.py",
        PROGRAM_ROOT / "requirements.txt",
        PROGRAM_ROOT / "requirements-optional-pdf-join.txt",
        PROGRAM_ROOT / "LICENSE",
        PROGRAM_ROOT / "README.md",
        PROGRAM_ROOT / "docs/Portapad-Documentation.pdf",
        PROGRAM_ROOT / "docs/1.1.0_RELEASE_QA.md",
        PROGRAM_ROOT / "docs/SECURITY_AND_OPTIMISATION_REVIEW.md",
        PROGRAM_ROOT / "docs/TEST_CHECKLIST.md",
        PROGRAM_ROOT / "assets/icons/portapad.png",
        PROGRAM_ROOT / "assets/icons/portapad.svg",
        PROGRAM_ROOT / "assets/icons/portapad.ico",
        PROGRAM_ROOT / "qa/run-qa.sh",
        PROGRAM_ROOT / "qa/test_entrypoint_127.py",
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
    # Universal launcher, dependency-free version and executable contract.
    for fragment in ('from portapad.version import APP_NAME, APP_VERSION',
                     'from portapad.portapad import main as application_main',
                     'if "--version" in sys.argv[1:]:', 'raise SystemExit(main())'):
        if fragment not in main_source:
            fail(f"canonical public main.py contract missing: {fragment}")
    for forbidden in ('runpy', 'run_path', 'subprocess', 'Path.cwd()', 'os.getcwd'):
        if forbidden in main_source:
            fail(f"public launcher must not use dynamic execution or cwd: {forbidden}")
    if not main_source.startswith('#!/usr/bin/env python3\n'):
        fail('public launcher lacks Python shebang')
    if not (PROJECT_ROOT / 'main.py').stat().st_mode & stat.S_IXUSR:
        fail('root main.py has no executable bit')
    if (PROJECT_ROOT / 'LICENSE').read_bytes() != (PROGRAM_ROOT / 'LICENSE').read_bytes():
        fail('root LICENSE must be an exact copy of the retained original licence')
    version_module = (PROGRAM_ROOT / 'version.py').read_text(encoding='utf-8')
    for required in ('APP_NAME = "PortaPad"', f'APP_VERSION = "{APP_VERSION}"'):
        if required not in version_module:
            fail(f'version module mismatch: {required}')
    if 'PyQt6' in version_module or 'import portapad' in version_module:
        fail('version module must be dependency-free')
    if __import__('ast').parse(main_source).body[-1].__class__.__name__ != 'If':
        fail('root launcher has no import-safe main guard')
    with tempfile.TemporaryDirectory(prefix='portapad-version-qa-') as isolated:
        env = dict(os.environ, PYTHONDONTWRITEBYTECODE='1',
                   HOME=isolated, XDG_CONFIG_HOME=isolated)
        result = subprocess.run([sys.executable, '-S', str(PROJECT_ROOT / 'main.py'), '--version'],
                                cwd=isolated, env=env, capture_output=True,
                                text=True, timeout=15)
        if (result.returncode, result.stdout, result.stderr) != (0, f'PortaPad {APP_VERSION}\n', ''):
            fail(f'dependency-free --version failed: {result.returncode}, {result.stdout!r}, {result.stderr!r}')
        if list(Path(isolated).iterdir()):
            fail('--version created files in clean user environment')

    suite_manifest_path = PROJECT_ROOT / "suite-pythoine-component.json"
    try:
        suite_manifest = json.loads(suite_manifest_path.read_text(encoding="utf-8"))
    except (OSError, UnicodeDecodeError, json.JSONDecodeError) as exc:
        fail(f"invalid suite-pythoine-component.json: {exc}")
    expected_manifest = {
        "id": "portapad",
        "name": "PortaPad",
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

    if 'application.setDesktopFileName(DESKTOP_ID)' not in (PROGRAM_ROOT / 'portapad.py').read_text(encoding='utf-8'):
        fail('Qt desktop identity does not match declared desktop ID')
    if suite_manifest.get('desktop_id') != 'io.github.brunonlinespace.portapad':
        fail('desktop identity changed')
    if (PROGRAM_ROOT / "__init__.py").read_text(encoding="utf-8") != '"""PortaPad application package."""\n':
        fail("minimal PortaPad package initialiser changed")

    source = (PROGRAM_ROOT / "portapad.py").read_text(encoding="utf-8")
    for literal in (
        'from .version import APP_NAME, APP_VERSION',
        'APP_ID = "portapad"',
        'DESKTOP_ID = "io.github.brunonlinespace.portapad"',
        'application.setDesktopFileName(DESKTOP_ID)',
        '# Source revision: 1.2.8',
        'GITHUB_URL = "https://github.com/pythoine/portapad"',
        '--portapad-smoke-test',
        'GUI smoke test passed.',
    ):
        if literal not in source:
            fail(f"1.2.2 identity/smoke fragment missing: {literal}")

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
    if 'self.menu_buttons_container.setVisible(not self.use_app_menu and self.layout_mode != 0)' not in menu_style:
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

    # The packaging trees are intentionally externalised. Runtime/portable inputs remain.
    for removed in (PROGRAM_ROOT / "packaging", PROGRAM_ROOT / "windows"):
        if removed.exists():
            fail(f"externalised packaging tree remains: {removed.relative_to(PROJECT_ROOT)}")
    runtime_requirements = (PROGRAM_ROOT / "requirements.txt").read_text(encoding="utf-8")
    if "PyQt6>=6.6,<6.12" not in runtime_requirements.splitlines():
        fail("portable runtime lost the Qt PDF compatibility constraint")
    for portable in ("run-portapad.sh", "run-portapad.cmd", "run-portapad.ps1"):
        require_file(PROGRAM_ROOT / "portable" / portable)
    for theme in ("chicago95", "raleigh-dark"):
        for icon in ("zoom-in", "zoom-out", "go-previous", "go-next", "close"):
            icon_file = PROGRAM_ROOT / "assets/themes" / theme / "toolbar-icons" / (icon + ".png")
            require_file(icon_file)
            if not icon_file.read_bytes().startswith(b"\x89PNG\r\n\x1a\n"):
                fail(f"invalid original theme PNG: {icon_file}")
    for name in ("chicago95/chicago95.qss", "raleigh-dark/raleigh-dark.qss"):
        qss = (PROGRAM_ROOT / "assets/themes" / name).read_text(encoding="utf-8")
        for selector in ("QComboBox#zoomSelector", "QSpinBox#pageSelector",
                         "QComboBox#zoomSelector QLineEdit", "QSpinBox#pageSelector QLineEdit"):
            if selector not in qss:
                fail(f"missing Retro compound-control style: {name}: {selector}")
    for fragment in ('def showPopup(self):', 'prepare_combo_popup(self)',
                     'self.contents_close_button.setIcon(QIcon(str(close_asset)))',
                     'menu.addMenu("App Drag-and-Drop")',
                     '<b>Configuration:</b>',
                     'Retro appearance:'):
        if fragment not in source:
            fail(f"1.1.6 interface correction missing: {fragment}")

    # 1.1.6 toolbar regression: Retro zoom options get exactly one selection
    # background; modern dropdowns retain native delegate drawing.
    for fragment in (
        'class RetroZoomPopupDelegate(QStyledItemDelegate):',
        'painter.fillRect(option.rect,',
        'option.palette.highlight() if selected else option.palette.base()',
        'self.view().setItemDelegate(RetroZoomPopupDelegate(self))',
        'widget.setFixedHeight(32)',
    ):
        if fragment not in source:
            fail(f"1.1.6 zoom/page geometry regression: {fragment}")
    if 'Normalise only the Retro toolbar' in source:
        fail("modern page selector geometry must not be excluded")
    for name in ("linspectacles-dark.qss", "linspectacles-light.qss"):
        qss = (PROGRAM_ROOT / "assets/themes" / name).read_text(encoding="utf-8")
        if 'QSpinBox#pageSelector QLineEdit' not in qss:
            fail(f"modern theme lacks page-selector inner-frame correction: {name}")

    public_readme = (PROJECT_ROOT / "README.md").read_text(encoding="utf-8")
    internal_readme = (PROGRAM_ROOT / "README.md").read_text(encoding="utf-8")
    if "Current release: **1.2.8**" not in public_readme:
        fail("public root README must declare the 1.2.8 release")
    # The public README is locked: only version references and this approved
    # four-link section plus application-name/repository references may change for the PortaPad 1.2.8 corrective release.
    approved_links = (
        "## Links\n\n"
        "- PortaPad: <https://github.com/pythoine/portapad>\n"
        "- Issues: <https://github.com/pythoine/portapad/issues>\n"
        "- Suite Pythoine: <https://github.com/pythoine/suite>\n"
        "- Publisher: <https://github.com/brunonlinespace/>"
    )
    if public_readme.count(approved_links) != 1:
        fail("public root README Links section differs from the approved four-link order")
    if "# PortaPad\n" not in public_readme or 'alt="PortaPad"' not in public_readme:
        fail("public root README title or logo accessibility name retained old spelling")
    if public_readme.count("https://github.com/pythoine/portapad") != 4:
        fail("public root README front and Links references must use current repository")
    if "https://github.com/brunonlinespace/portapad" in public_readme:
        fail("public root README contains retired repository URL")
    if "Portapad" in public_readme.replace(r"\Portapad\portapad.json", ""):
        fail("public root README contains retired product spelling outside unchanged config path")

    if not internal_readme.startswith("# Portapad 1.1.0"):
        fail("existing internal Portapad README must be retained")
    for path in ("appearance.py", "assets/themes/linspectacles-dark.qss", "assets/themes/linspectacles-light.qss", "assets/themes/chicago95/chicago95.qss", "assets/themes/raleigh-dark/raleigh-dark.qss", "assets/themes/chicago95/ATTRIBUTION.md", "assets/themes/raleigh-dark/ATTRIBUTION.md", "assets/themes/raleigh-dark/RALEIGH-LICENSE"):
        require_file(PROGRAM_ROOT / path)
    for fragment in ("App Theme", "Chicago95/Raleigh", "_apply_queued_shell_theme", "set_application_theme", "set_retro_theme"):
        if fragment not in source:
            fail(f"missing shell theme integration: {fragment}")
    # 1.1.6 interface contract: unchanged reader, new menu/shortcuts surface.
    shortcuts_source = (PROGRAM_ROOT / "keyboard_shortcuts.py").read_text(encoding="utf-8")
    token_source = (PROGRAM_ROOT / "shortcut_search.py").read_text(encoding="utf-8")
    for fragment in (
        'self.setObjectName("keyboardShortcutsDialog")',
        'self.resize(700,560)',
        'self.table.setAlternatingRowColors(True)',
        'self.category.addItems(["All"]+names)',
        'self.search.textChanged.connect(self._apply_filter)',
        '_shortcut_query_matches(query, shortcut_search)',
    ):
        if fragment not in shortcuts_source:
            fail(f"Beespector Keyboard Shortcuts contract missing: {fragment}")
    for fragment in ('"control": "ctrl"', '"ctl": "ctrl"', 'all(', '_shortcut_tokens'):
        if fragment not in token_source:
            fail(f"shortcut token search missing: {fragment}")
    import_block = source_region(source, '    def make_file_menu(self):', '    def make_navigation_menu(self):')
    if 'menu, "Properties", self.show_document_properties' in import_block:
        fail("Properties must not remain a top-level File action")
    more_actions = source_region(source, '        self.more_actions_menu = menu.addMenu("More Actions")', '        # Printing is deliberately kept outside More Actions')
    expected_order = [
        '"Duplicate File"', '"Rename…"', '"Delete File"',
        '"Open Externally"', '"Open Containing Folder"', '"Properties"',
    ]
    indexes = [more_actions.find(fragment) for fragment in expected_order]
    if -1 in indexes or indexes != sorted(indexes) or more_actions.count('self.more_actions_menu.addSeparator()') != 2:
        fail("MaqaronyPad More Actions order/separators changed")
    view = source_region(source, '    def make_view_menu(self):', '    def make_help_menu(self):')
    expected_view = [
        'QAction("Contents",', 'QAction("Status Bar",', '"Zoom In"',
        '"Zoom Out"', '"Actual Size"', '"Fit Width', '"Fit Page',
        'QAction("Menu Only",', 'menu.addMenu("Toolbar")',
        'menu.addMenu("App Theme")', 'menu.addMenu("App Drag-and-Drop")',
    ]
    view_indexes = [view.find(fragment) for fragment in expected_view]
    if -1 in view_indexes or view_indexes != sorted(view_indexes):
        fail("agreed 1.1.6 View menu order changed")
    for literal in ('(1, "Top"), (2, "Bottom"), (0, "Disabled")',
                    'self.toolbar.setVisible(self.layout_mode != 0)',
                    'self.app_menu_bar.setVisible(self.use_app_menu or self.layout_mode == 0)',
                    '("C", lambda: self.set_contents_visible(not self.show_contents))',
                    'QKeySequence("Ctrl+Shift+/")'):
        if literal not in source:
            fail(f"Toolbar / Contents / Help shortcut contract missing: {literal}")
    for name in ("dark", "light"):
        qss = (PROGRAM_ROOT / "assets/themes" / f"linspectacles-{name}.qss").read_text(encoding="utf-8")
        for fragment in ('QDialog#keyboardShortcutsDialog', 'QComboBox#keyboardShortcutsMenu',
                         'QDialog#keyboardShortcutsDialog QTableWidget::item:selected'):
            if fragment not in qss:
                fail(f"{name} missing Beespector Keyboard Shortcuts theme rule: {fragment}")
    if 'Current release: **1.2.8**' not in public_readme or 'App Drag-and-Drop' not in public_readme:
        fail("public root README not surgically updated for 1.2.8")
    # 1.1.7: Beespector 0.2.2's single owning-window dialog theme model.
    appearance = (PROGRAM_ROOT / "appearance.py").read_text(encoding="utf-8")
    for fragment in (
        'def apply_dialog_appearance(dialog, window):',
        'QEvent.Type.Show',
        'QFileDialog, QFontDialog',
        'dialog.setPalette(palette)',
        '_portapad_standard_icon',
        'QPalette.ColorRole.AlternateBase, QColor(alt_colour)',
        'app.installEventFilter(observer)',
    ):
        if fragment not in appearance:
            fail(f"1.1.7 dialog appearance contract missing: {fragment}")
    if 'self.setObjectName("PortapadWindow")' not in source:
        fail("1.1.7 window must be discoverable by the dialog Show filter")
    if 'apply_dialog_appearance(dialog, self)' not in source:
        fail("retained dialogs must refresh after shell changes")
    if 'install_dialog_theme_filter()' not in source or 'uninstall_dialog_theme_filter()' not in source:
        fail("dialog filter installation / safe teardown missing")
    for name, color in (("chicago95/chicago95.qss", "#c0c0c0"), ("raleigh-dark/raleigh-dark.qss", "#333333")):
        qss = (PROGRAM_ROOT / "assets/themes" / name).read_text(encoding="utf-8")
        if f'QAbstractItemView {{ alternate-background-color: {color}; }}' not in qss:
            fail(f"Retro alternating-row theme rule missing: {name}")
    for fragment in (
        '"Copyright © 2026 Bruno Machado ("',
        "<a href='https://github.com/brunonlinespace/'>brunonlinespace</a>)",
        '"Licensed under the GNU General Public License v3 or later.<br>"',
        '"Retro appearance: "',
    ):
        if fragment not in source:
            fail(f"1.1.7 About correction missing: {fragment}")
    if 'See bundled theme attribution and licences.' in source:
        fail("obsolete About theme note is still present")
    # 1.1.9 — preserve the approved File/Navigate/View order and shortcuts.
    file_menu = source_region(source, '    def make_file_menu(self):', '    def make_navigation_menu(self):')
    file_order = (
        'menu, "Open…", self.open_file, QKeySequence("Ctrl+O")',
        'menu, "Close Document", self.close_document, QKeySequence("Ctrl+W")',
        '"Join PDFs…",',
        'self.more_actions_menu = menu.addMenu("More Actions")',
        '"Print…", self.print_document, QKeySequence("Ctrl+P")',
    )
    positions = [file_menu.find(fragment) for fragment in file_order]
    if -1 in positions or positions != sorted(positions):
        fail("1.1.9 File actions are incorrectly ordered")
    if 'menu.addSeparator()' in file_menu[:file_menu.index('self.join_pdfs_action =')]:
        fail("1.1.9 File menu may not separate Open, Close, and Join")
    # Join PDFs remains optional; only its presentation order changed.
    if file_menu.count('self.join_pdfs_action.setVisible(not PDF_JOIN_DISABLED)') != 1:
        fail("Join PDFs optional visibility must remain unchanged")
    for label, handler, shortcut in (
        ('Rename…', 'self.rename_current_file', 'F2'),
        ('Properties', 'self.show_document_properties', 'F4'),
    ):
        if f'{handler}, QKeySequence("{shortcut}")' not in more_actions:
            fail(f"1.1.9 {label} shortcut must be {shortcut}")
    deletion = source_region(source, '        self.delete_action = self.add_menu_action(',
                             '        self.more_actions_menu.addSeparator()')
    if 'self.delete_current_file,' not in deletion or 'QKeySequence(' in deletion:
        fail("Delete File must remain available without a keyboard shortcut")
    if any(token in file_menu for token in ('QKeySequence("Ctrl+N")',
                                            'QKeySequence("Ctrl+R")',
                                            'QKeySequence("Ctrl+Delete")',
                                            'QKeySequence("Alt+Return")')):
        fail("outdated File shortcuts remain")

    navigate = source_region(source, '    def make_navigation_menu(self):',
                             '    def make_view_menu(self):')
    nav_parts = ('"Previous Page\\tLeft Arrow"', '"Next Page\\tRight Arrow"',
                 '"Back", self.go_back', '"Forward", self.go_forward', '"Go To Page…\\tG"')
    nav_positions = [navigate.find(item) for item in nav_parts]
    if -1 in nav_positions or nav_positions != sorted(nav_positions) or navigate.count('menu.addSeparator()') != 2:
        fail("1.1.9 Navigate groups must be Previous/Next, Back/Forward, Go To Page")
    if view.index('self.actual_size_action =') > view.index('self.fit_width_action ='):
        fail("View zoom action order changed")
    between_zoom_and_fit = view[view.index('self.actual_size_action ='):
                                view.index('self.fit_width_action =')]
    if between_zoom_and_fit.count('menu.addSeparator()') != 1:
        fail("View must separate Fit Width/Fit Page from previous zoom commands")
    if 'menu.addSeparator()' in view[view.index('self.fit_width_action ='):
                                      view.index('self.fit_page_action =')]:
        fail("Fit Width and Fit Page must remain in one group")
    about = source_region(source, '    def show_about_dialog(self):', '    def update_title(self):')
    if ('"Licensed under the GNU General Public License v3 or later.<br>"' not in about
            or '"Retro appearance: "' not in about):
        fail("About Retro appearance must be distinct from the licence line")
    if 'Licensed under the GNU General Public License v3 or later. Retro appearance:' in about:
        fail("About Retro appearance was merged with the licensing text")
    if not all(fragment in public_readme for fragment in (
        '| `Ctrl+W` | Close Document |', '| `F2` | Rename |', '| `F4` | Properties |',
    )) or any(old in public_readme for old in (
        '| `Ctrl+N` | Close Document |', '| `Ctrl+R` | Rename |',
        '| `Alt+Return` | Properties |', '| `Ctrl+Delete` | Delete File |',
    )):
        fail("public README shortcut documentation does not match 1.1.9")
    require_file(PROGRAM_ROOT / "qa/test_dialog_theme_117.py")
    require_file(PROGRAM_ROOT / "qa/test_interface_119.py")
    # 1.1.9: all toolbar buttons, Beespector's Retro arrow bevel and MaqaronyPad's
    # read-only two-group Properties layout; Documentation now uses bundled PDF.
    for fragment in (
        '*self.menu_buttons, self.contents_button,',
        'class ZoomSelector(QComboBox):',
        'def paintEvent(self, event):',
        'QStyleOptionComboBox()',
        'QStyle.SubControl.SC_ComboBoxArrow',
        'self.view().isVisible()',
        'dialog.setMinimumWidth(640)',
        'QGroupBox(title, dialog)',
        'field.setReadOnly(True)',
        'resource_path("docs", "Portapad-Documentation.pdf")',
        "<a href='https://github.com/brunonlinespace/'>brunonlinespace</a>)",
    ):
        if fragment not in source:
            fail(f"1.1.9 interface contract missing: {fragment}")
    for name, colour in (("chicago95/chicago95.qss", "#c0c0c0"),
                         ("raleigh-dark/raleigh-dark.qss", "#232424")):
        qss = (PROGRAM_ROOT / "assets/themes" / name).read_text(encoding="utf-8")
        drop_down = qss.split("QComboBox::drop-down {", 1)[1].split("}", 1)[0]
        if f"border-left: 1px solid {colour};" not in drop_down:
            fail(f"1.1.9 original Retro dropdown bevel edge missing: {name}")
    if '- **Documentation** (`F1`) — opens the bundled PDF documentation in a separate PortaPad window.' not in public_readme:
        fail("public README does not describe the approved Documentation target")
    if '- PyQt6 `>=6.6,<6.12`' not in public_readme:
        fail("public README dependency constraint does not match source")
    require_file(PROGRAM_ROOT / "qa/test_theme_120.py")
    require_file(PROGRAM_ROOT / "qa/test_join_windows_121.py")
    require_file(PROGRAM_ROOT / "qa/test_qtpdf_validation_122.py")
    join_source = (PROGRAM_ROOT / "pdf_join.py").read_text(encoding="utf-8")
    verify_region = source_region(source, '    def _qt_page_count(self, path):',
                                  '    def _inspect_path(self, path):')
    finalize_region = source_region(source, '    def _finalize_join_success(',
                                    '    def _present_join_success(')
    for fragment in ('document = QPdfDocument(None)', 'document.close()', 'sip.delete(document)'):
        if fragment not in verify_region:
            fail(f"1.2.2 verification cleanup missing: {fragment}")
    for fragment in ('PdfJoinInstallError', '_windows_join_sharing_error',
                     'os.replace(temporary, destination)', 'windows_retry_delays = (0.10, 0.20, 0.30)'):
        if fragment not in join_source:
            fail(f"1.2.2 atomic Windows installer contract missing: {fragment}")
    for fragment in ('except PdfJoinInstallError as exc:', 'retained for recovery at:'):
        if fragment not in finalize_region:
            fail(f"1.2.2 verified-output recovery missing: {fragment}")
    if hashlib.sha256((PROJECT_ROOT / "README.md").read_bytes()).hexdigest() != "c13634a8a0f407fde6807e7d4e70467836f75b74a805489f66f660278b28a159":
        fail("locked public README changed outside approved name, repository, version and Links updates")
    # 1.2.3 PDF-only Documentation; no host Markdown viewer, no PDF engine fork.
    documentation = source_region(source, '    def documentation_path(self):',
                                  '    def report_an_issue(self):')
    for fragment in (
        'resource_path("docs", "Portapad-Documentation.pdf")',
        'self.documentation_path()',
        'self.new_window(str(documentation))',
        'window.file_path != os.path.abspath(str(documentation))',
    ):
        if fragment not in documentation:
            fail(f"1.2.3 documentation window contract missing: {fragment}")
    if 'open_with_host_application' in documentation or 'QPdfView(' in documentation:
        fail("Documentation must use existing Portapad New Window path")
    require_file(PROGRAM_ROOT / "qa/test_documentation_123.py")
    bundled_document = PROGRAM_ROOT / "docs" / "Portapad-Documentation.pdf"
    with bundled_document.open("rb") as handle:
        if handle.read(5) != b"%PDF-":
            fail("bundled Documentation is not a PDF")
    if bundled_document.stat().st_size < 4096:
        fail("bundled Documentation PDF is unexpectedly small")
    check_manifest()
    count = len(manifest_files()) + 1
    print(f"{APP_NAME} {APP_VERSION} static release checks passed ({count} tracked files).")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
