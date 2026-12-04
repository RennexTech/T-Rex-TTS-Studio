from __future__ import annotations

import ast
import json
import sys
import os
import queue
import shutil
import subprocess
import threading
import time
import tkinter as tk
import tkinter.font as tkfont

from concurrent.futures import ThreadPoolExecutor
from dataclasses import dataclass, field
from pathlib import Path
from tkinter import messagebox

try:
    # Pillow gives real anti-aliased rounded corners and soft shadows.
    # Without it the UI still works (smooth polygons, no shadows).
    from PIL import Image, ImageDraw, ImageFilter, ImageTk
    HAS_PIL = True
except Exception:
    HAS_PIL = False


# ============================================================
# TREXSTUDIO CONFIGURATION
# ============================================================

APP_NAME = "TrexStudio"
VERSION = "0.4.0"

WORKSPACE = Path(__file__).resolve().parent

MAX_CHECK_WORKERS = 5
CHECK_TIMEOUT = 10

QUEUE_POLL_INTERVAL = 120
PROCESS_POLL_INTERVAL = 1200
BATCH_LAUNCH_DELAY = 450

FONT = "Segoe UI"
MONO_FONT = "Consolas"

SETTINGS_FILE = WORKSPACE / ".trex-settings.json"


# ============================================================
# THEMES  (cream light is the default, dark is one click away)
# ============================================================

THEMES = {
    "light": {
        "bg": "#F4EEE1",
        "header": "#FBF7EE",
        "card": "#FFFCF5",
        "card_border": "#E8DEC9",
        "shadow": "#7A5C1E",
        "shadow_a": 46,
        "input": "#FFFCF5",
        "input_border": "#DDD0B6",

        "text": "#2A2318",
        "secondary": "#6C604C",
        "muted": "#9A8E78",

        "accent": "#0F766E",
        "accent_fg": "#FFFFFF",
        "accent_hover": "#0B5F58",

        "btn_primary_bg": "#0F766E",
        "btn_primary_hover": "#0B5F58",
        "btn_primary_fg": "#FFFFFF",
        "btn_neutral_bg": "#EDE4D1",
        "btn_neutral_hover": "#E3D7BD",
        "btn_neutral_fg": "#3A3123",
        "btn_danger_bg": "#F7E0DA",
        "btn_danger_hover": "#F0CBC2",
        "btn_danger_fg": "#B23A2B",
        "btn_ghost_bg": "#FFFCF5",
        "btn_ghost_hover": "#F3EBDA",
        "btn_ghost_fg": "#5A4F3C",
        "btn_ghost_line": "#DDD0B6",
        "btn_console_bg": "#3B3325",
        "btn_console_hover": "#4B4130",
        "btn_console_fg": "#E9DFC9",
        "btn_dis_bg": "#EFE8D8",
        "btn_dis_fg": "#B5AA92",

        "seg_bg": "#E9E0CC",
        "seg_sel": "#FFFCF5",
        "seg_line": "#DCCFB4",

        "ready_bg": "#DCEFE0",
        "ready_fg": "#1E7A47",
        "run_bg": "#CBEAE5",
        "run_fg": "#0F766E",
        "issue_bg": "#F8DBD5",
        "issue_fg": "#B23A2B",
        "info_bg": "#DFE8F7",
        "info_fg": "#2F5DA8",
        "neutral_bg": "#EDE4D1",
        "neutral_fg": "#8A7D66",

        "console": "#2B2519",
        "console_fg": "#E9DFC9",
        "console_muted": "#A39880",
        "select": "#5A4B2C",

        "thumb": "#D6C9AD",
        "thumb_hover": "#B9AA89",
        "check_line": "#CDBF9F",
    },
    "dark": {
        "bg": "#12161D",
        "header": "#171C25",
        "card": "#1B212C",
        "card_border": "#2A3242",
        "shadow": "#000000",
        "shadow_a": 120,
        "input": "#1B212C",
        "input_border": "#2F384A",

        "text": "#EEF1F6",
        "secondary": "#9AA6B8",
        "muted": "#6B778B",

        "accent": "#2DD4BF",
        "accent_fg": "#062B27",
        "accent_hover": "#5EEAD4",

        "btn_primary_bg": "#2DD4BF",
        "btn_primary_hover": "#5EEAD4",
        "btn_primary_fg": "#062B27",
        "btn_neutral_bg": "#252D3B",
        "btn_neutral_hover": "#2F3A4D",
        "btn_neutral_fg": "#DDE3EE",
        "btn_danger_bg": "#3B2630",
        "btn_danger_hover": "#4B2F3B",
        "btn_danger_fg": "#FCA5A5",
        "btn_ghost_bg": "#1B212C",
        "btn_ghost_hover": "#252D3B",
        "btn_ghost_fg": "#B6C0D0",
        "btn_ghost_line": "#2F384A",
        "btn_console_bg": "#171D27",
        "btn_console_hover": "#202838",
        "btn_console_fg": "#B9C6D8",
        "btn_dis_bg": "#1F2531",
        "btn_dis_fg": "#566176",

        "seg_bg": "#0E1219",
        "seg_sel": "#242C3A",
        "seg_line": "#2F384A",

        "ready_bg": "#133A32",
        "ready_fg": "#4ADE9A",
        "run_bg": "#12403B",
        "run_fg": "#2DD4BF",
        "issue_bg": "#45242B",
        "issue_fg": "#F87171",
        "info_bg": "#1B2D4A",
        "info_fg": "#7AB2FF",
        "neutral_bg": "#252D3B",
        "neutral_fg": "#8793A8",

        "console": "#0C1016",
        "console_fg": "#B9C6D8",
        "console_muted": "#5F6C80",
        "select": "#25466B",

        "thumb": "#2F384A",
        "thumb_hover": "#46526A",
        "check_line": "#46526A",
    },
}

# Live theme. Mutated in place so every widget sees changes.
T: dict = {}


def load_settings() -> dict:

    try:
        return json.loads(SETTINGS_FILE.read_text(encoding="utf-8"))
    except Exception:
        return {}


def save_settings(data: dict):

    try:
        SETTINGS_FILE.write_text(
            json.dumps(data, indent=2),
            encoding="utf-8",
        )
    except OSError:
        pass


SETTINGS = load_settings()


def set_theme(name: str):

    if name not in THEMES:
        name = "light"

    T.clear()
    T.update(THEMES[name])

    return name


set_theme(SETTINGS.get("theme", "light"))


ENGINE_CONFIG = [
    {
        "name": "KittenTTS",
        "script": "kitten_studio.py",
        "description": "Compact neural speech generation",
    },
    {
        "name": "KokoroTTS",
        "script": "kokoro_studio_pro.py",
        "description": "Expressive, high-quality voice generation",
    },
    {
        "name": "ParadeeTTS",
        "script": "paradee_studio.py",
        "description": "Paradee speech studio",
    },
    {
        "name": "PhononTTS",
        "script": "phonon_studio.py",
        "description": "Phonon speech studio",
    },
    {
        "name": "PiperTTS",
        "script": "piper_studio_pro.py",
        "description": "Fast local neural speech",
    },
    {
        "name": "PocketTTS",
        "script": "pocket_studio.py",
        "description": "Portable speech generation",
    },
    {
        "name": "SopranoTTS",
        "script": "soprano_studio.py",
        "description": "Soprano speech studio",
    },
    {
        "name": "SupertonicTTS",
        "script": "supertonic_studio_pro.py",
        "description": "Supertonic speech generation",
    },
    {
        "name": "TinyVocaTTS",
        "script": "tiny_voca_studio.py",
        "description": "TinyVoca voice studio",
    },
    {
        "name": "UnderdogTTS",
        "script": "underdog_studio_pro.py",
        "description": "Underdog speech generation",
    },
]


# ============================================================
# ENGINE MODEL
# ============================================================

@dataclass
class Engine:

    name: str
    script_name: str
    description: str

    folder: Path
    python: Path
    script: Path

    status: str = "NOT CHECKED"
    detail: str = "Waiting for verification"
    check_time: float = 0.0

    process: subprocess.Popen | None = None

    checking: bool = False
    syncing: bool = False

    selected: tk.BooleanVar | None = field(
        default=None,
        repr=False,
    )

    @property
    def running(self) -> bool:
        return (
            self.process is not None
            and self.process.poll() is None
        )

    @property
    def ready(self) -> bool:
        return self.status == "READY"


def discover_engines(
    previous: dict[str, Engine] | None = None,
) -> list[Engine]:

    previous = previous or {}
    engines = []

    for item in ENGINE_CONFIG:

        name = item["name"]
        folder = WORKSPACE / name

        windows_python = (
            folder / ".venv" / "Scripts" / "python.exe"
        )

        unix_python = (
            folder / ".venv" / "bin" / "python"
        )

        python = (
            windows_python
            if windows_python.exists()
            else unix_python
        )

        script = folder / item["script"]

        # Preserve the existing Engine object when reloading.
        # This prevents losing a live subprocess reference.

        old = previous.get(name)

        if old is not None:

            old.folder = folder
            old.python = python
            old.script = script
            old.script_name = item["script"]
            old.description = item["description"]

            engines.append(old)

        else:

            engines.append(
                Engine(
                    name=name,
                    script_name=item["script"],
                    description=item["description"],
                    folder=folder,
                    python=python,
                    script=script,
                )
            )

    return engines


# ============================================================
# PREFLIGHT VERIFICATION
# ============================================================

def verify_engine(engine: Engine):

    started = time.perf_counter()

    def result(status: str, detail: str):

        return (
            status,
            detail,
            time.perf_counter() - started,
        )

    if not engine.folder.is_dir():
        return result(
            "MISSING",
            "Engine directory not found",
        )

    if not (engine.folder / "pyproject.toml").is_file():
        return result(
            "MISSING",
            "pyproject.toml not found",
        )

    if not engine.script.is_file():
        return result(
            "MISSING",
            f"Studio script not found: {engine.script_name}",
        )

    if not engine.python.is_file():
        return result(
            "MISSING",
            "Virtual environment Python not found",
        )

    # Check Python syntax without importing the studio.

    try:

        source = engine.script.read_text(
            encoding="utf-8",
            errors="replace",
        )

        ast.parse(
            source,
            filename=str(engine.script),
        )

    except SyntaxError as exc:

        return result(
            "ERROR",
            f"Syntax error on line {exc.lineno}: {exc.msg}",
        )

    except OSError as exc:

        return result(
            "ERROR",
            str(exc),
        )

    # Verify that the engine's own Python can run
    # and that Tkinter is available in that environment.

    probe = (
        "import sys, tkinter; "
        "print("
        "f'{sys.version_info.major}.{sys.version_info.minor} | "
        "Tk {tkinter.TkVersion}'"
        ")"
    )

    try:

        flags = (
            getattr(subprocess, "CREATE_NO_WINDOW", 0)
            if os.name == "nt"
            else 0
        )

        completed = subprocess.run(
            [
                str(engine.python),
                "-c",
                probe,
            ],
            cwd=str(engine.folder),
            capture_output=True,
            text=True,
            timeout=CHECK_TIMEOUT,
            check=False,
            creationflags=flags,
        )

    except subprocess.TimeoutExpired:

        return result(
            "SLOW",
            f"Python verification exceeded {CHECK_TIMEOUT}s",
        )

    except OSError as exc:

        return result(
            "ERROR",
            str(exc),
        )

    if completed.returncode != 0:

        detail = (
            completed.stderr
            or completed.stdout
            or "Python/Tkinter verification failed"
        )

        return result(
            "ERROR",
            detail.strip().splitlines()[-1][:220],
        )

    return result(
        "READY",
        completed.stdout.strip(),
    )


# ============================================================
# ROUNDED DRAWING KIT
# ============================================================
# Everything below is plain Tk. Shapes are rendered as
# supersampled RGBA images (Pillow), cached, and placed on
# canvases. No native-control repaint problems on resize.

_IMG_CACHE: dict = {}
_SS = 4  # supersampling factor for smooth edges


def _rgb(color: str):

    color = color.lstrip("#")

    return tuple(
        int(color[i:i + 2], 16)
        for i in (0, 2, 4)
    )


def round_image(w, h, r, fill, outline, shadow, margin):

    key = (w, h, r, fill, outline, shadow, margin)

    cached = _IMG_CACHE.get(key)

    if cached is not None:
        return cached

    # Canvases keep their own references to what they draw,
    # so dropping the whole cache is always safe.
    if len(_IMG_CACHE) > 220:
        _IMG_CACHE.clear()

    full_w = w + margin * 2
    full_h = h + margin * 2

    base = Image.new("RGBA", (full_w, full_h), (0, 0, 0, 0))

    if shadow:

        color, blur, dy, alpha = shadow

        layer = Image.new(
            "RGBA",
            (full_w, full_h),
            _rgb(color) + (0,),
        )

        ImageDraw.Draw(layer).rounded_rectangle(
            (
                margin,
                margin + dy,
                margin + w - 1,
                margin + h - 1 + dy,
            ),
            r,
            fill=_rgb(color) + (alpha,),
        )

        layer = layer.filter(ImageFilter.GaussianBlur(blur))

        base = Image.alpha_composite(base, layer)

    # Transparent pixels carry the fill colour so the downscale
    # does not produce dark fringes at the corners.
    body = Image.new(
        "RGBA",
        (w * _SS, h * _SS),
        _rgb(outline or fill) + (0,),
    )

    draw = ImageDraw.Draw(body)

    box = (0, 0, w * _SS - 1, h * _SS - 1)

    if outline:

        draw.rounded_rectangle(box, r * _SS, fill=outline)

        draw.rounded_rectangle(
            (_SS, _SS, w * _SS - 1 - _SS, h * _SS - 1 - _SS),
            max(r - 1, 0) * _SS,
            fill=fill,
        )

    else:

        draw.rounded_rectangle(box, r * _SS, fill=fill)

    body = body.resize((w, h), Image.LANCZOS)

    base.alpha_composite(body, (margin, margin))

    photo = ImageTk.PhotoImage(base)

    _IMG_CACHE[key] = photo

    return photo


def _poly_round(cv, x1, y1, x2, y2, r, **kw):

    pts = [
        x1 + r, y1, x2 - r, y1, x2, y1,
        x2, y1 + r, x2, y2 - r, x2, y2,
        x2 - r, y2, x1 + r, y2, x1, y2,
        x1, y2 - r, x1, y1 + r, x1, y1,
    ]

    return cv.create_polygon(pts, smooth=True, **kw)


def put_round(
    cv,
    x,
    y,
    w,
    h,
    r,
    fill,
    outline=None,
    shadow=None,
    margin=0,
    tags=(),
):

    w = int(w)
    h = int(h)

    if w < 2 or h < 2:
        return

    r = int(min(r, w // 2, h // 2))

    if HAS_PIL:

        image = round_image(
            w, h, r, fill, outline, shadow, margin,
        )

        cv._refs.append(image)

        cv.create_image(
            x - margin,
            y - margin,
            image=image,
            anchor="nw",
            tags=tags,
        )

    else:

        _poly_round(
            cv, x, y, x + w, y + h, r,
            fill=fill,
            outline=outline or fill,
            tags=tags,
        )


# ============================================================
# WIDGETS
# ============================================================

class RoundButton(tk.Canvas):

    """Rounded button. kind: primary, neutral, danger, ghost, console."""

    def __init__(
        self,
        parent,
        text,
        command,
        kind="neutral",
        bg_key="card",
        height=36,
        width=None,
        padx=18,
        size=9,
    ):

        self._font = tkfont.Font(
            family=FONT,
            size=size,
            weight="bold",
        )

        self._text = text
        self._padx = padx
        self._hpx = height
        self._wpx = width or (
            self._font.measure(text) + padx * 2
        )

        super().__init__(
            parent,
            width=self._wpx,
            height=height,
            bg=T[bg_key],
            highlightthickness=0,
            bd=0,
            cursor="hand2",
        )

        self._refs = []
        self._cmd = command
        self._fixed_width = width is not None
        self.kind = kind
        self._bg_key = bg_key
        self._radius = max(8, int(height * 0.32))

        self._enabled = True
        self._hover = False
        self._down = False

        self.bind("<Enter>", self._on_enter)
        self.bind("<Leave>", self._on_leave)
        self.bind("<ButtonPress-1>", self._on_press)
        self.bind("<ButtonRelease-1>", self._on_release)

        self._draw()

    # -- API ---------------------------------------------------

    def configure(self, cnf=None, **kw):

        if "state" in kw:
            self.set_enabled(kw.pop("state") != "disabled")

        if "text" in kw:
            self.set_text(kw.pop("text"))

        if cnf or kw:
            return super().configure(cnf, **kw)

    config = configure

    def set_enabled(self, enabled: bool):

        enabled = bool(enabled)

        if enabled == self._enabled:
            return

        self._enabled = enabled
        self._hover = False
        self._down = False

        super().configure(
            cursor="hand2" if enabled else "arrow",
        )

        self._draw()

    def set_text(self, text):

        self._text = text

        if not self._fixed_width:

            self._wpx = (
                self._font.measure(text) + self._padx * 2
            )

            super().configure(width=self._wpx)

        self._draw()

    def retheme(self):

        super().configure(bg=T[self._bg_key])

        self._draw()

    # -- drawing -----------------------------------------------

    def _colors(self):

        if not self._enabled:
            return T["btn_dis_bg"], T["btn_dis_fg"], None

        kind = self.kind

        fill = T[
            f"btn_{kind}_hover"
            if (self._hover or self._down)
            else f"btn_{kind}_bg"
        ]

        line = T["btn_ghost_line"] if kind == "ghost" else None

        return fill, T[f"btn_{kind}_fg"], line

    def _draw(self):

        self.delete("all")

        self._refs = []

        fill, fg, line = self._colors()

        put_round(
            self,
            0,
            0,
            self._wpx,
            self._hpx,
            self._radius,
            fill,
            line,
        )

        self.create_text(
            self._wpx / 2,
            self._hpx / 2 + (1 if self._down else 0),
            text=self._text,
            fill=fg,
            font=self._font,
        )

    # -- events ------------------------------------------------

    def _on_enter(self, _event):

        if self._enabled:
            self._hover = True
            self._draw()

    def _on_leave(self, _event):

        self._hover = False
        self._down = False

        if self._enabled:
            self._draw()

    def _on_press(self, _event):

        if self._enabled:
            self._down = True
            self._draw()

    def _on_release(self, event):

        was_down = self._down

        self._down = False

        if not self._enabled:
            return

        self._draw()

        inside = (
            0 <= event.x < self._wpx
            and 0 <= event.y < self._hpx
        )

        if was_down and inside and self._cmd:
            self._cmd()


class RoundCheck(tk.Canvas):

    def __init__(
        self,
        parent,
        variable,
        command=None,
        bg_key="card",
        size=20,
    ):

        super().__init__(
            parent,
            width=size,
            height=size,
            bg=T[bg_key],
            highlightthickness=0,
            bd=0,
            cursor="hand2",
        )

        self._refs = []
        self._bg_key = bg_key
        self._size = size
        self._var = variable
        self._cmd = command
        self._hover = False

        self.bind("<Enter>", self._enter)
        self.bind("<Leave>", self._leave)
        self.bind("<Button-1>", self._click)

        variable.trace_add("write", lambda *_: self._draw())

        self._draw()

    def retheme(self):

        self.configure(bg=T[self._bg_key])
        self._draw()

    def _enter(self, _e):

        self._hover = True
        self._draw()

    def _leave(self, _e):

        self._hover = False
        self._draw()

    def _click(self, _e):

        self._var.set(not self._var.get())

        if self._cmd:
            self._cmd()

    def _draw(self):

        s = self._size

        self.delete("all")

        self._refs = []

        if self._var.get():

            put_round(self, 0, 0, s, s, 6, T["accent"])

            self.create_line(
                s * 0.27, s * 0.52,
                s * 0.43, s * 0.69,
                s * 0.74, s * 0.33,
                fill=T["accent_fg"],
                width=2,
                capstyle="round",
                joinstyle="round",
            )

        else:

            put_round(
                self,
                0,
                0,
                s,
                s,
                6,
                T["input"],
                T["accent"] if self._hover else T["check_line"],
            )


class RoundEntry(tk.Canvas):

    """Search box: rounded field, magnifier, placeholder, clear button."""

    def __init__(
        self,
        parent,
        variable,
        placeholder,
        bg_key="bg",
        height=42,
    ):

        super().__init__(
            parent,
            height=height,
            width=200,
            bg=T[bg_key],
            highlightthickness=0,
            bd=0,
        )

        self._refs = []
        self._bg_key = bg_key
        self._hpx = height
        self._var = variable
        self._ph = placeholder
        self._focused = False

        self.entry = tk.Entry(
            self,
            textvariable=variable,
            relief="flat",
            bd=0,
            highlightthickness=0,
            font=(FONT, 10),
        )

        self._entry_win = self.create_window(
            40,
            height / 2,
            window=self.entry,
            anchor="w",
        )

        self._ph_label = tk.Label(
            self,
            text=placeholder,
            anchor="w",
            font=(FONT, 10),
        )

        self._ph_win = self.create_window(
            41,
            height / 2,
            window=self._ph_label,
            anchor="w",
        )

        self._ph_label.bind(
            "<Button-1>",
            lambda _e: self.entry.focus_set(),
        )

        self.bind(
            "<Button-1>",
            lambda _e: self.entry.focus_set(),
        )

        self.entry.bind("<FocusIn>", self._focus_in)
        self.entry.bind("<FocusOut>", self._focus_out)
        self.bind("<Configure>", lambda _e: self._draw())

        variable.trace_add("write", lambda *_: self._draw())

        self._apply_colors()

    def _apply_colors(self):

        self.configure(bg=T[self._bg_key])

        self.entry.configure(
            bg=T["input"],
            fg=T["text"],
            insertbackground=T["text"],
            selectbackground=T["accent"],
            selectforeground=T["accent_fg"],
        )

        self._ph_label.configure(
            bg=T["input"],
            fg=T["muted"],
        )

    def retheme(self):

        self._apply_colors()
        self._draw()

    def _focus_in(self, _e):

        self._focused = True
        self._draw()

    def _focus_out(self, _e):

        self._focused = False
        self._draw()

    def _clear(self, _e=None):

        self._var.set("")
        self.entry.focus_set()

    def _draw(self):

        w = self.winfo_width()

        if w < 80:
            return

        h = self._hpx

        self.delete("deco")

        self._refs = []

        line = (
            T["accent"]
            if self._focused
            else T["input_border"]
        )

        put_round(
            self, 0, 0, w, h, 14,
            T["input"], line,
            tags=("deco",),
        )

        col = T["accent"] if self._focused else T["muted"]

        cx, cy = 22, h / 2 - 1

        self.create_oval(
            cx - 7, cy - 7, cx + 3, cy + 3,
            outline=col,
            width=2,
            tags=("deco",),
        )

        self.create_line(
            cx + 2, cy + 2, cx + 8, cy + 8,
            fill=col,
            width=2,
            capstyle="round",
            tags=("deco",),
        )

        empty = not self._var.get()

        if not empty:

            self.create_text(
                w - 20,
                h / 2 - 1,
                text="×",
                fill=T["muted"],
                font=(FONT, 16),
                tags=("deco", "clr"),
            )

            self.tag_bind("clr", "<Button-1>", self._clear)

        self.tag_lower("deco")

        self.coords(self._entry_win, 40, h / 2)

        self.itemconfigure(
            self._entry_win,
            width=max(20, w - 40 - 36),
        )

        self.itemconfigure(
            self._ph_win,
            state="normal" if empty else "hidden",
        )


class SegControl(tk.Canvas):

    """Segmented pill control for the filter row."""

    def __init__(
        self,
        parent,
        options,
        selected,
        on_select,
        bg_key="bg",
    ):

        self._font = tkfont.Font(
            family=FONT,
            size=9,
            weight="bold",
        )

        self._opts = options

        self._widths = [
            self._font.measure(label) + 32
            for _key, label in options
        ]

        self._total = sum(self._widths) + 8
        self._hpx = 38

        super().__init__(
            parent,
            width=self._total,
            height=self._hpx,
            bg=T[bg_key],
            highlightthickness=0,
            bd=0,
            cursor="hand2",
        )

        self._refs = []
        self._bg_key = bg_key
        self.selected = selected
        self._on = on_select
        self._hover = None

        self.bind("<Button-1>", self._click)
        self.bind("<Motion>", self._motion)
        self.bind("<Leave>", self._leave)

        self._draw()

    def _segments(self):

        x = 4

        out = []

        for (key, label), width in zip(
            self._opts,
            self._widths,
        ):

            out.append((key, label, x, x + width))

            x += width

        return out

    def _hit(self, x):

        for key, _label, x1, x2 in self._segments():

            if x1 <= x < x2:
                return key

        return None

    def set_selected(self, key):

        self.selected = key
        self._draw()

    def retheme(self):

        self.configure(bg=T[self._bg_key])
        self._draw()

    def _motion(self, event):

        hover = self._hit(event.x)

        if hover != self._hover:
            self._hover = hover
            self._draw()

    def _leave(self, _e):

        self._hover = None
        self._draw()

    def _click(self, event):

        key = self._hit(event.x)

        if key is None:
            return

        self.selected = key
        self._draw()

        self._on(key)

    def _draw(self):

        self.delete("all")

        self._refs = []

        h = self._hpx

        put_round(
            self, 0, 0, self._total, h, h // 2,
            T["seg_bg"],
        )

        for key, label, x1, x2 in self._segments():

            active = key == self.selected

            if active:

                put_round(
                    self,
                    x1,
                    4,
                    x2 - x1,
                    h - 8,
                    (h - 8) // 2,
                    T["seg_sel"],
                    T["seg_line"],
                )

            self.create_text(
                (x1 + x2) / 2,
                h / 2,
                text=label,
                font=self._font,
                fill=(
                    T["text"]
                    if active or key == self._hover
                    else T["secondary"]
                ),
            )


class StatsBar(tk.Canvas):

    """Dot + count + label chips: '10 studios  ● 10 ready ...'"""

    def __init__(self, parent, bg_key="bg"):

        self._f_num = tkfont.Font(
            family=FONT,
            size=10,
            weight="bold",
        )

        self._f_txt = tkfont.Font(
            family=FONT,
            size=9,
        )

        super().__init__(
            parent,
            width=560,
            height=28,
            bg=T[bg_key],
            highlightthickness=0,
            bd=0,
        )

        self._bg_key = bg_key
        self._items = []

    def set(self, items):

        self._items = items
        self._draw()

    def retheme(self):

        self.configure(bg=T[self._bg_key])
        self._draw()

    def _draw(self):

        self.delete("all")

        x = 2

        cy = 14

        for label, count, token in self._items:

            if token:

                self.create_oval(
                    x, cy - 4, x + 8, cy + 4,
                    fill=T[token],
                    outline=T[token],
                )

                x += 14

            number = str(count)

            self.create_text(
                x, cy,
                text=number,
                anchor="w",
                fill=T["text"],
                font=self._f_num,
            )

            x += self._f_num.measure(number) + 5

            self.create_text(
                x, cy,
                text=label,
                anchor="w",
                fill=T["secondary"],
                font=self._f_txt,
            )

            x += self._f_txt.measure(label) + 24


class SlimScroll(tk.Canvas):

    """Thin rounded scrollbar (drop-in for yscrollcommand)."""

    def __init__(self, parent, command, bg_key="bg"):

        super().__init__(
            parent,
            width=12,
            bg=T[bg_key],
            highlightthickness=0,
            bd=0,
        )

        self._cmd = command
        self._bg_key = bg_key
        self._lo = 0.0
        self._hi = 1.0
        self._drag = None
        self._hover = False

        self.bind("<Configure>", lambda _e: self._draw())
        self.bind("<ButtonPress-1>", self._press)
        self.bind("<B1-Motion>", self._motion)
        self.bind("<ButtonRelease-1>", self._release)
        self.bind("<Enter>", self._enter)
        self.bind("<Leave>", self._leave)

    def set(self, lo, hi):

        self._lo = float(lo)
        self._hi = float(hi)

        self._draw()

    def retheme(self):

        self.configure(bg=T[self._bg_key])
        self._draw()

    def _thumb(self):

        h = self.winfo_height()

        y1 = self._lo * h
        y2 = self._hi * h

        if y2 - y1 < 36:
            y2 = y1 + 36

        return y1, y2

    def _draw(self):

        self.delete("all")

        if self._hi - self._lo >= 0.999:
            return

        y1, y2 = self._thumb()

        self.create_line(
            6, y1 + 4, 6, y2 - 4,
            width=6,
            capstyle="round",
            fill=(
                T["thumb_hover"]
                if (self._hover or self._drag is not None)
                else T["thumb"]
            ),
        )

    def _enter(self, _e):

        self._hover = True
        self._draw()

    def _leave(self, _e):

        self._hover = False
        self._draw()

    def _press(self, event):

        y1, y2 = self._thumb()

        if y1 <= event.y <= y2:

            self._drag = event.y - y1

        else:

            self._cmd(
                "scroll",
                1 if event.y > y2 else -1,
                "pages",
            )

        self._draw()

    def _motion(self, event):

        if self._drag is None:
            return

        h = max(1, self.winfo_height())

        self._cmd(
            "moveto",
            (event.y - self._drag) / h,
        )

    def _release(self, _e):

        self._drag = None
        self._draw()


class RoundPanel(tk.Canvas):

    """Rounded container. Put children inside `.inner`."""

    def __init__(
        self,
        parent,
        bg_key,
        fill_key,
        height,
        radius=16,
        inset=12,
    ):

        super().__init__(
            parent,
            height=height,
            bg=T[bg_key],
            highlightthickness=0,
            bd=0,
        )

        self._refs = []
        self._bg_key = bg_key
        self._fill_key = fill_key
        self._radius = radius
        self._inset = inset

        self.inner = tk.Frame(self, bg=T[fill_key])

        self._win = self.create_window(
            inset,
            inset,
            window=self.inner,
            anchor="nw",
        )

        self.bind("<Configure>", self._on_configure)

    def retheme(self):

        self.configure(bg=T[self._bg_key])
        self.inner.configure(bg=T[self._fill_key])

        self._draw()

    def _on_configure(self, event):

        self.itemconfigure(
            self._win,
            width=max(10, event.width - self._inset * 2),
            height=max(10, event.height - self._inset * 2),
        )

        self._draw()

    def _draw(self):

        w = self.winfo_width()
        h = self.winfo_height()

        if w < 40 or h < 40:
            return

        self.delete("deco")

        self._refs = []

        put_round(
            self, 0, 0, w, h, self._radius,
            T[self._fill_key],
            T["card_border"],
            tags=("deco",),
        )

        self.tag_lower("deco")


class Logo(tk.Canvas):

    def __init__(self, parent, bg_key="header", size=46):

        super().__init__(
            parent,
            width=size,
            height=size,
            bg=T[bg_key],
            highlightthickness=0,
            bd=0,
        )

        self._refs = []
        self._bg_key = bg_key
        self._size = size

        self._draw()

    def retheme(self):

        self.configure(bg=T[self._bg_key])
        self._draw()

    def _draw(self):

        s = self._size

        self.delete("all")

        self._refs = []

        put_round(self, 0, 0, s, s, 14, T["accent"])

        self.create_text(
            s / 2,
            s / 2 - 1,
            text="T",
            fill=T["accent_fg"],
            font=(FONT, 20, "bold"),
        )


class EngineCard(tk.Canvas):

    """One studio. Drawn as a single canvas: rounded card,
    soft shadow, status pill, description, detail and actions."""

    HEIGHT = 188
    MARGIN = 8

    PILL = {
        "ready": ("ready_bg", "ready_fg"),
        "run": ("run_bg", "run_fg"),
        "issue": ("issue_bg", "issue_fg"),
        "info": ("info_bg", "info_fg"),
        "neutral": ("neutral_bg", "neutral_fg"),
    }

    def __init__(self, parent, app, engine):

        super().__init__(
            parent,
            width=120,
            height=self.HEIGHT,
            bg=T["bg"],
            highlightthickness=0,
            bd=0,
        )

        self._refs = []
        self.app = app
        self.engine = engine

        self._f_name = tkfont.Font(
            family=FONT, size=13, weight="bold",
        )

        self._f_desc = tkfont.Font(family=FONT, size=9)

        self._f_pill = tkfont.Font(
            family=FONT, size=8, weight="bold",
        )

        self._f_detail = tkfont.Font(family=MONO_FONT, size=8)

        self._view = (
            "NOT CHECKED",
            "neutral",
            "Waiting for verification",
            False,
        )

        self._cw = 0
        self._job = None

        self.check = RoundCheck(
            self,
            engine.selected,
            command=app.update_batch_controls,
            bg_key="card",
        )

        self.launch = RoundButton(
            self,
            "Launch",
            lambda: app.launch_engine(engine),
            kind="primary",
            bg_key="card",
            height=36,
            width=100,
        )

        self.stop = RoundButton(
            self,
            "Stop",
            lambda: app.stop_engine(engine),
            kind="danger",
            bg_key="card",
            height=36,
            width=80,
        )

        self.sync = RoundButton(
            self,
            "uv Sync",
            lambda: app.sync_engine(engine),
            kind="ghost",
            bg_key="card",
            height=30,
            width=88,
            size=8,
        )

        self._w_check = self.create_window(
            0, 0, window=self.check, anchor="nw",
        )

        self._w_launch = self.create_window(
            0, 0, window=self.launch, anchor="nw",
        )

        self._w_stop = self.create_window(
            0, 0, window=self.stop, anchor="nw",
        )

        self._w_sync = self.create_window(
            0, 0, window=self.sync, anchor="ne",
        )

        self.bind("<Configure>", self._on_configure)

    # -- API ---------------------------------------------------

    def set_view(
        self,
        status,
        kind,
        detail,
        running,
        launch_enabled,
        stop_enabled,
        sync_enabled,
    ):

        self.launch.set_enabled(launch_enabled)
        self.stop.set_enabled(stop_enabled)
        self.sync.set_enabled(sync_enabled)

        view = (status, kind, detail, running)

        if view != self._view:
            self._view = view
            self.redraw()

    def retheme(self):

        self.configure(bg=T["bg"])

        self.check.retheme()
        self.launch.retheme()
        self.stop.retheme()
        self.sync.retheme()

        self.redraw()

    # -- drawing -----------------------------------------------

    def _on_configure(self, event):

        if event.width == self._cw:
            return

        self._cw = event.width

        if self._job is not None:
            self.after_cancel(self._job)

        self._job = self.after(12, self.redraw)

    def redraw(self):

        self._job = None

        w = self._cw or self.winfo_width()

        if w < 160:
            return

        h = self.HEIGHT
        m = self.MARGIN

        bw = w - m * 2
        bh = h - m * 2

        status, kind, detail, running = self._view

        self.delete("deco")

        self._refs = []

        shadow = (T["shadow"], 5, 3, T["shadow_a"])

        put_round(
            self,
            m, m, bw, bh, 18,
            T["card"],
            T["accent"] if running else T["card_border"],
            shadow=shadow if HAS_PIL else None,
            margin=m,
            tags=("deco",),
        )

        # Name

        self.create_text(
            m + 50, m + 27,
            text=self.engine.name,
            anchor="w",
            fill=T["text"],
            font=self._f_name,
            tags=("deco",),
        )

        # Status pill

        bg_key, fg_key = self.PILL[kind]

        has_dot = kind != "neutral"

        tw = self._f_pill.measure(status)

        pw = tw + 24 + (12 if has_dot else 0)
        ph = 24

        px = w - m - 18 - pw
        py = m + 15

        put_round(
            self,
            px, py, pw, ph, ph // 2,
            T[bg_key],
            tags=("deco",),
        )

        tx = px + 12

        if has_dot:

            self.create_oval(
                tx, py + ph / 2 - 3,
                tx + 6, py + ph / 2 + 3,
                fill=T[fg_key],
                outline=T[fg_key],
                tags=("deco",),
            )

            tx += 12

        self.create_text(
            tx, py + ph / 2,
            text=status,
            anchor="w",
            fill=T[fg_key],
            font=self._f_pill,
            tags=("deco",),
        )

        # Description + divider

        self.create_text(
            m + 20, m + 60,
            text=self.engine.description,
            anchor="w",
            fill=T["secondary"],
            font=self._f_desc,
            tags=("deco",),
        )

        self.create_line(
            m + 20, m + 78, w - m - 20, m + 78,
            fill=T["card_border"],
            tags=("deco",),
        )

        # Detail (max two lines)

        text = (detail or "").replace("\n", " ")

        if len(text) > 130:
            text = text[:127] + "…"

        self.create_text(
            m + 20, m + 88,
            text=text,
            anchor="nw",
            width=bw - 40,
            fill=T["muted"],
            font=self._f_detail,
            tags=("deco",),
        )

        self.tag_lower("deco")

        # Child widgets

        top = h - m - 16 - 36

        self.coords(self._w_check, m + 18, m + 17)
        self.coords(self._w_launch, m + 18, top)
        self.coords(self._w_stop, m + 18 + 100 + 8, top)
        self.coords(self._w_sync, w - m - 18, top + 3)


# ============================================================
# MAIN APPLICATION
# ============================================================

class TrexStudio(tk.Tk):

    def __init__(self):

        super().__init__()

        self.title(
            f"{APP_NAME} | TTS Control Center"
        )

        self.geometry("1180x790")
        self.minsize(780, 560)

        self.theme_name = (
            SETTINGS.get("theme", "light")
            if SETTINGS.get("theme") in THEMES
            else "light"
        )

        self.configure(
            bg=T["bg"],
        )

        self.protocol(
            "WM_DELETE_WINDOW",
            self.close_application,
        )

        self.events = queue.Queue()

        self.executor = ThreadPoolExecutor(
            max_workers=MAX_CHECK_WORKERS,
            thread_name_prefix="TrexWorker",
        )

        self.engines = discover_engines()

        self.engine_map = {
            engine.name: engine
            for engine in self.engines
        }

        self.cards = {}

        self.checking = False
        self.closing = False

        self.search_var = tk.StringVar()
        self.filter_var = tk.StringVar(value="all")

        self.console_visible = False

        self.batch_queue = []
        self.batch_active = False

        self.previous_running = {}

        self.visible = []
        self._cols = 0

        self._themed = []
        self._custom = []

        self._build_interface()

        self._log("TrexStudio initialized.")
        self._log(f"Workspace: {WORKSPACE}")
        self._log(f"Registered studios: {len(self.engines)}")

        if not HAS_PIL:
            self._log(
                "Pillow not found: using basic rounded shapes "
                "(pip install pillow for shadows and smooth corners)."
            )

        self.after(250, self.start_verification)
        self.after(QUEUE_POLL_INTERVAL, self.process_events)
        self.after(PROCESS_POLL_INTERVAL, self.poll_processes)

    # ========================================================
    # THEME
    # ========================================================

    def _reg(self, widget, **tokens):

        """Register a plain Tk widget: option -> theme token."""

        self._themed.append((widget, tokens))

        widget.configure(
            **{key: T[token] for key, token in tokens.items()}
        )

        return widget

    def _cust(self, widget):

        """Register a custom widget that has retheme()."""

        self._custom.append(widget)

        return widget

    def apply_theme(self):

        self.configure(bg=T["bg"])

        for widget, tokens in self._themed:

            widget.configure(
                **{key: T[token] for key, token in tokens.items()}
            )

        for widget in self._custom:
            widget.retheme()

        self.console_text.tag_configure(
            "ts",
            foreground=T["console_muted"],
        )

        self.theme_button.set_text(
            "Dark mode"
            if self.theme_name == "light"
            else "Light mode"
        )

    def toggle_theme(self):

        self.theme_name = (
            "dark" if self.theme_name == "light" else "light"
        )

        set_theme(self.theme_name)

        SETTINGS["theme"] = self.theme_name
        save_settings(SETTINGS)

        self.apply_theme()

    # ========================================================
    # INTERFACE CONSTRUCTION
    # ========================================================

    def _build_interface(self):

        self._build_header()
        self._build_footer()
        self._build_toolbar()
        self._build_status_line()
        self._build_studio_area()
        self._build_console()

        self.apply_theme()
        self.update_summary()

    def _build_header(self):

        header = self._reg(
            tk.Frame(self, height=90),
            bg="header",
        )

        header.pack(fill="x")
        header.pack_propagate(False)

        line = self._reg(
            tk.Frame(self, height=1),
            bg="card_border",
        )

        line.pack(fill="x")

        left = self._reg(tk.Frame(header), bg="header")

        left.pack(side="left", padx=(26, 0))

        logo = self._cust(Logo(left, bg_key="header"))

        logo.pack(side="left")

        titles = self._reg(tk.Frame(left), bg="header")

        titles.pack(side="left", padx=(14, 0))

        title_row = self._reg(tk.Frame(titles), bg="header")

        title_row.pack(anchor="w")

        self._reg(
            tk.Label(
                title_row,
                text="TREX",
                font=(FONT, 19, "bold"),
            ),
            bg="header",
            fg="text",
        ).pack(side="left")

        self._reg(
            tk.Label(
                title_row,
                text="STUDIO",
                font=(FONT, 19, "bold"),
            ),
            bg="header",
            fg="accent",
        ).pack(side="left")

        self._reg(
            tk.Label(
                titles,
                text="Your TTS fleet. One control center.",
                font=(FONT, 9),
            ),
            bg="header",
            fg="secondary",
        ).pack(anchor="w")

        right = self._reg(tk.Frame(header), bg="header")

        right.pack(side="right", padx=24)

        self._reg(
            tk.Label(
                right,
                text=f"MANAGER  ·  v{VERSION}",
                font=(FONT, 8, "bold"),
            ),
            bg="header",
            fg="muted",
        ).pack(side="left", padx=(0, 14))

        self.theme_button = self._cust(
            RoundButton(
                right,
                "Dark mode",
                self.toggle_theme,
                kind="ghost",
                bg_key="header",
                height=38,
            )
        )

        self.theme_button.pack(side="left", padx=4)

        self._cust(
            RoundButton(
                right,
                "Open Workspace",
                self.open_workspace,
                kind="neutral",
                bg_key="header",
                height=38,
            )
        ).pack(side="left", padx=4)

        self._cust(
            RoundButton(
                right,
                "Recheck",
                self.start_verification,
                kind="neutral",
                bg_key="header",
                height=38,
            )
        ).pack(side="left", padx=(4, 0))

    def _build_footer(self):

        self.footer = self._reg(
            tk.Frame(self, height=36),
            bg="header",
        )

        self.footer.pack(side="bottom", fill="x")
        self.footer.pack_propagate(False)

        self.footer_status = self._reg(
            tk.Label(
                self.footer,
                text="TrexStudio ready",
                font=(FONT, 8),
            ),
            bg="header",
            fg="secondary",
        )

        self.footer_status.pack(side="left", padx=22)

        self.console_toggle = self._reg(
            tk.Label(
                self.footer,
                text="Show Activity",
                cursor="hand2",
                font=(FONT, 8, "bold"),
            ),
            bg="header",
            fg="accent",
        )

        self.console_toggle.pack(side="right", padx=22)

        self.console_toggle.bind(
            "<Button-1>",
            lambda _e: self.toggle_console(),
        )

    def _build_toolbar(self):

        toolbar = self._reg(tk.Frame(self), bg="bg")

        toolbar.pack(fill="x", padx=22, pady=(20, 6))

        self.search_entry = self._cust(
            RoundEntry(
                toolbar,
                self.search_var,
                "Search studios…",
                bg_key="bg",
            )
        )

        self.search_entry.pack(
            side="left",
            fill="x",
            expand=True,
        )

        self.search_var.trace_add(
            "write",
            lambda *_: self.refresh_card_visibility(),
        )

        controls = self._reg(tk.Frame(toolbar), bg="bg")

        controls.pack(side="right", padx=(14, 0))

        self.launch_all_button = self._cust(
            RoundButton(
                controls,
                "Launch All",
                self.launch_all,
                kind="primary",
                bg_key="bg",
                height=42,
                padx=22,
            )
        )

        self.launch_all_button.pack(side="left", padx=3)

        self.launch_selected_button = self._cust(
            RoundButton(
                controls,
                "Launch Selected",
                self.launch_selected,
                kind="neutral",
                bg_key="bg",
                height=42,
                padx=20,
            )
        )

        self.launch_selected_button.pack(side="left", padx=3)

        self._cust(
            RoundButton(
                controls,
                "Select All",
                self.select_all_visible,
                kind="ghost",
                bg_key="bg",
                height=42,
            )
        ).pack(side="left", padx=(10, 3))

        self._cust(
            RoundButton(
                controls,
                "Clear",
                self.clear_selection,
                kind="ghost",
                bg_key="bg",
                height=42,
            )
        ).pack(side="left", padx=3)

    def _build_status_line(self):

        row = self._reg(tk.Frame(self), bg="bg")

        row.pack(fill="x", padx=24, pady=(8, 8))

        self.stats = self._cust(StatsBar(row, bg_key="bg"))

        self.stats.pack(side="left", fill="x", expand=True)

        self.filter_control = self._cust(
            SegControl(
                row,
                (
                    ("all", "All"),
                    ("ready", "Ready"),
                    ("running", "Running"),
                    ("issues", "Issues"),
                ),
                "all",
                self.set_filter,
                bg_key="bg",
            )
        )

        self.filter_control.pack(side="right")

    def _build_studio_area(self):

        outer = self._reg(tk.Frame(self), bg="bg")

        outer.pack(
            fill="both",
            expand=True,
            padx=(14, 8),
            pady=(0, 6),
        )

        self.canvas = self._reg(
            tk.Canvas(
                outer,
                highlightthickness=0,
                bd=0,
                yscrollincrement=40,
            ),
            bg="bg",
        )

        self.scrollbar = self._cust(
            SlimScroll(
                outer,
                self.canvas.yview,
                bg_key="bg",
            )
        )

        self.canvas.configure(
            yscrollcommand=self.scrollbar.set,
        )

        self.canvas.pack(
            side="left",
            fill="both",
            expand=True,
        )

        self.scrollbar.pack(
            side="right",
            fill="y",
            padx=(4, 6),
            pady=6,
        )

        self.card_container = self._reg(
            tk.Frame(self.canvas),
            bg="bg",
        )

        self.canvas_window = self.canvas.create_window(
            (0, 0),
            window=self.card_container,
            anchor="nw",
        )

        self.card_container.bind(
            "<Configure>",
            self._update_scroll_region,
        )

        self.canvas.bind(
            "<Configure>",
            self._resize_card_container,
        )

        # One global wheel binding; the handler checks whether
        # the pointer is over the studio area.

        self.bind_all("<MouseWheel>", self._on_mousewheel)

        self.empty_label = self._reg(
            tk.Label(
                self.card_container,
                text="No studios match this view.",
                font=(FONT, 11),
            ),
            bg="bg",
            fg="muted",
        )

        for engine in self.engines:

            engine.selected = tk.BooleanVar(value=False)

            card = EngineCard(
                self.card_container,
                self,
                engine,
            )

            self.cards[engine.name] = card

            self._custom.append(card)

        for engine in self.engines:
            self.update_engine_card(engine)

        self.refresh_card_visibility()

    def _build_console(self):

        self.console_panel = self._cust(
            RoundPanel(
                self,
                bg_key="bg",
                fill_key="console",
                height=210,
                radius=16,
                inset=14,
            )
        )

        inner = self.console_panel.inner

        head = self._reg(tk.Frame(inner), bg="console")

        head.pack(fill="x")

        self._reg(
            tk.Label(
                head,
                text="ACTIVITY",
                font=(FONT, 8, "bold"),
            ),
            bg="console",
            fg="console_muted",
        ).pack(side="left")

        self._cust(
            RoundButton(
                head,
                "Clear",
                self.clear_console,
                kind="console",
                bg_key="console",
                height=26,
                padx=14,
                size=8,
            )
        ).pack(side="right")

        self.console_text = self._reg(
            tk.Text(
                inner,
                height=7,
                relief="flat",
                bd=0,
                highlightthickness=0,
                font=(MONO_FONT, 9),
                wrap="word",
                state="disabled",
                padx=2,
                pady=4,
            ),
            bg="console",
            fg="console_fg",
            insertbackground="text",
            selectbackground="select",
        )

        self.console_text.pack(
            fill="both",
            expand=True,
            pady=(6, 0),
        )

    # ========================================================
    # STUDIO CARDS
    # ========================================================

    def update_engine_card(
        self,
        engine: Engine,
    ):

        card = self.cards.get(engine.name)

        if card is None:
            return

        status = engine.status
        detail = engine.detail

        if engine.running:

            status = "RUNNING"
            detail = "Studio process is active"
            kind = "run"

        elif engine.syncing:

            status = "SYNCING"
            detail = "Updating environment with uv"
            kind = "info"

        elif engine.checking:

            status = "CHECKING"
            detail = "Verifying Python and Tkinter"
            kind = "info"

        elif engine.status == "READY":

            kind = "ready"

        elif engine.status in ("ERROR", "MISSING", "SLOW"):

            kind = "issue"

        else:

            kind = "neutral"

        launch_enabled = (
            engine.ready
            and not engine.running
            and not engine.syncing
            and not engine.checking
            and not self.closing
        )

        stop_enabled = (
            engine.running
            and not self.closing
        )

        sync_enabled = (
            not engine.running
            and not engine.syncing
            and not engine.checking
            and not self.closing
        )

        card.set_view(
            status,
            kind,
            detail,
            engine.running,
            launch_enabled,
            stop_enabled,
            sync_enabled,
        )

    def update_all_cards(self):

        for engine in self.engines:
            self.update_engine_card(engine)

        self.update_summary()
        self.update_batch_controls()

    # ========================================================
    # CARD FILTERING AND LAYOUT
    # ========================================================

    def set_filter(self, value: str):

        self.filter_var.set(value)

        self.filter_control.set_selected(value)

        self.refresh_card_visibility()

    def refresh_card_visibility(self):

        if not hasattr(self, "empty_label"):
            return

        query = self.search_var.get().strip().lower()
        selected_filter = self.filter_var.get()

        visible = []

        for engine in self.engines:

            matches_search = (
                not query
                or query in engine.name.lower()
                or query in engine.description.lower()
            )

            if selected_filter == "ready":
                matches_filter = engine.ready

            elif selected_filter == "running":
                matches_filter = engine.running

            elif selected_filter == "issues":
                matches_filter = engine.status in (
                    "ERROR",
                    "MISSING",
                    "SLOW",
                )

            else:
                matches_filter = True

            if matches_search and matches_filter:
                visible.append(engine)

        self.visible = visible

        self._layout_cards(force=True)

        self.canvas.yview_moveto(0)

        self._update_scroll_region()
        self.update_batch_controls()

    def _layout_cards(self, force=False):

        width = self.canvas.winfo_width()

        if width <= 1:
            width = 1100

        cols = 1 if width < 800 else (2 if width < 1260 else 3)

        if cols == self._cols and not force:
            return

        self._cols = cols

        # Existing cards are only moved or hidden.
        # They are never destroyed and recreated.

        for engine in self.engines:
            self.cards[engine.name].grid_remove()

        self.empty_label.grid_remove()

        for index, engine in enumerate(self.visible):

            self.cards[engine.name].grid(
                row=index // cols,
                column=index % cols,
                sticky="nsew",
            )

        if not self.visible:

            self.empty_label.grid(
                row=0,
                column=0,
                columnspan=3,
                pady=70,
            )

        for column in range(3):

            self.card_container.grid_columnconfigure(
                column,
                weight=1 if column < cols else 0,
                uniform="studio" if column < cols else "",
            )

    def _update_scroll_region(self, event=None):

        self.canvas.configure(
            scrollregion=self.canvas.bbox("all"),
        )

    def _resize_card_container(self, event):

        self.canvas.itemconfigure(
            self.canvas_window,
            width=event.width,
        )

        self._layout_cards()

    def _on_mousewheel(self, event):

        try:

            px, py = self.winfo_pointerxy()

            x0 = self.canvas.winfo_rootx()
            y0 = self.canvas.winfo_rooty()

            inside = (
                x0 <= px < x0 + self.canvas.winfo_width()
                and y0 <= py < y0 + self.canvas.winfo_height()
            )

        except tk.TclError:
            return

        if inside and event.delta:

            self.canvas.yview_scroll(
                -2 if event.delta > 0 else 2,
                "units",
            )

    # ========================================================
    # SUMMARY AND SELECTION
    # ========================================================

    def update_summary(self):

        if not hasattr(self, "stats"):
            return

        total = len(self.engines)

        ready = sum(
            engine.ready
            for engine in self.engines
        )

        running = sum(
            engine.running
            for engine in self.engines
        )

        issues = sum(
            engine.status in ("ERROR", "MISSING", "SLOW")
            for engine in self.engines
        )

        checking = sum(
            engine.checking
            for engine in self.engines
        )

        syncing = sum(
            engine.syncing
            for engine in self.engines
        )

        items = [
            ("studios", total, None),
            ("ready", ready, "ready_fg"),
            ("running", running, "run_fg"),
            ("issues", issues, "issue_fg"),
        ]

        if checking:
            items.append(("checking", checking, "info_fg"))

        if syncing:
            items.append(("syncing", syncing, "info_fg"))

        self.stats.set(items)

    def update_batch_controls(self):

        if not hasattr(self, "launch_selected_button"):
            return

        selected_ready = [
            engine
            for engine in self.engines
            if (
                engine.selected
                and engine.selected.get()
                and engine.ready
                and not engine.running
                and not engine.syncing
                and not engine.checking
            )
        ]

        available = [
            engine
            for engine in self.engines
            if (
                engine.ready
                and not engine.running
                and not engine.syncing
                and not engine.checking
            )
        ]

        self.launch_selected_button.configure(
            state=(
                "normal"
                if selected_ready and not self.closing
                else "disabled"
            ),
        )

        self.launch_all_button.configure(
            state=(
                "normal"
                if available and not self.closing
                else "disabled"
            ),
        )

    def select_all_visible(self):

        for engine in self.visible:

            if engine.selected is None:
                continue

            if engine.ready and not engine.running:
                engine.selected.set(True)

        self.update_batch_controls()

    def clear_selection(self):

        for engine in self.engines:

            if engine.selected is not None:
                engine.selected.set(False)

        self.update_batch_controls()

    # ========================================================
    # ACTIVITY CONSOLE
    # ========================================================

    def _log(self, message: str):

        timestamp = time.strftime("%H:%M:%S")

        if hasattr(self, "console_text"):

            self.console_text.configure(
                state="normal",
            )

            self.console_text.insert(
                "end",
                f"{timestamp}  ",
                "ts",
            )

            self.console_text.insert(
                "end",
                message + "\n",
            )

            self.console_text.see(
                "end",
            )

            self.console_text.configure(
                state="disabled",
            )

        if hasattr(self, "footer_status"):

            self.footer_status.configure(
                text=message[:110],
            )

    def toggle_console(self):

        if self.console_visible:

            self.console_panel.pack_forget()

            self.console_visible = False

            self.console_toggle.configure(
                text="Show Activity",
            )

        else:

            self.console_panel.pack(
                side="bottom",
                fill="x",
                padx=22,
                pady=(0, 10),
                after=self.footer,
            )

            self.console_visible = True

            self.console_toggle.configure(
                text="Hide Activity",
            )

            self.console_text.see("end")

    def clear_console(self):

        self.console_text.configure(
            state="normal",
        )

        self.console_text.delete(
            "1.0",
            "end",
        )

        self.console_text.configure(
            state="disabled",
        )

    # ========================================================
    # VERIFICATION
    # ========================================================

    def start_verification(self):

        if self.checking or self.closing:
            return

        self.checking = True

        targets = [
            engine
            for engine in self.engines
            if not engine.running and not engine.syncing
        ]

        if not targets:
            self.checking = False
            return

        self._log("Starting studio verification.")

        for engine in targets:

            engine.checking = True

            self.update_engine_card(engine)

            future = self.executor.submit(
                verify_engine,
                engine,
            )

            future.add_done_callback(
                lambda f, name=engine.name:
                self._verification_finished(name, f)
            )

        self.update_summary()

    def _verification_finished(self, name, future):

        try:

            status, detail, duration = future.result()

        except Exception as exc:

            status = "ERROR"
            detail = str(exc)
            duration = 0.0

        self.events.put(
            (
                "verification",
                name,
                status,
                detail,
                duration,
            )
        )

    def _handle_verification(
        self,
        name,
        status,
        detail,
        duration,
    ):

        engine = self.engine_map.get(name)

        if engine is None:
            return

        engine.checking = False
        engine.status = status
        engine.detail = detail
        engine.check_time = duration

        self.update_engine_card(engine)

        self._log(
            f"{name}: {status} — {detail} ({duration:.1f}s)"
        )

        if not any(e.checking for e in self.engines):
            self.checking = False
            self._log("Studio verification completed.")

        self.update_summary()
        self.update_batch_controls()

    # ========================================================
    # PROCESS LAUNCHING
    # ========================================================

    def launch_engine(self, engine: Engine):

        if self.closing:
            return

        if engine.running:
            return

        if engine.syncing or engine.checking:
            return

        if not engine.ready:

            messagebox.showwarning(
                "Studio not ready",
                (
                    f"{engine.name} has not passed verification.\n\n"
                    "Run Recheck first."
                ),
                parent=self,
            )

            return

        environment = os.environ.copy()

        existing_pythonpath = environment.get(
            "PYTHONPATH",
            "",
        )

        environment["PYTHONPATH"] = (
            str(WORKSPACE)
            + (
                os.pathsep + existing_pythonpath
                if existing_pythonpath
                else ""
            )
        )

        environment["PYTHONUNBUFFERED"] = "1"

        flags = 0

        if os.name == "nt":

            flags |= getattr(
                subprocess,
                "CREATE_NO_WINDOW",
                0,
            )

            flags |= getattr(
                subprocess,
                "CREATE_NEW_PROCESS_GROUP",
                0,
            )

        try:

            process = subprocess.Popen(
                [
                    str(engine.python),
                    str(engine.script),
                ],
                cwd=str(engine.folder),
                env=environment,
                stdin=subprocess.DEVNULL,
                stdout=subprocess.PIPE,
                stderr=subprocess.STDOUT,
                text=True,
                encoding="utf-8",
                errors="replace",
                bufsize=1,
                shell=False,
                creationflags=flags,
            )

        except OSError as exc:

            engine.status = "ERROR"
            engine.detail = f"Launch failed: {exc}"

            self.update_engine_card(engine)

            self._log(
                f"{engine.name}: launch failed — {exc}"
            )

            return

        engine.process = process

        self._log(
            f"Launching {engine.name} (PID {process.pid})."
        )

        self.update_engine_card(engine)
        self.update_summary()

        threading.Thread(
            target=self._read_process_output,
            args=(engine.name, process),
            daemon=True,
            name=f"TrexOutput-{engine.name}",
        ).start()

    def _read_process_output(
        self,
        name: str,
        process: subprocess.Popen,
    ):

        try:

            if process.stdout is not None:

                for line in process.stdout:

                    self.events.put(
                        (
                            "log",
                            f"[{name}] {line.rstrip()}",
                        )
                    )

        except Exception as exc:

            self.events.put(
                (
                    "log",
                    f"[{name}] Output reader error: {exc}",
                )
            )

        finally:

            try:
                code = process.wait()
            except Exception:
                code = -1

            self.events.put(
                (
                    "process_exit",
                    name,
                    process,
                    code,
                )
            )

    def launch_all(self):

        targets = [
            engine
            for engine in self.engines
            if (
                engine.ready
                and not engine.running
                and not engine.syncing
                and not engine.checking
            )
        ]

        self._start_batch(targets)

    def launch_selected(self):

        targets = [
            engine
            for engine in self.engines
            if (
                engine.selected
                and engine.selected.get()
                and engine.ready
                and not engine.running
                and not engine.syncing
                and not engine.checking
            )
        ]

        self._start_batch(targets)

    def _start_batch(self, targets):

        if self.batch_active or self.closing:
            return

        if not targets:
            self._log("No eligible studios to launch.")
            return

        self.batch_queue = list(targets)
        self.batch_active = True

        self._log(
            f"Batch launch started: {len(targets)} studio(s)."
        )

        self._launch_next_batch_item()

    def _launch_next_batch_item(self):

        if self.closing:
            self.batch_queue.clear()
            self.batch_active = False
            return

        if not self.batch_queue:

            self.batch_active = False

            self._log("Batch launch sequence completed.")

            self.update_batch_controls()
            return

        engine = self.batch_queue.pop(0)

        if (
            engine.ready
            and not engine.running
            and not engine.syncing
            and not engine.checking
        ):

            self.launch_engine(engine)

        self.after(
            BATCH_LAUNCH_DELAY,
            self._launch_next_batch_item,
        )

    # ========================================================
    # PROCESS STOPPING AND MONITORING
    # ========================================================

    def stop_engine(self, engine: Engine):

        if not engine.running:
            return

        process = engine.process

        if process is None:
            return

        self._log(
            f"Stopping {engine.name}..."
        )

        try:
            process.terminate()

        except OSError as exc:

            self._log(
                f"{engine.name}: stop request failed — {exc}"
            )

            return

        self.update_engine_card(engine)

        threading.Thread(
            target=self._wait_for_process,
            args=(engine.name, process),
            daemon=True,
            name=f"TrexStop-{engine.name}",
        ).start()

    def _wait_for_process(self, name, process):

        try:

            process.wait(timeout=5)

        except subprocess.TimeoutExpired:

            self.events.put(
                (
                    "log",
                    f"[{name}] Process did not stop; terminating it.",
                )
            )

            try:
                process.kill()
                process.wait(timeout=3)

            except Exception as exc:

                self.events.put(
                    (
                        "log",
                        f"[{name}] Forced termination failed: {exc}",
                    )
                )

        except Exception as exc:

            self.events.put(
                (
                    "log",
                    f"[{name}] Stop monitor error: {exc}",
                )
            )

    def poll_processes(self):

        if self.closing:
            return

        changed = False

        for engine in self.engines:

            running = engine.running
            previous = self.previous_running.get(
                engine.name,
                False,
            )

            if running != previous:

                self.previous_running[engine.name] = running

                self.update_engine_card(engine)
                changed = True

        if changed:
            self.update_summary()
            self.update_batch_controls()

        self.after(
            PROCESS_POLL_INTERVAL,
            self.poll_processes,
        )

    def _handle_process_exit(
        self,
        name,
        process,
        return_code,
    ):

        engine = self.engine_map.get(name)

        if engine is None:
            return

        # Ignore stale events from an older process instance.

        if engine.process is not process:
            return

        engine.process = None

        self.previous_running[name] = False

        self._log(
            f"{name} exited with code {return_code}."
        )

        self.update_engine_card(engine)
        self.update_summary()
        self.update_batch_controls()

    # ========================================================
    # UV SYNC
    # ========================================================

    def find_uv(self) -> Path | None:

        local_uv = (
            WORKSPACE
            / ".trex-tools"
            / (
                "uv.exe"
                if os.name == "nt"
                else "uv"
            )
        )

        if local_uv.is_file():
            return local_uv

        system_uv = shutil.which("uv")

        if system_uv:
            return Path(system_uv)

        return None

    def sync_engine(self, engine: Engine):

        if self.closing:
            return

        if engine.running or engine.syncing or engine.checking:
            return

        uv = self.find_uv()

        if uv is None:

            messagebox.showerror(
                "UV not found",
                (
                    "TrexStudio could not find UV.\n\n"
                    "Expected it in .trex-tools or on PATH."
                ),
                parent=self,
            )

            return

        engine.syncing = True

        self.update_engine_card(engine)
        self.update_summary()

        self._log(
            f"Starting uv sync for {engine.name}."
        )

        threading.Thread(
            target=self._run_sync,
            args=(engine.name, uv),
            daemon=True,
            name=f"TrexSync-{engine.name}",
        ).start()

    def _run_sync(self, name, uv):

        engine = self.engine_map[name]

        command = [
            str(uv),
            "sync",
            "--locked",
            "--python",
            "3.11",
        ]

        flags = (
            getattr(subprocess, "CREATE_NO_WINDOW", 0)
            if os.name == "nt"
            else 0
        )

        try:

            completed = subprocess.run(
                command,
                cwd=str(engine.folder),
                capture_output=True,
                text=True,
                encoding="utf-8",
                errors="replace",
                check=False,
                creationflags=flags,
            )

            output = (
                completed.stdout
                + "\n"
                + completed.stderr
            ).strip()

            self.events.put(
                (
                    "sync_done",
                    name,
                    completed.returncode,
                    output,
                )
            )

        except Exception as exc:

            self.events.put(
                (
                    "sync_done",
                    name,
                    -1,
                    str(exc),
                )
            )

    def _handle_sync_done(
        self,
        name,
        return_code,
        output,
    ):

        engine = self.engine_map.get(name)

        if engine is None:
            return

        engine.syncing = False

        if output:

            for line in output.splitlines()[-12:]:

                self._log(
                    f"[{name}] {line}"
                )

        if return_code == 0:

            self._log(
                f"{name}: uv sync completed successfully."
            )

        else:

            engine.status = "ERROR"
            engine.detail = (
                f"uv sync failed with exit code {return_code}"
            )

            self._log(
                f"{name}: uv sync failed (exit code {return_code})."
            )

        self.update_engine_card(engine)
        self.update_summary()

        # Recheck after sync so the card reflects the
        # environment that was actually updated.

        if not any(e.syncing for e in self.engines):
            self.start_verification()

    # ========================================================
    # EVENT QUEUE
    # ========================================================

    def process_events(self):

        if self.closing:
            return

        processed = 0

        while processed < 150:

            try:
                event = self.events.get_nowait()

            except queue.Empty:
                break

            processed += 1

            event_type = event[0]

            if event_type == "verification":

                self._handle_verification(
                    *event[1:]
                )

            elif event_type == "log":

                self._log(
                    event[1]
                )

            elif event_type == "process_exit":

                self._handle_process_exit(
                    *event[1:]
                )

            elif event_type == "sync_done":

                self._handle_sync_done(
                    *event[1:]
                )

        self.after(
            QUEUE_POLL_INTERVAL,
            self.process_events,
        )

    # ========================================================
    # WORKSPACE AND RELOAD
    # ========================================================

    def open_workspace(self):

        try:

            if os.name == "nt":

                os.startfile(str(WORKSPACE))

            elif sys.platform == "darwin":

                subprocess.Popen(
                    ["open", str(WORKSPACE)]
                )

            else:

                subprocess.Popen(
                    ["xdg-open", str(WORKSPACE)]
                )

        except Exception as exc:

            messagebox.showerror(
                "Workspace error",
                str(exc),
                parent=self,
            )

    def reload_engines(self):

        if self.checking:
            return

        if any(engine.syncing for engine in self.engines):
            return

        previous = self.engine_map

        self.engines = discover_engines(
            previous=previous,
        )

        self.engine_map = {
            engine.name: engine
            for engine in self.engines
        }

        # The card widgets and Engine objects remain alive.
        # Only the verification is repeated.

        self._log("Studio registry reloaded.")

        self.start_verification()

    # ========================================================
    # SHUTDOWN
    # ========================================================

    def close_application(self):

        if self.closing:
            return

        running = [
            engine
            for engine in self.engines
            if engine.running
        ]

        if running:

            choice = messagebox.askyesnocancel(
                "Studios are running",
                (
                    f"{len(running)} studio(s) are still running.\n\n"
                    "Yes  — Close TrexStudio and leave them running.\n"
                    "No   — Close TrexStudio and stop them.\n"
                    "Cancel — Return to TrexStudio."
                ),
                parent=self,
            )

            if choice is None:
                return

            if choice is False:

                for engine in running:

                    try:

                        if engine.process:
                            engine.process.terminate()

                    except OSError:
                        pass

        self.closing = True

        self._log("TrexStudio shutting down.")

        self.launch_all_button.configure(
            state="disabled",
        )

        self.launch_selected_button.configure(
            state="disabled",
        )

        self.executor.shutdown(
            wait=False,
            cancel_futures=True,
        )

        self.destroy()


# ============================================================
# APPLICATION ENTRY POINT
# ============================================================

if __name__ == "__main__":

    app = TrexStudio()
    app.mainloop()