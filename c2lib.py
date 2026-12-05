"""c2lib - protocolo y mapa de configuración del GameSir Cyclone 2.

Canal HID vendor (página 0xFFF0): salida 0x0F = comando, entrada 0x10 = respuesta,
entrada 0x12 = estado en vivo (se ignora). Las escrituras tienen efecto inmediato
y persisten; no hay comando de "guardar".

Mapa tomado de la ingeniería inversa comunitaria (Yakuru-43/cyclone2-linux,
MiguelSanzBr/gamesir-cyclone2-linux, pedrosegato/gamesir-reverse-engineering).
"""
import glob, os, select, time

VENDOR = "3537"
CHUNK = 58
PROFILE_LEN = 680
LIGHT_BANK = 0x20
BANKS = {1: PROFILE_LEN, 2: PROFILE_LEN, 3: PROFILE_LEN, 4: PROFILE_LEN,
         5: PROFILE_LEN, LIGHT_BANK: 635}
BANK_NAMES = {1: "perfil1", 2: "perfil2", 3: "perfil3", 4: "perfil4",
              5: "shift", LIGHT_BANK: "luces"}
WRITABLE_BANKS = {1, 2, 3, 4, LIGHT_BANK}
FORBIDDEN_OPS = {0x17, 0xFC, 0xFD}          # firmware, DFU, calibración

# ---------------------------------------------------------------- códigos
GAMEPAD = [(0x01, "Cruceta arriba"), (0x02, "Cruceta abajo"),
           (0x03, "Cruceta izquierda"), (0x04, "Cruceta derecha"),
           (0x05, "LB"), (0x06, "RB"), (0x07, "L3"), (0x08, "R3"),
           (0x09, "A"), (0x0A, "B"), (0x0B, "X"), (0x0C, "Y"),
           (0x0D, "Home"), (0x0E, "View (Select)"), (0x0F, "Menu (Start)"),
           (0x10, "Captura"), (0x11, "L4"), (0x12, "R4"), (0x13, "LT"), (0x14, "RT"),
           (0x15, "Stick izq. arriba"), (0x16, "Stick izq. abajo"),
           (0x17, "Stick izq. izquierda"), (0x18, "Stick izq. derecha"),
           (0x19, "Stick der. arriba"), (0x1A, "Stick der. abajo"),
           (0x1B, "Stick der. izquierda"), (0x1C, "Stick der. derecha")]
_KB = ("ESC F1 F2 F3 F4 F5 F6 F7 F8 F9 F10 F11 F12 ` 1 2 3 4 5 6 7 8 9 0 - = "
       "Retroceso Tab Q W E R T Y U I O P [ ] \\ BloqMayús A S D F G H J K L ; ' "
       "Enter ShiftIzq Z X C V B N M , . / ShiftDer CtrlIzq Win AltIzq Espacio "
       "AltDer CtrlDer Insert Inicio RePág Supr Fin AvPág ↑ ↓ ← → BloqNum Num/ "
       "Num* Num- Num+ Num. NumEnter Num0 Num1 Num2 Num3 Num4 Num5 Num6 Num7 "
       "Num8 Num9 Play Stop Siguiente Anterior Vol+ Vol- Silencio").split(" ")
KEYBOARD = [(0x32 + i, "Tecla " + n) for i, n in enumerate(_KB)]
MOUSE = [(0xC8, "Ratón clic izq."), (0xC9, "Ratón clic central"),
         (0xCA, "Ratón clic der."), (0xCB, "Ratón botón 5"),
         (0xCC, "Ratón botón 4"), (0xCD, "Rueda arriba"), (0xCE, "Rueda abajo")]
SPECIAL = [(0xFF, "Ninguno (desactivado)")]
ALL_KEYS = GAMEPAD + KEYBOARD + MOUSE + SPECIAL
KEY_NAME = dict(ALL_KEYS)


def key_name(c):
    return KEY_NAME.get(c, f"0x{c:02X}")


# ---------------------------------------------------------------- perfil
NAME = (0x000, 32)
MOTOR_L, MOTOR_R = 0x020, 0x021            # 0/25/50/75/100
DPAD_DIAG, ABXY_X, ABXY_SW = 0x02B, 0x02C, 0x02D
REPORT_RATE = 0x02E                        # 0=250 1=500 2=1000 Hz

BUTTONS = [("A", 0x078), ("B", 0x07F), ("X", 0x086), ("Y", 0x08D),
           ("LB", 0x05C), ("RB", 0x063), ("L3", 0x06A), ("R3", 0x071),
           ("Cruceta arriba", 0x040), ("Cruceta abajo", 0x047),
           ("Cruceta izquierda", 0x04E), ("Cruceta derecha", 0x055),
           ("View (Select)", 0x09B), ("Menu (Start)", 0x0A2),
           ("Home", 0x094), ("Captura", 0x0A9)]
# bloque de botón: +0 turbo_en +1 turbo_vel +2 map_en +3..+5 teclas +6 toggle

PADDLES = {"L4": (0x0B0, 0x11), "R4": (0x14F, 0x12)}   # offset, código propio
PADDLE_LEN = 159
MACRO_STEPS = 30
# +7 flags (b0 activa, b1 mantener, b2 bucle) +8..9 ciclo BE16 +10 pasos +11 pasos

TRIGGERS = {"LT": 0x1EE, "RT": 0x20A}
# +2 dz_en +3 zona muerta inicial % +4 final % +12 gatillo rápido (0 / 0x81)
STICKS = {"Izquierdo": 0x226, "Derecho": 0x246}
# +1 forma (0 círculo, 1 cuadrado) +2 dz_en +3 zona muerta interior % +4 exterior %

# ---------------------------------------------------------------- luces
LIGHT_ACTIVE = 0x000                         # animación activa 0-3


def anim_base(k):
    return 1 + 124 * k
# +0 nº fotogramas +2 velocidad (20 - UI) +3 brillo % +4+15f+3z RGB


LIGHT_ZONES = [("Grip izquierdo", 0), ("Grip derecho", 1), ("Home", 3),
               ("Indicador superior", 4)]


# ---------------------------------------------------------------- HID
# PIDs en los que el mando acepta configuración (modo XInput):
# 100B = dongle 2.4 GHz con el mando enlazado, 1053 = cable.
CONFIG_PIDS = {"100B", "1053", "101D", "102A"}


def device_state():
    """("ok", ruta) | ("asleep", None) si solo está el dongle sin mando | ("absent", None)."""
    seen = False
    for node in sorted(glob.glob("/sys/class/hidraw/hidraw*")):
        dev = os.path.join(node, "device")
        try:
            uevent = open(os.path.join(dev, "uevent")).read().upper()
            desc = open(os.path.join(dev, "report_descriptor"), "rb").read()
        except OSError:
            continue
        if f":0000{VENDOR}:" not in uevent:
            continue
        seen = True
        pid = uevent.split(f":0000{VENDOR}:0000", 1)[1][:4]
        if pid in CONFIG_PIDS and b"\x06\xf0\xff" in desc:
            return "ok", "/dev/" + os.path.basename(node)
    return ("asleep", None) if seen else ("absent", None)


def find_hidraw():
    state, path = device_state()
    return path


class C2Error(Exception):
    def __init__(self, msg, kind="error"):
        super().__init__(msg)
        self.kind = kind


class Pad:
    def __init__(self, path=None):
        if not path:
            state, path = device_state()
            if state == "asleep":
                raise C2Error("El mando está dormido o apagado (solo responde el receptor). "
                              "Pulsa el botón Home para despertarlo.", "asleep")
            if state == "absent":
                raise C2Error("No encuentro el Cyclone 2 ni su receptor. ¿Está conectado?", "absent")
        self.path = path
        try:
            self.fd = os.open(self.path, os.O_RDWR)
        except PermissionError:
            raise C2Error(f"Sin permiso para {self.path}. Instala la regla udev "
                          "70-gamesir-cyclone2.rules y reconecta el mando.")
        self._drain()

    def close(self):
        try:
            os.close(self.fd)
        except OSError:
            pass

    def _drain(self):
        while select.select([self.fd], [], [], 0)[0]:
            os.read(self.fd, 64)

    def cmd(self, op, args=b"", want=None, timeout=0.5, retries=3):
        if op in FORBIDDEN_OPS:
            raise C2Error(f"comando 0x{op:02X} bloqueado por seguridad")
        pkt = (bytes([0x0F, op]) + bytes(args)).ljust(64, b"\0")
        for _ in range(retries):
            self._drain()
            try:
                os.write(self.fd, pkt)
            except OSError as e:
                raise C2Error(f"el mando se desconectó ({e})")
            end = time.monotonic() + timeout
            while (left := end - time.monotonic()) > 0:
                if not select.select([self.fd], [], [], left)[0]:
                    break
                r = os.read(self.fd, 64)
                if len(r) >= 2 and r[0] == 0x10 and (want is None or want(r)):
                    time.sleep(0.02)
                    return r
            time.sleep(0.05)
        raise C2Error(f"el mando no respondió al comando 0x{op:02X}")

    def active_profile(self):
        r = self.cmd(0x0B, want=lambda r: r[1] == 0x0C)
        return r[2] if 1 <= r[2] <= 4 else 1

    def switch_profile(self, n):
        if n not in (1, 2, 3, 4):
            raise C2Error("perfil inválido")
        self.cmd(0x07, bytes([n]), want=lambda r: r[1] == 0x06)

    def read(self, bank, off, length):
        out = bytearray()
        while length > 0:
            n = min(CHUNK, length)
            a = bytes([bank, off >> 8, off & 0xFF, n])
            r = self.cmd(0x04, a, want=lambda r, a=a: r[1] == 0x05 and r[2:6] == a)
            out += r[6:6 + n]
            off += n
            length -= n
        return bytes(out)

    def read_bank(self, bank):
        return self.read(bank, 0, BANKS[bank])

    def write(self, bank, off, data):
        if bank not in WRITABLE_BANKS:
            raise C2Error(f"banco {bank} no se puede escribir")
        if not (0 <= off and off + len(data) <= BANKS[bank] and 0 < len(data) <= CHUNK):
            raise C2Error("escritura fuera de rango")
        hdr = bytes([bank, off >> 8, off & 0xFF, len(data)])
        for _ in range(2):
            self.cmd(0x03, hdr + data, want=lambda r: r[1] == 0x06)
            if self.read(bank, off, len(data)) == data:
                return
        raise C2Error(f"verificación falló en {BANK_NAMES[bank]} offset 0x{off:03X}")


def diff_runs(old, new):
    """Tramos contiguos distintos (offset, bytes), de máximo CHUNK bytes."""
    runs, i, n = [], 0, len(old)
    while i < n:
        if old[i] == new[i]:
            i += 1
            continue
        j = i
        while j < n and j - i < CHUNK and old[j] != new[j]:
            j += 1
        runs.append((i, bytes(new[i:j])))
        i = j
    return runs
