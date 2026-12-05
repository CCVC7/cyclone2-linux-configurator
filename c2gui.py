#!/usr/bin/env python3
"""Configurador gráfico del GameSir Cyclone 2 para Linux (PySide6).

Tablero oscuro con el mando dibujado en el centro: clic en un botón del dibujo
para cambiar su función; al pulsar el mando real se ilumina en pantalla.
Los cambios se acumulan y solo se envían al pulsar «Aplicar al mando»,
escribiendo únicamente los bytes modificados y verificando cada escritura.
"""
import colorsys, datetime, json, os, subprocess, sys, threading

sys.path.insert(0, os.path.dirname(os.path.realpath(__file__)))
import c2lib as L
from c2widgets import (QSS, ACCENT, Card, Segmented, Toggle, toggle_row, ValueSlider,
                       Chip, ButtonRow, StickView, TriggerBar, ControllerView,
                       short, NAME_CODE)
from c2live import LiveInput

from PySide6.QtCore import Qt, QObject, Signal, QRectF, QPointF, QTimer
from PySide6.QtGui import QColor, QIcon, QPainter, QLinearGradient, QRadialGradient, QFont, QPen
from PySide6.QtWidgets import (
    QApplication, QMainWindow, QWidget, QVBoxLayout, QHBoxLayout, QGridLayout,
    QLabel, QPushButton, QButtonGroup, QStackedWidget, QScrollArea, QDialog,
    QMessageBox, QFileDialog, QColorDialog, QMenu, QToolButton, QTableWidget,
    QHeaderView, QComboBox, QSpinBox, QSizePolicy)

APP = "Configurador Cyclone 2"
VERSION = "v2.0"
REPO_URL = "https://github.com/CCVC7/cyclone2-linux-configurator"
DATA_DIR = os.path.expanduser("~/.local/share/cyclone2-config/respaldos")
MOTOR_LEVELS = [(0, "No"), (25, "25"), (50, "50"), (75, "75"), (100, "100")]


def button_specs():
    s = {}
    for name, off in L.BUTTONS:
        s[name] = dict(turbo=off, speed=off + 1, map_en=off + 2, val=off + 3, toggle=off + 6, own=None)
    for name, base in L.TRIGGERS.items():
        s[name] = dict(turbo=base, speed=base + 1, map_en=base + 7, val=base + 8, toggle=base + 11, own=None)
    for name, (off, own) in L.PADDLES.items():
        s[name] = dict(turbo=off, speed=off + 1, map_en=off + 2, val=off + 3, toggle=off + 6, own=own)
    return s


SPECS = button_specs()
ROW_ORDER = ["A", "B", "X", "Y", "LB", "RB", "LT", "RT", "L3", "R3", "L4", "R4",
             "Cruceta arriba", "Cruceta abajo", "Cruceta izquierda", "Cruceta derecha",
             "View (Select)", "Menu (Start)", "Home", "Captura"]


def current_map(p, name):
    """Código al que apunta el botón, o None si hace su función propia / nada."""
    sp = SPECS[name]
    if not p[sp["map_en"]]:
        return None
    v = p[sp["val"]]
    if sp["own"] is not None and v == sp["own"]:
        return None
    return v


class Bridge(QObject):
    done = Signal(object, object)
    failed = Signal(str)


# ================================================================ fondo
class Backdrop(QWidget):
    def paintEvent(self, e):
        p = QPainter(self)
        g = QLinearGradient(0, 0, self.width(), self.height())
        g.setColorAt(0, QColor("#2c0b12"))
        g.setColorAt(0.45, QColor("#120f17"))
        g.setColorAt(1, QColor("#0b1020"))
        p.fillRect(self.rect(), g)
        r = QRadialGradient(QPointF(self.width() * 0.15, 0), self.width() * 0.6)
        r.setColorAt(0, QColor(229, 72, 77, 55)); r.setColorAt(1, QColor(229, 72, 77, 0))
        p.fillRect(self.rect(), r)


# ================================================================ diálogo de botón
class ButtonDialog(QDialog):
    def __init__(self, parent, name, p):
        super().__init__(parent)
        self.setWindowTitle(f"Botón {name}")
        self.setMinimumSize(640, 560)
        self.name, sp = name, SPECS[name]
        self.result_code = current_map(p, name)
        own_label = "Nada (sin acción)" if sp["own"] is not None else "Función original"
        v = QVBoxLayout(self)
        v.setContentsMargins(22, 18, 22, 18)
        v.setSpacing(12)
        head = QHBoxLayout()
        head.addWidget(Chip(short(NAME_CODE.get(name, 0)), hot=True))
        t = QLabel(f"<span style='font-size:18px; font-weight:700'>{name}</span><br>"
                   "<span style='color:#9B9BAA'>Elige qué hará este botón al pulsarlo</span>")
        head.addWidget(t, 1)
        v.addLayout(head)

        self.cat = Segmented([("pad", "🎮  Mando"), ("kb", "⌨  Teclado"), ("ms", "🖱  Ratón")])
        v.addWidget(self.cat)
        self.stack = QStackedWidget()
        self.group = QButtonGroup(self)
        self.group.setExclusive(True)
        self.keybtn = {}

        def grid(items, cols, first=None):
            w = QWidget(); g = QGridLayout(w); g.setSpacing(6)
            allitems = ([first] if first else []) + items
            for i, (code, label, tip) in enumerate(allitems):
                b = QPushButton(label)
                b.setCheckable(True)
                b.setToolTip(tip)
                b.setCursor(Qt.PointingHandCursor)
                b.setMinimumHeight(36)
                b.clicked.connect(lambda _, c=code: self._pick(c))
                self.group.addButton(b)
                self.keybtn[code] = b
                g.addWidget(b, i // cols, i % cols)
            g.setRowStretch(len(allitems) // cols + 1, 1)
            sa = QScrollArea(); sa.setWidgetResizable(True); sa.setWidget(w)
            return sa
        pad = [(c, short(c), n) for c, n in L.GAMEPAD] + [(0xFF, "✕", "Desactivado: no envía nada")]
        self.stack.addWidget(grid(pad, 6, (None, own_label, own_label)))
        self.stack.addWidget(grid([(c, short(c), n) for c, n in L.KEYBOARD], 10))
        self.stack.addWidget(grid([(c, n.replace("Ratón ", ""), n) for c, n in L.MOUSE], 3))
        v.addWidget(self.stack, 1)
        self.cat.changed.connect(lambda k: self.stack.setCurrentIndex({"pad": 0, "kb": 1, "ms": 2}[k]))
        code = self.result_code
        start = "kb" if code and 0x32 <= code <= 0x9B else "ms" if code and 0xC8 <= code <= 0xCE else "pad"
        self.cat.set(start)
        self.stack.setCurrentIndex({"pad": 0, "kb": 1, "ms": 2}[start])
        if code in self.keybtn:
            self.keybtn[code].setChecked(True)
        self.sel = QLabel(); self.sel.setObjectName("muted")
        v.addWidget(self.sel)
        self._update_sel()

        opts = QHBoxLayout()
        self.turbo = Toggle(); self.turbo.set(bool(p[sp["turbo"]]))
        self.speed = ValueSlider("Velocidad del turbo", 1, 30, " /s")
        self.speed.set(max(1, min(30, p[sp["speed"]] or 10)))
        self.toggle = Toggle(); self.toggle.set(bool(p[sp["toggle"]]))
        col = QVBoxLayout()
        col.addWidget(toggle_row("Turbo (repetir mientras se mantiene)", self.turbo))
        col.addWidget(toggle_row("Modo alternar (pulsar = mantener)", self.toggle))
        opts.addLayout(col, 1)
        opts.addSpacing(20)
        opts.addWidget(self.speed, 1)
        v.addLayout(opts)

        bot = QHBoxLayout()
        bot.addStretch()
        cancel = QPushButton("Cancelar"); cancel.clicked.connect(self.reject)
        ok = QPushButton("Listo"); ok.setObjectName("primary"); ok.clicked.connect(self.accept)
        bot.addWidget(cancel); bot.addWidget(ok)
        v.addLayout(bot)

    def _pick(self, code):
        self.result_code = code
        self._update_sel()

    def _update_sel(self):
        c = self.result_code
        txt = ("Nada (sin acción)" if SPECS[self.name]["own"] is not None else "Su función original") \
            if c is None else L.key_name(c)
        self.sel.setText(f"Seleccionado: {txt}")

    def values(self):
        return self.result_code, self.turbo.isChecked(), self.speed.value(), self.toggle.isChecked()


# ================================================================ macros
class Timeline(QWidget):
    def __init__(self):
        super().__init__()
        self.steps = []
        self.setMinimumHeight(70)

    def set(self, steps):
        self.steps = steps
        self.update()

    def paintEvent(self, e):
        p = QPainter(self)
        p.setRenderHint(QPainter.Antialiasing)
        r = QRectF(4, 8, self.width() - 8, self.height() - 26)
        p.setPen(Qt.NoPen); p.setBrush(QColor(255, 255, 255, 12))
        p.drawRoundedRect(r, 10, 10)
        total = sum(h + d for _, h, d in self.steps) or 1
        x = r.x() + 6
        w = r.width() - 12
        p.setFont(QFont("Inter", 8, QFont.Bold))
        for code, hold, delay in self.steps:
            bw = max(4.0, w * hold / total)
            box = QRectF(x, r.y() + 8, bw, r.height() - 16)
            g = QLinearGradient(box.topLeft(), box.bottomLeft())
            g.setColorAt(0, QColor("#ff6b6f")); g.setColorAt(1, ACCENT)
            p.setBrush(g)
            p.drawRoundedRect(box, 5, 5)
            if bw > 22:
                p.setPen(QColor("#fff"))
                p.drawText(box, Qt.AlignCenter, short(code))
                p.setPen(Qt.NoPen)
            x += bw + w * delay / total
        p.setPen(QColor("#9B9BAA"))
        p.setFont(QFont("Inter", 8))
        secs = sum(h + d for _, h, d in self.steps) / 1000
        p.drawText(QRectF(4, self.height() - 16, self.width() - 8, 14), Qt.AlignRight,
                   f"{len(self.steps)} pasos · {secs:.2f} s" if self.steps else "Macro vacía")


class MacroDialog(QDialog):
    def __init__(self, parent, name, blk, live):
        super().__init__(parent)
        self.setWindowTitle(f"Macro de {name}")
        self.setMinimumSize(720, 620)
        self.blk = bytearray(blk)
        self.live = live
        self.recording = False
        self.rec = []
        v = QVBoxLayout(self)
        v.setContentsMargins(22, 18, 22, 18)
        v.setSpacing(12)
        v.addWidget(QLabel(f"<span style='font-size:18px; font-weight:700'>Macro del botón {name}</span><br>"
                           "<span style='color:#9B9BAA'>Secuencia de pulsaciones que se ejecuta al pulsar "
                           "el botón trasero (hasta 30 pasos)</span>"))
        self.tl = Timeline()
        v.addWidget(self.tl)
        flags = QHBoxLayout()
        self.en, self.hold, self.loop = Toggle(), Toggle(), Toggle()
        for t, txt in ((self.en, "Macro activa"), (self.hold, "Solo mientras se mantiene"),
                       (self.loop, "Repetir en bucle")):
            flags.addWidget(toggle_row(txt, t))
            flags.addSpacing(12)
        v.addLayout(flags)
        f = self.blk[7]
        self.en.set(bool(f & 1)); self.hold.set(bool(f & 2)); self.loop.set(bool(f & 4))
        rec = QHBoxLayout()
        self.btn_rec = QPushButton("●  Grabar desde el mando")
        self.btn_rec.setCheckable(True)
        self.btn_rec.clicked.connect(self._rec_toggle)
        self.btn_rec.setEnabled(live.available)
        if not live.available:
            self.btn_rec.setToolTip("No se detecta el mando como gamepad para grabar")
        self.rec_lab = QLabel(""); self.rec_lab.setObjectName("muted")
        rec.addWidget(self.btn_rec); rec.addWidget(self.rec_lab, 1)
        v.addLayout(rec)
        self.tbl = QTableWidget(0, 3)
        self.tbl.setHorizontalHeaderLabels(["Tecla", "Mantener (ms)", "Espera después (ms)"])
        hh = self.tbl.horizontalHeader()
        hh.setSectionResizeMode(0, QHeaderView.Stretch)
        hh.setSectionResizeMode(1, QHeaderView.ResizeToContents)
        hh.setSectionResizeMode(2, QHeaderView.ResizeToContents)
        self.tbl.verticalHeader().setDefaultSectionSize(38)
        v.addWidget(self.tbl, 1)
        br = QHBoxLayout()
        for txt, fn in (("+  Añadir paso", self._add), ("−  Quitar paso", self._del), ("Vaciar", self._clear)):
            b = QPushButton(txt); b.clicked.connect(fn); br.addWidget(b)
        br.addStretch()
        cancel = QPushButton("Cancelar"); cancel.clicked.connect(self.reject)
        ok = QPushButton("Listo"); ok.setObjectName("primary"); ok.clicked.connect(self.accept)
        br.addWidget(cancel); br.addWidget(ok)
        v.addLayout(br)
        n = min(self.blk[10], 30)
        for i in range(n):
            q = 11 + 5 * i
            d = int.from_bytes(self.blk[q + 3:q + 5], "big") if i < 29 else 0
            self._row(self.blk[q], int.from_bytes(self.blk[q + 1:q + 3], "big"), d)
        self._sync()
        live.code.connect(self._on_code)

    def _row(self, code=0x09, hold=100, delay=100):
        r = self.tbl.rowCount()
        self.tbl.insertRow(r)
        c = QComboBox(); c.setMaxVisibleItems(25)
        for k, n in L.ALL_KEYS:
            c.addItem(n, k)
        i = c.findData(code)
        if i < 0:
            c.addItem(f"0x{code:02X}", code); i = c.count() - 1
        c.setCurrentIndex(i)
        h = QSpinBox(); h.setRange(0, 65535); h.setValue(hold)
        d = QSpinBox(); d.setRange(0, 65535); d.setValue(delay)
        c.currentIndexChanged.connect(self._sync); h.valueChanged.connect(self._sync); d.valueChanged.connect(self._sync)
        self.tbl.setCellWidget(r, 0, c); self.tbl.setCellWidget(r, 1, h); self.tbl.setCellWidget(r, 2, d)

    def steps(self):
        return [(self.tbl.cellWidget(i, 0).currentData(), self.tbl.cellWidget(i, 1).value(),
                 self.tbl.cellWidget(i, 2).value()) for i in range(self.tbl.rowCount())]

    def _sync(self):
        self.tl.set(self.steps())

    def _add(self):
        if self.tbl.rowCount() < 30:
            self._row(); self._sync()

    def _del(self):
        r = self.tbl.currentRow()
        if r < 0:
            r = self.tbl.rowCount() - 1
        if r >= 0:
            self.tbl.removeRow(r); self._sync()

    def _clear(self):
        self.tbl.setRowCount(0); self._sync()

    def _rec_toggle(self, on):
        self.recording = on
        if on:
            self.rec = []
            self.btn_rec.setText("■  Detener grabación")
            self.rec_lab.setText("Pulsa en el mando la secuencia que quieres grabar…")
        else:
            self.btn_rec.setText("●  Grabar desde el mando")
            self._finish_rec()

    def _on_code(self, code, pressed, t):
        if not self.recording:
            return
        if pressed:
            self.rec.append([code, t, None])
        else:
            for ev in reversed(self.rec):
                if ev[0] == code and ev[2] is None:
                    ev[2] = t
                    break
        self.rec_lab.setText(f"Grabando… {len(self.rec)} pulsaciones")

    def _finish_rec(self):
        evs = [e for e in sorted(self.rec, key=lambda e: e[1]) if e[2] is not None][:30]
        if not evs:
            self.rec_lab.setText("No se grabó ninguna pulsación.")
            return
        self.tbl.setRowCount(0)
        for i, (code, t0, t1) in enumerate(evs):
            hold = int((t1 - t0) * 1000)
            delay = int(max(0, evs[i + 1][1] - t1) * 1000) if i + 1 < len(evs) else 0
            self._row(code, min(hold, 65535), min(delay, 65535))
        self._sync()
        self.en.set(True)
        self.rec_lab.setText(f"Grabados {len(evs)} pasos. Revisa los tiempos si quieres y pulsa «Listo».")

    def result_block(self):
        b = bytearray(self.blk)
        b[7] = (b[7] & ~7) | int(self.en.isChecked()) | (int(self.hold.isChecked()) << 1) | (int(self.loop.isChecked()) << 2)
        st = self.steps()
        b[10] = len(st)
        body = bytearray(len(b) - 11)
        for i, (k, h, d) in enumerate(st):
            q = 5 * i
            body[q] = k
            body[q + 1:q + 3] = h.to_bytes(2, "big")
            if i < 29:
                body[q + 3:q + 5] = d.to_bytes(2, "big")
        b[11:] = body
        return bytes(b)

    def done(self, r):
        try:
            self.live.code.disconnect(self._on_code)
        except Exception:
            pass
        super().done(r)


# ================================================================ ventana principal
class Main(QMainWindow):
    def __init__(self):
        super().__init__()
        self.setWindowTitle(APP)
        self.setWindowIcon(QIcon.fromTheme("input-gaming"))
        self.resize(1320, 840)
        self.setMinimumSize(1120, 740)
        self.pad = None
        self.orig, self.cur = {}, {}
        self.profile, self.active = 1, None
        self.busy = False
        self.backed_up = False
        self.bridge = Bridge()
        self.bridge.done.connect(lambda cb, r: cb(r))
        self.bridge.failed.connect(self._on_fail)
        self.live = LiveInput()
        self._build()
        self.live.part.connect(self._live_part)
        self.live.axes.connect(self._live_axes)
        self.watch = QTimer(self)          # reconexión automática al despertar el mando
        self.watch.timeout.connect(self._watch_device)
        self.watch.start(2000)
        self.connect_pad()

    def _watch_device(self):
        if self.busy:
            return
        state, path = L.device_state()
        if self.pad and (state != "ok" or path != self.pad.path):
            self.pad.close()
            self.pad = None
            self.live.close()
            self._enable(False)
            self._conn_state(state)
            self.set_status("Se perdió la conexión con el mando.")
        elif not self.pad and state == "ok":
            self.connect_pad(quiet=True)
        elif not self.pad:
            self._conn_state(state)

    # ---------------------------------------------------- tareas en segundo plano
    def run(self, job, then, msg, quiet=False):
        if self.busy:
            return
        self.busy = True
        self._quiet = quiet
        self._enable(False)
        self.set_status(msg)

        def work():
            try:
                r = job()
                self.bridge.done.emit(lambda res: self._finish(then, res), r)
            except L.C2Error as e:
                self.bridge.failed.emit(f"{e.kind}|{e}")
            except Exception as e:
                self.bridge.failed.emit(f"error|{e}")
        threading.Thread(target=work, daemon=True).start()

    def _finish(self, then, res):
        self.busy = False
        then(res)
        self._enable(self.pad is not None and bool(self.orig))

    def _on_fail(self, err):
        kind, _, msg = err.partition("|")
        self.busy = False
        self._enable(self.pad is not None and bool(self.orig))
        self.set_status(msg)
        if kind in ("asleep", "absent"):
            self._conn_state(kind)          # se reconecta solo cuando aparezca
            return
        if not self.pad:
            self._conn_chip(False)
        if not self._quiet:
            QMessageBox.warning(self, APP, msg)

    def _conn_state(self, state):
        txt = {"asleep": "<span style='color:#f5a524'>●</span>  Mando dormido · pulsa el botón Home para despertarlo",
               "absent": "<span style='color:#E5484D'>●</span>  Mando no conectado · conecta el receptor o el cable",
               "ok": "<span style='color:#f5a524'>●</span>  Conectando…"}.get(state, "")
        self.conn.setText(txt)
        for n, b in self.tabs.items():
            b.setText(f"Perfil {n}")

    def _enable(self, on):
        self.grid_w.setEnabled(on)
        for w in (self.btn_activate, self.btn_reload, self.btn_backup):
            w.setEnabled(on)
        for b in self.tabs.values():
            b.setEnabled(on)
        self.btn_connect.setEnabled(not self.busy)
        self.update_pending()

    def set_status(self, txt):
        self.status.setText(txt)

    # ---------------------------------------------------- conexión
    def connect_pad(self, quiet=False):
        if self.pad:
            self.pad.close()
            self.pad = None
        self.live.open()

        def job():
            pad = L.Pad()
            banks = {b: pad.read_bank(b) for b in L.BANKS}
            return pad, banks, pad.active_profile()

        def then(r):
            self.pad, banks, self.active = r
            self.orig = dict(banks)
            self.cur = {b: bytearray(v) for b, v in banks.items()}
            self.profile = self.active
            self.populate()
            self._conn_chip(True)
            self.set_status("Configuración leída del mando. Haz clic en cualquier botón del dibujo para cambiarlo.")
        self.run(job, then, "Leyendo la configuración del mando…", quiet)

    def _conn_chip(self, ok, err=None):
        if ok:
            self.conn.setText(f"<span style='color:#46d483'>●</span>  Conectado · perfil activo en el mando: <b>{self.active}</b>")
        else:
            self.conn.setText("<span style='color:#E5484D'>●</span>  Sin conexión")
        for n, b in self.tabs.items():
            b.setText(f"Perfil {n}" + ("  •" if ok and n == self.active else ""))

    def reload(self):
        if self.pending() and QMessageBox.question(
                self, APP, "Hay cambios sin aplicar. ¿Descartarlos y releer el mando?") != QMessageBox.Yes:
            return
        self.connect_pad()

    # ---------------------------------------------------- datos
    def P(self):
        return self.cur[self.profile]

    def setb(self, off, val, bank=None):
        self.cur[self.profile if bank is None else bank][off] = val & 0xFF
        self.update_pending()

    def pending(self):
        return sum(len(L.diff_runs(self.orig[b], self.cur[b])) for b in L.WRITABLE_BANKS if b in self.orig)

    def update_pending(self):
        if not self.orig:
            self.pend.setText(""); self.btn_apply.setEnabled(False); self.btn_discard.setEnabled(False)
            return
        n = sum(sum(len(d) for _, d in L.diff_runs(self.orig[b], self.cur[b]))
                for b in L.WRITABLE_BANKS)
        self.pend.setText(f"<span style='color:#E5484D'>●</span> {n} bytes con cambios sin aplicar" if n
                          else "<span style='color:#46d483'>●</span> Todo guardado en el mando")
        self.btn_apply.setEnabled(bool(n) and not self.busy)
        self.btn_discard.setEnabled(bool(n) and not self.busy)

    def discard(self):
        self.cur = {b: bytearray(v) for b, v in self.orig.items()}
        self.populate()
        self.set_status("Cambios descartados.")

    def save_backup(self, path, banks):
        os.makedirs(os.path.dirname(path), exist_ok=True)
        with open(path, "w") as f:
            json.dump({"fecha": datetime.datetime.now().isoformat(timespec="seconds"),
                       "perfil_activo": self.active,
                       "bancos": {str(b): bytes(v).hex() for b, v in banks.items()}}, f, indent=1)

    def apply(self):
        plan = [(b, o, d) for b in sorted(L.WRITABLE_BANKS) for o, d in L.diff_runs(self.orig[b], self.cur[b])]
        if not plan:
            return
        if not self.backed_up:
            stamp = datetime.datetime.now().strftime("%Y%m%d-%H%M%S")
            self.save_backup(os.path.join(DATA_DIR, f"auto-{stamp}.json"), self.orig)
            self.backed_up = True
        pad = self.pad

        def job():
            done, err = 0, None
            try:
                for b, o, d in plan:
                    pad.write(b, o, d)
                    done += 1
            except Exception as e:
                err = str(e)
            return done, {b: pad.read_bank(b) for b in L.WRITABLE_BANKS}, err

        def then(r):
            done, fresh, err = r
            self.orig.update(fresh)
            self.update_pending()
            if err:
                self.set_status(f"Error tras {done} de {len(plan)} escrituras: {err}")
                QMessageBox.warning(self, APP, f"La escritura se interrumpió: {err}\nLo que falta sigue pendiente.")
            else:
                self.set_status(f"✓ Aplicado y verificado en el mando ({done} escrituras).")
        self.run(job, then, "Escribiendo en el mando…")

    def activate_profile(self):
        n = self.profile

        def then(_):
            self.active = n
            self._conn_chip(True)
            self.set_status(f"Perfil {n} activado en el mando.")
        self.run(lambda: self.pad.switch_profile(n), then, f"Activando perfil {n}…")

    # ---------------------------------------------------- construcción
    def _build(self):
        root = Backdrop()
        v = QVBoxLayout(root)
        v.setContentsMargins(18, 10, 18, 10)
        v.setSpacing(12)
        v.addLayout(self._topbar())
        self.grid_w = QWidget()
        g = QGridLayout(self.grid_w)
        g.setContentsMargins(0, 0, 0, 0)
        g.setSpacing(14)
        g.addWidget(self._card_lights(), 0, 0)
        g.addWidget(self._card_triggers(), 1, 0)
        g.addWidget(self._card_controller(), 0, 1)
        g.addWidget(self._card_sticks(), 1, 1)
        g.addWidget(self._card_general(), 0, 2)
        g.addWidget(self._card_buttons(), 1, 2)
        g.setColumnStretch(0, 10); g.setColumnStretch(1, 15); g.setColumnStretch(2, 11)
        g.setRowStretch(0, 12); g.setRowStretch(1, 9)
        v.addWidget(self.grid_w, 1)
        v.addLayout(self._bottombar())
        self.setCentralWidget(root)
        self._enable(False)

    def _topbar(self):
        h = QHBoxLayout()
        brand = QLabel("<span style='font-size:20px; font-weight:800; letter-spacing:2px'>CYCLONE 2</span>"
                       "<span style='color:#E5484D; font-size:12px; font-weight:700; letter-spacing:2px'>"
                       "&nbsp;&nbsp;CONFIGURADOR</span>")
        h.addWidget(brand)
        h.addStretch()
        self.tabs = {}
        grp = QButtonGroup(self)
        for n in range(1, 5):
            b = QPushButton(f"Perfil {n}")
            b.setObjectName("tab"); b.setCheckable(True); b.setCursor(Qt.PointingHandCursor)
            b.clicked.connect(lambda _, n=n: self._switch_edit(n))
            grp.addButton(b)
            self.tabs[n] = b
            h.addWidget(b)
        self.btn_activate = QPushButton("▶  Usar en el mando")
        self.btn_activate.setToolTip("Hace que el perfil que estás viendo sea el activo en el mando")
        self.btn_activate.clicked.connect(self.activate_profile)
        h.addSpacing(8)
        h.addWidget(self.btn_activate)
        h.addStretch()
        self.btn_backup = QToolButton()
        self.btn_backup.setText("Respaldos  ▾")
        self.btn_backup.setPopupMode(QToolButton.InstantPopup)
        self.btn_backup.setStyleSheet("QToolButton{background:rgba(255,255,255,0.07);border:1px solid rgba(255,255,255,0.09);"
                                      "border-radius:8px;padding:6px 12px;} QToolButton::menu-indicator{image:none;}")
        m = QMenu(self)
        m.addAction("Guardar respaldo…", self._backup)
        m.addAction("Cargar respaldo…", self._restore)
        m.addSeparator()
        m.addAction("Abrir carpeta de respaldos", lambda: (os.makedirs(DATA_DIR, exist_ok=True),
                                                         subprocess.Popen(["xdg-open", DATA_DIR])))
        self.btn_backup.setMenu(m)
        self.btn_reload = QPushButton("⟳  Releer")
        self.btn_reload.clicked.connect(self.reload)
        self.btn_connect = QPushButton("Reconectar")
        self.btn_connect.clicked.connect(self.connect_pad)
        for w in (self.btn_backup, self.btn_reload, self.btn_connect):
            h.addWidget(w)
        return h

    def _bottombar(self):
        h = QHBoxLayout()
        self.hint = QLabel("")
        self.hint.setObjectName("small")
        self.status = QLabel("")
        self.status.setObjectName("muted")
        col = QVBoxLayout(); col.setSpacing(2)
        col.addWidget(self.hint); col.addWidget(self.status)
        h.addLayout(col, 1)
        self.pend = QLabel(""); self.pend.setObjectName("small")
        h.addWidget(self.pend)
        h.addSpacing(10)
        self.btn_discard = QPushButton("Descartar")
        self.btn_discard.clicked.connect(self.discard)
        self.btn_apply = QPushButton("Aplicar al mando")
        self.btn_apply.setObjectName("primary")
        self.btn_apply.clicked.connect(self.apply)
        h.addWidget(self.btn_discard); h.addWidget(self.btn_apply)
        ver = QLabel(f"<a href='{REPO_URL}' style='color:#9B9BAA; text-decoration:none'>{VERSION} · GitHub</a>")
        ver.setOpenExternalLinks(True)
        ver.setToolTip(REPO_URL)
        h.addSpacing(10); h.addWidget(ver)
        return h

    def _hover(self, parts, hint):
        self.ctrl.focus = set(parts)
        self.ctrl.update()
        self.hint.setText(hint or self.default_hint)

    default_hint = "💡 Haz clic en un botón del dibujo para cambiar su función. Pulsa el mando real y verás qué botón es."

    # --- tarjeta mando
    def _card_controller(self):
        c = Card("Mando", "🎮", self.default_hint, (), self._hover)
        self.ctrl = ControllerView()
        self.ctrl.partClicked.connect(self.edit_button)
        self.ctrl.partHovered.connect(self._ctrl_hover)
        self.ctrl.setMinimumHeight(270)
        c.body.addWidget(self.ctrl, 1)
        self.conn = QLabel("<span style='color:#E5484D'>●</span>  Sin conexión")
        self.conn.setObjectName("small")
        c.header.addWidget(self.conn)
        return c

    def _ctrl_hover(self, name):
        if not name or not self.cur:
            self.hint.setText(self.default_hint)
            return
        code = current_map(self.P(), name)
        own = "nada" if SPECS[name]["own"] is not None else "su función original"
        self.hint.setText(f"🎯 <b>{name}</b> → {L.key_name(code) if code is not None else own}"
                          "  ·  clic para cambiarlo")

    # --- luces
    def _card_lights(self):
        c = Card("Luces", "✦", "Luces del mando: efecto, brillo, velocidad y color de cada zona. "
                 "Son comunes a todos los perfiles.", ("LED",), self._hover)
        row = QHBoxLayout()
        lab = QLabel("Efecto"); lab.setObjectName("small")
        row.addWidget(lab); row.addStretch()
        self.anim = Segmented([(0, "I"), (1, "II"), (2, "III"), (3, "IV")], round_=True)
        self.anim.changed.connect(self._anim_changed)
        row.addWidget(self.anim)
        c.body.addLayout(row)
        pg = QGridLayout(); pg.setSpacing(6)
        for i, (key, txt) in enumerate((("fijo", "Fijo"), ("arcoiris", "Arcoíris"), ("pulso", "Pulso"),
                                        ("alterno", "Alterno"), ("blanco", "Blanco"), ("apagado", "Apagado"))):
            b = QPushButton(txt); b.setCursor(Qt.PointingHandCursor)
            b.clicked.connect(lambda _, k=key: self._preset(k))
            pg.addWidget(b, i // 3, i % 3)
        c.body.addLayout(pg)
        self.bright = ValueSlider("Brillo", 0, 100)
        self.bright.valueChanged.connect(lambda v: self.setb(L.anim_base(self._anim()) + 3, v, L.LIGHT_BANK))
        self.speed = ValueSlider("Velocidad", 0, 20, "")
        self.speed.valueChanged.connect(lambda v: self.setb(L.anim_base(self._anim()) + 2, 20 - v, L.LIGHT_BANK))
        c.body.addWidget(self.bright)
        c.body.addWidget(self.speed)
        zr = QHBoxLayout()
        self.swatch = {}
        for label, z in L.LIGHT_ZONES:
            col = QVBoxLayout(); col.setSpacing(3)
            b = QPushButton(); b.setFixedSize(34, 34); b.setCursor(Qt.PointingHandCursor)
            b.setToolTip(f"Color fijo para: {label}")
            b.clicked.connect(lambda _, z=z, n=label: self._pick_color(z, n))
            t = QLabel(label.replace("Indicador superior", "Indicador")); t.setObjectName("muted")
            t.setAlignment(Qt.AlignCenter)
            col.addWidget(b, 0, Qt.AlignHCenter); col.addWidget(t)
            self.swatch[z] = b
            zr.addLayout(col)
        c.body.addLayout(zr)
        c.body.addStretch()
        return c

    def _anim(self):
        return min(self.cur[L.LIGHT_BANK][L.LIGHT_ACTIVE], 3) if self.cur else 0

    def _anim_changed(self, k):
        self.setb(L.LIGHT_ACTIVE, k, L.LIGHT_BANK)
        self.populate_lights()

    def _frames(self, frames):
        """frames = lista de listas de 5 colores (r,g,b) por zona."""
        base = L.anim_base(self._anim())
        self.setb(base, len(frames), L.LIGHT_BANK)
        for f in range(8):
            fr = frames[f % len(frames)]
            for z in range(5):
                o = base + 4 + 15 * f + 3 * z
                for i in range(3):
                    self.setb(o + i, fr[z][i], L.LIGHT_BANK)

    def _zone_colors(self):
        base = L.anim_base(self._anim())
        lb = self.cur[L.LIGHT_BANK]
        return [tuple(lb[base + 4 + 3 * z: base + 7 + 3 * z]) for z in range(5)]

    def _preset(self, kind):
        cur = self._zone_colors()
        if all(sum(c) < 30 for c in cur) and kind in ("fijo", "pulso", "alterno"):
            cur = [(229, 72, 77)] * 5
        if kind == "fijo":
            frames = [cur]
        elif kind == "blanco":
            frames = [[(255, 255, 255)] * 5]
        elif kind == "apagado":
            frames = [[(0, 0, 0)] * 5]
        elif kind == "pulso":
            frames = [cur, [tuple(v // 4 for v in c) for c in cur]]
        elif kind == "alterno":
            a, b = cur[0], cur[1] if cur[1] != cur[0] else (40, 120, 255)
            frames = [[a, b, a, a, b], [b, a, b, b, a]]
        else:  # arcoíris
            frames = []
            for f in range(8):
                r, g, b = colorsys.hsv_to_rgb(f / 8, 1, 1)
                frames.append([(int(r * 255), int(g * 255), int(b * 255))] * 5)
        self._frames(frames)
        self.populate_lights()
        self.set_status(f"Ajuste de luces «{kind}» preparado. Pulsa «Aplicar al mando» para verlo.")

    def _pick_color(self, z, label):
        r, g, b = self._zone_colors()[z]
        col = QColorDialog.getColor(QColor(r, g, b), self, f"Color: {label}")
        if not col.isValid():
            return
        base = L.anim_base(self._anim())
        for f in range(8):
            o = base + 4 + 15 * f + 3 * z
            for i, val in enumerate((col.red(), col.green(), col.blue())):
                self.setb(o + i, val, L.LIGHT_BANK)
        self.populate_lights()

    # --- gatillos
    def _card_triggers(self):
        c = Card("Gatillos", "◢", "Gatillos LT/RT: recorrido muerto al inicio y al final, y gatillo rápido "
                 "(se activa con muy poco recorrido).", ("LT", "RT"), self._hover)
        self.trig_ui = {}
        for name, base in L.TRIGGERS.items():
            bar = TriggerBar(name)
            dzi = ValueSlider("Zona muerta inicial", 0, 100)
            dzo = ValueSlider("Final del recorrido", 0, 100)
            hair = Segmented([(0, "Normal"), (0x81, "Gatillo rápido")])
            dzi.valueChanged.connect(lambda v, b=base: self._dz(b, 3, v))
            dzo.valueChanged.connect(lambda v, b=base: self._dz(b, 4, v))
            hair.changed.connect(lambda v, b=base: self.setb(b + 12, v))
            c.body.addWidget(bar)
            c.body.addWidget(dzi); c.body.addWidget(dzo); c.body.addWidget(hair)
            if name == "LT":
                sep = QWidget(); sep.setFixedHeight(4); c.body.addWidget(sep)
            self.trig_ui[base] = (bar, dzi, dzo, hair)
        c.body.addStretch()
        return c

    def _dz(self, base, rel, v):
        self.setb(base + 2, 1)          # activar zonas personalizadas
        self.setb(base + rel, v)
        self.populate_visuals()

    # --- sticks
    def _card_sticks(self):
        c = Card("Sticks", "◎", "Sticks: el círculo rojo es la zona muerta (ignora movimientos pequeños), "
                 "la línea discontinua el límite exterior. Mueve los sticks del mando para ver la respuesta.",
                 ("L3", "R3"), self._hover)
        h = QHBoxLayout(); h.setSpacing(18)
        self.stick_ui = {}
        for name, base in L.STICKS.items():
            col = QVBoxLayout()
            t = QLabel(f"Stick {name.lower()}"); t.setObjectName("small"); t.setAlignment(Qt.AlignCenter)
            view = StickView()
            dzi = ValueSlider("Zona muerta", 0, 100)
            dzo = ValueSlider("Límite exterior", 0, 100)
            shape = Segmented([(0, "Círculo"), (1, "Cuadrado")])
            dzi.valueChanged.connect(lambda v, b=base: self._dz(b, 3, v))
            dzo.valueChanged.connect(lambda v, b=base: self._dz(b, 4, v))
            shape.changed.connect(lambda v, b=base: (self.setb(b + 1, v), self.populate_visuals()))
            for w in (t, view, dzi, dzo, shape):
                col.addWidget(w)
            col.setStretch(1, 1)
            h.addLayout(col)
            self.stick_ui[base] = (view, dzi, dzo, shape)
        c.body.addLayout(h, 1)
        return c

    # --- general (vibración y opciones)
    def _card_general(self):
        c = Card("Vibración y opciones", "≋", "Intensidad de los motores de vibración (en %), "
                 "frecuencia de sondeo y opciones del perfil.",
                 (), self._hover)
        self.motor = {}
        for off, txt in ((L.MOTOR_L, "Motor izquierdo (fuerte)"), (L.MOTOR_R, "Motor derecho (suave)")):
            lab = QLabel(txt); lab.setObjectName("small")
            seg = Segmented([(v, t) for v, t in MOTOR_LEVELS])
            seg.changed.connect(lambda v, o=off: self.setb(o, v))
            c.body.addWidget(lab); c.body.addWidget(seg)
            self.motor[off] = seg
        lab = QLabel("Frecuencia de sondeo (más alta = menos latencia)"); lab.setObjectName("small")
        self.rate = Segmented([(0, "250 Hz"), (1, "500 Hz"), (2, "1000 Hz")])
        self.rate.changed.connect(lambda v: self.setb(L.REPORT_RATE, v))
        c.body.addWidget(lab); c.body.addWidget(self.rate)
        self.flag_t = {}
        for off, txt in ((L.DPAD_DIAG, "Bloquear diagonales de la cruceta"),
                         (L.ABXY_X, "Intercambiar A/B y X/Y (XInput)"),
                         (L.ABXY_SW, "Intercambiar A/B y X/Y (Switch)")):
            t = Toggle()
            t.toggled.connect(lambda on, o=off: self.setb(o, (self.P()[o] & ~1) | int(on)))
            c.body.addWidget(toggle_row(txt, t))
            self.flag_t[off] = t
        c.body.addStretch()
        return c

    # --- botones
    def _card_buttons(self):
        c = Card("Botones", "⊕", "Reasigna botones: clic en una fila o en el dibujo. "
                 "Rojo = cambiado, T = turbo, M = macro.", (), self._hover)
        w = QWidget()
        g = QVBoxLayout(w); g.setContentsMargins(0, 0, 4, 0); g.setSpacing(2)
        self.rows = {}
        for name in ROW_ORDER:
            r = ButtonRow(name)
            r.clicked.connect(self.edit_button)
            r.hovered.connect(lambda n: (setattr(self.ctrl, "focus", {n} if n else set()), self.ctrl.update(),
                                         self._ctrl_hover(n)))
            g.addWidget(r)
            self.rows[name] = r
        g.addStretch()
        sa = QScrollArea(); sa.setWidgetResizable(True); sa.setWidget(w)
        c.body.addWidget(sa, 1)
        return c

    # ---------------------------------------------------- edición de botones
    def edit_button(self, name):
        if not self.cur or name not in SPECS:
            return
        sp = SPECS[name]
        if sp["own"] is not None:
            return self.edit_paddle(name)
        d = ButtonDialog(self, name, self.P())
        if d.exec() != QDialog.Accepted:
            return
        self._store_button(name, *d.values())

    def _store_button(self, name, code, turbo, speed, toggle):
        sp = SPECS[name]
        if code is None:
            if sp["own"] is not None:
                self.setb(sp["map_en"], 1); self.setb(sp["val"], sp["own"])
            else:
                self.setb(sp["map_en"], 0)
        else:
            self.setb(sp["map_en"], 1); self.setb(sp["val"], code)
        self.setb(sp["turbo"], int(turbo))
        if turbo:
            self.setb(sp["speed"], speed)
        self.setb(sp["toggle"], int(toggle))
        self.populate_buttons()
        self.set_status(f"{name} modificado. Pulsa «Aplicar al mando» para guardarlo.")

    def edit_paddle(self, name):
        off, own = L.PADDLES[name]
        menu = QMenu(self)
        a1 = menu.addAction("Cambiar función del botón…")
        a2 = menu.addAction("Editar macro…")
        blk = self.P()[off:off + L.PADDLE_LEN]
        a3 = menu.addAction("Desactivar macro" if blk[7] & 1 else "Activar macro")
        act = menu.exec(self.cursor().pos())
        if act == a1:
            d = ButtonDialog(self, name, self.P())
            if d.exec() == QDialog.Accepted:
                self._store_button(name, *d.values())
        elif act == a2:
            d = MacroDialog(self, name, blk, self.live)
            if d.exec() == QDialog.Accepted:
                nb = d.result_block()
                for i, b in enumerate(nb):
                    if b != self.P()[off + i]:
                        self.setb(off + i, b)
                self.populate_buttons()
                self.set_status(f"Macro de {name} modificada. Pulsa «Aplicar al mando» para guardarla.")
        elif act == a3:
            self.setb(off + 7, blk[7] ^ 1)
            self.populate_buttons()

    # ---------------------------------------------------- vista en vivo
    def _live_part(self, name, on):
        (self.ctrl.pressed.add if on else self.ctrl.pressed.discard)(name)
        self.ctrl.update()

    def _live_axes(self, a):
        self.ctrl.sticks = {"L": a["L"], "R": a["R"]}
        self.ctrl.trig = {"LT": a["LT"], "RT": a["RT"]}
        self.ctrl.update()
        views = list(self.stick_ui.values())
        views[0][0].set_pos(*a["L"]); views[1][0].set_pos(*a["R"])
        bars = list(self.trig_ui.values())
        bars[0][0].set_value(a["LT"]); bars[1][0].set_value(a["RT"])

    # ---------------------------------------------------- respaldos
    def _backup(self):
        os.makedirs(DATA_DIR, exist_ok=True)
        stamp = datetime.datetime.now().strftime("%Y%m%d-%H%M%S")
        path, _ = QFileDialog.getSaveFileName(self, "Guardar respaldo",
                                              os.path.join(DATA_DIR, f"cyclone2-{stamp}.json"), "JSON (*.json)")
        if path:
            self.save_backup(path, self.orig)
            self.set_status(f"Respaldo guardado en {path}")

    def _restore(self):
        path, _ = QFileDialog.getOpenFileName(self, "Cargar respaldo", DATA_DIR, "JSON (*.json)")
        if not path:
            return
        try:
            saved = json.load(open(path))["bancos"]
            new = {}
            for b in L.WRITABLE_BANKS:
                data = bytes.fromhex(saved[str(b)])
                if len(data) != L.BANKS[b]:
                    raise ValueError(f"banco {b} con tamaño incorrecto")
                new[b] = bytearray(data)
        except Exception as e:
            QMessageBox.warning(self, APP, f"No se pudo leer el respaldo: {e}")
            return
        self.cur.update(new)
        self.populate()
        self.set_status("Respaldo cargado como cambios pendientes. Pulsa «Aplicar al mando» para escribirlo.")

    # ---------------------------------------------------- rellenar interfaz
    def _switch_edit(self, n):
        self.profile = n
        if self.cur:
            self.populate()

    def populate(self):
        p = self.P()
        self.tabs[self.profile].setChecked(True)
        for off, seg in self.motor.items():
            seg.set(p[off])
        self.rate.set(p[L.REPORT_RATE])
        for off, t in self.flag_t.items():
            t.set(bool(p[off] & 1))
        for base, (bar, dzi, dzo, hair) in self.trig_ui.items():
            dzi.set(p[base + 3]); dzo.set(p[base + 4]); hair.set(p[base + 12])
        for base, (view, dzi, dzo, shape) in self.stick_ui.items():
            dzi.set(p[base + 3]); dzo.set(p[base + 4]); shape.set(p[base + 1])
        self.populate_visuals()
        self.populate_buttons()
        self.populate_lights()
        self.update_pending()

    def populate_visuals(self):
        p = self.P()
        for base, (bar, *_rest) in self.trig_ui.items():
            bar.set(p[base + 3], p[base + 4])
        for base, (view, *_rest) in self.stick_ui.items():
            view.set(p[base + 3], p[base + 4], bool(p[base + 1]))

    def populate_buttons(self):
        p = self.P()
        remapped = set()
        for name, row in self.rows.items():
            sp = SPECS[name]
            code = current_map(p, name)
            badges = ("T " if p[sp["turbo"]] else "") + ("⟲ " if p[sp["toggle"]] else "")
            if sp["own"] is not None:
                off = L.PADDLES[name][0]
                if p[off + 7] & 1:
                    badges += f"M({p[off + 10]})"
                if code is None:
                    row.set("–", False, "Nada (sin acción)", badges.strip(), dim=True)
                else:
                    row.set(short(code), True, L.key_name(code), badges.strip())
                    remapped.add(name)
            elif code is None:
                row.set(short(NAME_CODE.get(name, 0)), False, "Original", badges.strip(), dim=True)
            else:
                row.set(short(code), True, L.key_name(code), badges.strip())
                remapped.add(name)
            if badges.strip():
                remapped.add(name)
        self.ctrl.remapped = remapped
        self.ctrl.update()

    def populate_lights(self):
        k = self._anim()
        self.anim.set(k)
        lb = self.cur[L.LIGHT_BANK]
        base = L.anim_base(k)
        self.bright.set(lb[base + 3])
        self.speed.set(max(0, min(20, 20 - lb[base + 2])))
        cols = self._zone_colors()
        for z, b in self.swatch.items():
            r, g, bl = cols[z]
            b.setStyleSheet(f"QPushButton{{background:rgb({r},{g},{bl}); border:2px solid rgba(255,255,255,0.35);"
                            f"border-radius:17px;}} QPushButton:hover{{border:2px solid #E5484D;}}")
        # vista previa animada del efecto en el dibujo
        n = lb[base] if 1 <= lb[base] <= 8 else 1
        frames = []
        for f in range(n):
            o = base + 4 + 15 * f
            frames.append({z: QColor(*lb[o + 3 * z:o + 3 * z + 3]) for z in (0, 1, 3, 4)})
        bright = lb[base + 3] / 100
        self.ctrl.set_led_frames(frames, bright, max(0, min(20, 20 - lb[base + 2])))

    def closeEvent(self, ev):
        if self.orig and self.pending() and QMessageBox.question(
                self, APP, "Hay cambios sin aplicar. ¿Salir de todos modos?") != QMessageBox.Yes:
            ev.ignore()
            return
        if self.pad:
            self.pad.close()
        self.live.close()
        ev.accept()


def main():
    app = QApplication(sys.argv)
    app.setApplicationName(APP)
    app.setDesktopFileName("cyclone2-config")
    app.setStyle("Fusion")
    app.setStyleSheet(QSS)
    w = Main()
    w.show()
    sys.exit(app.exec())


if __name__ == "__main__":
    main()
