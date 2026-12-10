#!/usr/bin/env python3
"""Portapad 1.1.9 appearance, Properties, and public Documentation regression guards."""
from __future__ import annotations
import ast
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
SOURCE = (ROOT / "portapad/portapad.py").read_text(encoding="utf-8")
VIEW = ast.parse(SOURCE)


def region(start: str, end: str) -> str:
    a = SOURCE.index(start)
    return SOURCE[a:SOURCE.index(end, a)]


def run() -> None:
    zoom = region("class ZoomSelector(QComboBox):", "class Portapad(QMainWindow):")
    assert "super().paintEvent(event)" in zoom
    assert "QStyleOptionComboBox()" in zoom
    assert "QStyle.SubControl.SC_ComboBoxArrow" in zoom
    assert "self.view().isVisible()" in zoom
    assert "self.view().setItemDelegate(RetroZoomPopupDelegate(self))" in zoom
    assert "super().showPopup()" in zoom and "super().hidePopup()" in zoom
    icons = region("    def refresh_portable_icons(self):", "    def add_menu_action(self,")
    assert "*self.menu_buttons, self.contents_button," in icons
    assert icons.count("widget.setFixedHeight(32)") == 1
    assert "self.contents_close_button" not in icons.split("for widget in (*self.menu_buttons", 1)[1]
    props = region("    def show_document_properties(self):", "    # ---------- Printing ----------")
    for text in ("dialog.setMinimumWidth(640)", "QGroupBox(title, dialog)",
                 "field.setReadOnly(True)", "field.setCursorPosition(0)",
                 'add_group("File",', 'add_group("Document",',
                 "QPdfDocument.MetaDataField.Producer", "buttons.accepted.connect(dialog.accept)"):
        assert text in props, text
    # 1.2.3 explicitly supersedes the former public Markdown viewer: the
    # approved documentation PDF is routed through Portapad's New Window path.
    doc = region("    def documentation_path(self):", "    def report_an_issue(self):")
    assert 'resource_path("docs", "Portapad-Documentation.pdf")' in doc
    assert 'self.documentation_path()' in doc
    assert 'self.new_window(str(documentation))' in doc
    assert 'open_with_host_application' not in doc
    assert "Path.cwd()" not in doc
    about = region("    def show_about_dialog(self):", "    def update_title(self):")
    assert "Bruno Machado (" in about
    assert "brunonlinespace</a>)<br>" in about
    assert "(brunonlinespace)</a>" not in about
    for name, edge in (("chicago95/chicago95.qss", "#c0c0c0"),
                       ("raleigh-dark/raleigh-dark.qss", "#232424")):
        qss = (ROOT / "portapad/assets/themes" / name).read_text(encoding="utf-8")
        part = qss.split("QComboBox::drop-down {", 1)[1].split("}", 1)[0]
        assert f"border-left: 1px solid {edge};" in part
    print("Portapad 1.1.9 interface source regression checks passed.")


if __name__ == "__main__":
    run()
