"""'Edit my drinks…': add, rename and delete your own presets. Variation A."""

from __future__ import annotations

from PySide6.QtCore import Qt
from PySide6.QtWidgets import QDoubleSpinBox, QHBoxLayout, QLineEdit, QPushButton, QVBoxLayout, QWidget

from ..store import Settings
from . import icons
from .onboarding import _ADialog, _label


class MyDrinksDialog(_ADialog):
    """Edits settings.my_drinks in place on Save; Cancel leaves it untouched."""

    def __init__(self, s: Settings, parent=None):
        super().__init__("Somnowl · my drinks", parent)
        self.s = s
        self.setFixedWidth(440)
        self.setAccessibleName("Edit my drinks")
        self.bar.addWidget(_label("My drinks", "title"))
        self.body.addWidget(_label("Your own presets, listed in I drank… next to the built-in ones.",
                                   "hint"))
        self.rows: list[tuple[QWidget, QLineEdit, QDoubleSpinBox]] = []
        self.list = QVBoxLayout()
        self.list.setSpacing(8)
        self.body.addLayout(self.list)
        add = QPushButton(icons.px_icon("plus"), "Add drink")
        add.clicked.connect(lambda: self.add_row("", 100).setFocus())
        self.body.addWidget(add, 0, Qt.AlignLeft)
        self.error = _label("", "danger")
        self.error.hide()
        self.body.addWidget(self.error)
        for label, mg in s.my_drinks:
            self.add_row(label, mg)

        cancel = QPushButton("Cancel")
        save = QPushButton("Save", default=True)
        cancel.clicked.connect(self.reject)
        save.clicked.connect(self.accept)
        self.foot.addWidget(cancel)
        self.foot.addWidget(save)

    def add_row(self, label: str, mg: float) -> QLineEdit:
        row = QWidget()
        h = QHBoxLayout(row)
        h.setContentsMargins(0, 0, 0, 0)
        name = QLineEdit(label, placeholderText="Name, e.g. Oat flat white")
        name.setAccessibleName("Drink name")
        amount = QDoubleSpinBox(minimum=1, maximum=1000, decimals=0, suffix=" mg", value=mg)
        amount.setAccessibleName("Caffeine")
        delete = QPushButton("Delete")
        delete.setAccessibleName(f"Delete {label}" if label else "Delete drink")
        h.addWidget(name, 1)
        h.addWidget(amount)
        h.addWidget(delete)
        item = (row, name, amount)
        self.rows.append(item)
        delete.clicked.connect(lambda: (self.rows.remove(item), row.deleteLater()))
        self.list.addWidget(row)
        return name

    def accept(self):
        presets = [[name.text().strip(), amount.value()] for _, name, amount in self.rows]
        if any(not label for label, _ in presets):
            self.error.setText("Give every drink a name, or delete the empty row.")
            self.error.show()
            return
        self.s.my_drinks = presets
        super().accept()
