"""Prepara OBS para las reacciones del Avatar Gato (OBS tiene que estar abierto).

Crea la escena "Gato reacciones" con las fuentes invisibles "Gato: lentes", "Gato: error"...
que sirven de teclas, y recarga la fuente "Avatar Gato". No toca nada mas.
Se puede ejecutar varias veces: lo que ya existe no se duplica.
"""
import asyncio
import base64
import getpass
import hashlib
import json
import os
import sys

import websockets

ESCENA = "Gato reacciones"
REACCIONES = ["lentes", "error", "lets go", "nerd", "ingeniero", "llorando", "dinero", "aburrido",
              "dudando", "programando"]      # las 2 ultimas las activa el Ayudante del Gato
CLAVE_MCP = os.path.join(os.path.expanduser("~"), ".config", "obs-studio-mcp", "credentials.json")


def leer_clave():
    try:
        with open(CLAVE_MCP, encoding="utf-8") as f:
            return json.load(f)["password"]
    except (OSError, ValueError, KeyError):
        return getpass.getpass("Contrasena del WebSocket de OBS (Herramientas > Ajustes del servidor WebSocket): ")


def b64sha(s):
    return base64.b64encode(hashlib.sha256(s.encode()).digest()).decode()


async def main():
    clave = leer_clave()
    try:
        ws = await websockets.connect("ws://127.0.0.1:4455")
    except OSError:
        sys.exit("No pude conectar con OBS. Abre OBS y vuelve a intentarlo.")
    async with ws:
        hola = json.loads(await ws.recv())["d"]
        d = {"rpcVersion": 1, "eventSubscriptions": 0}
        if "authentication" in hola:
            a = hola["authentication"]
            d["authentication"] = b64sha(b64sha(clave + a["salt"]) + a["challenge"])
        await ws.send(json.dumps({"op": 1, "d": d}))
        try:
            await ws.recv()
        except websockets.ConnectionClosed:
            sys.exit("OBS rechazo la contrasena.")
        n = [0]

        async def pedir(tipo, datos):
            n[0] += 1
            rid = str(n[0])
            await ws.send(json.dumps({"op": 6, "d": {"requestType": tipo, "requestId": rid, "requestData": datos}}))
            while True:
                m = json.loads(await ws.recv())
                if m["op"] == 7 and m["d"]["requestId"] == rid:
                    return m["d"]

        escenas = [s["sceneName"] for s in (await pedir("GetSceneList", {}))["responseData"]["scenes"]]
        if ESCENA not in escenas:
            await pedir("CreateScene", {"sceneName": ESCENA})
            print("Escena creada: " + ESCENA)
        entradas = [i["inputName"] for i in (await pedir("GetInputList", {}))["responseData"]["inputs"]]
        for r in REACCIONES:
            fuente = "Gato: " + r
            if fuente in entradas:
                print("Ya existe:     " + fuente)
                continue
            res = await pedir("CreateInput", {"sceneName": ESCENA, "inputName": fuente, "inputKind": "color_source_v3",
                                              "inputSettings": {"color": 0, "width": 2, "height": 2},
                                              "sceneItemEnabled": False})
            print(("Creada:        " if res["requestStatus"]["result"] else "No se pudo:    ") + fuente)
        if "Avatar Gato" in entradas:
            await pedir("PressInputPropertiesButton", {"inputName": "Avatar Gato", "propertyName": "refreshnocache"})
            print("Avatar Gato recargado.")
        print("\nAhora asigna las teclas: Archivo > Configuracion > Atajos > busca 'Mostrar Gato: lentes', etc.")


if __name__ == "__main__":
    asyncio.run(main())
