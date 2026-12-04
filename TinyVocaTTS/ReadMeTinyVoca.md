I added ctk meaning customtkinter verison which is more beautiful.

Just rename it to tiny_voca_studio.py and the existing one to another name, so that you switch between the two depending on what you want to run. 

You can also modify the trex studio to call both files and launch them at once.

# Fixing Tiny Voca Voca64 Dependencies with uv

> **A setup and troubleshooting guide for Trex Studio users**

## 1. Introduction

Tiny Voca Studio supports two distinct speech-generation paths:

- **Classic Tiny Voca:** Uses the existing ONNX-based runtime.
- **Voca64:** Uses the Designed Voices runtime, which requires additional Python dependencies, including PyTorch.

A common installation problem occurs when Tiny Voca launches successfully but displays the following error:

```text
The Voca64 pack is not installed yet.

Missing: torch, safetensors, designed_tts

Run tinyvoca_pro.bat once (visible), it installs the Voca64 pack.
```

This error indicates that the Python environment running Tiny Voca cannot import the required Voca64 packages.

It does not necessarily mean that the model files are missing or corrupted.

In this project, each TTS engine has its own independent Python environment managed by **uv**. Consequently, installing a package into another Python environment does not make it available to Tiny Voca.

The correct solution is to declare the missing dependencies in TinyVocaTTS's `pyproject.toml`, regenerate its lockfile, and synchronize its environment.

---

## 2. Understanding the Problem

The TinyVocaTTS project is located inside the main Trex Studio workspace:

```text
D:\Text.To.Speech.UV\
│
├── .trex-tools\
│   └── uv.exe
│
├── TinyVocaTTS\
│   ├── designed-voices\
│   │   └── voca64\
│   │       └── config.json
│   │
│   ├── tiny-voca\
│   │   ├── onnx\
│   │   ├── phonemizer\
│   │   └── config.json
│   │
│   ├── pyproject.toml
│   ├── uv.lock
│   └── tiny_voca_studio.py
│
└── Trex-Studio.pyw
```

Trex Studio acts as the central launcher for the individual TTS applications.

Each engine maintains its own dependency configuration and lockfile.

This separation is important because Tiny Voca's dependencies should be installed into its own environment rather than into the global Python installation or another engine's environment.

### Why the error happens

The original TinyVocaTTS dependency configuration contained:

- onnxruntime
- numpy
- soundfile
- pygame
- huggingface-hub
- dizione

However, it did not explicitly declare the Voca64 runtime dependencies:

- torch
- safetensors
- designed-voices-tts

As a result, running `uv sync` using the original project configuration could successfully synchronize the environment while still leaving Voca64 unavailable.

This is a dependency declaration problem, not necessarily a model installation problem.

---

## 3. Updating pyproject.toml

Open:

```text
D:\Text.To.Speech.UV\TinyVocaTTS\pyproject.toml
```

Replace its contents with:

```toml
[project]
name = "trexstudio-tinyvocatts-studio"
version = "1.0.0"
description = "Independent TrexStudio TTS engine"
requires-python = ">=3.11,<3.12"

dependencies = [
    "onnxruntime",
    "numpy",
    "soundfile",
    "pygame",
    "huggingface-hub",
    "dizione @ https://github.com/n4ze3m/dizione/archive/refs/heads/main.zip",

    # Voca64 PyTorch runtime
    "torch==2.8.0",
    "safetensors>=0.6,<0.8",
    "designed-voices-tts @ https://github.com/fraunhofer-iem/designed-voices-tts/archive/24bc402df7fdb29adb07e27e4f707edd523788dc.tar.gz",
]

[tool.uv]
package = false

# Voca64 uses the CPU PyTorch distribution.
[[tool.uv.index]]
name = "pytorch-cpu"
url = "https://download.pytorch.org/whl/cpu"
explicit = true

[tool.uv.sources]
torch = { index = "pytorch-cpu" }
```

### Understanding the additions

**1. PyTorch**

```toml
"torch==2.8.0"
```

PyTorch provides the tensor operations and model execution infrastructure required by the Voca64 runtime.

The version is pinned to avoid uncontrolled version changes.

**2. Safetensors**

```toml
"safetensors>=0.6,<0.8"
```

Safetensors provides support for loading tensor data stored in the Safetensors format.

**3. Designed Voices**

```toml
"designed-voices-tts @ https://github.com/fraunhofer-iem/designed-voices-tts/archive/24bc402df7fdb29adb07e27e4f707edd523788dc.tar.gz"
```

This installs the Designed Voices runtime directly from a pinned GitHub source revision.

Using a specific revision makes the dependency more reproducible than installing an unspecified latest version from the repository.

**4. CPU PyTorch index**

```toml
[[tool.uv.index]]
name = "pytorch-cpu"
url = "https://download.pytorch.org/whl/cpu"
explicit = true

[tool.uv.sources]
torch = { index = "pytorch-cpu" }
```

This directs uv to obtain PyTorch from the official CPU wheel index.

It avoids unnecessarily installing a CUDA-enabled PyTorch distribution when the application is configured to use CPU inference.

---

## 4. Regenerating the uv Lockfile

Updating `pyproject.toml` is not sufficient.

The existing `uv.lock` describes the previously resolved dependency set. It must be regenerated to include the new packages.

Open PowerShell and execute:

```powershell
cd D:\Text.To.Speech.UV\TinyVocaTTS
```

Use the uv executable bundled with Trex Studio:

```powershell
& "D:\Text.To.Speech.UV\.trex-tools\uv.exe" lock
```

This resolves the updated dependency configuration and regenerates:

```text
TinyVocaTTS\uv.lock
```

### Why the lockfile matters

Trex Studio uses locked synchronization.

In particular, the `--locked` option tells uv not to silently modify the lockfile during synchronization.

If the project configuration has changed but the lockfile has not been regenerated, synchronization can fail because the two files no longer describe the same dependency set.

The correct order is therefore:

1. Update `pyproject.toml`.
2. Run `uv lock`.
3. Run `uv sync --locked`.

---

## 5. Synchronizing TinyVocaTTS

After regenerating the lockfile, execute:

```powershell
& "D:\Text.To.Speech.UV\.trex-tools\uv.exe" sync --locked --python 3.11
```

Run this command from:

```text
D:\Text.To.Speech.UV\TinyVocaTTS
```

This synchronizes the project's environment using the updated lockfile.

The expected environment is:

```text
TinyVocaTTS\
└── .venv\
    └── Scripts\
        └── python.exe
```

The important point is that the dependencies must be installed into TinyVocaTTS's environment.

Installing them into another engine's `.venv` or the global Python environment will not resolve the problem.

---

## 6. Verifying the Installation

After synchronization, verify that all three packages can be imported.

From the TinyVocaTTS project directory, execute:

```powershell
& ".\.venv\Scripts\python.exe" -c "import torch, safetensors, designed_tts; print('Torch:', torch.__version__); print('Safetensors:', safetensors.__version__); print('Designed TTS: READY')"
```

A successful result should resemble:

```text
Torch: 2.8.0+cpu
Safetensors: 0.x.x
Designed TTS: READY
```

The exact Safetensors version depends on the resolved lockfile.

### What this verification proves

| Test | What it verifies |
|---|---|
| `import torch` | PyTorch is available |
| `import safetensors` | Safetensors is available |
| `import designed_tts` | Designed Voices can be imported |
| `torch.__version__` | Installed PyTorch version |
| `Safetensors.__version__` | Installed Safetensors version |

If all three imports succeed, the original missing-package condition has been resolved.

This does not independently prove that every Voca64 model asset is valid or that inference succeeds; those require an actual model-loading test.

---

## 7. Returning to Trex Studio

Once the environment has synchronized successfully:

1. Close any running Tiny Voca instance.
2. Open Trex Studio.
3. Allow the launcher to refresh or verify the Tiny Voca environment.
4. Launch Tiny Voca normally.
5. Test the Classic ONNX engine.
6. Test Voca64 separately.

Trex Studio should now find the dependencies in TinyVocaTTS's own environment.

There should be no need to install these packages globally or modify the environments of the other TTS engines.

---

## 8. Important Dependency Considerations

### Python version

The project declares:

```toml
requires-python = ">=3.11,<3.12"
```

Keep the project on Python 3.11 unless the application's compatibility requirements are deliberately changed.

### NumPy compatibility

Adding a new runtime can change the resolved versions of transitive dependencies.

For example, PyTorch and ONNX Runtime may impose their own NumPy compatibility requirements.

Let uv resolve these requirements and inspect the resulting lockfile rather than manually forcing unrelated package versions.

### CPU versus CUDA

The configuration above uses CPU PyTorch.

If GPU acceleration is introduced later, the PyTorch index and installation strategy must be reconsidered. Do not simply mix CPU and CUDA distributions.

### Independent environments

Do not install Tiny Voca's Voca64 dependencies into:

- KittenTTS
- KokoroTTS
- ParadeeTTS
- PhononTTS
- PiperTTS
- PocketTTS
- SopranoTTS
- SupertonicTTS
- UnderdogTTS

Each engine should retain its own dependency configuration.

---

## 9. Troubleshooting

### Error: `No module named 'torch'`

Possible causes:

- uv synchronization did not complete.
- The wrong Python interpreter was used.
- PyTorch was installed into a different environment.

Verify using:

```powershell
& ".\.venv\Scripts\python.exe" -c "import torch; print(torch.__version__)"
```

### Error: `No module named 'safetensors'`

Verify that Safetensors is present in the resolved dependency configuration and rerun:

```powershell
uv sync --locked --python 3.11
```

### Error: `No module named 'designed_tts'`

Check that the pinned Designed Voices dependency was successfully resolved and installed.

Verify directly:

```powershell
& ".\.venv\Scripts\python.exe" -c "import designed_tts; print('READY')"
```

### Error: lockfile needs updating

Run:

```powershell
uv lock
```

Then:

```powershell
uv sync --locked --python 3.11
```

Do not repeatedly run locked synchronization against an outdated lockfile.

### Error: PyTorch installation fails

Check:

- Internet connectivity.
- Python version.
- Available disk space.
- Compatibility of the selected PyTorch wheel with the Windows architecture.
- Whether uv can access the configured CPU wheel index.

---

## 10. Final Checklist

Before considering the repair complete:

- [ ] `pyproject.toml` includes the Voca64 dependencies.
- [ ] The PyTorch CPU index is configured.
- [ ] `uv.lock` has been regenerated.
- [ ] `uv sync --locked --python 3.11` completes successfully.
- [ ] `torch` imports successfully.
- [ ] `safetensors` imports successfully.
- [ ] `designed_tts` imports successfully.
- [ ] Trex Studio can launch Tiny Voca.
- [ ] Classic ONNX generation still works.
- [ ] Voca64 can load its model and generate audio.

---

## Conclusion

The Voca64 missing-package error is caused by an incomplete dependency declaration in the TinyVocaTTS project.

The correct repair is to declare the additional runtime dependencies, regenerate the uv lockfile, and synchronize the project's isolated environment.

This preserves Trex Studio's architecture:

**One launcher. Independent TTS projects. Independent dependency environments. Reproducible installations through uv.**

No global package installation is necessary, and the other TTS engines do not need to be modified.

