"""Ayudante del Gato: dejalo abierto durante el stream (OBS abierto).

- Dices una palabra clave ("entonces", "veamos", "pero"... ver "palabras clave.txt")
  o haces "mmmm"  -> el gato pone cara de duda 2 segundos.
- Te ries (cualquier risa, no solo "jajaja") -> LET'S GO.  (IA: sistemaisa)
- Escribes en el teclado -> el gato se pone a programar mientras tecleas.
  (Solo nota QUE escribes, no guarda ni mira QUE teclas.)

Activa las fuentes "Gato: dudando" y "Gato: programando" de la escena "Gato reacciones";
gato.html hace el resto. Todo funciona sin internet.
"""
import ctypes
import json
import os
import queue
import sys
import time

import numpy as np
import sounddevice as sd
from scipy.signal import resample_poly
from websockets.sync.client import connect

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import oido  # noqa: E402
from configurar_obs import ESCENA, b64sha, leer_clave  # noqa: E402

# teclas que cuentan como "escribir": letras, numeros, espacio, borrar, enter, signos, teclado numerico.
# NO cuentan F1-F12 (tus atajos), Ctrl, Alt, Shift ni el raton.
TECLAS = ([0x08, 0x0D, 0x20] + list(range(0x30, 0x3A)) + list(range(0x41, 0x5B)) + list(range(0x60, 0x70))
          + list(range(0xBA, 0xC1)) + list(range(0xDB, 0xE0)))
_user32 = ctypes.windll.user32


class Teclado:
    def __init__(self):
        self.antes = set()
        self.pulsaciones = []

    def escribiendo(self):
        ahora = time.time()
        abajo = {k for k in TECLAS if _user32.GetAsyncKeyState(k) & 0x8000}
        self.pulsaciones += [ahora] * len(abajo - self.antes)
        self.antes = abajo
        self.pulsaciones = [t for t in self.pulsaciones if ahora - t < 2.0]
        return len(self.pulsaciones) >= 3          # 3 teclas en 2 segundos


class OBS:
    def __init__(self, clave):
        self.clave, self.ws, self.n, self.ids = clave, None, 0, {}

    def conectar(self):
        ws = connect("ws://127.0.0.1:4455", open_timeout=3)
        hola = json.loads(ws.recv())["d"]
        d = {"rpcVersion": 1, "eventSubscriptions": 0}
        if "authentication" in hola:
            a = hola["authentication"]
            d["authentication"] = b64sha(b64sha(self.clave + a["salt"]) + a["challenge"])
        ws.send(json.dumps({"op": 1, "d": d}))
        ws.recv()
        self.ws = ws
        self.ids = {}
        for nombre in ("dudando", "programando", "lets go"):
            r = self.pedir("GetSceneItemId", {"sceneName": ESCENA, "sourceName": "Gato: " + nombre})
            if r["requestStatus"]["result"]:
                self.ids[nombre] = r["responseData"]["sceneItemId"]
        return self.ids

    def pedir(self, tipo, datos):
        self.n += 1
        rid = str(self.n)
        self.ws.send(json.dumps({"op": 6, "d": {"requestType": tipo, "requestId": rid, "requestData": datos}}))
        while True:
            m = json.loads(self.ws.recv(timeout=3))
            if m["op"] == 7 and m["d"]["requestId"] == rid:
                return m["d"]

    def reaccion(self, nombre):
        if nombre in self.ids:
            self.pedir("SetSceneItemEnabled", {"sceneName": ESCENA, "sceneItemId": self.ids[nombre],
                                               "sceneItemEnabled": True})


def main():
    print("=== Ayudante del Gato ===  (cierra esta ventana para apagarlo)\n")
    palabras = oido.cargar_palabras()
    print("Palabras clave: " + ", ".join(palabras) + "  (+ \"mmmm\")")
    print("Cargando el reconocedor de voz...")
    modelo = oido.cargar_modelo()
    rec = oido.Palabras(modelo, palabras)
    zumbido = oido.Zumbido()
    teclado = Teclado()
    obs = OBS(leer_clave())
    try:
        import risa_ia
        print("Cargando el detector de risa (IA)...")
        risa = risa_ia.DetectorRisa()
    except Exception as e:
        print("(Detector de risa no disponible: " + str(e)[:80] + ")")
        risa = None
    ultimo_segundo = np.zeros(32000, np.float32)     # ultimo segundo de audio a 32 kHz para la IA
    bloques, ultima_risa = 0, 0.0

    audio = queue.Queue()
    try:
        # 32 kHz (lo que usa la IA de risa); para Vosk y el "mmmm" se baja a 16 kHz
        microfono = sd.RawInputStream(samplerate=32000, blocksize=3200, dtype="int16", channels=1,
                                      callback=lambda datos, n, t, estado: audio.put(bytes(datos)))
        microfono.start()
    except Exception as e:
        print("\nNO PUDE ABRIR EL MICROFONO (" + str(e).split(":")[0] + ").\n"
              "Windows se lo tiene bloqueado a Python. Para arreglarlo:\n"
              "  Configuracion de Windows > Privacidad y seguridad > Microfono >\n"
              "  en la lista de apps, ENCIENDE 'Python 3.11'. Luego vuelve a abrir el Ayudante.\n"
              "(Mientras tanto, lo de teclear -> programando si funciona.)\n")
        microfono = None
    if microfono:
        print("Microfono: " + sd.query_devices(kind="input")["name"])

    conectado, ultimo_intento, ultimo_prog = False, 0.0, 0.0
    while True:
        if not conectado and time.time() - ultimo_intento > 3:
            ultimo_intento = time.time()
            try:
                ids = obs.conectar()
                conectado = True
                print("OBS conectado." + ("" if len(ids) == 3 else
                      "  FALTAN fuentes: ejecuta 'Configurar OBS (reacciones).bat'"))
            except Exception:
                print("Esperando a OBS (abrelo)...", end="\r")
        try:
            datos = audio.get(timeout=0.05)
        except queue.Empty:
            datos = None
        try:
            if datos:
                x32 = np.frombuffer(datos, np.int16).astype(np.float32) / 32768
                x = resample_poly(x32, 1, 2).astype(np.float32)
                datos = (np.clip(x, -1, 1) * 32767).astype(np.int16).tobytes()
                ultimo_segundo = np.concatenate([ultimo_segundo[len(x32):], x32])
                bloques += 1
                if risa and bloques % 3 == 0:                     # cada 0.3 s
                    p = risa.puntaje(ultimo_segundo)
                    if p > risa_ia.UMBRAL:
                        if time.time() - ultima_risa > 3:
                            print(time.strftime("%H:%M:%S") + f"  Risa ({p:.2f})  -> lets go")
                        ultima_risa = time.time()
                        if conectado:
                            obs.reaccion("lets go")
                for w in rec.oir(datos):
                    print(time.strftime("%H:%M:%S") + "  Oi \"" + w + "\"  -> duda")
                    if conectado:
                        obs.reaccion("dudando")
                for i in (0, 800):
                    if zumbido.cuadro(x[i:i + 800]):
                        print(time.strftime("%H:%M:%S") + "  Oi \"mmmm\"  -> duda")
                        if conectado:
                            obs.reaccion("dudando")
            if teclado.escribiendo() and time.time() - ultimo_prog > 1.0:
                if ultimo_prog < time.time() - 3:
                    print(time.strftime("%H:%M:%S") + "  Escribiendo -> programando")
                ultimo_prog = time.time()
                if conectado:
                    obs.reaccion("programando")
        except Exception:
            if conectado:
                print("\nSe perdio la conexion con OBS. Reintentando...")
            conectado = False


if __name__ == "__main__":
    try:
        main()
    except KeyboardInterrupt:
        pass
