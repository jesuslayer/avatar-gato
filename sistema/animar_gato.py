"""Genera un video con transparencia del Avatar Gato moviendo la boca con tu voz.

Uso normal: arrastra tu audio o video sobre "Animar Gato.bat".
Uso manual: python animar_gato.py archivo.mp4 [--fps 30] [--sin-susto] [--sin-error] [--sin-risa]
            [--dormir 60] [--sensibilidad 0.35] [--dudar-callado 4]

Hace solo: boca con tu voz, ERROR cuando gritas, LET'S GO cuando te ries,
dormido tras un rato en silencio.
Salida: "<tu archivo> - gato.mov" (ProRes 4444 con canal alfa) en la misma carpeta.
"""
import argparse
import math
import os
import random
import re
import shutil
import subprocess
import sys

import numpy as np
from PIL import Image

AQUI = os.path.dirname(os.path.abspath(__file__))
POSES = os.path.join(os.path.dirname(AQUI), "PNG")
REACCIONES = os.path.join(POSES, "Reacciones")
TAM = 1000          # tamano del video
BASE = 880          # tamano del circulo en reposo (igual que en gato.html)
ARCHIVOS = {"cerrada": "1 boca cerrada.png", "abierta": "2 boca abierta.png", "dudando": "3 dudando.png"}
ESCALAS = {"normal": 1.0, "habla": 1.035, "grito": 1.08}


def buscar_ffmpeg():
    candidatos = [
        shutil.which("ffmpeg"),
        os.path.expandvars(r"%LOCALAPPDATA%\AutoSubs\ffmpeg.exe"),
        os.path.join(AQUI, "ffmpeg.exe"),
    ]
    capcut = os.path.expandvars(r"%LOCALAPPDATA%\CapCut\Apps")
    if os.path.isdir(capcut):
        for v in sorted(os.listdir(capcut), reverse=True):
            candidatos.append(os.path.join(capcut, v, "ffmpeg.exe"))
    for c in candidatos:
        if c and os.path.isfile(c):
            return c
    sys.exit("No encontre ffmpeg. Instala AutoSubs o copia ffmpeg.exe dentro de la carpeta 'sistema'.")


def detectar_fps(ffmpeg, ruta):
    info = subprocess.run([ffmpeg, "-hide_banner", "-i", ruta], capture_output=True, text=True,
                          encoding="utf-8", errors="replace").stderr
    m = re.search(r"Video:.*?([\d.]+) fps", info)
    if not m:
        return "30", 30.0
    f = float(m.group(1))
    exactos = {23.98: "24000/1001", 29.97: "30000/1001", 59.94: "60000/1001"}
    for k, v in exactos.items():
        if abs(f - k) < 0.01:
            return v, f
    return str(round(f)), float(round(f))


def leer_audio(ffmpeg, ruta, sr=48000):
    p = subprocess.run([ffmpeg, "-hide_banner", "-loglevel", "error", "-i", ruta, "-vn", "-ac", "1",
                        "-ar", str(sr), "-f", "s16le", "-"], capture_output=True)
    if p.returncode != 0 or not p.stdout:
        sys.exit("No pude leer el audio de: " + ruta + "\n" + p.stderr.decode(errors="replace"))
    return np.frombuffer(p.stdout, dtype=np.int16).astype(np.float32) / 32768.0, sr


def niveles_por_cuadro(audio, sr, fps):
    n = int(math.ceil(len(audio) / sr * fps))
    db = np.full(n, -100.0)
    for i in range(n):
        a = int(i * sr / fps)
        b = int((i + 1) * sr / fps)
        trozo = audio[a:b]
        if len(trozo):
            rms = float(np.sqrt(np.mean(trozo * trozo)))
            db[i] = 20 * math.log10(rms) if rms > 1e-6 else -100.0
    return db


def detectar_risa(audio, sr, fps, umbral, total):
    """Risa con IA (risa_ia.py, cualquier tipo de risa); si no esta disponible, por el ritmo "ja-ja-ja"."""
    try:
        import risa_ia
        from scipy.signal import resample_poly
        a32 = resample_poly(audio, risa_ia.SR, sr).astype(np.float32)
        risa = np.zeros(total, bool)
        for t, p in risa_ia.DetectorRisa().puntajes(a32):
            if p > risa_ia.UMBRAL:
                risa[max(0, int((t - 0.5) * fps)):min(total, int((t + 0.5) * fps))] = True
        return risa
    except ImportError:
        return _risa_por_ritmo(audio, sr, fps, umbral, total)


def _risa_por_ritmo(audio, sr, fps, umbral, total):
    """Risa = "ja-ja-ja": el volumen sube y baja con un ritmo regular de 3 a 6.7 veces por segundo.
    Se mira la envolvente (cada 10 ms) de los ultimos 1.5 s y su autocorrelacion."""
    hop = sr // 100
    n = len(audio) // hop
    trozos = audio[:n * hop].reshape(n, hop)
    env = 20 * np.log10(np.sqrt((trozos ** 2).mean(1)) + 1e-9)
    risa = np.zeros(total, bool)
    for i in range(total):
        k = int(i / fps * 100)                                # ventana centrada (en video si se puede mirar adelante)
        if k < 75 or k + 75 > len(env):
            continue
        w = env[k - 75:k + 75]
        sonoro = (w > umbral).mean()
        if not 0.3 <= sonoro <= 0.85:                         # la risa tiene huecos entre "ja"
            continue
        if np.percentile(w, 90) - np.percentile(w, 10) < 12:  # subidas y bajadas marcadas
            continue
        x = np.clip(w, umbral - 10, None)
        x = x - x.mean()
        ac = np.correlate(x, x, "full")[149:] / (x @ x + 1e-9)
        lag = 15 + int(np.argmax(ac[15:34]))                  # 150-330 ms entre "ja"
        if ac[lag] > 0.55 and ac[lag] > ac[lag // 2] + 0.3:
            risa[i] = True
    # quitar detecciones sueltas (< 0.1 s seguidas) y cubrir todo el tramo de la ventana
    minimo, r = max(3, round(fps * 0.1)), round(fps * 0.6)
    limpia = np.zeros(total, bool)
    i = 0
    while i < total:
        if risa[i]:
            j = i
            while j < total and risa[j]:
                j += 1
            if j - i >= minimo:
                limpia[max(0, i - r):min(total, j + r)] = True
            i = j
        else:
            i += 1
    return limpia


def cargar_poses():
    poses = {}
    for clave, archivo in ARCHIVOS.items():
        img = Image.open(os.path.join(POSES, archivo)).convert("RGBA")
        for nombre, e in ESCALAS.items():
            lado = round(BASE * e)
            poses[(clave, nombre)] = img.resize((lado, lado), Image.LANCZOS)
    if os.path.isdir(REACCIONES):
        for f in sorted(os.listdir(REACCIONES)):
            if f.endswith(".png"):
                img = Image.open(os.path.join(REACCIONES, f)).convert("RGBA")
                if img.size != (TAM, TAM):
                    img = img.resize((TAM, TAM), Image.LANCZOS)
                poses[(f[:-4], "normal")] = img      # los stickers ya traen su margen (como en gato.html)
    return poses


_giradas = {}


def componer(poses, clave, dx, dy, angulo, escala=1.0):
    """Gira y escala la pose (guardando el resultado: se repiten) y la pega centrada y desplazada."""
    escala = round(escala, 2)
    llave = clave + (round(angulo * 2) / 2, escala)
    img = _giradas.get(llave)
    if img is None:
        p = poses[clave]
        if escala <= 0.01:
            img = np.zeros((1, 1, 4), np.uint8)
        else:
            if escala != 1.0:
                p = p.resize((max(1, round(p.width * escala)), max(1, round(p.height * escala))), Image.BILINEAR)
            img = np.asarray(p.rotate(llave[2], resample=Image.BICUBIC, expand=True))
        if len(_giradas) > 400:
            _giradas.clear()
        _giradas[llave] = img
    lienzo = np.zeros((TAM, TAM, 4), np.uint8)
    h, w = img.shape[:2]
    x0, y0 = (TAM - w) // 2 + dx, (TAM - h) // 2 + dy
    sx0, sy0 = max(0, -x0), max(0, -y0)
    sx1, sy1 = min(w, TAM - x0), min(h, TAM - y0)
    if sx1 > sx0 and sy1 > sy0:
        lienzo[y0 + sy0:y0 + sy1, x0 + sx0:x0 + sx1] = img[sy0:sy1, sx0:sx1]
    return lienzo


def salto(segundos):
    """Escala de entrada: 0 -> 1.12 -> 1 en 0.28 s (igual que gato.html)."""
    if segundos >= 0.28:
        return 1.0
    x, c = segundos / 0.28, 2.4
    return max(0.0, 1 + (c + 1) * (x - 1) ** 3 + c * (x - 1) ** 2)


def codificador(ffmpeg, fps_txt, salida):
    return subprocess.Popen([ffmpeg, "-hide_banner", "-loglevel", "error", "-y",
                             "-f", "rawvideo", "-pix_fmt", "rgba", "-s", f"{TAM}x{TAM}", "-r", fps_txt, "-i", "-",
                             "-c:v", "prores_ks", "-profile:v", "4444", "-pix_fmt", "yuva444p10le",
                             "-alpha_bits", "16", "-vendor", "apl0", salida], stdin=subprocess.PIPE)


def animar(ruta, ffmpeg, fps_txt, fps, sensibilidad, con_susto, dudar_callado, poses,
           grito_error=True, con_risa=True, dormir=60.0, con_palabras=True):
    audio, sr = leer_audio(ffmpeg, ruta)
    db = niveles_por_cuadro(audio, sr, fps)
    con_senal = db[db > -90]                  # el silencio digital (ceros) no cuenta como ruido de fondo
    if not len(con_senal):
        con_senal = db
    piso = float(np.percentile(con_senal, 10))
    pico = float(np.percentile(con_senal, 99.5))
    umbral = max(piso + 6, piso + sensibilidad * (pico - piso))
    voz = db[db > umbral]
    voz_media = float(np.median(voz)) if len(voz) else pico
    umbral_susto = max(pico - 2, voz_media + 10)
    total = len(db)
    risa = detectar_risa(audio, sr, fps, umbral, total) if con_risa else np.zeros(total, bool)
    hay_error = grito_error and ("06 error", "normal") in poses
    dudas = np.zeros(total, bool)
    if con_palabras:
        try:
            import oido
            a16, _ = leer_audio(ffmpeg, ruta, sr=oido.SR)
            eventos = oido.palabras_en_audio(a16, oido.cargar_palabras())
            eventos += [(t, "mmmm") for t in oido.zumbidos_en_audio(a16)]
            for t, _p in eventos:
                i0 = max(0, int(t * fps))
                dudas[i0:i0 + int(2 * fps)] = True
            if eventos:
                print("  Dudas: " + ", ".join(f"\"{p}\" {int(t // 60)}:{t % 60:04.1f}" for t, p in sorted(eventos)))
        except ImportError:
            print("  (Sin reconocedor de voz instalado: no se detectan palabras clave)")
    print(f"  Silencio ~{piso:.0f} dB | voz ~{voz_media:.0f} dB | habla desde {umbral:.0f} dB"
          + (f" | grito desde {umbral_susto:.0f} dB" if con_susto else " | sin grito")
          + f" | risas: {int(risa.sum() / fps)} s")

    salida = os.path.splitext(ruta)[0] + " - gato.mov"
    enc = codificador(ffmpeg, fps_txt, salida)
    rnd = random.Random(7)
    abierta, hasta_abierta, hasta_hablar, hasta_grito, hasta_risa, ultimo_sonido = False, -1, -1, -1, -1, 0
    esc, sube = 1.0, 0.0
    grupo_ant, cambio = "base", -10**9
    min_abierta = max(1, round(fps * 0.09))
    for i in range(total):
        nivel = db[i]
        hay_voz = nivel > umbral
        if hay_voz:
            hasta_hablar = i + max(1, round(fps * 0.16))
            ultimo_sonido = i
        # la boca aletea: abre con la voz, cierra cuando baja
        if nivel > umbral + 3 or (abierta and hay_voz):
            abierta, hasta_abierta = True, i + min_abierta
        elif i > hasta_abierta:
            abierta = False
        if con_susto and nivel > umbral_susto:
            hasta_grito = i + round(fps * (1.5 if hay_error else 0.9))
        if risa[i]:
            hasta_risa = i + round(fps * 0.2)

        cara = None
        if i < hasta_risa and ("07 lets go", "normal") in poses:
            estado, cara = "reaccion", "07 lets go"
        elif i < hasta_grito:
            estado, abierta = "grito", True
            if hay_error:
                cara = "06 error"
        elif dudas[i]:
            estado = "dudando"
        elif i < hasta_hablar:
            estado = "habla"
        elif dudar_callado and (i - ultimo_sonido) > dudar_callado * fps:
            estado = "dudando"
        elif dormir and (i - ultimo_sonido) > dormir * fps and ("10 durmiendo", "normal") in poses:
            estado, cara = "dormido", "10 durmiendo"
        else:
            estado = "quieto"

        boca = abierta and estado in ("habla", "grito") and cara is None
        if cara is None:
            cara = "dudando" if estado == "dudando" else ("abierta" if boca else "cerrada")
        grupo = cara if cara not in ARCHIVOS else "base"
        if grupo != grupo_ant:
            grupo_ant, cambio = grupo, i
        esc += ((1.08 if estado == "grito" else (1.035 if boca else 1.0)) - esc) * 0.5
        sube += ((-3 if boca else 0) - sube) * 0.5
        if cara in ARCHIVOS:
            clave = (cara, "grito" if esc > 1.06 else ("habla" if esc > 1.015 else "normal"))
            extra = 1.0
        else:
            clave = (cara, "normal")
            extra = esc
        extra *= salto((i - cambio) / fps)

        t = i / fps
        lento = 0.5 if estado == "dormido" else 1.0
        dy = (math.sin(t * 1.8 * lento) * 2.2 + sube) / 100 * BASE
        dx = 0.0
        ang = math.sin(t * 1.1 * lento) * 3
        if estado == "dudando":
            ang = -6 + math.sin(t * 1.4) * 2
        if estado == "grito":
            dx = rnd.uniform(-1.5, 1.5) / 100 * BASE
            dy += rnd.uniform(-1.5, 1.5) / 100 * BASE
            ang += rnd.uniform(-3, 3)
        # PIL rota en sentido contrario a CSS
        enc.stdin.write(componer(poses, clave, round(dx), round(dy), -ang, extra).tobytes())
        if i % int(fps * 5) == 0:
            print(f"\r  Generando... {100 * i // total}%", end="", flush=True)
    enc.stdin.close()
    enc.wait()
    print("\r  Generando... 100%")
    if enc.returncode != 0:
        sys.exit("ffmpeg fallo al crear el video.")
    return salida


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("archivos", nargs="+")
    ap.add_argument("--fps", help="cuadros por segundo (por defecto: los del video, o 30 si es audio)")
    ap.add_argument("--sin-susto", action="store_true", help="nunca grita ni tiembla")
    ap.add_argument("--sin-error", action="store_true", help="al gritar abre la boca en vez de poner la cara de ERROR")
    ap.add_argument("--sin-risa", action="store_true", help="no poner LET'S GO cuando te ries")
    ap.add_argument("--sin-palabras", action="store_true",
                    help="no poner cara de duda con las palabras clave ni con el 'mmmm'")
    ap.add_argument("--dormir", type=float, default=60,
                    help="se duerme tras estos segundos de silencio (0 = nunca)")
    ap.add_argument("--sensibilidad", type=float, default=0.35,
                    help="0.2 = abre la boca con poco volumen, 0.5 = solo con voz fuerte")
    ap.add_argument("--dudar-callado", type=float, default=0,
                    help="pone cara de duda tras estos segundos de silencio (0 = nunca)")
    a = ap.parse_args()

    ffmpeg = buscar_ffmpeg()
    poses = cargar_poses()
    for ruta in a.archivos:
        print("\nArchivo: " + os.path.basename(ruta))
        if a.fps:
            num, _, den = a.fps.partition("/")
            fps_txt, fps = a.fps, float(num) / float(den or 1)
        else:
            fps_txt, fps = detectar_fps(ffmpeg, ruta)
        print(f"  Cuadros por segundo: {fps:g}")
        salida = animar(ruta, ffmpeg, fps_txt, fps, a.sensibilidad, not a.sin_susto, a.dudar_callado, poses,
                        grito_error=not a.sin_error, con_risa=not a.sin_risa, dormir=a.dormir,
                        con_palabras=not a.sin_palabras)
        print("  LISTO -> " + salida)


if __name__ == "__main__":
    main()
