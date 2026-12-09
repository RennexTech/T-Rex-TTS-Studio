# 🦖 T-Rex-TTS-Studio

### Ten TTS engines. One control room. Zero GPUs required to run... 😈

<img width="1680" height="1002" alt="image" src="https://github.com/user-attachments/assets/49eec160-8366-4f02-87c9-064da871151c" />

A desktop launcher and collection of standalone Text-to-Speech studios.

Choose an engine. Open its studio. Make it talk.

<img width="1680" height="1002" alt="image" src="https://github.com/user-attachments/assets/fe3e1669-41ba-45a7-9716-f220179dc68f" />

---

## 🚀 Features

- 10 independent TTS studios.
- One central desktop manager.
- Separate Python environments for each engine.
- Individual engine launching.
- Automatic environment setup with UV.
- Model downloads handled during setup.
- No need to manually configure every engine.

## 🗣️ Included Studios

| Engine | Studio |
|---|---|
| KittenTTS | Kitten Studio |
| KokoroTTS | Kokoro Studio |
| ParadeeTTS | Paradee Studio |
| PhononTTS | Phonon Studio |
| PiperTTS | Piper Studio |
| PocketTTS | Pocket Studio |
| SopranoTTS | Soprano Studio |
| SupertonicTTS | Supertonic Studio |
| TinyVocaTTS | TinyVoca Studio |
| UnderdogTTS | Underdog Studio |

Ten engines. One launcher. Pick your voice. 🎙️

---

## 💻 Requirements

- Windows 10/11
- 64-bit Python 3.11
- Internet connection for initial setup
- Disk space for dependencies and downloaded models

UV is managed by the setup system.

Each studio maintains its own virtual environment.

---

## ⚙️ Installation

**1. Clone the repository**

```bash
git clone https://github.com/RennexTech/T-Rex-TTS-Studio.git
cd T-Rex-TTS-Studio
```

**2. Run setup - The word complete tells python do the 10 voices, install all their dependencies, get me up and running.**

```bash
python setup.py --profile complete
```

This prepares the environments and downloads the required models.

**3. Launch T-Rex Studio**

```bash
python Trex-Studio.py
```

That's it.

Let the machine speak. 🤖

---

## 🧰 Setup Options

| Command | Purpose |
|---|---|
| `python setup.py` | Run the default setup |
| `python setup.py --profile essential` | Install the essential profile |
| `python setup.py --profile complete` | Install the complete profile |
| `python setup.py --skip-models` | Skip model downloads |
| `python setup.py --verify` | Verify the environments |
| `python setup.py --only KokoroTTS` | Prepare a specific engine |

---

## 📁 Project Structure

```text
T-Rex-TTS-Studio/
│
├── Trex-Studio.py
├── setup.py
│
├── KittenTTS/
├── KokoroTTS/
├── ParadeeTTS/
├── PhononTTS/
├── PiperTTS/
├── PocketTTS/
├── SopranoTTS/
├── SupertonicTTS/
├── TinyVocaTTS/
└── UnderdogTTS/
```

Every studio is independent.

Every engine has its own environment.

No environment-sharing chaos. 💀

---

## 📦 Models

Model weights are not bundled with this repository.

The setup system downloads the required files.

Downloaded models remain local to your machine.

Check each model's license and usage conditions.

---

## 📜 Licensing

T-Rex-TTS-Studio's original code is intended to use the MIT License.

Third-party components retain their respective licenses.

Some engines, models, voices and bundled assets have additional restrictions.

**Underdog Woof:** its included non-commercial license. Show some love! And respect!💥🤘

See the individual license files and third-party notices.

---

## ❤️ Credits

Respect to the developers and researchers behind the engines included here.

And a special thank you to the TinyVoca creator for the encouragement and support.

Open-source projects are built by people who make cool things.

---

## 😈 Final Words

This is not one TTS engine pretending to be ten.

It's ten independent studios under one roof.

**Welcome to the T-Rex.** 🦖

The project will be ported to a single C++ application / Android implementation. But for now, you can run it quite easy on any os, since its mostly python. 
