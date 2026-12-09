"""Detector de risa con IA (PANNs MobileNetV1, entrenado con AudioSet; licencia MIT, carpeta risa\\).

Reconoce cualquier tipo de risa (carcajada, risita, risa entre dientes...), no solo "jajaja".
Lo usan el Ayudante (en vivo) y animar_gato.py (videos).
"""
import os
import sys

import numpy as np

AQUI = os.path.dirname(os.path.abspath(__file__))
CARPETA = os.path.join(AQUI, "risa")
SR = 32000
# AudioSet: Laughter, Baby laughter, Giggle, Snicker, Belly laugh, Chuckle/chortle
CLASES_RISA = [16, 17, 18, 19, 20, 21]
CLASE_HABLA = 0
# Desde que puntaje cuenta como risa. Probado con 15 risas reales (13 detectadas) y habla normal
# (nunca paso de 0.12). Si no detecta tu risa, baja a 0.12; si se activa al hablar, sube a 0.25.
UMBRAL = 0.18


class DetectorRisa:
    def __init__(self):
        import torch
        sys.path.insert(0, CARPETA)
        from models import MobileNetV1
        torch.set_num_threads(2)                      # que no le robe CPU a OBS
        self.torch = torch
        self.modelo = MobileNetV1(sample_rate=SR, window_size=1024, hop_size=320, mel_bins=64,
                                  fmin=50, fmax=14000, classes_num=527)
        ck = torch.load(os.path.join(CARPETA, "MobileNetV1.pth"), map_location="cpu", weights_only=False)
        self.modelo.load_state_dict(ck["model"])
        self.modelo.eval()

    def puntaje(self, audio32k):
        """Probabilidad de risa (0-1) de un trozo de audio (~1 s, float32 a 32 kHz)."""
        with self.torch.no_grad():
            x = self.torch.from_numpy(np.asarray(audio32k, np.float32)[None, :])
            p = self.modelo(x)["clipwise_output"][0].numpy()
        return float(p[CLASES_RISA].max())

    def puntajes(self, audio32k, ventana=1.0, paso=0.25):
        """Para videos: [(segundo_central, puntaje), ...] en ventanas deslizantes."""
        n, s = int(ventana * SR), int(paso * SR)
        res = []
        lotes, tiempos = [], []
        for i in range(0, max(1, len(audio32k) - n + 1), s):
            lotes.append(audio32k[i:i + n])
            tiempos.append((i + n / 2) / SR)
            if len(lotes) == 32:
                res += self._lote(lotes, tiempos)
                lotes, tiempos = [], []
        if lotes:
            res += self._lote(lotes, tiempos)
        return res

    def _lote(self, lotes, tiempos):
        n = max(len(l) for l in lotes)
        x = np.zeros((len(lotes), n), np.float32)
        for k, l in enumerate(lotes):
            x[k, :len(l)] = l
        with self.torch.no_grad():
            p = self.modelo(self.torch.from_numpy(x))["clipwise_output"].numpy()
        return list(zip(tiempos, p[:, CLASES_RISA].max(1).tolist()))
