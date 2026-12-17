**English** | [Español](README.es.md)

# Avatar Gato

An animated meme cat for your OBS stream and your DaVinci Resolve videos: it moves its mouth with your voice, gets scared if you shout, celebrates if you laugh, hesitates if you say certain words, falls asleep if you go quiet and codes when you type.

The interface (OBS source names, console messages) and the guides are in Spanish.

## Who can use it?

Anyone with **Windows**, **OBS Studio** (with the WebSocket server enabled) and **Python 3** installed. For the DaVinci videos, having ffmpeg is enough. It works without internet once everything is downloaded. Level: **Intermediate** (you have to install Python libraries and manually download two models that are not in the repository).

## Requirements

- Windows (the Helper uses Windows' `GetAsyncKeyState` to know whether you are typing, and the launchers are `.bat`).
- [OBS Studio](https://obsproject.com) with the WebSocket server active (Tools, WebSocket Server Settings; the code uses port 4455).
- Python 3 (the original guide mentions "Python 3.11"; other versions not verified).
- Python libraries, based on what the code imports (there is no `requirements.txt`, so **no versions are pinned**): `numpy`, `Pillow`, `scipy`, `websockets`, `sounddevice`, `vosk`, `torch` and `torchlibrosa`.
- ffmpeg, to create the videos and clips. It looks for it in the PATH, in `%LOCALAPPDATA%\AutoSubs\ffmpeg.exe`, in the CapCut folder or in `sistema\ffmpeg.exe`.
- For the Helper: a microphone, the Spanish Vosk speech model and the laughter AI checkpoint (see Installation).
- For the videos: DaVinci Resolve (any editor that reads `.mov` with transparency, really).

## Installation

1. Install the libraries:
   `pip install numpy pillow scipy websockets sounddevice vosk torch torchlibrosa`
2. **Vosk speech model (Spanish).** Download a Spanish model from [alphacephei.com/vosk/models](https://alphacephei.com/vosk/models) (Apache-2.0 license), unzip it and put its contents in the `sistema\modelo-es\` folder (that is the fixed path `oido.py` looks for). Without it, the Helper does not start and `Animar Gato.bat` fails; for videos you can use `--sin-palabras`. Any Spanish Vosk model works; the small one (`vosk-model-small-es`) is the lightest.
3. **Laughter AI checkpoint.** Place the file `MobileNetV1.pth` at `sistema\risa\MobileNetV1.pth`. It is the pretrained MobileNetV1 model from the PANNs project (Qiuqiang Kong), trained on AudioSet, which the code reads with `torch.load` and expects with a `model` key. Where to get it: the official PANNs repository ([qiuqiangkong/audioset_tagging_cnn](https://github.com/qiuqiangkong/audioset_tagging_cnn)) links the pretrained models on Zenodo; download `MobileNetV1_mAP=0.389.pth` and rename it to `MobileNetV1.pth`. Without it, the Helper keeps working without detecting laughter, but `Animar Gato.bat` would fail unless you use `--sin-risa`.
4. **Clips for DaVinci (optional).** The `Clips DaVinci\` folder is not in the repository. It is generated with `Crear Clips Reacciones.bat`, which creates a 3-second transparent `.mov` for each sticker in `PNG\Reacciones` (needs ffmpeg). See Usage.
5. In OBS: create a **Browser** source with these settings (see below): uncheck "Local file", width 1000, height 1000, and URL
   `file:///RUTA/A/avatar-gato/gato.html?pass=TU_CLAVE&mic=Mic/Aux`
   Change `RUTA/A/avatar-gato` to the real path of the folder (with `%20` instead of spaces), `TU_CLAVE` to the OBS WebSocket password and `Mic/Aux` to the exact name of your microphone in OBS.

## Usage

### On stream (OBS)

1. With OBS open, double-click `Configurar OBS (reacciones).bat`. It creates the "Gato reacciones" scene with invisible sources ("Gato: lentes", "Gato: error", etc.). Do not delete or rename them.
2. In OBS, File, Settings, Hotkeys: assign keys to "Mostrar Gato: lentes", "Mostrar Gato: error"... (and "Mostrar 'Gato dudar'" in the scene where you have that source). The cat hides them by itself.
3. When you start the stream, open `Ayudante del Gato.bat` and leave it open. It detects your keywords, the "mmmm", laughter (with AI) and when you type. Edit the words in `palabras clave.txt` (one per line).

The cat is controlled by URL parameters (for example `&debug=1`, `&dormir=60`, `&risa=0`, `&escala=0.8`). The full list is in the comment at the top of `gato.html` and in `LEEME - COMO USAR.txt`.

### In videos (DaVinci Resolve)

1. Drag your audio or video onto `Animar Gato.bat`. It creates `tu archivo - gato.mov` (ProRes 4444 with transparency) next to the original.
2. Import that `.mov` into DaVinci, put it on V2 and adjust Zoom/Position.
3. For animated reactions on top: run `Crear Clips Reacciones.bat` (30 fps by default; if your timeline is different, edit `--fps 30` inside the `.bat`). They come out in `Clips DaVinci\`; drag the clips into your Media Pool.
4. There are also fixed stickers with transparency in `PNG\Reacciones\`.

The full guide, with all the options, is in [LEEME - COMO USAR.txt](LEEME%20-%20COMO%20USAR.txt) (in Spanish).

## Privacy and security

- Everything runs on your machine. According to the guide, speech recognition (Vosk) and the laughter AI work without internet. The only things that need to be downloaded from the internet are the two models from Installation.
- The connection to OBS is local only (`ws://127.0.0.1:4455`).
- **OBS password:** it is never in the repository. `gato.html` receives it in the URL (`?pass=TU_CLAVE`, which is stored in your OBS). The Python scripts (`Configurar OBS` and `Ayudante`) read it from `~/.config/obs-studio-mcp/credentials.json` (`password` field) if it exists on your machine, and if not, they ask for it in the console when run. If you do not use that tool, just type it when asked.
- The Helper only detects that you press keys (letters, numbers, space, etc.); according to the code it does not store which ones. Microphone audio is processed live and is not saved.
- Review the code before running any third-party script; the `.bat` files only call the `.py` files in `sistema\`.

## Credits and third-party licenses

- The cat images were created by the project's author with an AI image generation tool.
- **PANNs** (Qiuqiang Kong): code in `sistema\risa\` (`models.py`, `pytorch_utils.py`, AudioSet labels), **MIT** license, kept in `sistema\risa\LICENSE`. The `MobileNetV1.pth` checkpoint is **not included**: download it yourself.
- [Vosk](https://alphacephei.com/vosk): offline speech recognition library. The Spanish model is **not included**; download it yourself (Vosk models are published under the Apache-2.0 license; confirm the one for your model on its page).
- Python libraries: NumPy, Pillow, SciPy, websockets, sounddevice, PyTorch, torchlibrosa, each with its own license.
- [OBS Studio](https://obsproject.com) (GPL) and ffmpeg: installed separately.
- The AudioSet labels (`class_labels_indices.csv`) come from the PANNs / Google AudioSet project.

## License

MIT. See [LICENSE](LICENSE). Third-party parts keep their own licenses (for example `sistema/risa/LICENSE`).
