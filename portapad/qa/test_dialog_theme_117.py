"""Portapad 1.1.7 — Beespector 0.2.2 dialog-theme regression tests.

Static checks always run. Optional live Qt tests use the offscreen platform and
verify light/dark host palettes against all four explicit Portapad shells.
"""
from __future__ import annotations

import ast
import os
from pathlib import Path
import sys
import unittest

ROOT = Path(__file__).resolve().parents[1]
THEMES = ROOT / "assets" / "themes"


class DialogThemeStatic(unittest.TestCase):
    def test_retro_alternating_rows(self):
        for relative, colour in (
            ("chicago95/chicago95.qss", "#c0c0c0"),
            ("raleigh-dark/raleigh-dark.qss", "#333333"),
        ):
            qss = (THEMES / relative).read_text(encoding="utf-8")
            self.assertIn(f"QAbstractItemView {{ alternate-background-color: {colour}; }}", qss)
        for theme, colour in (("dark", "#252526"), ("light", "#f0f0f0")):
            qss = (THEMES / f"linspectacles-{theme}.qss").read_text(encoding="utf-8")
            self.assertIn(f"alternate-background-color: {colour};", qss)
        shortcuts = (ROOT / "keyboard_shortcuts.py").read_text(encoding="utf-8")
        self.assertIn("self.table.setAlternatingRowColors(True)", shortcuts)

    def test_dialog_theme_contract(self):
        appearance = (ROOT / "appearance.py").read_text(encoding="utf-8")
        ast.parse(appearance)
        for fragment in (
            "def apply_dialog_appearance(dialog, window):",
            "dialog.setAttribute(Qt.WidgetAttribute.WA_WindowPropagation, True)",
            "dialog.setPalette(palette)",
            "dialog.setFont(window.font())",
            "palette.setColor(QPalette.ColorRole.PlaceholderText,",
            "QFileDialog, QFontDialog",
            "QEvent.Type.Show",
            "app.installEventFilter(observer)",
            "_portapad_retro_style",
            "_portapad_standard_icon",
            "CompositionMode_SourceIn",
            "QPalette.ColorRole.AlternateBase, QColor(alt_colour)",
        ):
            self.assertIn(fragment, appearance)
        self.assertNotIn("_beespector_retro_style", appearance)
        self.assertNotIn("application.setPalette(", appearance)
        self.assertNotIn("app.setPalette(", appearance)
        source = (ROOT / "portapad.py").read_text(encoding="utf-8")
        ast.parse(source)
        self.assertIn('self.setObjectName("PortapadWindow")', source)
        self.assertIn("install_dialog_theme_filter()", source)
        self.assertIn("apply_dialog_appearance(dialog, self)", source)
        self.assertIn("uninstall_dialog_theme_filter()", source)

    def test_about_exact_requested_adjustments(self):
        source = (ROOT / "portapad.py").read_text(encoding="utf-8")
        about = source.split("    def show_about_dialog(self):", 1)[1].split("    def update_title(self):", 1)[0]
        self.assertIn('"Copyright © 2026 Bruno Machado ("', about)
        self.assertIn("<a href='https://github.com/brunonlinespace/'>brunonlinespace</a>)<br>", about)
        self.assertNotIn("https://github.com/brunonlinespace/</a>", about)
        self.assertNotIn("See bundled theme attribution and licences.", about)
        self.assertIn('"Licensed under the GNU General Public License v3 or later.<br>"', about)
        self.assertIn('"Retro appearance: "', about)
        self.assertNotIn("Licensed under the GNU General Public License v3 or later. Retro appearance:", about)
        self.assertNotIn("<br><br>Retro appearance:", about)
        self.assertIn("https://github.com/grassmunk/chicago95", about)
        self.assertIn("https://github.com/thesquash/gtk-theme-raleigh", about)


os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
try:
    from PyQt6.QtCore import Qt
    from PyQt6.QtGui import QColor, QPalette
    from PyQt6.QtWidgets import (
        QApplication, QDialog, QDialogButtonBox, QFileDialog, QTableWidget,
        QTableWidgetItem, QVBoxLayout, QWidget,
    )
    sys.path.insert(0, str(ROOT))
    from appearance import (
        configure_theme_root, retro_theme_resources, apply_retro_theme,
        apply_linspectacles_theme, apply_dialog_appearance, install_dialog_theme_filter,
        uninstall_dialog_theme_filter,
    )
    QT_AVAILABLE = True
except ImportError:
    QT_AVAILABLE = False


@unittest.skipUnless(QT_AVAILABLE, "PyQt6 unavailable; Fedora live Qt acceptance required")
class DialogThemeQt(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.app = QApplication.instance() or QApplication([])
        cls.app.setQuitOnLastWindowClosed(False)
        configure_theme_root(THEMES)

    def test_explicit_theme_overrides_both_host_palettes(self):
        app = self.app
        original = QPalette(app.palette())
        try:
            for host_dark in (False, True):
                host = QPalette(original)
                for role in (QPalette.ColorRole.Window, QPalette.ColorRole.Base,
                             QPalette.ColorRole.AlternateBase, QPalette.ColorRole.Button):
                    host.setColor(role, QColor("#222222" if host_dark else "#ffffff"))
                for role in (QPalette.ColorRole.WindowText, QPalette.ColorRole.Text,
                             QPalette.ColorRole.ButtonText):
                    host.setColor(role, QColor("#ffffff" if host_dark else "#000000"))
                app.setPalette(host)
                for retro, theme, alt in (
                    (False, "dark", "#252526"), (False, "light", "#f0f0f0"),
                    (True, "dark", "#333333"), (True, "light", "#c0c0c0"),
                ):
                    with self.subTest(host_dark=host_dark, retro=retro, theme=theme):
                        w = QWidget()
                        w.setObjectName("PortapadWindow")
                        w.retro_theme = retro
                        w.retro_resources = retro_theme_resources()
                        w._is_closing = False
                        w.effective_shell_theme = lambda selected=theme: selected
                        if retro:
                            apply_retro_theme(w, theme, w.retro_resources)
                        else:
                            apply_linspectacles_theme(w, theme)
                        install_dialog_theme_filter()
                        w.show()
                        dialog = QDialog(w)
                        dialog.setObjectName("keyboardShortcutsDialog")
                        layout = QVBoxLayout(dialog)
                        dialog.table = QTableWidget(2, 1, dialog)
                        dialog.table.setAlternatingRowColors(True)
                        dialog.table.setItem(0, 0, QTableWidgetItem("Normal"))
                        dialog.table.setItem(1, 0, QTableWidgetItem("Alternate"))
                        layout.addWidget(dialog.table)
                        layout.addWidget(QDialogButtonBox(QDialogButtonBox.StandardButton.Ok, dialog))
                        dialog.show()
                        app.processEvents()
                        self.assertEqual(
                            dialog.palette().color(QPalette.ColorRole.WindowText),
                            w.palette().color(QPalette.ColorRole.WindowText),
                        )
                        self.assertEqual(
                            dialog.table.palette().color(QPalette.ColorRole.AlternateBase).name(), alt,
                        )
                        self.assertEqual(
                            dialog.palette().color(QPalette.ColorRole.Text),
                            w.palette().color(QPalette.ColorRole.Text),
                        )
                        chooser = QFileDialog(w)
                        chooser.setPalette(host)
                        apply_dialog_appearance(chooser, w)
                        self.assertEqual(chooser.palette().color(QPalette.ColorRole.Text),
                                         host.color(QPalette.ColorRole.Text))
                        chooser.close(); dialog.close(); w.close(); app.processEvents()
        finally:
            uninstall_dialog_theme_filter()
            app.setPalette(original)


if __name__ == "__main__":
    unittest.main()
