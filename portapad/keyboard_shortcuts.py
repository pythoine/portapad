"""Keyboard Shortcuts dialog ported from Beespector 0.2.1, by the same author.

Retain Beespector's table layout, filtering and dialog behaviour. Its
stylesheet authority lives in the LinSpectacles appearance QSS files.
"""
from PyQt6.QtCore import Qt
from PyQt6.QtGui import QKeySequence
from PyQt6.QtWidgets import (
    QDialog, QVBoxLayout, QHBoxLayout, QLineEdit, QLabel,
    QTableWidget, QTableWidgetItem, QAbstractItemView, QDialogButtonBox,
)
if __package__:
    from .appearance import ThemedComboBox
    from .shortcut_search import _shortcut_tokens, _shortcut_query_matches
else:  # Preserve direct import from the application directory.
    from appearance import ThemedComboBox
    from shortcut_search import _shortcut_tokens, _shortcut_query_matches

APP_NAME = "PortaPad"

class KeyboardShortcutsDialog(QDialog):
    """Markopad/Ricopad-style searchable two-column shortcut reference."""
    def __init__(self,groups,parent=None):
        super().__init__(parent)
        self.setObjectName("keyboardShortcutsDialog")
        self.setWindowTitle(f"Keyboard Shortcuts — {APP_NAME}")
        if parent is not None: self.setWindowIcon(parent.windowIcon())
        self.setModal(False)
        self.resize(700,560)

        outer=QVBoxLayout(self)
        filter_row=QHBoxLayout()
        self.search=QLineEdit(self)
        self.search.setPlaceholderText("Search commands or shortcuts")
        self.search.setClearButtonEnabled(True)
        self.search.setAccessibleName("Search keyboard shortcuts")
        self.category=ThemedComboBox(self)
        self.category.setObjectName("keyboardShortcutsMenu")
        self.category.setAccessibleName("Shortcut category")
        names=[str(group) for group,_rows in groups]
        self.category.addItems(["All"]+names)
        self.category.setCurrentIndex(0)
        filter_row.addWidget(self.search,1)
        filter_row.addWidget(QLabel("Menu:",self))
        filter_row.addWidget(self.category)
        outer.addLayout(filter_row)

        rows=[]; seen=set()
        for group,entries in groups:
            for label,action_or_sequence in entries:
                if hasattr(action_or_sequence,"shortcut"):
                    seq=action_or_sequence.shortcut()
                    shortcut=seq.toString(QKeySequence.SequenceFormat.NativeText)
                elif isinstance(action_or_sequence,QKeySequence):
                    shortcut=action_or_sequence.toString(QKeySequence.SequenceFormat.NativeText)
                else:
                    shortcut=QKeySequence(str(action_or_sequence)).toString(QKeySequence.SequenceFormat.NativeText) if action_or_sequence else ""
                clean_label=str(label).replace("&","").replace("…","").strip()
                if not shortcut or not clean_label or (clean_label,shortcut) in seen: continue
                seen.add((clean_label,shortcut))
                rows.append((str(group),clean_label,shortcut,clean_label.casefold(),_shortcut_tokens(shortcut)))
        rows.sort(key=lambda row:row[1].lower())
        self._rows=rows

        self.table=QTableWidget(len(rows),2,self)
        self.table.setAlternatingRowColors(True)
        self.table.setHorizontalHeaderLabels(["Command","Shortcut"])
        self.table.horizontalHeader().setStretchLastSection(True)
        self.table.verticalHeader().setVisible(False)
        self.table.setEditTriggers(QAbstractItemView.EditTrigger.NoEditTriggers)
        self.table.setSelectionBehavior(QAbstractItemView.SelectionBehavior.SelectRows)
        for row_index,(_group,label,shortcut,_label_search,_shortcut_search) in enumerate(rows):
            self.table.setItem(row_index,0,QTableWidgetItem(label))
            self.table.setItem(row_index,1,QTableWidgetItem(shortcut))
        self.table.resizeColumnsToContents()
        outer.addWidget(self.table,1)

        self.no_matches=QLabel("No matching shortcuts.",self)
        self.no_matches.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.no_matches.hide(); outer.addWidget(self.no_matches)

        self.search.textChanged.connect(self._apply_filter)
        self.category.currentTextChanged.connect(self._apply_filter)
        self._apply_filter()

        buttons=QDialogButtonBox(QDialogButtonBox.StandardButton.Ok,self)
        ok_button=buttons.button(QDialogButtonBox.StandardButton.Ok)
        if ok_button is not None: ok_button.setText("OK")
        buttons.accepted.connect(self.hide)
        outer.addWidget(buttons)

    def _apply_filter(self,*_):
        query=self.search.text().strip().casefold()
        selected=self.category.currentText()
        any_visible=False
        for row_index,(group,_label,_shortcut,label_search,shortcut_search) in enumerate(self._rows):
            visible=((selected=="All" or selected==group) and (not query or query in label_search or _shortcut_query_matches(query, shortcut_search)))
            self.table.setRowHidden(row_index,not visible); any_visible=any_visible or visible
        self.table.setVisible(any_visible); self.no_matches.setVisible(not any_visible)

