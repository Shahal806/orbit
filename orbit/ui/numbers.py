"""Calculation, conversion, elapsed time and user-defined formula pages."""

from decimal import Decimal as D

from PySide6.QtCore import QSignalBlocker, Qt, QTime
from PySide6.QtWidgets import (
    QAbstractSpinBox,
    QFormLayout,
    QGridLayout,
    QLineEdit,
    QListWidget,
    QListWidgetItem,
    QPushButton,
    QSizePolicy,
    QSpinBox,
    QTimeEdit,
)

from ..dates import duration
from ..files import document, pretty
from ..maths import MathError, display, evaluate, formula, variables
from ..units import FACTORS, convert
from .clock_face import ClockFace
from .common import (
    Dialog,
    Page,
    button,
    choice,
    confirm,
    copy_button,
    field,
    label,
    line,
    load_dialog,
    menu,
    row,
    save_dialog,
)
from .icons import IconButton
from .theme import font


class ExpressionEdit(QLineEdit):
    def __init__(self):
        super().__init__()
        self.done = False
        self.setMaxLength(512)
        self.setAlignment(Qt.AlignRight)
        self.setPlaceholderText("0")
        self.setAccessibleName("Expression")
        self.setMinimumHeight(62)
        self.setSizePolicy(QSizePolicy.Ignored, QSizePolicy.Fixed)
        self.setFont(font(25, 500, True))
        self.setObjectName("expression")

    def keyPressEvent(self, e):
        if e.key() == Qt.Key_Equal:
            self.returnPressed.emit()
            return
        if e.key() == Qt.Key_Escape:
            self.clear()
            self.done = False
            return
        if (
            self.done
            and e.text()
            and e.text()[0] in "0123456789.π("
            and not e.modifiers() & Qt.ControlModifier
        ):
            self.clear()
        if e.key() not in (Qt.Key_Enter, Qt.Key_Return, Qt.Key_Shift, Qt.Key_Control):
            self.done = False
        super().keyPressEvent(e)


class Calculator(Page):
    def __init__(self, host):
        super().__init__(host, 16, 10)
        self.degrees = self.store.get("degrees", True)
        self.expr = ExpressionEdit()
        self.expr.textChanged.connect(lambda: setattr(self.expr, "done", False))
        self.expr.returnPressed.connect(self.solve)
        self.expr.textEdited.connect(self.preview)
        self.last = QPushButton()
        self.last.setObjectName("previous")
        self.last.setAccessibleName("Edit previous expression")
        self.last.clicked.connect(self.revisit)
        self.last.setSizePolicy(QSizePolicy.Ignored, QSizePolicy.Preferred)
        self.last.setEnabled(False)
        self.layout_box.addWidget(self.expr)
        bar = row(
            IconButton("tape", "Calculation history", self.show_tape),
            IconButton("clip", "Save calculation to Notes", self.clip),
            copy_button(self.copied),
            IconButton("history", "Record result in History", self.track),
            (self.last, 1),
        )
        self.layout_box.addLayout(bar)
        self.grid = QGridLayout()
        self.grid.setSpacing(9)
        self.keys = {}
        self.scientific = False
        self.short = None
        for i, key in enumerate(
            "sin cos tan mode log ln sqrt ^ π e ( ) AC ⌫ % ÷ 7 8 9 × 4 5 6 − 1 2 3 + 0 . 00 =".split()
        ):
            role = "action" if key == "=" else "soft" if i < 16 or i % 4 == 3 else ""
            b = button(
                {"sqrt": "√", "mode": "DEG" if self.degrees else "RAD"}.get(key, key),
                lambda checked=False, k=key: self.press(k),
                role,
                38,
            )
            b.setFocusPolicy(Qt.TabFocus)
            b.setFont(font(17 if i < 16 else 21))
            b.setSizePolicy(QSizePolicy.Ignored, QSizePolicy.Expanding)
            b.setMaximumHeight(104)
            b.setAccessibleName(
                {"mode": "Angle unit", "⌫": "Backspace", "AC": "Clear", "sqrt": "Square root"}.get(
                    key, key
                )
            )
            if i < 12:
                b.hide()
            b.setProperty(
                "keypad",
                "operator"
                if key in ("÷", "×", "−", "+")
                else "digit"
                if key.isdigit() or key == "."
                else "function",
            )
            self.keys[key] = b
            self.grid.addWidget(b, i // 4, i % 4)
        for key in ("abs", "exp", "!", "x²"):
            b = button(key, lambda checked=False, k=key: self.press(k), "soft", 32)
            b.setSizePolicy(QSizePolicy.Ignored, QSizePolicy.Expanding)
            b.setFocusPolicy(Qt.TabFocus)
            b.hide()
            self.keys[key] = b
        self.layout_box.addLayout(self.grid, 1)
        self.layout_box.addStretch(0)
        self.source = None

    def adapt(self):
        # Retain all keys and the readout while shrinking to a utility-sized window.
        short = self.host.height() < 640 or self.host.width() > 700
        if self.short == (short, self.scientific):
            return
        self.short = (short, self.scientific)
        # Keep numeric columns grouped. Only the function keys move.
        for b in self.keys.values():
            self.grid.removeWidget(b)
            b.hide()
        order = list(self.keys)
        if short and self.scientific:
            rows = [
                "sin cos tan log ln sqrt",
                "mode ^ AC ⌫ % ÷",
                "( ) 7 8 9 ×",
                "π e 4 5 6 −",
                "abs exp 1 2 3 +",
                "! x² 0 . 00 =",
            ]
            positions = [(k, i, j) for i, r in enumerate(rows) for j, k in enumerate(r.split())]
        else:
            keys = order[:12] + order[32:] + order[12:32] if self.scientific else order[12:32]
            positions = [(k, i // 4, i % 4) for i, k in enumerate(keys)]
        for k, i, j in positions:
            self.grid.addWidget(self.keys[k], i, j)
            self.keys[k].show()
        side = 10 if short else 16
        self.layout_box.setContentsMargins(side, side, side, side)
        self.layout_box.setSpacing(5 if short else 10)
        self.grid.setSpacing(5 if short else 9)
        self.expr.setMinimumHeight(46 if short else 62)
        self.expr.setFont(font(20 if short else 25, 500, True))
        for key in self.keys.values():
            key.setMinimumHeight(31 if short else 38)
            key.setFont(font(14 if short else 17 if key.objectName() == "soft" else 21))

    def resizeEvent(self, event):
        self.adapt()
        super().resizeEvent(event)

    def mode(self, scientific):
        self.scientific = scientific
        self.adapt()
        self.expr.setFocus()

    def revisit(self):
        if self.source:
            self.expr.setText(self.source)
            self.expr.setFocus()
            self.preview()

    def preview(self):
        self.last.setEnabled(False)
        self.last.setToolTip("")
        self.source = None
        try:
            self.last.setText("=  " + display(evaluate(self.expr.text(), degrees=self.degrees)))
        except MathError:
            self.last.setText("")

    def press(self, k):
        self.expr.setFocus()
        if k == "mode":
            self.degrees = not self.degrees
            self.keys[k].setText("DEG" if self.degrees else "RAD")
            self.store.set("degrees", self.degrees)
            self.preview()
            return
        if k == "=":
            self.solve()
            return
        if self.expr.done and k not in ("+", "−", "÷", "×", "^", "%", "⌫", "!", "x²"):
            self.expr.clear()
        self.expr.done = False
        if k == "AC":
            self.expr.clear()
        elif k == "⌫":
            self.expr.backspace()
        else:
            if k == "x²":
                k = "^2"
            if k in {"sin", "cos", "tan", "log", "ln", "sqrt", "abs", "exp"}:
                k += "("
            self.expr.insert(k)
        self.preview()

    def solve(self):
        if not self.expr.text().strip() or self.expr.done:
            return
        source = self.expr.text()
        try:
            val = evaluate(source, degrees=self.degrees)
        except MathError as err:
            self.last.setText(str(err))
            self.last.setToolTip(str(err))
            return
        self.store.calculate(source, display(val, 28), self.degrees)
        self.expr.setText(display(val))
        self.last.setText(source + "  =")
        self.last.setToolTip(source)
        self.last.setEnabled(True)
        self.source = source
        self.expr.done = True

    def copied(self):
        try:
            return display(evaluate(self.expr.text(), degrees=self.degrees))
        except MathError:
            return ""

    def track(self):
        if result := self.copied():
            self.host.history.capture(result)
        else:
            self.last.setText("Enter a calculation.")

    def clip(self):
        if not self.copied():
            self.last.setText("Enter a calculation.")
            return
        self.host.record(
            f"{self.source or self.expr.text()} = {self.copied()}",
            "Degrees" if self.degrees else "Radians",
        )

    def show_tape(self):
        dialog = Dialog(self, "Calculation history")
        dialog.resize(350, 420)
        items = QListWidget()
        items.setAccessibleName("Previous calculations")
        items.setHorizontalScrollBarPolicy(Qt.ScrollBarAlwaysOff)
        items.setTextElideMode(Qt.ElideMiddle)
        records = self.store.tape()
        for r in records:
            items.addItem(QListWidgetItem(r["text"] + "\n= " + display(D(r["result"]))))
        if not records:
            dialog.layout_box.addWidget(label("No calculations yet.", "muted"))
        else:
            items.setCurrentRow(0)
        dialog.layout_box.addWidget(items, 1)

        def use(result):
            i = items.currentRow()
            if i < 0:
                return
            r = records[i]
            self.degrees = bool(r["degrees"])
            self.keys["mode"].setText("DEG" if self.degrees else "RAD")
            self.expr.setText(r["result"] if result else r["text"])
            self.expr.done = False
            self.preview()
            dialog.accept()

        def clear():
            if confirm(dialog, "Clear all previous calculations?"):
                self.store.clear_tape()
                dialog.reject()

        items.itemActivated.connect(lambda item: use(False))
        dialog.layout_box.addLayout(
            row(
                button("Clear", clear, "flat"),
                None,
                button("Result", lambda: use(True)),
                button("Edit", lambda: use(False), "action"),
            )
        )
        dialog.exec()
        self.expr.setFocus()

    def shown(self):
        self.expr.setFocus()


class Units(Page):
    def __init__(self, host):
        super().__init__(host, 20, 14)
        self.kind = choice("Measurement", FACTORS)
        self.source = choice("From")
        self.target = choice("To")
        self.amount = field("Amount", "1")
        self.amount.setFont(font(24, 500))
        self.amount.setMinimumHeight(58)
        self.answer = label("", "result", True)
        self.answer.setTextInteractionFlags(Qt.TextSelectableByMouse)
        self.layout_box.addWidget(self.kind)
        self.layout_box.addSpacing(8)
        self.layout_box.addWidget(label("FROM", "caption"))
        self.layout_box.addLayout(row((self.amount, 3), (self.source, 2)))
        self.layout_box.addLayout(
            row(label("TO", "caption"), None, IconButton("swap", "Swap units", self.swap))
        )
        self.layout_box.addLayout(row((self.answer, 3), (self.target, 2)))
        self.layout_box.addSpacing(8)
        self.layout_box.addWidget(line())
        self.layout_box.addLayout(
            row(
                copy_button(lambda: self.result),
                IconButton("history", "Record converted value", self.track),
                None,
                button("Add to notes", self.clip, "soft"),
            )
        )
        self.others = QListWidget()
        self.others.setAccessibleName("Equivalent values in other units")
        self.others.setMinimumHeight(105)
        self.others.setHorizontalScrollBarPolicy(Qt.ScrollBarAlwaysOff)
        self.others.setAlternatingRowColors(True)
        self.others.itemClicked.connect(self.use_unit)
        self.others.itemActivated.connect(self.use_unit)
        self.layout_box.addWidget(self.others, 1)
        self.kind.currentIndexChanged.connect(self.setup)
        self.source.currentIndexChanged.connect(self.refresh)
        self.target.currentIndexChanged.connect(self.refresh)
        self.amount.textChanged.connect(self.refresh)
        self.setup()

    def setup(self):
        options = FACTORS[self.kind.currentText()]
        for i, c in enumerate((self.source, self.target)):
            with QSignalBlocker(c):
                c.clear()
                c.addItems(list(options))
                c.setCurrentIndex(i)
        self.refresh()

    def track(self):
        if self.result:
            self.host.history.capture(self.result, self.target.currentText())
        else:
            self.amount.setFocus()

    def use_unit(self, item):
        self.target.setCurrentText(item.data(Qt.UserRole))

    def swap(self):
        a, b = self.source.currentIndex(), self.target.currentIndex()
        self.source.setCurrentIndex(b)
        self.target.setCurrentIndex(a)

    def refresh(self):
        self.result = ""
        try:
            self.result = display(
                convert(
                    self.kind.currentText(),
                    self.amount.text(),
                    self.source.currentText(),
                    self.target.currentText(),
                )
            )
        except MathError:
            pass
        self.answer.setText(self.result or "—")
        self.others.clear()
        if self.result:
            for unit in FACTORS[self.kind.currentText()]:
                if unit in (self.source.currentText(), self.target.currentText()):
                    continue
                v = convert(
                    self.kind.currentText(), self.amount.text(), self.source.currentText(), unit
                )
                item = QListWidgetItem(f"{unit:<9}  {display(v, 12)}")
                item.setFont(font(14, 500, True))
                item.setData(Qt.UserRole, unit)
                self.others.addItem(item)
        self.others.setVisible(bool(self.others.count()))

    def clip(self):
        if self.result:
            self.host.record(
                self.kind.currentText(),
                f"{self.amount.text()} {self.source.currentText()} = {self.result} {self.target.currentText()}",
            )
        else:
            self.amount.setFocus()


class Clock(Page):
    def __init__(self, host):
        super().__init__(host, 20, 14)
        self.face = ClockFace(self)
        self.layout_box.addWidget(self.face, 1)
        self.start = QTimeEdit(QTime(22, 30))
        self.end = QTimeEdit(QTime(6, 15))
        self.days = QSpinBox()
        self.days.setRange(0, 999999)
        self.days.setMinimumHeight(40)
        self.days.setAccessibleName("Additional full days")
        self.layout_box.addLayout(row((label("START", "caption"), 1), (label("END", "caption"), 1)))
        self.layout_box.addLayout(row((self.start, 1), (self.end, 1)))
        for item, title in ((self.start, "Starting time"), (self.end, "Ending time")):
            item.setDisplayFormat("HH:mm:ss")
            item.setButtonSymbols(QAbstractSpinBox.NoButtons)
            item.setAccessibleName(title)
            item.setMinimumHeight(48)
            item.setAlignment(Qt.AlignCenter)
            item.setFont(font(17, 500, True))
            item.timeChanged.connect(self.refresh)
        self.days.valueChanged.connect(self.refresh)
        self.layout_box.addLayout(row(label("Additional days", "muted"), None, self.days))
        self.layout_box.addSpacing(8)
        self.layout_box.addWidget(line())
        self.answer = label("", "result", True)
        self.detail = label("", "muted", True)
        self.layout_box.addWidget(self.answer)
        self.layout_box.addWidget(self.detail)
        self.layout_box.addLayout(
            row(
                copy_button(self.answer.text),
                IconButton(
                    "history",
                    "Record duration",
                    lambda: self.host.history.capture(str(self.seconds), "s", "Elapsed time"),
                ),
                None,
                button("Add to notes", self.clip, "soft"),
            )
        )
        self.layout_box.addStretch(0)
        self.refresh()

    def refresh(self):
        start, end = (t.time().msecsSinceStartOfDay() // 1000 for t in (self.start, self.end))
        self.face.update()
        result = duration(start, end, self.days.value())
        self.seconds = result
        hours, rem = divmod(result, 3600)
        minutes, seconds = divmod(rem, 60)
        self.answer.setText(f"{hours:,} h  {minutes:02d} m  {seconds:02d} s")
        self.detail.setText(f"{result:,} seconds" + ("  ·  Overnight" if end < start else ""))

    def clip(self):
        self.host.record(
            "Elapsed time",
            f"{self.start.text()} → {self.end.text()}   +{self.days.value()} days\n{self.answer.text()}",
        )


class Formulas(Page):
    def __init__(self, host):
        super().__init__(host, 18, 10)
        self.list = choice("Saved formulas")
        self.actions = IconButton("more", "Import, export and delete", self.options)
        self.layout_box.addLayout(
            row((self.list, 1), IconButton("add", "New formula", self.new), self.actions)
        )
        self.name = field("Name", limit=64)
        self.expr = field("Expression", limit=512)
        self.expr.setFont(font(15, 500, True))
        self.layout_box.addWidget(self.name)
        self.layout_box.addWidget(self.expr)
        self.inputs = {}
        self.form = QFormLayout()
        self.form.setFieldGrowthPolicy(QFormLayout.AllNonFixedFieldsGrow)
        self.form.setVerticalSpacing(8)
        self.form.setHorizontalSpacing(12)
        self.layout_box.addLayout(self.form)
        self.layout_box.addWidget(line())
        self.answer = label("", "result", True)
        self.message = label("", "muted", True)
        self.angle = button("DEG", self.toggle, "soft", 36)
        self.track = IconButton(
            "history",
            "Record result in History",
            lambda: self.host.history.capture(self.answer.text(), name=self.name.text()),
        )
        self.layout_box.addLayout(
            row(
                (self.answer, 1),
                copy_button(lambda: self.answer.text() if self.valid else ""),
                self.track,
                self.angle,
            )
        )
        self.layout_box.addWidget(self.message)
        self.savebtn = button("Save", self.save, "action")
        self.clipbtn = button("Add to notes", self.clip, "soft")
        self.layout_box.addLayout(row((self.clipbtn, 1), (self.savebtn, 1)))
        self.layout_box.addStretch()
        self.list.currentIndexChanged.connect(self.pick)
        self.name.textEdited.connect(self.changed)
        self.expr.textChanged.connect(self.fields)
        self.dirty = False
        self.load()

    def load(self, fid=None, draft=None):
        self.forms = self.store.formulas()
        with QSignalBlocker(self.list):
            self.list.clear()
            self.list.addItem("New formula", None)
            for i, f in self.forms.items():
                self.list.addItem(f["name"], i)
            self.list.setCurrentIndex(self.list.findData(fid) if fid is not None else 0)
        self.fid = fid
        info = draft or self.forms.get(fid, {})
        self.name.setText(info.get("name", ""))
        self.angle.setText("DEG" if info.get("degrees", True) else "RAD")
        with QSignalBlocker(self.expr):
            self.expr.setText(info.get("expression", ""))
        self.fields(values=info.get("values", []))
        self.dirty = bool(draft)

    def discard(self):
        return not self.dirty or confirm(self, "Discard the unsaved changes to this formula?")

    def pick(self, index):
        fid = self.list.currentData()
        if self.discard():
            self.load(fid)
        else:
            with QSignalBlocker(self.list):
                self.list.setCurrentIndex(self.list.findData(self.fid) if self.fid else 0)

    def new(self):
        if self.discard():
            self.load()
            self.name.setFocus()

    def fields(self, *_, values=None):
        old = {k: w.text() for k, w in self.inputs.items()}
        while self.form.rowCount():
            self.form.removeRow(0)
        self.inputs = {}
        try:
            names = variables(self.expr.text())
        except MathError:
            names = []
        for i, name in enumerate(names):
            text = (
                str(values[i])
                if values is not None and i < len(values)
                else "1"
                if values is not None
                else old.get(name, "1")
            )
            inp = field(name, text, 80)
            inp.textChanged.connect(self.changed)
            self.inputs[name] = inp
            title = label(name.replace("_", " "), "muted")
            title.setToolTip(name)
            title.setMaximumWidth(127)
            title.setText(title.fontMetrics().elidedText(title.text(), Qt.ElideRight, 124))
            self.form.addRow(title, inp)
        self.changed()

    def changed(self):
        self.dirty = True
        try:
            result = evaluate(
                self.expr.text(),
                {key: v.text() for key, v in self.inputs.items()},
                self.angle.text() == "DEG",
            )
            self.answer.setText(display(result))
            self.message.clear()
            self.valid = True
        except MathError as e:
            self.answer.setText("—")
            self.message.setText(str(e) if self.expr.text() else "")
            self.valid = False
        self.track.setEnabled(self.valid)
        self.clipbtn.setEnabled(self.valid)
        self.savebtn.setEnabled(self.valid and bool(self.name.text().strip()))

    def toggle(self):
        self.angle.setText("RAD" if self.angle.text() == "DEG" else "DEG")
        self.changed()

    def data(self):
        return formula(
            dict(
                version=1,
                name=self.name.text(),
                expression=self.expr.text(),
                degrees=self.angle.text() == "DEG",
                values=[w.text() for w in self.inputs.values()],
            )
        )

    def save(self):
        try:
            key = self.store.save_formula(self.fid, self.data())
            self.load(key)
            self.message.setText("Saved")
        except MathError as e:
            self.message.setText(str(e))

    def clip(self):
        summary = "\n".join(f"{k} = {v.text()}" for k, v in self.inputs.items())
        self.host.record(
            self.name.text() or "Formula", f"{self.expr.text()} = {self.answer.text()}\n{summary}"
        )

    def options(self):
        actions = [("Import formula…", self.read), ("Export formula…", self.export)]
        if self.fid:
            actions.extend([None, ("Delete formula…", self.remove)])
        menu(self.actions, actions)

    def read(self):
        if self.discard():
            load_dialog(
                self,
                "Formula (*.json)",
                lambda text, path: self.load(draft=formula(document(text))),
                16384,
            )

    def export(self):
        try:
            save_dialog(self, "Orbit-formula.json", pretty(**self.data()))
        except MathError as e:
            self.message.setText(str(e))

    def remove(self):
        if self.fid and confirm(self, "Delete this saved formula?"):
            self.store.delete_formula(self.fid)
            self.load()
