"""Ravana OS app kit: the shared look and controls of the Ravana system apps.

One flat surface, a headline that says how things are, rows parted by a line.
Controls are drawn as vectors, so they stay sharp at every display scale.
Follows the desktop's day/night look and its animation speed.
"""
from __future__ import annotations

import contextlib
import gettext
import locale
import json
import math
import sys
from pathlib import Path

from PyQt6.QtCore import (
    QEasingCurve, QObject, QPointF, QProcess, QRectF, QSize, Qt, QVariantAnimation, pyqtSignal,
)
from PyQt6.QtGui import QColor, QFont, QGuiApplication, QIcon, QPainter, QPainterPath, QPen
from PyQt6.QtWidgets import (
    QAbstractButton, QApplication, QButtonGroup, QHBoxLayout, QLabel, QMainWindow, QMenu,
    QPushButton, QScrollArea, QSizePolicy, QStyle, QVBoxLayout, QWidget,
)

LOGO_PATH = "/usr/share/icons/hicolor/256x256/apps/ravana-os.png"
INSET = 10  # leaves room for the focus ring around text

DARK = {
    "bg": "#17171A", "field": "#232327", "press": "#2D2D32", "line": "#2D2D32", "text": "#F4F4F6", "muted": "#A6A6AF",
    "off": "#46464E", "accent": "#D91F42", "accent_hi": "#E8314F", "link": "#FF6E87", "mark": "#F0405E",
    "calm": "#5B5B66", "ok": "#F4F4F6", "warn": "#FBBF24",
}
LIGHT = {
    "bg": "#FFFFFF", "field": "#F1F1F4", "press": "#DEDEE3", "line": "#DEDEE3", "text": "#18181B", "muted": "#585861",
    "off": "#B9B9C2", "accent": "#C81E3C", "accent_hi": "#B01833", "link": "#B51935", "mark": "#C81E3C",
    "calm": "#A9A9B3", "ok": "#18181B", "warn": "#8A4B00",
}
colors = dict(DARK)


_words = gettext.translation("ravana-os", "/usr/share/locale", fallback=True)  # English when there is none yet


def tr(text: str) -> str:
    """The text in the user's language. The controls below call this for every text they get."""
    return _words.gettext(text) if text else ""


def c(name: str) -> QColor:
    return QColor(colors[name])


def stylesheet() -> str:
    return """
* { font-family: "Inter", "Noto Sans", sans-serif; font-size: 13px; color: %(text)s; }
QMainWindow, QWidget#Page, QScrollArea, QDialog { background: %(bg)s; border: none; }
QLabel { background: transparent; }
QLabel#Title { font-size: 34px; font-weight: 600; letter-spacing: -0.8px; }
QLabel#Header { font-size: 14px; font-weight: 600; color: %(muted)s; }
QLabel#RowTitle { font-size: 15px; font-weight: 500; }
QLabel#Muted { font-size: 14px; color: %(muted)s; }
QLabel#Small { font-size: 13px; color: %(muted)s; }
QLabel#Status { font-size: 15px; color: %(muted)s; }
QLabel#Status[tone="warn"] { color: %(warn)s; }
QPushButton { background: %(field)s; border: 2px solid transparent; border-radius: 20px;
    padding: 0 18px; min-height: 36px; font-size: 14px; font-weight: 600; }
QPushButton:hover, QPushButton:pressed { background: %(press)s; }
QPushButton:focus { border-color: %(link)s; }
QPushButton:disabled { color: %(muted)s; background: %(field)s; }
QPushButton#Primary { background: %(accent)s; color: #FFFFFF; }
QPushButton#Primary:hover { background: %(accent_hi)s; }
QPushButton#Primary:focus { border-color: %(text)s; }
QPushButton#Primary:disabled { background: %(field)s; color: %(muted)s; }
QPushButton#Plain { background: transparent; color: %(link)s; padding: 0 8px; }
QPushButton#Plain:hover { background: %(field)s; }
QPushButton#Plain:disabled { color: %(muted)s; }
QPushButton#Segment { background: transparent; color: %(text)s; border-radius: 18px; padding: 0 14px; min-height: 32px; }
QPushButton#Segment:hover { background: transparent; }
QPushButton#Segment:checked { color: %(bg)s; }
QPushButton#Segment:disabled { color: %(muted)s; background: transparent; }
QPushButton#Segment:checked:disabled { color: %(bg)s; }
QPushButton::menu-indicator { image: none; width: 0; }
QLineEdit { background: %(field)s; border: 2px solid transparent; border-radius: 12px; padding: 0 12px; min-height: 36px; font-size: 14px;
    selection-background-color: %(accent)s; selection-color: #FFFFFF; }
QLineEdit:focus { border-color: %(link)s; }
QPlainTextEdit { background: %(field)s; color: %(muted)s; border: none; border-radius: 12px; padding: 10px;
    font-family: "JetBrains Mono", monospace; font-size: 12px; selection-background-color: %(accent)s; }
QMenu { background: %(field)s; border: 1px solid %(line)s; border-radius: 10px; padding: 5px; }
QMenu::item { padding: 7px 22px 7px 12px; border-radius: 6px; }
QMenu::item:selected { background: %(accent)s; color: #FFFFFF; }
QScrollBar:vertical { background: transparent; width: 10px; margin: 2px; }
QScrollBar::handle:vertical { background: %(off)s; border-radius: 3px; min-height: 32px; }
QScrollBar::add-line:vertical, QScrollBar::sub-line:vertical { height: 0; }
QScrollBar::add-page:vertical, QScrollBar::sub-page:vertical { background: transparent; }
""" % colors


# ---- Geometry ---------------------------------------------------------------

def smooth_rect(rect: QRectF, radius: float, smoothing: float = 0.6) -> QPainterPath:
    """Rounded rectangle whose curvature eases in and out instead of jumping."""
    w, h = rect.width(), rect.height()
    r = min(radius, min(w, h) / 2)
    reach = min((1 + smoothing) * r, min(w, h) / 2)
    s = max(0.0, reach / r - 1) if r else 0.0
    arc = 90 * (1 - s)
    chord = math.sin(math.radians(arc / 2)) * r * math.sqrt(2)
    leg = r * math.tan(math.radians((90 - arc) / 4))
    cc = leg * math.cos(math.radians(45 * s))
    d = cc * math.tan(math.radians(45 * s))
    b = (reach - chord - cc - d) / 3
    a = 2 * b
    k = 4 / 3 * math.tan(math.radians(arc / 4)) * r  # cubic handle of the middle arc
    th = math.radians(45 * s)
    hx, hy = k * math.cos(th), k * math.sin(th)
    # one corner, walking right then down: offsets from its start point
    pts = [(a, 0), (a + b, 0), (a + b + cc, d)]
    p0 = pts[-1]
    p1 = (p0[0] + chord, p0[1] + chord)
    pts += [(p0[0] + hx, p0[1] + hy), (p1[0] - hy, p1[1] - hx), p1]
    pts += [(p1[0] + d, p1[1] + cc), (p1[0] + d, p1[1] + b + cc), (p1[0] + d, p1[1] + a + b + cc)]

    path = QPainterPath(QPointF(rect.left() + reach, rect.top()))
    starts = [(rect.right() - reach, rect.top(), 1, 0), (rect.right(), rect.bottom() - reach, 0, 1),
              (rect.left() + reach, rect.bottom(), -1, 0), (rect.left(), rect.top() + reach, 0, -1)]
    for x, y, dx, dy in starts:
        path.lineTo(x, y)
        q = [QPointF(x + px * dx - py * dy, y + px * dy + py * dx) for px, py in pts]
        for i in range(0, 9, 3):
            path.cubicTo(q[i], q[i + 1], q[i + 2])
    path.closeSubpath()
    return path


def animation_ms(widget: QWidget, ms: int) -> int:
    """0 when the desktop has animations switched off."""
    return ms if widget.style().styleHint(QStyle.StyleHint.SH_Widget_Animation_Duration, None, widget) else 0


class Tween(QVariantAnimation):
    """A float that glides to its target and repaints its widget."""

    def __init__(self, widget: QWidget, value: float = 0.0, ms: int = 180) -> None:
        super().__init__(widget)
        self.now, self._ms, self._w = value, ms, widget
        self.setEasingCurve(QEasingCurve.Type.OutCubic)
        self.valueChanged.connect(self._step)

    def _step(self, value) -> None:
        self.now = float(value)
        self._w.update()

    def to(self, target: float) -> None:
        self.stop()
        ms = animation_ms(self._w, self._ms) if self._w.isVisible() else 0
        if not ms:
            self._step(target)
            return
        self.setDuration(ms)
        self.setStartValue(float(self.now))
        self.setEndValue(float(target))
        self.start()


# ---- Line glyphs on a 24-unit grid ------------------------------------------

def _glyph(name: str) -> QPainterPath:
    p = QPainterPath()
    if name == "core":
        for i, (x, y) in enumerate([(4, 17), (3, 7), (8, 11), (12, 4), (16, 11), (21, 7), (20, 17)]):
            p.lineTo(x, y) if i else p.moveTo(x, y)
        p.closeSubpath()
        p.moveTo(5, 20.5); p.lineTo(19, 20.5)
    elif name == "package":
        for i, (x, y) in enumerate([(12, 3), (20, 7.4), (20, 16.6), (12, 21), (4, 16.6), (4, 7.4)]):
            p.lineTo(x, y) if i else p.moveTo(x, y)
        p.closeSubpath()
        p.moveTo(4, 7.4); p.lineTo(12, 12); p.lineTo(20, 7.4)
        p.moveTo(12, 12); p.lineTo(12, 21)
    elif name == "apps":
        for x, y in ((4, 4), (13.5, 4), (4, 13.5), (13.5, 13.5)):
            p.addPath(smooth_rect(QRectF(x, y, 6.5, 6.5), 1.8))
    elif name == "clock":
        p.addEllipse(QRectF(3.5, 3.5, 17, 17))
        p.moveTo(12, 7.5); p.lineTo(12, 12); p.lineTo(15.2, 14)
    elif name == "pause":
        p.addEllipse(QRectF(3.5, 3.5, 17, 17))
        p.moveTo(10, 9); p.lineTo(10, 15); p.moveTo(14, 9); p.lineTo(14, 15)
    elif name == "shield":
        p.moveTo(12, 3); p.lineTo(19.5, 6)
        p.lineTo(19.5, 11.5); p.cubicTo(19.5, 16, 16.5, 19.4, 12, 21)
        p.cubicTo(7.5, 19.4, 4.5, 16, 4.5, 11.5); p.lineTo(4.5, 6); p.closeSubpath()
        p.moveTo(8.8, 12); p.lineTo(11.2, 14.4); p.lineTo(15.4, 9.8)
    elif name == "lock":
        p.addPath(smooth_rect(QRectF(4.5, 10.5, 15, 10.5), 2.6))
        p.moveTo(8, 10.5); p.lineTo(8, 7.5); p.arcTo(QRectF(8, 3.5, 8, 8), 180, -180); p.lineTo(16, 10.5)
    elif name == "wifi":
        for r in (4.6, 9.2, 13.8):
            box = QRectF(12 - r, 19 - r, 2 * r, 2 * r)
            p.arcMoveTo(box, 45); p.arcTo(box, 45, 90)
        p.moveTo(12, 19); p.lineTo(12, 19.01)
    elif name == "bolt":
        for i, (x, y) in enumerate([(13, 3), (5, 13.6), (11.4, 13.6), (11, 21), (19, 10.4), (12.6, 10.4)]):
            p.lineTo(x, y) if i else p.moveTo(x, y)
        p.closeSubpath()
    elif name == "call":
        p.addPath(smooth_rect(QRectF(3, 6.5, 12.5, 11), 2.6))
        p.moveTo(15.5, 11); p.lineTo(21, 8); p.lineTo(21, 16); p.lineTo(15.5, 13)
    elif name == "globe":
        p.addEllipse(QRectF(3.5, 3.5, 17, 17))
        p.addEllipse(QRectF(8.2, 3.5, 7.6, 17))
        p.moveTo(3.5, 12); p.lineTo(20.5, 12)
    elif name == "save":  # a clock hand turning back
        p.moveTo(4.2, 9.2); p.arcTo(QRectF(3.5, 3.5, 17, 17), 160, -330)
        p.moveTo(4, 4.4); p.lineTo(4, 9.4); p.lineTo(9, 9.4)
        p.moveTo(12, 8); p.lineTo(12, 12.4); p.lineTo(15, 14)
    elif name == "check":
        p.moveTo(5, 12.5); p.lineTo(10, 17.5); p.lineTo(19.5, 7)
    return p


def draw_glyph(painter: QPainter, name: str, rect: QRectF, color: QColor, width: float = 1.7) -> None:
    painter.save()
    painter.translate(rect.topLeft())
    painter.scale(rect.width() / 24, rect.height() / 24)
    pen = QPen(color, width, Qt.PenStyle.SolidLine, Qt.PenCapStyle.RoundCap, Qt.PenJoinStyle.RoundJoin)
    painter.setPen(pen)
    painter.setBrush(Qt.BrushStyle.NoBrush)
    painter.drawPath(_glyph(name))
    painter.restore()


def _painter(widget: QWidget) -> QPainter:
    p = QPainter(widget)
    p.setRenderHint(QPainter.RenderHint.Antialiasing)
    p.setPen(Qt.PenStyle.NoPen)
    return p


# ---- Controls ---------------------------------------------------------------

class Glyph(QWidget):
    def __init__(self, name: str) -> None:
        super().__init__()
        self._name = name
        self.setFixedSize(22, 22)

    def paintEvent(self, _event) -> None:
        draw_glyph(_painter(self), self._name, QRectF(self.rect()), c("muted"))


class Bars(QWidget):
    """Recent delays, newest on the right. Long ones and lost ones are crimson."""

    def __init__(self, count: int) -> None:
        super().__init__()
        self.setFixedSize(300, 72)
        self._values: list[float | None] = []
        self._count, self._limit = count, 0.0

    def show_values(self, values: list[float | None], limit: float) -> None:
        self._values, self._limit = values[-self._count:], limit
        self.update()

    def paintEvent(self, _event) -> None:
        p = _painter(self)
        step = self.width() / self._count
        w = step - 4
        top = max([self._limit, *(v for v in self._values if v is not None)] or [1]) or 1
        for i in range(self._count):
            j = i - (self._count - len(self._values))
            if j < 0:
                h, tone = 6.0, "line"
            else:
                v = self._values[j]
                late = v is None or v > self._limit
                h, tone = self.height() if v is None else max(8.0, self.height() * v / top), "mark" if late else "calm"
            p.setBrush(c(tone))
            p.drawRoundedRect(QRectF(i * step + 2, self.height() - h, w, h), 3, 3)


class Switch(QAbstractButton):
    def __init__(self, name: str) -> None:
        super().__init__()
        self.setCheckable(True)
        self.setAccessibleName(tr(name))
        self.setCursor(Qt.CursorShape.PointingHandCursor)
        self.setFixedSize(60, 40)
        self._pos = Tween(self)
        self.toggled.connect(lambda on: self._pos.to(1.0 if on else 0.0))

    def paintEvent(self, _event) -> None:
        p = _painter(self)
        if not self.isEnabled():
            p.setOpacity(0.5)
        t = self._pos.now
        track = QRectF(4, 4, 52, 32)
        off, on = c("off"), c("accent")
        p.setBrush(QColor.fromRgbF(*(a + (b - a) * t for a, b in zip(off.getRgbF()[:3], on.getRgbF()[:3]))))
        p.drawRoundedRect(track, 16, 16)
        p.setBrush(QColor("#FFFFFF"))
        p.drawEllipse(QRectF(track.left() + 2 + 20 * t, track.top() + 2, 28, 28))
        if self.hasFocus():
            p.setBrush(Qt.BrushStyle.NoBrush)
            p.setPen(QPen(c("link"), 2))
            p.drawRoundedRect(QRectF(self.rect()).adjusted(1, 1, -1, -1), 19, 19)


class Segmented(QWidget):
    chosen = pyqtSignal(str)

    def __init__(self, name: str, options: list[tuple[str, str]], wide: bool = False) -> None:
        super().__init__()
        name = tr(name)
        self.setAccessibleName(name)
        self.setSizePolicy(QSizePolicy.Policy.Expanding if wide else QSizePolicy.Policy.Maximum, QSizePolicy.Policy.Fixed)
        self._x, self._w = Tween(self), Tween(self)
        self._buttons: dict[str, QPushButton] = {}
        group = QButtonGroup(self)
        lay = QHBoxLayout(self)
        lay.setContentsMargins(4, 4, 4, 4)
        lay.setSpacing(0)
        for key, label in options:
            label = tr(label)
            b = QPushButton(label)
            b.setObjectName("Segment")
            b.setCheckable(True)
            b.setAccessibleName(f"{name}: {label}")
            b.clicked.connect(lambda _on, k=key: self._pick(k))
            group.addButton(b)
            lay.addWidget(b, int(wide))
            self._buttons[key] = b

    def _pick(self, key: str) -> None:
        self._slide()
        self.chosen.emit(key)

    def select(self, key: str) -> None:
        if key in self._buttons:
            self._buttons[key].setChecked(True)
            self._slide()

    def _slide(self) -> None:
        b = next((b for b in self._buttons.values() if b.isChecked()), None)
        if b:
            self._x.to(b.x())
            self._w.to(b.width())

    def resizeEvent(self, event) -> None:
        super().resizeEvent(event)
        b = next((b for b in self._buttons.values() if b.isChecked()), None)
        if b:
            self._x.stop(); self._w.stop()
            self._x.now, self._w.now = b.x(), b.width()

    def paintEvent(self, _event) -> None:
        p = _painter(self)
        p.setBrush(c("field"))
        p.drawRoundedRect(QRectF(self.rect()), self.height() / 2, self.height() / 2)
        if self._w.now:
            h = self.height() - 8
            p.setBrush(c("text" if self.isEnabled() else "muted"))
            p.drawRoundedRect(QRectF(self._x.now, 4, self._w.now, h), h / 2, h / 2)


class Progress(QWidget):
    def __init__(self) -> None:
        super().__init__()
        self.setFixedHeight(6)
        self.setAccessibleName(tr("Progress"))
        self._v = Tween(self, ms=350)

    def set(self, percent: int) -> None:
        self._v.to(max(0, min(100, percent)) / 100)

    def paintEvent(self, _event) -> None:
        p = _painter(self)
        r = QRectF(self.rect())
        p.setBrush(c("field"))
        p.drawRoundedRect(r, 3, 3)
        if self._v.now > 0:
            r.setWidth(max(6.0, r.width() * self._v.now))
            p.setBrush(c("accent"))
            p.drawRoundedRect(r, 3, 3)


class Check(QWidget):
    """Selection tick for a pick-one list."""

    def __init__(self) -> None:
        super().__init__()
        self.setFixedSize(20, 20)
        self.on = False

    def paintEvent(self, _event) -> None:
        if self.on:
            draw_glyph(_painter(self), "check", QRectF(self.rect()), c("link"), 2.4)


def label(text: str = "", role: str = "Muted", wrap: bool = False) -> QLabel:
    w = QLabel(tr(text))
    w.setObjectName(role)
    w.setTextFormat(Qt.TextFormat.PlainText)  # text can come from the network
    w.setWordWrap(wrap)
    return w


def button(text: str, role: str = "", on_click=None) -> QPushButton:
    b = QPushButton(tr(text))
    b.setObjectName(role)
    b.setCursor(Qt.CursorShape.PointingHandCursor)
    if on_click:
        b.clicked.connect(lambda _checked=False: on_click())
    return b


def menu_button(text: str, items: list[tuple[str, object]]) -> QPushButton:
    b = button(text)
    menu = QMenu(b)
    menu.setWindowFlags(menu.windowFlags() | Qt.WindowType.FramelessWindowHint | Qt.WindowType.NoDropShadowWindowHint)
    menu.setAttribute(Qt.WidgetAttribute.WA_TranslucentBackground)
    for title, action in items:
        menu.addAction(tr(title), action)
    b.setMenu(menu)
    return b


class Row(QWidget):
    def __init__(self, title: str, detail: str = "", glyph: str = "", trailing: list[QWidget] | None = None) -> None:
        super().__init__()
        self.divider = False
        lay = QHBoxLayout(self)
        lay.setContentsMargins(INSET, 13, INSET, 13)
        lay.setSpacing(16)
        if glyph:
            lay.addWidget(Glyph(glyph), 0, Qt.AlignmentFlag.AlignVCenter)
        col = QVBoxLayout()
        col.setSpacing(2)
        self.title = label(title, "RowTitle")
        self.detail = label(detail, wrap=True)
        self.detail.setVisible(bool(detail))
        col.addStretch(1)
        col.addWidget(self.title)
        col.addWidget(self.detail)
        col.addStretch(1)
        lay.addLayout(col, 1)
        for w in trailing or []:
            lay.addWidget(w, 0, Qt.AlignmentFlag.AlignVCenter)
        self.setMinimumHeight(68)

    def set_detail(self, text: str) -> None:
        self.detail.setText(tr(text))
        self.detail.setVisible(bool(text))

    def paintEvent(self, _event) -> None:
        if self.divider:
            QPainter(self).fillRect(QRectF(INSET, 0, self.width() - 2 * INSET, 1), c("line"))


class Choice(QAbstractButton):
    """A whole-row radio button: title, detail, and a tick when selected."""

    def __init__(self, title: str, detail: str) -> None:
        super().__init__()
        self.setCheckable(True)
        self.setAutoExclusive(True)
        self.setAccessibleName(tr(title))
        self.setAccessibleDescription(tr(detail))
        self.setCursor(Qt.CursorShape.PointingHandCursor)
        self.divider = False
        self._tick = Check()
        self._row = Row(title, detail, trailing=[self._tick])
        self._row.setAttribute(Qt.WidgetAttribute.WA_TransparentForMouseEvents)
        lay = QVBoxLayout(self)
        lay.setContentsMargins(0, 0, 0, 0)
        lay.addWidget(self._row)
        self.toggled.connect(self._mark)

    def _mark(self, on: bool) -> None:
        self._tick.on = on
        self._tick.update()

    def sizeHint(self) -> QSize:
        return self._row.sizeHint()

    def paintEvent(self, _event) -> None:
        self._row.divider = self.divider
        if self.hasFocus():
            p = _painter(self)
            p.setPen(QPen(c("link"), 2))
            p.drawPath(smooth_rect(QRectF(self.rect()).adjusted(1, 5, -1, -5), 12))


class Group(QWidget):
    """Rows parted by a line, with an optional header above and note below."""

    def __init__(self, header: str = "", note: str = "") -> None:
        super().__init__()
        outer = QVBoxLayout(self)
        outer.setContentsMargins(0, 0, 0, 0)
        outer.setSpacing(7)
        if header:
            h = label(header, "Header")
            h.setContentsMargins(INSET, 0, INSET, 0)
            outer.addWidget(h)
        self._surface = QWidget()
        self.rows = QVBoxLayout(self._surface)
        self.rows.setContentsMargins(0, 0, 0, 0)
        self.rows.setSpacing(0)
        outer.addWidget(self._surface)
        self.note = label(note, wrap=True)
        self.note.setContentsMargins(INSET, 4, INSET, 0)
        self.note.setVisible(bool(note))
        outer.addWidget(self.note)

    def add(self, *rows: QWidget) -> "Group":
        for r in rows:
            r.divider = True
            self.rows.addWidget(r)
        return self


# ---- Window and backend -----------------------------------------------------

class Window(QMainWindow):
    def __init__(self, title: str, size: tuple[int, int]) -> None:
        super().__init__()
        self.setWindowTitle(tr(title))
        self.resize(*size)
        self.setMinimumSize(600, 480)
        if Path(LOGO_PATH).exists():
            self.setWindowIcon(QIcon(LOGO_PATH))

        page = QWidget()
        page.setObjectName("Page")
        self.setCentralWidget(page)
        lay = QVBoxLayout(page)
        lay.setContentsMargins(0, 0, 0, 0)
        scroll = QScrollArea()
        scroll.setWidgetResizable(True)
        scroll.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        lay.addWidget(scroll)
        holder = QWidget()
        holder.setObjectName("Page")
        hl = QHBoxLayout(holder)
        hl.setContentsMargins(22, 12, 22, 24)
        column = QWidget()
        column.setMaximumWidth(720)
        hl.addWidget(column)
        self.body = QVBoxLayout(column)
        self.body.setContentsMargins(0, 0, 0, 0)
        self.body.setSpacing(22)
        scroll.setWidget(holder)

        head = QHBoxLayout()
        head.setContentsMargins(INSET, 0, INSET, 0)
        head.setSpacing(24)
        col = QVBoxLayout()
        col.setSpacing(2)
        self.title = label(title, "Title")  # apps put the current state here
        self.status = label("", "Status", wrap=True)
        col.addStretch(1)
        col.addWidget(self.title)
        col.addWidget(self.status)
        col.addStretch(1)
        head.addLayout(col, 1)
        self.toolbar = QHBoxLayout()
        self.toolbar.setSpacing(8)
        head.addLayout(self.toolbar)
        self.body.addLayout(head)

    def set_status(self, headline: str, text: str = "", tone: str = "") -> None:
        self.title.setText(tr(headline))
        self.status.setText(tr(text))
        self.status.setVisible(bool(text))
        self.status.setProperty("tone", tone)
        self.status.style().unpolish(self.status)
        self.status.style().polish(self.status)


class Backend(QObject):
    """Runs a Ravana backend command, as root through polkit when asked to."""

    received = pyqtSignal(dict)  # one JSON object per output line
    printed = pyqtSignal(str)  # any other output line
    finished = pyqtSignal(int)

    def __init__(self, parent: QObject, program: str) -> None:
        super().__init__(parent)
        self._program, self._buf = program, b""
        self._proc = QProcess(self)
        self._proc.setProcessChannelMode(QProcess.ProcessChannelMode.MergedChannels)
        self._proc.readyReadStandardOutput.connect(lambda: self._read())
        self._proc.finished.connect(self._done)
        self._proc.errorOccurred.connect(self._failed)

    @property
    def running(self) -> bool:
        return self._proc.state() != QProcess.ProcessState.NotRunning

    def start(self, args: list[str], root: bool = False) -> None:
        self._buf = b""
        if root:
            self._proc.start("/usr/bin/pkexec", [self._program, *args])
        else:
            self._proc.start(self._program, args)

    def cancel(self) -> None:
        # A root process ignores our signals, so ask it over stdin instead
        self._proc.write(b"cancel\n")

    def stop(self) -> None:
        """Cancel and wait briefly, for closing the window."""
        if self.running:
            self.cancel()
            self._proc.waitForFinished(3000)

    def end(self) -> None:
        """End a command that only reads, such as ping."""
        self._proc.terminate()
        self._proc.waitForFinished(500)

    def _read(self, flush: bool = False) -> None:
        self._buf += bytes(self._proc.readAllStandardOutput())
        *lines, self._buf = self._buf.split(b"\n")
        if flush and self._buf:
            lines.append(self._buf)
            self._buf = b""
        for raw in lines:
            line = raw.decode("utf-8", errors="replace").strip()
            if not line:
                continue
            try:
                data = json.loads(line)
            except json.JSONDecodeError:
                data = None
            if isinstance(data, dict):
                self.received.emit(data)
            else:
                self.printed.emit(line)

    def _done(self, code: int, status) -> None:
        self._read(flush=True)
        self.finished.emit(code if status == QProcess.ExitStatus.NormalExit else -1)

    def _failed(self, error) -> None:
        if error == QProcess.ProcessError.FailedToStart:  # no finished signal follows
            self.finished.emit(-1)


def run_app(name: str, desktop_file: str, window: type[Window]) -> int:
    with contextlib.suppress(locale.Error):
        locale.setlocale(locale.LC_TIME, "")  # month and day names
    app = QApplication(sys.argv)
    app.setApplicationName(tr(name))
    app.setDesktopFileName(desktop_file)
    font = QFont("Inter")
    font.setPixelSize(13)
    app.setFont(font)
    hints = QGuiApplication.styleHints()

    def retheme() -> None:
        colors.update(LIGHT if hints.colorScheme() == Qt.ColorScheme.Light else DARK)
        app.setStyleSheet(stylesheet())

    retheme()
    hints.colorSchemeChanged.connect(retheme)
    win = window()
    win.show()
    return app.exec()
