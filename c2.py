#!/usr/bin/env python3
"""c2 - línea de comandos para el GameSir Cyclone 2 (usa c2lib).

Los comandos que cambian algo muestran el plan y solo escriben con --apply,
verificando cada escritura releyéndola.
"""
import argparse, datetime, json, os, sys

sys.path.insert(0, os.path.dirname(os.path.realpath(__file__)))
from c2lib import (Pad, C2Error, BANKS, BANK_NAMES, WRITABLE_BANKS, PADDLES,
                   PADDLE_LEN, key_name, diff_runs)


def decode_paddle(name, blk):
    turbo, _, map_en, m1, m2, m3, toggle = blk[:7]
    flags, steps = blk[7], blk[10]
    if map_en and m1 == PADDLES[name][1]:
        mapping = "nada (sin acción)"
    elif map_en:
        mapping = " + ".join(key_name(c) for c in (m1, m2, m3) if c) or "ninguno"
    else:
        mapping = "sin mapeo"
    print(f"  {name}: mapeo = {mapping}   [map_en={map_en} valores={m1:02X} {m2:02X} {m3:02X}"
          f" turbo={turbo} toggle={toggle}]")
    print(f"      macro = {'ACTIVA' if flags & 1 else 'apagada'} (flags=0x{flags:02X}, "
          f"{steps} pasos{', en bucle' if flags & 4 else ''}"
          f"{', mantener para disparar' if flags & 2 else ''})")
    for i in range(min(steps, 30)):
        p = 11 + i * 5
        hold = int.from_bytes(blk[p + 1:p + 3], "big")
        delay = int.from_bytes(blk[p + 3:p + 5], "big") if i < 29 else 0
        print(f"        {i + 1:2d}. {key_name(blk[p]):<22} mantener {hold} ms, espera {delay} ms")


def cmd_info(pad, a):
    print(f"Interfaz: {pad.path}\nPerfil activo: {pad.active_profile()}")


def cmd_show(pad, a):
    prof = a.profile or pad.active_profile()
    print(f"Perfil {prof} (botones traseros):")
    for name, (off, _) in PADDLES.items():
        decode_paddle(name, pad.read(prof, off, PADDLE_LEN))


def cmd_backup(pad, a):
    data = {"fecha": datetime.datetime.now().isoformat(timespec="seconds"),
            "perfil_activo": pad.active_profile(),
            "bancos": {str(b): pad.read_bank(b).hex() for b in BANKS}}
    with open(a.file, "w") as f:
        json.dump(data, f, indent=1)
    print(f"Respaldo guardado en {a.file}")


def cmd_disable(pad, a):
    prof = a.profile or pad.active_profile()
    off, own = PADDLES[a.button]
    blk = pad.read(prof, off, PADDLE_LEN)
    writes = []
    if blk[2:4] != bytes([1, own]):
        writes.append((off + 2, bytes([1, own]), blk[2:4], "mapeo -> nada"))
    if blk[7] != 0:
        writes.append((off + 7, b"\0", blk[7:8], "macro -> apagada (pasos se conservan)"))
    if not writes:
        print(f"{a.button} del perfil {prof} ya está sin acción.")
        return
    print(f"Plan para {a.button}, perfil {prof}:")
    for o, new, old, what in writes:
        print(f"  offset 0x{o:03X}: {old.hex(' ')} -> {new.hex(' ')}   ({what})")
    if not a.apply:
        print("Simulación: no se escribió nada. Repite con --apply.")
        return
    for o, new, _, _ in writes:
        pad.write(prof, o, new)
    print("Escrito y verificado.")


def cmd_restore(pad, a):
    saved = json.load(open(a.file))["bancos"]
    plan = []
    for bank in sorted(WRITABLE_BANKS):
        for off, d in diff_runs(pad.read_bank(bank), bytes.fromhex(saved[str(bank)])):
            plan.append((bank, off, d))
    if not plan:
        print("El mando ya coincide con el respaldo.")
        return
    for bank, off, d in plan:
        print(f"  {BANK_NAMES[bank]} offset 0x{off:03X}: {len(d)} bytes")
    if not a.apply:
        print("Simulación: no se escribió nada. Repite con --apply.")
        return
    for bank, off, d in plan:
        pad.write(bank, off, d)
    print("Restaurado y verificado.")


def main():
    p = argparse.ArgumentParser(description="GameSir Cyclone 2 por línea de comandos")
    s = p.add_subparsers(dest="cmd", required=True)
    s.add_parser("info").set_defaults(f=cmd_info)
    x = s.add_parser("show"); x.add_argument("--profile", type=int, choices=[1, 2, 3, 4, 5]); x.set_defaults(f=cmd_show)
    x = s.add_parser("backup"); x.add_argument("file"); x.set_defaults(f=cmd_backup)
    x = s.add_parser("disable"); x.add_argument("button", choices=list(PADDLES))
    x.add_argument("--profile", type=int, choices=[1, 2, 3, 4]); x.add_argument("--apply", action="store_true")
    x.set_defaults(f=cmd_disable)
    x = s.add_parser("restore"); x.add_argument("file"); x.add_argument("--apply", action="store_true")
    x.set_defaults(f=cmd_restore)
    a = p.parse_args()
    try:
        pad = Pad()
        a.f(pad, a)
    except C2Error as e:
        sys.exit(str(e))


if __name__ == "__main__":
    main()
