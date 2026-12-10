"""Theme convergence guards; live Qt checks are optional when PyQt6 is absent."""
from __future__ import annotations
import ast
import os
from pathlib import Path
import re
import sys
import unittest
import tempfile
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]
THEMES = ROOT / 'assets/themes'

class ThemeStatic(unittest.TestCase):
    def test_pure_stylesheets_and_shared_artwork(self):
        self.assertFalse((THEMES / 'chicago95/chicago95-dark.qss').exists())
        raleigh = THEMES / 'raleigh-dark/raleigh-dark.qss'
        for path in THEMES.rglob('*.qss'):
            for token in ('beeGeometry', 'FileRoleLabel', 'FilePathLabel', 'GlobalShortcutStrip', 'Byte Library', 'HexView'):
                self.assertNotIn(token, path.read_text())
        shared = set(re.findall(r'__CHICAGO95_ROOT__/([^"\)]+)', raleigh.read_text()))
        self.assertEqual(len(shared), 10)
        for name in shared:
            self.assertTrue((THEMES / 'chicago95' / name).is_file())
            for theme in ('chicago95', 'raleigh-dark'):
                self.assertIn(name, (THEMES / theme / 'ATTRIBUTION.md').read_text())

    def test_appearance_lifecycle_and_popup_contract(self):
        appearance = (ROOT / 'appearance.py').read_text()
        source = (ROOT / 'portapad.py').read_text()
        ast.parse(appearance); ast.parse(source)
        self.assertNotIn('portapad_original_palette', appearance)
        self.assertNotIn('portapad_original_font', appearance)
        for text in ('original_palette = application.palette()', 'original_font = application.font()',
                     'QPalette.ColorRole.PlaceholderText, disabled',
                     'QPalette.ColorRole.PlaceholderText, QColor("#808080")',
                     'popup is not self.window() and popup.windowType() == Qt.WindowType.Popup',
                     'widget.setAutoFillBackground(True)', 'QPalette.ColorGroup.Disabled, role, disabled',
                     'class ThemedComboBox(QComboBox):', 'if theme is None:'):
            self.assertIn(text, appearance)
        for text in ('QEvent.Type.ApplicationPaletteChange', 'QEvent.Type.ApplicationFontChange',
                     'QEvent.Type.StyleChange', 'self._shell_theme_timer.stop()',
                     'getattr(self, "_shell_theme_ready", False)', 'QApplication.activePopupWidget()'):
            self.assertIn(text, source)
        self.assertIn('self.category=ThemedComboBox(self)', (ROOT / 'keyboard_shortcuts.py').read_text())
        self.assertIn('self.setEditable(True)', source)

os.environ.setdefault('QT_QPA_PLATFORM', 'offscreen')
try:
    from PyQt6.QtGui import QColor, QFont, QPalette
    from PyQt6.QtWidgets import QApplication, QWidget, QVBoxLayout
    sys.path.insert(0, str(ROOT))
    from appearance import (configure_theme_root, retro_theme_resources,
                            restore_original_window_appearance, apply_retro_theme,
                            apply_linspectacles_theme, prepare_combo_popup, ThemedComboBox)
    QT_AVAILABLE = True
except ImportError:
    QT_AVAILABLE = False

@unittest.skipUnless(QT_AVAILABLE, 'PyQt6 unavailable')
class ThemeQt(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.app = QApplication.instance() or QApplication([])
        cls.app.setQuitOnLastWindowClosed(False)
        configure_theme_root(THEMES)

    def test_host_palette_and_font_refresh(self):
        app = self.app
        old_palette, old_font = QPalette(app.palette()), QFont(app.font())
        owner = QWidget()
        try:
            for colour, points in (('#345678', 10), ('#abcdef', 13)):
                host = QPalette(old_palette)
                host.setColor(QPalette.ColorRole.Window, QColor(colour))
                font = QFont(old_font); font.setPointSize(points)
                app.setPalette(host); app.setFont(font)
                restore_original_window_appearance(owner)
                self.assertEqual(owner.palette().color(QPalette.ColorRole.Window), QColor(colour))
                self.assertEqual(owner.font().pointSize(), points)
        finally:
            owner.close(); app.setPalette(old_palette); app.setFont(old_font)

    def test_combo_popup_transitions(self):
        owner = QWidget()
        owner.setObjectName('PortapadWindow')
        owner.retro_resources = retro_theme_resources()
        owner.effective_shell_theme = lambda: owner.theme
        layout = QVBoxLayout(owner)
        combo = ThemedComboBox(owner)
        combo.addItems(['All', 'File', 'View']); layout.addWidget(combo)
        owner.show()
        try:
            for retro, theme, expected in ((True,'dark','#434444'), (False,'light','#f4f4f4'),
                                           (True,'light','#ffffff'), (False,'dark','#252526')):
                owner.retro_theme, owner.theme = retro, theme
                if retro: apply_retro_theme(owner, theme, owner.retro_resources)
                else: apply_linspectacles_theme(owner, theme)
                before = owner.styleSheet()
                combo.showPopup(); self.app.processEvents()
                palette = combo.view().palette()
                self.assertEqual(palette.color(QPalette.ColorRole.Base), QColor(expected))
                self.assertEqual(palette.color(QPalette.ColorGroup.Disabled, QPalette.ColorRole.Text),
                                 owner.palette().color(QPalette.ColorGroup.Disabled, QPalette.ColorRole.Text))
                self.assertEqual(owner.styleSheet(), before)
                combo.hidePopup(); self.app.processEvents()
        finally:
            owner.close()

    def test_system_override_does_not_style_popup(self):
        owner = QWidget(); owner.setObjectName('PortapadWindow')
        owner.retro_theme = True; owner.retro_resources = retro_theme_resources()
        owner.effective_shell_theme = lambda: None
        combo = ThemedComboBox(owner)
        before = combo.view().styleSheet()
        prepare_combo_popup(combo)
        self.assertEqual(combo.view().styleSheet(), before)
        owner.close()

try:
    if QT_AVAILABLE:
        from portapad import Portapad, PDF_MODULE_AVAILABLE
        from PyQt6.QtCore import QEvent, QCoreApplication
    else:
        PDF_MODULE_AVAILABLE = False
except ImportError:
    PDF_MODULE_AVAILABLE = False

@unittest.skipUnless(QT_AVAILABLE and PDF_MODULE_AVAILABLE, 'Qt PDF runtime unavailable')
class WindowThemeQt(unittest.TestCase):
    def test_real_windows_sync_and_zoom_popup(self):
        app = QApplication.instance() or QApplication([])
        app.setQuitOnLastWindowClosed(False)
        with tempfile.TemporaryDirectory() as directory, patch.dict(os.environ, {
                'XDG_CONFIG_HOME': directory, 'APPDATA': directory, 'HOME': directory,
                'PORTAPAD_APPIMAGE_THEME': '', 'PORTA_APPIMAGE_THEME': ''}):
            first = Portapad(); second = Portapad()
            first.show(); second.show(); app.processEvents()
            try:
                for retro, theme, base in ((True, 'dark', '#434444'), (False, 'light', '#f4f4f4'),
                                           (True, 'light', '#ffffff'), (False, 'dark', '#252526')):
                    first.set_application_theme(theme); first.set_retro_theme(retro)
                    for _ in range(3): app.processEvents()
                    for window in (first, second):
                        self.assertEqual(window.effective_shell_theme(), theme)
                        self.assertEqual(window.retro_theme, retro)
                    from portapad import ZoomSelector
                    zoom = first.findChild(ZoomSelector)
                    self.assertTrue(zoom.isEditable())
                    zoom.showPopup(); app.processEvents()
                    self.assertEqual(zoom.view().palette().color(QPalette.ColorRole.Base), QColor(base))
                    zoom.hidePopup(); app.processEvents()
                QCoreApplication.sendEvent(first, QEvent(QEvent.Type.ApplicationFontChange))
                self.assertTrue(first._shell_theme_timer.isActive())
                first.close()
                self.assertFalse(first._shell_theme_timer.isActive())
            finally:
                if not first._is_closing: first.close()
                second.close(); app.processEvents()

if __name__ == '__main__':
    unittest.main(verbosity=2)
