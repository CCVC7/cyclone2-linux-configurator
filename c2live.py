"""Lectura en vivo del mando (evdev del driver xpad), para resaltar botones."""
import time
from PySide6.QtCore import QObject, Signal, QSocketNotifier

try:
    import evdev
    from evdev import ecodes as E
except ImportError:          # sin python-evdev la app funciona igual, sin vista en vivo
    evdev = None

# evdev -> (nombre de la parte en el dibujo, código del Cyclone 2)
if evdev:
    KEYMAP = {E.BTN_A: ("A", 0x09), E.BTN_B: ("B", 0x0A), E.BTN_X: ("X", 0x0B),
              E.BTN_Y: ("Y", 0x0C), E.BTN_TL: ("LB", 0x05), E.BTN_TR: ("RB", 0x06),
              E.BTN_SELECT: ("View (Select)", 0x0E), E.BTN_START: ("Menu (Start)", 0x0F),
              E.BTN_MODE: ("Home", 0x0D), E.BTN_THUMBL: ("L3", 0x07), E.BTN_THUMBR: ("R3", 0x08)}
VIRTUAL = {  # botones virtuales derivados de ejes
    "Cruceta arriba": 0x01, "Cruceta abajo": 0x02, "Cruceta izquierda": 0x03,
    "Cruceta derecha": 0x04, "LT": 0x13, "RT": 0x14,
    "LS↑": 0x15, "LS↓": 0x16, "LS←": 0x17, "LS→": 0x18,
    "RS↑": 0x19, "RS↓": 0x1A, "RS←": 0x1B, "RS→": 0x1C}


class LiveInput(QObject):
    part = Signal(str, bool)          # parte del dibujo pulsada/soltada
    axes = Signal(dict)               # {"L":(x,y), "R":(x,y), "LT":v, "RT":v}
    code = Signal(int, bool, float)   # código Cyclone 2, pulsado, instante (para grabar macros)

    def __init__(self):
        super().__init__()
        self.dev = None
        self.notifier = None
        self.state = {"L": [0.0, 0.0], "R": [0.0, 0.0], "LT": 0.0, "RT": 0.0}
        self.virt = set()
        self.open()

    @property
    def available(self):
        return self.dev is not None

    def open(self):
        self.close()
        if not evdev:
            return False
        for path in evdev.list_devices():
            try:
                d = evdev.InputDevice(path)
            except OSError:
                continue
            caps = d.capabilities()
            if d.info.vendor == 0x3537 and E.ABS_X in [c for c, _ in caps.get(E.EV_ABS, [])]:
                self.dev = d
                break
            d.close()
        if not self.dev:
            return False
        self.ranges = {c: (i.min, i.max) for c, i in self.dev.capabilities()[E.EV_ABS]}
        self.notifier = QSocketNotifier(self.dev.fd, QSocketNotifier.Read, self)
        self.notifier.activated.connect(self._read)
        return True

    def close(self):
        if self.notifier:
            self.notifier.setEnabled(False)
            self.notifier = None
        if self.dev:
            try:
                self.dev.close()
            except Exception:
                pass
            self.dev = None

    def _norm(self, code, val, signed=True):
        lo, hi = self.ranges.get(code, (-32768, 32767))
        if signed:
            return max(-1.0, min(1.0, (2 * (val - lo) / (hi - lo)) - 1))
        return max(0.0, min(1.0, (val - lo) / (hi - lo)))

    def _virt(self, name, on, now):
        if on and name not in self.virt:
            self.virt.add(name)
            self.part.emit(name, True)
            self.code.emit(VIRTUAL[name], True, now)
        elif not on and name in self.virt:
            self.virt.discard(name)
            self.part.emit(name, False)
            self.code.emit(VIRTUAL[name], False, now)

    def _read(self):
        try:
            events = list(self.dev.read())
        except (BlockingIOError, OSError) as e:
            if not isinstance(e, BlockingIOError):
                self.close()
            return
        now = time.monotonic()
        moved = False
        for ev in events:
            if ev.type == E.EV_KEY and ev.code in KEYMAP and ev.value in (0, 1):
                name, c = KEYMAP[ev.code]
                self.part.emit(name, bool(ev.value))
                self.code.emit(c, bool(ev.value), now)
            elif ev.type == E.EV_ABS:
                s = self.state
                if ev.code == E.ABS_HAT0X:
                    self._virt("Cruceta izquierda", ev.value < 0, now)
                    self._virt("Cruceta derecha", ev.value > 0, now)
                elif ev.code == E.ABS_HAT0Y:
                    self._virt("Cruceta arriba", ev.value < 0, now)
                    self._virt("Cruceta abajo", ev.value > 0, now)
                elif ev.code in (E.ABS_X, E.ABS_Y, E.ABS_RX, E.ABS_RY):
                    side = "L" if ev.code in (E.ABS_X, E.ABS_Y) else "R"
                    axis = 0 if ev.code in (E.ABS_X, E.ABS_RX) else 1
                    v = self._norm(ev.code, ev.value)
                    s[side][axis] = v
                    pre = "LS" if side == "L" else "RS"
                    if axis == 0:
                        self._virt(pre + "←", v < -0.6, now); self._virt(pre + "→", v > 0.6, now)
                    else:
                        self._virt(pre + "↑", v < -0.6, now); self._virt(pre + "↓", v > 0.6, now)
                    moved = True
                elif ev.code in (E.ABS_Z, E.ABS_RZ):
                    name = "LT" if ev.code == E.ABS_Z else "RT"
                    v = self._norm(ev.code, ev.value, signed=False)
                    s[name] = v
                    self._virt(name, v > 0.5, now)
                    moved = True
        if moved:
            self.axes.emit({"L": tuple(self.state["L"]), "R": tuple(self.state["R"]),
                            "LT": self.state["LT"], "RT": self.state["RT"]})
