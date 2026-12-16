# Avatar Gato

Un gato meme animado para tu stream en OBS y para tus videos en DaVinci Resolve: mueve la boca con tu voz, se asusta si gritas, celebra si te ríes, duda si dices ciertas palabras, se duerme si te callas y programa cuando tecleas.

## ¿Quién puede usarlo?

Cualquiera con **Windows**, **OBS Studio** (con el servidor WebSocket activado) y **Python 3** instalado. Para los videos en DaVinci basta con tener ffmpeg. Funciona sin internet una vez descargado todo. Nivel: **Intermedio** (hay que instalar librerías de Python y descargar a mano dos modelos que no vienen en el repositorio).

## Requisitos

- Windows (el Ayudante usa `GetAsyncKeyState` de Windows para saber si tecleas, y los lanzadores son `.bat`).
- [OBS Studio](https://obsproject.com) con el servidor WebSocket activo (Herramientas, Ajustes del servidor WebSocket; el código usa el puerto 4455).
- Python 3 (en la guía original aparece "Python 3.11"; otras versiones no verificadas).
- Librerías de Python, según lo que importa el código (no hay `requirements.txt`, así que **no hay versiones fijadas**): `numpy`, `Pillow`, `scipy`, `websockets`, `sounddevice`, `vosk`, `torch` y `torchlibrosa`.
- ffmpeg, para crear los videos y los clips. Lo busca en el PATH, en `%LOCALAPPDATA%\AutoSubs\ffmpeg.exe`, en la carpeta de CapCut o en `sistema\ffmpeg.exe`.
- Para el Ayudante: un micrófono, el modelo de voz Vosk en español y el punto de control (checkpoint) de la IA de risa (ver Instalación).
- Para los videos: DaVinci Resolve (cualquier editor que lea `.mov` con transparencia, en realidad).

## Instalación

1. Instala las librerías:
   `pip install numpy pillow scipy websockets sounddevice vosk torch torchlibrosa`
2. **Modelo de voz Vosk (español).** Descarga un modelo español desde [alphacephei.com/vosk/models](https://alphacephei.com/vosk/models) (licencia Apache-2.0), descomprímelo y deja su contenido en la carpeta `sistema\modelo-es\` (esa es la ruta fija que busca `oido.py`). Sin él, el Ayudante no arranca y `Animar Gato.bat` falla; en videos puedes usar `--sin-palabras`. Sirve cualquier modelo español de Vosk; el pequeño (`vosk-model-small-es`) es el más liviano.
3. **Checkpoint de la IA de risa.** Coloca el archivo `MobileNetV1.pth` en `sistema\risa\MobileNetV1.pth`. Es el modelo preentrenado MobileNetV1 del proyecto PANNs (Qiuqiang Kong), entrenado con AudioSet, que el código lee con `torch.load` y espera con una clave `model`. Dónde bajarlo: el repositorio oficial de PANNs ([qiuqiangkong/audioset_tagging_cnn](https://github.com/qiuqiangkong/audioset_tagging_cnn)) enlaza los modelos preentrenados en Zenodo; descarga `MobileNetV1_mAP=0.389.pth` y renómbralo a `MobileNetV1.pth`. Sin él, el Ayudante sigue funcionando sin detectar risa, pero `Animar Gato.bat` fallaría a menos que uses `--sin-risa`.
4. **Clips para DaVinci (opcional).** La carpeta `Clips DaVinci\` no viene en el repositorio. Se genera con `Crear Clips Reacciones.bat`, que crea un `.mov` transparente de 3 segundos por cada sticker de `PNG\Reacciones` (necesita ffmpeg). Ver Uso.
5. En OBS: crea una fuente de tipo **Navegador** con estos datos (ver abajo): desmarca "Archivo local", ancho 1000, alto 1000, y URL
   `file:///RUTA/A/avatar-gato/gato.html?pass=TU_CLAVE&mic=Mic/Aux`
   Cambia `RUTA/A/avatar-gato` por la ruta real de la carpeta (con `%20` en vez de espacios), `TU_CLAVE` por la contraseña del WebSocket de OBS y `Mic/Aux` por el nombre exacto de tu micrófono en OBS.

## Uso

### En stream (OBS)

1. Con OBS abierto, haz doble clic en `Configurar OBS (reacciones).bat`. Crea la escena "Gato reacciones" con fuentes invisibles ("Gato: lentes", "Gato: error", etc.). No las borres ni renombres.
2. En OBS, Archivo, Configuración, Atajos: asigna teclas a "Mostrar Gato: lentes", "Mostrar Gato: error"... (y "Mostrar 'Gato dudar'" en la escena donde tengas esa fuente). El gato las oculta solo.
3. Al empezar el stream, abre `Ayudante del Gato.bat` y déjalo abierto. Detecta tus palabras clave, el "mmmm", la risa (con IA) y cuando tecleas. Edita las palabras en `palabras clave.txt` (una por línea).

El gato se controla por parámetros en la URL (por ejemplo `&debug=1`, `&dormir=60`, `&risa=0`, `&escala=0.8`). La lista completa está en el comentario al principio de `gato.html` y en `LEEME - COMO USAR.txt`.

### En videos (DaVinci Resolve)

1. Arrastra tu audio o video encima de `Animar Gato.bat`. Crea `tu archivo - gato.mov` (ProRes 4444 con transparencia) al lado del original.
2. Importa ese `.mov` en DaVinci, ponlo en V2 y ajusta Zoom/Posición.
3. Para reacciones animadas encima: ejecuta `Crear Clips Reacciones.bat` (por defecto a 30 fps; si tu línea de tiempo es otra, edita `--fps 30` dentro del `.bat`). Salen en `Clips DaVinci\`; arrastra los clips a tu Media Pool.
4. Hay también stickers fijos con transparencia en `PNG\Reacciones\`.

La guía completa, con todas las opciones, está en [LEEME - COMO USAR.txt](LEEME%20-%20COMO%20USAR.txt). Ojo: ese archivo menciona rutas y accesos directos del equipo del autor (por ejemplo una carpeta "Documentos" o un acceso directo en el Escritorio) que no existen en tu instalación.

## Privacidad y seguridad

- Todo corre en tu equipo. Según la guía, el reconocimiento de voz (Vosk) y la IA de risa funcionan sin internet. Lo único que hace falta descargar de internet son los dos modelos de la Instalación.
- La conexión con OBS es solo local (`ws://127.0.0.1:4455`).
- **Contraseña de OBS:** nunca va en el repositorio. `gato.html` la recibe en la URL (`?pass=TU_CLAVE`, que queda guardada en tu OBS). Los scripts de Python (`Configurar OBS` y `Ayudante`) la leen de `~/.config/obs-studio-mcp/credentials.json` (campo `password`) si existe en tu equipo, y si no, te la piden por la consola al ejecutarse. Si no usas esa herramienta, simplemente escríbela cuando la pida.
- El Ayudante solo detecta que pulsas teclas (letras, números, espacio, etc.); según el código no guarda cuáles. El audio del micrófono se procesa en vivo y no se guarda.
- Revisa el código antes de ejecutar cualquier script de terceros; los `.bat` solo llaman a los `.py` de `sistema\`.

## Créditos y licencias de terceros

- Las imágenes del gato fueron creadas por el autor del proyecto con una herramienta de generación de imágenes con IA.
- **PANNs** (Qiuqiang Kong): código en `sistema\risa\` (`models.py`, `pytorch_utils.py`, etiquetas de AudioSet), licencia **MIT**, conservada en `sistema\risa\LICENSE`. El checkpoint `MobileNetV1.pth` **no se incluye**: bájalo tú.
- [Vosk](https://alphacephei.com/vosk): biblioteca de reconocimiento de voz offline. El modelo español **no se incluye**; descárgalo tú (los modelos de Vosk se publican con licencia Apache-2.0; confirma la de tu modelo en su página).
- Librerías de Python: NumPy, Pillow, SciPy, websockets, sounddevice, PyTorch, torchlibrosa, cada una con su licencia.
- [OBS Studio](https://obsproject.com) (GPL) y ffmpeg: se instalan aparte.
- Las etiquetas de AudioSet (`class_labels_indices.csv`) vienen del proyecto PANNs / AudioSet de Google.

## Licencia

MIT. Ver [LICENSE](LICENSE). Las partes de terceros mantienen sus propias licencias (por ejemplo `sistema/risa/LICENSE`).
