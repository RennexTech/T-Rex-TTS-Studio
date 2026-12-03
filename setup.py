
from __future__ import annotations

import argparse
import hashlib
import json
import os
import platform
import shutil
import subprocess
import sys
import tempfile
import time
import urllib.error
import urllib.request
import zipfile

from pathlib import Path
from typing import Any


# ============================================================
# TREXSTUDIO — UNIFIED TTS ENVIRONMENT SETUP
# ============================================================
#
# Project:
#     D:\Text.To.Speech.UV
#
# Responsibilities:
#     1. Bootstrap UV locally.
#     2. Install a managed Python runtime.
#     3. Create independent environments for all ten studios.
#     4. Install engine-specific dependencies.
#     5. Preserve and validate existing model assets.
#     6. Download missing default models and voice assets.
#     7. Verify Python environments and Tkinter.
#     8. Generate setup-report.json.
#
# No global pip installation.
# No BAT/VBS launchers.
# No CustomTkinter.
# No shared Python environment between studios.
#
# ============================================================


ROOT = Path(__file__).resolve().parent

TOOLS_DIR = ROOT / ".trex-tools"
LOG_DIR = ROOT / "logs"
REPORT_FILE = ROOT / "setup-report.json"

PYTHON_VERSION = "3.11"

UV_EXE = TOOLS_DIR / "uv.exe"

USER_AGENT = "TrexStudio-Setup/1.0"

TIMEOUT = 60

PROFILE_CHOICES = ("essential", "complete")


# ============================================================
# ENGINE DEFINITIONS
# ============================================================

ENGINES: dict[str, dict[str, Any]] = {

    "KittenTTS": {
        "script": "kitten_studio.py",
        "dependencies": [
            "numpy",
            "soundfile",
            "pygame",
            (
                "kittentts @ "
                "https://github.com/KittenML/KittenTTS/"
                "releases/download/0.8.1/"
                "kittentts-0.8.1-py3-none-any.whl"
            ),
        ],
    },

    
    "KokoroTTS": {
        "script": "kokoro_studio_pro.py",
        "dependencies": [
            "kokoro-onnx",
            "onnxruntime",
            "numpy",
            "soundfile",
            "pygame",
        ],
    },

    "ParadeeTTS": {
        "script": "paradee_studio.py",
        "dependencies": [
            "paradee @ git+https://github.com/"
            "sahilmahendrakar/paradee",
            "numpy",
            "soundfile",
            "pygame",
        ],
    },

    "PhononTTS": {
        "script": "phonon_studio.py",
        "dependencies": [
            "torch",
            (
                "transformers @ "
                "https://github.com/huggingface/transformers/"
                "archive/refs/heads/main.zip"
            ),
            "numpy",
            "soundfile",
            "pygame",
            "safetensors",
            "huggingface-hub",
        ],
    },

    "PiperTTS": {
        "script": "piper_studio_pro.py",
        "dependencies": [
            "piper-tts",
            "numpy",
            "soundfile",
            "pygame",
        ],
    },

    "PocketTTS": {
        "script": "pocket_studio.py",
        "dependencies": [
            "pocket-tts",
            "numpy",
            "soundfile",
            "pygame",
        ],
    },

    "SopranoTTS": {
        "script": "soprano_studio.py",
        "dependencies": [
            "soprano-tts",
            "numpy",
            "soundfile",
            "pygame",
        ],
    },

    "SupertonicTTS": {
        "script": "supertonic_studio_pro.py",
        "dependencies": [
            "supertonic",
            "numpy",
            "soundfile",
            "pygame",
        ],
    },

    "TinyVocaTTS": {
        "script": "tiny_voca_studio.py",
        "dependencies": [
            "onnxruntime",
            "numpy",
            "soundfile",
            "pygame",
            "huggingface-hub",
            (
                "dizione @ "
                "https://github.com/n4ze3m/dizione/"
                "archive/refs/heads/main.zip"
            ),
        ],
    },

    "UnderdogTTS": {
        "script": "underdog_studio_pro.py",
        "dependencies": [
            "numpy",
            "pygame",
            "huggingface-hub",
        ],
    },
}


# ============================================================
# EXISTING MODEL ASSETS
# ============================================================

KOKORO_FILES = {
    "kokoro-v1.0.onnx": {
        "url": (
            "https://github.com/thewh1teagle/kokoro-onnx/"
            "releases/download/model-files-v1.1/"
            "kokoro-v1.0.onnx"
        ),
        "sha256": (
            "beb0d1848dee9a49da392cc3df26958d"
            "46cfa35d321edf434f52949153f0df3a"
        ),
    },

    "voices-v1.0.bin": {
        "url": (
            "https://github.com/thewh1teagle/kokoro-onnx/"
            "releases/download/model-files-v1.1/"
            "voices-v1.0.bin"
        ),
        "sha256": (
            "bca610b8308e8d99f32e6fe4197e7ec0"
            "1679264efed0cac9140fe9c29f1fbf7d"
        ),
    },
}


PIPER_DEFAULT_VOICE = "en_US-lessac-medium"


KITTEN_MODELS = {
    "essential": [
        "KittenML/kitten-tts-micro-0.8",
    ],

    "complete": [
        "KittenML/kitten-tts-micro-0.8",
        "KittenML/kitten-tts-mini-0.8",
        "KittenML/kitten-tts-nano-0.8-fp32",
        "KittenML/kitten-tts-nano-0.8-int8",
    ],
}


POCKET_MODELS = {
    "essential": [
        "english",
    ],

    "complete": [
        "english",
        "english_18m_2026-10",
        "english_7m_2026-10",
        "english_2m_2026-10",
    ],
}


POCKET_VOICES = [
    "alba",
    "anna",
    "azelma",
    "bill_boerst",
    "caro_davy",
    "charles",
    "cosette",
    "eponine",
    "eve",
    "fantine",
    "george",
    "jane",
    "jean",
    "javert",
    "marius",
    "mary",
    "michael",
    "paul",
    "peter_yearsley",
    "stuart_bell",
    "vera",
]


# ============================================================
# LOGGING AND REPORTING
# ============================================================

REPORT: dict[str, Any] = {
    "project": "TrexStudio",
    "version": "1.0",
    "started": None,
    "finished": None,
    "profile": None,
    "python_version": PYTHON_VERSION,
    "platform": platform.platform(),
    "engines": {},
    "warnings": [],
    "errors": [],
}


def timestamp() -> str:
    return time.strftime("%Y-%m-%d %H:%M:%S")


def log(message: str) -> None:
    print(f"[{timestamp()}] {message}", flush=True)


def warning(message: str) -> None:
    REPORT["warnings"].append(message)
    log(f"WARNING: {message}")


def error(message: str) -> None:
    REPORT["errors"].append(message)
    log(f"ERROR: {message}")


def save_report() -> None:
    REPORT["finished"] = timestamp()

    try:
        REPORT_FILE.write_text(
            json.dumps(REPORT, indent=4),
            encoding="utf-8",
        )
    except Exception as exc:
        log(f"Could not save report: {exc}")


def engine_report(name: str) -> dict[str, Any]:
    return REPORT["engines"].setdefault(
        name,
        {
            "environment": "pending",
            "models": "pending",
            "verification": "pending",
            "messages": [],
        },
    )


# ============================================================
# SUBPROCESS MANAGEMENT
# ============================================================

def run(
    command: list[str],
    *,
    cwd: Path | None = None,
    check: bool = True,
    timeout: int | None = None,
) -> subprocess.CompletedProcess:

    log("RUN: " + subprocess.list2cmdline(command))

    result = subprocess.run(
        command,
        cwd=str(cwd) if cwd else str(ROOT),
        text=True,
        stdout=subprocess.PIPE,
        stderr=subprocess.STDOUT,
        encoding="utf-8",
        errors="replace",
        timeout=timeout,
    )

    if result.stdout:
        print(result.stdout, end="", flush=True)

    if check and result.returncode != 0:
        raise RuntimeError(
            f"Command failed with exit code "
            f"{result.returncode}"
        )

    return result


def engine_python(engine: str) -> Path:
    return ROOT / engine / ".venv" / "Scripts" / "python.exe"


def engine_uv(engine: str, *args: str) -> list[str]:
    return [
        str(UV_EXE),
        *args,
    ]


# ============================================================
# PLATFORM CHECKS
# ============================================================

def check_platform() -> None:

    if os.name != "nt":
        raise RuntimeError(
            "This setup program currently targets Windows."
        )

    if platform.machine().lower() not in (
        "amd64",
        "x86_64",
        "arm64",
        "aarch64",
    ):
        raise RuntimeError(
            f"Unsupported architecture: {platform.machine()}"
        )

    if sys.version_info < (3, 9):
        raise RuntimeError(
            "Run setup.py using Python 3.9 or newer."
        )

    if shutil.disk_usage(ROOT).free < 8 * 1024**3:
        warning(
            "Less than 8 GB free disk space is available. "
            "Model downloads may require considerably more."
        )

    log("Platform checks passed.")


# ============================================================
# NETWORK DOWNLOADS
# ============================================================

def download_file(
    url: str,
    destination: Path,
    *,
    sha256: str | None = None,
) -> bool:

    destination.parent.mkdir(
        parents=True,
        exist_ok=True,
    )

    if destination.exists():

        if sha256:
            existing_hash = hashlib.sha256(
                destination.read_bytes()
            ).hexdigest()

            if existing_hash.lower() != sha256.lower():
                warning(
                    f"Existing file has an unexpected checksum: "
                    f"{destination}"
                )

        log(f"Existing file preserved: {destination}")
        return False

    temp_file = destination.with_suffix(
        destination.suffix + ".download"
    )

    request = urllib.request.Request(
        url,
        headers={"User-Agent": USER_AGENT},
    )

    log(f"Downloading: {destination.name}")

    try:
        with urllib.request.urlopen(
            request,
            timeout=TIMEOUT,
        ) as response:

            with temp_file.open("wb") as output:

                shutil.copyfileobj(
                    response,
                    output,
                )

        if sha256:
            actual_hash = hashlib.sha256(
                temp_file.read_bytes()
            ).hexdigest()

            if actual_hash.lower() != sha256.lower():
                raise RuntimeError(
                    f"SHA256 mismatch for {destination.name}"
                )

        temp_file.replace(destination)

        log(f"Downloaded: {destination.name}")
        return True

    except Exception:
        if temp_file.exists():
            temp_file.unlink()

        raise


# ============================================================
# UV BOOTSTRAP
# ============================================================

def get_uv_asset() -> str:

    machine = platform.machine().lower()

    if machine in ("amd64", "x86_64"):
        return "uv-x86_64-pc-windows-msvc.zip"

    if machine in ("arm64", "aarch64"):
        return "uv-aarch64-pc-windows-msvc.zip"

    raise RuntimeError("Unsupported Windows architecture.")


def bootstrap_uv() -> None:

    TOOLS_DIR.mkdir(
        parents=True,
        exist_ok=True,
    )

    if UV_EXE.exists():
        result = run(
            [str(UV_EXE), "--version"],
            check=False,
        )

        if result.returncode == 0:
            log("Existing local UV installation reused.")
            return

        warning("Existing UV executable could not be verified.")

    log("Fetching latest UV release information.")

    api_url = "https://api.github.com/repos/astral-sh/uv/releases/latest"

    request = urllib.request.Request(
        api_url,
        headers={
            "User-Agent": USER_AGENT,
            "Accept": "application/vnd.github+json",
        },
    )

    with urllib.request.urlopen(
        request,
        timeout=TIMEOUT,
    ) as response:
        release = json.loads(response.read())

    expected_asset = get_uv_asset()

    asset_url = None

    for asset in release.get("assets", []):
        if asset["name"] == expected_asset:
            asset_url = asset["browser_download_url"]
            break

    if not asset_url:
        raise RuntimeError(
            f"Could not locate UV release asset: "
            f"{expected_asset}"
        )

    archive = TOOLS_DIR / "uv-download.zip"

    download_file(
        asset_url,
        archive,
    )

    with zipfile.ZipFile(archive) as zf:

        candidates = [
            item for item in zf.namelist()
            if item.lower().endswith("/uv.exe")
            or item.lower() == "uv.exe"
        ]

        if not candidates:
            raise RuntimeError(
                "UV archive did not contain uv.exe."
            )

        with zf.open(candidates[0]) as source:
            with UV_EXE.open("wb") as destination:
                shutil.copyfileobj(source, destination)

    archive.unlink(missing_ok=True)

    run([
        str(UV_EXE),
        "--version",
    ])

    log("UV installed locally.")


def install_managed_python() -> None:

    log(f"Installing managed Python {PYTHON_VERSION}.")

    run([
        str(UV_EXE),
        "python",
        "install",
        PYTHON_VERSION,
    ])

    log("Managed Python installation complete.")


# ============================================================
# UV PROJECT GENERATION
# ============================================================


def generate_pyproject(engine: str) -> None:

    folder = ROOT / engine

    project_file = folder / "pyproject.toml"
    version_file = folder / ".python-version"

    if not project_file.exists():

        dependencies = ENGINES[engine]["dependencies"]

        # Give every studio a unique project identity.
        # Never use the external engine package name here.
        project_name = f"trexstudio-{engine.lower()}-studio"

        lines = [
            "[project]",
            f'name = "{project_name}"',
            'version = "1.0.0"',
            'description = "Independent TrexStudio TTS engine"',
            'requires-python = ">=3.11,<3.12"',
            "dependencies = [",
        ]

        for dependency in dependencies:
            lines.append(
                "    " + json.dumps(dependency) + ","
            )

        lines.extend([
            "]",
            "",
            "[tool.uv]",
            "package = false",
            "",
        ])

        project_file.write_text(
            "\n".join(lines),
            encoding="utf-8",
        )

        log(f"Created {project_file}")

    else:
        log(f"Preserving existing {project_file}")

    if not version_file.exists():
        version_file.write_text(
            PYTHON_VERSION,
            encoding="utf-8",
        )



# ============================================================
# ENVIRONMENT CREATION
# ============================================================

def prepare_environment(engine: str) -> None:

    folder = ROOT / engine

    report = engine_report(engine)

    if not folder.is_dir():
        raise RuntimeError(
            f"Engine directory is missing: {folder}"
        )

    script = folder / ENGINES[engine]["script"]

    if not script.exists():
        raise RuntimeError(
            f"Studio script is missing: {script}"
        )

    generate_pyproject(engine)

    lock_file = folder / "uv.lock"

    if lock_file.exists():

        log(f"Existing lockfile found for {engine}.")

        command = engine_uv(
            engine,
            "sync",
            "--locked",
            "--python",
            PYTHON_VERSION,
        )

    else:

        log(f"Generating initial lockfile for {engine}.")

        run(
            engine_uv(
                engine,
                "lock",
                "--python",
                PYTHON_VERSION,
            ),
            cwd=folder,
        )

        command = engine_uv(
            engine,
            "sync",
            "--locked",
            "--python",
            PYTHON_VERSION,
        )

    run(
        command,
        cwd=folder,
        timeout=1800,
    )

    python_exe = engine_python(engine)

    if not python_exe.exists():
        raise RuntimeError(
            f"Environment Python was not created: {python_exe}"
        )

    report["environment"] = "ready"

    log(f"{engine} environment prepared.")


# ============================================================
# PYTHON MODEL-DOWNLOAD HELPERS
# ============================================================

def python_code(
    engine: str,
    code: str,
    *,
    timeout: int = 3600,
) -> None:

    interpreter = engine_python(engine)

    run(
        [
            str(interpreter),
            "-c",
            code,
        ],
        cwd=ROOT / engine,
        timeout=timeout,
    )


def python_script(
    engine: str,
    script: str,
    *args: str,
    timeout: int = 3600,
) -> None:

    interpreter = engine_python(engine)

    run(
        [
            str(interpreter),
            script,
            *args,
        ],
        cwd=ROOT / engine,
        timeout=timeout,
    )


# ============================================================
# KITTEN TTS
# ============================================================

def prepare_kitten(profile: str) -> None:

    models = KITTEN_MODELS[profile]

    for model in models:

        log(f"Preparing Kitten model: {model}")

        code = (
            "from kittentts import KittenTTS\n"
            f"model = KittenTTS({model!r})\n"
            "print('Kitten model loaded successfully.')\n"
        )

        python_code(
            "KittenTTS",
            code,
        )


# ============================================================
# KOKORO TTS
# ============================================================

def prepare_kokoro() -> None:

    folder = ROOT / "KokoroTTS"

    for filename, details in KOKORO_FILES.items():

        destination = folder / filename

        download_file(
            details["url"],
            destination,
            sha256=details["sha256"],
        )

    required = [
        folder / "kokoro-v1.0.onnx",
        folder / "voices-v1.0.bin",
    ]

    missing = [
        str(path)
        for path in required
        if not path.exists()
    ]

    if missing:
        raise RuntimeError(
            "Kokoro model assets are missing: "
            + ", ".join(missing)
        )

    log("Kokoro assets are present.")


# ============================================================
# PARADEE TTS
# ============================================================

def prepare_paradee() -> None:

    python_code(
        "ParadeeTTS",
        (
            "from paradee import Paradee\n"
            "model = Paradee()\n"
            "print('Paradee initialized successfully.')\n"
        ),
    )


# ============================================================
# PHONON TTS
# ============================================================

def prepare_phonon() -> None:

    script = ROOT / "PhononTTS" / "phonon_studio.py"

    log("Using Phonon's own model download routine.")

    python_script(
        "PhononTTS",
        str(script),
        "--download",
        timeout=7200,
    )


# ============================================================
# PIPER TTS
# ============================================================

def prepare_piper() -> None:

    folder = ROOT / "PiperTTS" / "piper_voices"

    model = folder / f"{PIPER_DEFAULT_VOICE}.onnx"
    config = folder / f"{PIPER_DEFAULT_VOICE}.onnx.json"

    if model.exists() and config.exists():
        log("Piper default voice already exists. Reusing it.")
        return

    folder.mkdir(
        parents=True,
        exist_ok=True,
    )

    python_script(
        "PiperTTS",
        "-m",
        "piper.download_voices",
        PIPER_DEFAULT_VOICE,
        "--data-dir",
        str(folder),
    )

    if not model.exists() or not config.exists():
        raise RuntimeError(
            "Piper default voice download did not produce "
            "both the model and its JSON configuration."
        )


# ============================================================
# POCKET TTS
# ============================================================

def prepare_pocket(profile: str) -> None:

    models = POCKET_MODELS[profile]

    for model_name in models:

        log(f"Preparing PocketTTS model: {model_name}")

        code = f"""
from pocket_tts import TTSModel

try:
    model = TTSModel.load_model(language={model_name!r})
except TypeError:
    model = TTSModel.load_model()

print("PocketTTS model initialized.")
"""

        python_code(
            "PocketTTS",
            code,
            timeout=7200,
        )

    if profile == "complete":

        log("Preparing PocketTTS voice prompts.")

        for voice in POCKET_VOICES:

            code = f"""
from pocket_tts import TTSModel

model = TTSModel.load_model()
model.get_state_for_audio_prompt({voice!r})

print("Voice prompt prepared: {voice}")
"""

            try:
                python_code(
                    "PocketTTS",
                    code,
                    timeout=1800,
                )

            except Exception as exc:
                warning(
                    f"PocketTTS voice {voice} could not "
                    f"be prepared: {exc}"
                )


# ============================================================
# SOPRANO TTS
# ============================================================

def prepare_soprano() -> None:

    python_code(
        "SopranoTTS",
        (
            "from soprano import SopranoTTS\n"
            "model = SopranoTTS("
            "backend='auto', "
            "device='auto', "
            "cache_size_mb=100, "
            "decoder_batch_size=1"
            ")\n"
            "print('Soprano initialized successfully.')\n"
        ),
        timeout=7200,
    )


# ============================================================
# SUPERTONIC TTS
# ============================================================

def prepare_supertonic() -> None:

    python_code(
        "SupertonicTTS",
        (
            "from supertonic import TTS\n"
            "tts = TTS(auto_download=True)\n"
            "print('Supertonic initialized successfully.')\n"
        ),
        timeout=7200,
    )


# ============================================================
# TINYVOCA TTS
# ============================================================

def prepare_tinyvoca() -> None:

    folder = ROOT / "TinyVocaTTS"

    classic = folder / "tiny-voca"

    classic_model = classic / "onnx" / "model.onnx"
    classic_config = classic / "config.json"

    if classic_model.exists() and classic_config.exists():

        log("TinyVoca classic model already exists. Reusing it.")

    else:

        warning(
            "TinyVoca classic assets are incomplete. "
            "Automatic replacement is intentionally disabled "
            "to protect existing model files."
        )

    voca64 = folder / "designed-voices" / "voca64"

    if (
        (voca64 / "model.safetensors").exists()
        and (voca64 / "config.json").exists()
    ):
        log("TinyVoca Voca64 assets already exist. Reusing them.")

    else:
        warning(
            "TinyVoca Voca64 assets are incomplete. "
            "Optional Voca64 setup is not part of Essential."
        )


# ============================================================
# UNDERDOG TTS
# ============================================================

def prepare_underdog() -> None:

    folder = ROOT / "UnderdogTTS"
    package_folder = folder / "underdog-woof"

    package = package_folder / "underdog_woof"

    if package.exists():
        log("Underdog package already exists. Reusing it.")
        return

    log("Downloading Underdog-Woof from Hugging Face.")

    code = f"""
from huggingface_hub import snapshot_download

snapshot_download(
    repo_id="ConwayResearch/Underdog-Woof",
    local_dir={str(package_folder)!r},
)

print("Underdog model repository downloaded.")
"""

    python_code(
        "UnderdogTTS",
        code,
        timeout=7200,
    )

    if not package.exists():
        raise RuntimeError(
            "Underdog download did not produce the "
            "expected underdog_woof package directory."
        )

    warning(
        "Underdog-Woof has a non-commercial license. "
        "Review its license before commercial distribution."
    )


# ============================================================
# MODEL PREPARATION DISPATCH
# ============================================================

MODEL_PREPARERS = {
    "KittenTTS": prepare_kitten,
    "KokoroTTS": lambda profile: prepare_kokoro(),
    "ParadeeTTS": lambda profile: prepare_paradee(),
    "PhononTTS": lambda profile: prepare_phonon(),
    "PiperTTS": lambda profile: prepare_piper(),
    "PocketTTS": prepare_pocket,
    "SopranoTTS": lambda profile: prepare_soprano(),
    "SupertonicTTS": lambda profile: prepare_supertonic(),
    "TinyVocaTTS": lambda profile: prepare_tinyvoca(),
    "UnderdogTTS": lambda profile: prepare_underdog(),
}


# ============================================================
# ENVIRONMENT VERIFICATION
# ============================================================

def verify_engine(engine: str) -> None:

    interpreter = engine_python(engine)

    if not interpreter.exists():
        raise RuntimeError(
            f"Missing environment interpreter for {engine}"
        )

    run([
        str(interpreter),
        "-c",
        (
            "import sys; "
            "print('Python:', sys.version); "
            "import tkinter; "
            "print('Tkinter:', tkinter.TkVersion)"
        ),
    ])

    report = engine_report(engine)
    report["verification"] = "passed"

    log(f"{engine} verification passed.")


def verify_all() -> None:

    for engine in ENGINES:

        log("=" * 60)
        log(f"VERIFYING {engine}")
        log("=" * 60)

        try:
            verify_engine(engine)

        except Exception as exc:

            engine_report(engine)["verification"] = "failed"

            error(
                f"{engine} verification failed: {exc}"
            )


# ============================================================
# MAIN SETUP PROCESS
# ============================================================

def setup_engine(
    engine: str,
    profile: str,
    *,
    skip_models: bool = False,
) -> None:

    report = engine_report(engine)

    log("")
    log("#" * 65)
    log(f"PREPARING {engine}")
    log("#" * 65)

    try:

        prepare_environment(engine)

    except Exception as exc:

        report["environment"] = "failed"
        report["messages"].append(str(exc))

        error(
            f"{engine} environment preparation failed: {exc}"
        )

        return

    if skip_models:

        report["models"] = "skipped"

    else:

        try:

            MODEL_PREPARERS[engine](profile)

            report["models"] = "ready"

        except Exception as exc:

            report["models"] = "failed"
            report["messages"].append(str(exc))

            error(
                f"{engine} model preparation failed: {exc}"
            )

    try:

        verify_engine(engine)

    except Exception as exc:

        report["verification"] = "failed"
        report["messages"].append(str(exc))

        error(
            f"{engine} verification failed: {exc}"
        )


# ============================================================
# SUMMARY
# ============================================================

def print_summary() -> None:

    print()
    print("=" * 70)
    print("TREXSTUDIO SETUP SUMMARY")
    print("=" * 70)

    for engine, data in REPORT["engines"].items():

        print()
        print(engine)

        print(
            f"  Environment : {data['environment']}"
        )

        print(
            f"  Models      : {data['models']}"
        )

        print(
            f"  Verification: {data['verification']}"
        )

    print()
    print("-" * 70)

    print(
        f"Warnings: {len(REPORT['warnings'])}"
    )

    print(
        f"Errors:   {len(REPORT['errors'])}"
    )

    print(
        f"Report:   {REPORT_FILE}"
    )

    print("=" * 70)


# ============================================================
# COMMAND LINE INTERFACE
# ============================================================

def parse_arguments():

    parser = argparse.ArgumentParser(
        description="TrexStudio unified environment setup."
    )

    parser.add_argument(
        "--profile",
        choices=PROFILE_CHOICES,
        default="essential",
        help="Essential or Complete installation profile.",
    )

    parser.add_argument(
        "--only",
        nargs="+",
        choices=list(ENGINES.keys()),
        help="Prepare only the selected engines.",
    )

    parser.add_argument(
        "--skip-models",
        action="store_true",
        help="Install environments without preparing models.",
    )

    parser.add_argument(
        "--verify",
        action="store_true",
        help="Verify existing environments only.",
    )

    return parser.parse_args()


def main() -> int:

    args = parse_arguments()

    REPORT["started"] = timestamp()
    REPORT["profile"] = args.profile

    print()
    print("=" * 70)
    print("TREXSTUDIO — UNIFIED TTS SETUP")
    print("=" * 70)
    print(f"Project root: {ROOT}")
    print(f"Profile:      {args.profile}")
    print(f"Python:       {PYTHON_VERSION}")
    print("=" * 70)

    try:

        check_platform()

        if args.verify:

            verify_all()

            save_report()
            print_summary()

            return (
                0 if not REPORT["errors"] else 1
            )

        bootstrap_uv()

        install_managed_python()

        selected = args.only or list(ENGINES.keys())

        for engine in selected:

            setup_engine(
                engine,
                args.profile,
                skip_models=args.skip_models,
            )

            save_report()

    except KeyboardInterrupt:

        warning("Setup interrupted by the user.")

    except Exception as exc:

        error(str(exc))

    finally:

        save_report()
        print_summary()

    return (
        0 if not REPORT["errors"] else 1
    )


if __name__ == "__main__":
    raise SystemExit(main())
