"""Widgets con estilo propio para el configurador del Cyclone 2."""
import math
import c2lib as L

from PySide6.QtCore import (Qt, QRectF, QPointF, QTimer, Signal, Property,
                            QPropertyAnimation, QEasingCurve, QSize)
from PySide6.QtGui import (QPainter, QPainterPath, QColor, QPen, QBrush, QFont,
                           QLinearGradient, QRadialGradient, QTransform)
from PySide6.QtWidgets import (QWidget, QFrame, QLabel, QVBoxLayout, QHBoxLayout,
                               QPushButton, QButtonGroup, QSlider, QAbstractButton)

ACCENT = QColor("#E5484D")
ACCENT_SOFT = QColor(229, 72, 77, 90)
TEXT = QColor("#ECECF1")
MUTED = QColor("#9B9BAA")
FONT = "Inter"

QSS = """
* { font-family: Inter, 'Noto Sans', sans-serif; font-size: 13px; color: #ECECF1; }
QToolTip { background: #1d1d26; color: #ECECF1; border: 1px solid #3a3a48; padding: 6px; border-radius: 6px; }
QFrame#card { background: rgba(17, 17, 25, 0.80); border: 1px solid rgba(255,255,255,0.07); border-radius: 14px; }
QFrame#card[focused="true"] { border: 1px solid rgba(229,72,77,0.65); }
QLabel#cardTitle { font-size: 12px; font-weight: 700; letter-spacing: 1.5px; color: #FFFFFF; }
QLabel#cardIcon { color: #E5484D; font-size: 15px; font-weight: 700; }
QLabel#muted { color: #9B9BAA; font-size: 12px; }
QLabel#small { color: #C9C9D4; font-size: 12px; }
QPushButton { background: rgba(255,255,255,0.07); border: 1px solid rgba(255,255,255,0.09);
              border-radius: 8px; padding: 6px 14px; }
QPushButton:hover { background: rgba(255,255,255,0.13); }
QPushButton:pressed { background: rgba(255,255,255,0.18); }
QPushButton:checked { background: #E5484D; border-color: #E5484D; color: #fff; font-weight: 600; }
QPushButton:disabled { color: #5d5d6a; background: rgba(255,255,255,0.03); }
QPushButton#primary { background: #E5484D; border-color: #E5484D; color: #fff; font-weight: 700; padding: 8px 22px; }
QPushButton#primary:hover { background: #F0595E; }
QPushButton#primary:disabled { background: rgba(229,72,77,0.25); border-color: transparent; color: rgba(255,255,255,0.45); }
QPushButton#ghost { background: transparent; border: none; padding: 6px 10px; }
QPushButton#ghost:hover { background: rgba(255,255,255,0.08); }
QPushButton#tab { background: transparent; border: none; border-radius: 0; padding: 10px 18px;
                  color: #A9A9B8; font-weight: 600; border-bottom: 2px solid transparent; }
QPushButton#tab:hover { color: #fff; }
QPushButton#tab:checked { color: #fff; border-bottom: 2px solid #E5484D; background: rgba(229,72,77,0.10); }
QPushButton#round { border-radius: 16px; min-width: 32px; max-width: 32px; min-height: 32px; max-height: 32px; padding: 0; font-weight: 700; }
QSlider::groove:horizontal { height: 4px; background: rgba(255,255,255,0.12); border-radius: 2px; }
QSlider::sub-page:horizontal { background: #E5484D; border-radius: 2px; }
QSlider::handle:horizontal { background: #fff; border: 3px solid #E5484D; width: 10px; height: 10px; margin: -7px 0; border-radius: 8px; }
QSlider::handle:horizontal:hover { background: #ffd9da; }
QComboBox, QSpinBox { background: rgba(255,255,255,0.07); border: 1px solid rgba(255,255,255,0.10); border-radius: 7px; padding: 4px 8px; }
QComboBox QAbstractItemView { background: #1b1b24; selection-background-color: #E5484D; border: 1px solid #333; }
QScrollArea { background: transparent; border: none; }
QScrollArea > QWidget > QWidget { background: transparent; }
QScrollBar:vertical { background: transparent; width: 8px; margin: 2px; }
QScrollBar::handle:vertical { background: rgba(255,255,255,0.18); border-radius: 4px; min-height: 30px; }
QScrollBar::add-line, QScrollBar::sub-line { height: 0; }
QDialog { background: #15151d; }
QMenu { background: #1b1b24; border: 1px solid #333; padding: 4px; }
QMenu::item { padding: 6px 18px; border-radius: 5px; }
QMenu::item:selected { background: #E5484D; }
QTableWidget { background: rgba(255,255,255,0.03); gridline-color: rgba(255,255,255,0.06); border: none; }
QHeaderView { background: transparent; }
QHeaderView::section { background: #1b1b24; color: #9B9BAA; border: none; padding: 4px; }
QTableCornerButton::section { background: #1b1b24; border: none; }
QSpinBox::up-button, QSpinBox::down-button { width: 14px; border: none; background: transparent; }
QSpinBox::up-arrow { width: 0; height: 0; border-left: 4px solid transparent; border-right: 4px solid transparent; border-bottom: 5px solid #9B9BAA; }
QSpinBox::down-arrow { width: 0; height: 0; border-left: 4px solid transparent; border-right: 4px solid transparent; border-top: 5px solid #9B9BAA; }
"""

# ------------------------------------------------------------ nombres cortos
SHORT = {0x01: "↑", 0x02: "↓", 0x03: "←", 0x04: "→", 0x05: "LB", 0x06: "RB",
         0x07: "L3", 0x08: "R3", 0x09: "A", 0x0A: "B", 0x0B: "X", 0x0C: "Y",
         0x0D: "⌂", 0x0E: "◫", 0x0F: "≡", 0x10: "◉", 0x11: "L4", 0x12: "R4",
         0x13: "LT", 0x14: "RT", 0x15: "LS↑", 0x16: "LS↓", 0x17: "LS←", 0x18: "LS→",
         0x19: "RS↑", 0x1A: "RS↓", 0x1B: "RS←", 0x1C: "RS→",
         0xC8: "🖱I", 0xC9: "🖱C", 0xCA: "🖱D", 0xCB: "🖱5", 0xCC: "🖱4",
         0xCD: "🖱↑", 0xCE: "🖱↓", 0xFF: "✕"}


def short(code):
    if code in SHORT:
        return SHORT[code]
    n = L.key_name(code)
    return n.replace("Tecla ", "") if n.startswith("Tecla ") else n


NAME_CODE = {n: c for c, n in L.GAMEPAD}


# ------------------------------------------------------------ tarjeta
class Card(QFrame):
    def __init__(self, title, icon="◆", hint="", parts=(), on_hover=None):
        super().__init__()
        self.setObjectName("card")
        self.hint, self.parts, self.on_hover = hint, tuple(parts), on_hover
        v = QVBoxLayout(self)
        v.setContentsMargins(16, 12, 16, 14)
        v.setSpacing(10)
        h = QHBoxLayout()
        ic = QLabel(icon); ic.setObjectName("cardIcon")
        t = QLabel(title.upper()); t.setObjectName("cardTitle")
        h.addWidget(ic); h.addWidget(t); h.addStretch()
        self.header = h
        v.addLayout(h)
        self.body = v

    def enterEvent(self, e):
        self.setProperty("focused", True); self.style().polish(self)
        if self.on_hover:
            self.on_hover(self.parts, self.hint)

    def leaveEvent(self, e):
        self.setProperty("focused", False); self.style().polish(self)
        if self.on_hover:
            self.on_hover((), "")


# ------------------------------------------------------------ selector segmentado
class Segmented(QWidget):
    changed = Signal(object)

    def __init__(self, options, round_=False):
        super().__init__()
        h = QHBoxLayout(self)
        h.setContentsMargins(0, 0, 0, 0)
        h.setSpacing(6)
        self.group = QButtonGroup(self)
        self.group.setExclusive(True)
        self.btns = {}
        for val, label in options:
            b = QPushButton(label)
            b.setCheckable(True)
            if round_:
                b.setObjectName("round")
            b.setCursor(Qt.PointingHandCursor)
            b.clicked.connect(lambda _, v=val: self.changed.emit(v))
            self.group.addButton(b)
            self.btns[val] = b
            h.addWidget(b)
        if not round_:
            for b in self.btns.values():
                b.setSizePolicy(b.sizePolicy().horizontalPolicy(), b.sizePolicy().verticalPolicy())

    def set(self, val):
        b = self.btns.get(val)
        if b:
            b.setChecked(True)
        else:
            self.group.setExclusive(False)
            for x in self.btns.values():
                x.setChecked(False)
            self.group.setExclusive(True)


# ------------------------------------------------------------ interruptor animado
class Toggle(QAbstractButton):
    def __init__(self, parent=None):
        super().__init__(parent)
        self.setCheckable(True)
        self.setCursor(Qt.PointingHandCursor)
        self.setFixedSize(42, 24)
        self._pos = 0.0
        self.anim = QPropertyAnimation(self, b"knob", self)
        self.anim.setDuration(160)
        self.anim.setEasingCurve(QEasingCurve.OutCubic)
        self.toggled.connect(self._animate)

    def _animate(self, on):
        self.anim.stop()
        self.anim.setEndValue(1.0 if on else 0.0)
        self.anim.start()

    def set(self, on):
        self.blockSignals(True)
        self.setChecked(on)
        self.blockSignals(False)
        self._pos = 1.0 if on else 0.0
        self.update()

    def _get(self):
        return self._pos

    def _set(self, v):
        self._pos = v
        self.update()

    knob = Property(float, _get, _set)

    def paintEvent(self, e):
        p = QPainter(self)
        p.setRenderHint(QPainter.Antialiasing)
        off = QColor(255, 255, 255, 40)
        c = QColor(int(off.red() + (ACCENT.red() - off.red()) * self._pos),
                   int(off.green() + (ACCENT.green() - off.green()) * self._pos),
                   int(off.blue() + (ACCENT.blue() - off.blue()) * self._pos),
                   int(40 + 215 * self._pos))
        p.setPen(Qt.NoPen)
        p.setBrush(c)
        p.drawRoundedRect(QRectF(0, 2, 42, 20), 10, 10)
        p.setBrush(QColor("#ffffff"))
        x = 3 + self._pos * 18
        p.drawEllipse(QRectF(x, 5, 14, 14))


def toggle_row(text, toggle):
    w = QWidget()
    h = QHBoxLayout(w)
    h.setContentsMargins(0, 0, 0, 0)
    lab = QLabel(text); lab.setObjectName("small")
    h.addWidget(lab, 1)
    h.addWidget(toggle)
    return w


# ------------------------------------------------------------ deslizador con título
class ValueSlider(QWidget):
    valueChanged = Signal(int)

    def __init__(self, title, lo, hi, suffix=" %"):
        super().__init__()
        self.suffix = suffix
        v = QVBoxLayout(self)
        v.setContentsMargins(0, 0, 0, 0)
        v.setSpacing(2)
        h = QHBoxLayout()
        self.t = QLabel(title); self.t.setObjectName("small")
        self.val = QLabel(); self.val.setObjectName("muted")
        h.addWidget(self.t); h.addStretch(); h.addWidget(self.val)
        v.addLayout(h)
        self.s = QSlider(Qt.Horizontal)
        self.s.setRange(lo, hi)
        self.s.setCursor(Qt.PointingHandCursor)
        self.s.valueChanged.connect(self._changed)
        v.addWidget(self.s)

    def _changed(self, v):
        self.val.setText(f"{v}{self.suffix}")
        self.valueChanged.emit(v)

    def set(self, v):
        self.s.blockSignals(True)
        self.s.setValue(v)
        self.s.blockSignals(False)
        self.val.setText(f"{v}{self.suffix}")

    def value(self):
        return self.s.value()


# ------------------------------------------------------------ ficha redonda
class Chip(QWidget):
    def __init__(self, text="", hot=False, dim=False):
        super().__init__()
        self.text, self.hot, self.dim = text, hot, dim
        self.setFixedHeight(30)
        self._fit()

    def _fit(self):
        self.setFixedWidth(30 if len(self.text) <= 2 else 14 + 8 * len(self.text))

    def set(self, text, hot=False, dim=False):
        self.text, self.hot, self.dim = text, hot, dim
        self._fit()
        self.update()

    def paintEvent(self, e):
        p = QPainter(self)
        p.setRenderHint(QPainter.Antialiasing)
        r = QRectF(1, 1, self.width() - 2, self.height() - 2)
        if self.hot:
            p.setPen(Qt.NoPen); p.setBrush(ACCENT)
        else:
            p.setPen(QPen(QColor(255, 255, 255, 60 if not self.dim else 30), 1.2))
            p.setBrush(QColor(255, 255, 255, 18 if not self.dim else 6))
        p.drawRoundedRect(r, r.height() / 2, r.height() / 2)
        f = QFont(FONT, 9, QFont.Bold)
        p.setFont(f)
        p.setPen(QColor("#fff") if not self.dim else MUTED)
        p.drawText(r, Qt.AlignCenter, self.text)


class ButtonRow(QWidget):
    """Fila «origen ▸ destino» clicable de la tarjeta Botones."""
    clicked = Signal(str)
    hovered = Signal(str)

    def __init__(self, name):
        super().__init__()
        self.name = name
        self.setCursor(Qt.PointingHandCursor)
        self.setFixedHeight(40)
        self._hover = False
        h = QHBoxLayout(self)
        h.setContentsMargins(8, 4, 8, 4)
        h.setSpacing(8)
        self.src = Chip(short(NAME_CODE.get(name, 0)))
        arrow = QLabel("▸"); arrow.setStyleSheet("color:#E5484D; font-size:14px;")
        self.dst = Chip()
        self.lab = QLabel(); self.lab.setObjectName("small")
        self.badge = QLabel(); self.badge.setStyleSheet("color:#E5484D; font-size:11px; font-weight:700;")
        h.addWidget(self.src); h.addWidget(arrow); h.addWidget(self.dst)
        h.addWidget(self.lab, 1); h.addWidget(self.badge)

    def set(self, dst_text, hot, desc, badges, dim=False):
        self.dst.set(dst_text, hot, dim)
        self.lab.setText(desc)
        self.badge.setText(badges)

    def enterEvent(self, e):
        self._hover = True; self.update(); self.hovered.emit(self.name)

    def leaveEvent(self, e):
        self._hover = False; self.update(); self.hovered.emit("")

    def mouseReleaseEvent(self, e):
        if e.button() == Qt.LeftButton:
            self.clicked.emit(self.name)

    def paintEvent(self, e):
        if self._hover:
            p = QPainter(self)
            p.setRenderHint(QPainter.Antialiasing)
            p.setPen(Qt.NoPen)
            p.setBrush(QColor(255, 255, 255, 16))
            p.drawRoundedRect(QRectF(self.rect()), 9, 9)


# ------------------------------------------------------------ visor de stick
class StickView(QWidget):
    def __init__(self):
        super().__init__()
        self.setMinimumSize(120, 120)
        self.dz_in, self.dz_out, self.square = 10, 100, False
        self.x = self.y = 0.0

    def set(self, dz_in, dz_out, square):
        self.dz_in, self.dz_out, self.square = dz_in, dz_out, square
        self.update()

    def set_pos(self, x, y):
        self.x, self.y = x, y
        self.update()

    def sizeHint(self):
        return QSize(140, 140)

    def paintEvent(self, e):
        p = QPainter(self)
        p.setRenderHint(QPainter.Antialiasing)
        s = min(self.width(), self.height()) - 8
        c = QPointF(self.width() / 2, self.height() / 2)
        R = s / 2
        full = QRectF(c.x() - R, c.y() - R, s, s)
        # rejilla
        p.setPen(QPen(QColor(255, 255, 255, 22), 1))
        p.drawLine(QPointF(c.x() - R, c.y()), QPointF(c.x() + R, c.y()))
        p.drawLine(QPointF(c.x(), c.y() - R), QPointF(c.x(), c.y() + R))
        p.setPen(QPen(QColor(255, 255, 255, 60), 1.5))
        p.setBrush(QColor(255, 255, 255, 10))
        if self.square:
            p.drawRoundedRect(full, 8, 8)
        else:
            p.drawEllipse(full)
        # zona útil (exterior)
        ro = R * self.dz_out / 100
        p.setPen(QPen(QColor(229, 72, 77, 120), 1.2, Qt.DashLine))
        p.setBrush(Qt.NoBrush)
        p.drawEllipse(c, ro, ro)
        # zona muerta interior
        ri = R * self.dz_in / 100
        g = QRadialGradient(c, max(ri, 1))
        g.setColorAt(0, QColor(229, 72, 77, 150))
        g.setColorAt(1, QColor(229, 72, 77, 60))
        p.setPen(Qt.NoPen)
        p.setBrush(g)
        p.drawEllipse(c, ri, ri)
        # posición en vivo
        mag = math.hypot(self.x, self.y)
        dead = mag * 100 < self.dz_in
        pt = QPointF(c.x() + self.x * R, c.y() + self.y * R)
        p.setPen(QPen(QColor(255, 255, 255, 70), 1))
        p.drawLine(c, pt)
        p.setPen(Qt.NoPen)
        p.setBrush(QColor(255, 255, 255, 60) if dead else QColor("#fff"))
        p.drawEllipse(pt, 6, 6)


class TriggerBar(QWidget):
    def __init__(self, name):
        super().__init__()
        self.name = name
        self.setFixedHeight(26)
        self.dz_in, self.dz_out, self.v = 0, 100, 0.0

    def set(self, dz_in, dz_out):
        self.dz_in, self.dz_out = dz_in, dz_out
        self.update()

    def set_value(self, v):
        self.v = v
        self.update()

    def paintEvent(self, e):
        p = QPainter(self)
        p.setRenderHint(QPainter.Antialiasing)
        r = QRectF(34, 6, self.width() - 40, 14)
        p.setPen(MUTED)
        p.setFont(QFont(FONT, 9, QFont.Bold))
        p.drawText(QRectF(0, 0, 30, self.height()), Qt.AlignVCenter | Qt.AlignLeft, self.name)
        p.setPen(Qt.NoPen)
        p.setBrush(QColor(255, 255, 255, 18))
        p.drawRoundedRect(r, 7, 7)
        w = r.width()
        p.setBrush(QColor(229, 72, 77, 55))
        p.drawRoundedRect(QRectF(r.x(), r.y(), w * self.dz_in / 100, r.height()), 7, 7)
        p.drawRoundedRect(QRectF(r.x() + w * self.dz_out / 100, r.y(),
                                 w * (100 - self.dz_out) / 100, r.height()), 7, 7)
        if self.v > 0.005:
            g = QLinearGradient(r.topLeft(), r.topRight())
            g.setColorAt(0, QColor("#ff8a8d")); g.setColorAt(1, ACCENT)
            p.setBrush(g)
            p.drawRoundedRect(QRectF(r.x(), r.y() + 3, w * self.v, r.height() - 6), 4, 4)


# ------------------------------------------------------------ dibujo del mando
class ControllerView(QWidget):
    """Mando dibujado con QPainter (diseño propio), con zonas interactivas."""
    partClicked = Signal(str)
    partHovered = Signal(str)
    W, H = 600, 345

    def __init__(self):
        super().__init__()
        self.setMouseTracking(True)
        self.setMinimumSize(420, 250)
        self.hover = ""
        self.focus = set()
        self.pressed = set()
        self.remapped = set()
        self.leds = {z: QColor(0, 0, 0) for z in (0, 1, 3, 4)}
        self.sticks = {"L": (0.0, 0.0), "R": (0.0, 0.0)}
        self.trig = {"LT": 0.0, "RT": 0.0}
        self.phase = 0.0
        self._build_parts()
        self.timer = QTimer(self)
        self.timer.timeout.connect(self._tick)
        self.timer.start(33)

    def set_led_frames(self, frames, bright=1.0, speed=10):
        """Fotogramas del efecto de luz: lista de {zona: QColor}; se animan en el dibujo."""
        def dim(c):
            return QColor(int(c.red() * bright), int(c.green() * bright), int(c.blue() * bright))
        self.led_frames = [{z: dim(c) for z, c in f.items()} for f in frames] or [{}]
        self.led_step = max(4, 46 - 2 * speed)      # ticks de 33 ms por fotograma
        self.led_tick = 0
        self.led_idx = 0
        self.leds = dict(self.led_frames[0])
        self.update()

    def _tick(self):
        self.phase = (self.phase + 0.12) % (2 * math.pi)
        redraw = bool(self.focus or self.hover or self.pressed)
        frames = getattr(self, "led_frames", None)
        if frames and len(frames) > 1:
            self.led_tick += 1
            if self.led_tick >= self.led_step:
                self.led_tick = 0
                self.led_idx = (self.led_idx + 1) % len(frames)
                self.leds = dict(frames[self.led_idx])
                redraw = True
        if redraw:
            self.update()

    # ---- geometría (coordenadas lógicas 600 x 345)
    def _build_parts(self):
        def circ(x, y, r):
            p = QPainterPath(); p.addEllipse(QPointF(x, y), r, r); return p

        def rrect(x, y, w, h, r, rot=0):
            p = QPainterPath(); p.addRoundedRect(QRectF(-w / 2, -h / 2, w, h), r, r)
            t = QTransform(); t.translate(x, y); t.rotate(rot)
            return t.map(p)
        body = QPainterPath()
        body.addRoundedRect(QRectF(112, 58, 376, 160), 78, 78)
        for sign, rot in ((-1, 24), (1, -24)):
            g = QPainterPath(); g.addEllipse(QRectF(-64, -108, 128, 216))
            t = QTransform(); t.translate(300 + sign * 152, 228); t.rotate(rot)
            body = body.united(t.map(g))
        mid = QPainterPath(); mid.addRoundedRect(QRectF(190, 140, 220, 100), 40, 40)
        self.body = body.united(mid)
        self.ls_c, self.rs_c = QPointF(212, 132), QPointF(372, 204)
        dc = QPointF(246, 204)
        self.parts = {
            "LT": rrect(190, 30, 84, 26, 12, -6), "RT": rrect(410, 30, 84, 26, 12, 6),
            "LB": rrect(186, 56, 112, 20, 10, -9), "RB": rrect(414, 56, 112, 20, 10, 9),
            "L4": rrect(214, 262, 58, 18, 9, 12), "R4": rrect(386, 262, 58, 18, 9, -12),
            "L3": circ(self.ls_c.x(), self.ls_c.y(), 36), "R3": circ(self.rs_c.x(), self.rs_c.y(), 36),
            "Cruceta arriba": rrect(dc.x(), dc.y() - 20, 19, 22, 4),
            "Cruceta abajo": rrect(dc.x(), dc.y() + 20, 19, 22, 4),
            "Cruceta izquierda": rrect(dc.x() - 20, dc.y(), 22, 19, 4),
            "Cruceta derecha": rrect(dc.x() + 20, dc.y(), 22, 19, 4),
            "Y": circ(432, 108, 13), "X": circ(406, 134, 13),
            "B": circ(458, 134, 13), "A": circ(432, 160, 13),
            "Home": circ(300, 98, 15),
            "View (Select)": rrect(266, 132, 18, 11, 5), "Menu (Start)": rrect(334, 132, 18, 11, 5),
            "Captura": circ(300, 158, 7),
        }
        self.dpad_center = rrect(dc.x(), dc.y(), 19, 19, 2)
        self.led_paths = {}
        for z, sign in ((0, -1), (1, 1)):
            p = QPainterPath()
            x = lambda v: 300 + sign * (300 - v)
            p.moveTo(x(176), 196); p.quadTo(x(150), 250, x(122), 304)
            self.led_paths[z] = p

    def _xf(self):
        s = min(self.width() / self.W, self.height() / self.H)
        t = QTransform()
        t.translate((self.width() - self.W * s) / 2, (self.height() - self.H * s) / 2)
        t.scale(s, s)
        return t

    def part_at(self, pos):
        inv, ok = self._xf().inverted()
        pt = inv.map(QPointF(pos))
        for name in ("Y", "X", "B", "A", "Home", "Captura", "View (Select)", "Menu (Start)",
                     "Cruceta arriba", "Cruceta abajo", "Cruceta izquierda", "Cruceta derecha",
                     "L3", "R3", "LB", "RB", "LT", "RT", "L4", "R4"):
            if self.parts[name].contains(pt):
                return name
        return ""

    def mouseMoveEvent(self, e):
        n = self.part_at(e.position())
        if n != self.hover:
            self.hover = n
            self.setCursor(Qt.PointingHandCursor if n else Qt.ArrowCursor)
            self.partHovered.emit(n)
            self.update()

    def leaveEvent(self, e):
        if self.hover:
            self.hover = ""
            self.partHovered.emit("")
            self.update()

    def mouseReleaseEvent(self, e):
        n = self.part_at(e.position())
        if n and e.button() == Qt.LeftButton:
            self.partClicked.emit(n)

    # ---- dibujo
    def _glow_stroke(self, p, path, color, width):
        for w, a in ((width * 3.2, 35), (width * 2, 70), (width, 255)):
            c = QColor(color); c.setAlpha(a)
            pen = QPen(c, w); pen.setCapStyle(Qt.RoundCap)
            p.setPen(pen); p.setBrush(Qt.NoBrush)
            p.drawPath(path)

    def _led(self, z):
        c = self.leds.get(z, QColor(0, 0, 0))
        return c if (c.red() + c.green() + c.blue()) > 30 else None

    def paintEvent(self, e):
        p = QPainter(self)
        p.setRenderHint(QPainter.Antialiasing)
        p.setTransform(self._xf())
        pulse = 0.55 + 0.45 * math.sin(self.phase)
        # halo de fondo
        g = QRadialGradient(QPointF(300, 175), 230)
        g.setColorAt(0, QColor(229, 72, 77, 50)); g.setColorAt(1, QColor(229, 72, 77, 0))
        p.setPen(Qt.NoPen); p.setBrush(g)
        p.drawEllipse(QPointF(300, 175), 230, 165)

        def part_fill(name, base):
            if name in self.pressed:
                return QColor(ACCENT)
            return base
        # traseros y gatillos (detrás del cuerpo)
        for n in ("L4", "R4"):
            p.setBrush(part_fill(n, QColor(70, 72, 84)))
            p.setPen(QPen(QColor(255, 255, 255, 70), 1.2, Qt.DashLine))
            p.drawPath(self.parts[n])
        for n in ("LT", "RT"):
            v = self.trig[n]
            base = QColor(int(150 + 79 * v), int(152 - 80 * v), int(162 - 85 * v))
            p.setBrush(part_fill(n, base))
            p.setPen(QPen(QColor(0, 0, 0, 60), 1))
            p.drawPath(self.parts[n])
        for n in ("LB", "RB"):
            p.setBrush(part_fill(n, QColor(196, 198, 208)))
            p.setPen(QPen(QColor(0, 0, 0, 50), 1))
            p.drawPath(self.parts[n])
        # sombra y cuerpo
        for i, a in enumerate((18, 14, 10)):
            p.setPen(Qt.NoPen); p.setBrush(QColor(0, 0, 0, a))
            p.drawPath(QTransform().translate(0, 6 + i * 4).map(self.body))
        bg = QLinearGradient(0, 60, 0, 330)
        bg.setColorAt(0, QColor("#F6F6F9")); bg.setColorAt(0.6, QColor("#E3E4EA")); bg.setColorAt(1, QColor("#C9CAD3"))
        p.setBrush(bg); p.setPen(QPen(QColor(255, 255, 255, 200), 1.5))
        p.drawPath(self.body)
        # luces de los grips
        for z, path in self.led_paths.items():
            c = self._led(z)
            if c:
                self._glow_stroke(p, path, c, 5)
            else:
                pen = QPen(QColor(150, 152, 162), 4); pen.setCapStyle(Qt.RoundCap)
                p.setPen(pen); p.drawPath(path)
        # indicador superior (z4)
        c4 = self._led(4)
        for i in range(4):
            pt = QPointF(285 + i * 10, 122)
            p.setPen(Qt.NoPen)
            p.setBrush(c4 if c4 else QColor(160, 162, 172))
            p.drawEllipse(pt, 2.6, 2.6)
        # sticks
        for key, c in (("L", self.ls_c), ("R", self.rs_c)):
            name = "L3" if key == "L" else "R3"
            p.setPen(Qt.NoPen); p.setBrush(QColor(40, 41, 50))
            p.drawEllipse(c, 36, 36)
            dx, dy = self.sticks[key]
            cap = QPointF(c.x() + dx * 9, c.y() + dy * 9)
            cg = QRadialGradient(cap - QPointF(6, 6), 30)
            cg.setColorAt(0, QColor(90, 92, 104)); cg.setColorAt(1, QColor(52, 53, 62))
            p.setBrush(part_fill(name, QBrush(cg)) if name in self.pressed else QBrush(cg))
            p.drawEllipse(cap, 26, 26)
            p.setPen(QPen(QColor(255, 255, 255, 40), 1.5)); p.setBrush(Qt.NoBrush)
            p.drawEllipse(cap, 19, 19)
        # cruceta
        p.setPen(Qt.NoPen)
        for n in ("Cruceta arriba", "Cruceta abajo", "Cruceta izquierda", "Cruceta derecha"):
            p.setBrush(part_fill(n, QColor(58, 60, 70)))
            p.drawPath(self.parts[n])
        p.setBrush(QColor(58, 60, 70)); p.drawPath(self.dpad_center)
        # ABXY
        f = QFont(FONT, 10, QFont.Bold)
        p.setFont(f)
        for n in ("A", "B", "X", "Y"):
            p.setPen(QPen(QColor(0, 0, 0, 40), 1))
            p.setBrush(part_fill(n, QColor(206, 208, 216)))
            p.drawPath(self.parts[n])
            p.setPen(QColor("#fff") if n in self.pressed else QColor(90, 92, 104))
            p.drawText(self.parts[n].boundingRect(), Qt.AlignCenter, n)
        # botones centrales
        c3 = self._led(3)
        home = self.parts["Home"]
        if c3:
            self._glow_stroke(p, home, c3, 2.5)
        p.setPen(QPen(QColor(0, 0, 0, 40), 1))
        p.setBrush(part_fill("Home", QColor(60, 62, 72)))
        p.drawPath(home)
        p.setPen(QColor(230, 230, 236)); p.setFont(QFont(FONT, 9, QFont.Bold))
        p.drawText(home.boundingRect(), Qt.AlignCenter, "⌂")
        for n in ("View (Select)", "Menu (Start)", "Captura"):
            p.setPen(Qt.NoPen); p.setBrush(part_fill(n, QColor(150, 152, 162)))
            p.drawPath(self.parts[n])
        # etiquetas de traseros
        p.setFont(QFont(FONT, 8, QFont.Bold)); p.setPen(QColor(200, 200, 210))
        for n in ("L4", "R4"):
            p.drawText(self.parts[n].boundingRect(), Qt.AlignCenter, n)
        p.setPen(MUTED); p.setFont(QFont(FONT, 7))
        p.drawText(QRectF(214 - 60, 274, 120, 14), Qt.AlignCenter, "trasero")
        p.drawText(QRectF(386 - 60, 274, 120, 14), Qt.AlignCenter, "trasero")
        # botones reasignados: aro rojo fino
        for n in self.remapped:
            if n in self.parts:
                p.setPen(QPen(ACCENT, 2.2)); p.setBrush(Qt.NoBrush)
                p.drawPath(self.parts[n])
        # foco desde las tarjetas (pulso) y hover
        if "LED" in self.focus:
            c = QColor(ACCENT); c.setAlpha(int(110 + 145 * pulse))
            for path in self.led_paths.values():
                self._glow_stroke(p, path, c, 4)
            self._glow_stroke(p, self.parts["Home"], c, 2)
        for n in self.focus:
            if n in self.parts:
                c = QColor(ACCENT); c.setAlpha(int(120 + 135 * pulse))
                self._glow_stroke(p, self.parts[n], c, 2.2)
        if self.hover:
            self._glow_stroke(p, self.parts[self.hover], QColor("#ffffff"), 2)
