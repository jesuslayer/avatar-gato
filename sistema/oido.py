"""El "oido" del Avatar Gato: palabras clave (Vosk, sin internet) y el zumbido "mmmm".

Lo usan el Ayudante (en vivo) y animar_gato.py (videos para DaVinci).
Las palabras se leen de "palabras clave.txt" (una por linea) en la carpeta del gato.
"""
import json
import os

import numpy as np

AQUI = os.path.dirname(os.path.abspath(__file__))
CARPETA = os.path.dirname(AQUI)
MODELO = os.path.join(AQUI, "modelo-es")
ARCHIVO_PALABRAS = os.path.join(CARPETA, "palabras clave.txt")
PALABRAS_INICIALES = ["entonces", "veamos", "pero"]
SR = 16000


def cargar_palabras():
    if not os.path.isfile(ARCHIVO_PALABRAS):
        with open(ARCHIVO_PALABRAS, "w", encoding="utf-8") as f:
            f.write("# Palabras que hacen dudar al gato (una por linea, en minusculas).\n"
                    "# El \"mmmm\" no hace falta: se detecta solo.\n")
            f.write("\n".join(PALABRAS_INICIALES) + "\n")
    with open(ARCHIVO_PALABRAS, encoding="utf-8") as f:
        return [l.strip().lower() for l in f if l.strip() and not l.lstrip().startswith("#")]


def _vosk():
    import vosk
    vosk.SetLogLevel(-1)
    return vosk


def cargar_modelo():
    return _vosk().Model(MODELO)


class Palabras:
    """Reconocedor en vivo: dale audio int16 a 16 kHz y devuelve las palabras clave nuevas."""

    def __init__(self, modelo, palabras):
        self.palabras = set(palabras)
        # reconocimiento libre: con una lista cerrada Vosk "fuerza" cualquier sonido a una palabra clave
        self.rec = _vosk().KaldiRecognizer(modelo, SR)
        self.vistas = 0          # cuantas palabras clave de la frase actual ya avise

    def oir(self, datos):
        if self.rec.AcceptWaveform(datos):
            texto = json.loads(self.rec.Result()).get("text", "")
            nuevas = self._nuevas(texto)
            self.vistas = 0
        else:
            nuevas = self._nuevas(json.loads(self.rec.PartialResult()).get("partial", ""))
        return nuevas

    def _nuevas(self, texto):
        claves = [w for w in texto.split() if w in self.palabras]
        nuevas = claves[self.vistas:]
        self.vistas = max(self.vistas, len(claves))
        return nuevas


def palabras_en_audio(audio16k, palabras, modelo=None):
    """Para videos: [(segundo, palabra), ...] usando las marcas de tiempo de Vosk."""
    modelo = modelo or cargar_modelo()
    rec = _vosk().KaldiRecognizer(modelo, SR)
    rec.SetWords(True)
    pcm = (np.clip(audio16k, -1, 1) * 32767).astype(np.int16).tobytes()
    res = []
    paso = SR * 2 * 2          # 2 s por bloque (bytes)
    for i in range(0, len(pcm), paso):
        if rec.AcceptWaveform(pcm[i:i + paso]):
            res += json.loads(rec.Result()).get("result", [])
    res += json.loads(rec.FinalResult()).get("result", [])
    return [(w["start"], w["word"]) for w in res if w.get("word") in palabras and w.get("conf", 1) >= 0.6]


class Zumbido:
    """Detecta "mmmm": voz con tono estable, casi sin agudos (boca cerrada), sostenida >= 0.7 s.
    Se alimenta con bloques de 50 ms (800 muestras float32 a 16 kHz)."""

    def __init__(self, umbral_db=-42.0, segundos=0.7):
        self.umbral = umbral_db
        self.necesarios = int(segundos / 0.05)
        self.racha = 0
        self.fallos = 0
        self.tonos = []

    def cuadro(self, x):
        x = x.astype(np.float32)
        rms = float(np.sqrt(np.mean(x * x)) + 1e-9)
        es = False
        if 20 * np.log10(rms) > self.umbral:
            v = x - x.mean()
            esp = np.abs(np.fft.rfft(v * np.hanning(len(v)))) ** 2
            f = np.fft.rfftfreq(len(v), 1 / SR)
            agudos = esp[f > 1000].sum() / (esp.sum() + 1e-12)
            ac = np.correlate(v, v, "full")[len(v) - 1:]
            ac = ac / (ac[0] + 1e-12)
            lo, hi = SR // 350, SR // 70                      # tono de voz 70-350 Hz
            lag = lo + int(np.argmax(ac[lo:hi]))
            if ac[lag] > 0.8 and agudos < 0.05:
                es = True
                self.tonos.append(SR / lag)
        if es:
            self.racha += 1
            self.fallos = 0
        else:
            self.fallos += 1
            if self.fallos > 1:
                self.racha, self.tonos = 0, []
        if self.racha >= self.necesarios:
            t = np.array(self.tonos[-self.necesarios:])
            if t.std() / t.mean() < 0.04:                     # tono parejo
                self.racha, self.tonos = -999999, []          # una sola vez por "mmmm"
                return True
        if self.racha < 0 and not es:
            self.racha = 0
        return False


def zumbidos_en_audio(audio16k):
    """Para videos: segundos donde empieza cada "mmmm" detectado."""
    z = Zumbido()
    res = []
    for i in range(0, len(audio16k) - 800, 800):
        if z.cuadro(audio16k[i:i + 800]):
            res.append(i / SR - z.necesarios * 0.05)
    return res
