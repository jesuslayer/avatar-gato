"""Crea un clip .mov con transparencia por cada sticker de PNG\\Reacciones, para DaVinci.

Cada clip: entra con un salto, flota y sale encogiendose.
Uso: "Crear Clips Reacciones.bat"  (o: python clips_reacciones.py [--fps 30] [--segundos 3])
Salida: carpeta "Clips DaVinci".
"""
import argparse
import math
import os
import sys

from animar_gato import AQUI, BASE, REACCIONES, buscar_ffmpeg, cargar_poses, codificador, componer, salto

SALIDA = os.path.join(os.path.dirname(AQUI), "Clips DaVinci")


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--fps", default="30", help="cuadros por segundo de tu linea de tiempo (24, 30, 60...)")
    ap.add_argument("--segundos", type=float, default=3.0, help="duracion de cada clip")
    a = ap.parse_args()
    num, _, den = a.fps.partition("/")
    fps = float(num) / float(den or 1)

    ffmpeg = buscar_ffmpeg()
    poses = cargar_poses()
    stickers = sorted(k[0] for k in poses if k[1] == "normal" and k[0] not in ("cerrada", "abierta", "dudando"))
    if not stickers:
        sys.exit("No hay stickers en " + REACCIONES)
    os.makedirs(SALIDA, exist_ok=True)
    total = round(a.segundos * fps)
    salida_dur = 0.25
    for nombre in stickers:
        ruta = os.path.join(SALIDA, nombre + ".mov")
        enc = codificador(ffmpeg, a.fps, ruta)
        for i in range(total):
            t = i / fps
            restante = a.segundos - t
            if restante < salida_dur:                       # salida: se encoge
                e = max(0.0, restante / salida_dur) ** 1.5
            else:
                e = salto(t)
            dy = math.sin(t * 1.8) * 2.2 / 100 * BASE
            ang = math.sin(t * 1.1) * 3
            enc.stdin.write(componer(poses, (nombre, "normal"), 0, round(dy), -ang, e).tobytes())
        enc.stdin.close()
        enc.wait()
        print(("LISTO  " if enc.returncode == 0 else "ERROR  ") + nombre + ".mov")
    print("\nClips en: " + SALIDA)


if __name__ == "__main__":
    main()
