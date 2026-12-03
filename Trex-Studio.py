from __future__ import annotations

import ast
import sys 
import os
import queue
import shutil
import subprocess
import threading
import time
import tkinter as tk

from concurrent.futures import ThreadPoolExecutor
from dataclasses import dataclass, field
from pathlib import Path
from tkinter import messagebox, ttk


# ============================================================
# TREXSTUDIO CONFIGURATION
# ============================================================

APP_NAME = "TrexStudio"
VERSION = "0.3.0"

WORKSPACE = Path(__file__).resolve().parent

MAX_CHECK_WORKERS = 5
CHECK_TIMEOUT = 10

QUEUE_POLL_INTERVAL = 120
PROCESS_POLL_INTERVAL = 1200
BATCH_LAUNCH_DELAY = 450

FONT = "Segoe UI"
MONO_FONT = "Consolas"

COLORS = {
    "root": "#0B1120",
    "header": "#111827",
    "surface": "#151F30",
    "card": "#172337",
    "card_hover": "#1D2B40",
    "input": "#0F172A",
    "border": "#29384D",

    "text": "#F1F5F9",
    "secondary": "#94A3B8",
    "muted": "#64748B",

    "accent": "#38BDF8",
    "accent_hover": "#0EA5E9",

    "green": "#34D399",
    "green_bg": "#123D35",

    "blue": "#60A5FA",
    "blue_bg": "#172F50",

    "red": "#F87171",
    "red_bg": "#48252D",

    "yellow": "#FBBF24",
    "yellow_bg": "#49391D",

    "console": "#080E19",
}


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
# MAIN APPLICATION
# ============================================================

class TrexStudio(tk.Tk):

    def __init__(self):

        super().__init__()

        self.title(
            f"{APP_NAME} | TTS Control Center"
        )

        self.geometry("1180x790")
        self.minsize(900, 620)

        self.configure(
            bg=COLORS["root"],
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

        self._configure_styles()
        self._build_interface()

        self._log("TrexStudio initialized.")
        self._log(f"Workspace: {WORKSPACE}")
        self._log(f"Registered studios: {len(self.engines)}")

        self.after(250, self.start_verification)
        self.after(QUEUE_POLL_INTERVAL, self.process_events)
        self.after(PROCESS_POLL_INTERVAL, self.poll_processes)

    # ========================================================
    # THEME
    # ========================================================

    def _configure_styles(self):

        style = ttk.Style(self)

        style.theme_use("clam")

        style.configure(
            ".",
            font=(FONT, 9),
        )

        style.configure(
            "TFrame",
            background=COLORS["root"],
        )

        style.configure(
            "Card.TFrame",
            background=COLORS["card"],
        )

        style.configure(
            "Header.TFrame",
            background=COLORS["header"],
        )

        style.configure(
            "TLabel",
            background=COLORS["root"],
            foreground=COLORS["text"],
        )

        style.configure(
            "Card.TLabel",
            background=COLORS["card"],
            foreground=COLORS["text"],
        )

        style.configure(
            "Muted.Card.TLabel",
            background=COLORS["card"],
            foreground=COLORS["secondary"],
        )

        style.configure(
            "Header.TLabel",
            background=COLORS["header"],
            foreground=COLORS["text"],
        )

        style.configure(
            "Title.Header.TLabel",
            background=COLORS["header"],
            foreground=COLORS["text"],
            font=(FONT, 19, "bold"),
        )

        style.configure(
            "Subtitle.Header.TLabel",
            background=COLORS["header"],
            foreground=COLORS["secondary"],
            font=(FONT, 9),
        )

        style.configure(
            "TButton",
            padding=(11, 7),
            background="#26364D",
            foreground=COLORS["text"],
            borderwidth=0,
            focusthickness=0,
        )

        style.map(
            "TButton",
            background=[
                ("disabled", "#1A2638"),
                ("active", "#344B68"),
            ],
            foreground=[
                ("disabled", COLORS["muted"]),
            ],
        )

        style.configure(
            "Accent.TButton",
            background="#075985",
            foreground="#FFFFFF",
            font=(FONT, 9, "bold"),
        )

        style.map(
            "Accent.TButton",
            background=[
                ("active", "#0369A1"),
                ("disabled", "#1E3A50"),
            ],
        )

        style.configure(
            "Danger.TButton",
            background="#542A35",
            foreground="#FCA5A5",
        )

        style.map(
            "Danger.TButton",
            background=[
                ("active", "#713544"),
            ],
        )

        style.configure(
            "Small.TButton",
            padding=(8, 4),
            font=(FONT, 8),
        )

        style.configure(
            "TEntry",
            fieldbackground=COLORS["input"],
            foreground=COLORS["text"],
            insertcolor=COLORS["text"],
            bordercolor=COLORS["border"],
            padding=7,
        )

        style.configure(
            "TCheckbutton",
            background=COLORS["card"],
            foreground=COLORS["secondary"],
        )

        style.map(
            "TCheckbutton",
            background=[
                ("active", COLORS["card"]),
            ],
            foreground=[
                ("active", COLORS["text"]),
            ],
        )

        style.configure(
            "TCombobox",
            fieldbackground=COLORS["input"],
            background=COLORS["input"],
            foreground=COLORS["text"],
            arrowcolor=COLORS["secondary"],
        )

        style.map(
            "TCombobox",
            fieldbackground=[
                ("readonly", COLORS["input"]),
            ],
            foreground=[
                ("readonly", COLORS["text"]),
            ],
        )

    # ========================================================
    # INTERFACE CONSTRUCTION
    # ========================================================

    def _build_interface(self):

        self._build_header()
        self._build_toolbar()
        self._build_status_line()
        self._build_studio_area()
        self._build_console()

    def _build_header(self):

        header = tk.Frame(
            self,
            bg=COLORS["header"],
            height=78,
        )

        header.pack(
            fill="x",
        )

        header.pack_propagate(False)

        left = tk.Frame(
            header,
            bg=COLORS["header"],
        )

        left.pack(
            side="left",
            padx=23,
            pady=12,
        )

        ttk.Label(
            left,
            text="TREXSTUDIO",
            style="Title.Header.TLabel",
        ).pack(anchor="w")

        ttk.Label(
            left,
            text="Your TTS fleet. One control center.",
            style="Subtitle.Header.TLabel",
        ).pack(anchor="w")

        right = tk.Frame(
            header,
            bg=COLORS["header"],
        )

        right.pack(
            side="right",
            padx=20,
            pady=19,
        )

        ttk.Label(
            right,
            text=f"MANAGER  ·  v{VERSION}",
            style="Subtitle.Header.TLabel",
        ).pack(
            side="left",
            padx=(0, 12),
        )

        ttk.Button(
            right,
            text="Open Workspace",
            command=self.open_workspace,
        ).pack(
            side="left",
            padx=4,
        )

        ttk.Button(
            right,
            text="Recheck",
            command=self.start_verification,
        ).pack(
            side="left",
            padx=4,
        )

    def _build_toolbar(self):

        toolbar = tk.Frame(
            self,
            bg=COLORS["root"],
        )

        toolbar.pack(
            fill="x",
            padx=22,
            pady=(16, 8),
        )

        # Search

        search_frame = tk.Frame(
            toolbar,
            bg=COLORS["root"],
        )

        search_frame.pack(
            side="left",
            fill="x",
            expand=True,
        )

        ttk.Label(
            search_frame,
            text="SEARCH",
            foreground=COLORS["muted"],
        ).pack(
            side="left",
            padx=(0, 9),
        )

        self.search_entry = ttk.Entry(
            search_frame,
            textvariable=self.search_var,
            width=25,
        )

        self.search_entry.pack(
            side="left",
            fill="x",
            expand=True,
            ipady=2,
        )

        self.search_var.trace_add(
            "write",
            lambda *_: self.refresh_card_visibility(),
        )

        # Batch controls

        controls = tk.Frame(
            toolbar,
            bg=COLORS["root"],
        )

        controls.pack(
            side="right",
            padx=(12, 0),
        )

        self.launch_all_button = ttk.Button(
            controls,
            text="Launch All",
            style="Accent.TButton",
            command=self.launch_all,
        )

        self.launch_all_button.pack(
            side="left",
            padx=3,
        )

        self.launch_selected_button = ttk.Button(
            controls,
            text="Launch Selected",
            command=self.launch_selected,
        )

        self.launch_selected_button.pack(
            side="left",
            padx=3,
        )

        ttk.Button(
            controls,
            text="Select All",
            style="Small.TButton",
            command=self.select_all_visible,
        ).pack(
            side="left",
            padx=(8, 3),
        )

        ttk.Button(
            controls,
            text="Clear",
            style="Small.TButton",
            command=self.clear_selection,
        ).pack(
            side="left",
            padx=3,
        )

    def _build_status_line(self):

        row = tk.Frame(
            self,
            bg=COLORS["root"],
        )

        row.pack(
            fill="x",
            padx=23,
            pady=(4, 10),
        )

        self.summary_label = tk.Label(
            row,
            text="Preparing studios...",
            bg=COLORS["root"],
            fg=COLORS["secondary"],
            font=(FONT, 9),
        )

        self.summary_label.pack(
            side="left",
        )

        self.filter_buttons = {}

        filter_frame = tk.Frame(
            row,
            bg=COLORS["root"],
        )

        filter_frame.pack(
            side="right",
        )

        for key, label in (
            ("all", "All"),
            ("ready", "Ready"),
            ("running", "Running"),
            ("issues", "Issues"),
        ):

            button = tk.Button(
                filter_frame,
                text=label,
                command=lambda value=key: self.set_filter(value),
                bg=COLORS["root"],
                fg=COLORS["secondary"],
                activebackground=COLORS["surface"],
                activeforeground=COLORS["text"],
                relief="flat",
                bd=0,
                padx=9,
                pady=3,
                cursor="hand2",
                font=(FONT, 9),
            )

            button.pack(
                side="left",
                padx=2,
            )

            self.filter_buttons[key] = button

        self._update_filter_buttons()

    def _build_studio_area(self):

        outer = tk.Frame(
            self,
            bg=COLORS["root"],
        )

        outer.pack(
            fill="both",
            expand=True,
            padx=22,
            pady=(0, 10),
        )

        self.canvas = tk.Canvas(
            outer,
            bg=COLORS["root"],
            highlightthickness=0,
            bd=0,
        )

        self.scrollbar = ttk.Scrollbar(
            outer,
            orient="vertical",
            command=self.canvas.yview,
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
        )

        self.card_container = tk.Frame(
            self.canvas,
            bg=COLORS["root"],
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

        # Only scroll while the pointer is over the studio area.

        self.canvas.bind(
            "<Enter>",
            self._bind_mousewheel,
        )

        self.canvas.bind(
            "<Leave>",
            self._unbind_mousewheel,
        )

        # Build all cards once.

        for index, engine in enumerate(self.engines):

            engine.selected = tk.BooleanVar(
                value=False,
            )

            self._create_engine_card(
                engine,
                index,
            )

        self.refresh_card_visibility()

    def _build_console(self):

        self.console_frame = tk.Frame(
            self,
            bg=COLORS["console"],
        )

        console_header = tk.Frame(
            self.console_frame,
            bg=COLORS["header"],
        )

        console_header.pack(
            fill="x",
        )

        tk.Label(
            console_header,
            text="ACTIVITY",
            bg=COLORS["header"],
            fg=COLORS["secondary"],
            font=(FONT, 8, "bold"),
        ).pack(
            side="left",
            padx=12,
            pady=7,
        )

        ttk.Button(
            console_header,
            text="Clear",
            style="Small.TButton",
            command=self.clear_console,
        ).pack(
            side="right",
            padx=8,
            pady=3,
        )

        self.console_text = tk.Text(
            self.console_frame,
            height=7,
            bg=COLORS["console"],
            fg="#B8C7D9",
            insertbackground=COLORS["text"],
            selectbackground="#264766",
            relief="flat",
            bd=0,
            font=(MONO_FONT, 8),
            wrap="word",
            state="disabled",
        )

        self.console_text.pack(
            fill="both",
            expand=True,
            padx=10,
            pady=7,
        )

        # Hidden by default. The studio cards get the space.

        footer = tk.Frame(
            self,
            bg=COLORS["header"],
            height=30,
        )

        footer.pack(
            side="bottom",
            fill="x",
        )

        footer.pack_propagate(False)

        self.footer_status = tk.Label(
            footer,
            text="TrexStudio ready",
            bg=COLORS["header"],
            fg=COLORS["secondary"],
            font=(FONT, 8),
        )

        self.footer_status.pack(
            side="left",
            padx=12,
            pady=6,
        )

        self.console_toggle = tk.Button(
            footer,
            text="Show Activity",
            command=self.toggle_console,
            bg=COLORS["header"],
            fg=COLORS["accent"],
            activebackground=COLORS["header"],
            activeforeground=COLORS["text"],
            relief="flat",
            bd=0,
            cursor="hand2",
            font=(FONT, 8),
        )

        self.console_toggle.pack(
            side="right",
            padx=12,
        )

    # ========================================================
    # STUDIO CARDS
    # ========================================================

    def _create_engine_card(
        self,
        engine: Engine,
        index: int,
    ):

        card = tk.Frame(
            self.card_container,
            bg=COLORS["card"],
            highlightbackground=COLORS["border"],
            highlightthickness=1,
            bd=0,
        )

        card.grid(
            row=index // 2,
            column=index % 2,
            sticky="nsew",
            padx=6,
            pady=6,
        )

        self.card_container.grid_columnconfigure(
            0,
            weight=1,
            uniform="studio",
        )

        self.card_container.grid_columnconfigure(
            1,
            weight=1,
            uniform="studio",
        )

        # Card heading

        heading = tk.Frame(
            card,
            bg=COLORS["card"],
        )

        heading.pack(
            fill="x",
            padx=13,
            pady=(11, 3),
        )

        selected = ttk.Checkbutton(
            heading,
            variable=engine.selected,
            command=self.update_batch_controls,
        )

        selected.pack(
            side="left",
            padx=(0, 7),
        )

        name_label = tk.Label(
            heading,
            text=engine.name,
            bg=COLORS["card"],
            fg=COLORS["text"],
            font=(FONT, 12, "bold"),
        )

        name_label.pack(
            side="left",
        )

        status_label = tk.Label(
            heading,
            text="NOT CHECKED",
            bg=COLORS["surface"],
            fg=COLORS["secondary"],
            font=(FONT, 8, "bold"),
            padx=8,
            pady=3,
        )

        status_label.pack(
            side="right",
        )

        description = tk.Label(
            card,
            text=engine.description,
            bg=COLORS["card"],
            fg=COLORS["secondary"],
            font=(FONT, 8),
            anchor="w",
        )

        description.pack(
            fill="x",
            padx=14,
            pady=(0, 9),
        )

        separator = tk.Frame(
            card,
            bg=COLORS["border"],
            height=1,
        )

        separator.pack(
            fill="x",
            padx=13,
        )

        # Compact detail line

        detail = tk.Label(
            card,
            text="Waiting for verification",
            bg=COLORS["card"],
            fg=COLORS["muted"],
            font=(MONO_FONT, 8),
            anchor="w",
            justify="left",
            wraplength=420,
        )

        detail.pack(
            fill="x",
            padx=14,
            pady=(8, 9),
        )

        # Actions

        actions = tk.Frame(
            card,
            bg=COLORS["card"],
        )

        actions.pack(
            fill="x",
            padx=11,
            pady=(0, 11),
        )

        launch_button = ttk.Button(
            actions,
            text="Launch",
            style="Accent.TButton",
            command=lambda e=engine: self.launch_engine(e),
        )

        launch_button.pack(
            side="left",
            padx=2,
        )

        stop_button = ttk.Button(
            actions,
            text="Stop",
            style="Danger.TButton",
            command=lambda e=engine: self.stop_engine(e),
        )

        stop_button.pack(
            side="left",
            padx=2,
        )

        sync_button = ttk.Button(
            actions,
            text="uv Sync",
            style="Small.TButton",
            command=lambda e=engine: self.sync_engine(e),
        )

        sync_button.pack(
            side="right",
            padx=2,
        )

        self.cards[engine.name] = {
            "frame": card,
            "status": status_label,
            "detail": detail,
            "launch": launch_button,
            "stop": stop_button,
            "sync": sync_button,
        }

        self.update_engine_card(engine)

    def update_engine_card(
        self,
        engine: Engine,
    ):

        widgets = self.cards.get(engine.name)

        if not widgets:
            return

        status = engine.status
        detail = engine.detail

        if engine.running:

            status = "RUNNING"
            detail = "Studio process is active"

            status_bg = COLORS["green_bg"]
            status_fg = COLORS["green"]

        elif engine.syncing:

            status = "SYNCING"
            detail = "Updating environment with uv"

            status_bg = COLORS["blue_bg"]
            status_fg = COLORS["blue"]

        elif engine.checking:

            status = "CHECKING"
            detail = "Verifying Python and Tkinter"

            status_bg = COLORS["blue_bg"]
            status_fg = COLORS["blue"]

        elif engine.status == "READY":

            status_bg = COLORS["green_bg"]
            status_fg = COLORS["green"]

        elif engine.status in ("ERROR", "MISSING", "SLOW"):

            status_bg = COLORS["red_bg"]
            status_fg = COLORS["red"]

        else:

            status_bg = COLORS["surface"]
            status_fg = COLORS["secondary"]

        widgets["status"].configure(
            text=status,
            bg=status_bg,
            fg=status_fg,
        )

        widgets["detail"].configure(
            text=detail,
        )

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

        widgets["launch"].configure(
            state="normal" if launch_enabled else "disabled",
        )

        widgets["stop"].configure(
            state="normal" if stop_enabled else "disabled",
        )

        widgets["sync"].configure(
            state="normal" if sync_enabled else "disabled",
        )

    def update_all_cards(self):

        for engine in self.engines:
            self.update_engine_card(engine)

        self.update_summary()
        self.update_batch_controls()

    # ========================================================
    # CARD FILTERING
    # ========================================================

    def set_filter(self, value: str):

        self.filter_var.set(value)

        self._update_filter_buttons()
        self.refresh_card_visibility()

    def _update_filter_buttons(self):

        selected = self.filter_var.get()

        for key, button in self.filter_buttons.items():

            if key == selected:

                button.configure(
                    bg=COLORS["surface"],
                    fg=COLORS["accent"],
                )

            else:

                button.configure(
                    bg=COLORS["root"],
                    fg=COLORS["secondary"],
                )

    def refresh_card_visibility(self):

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

        # Existing cards are only moved or hidden.
        # They are never destroyed and recreated.

        for engine in self.engines:

            self.cards[engine.name]["frame"].grid_remove()

        for index, engine in enumerate(visible):

            self.cards[engine.name]["frame"].grid(
                row=index // 2,
                column=index % 2,
                sticky="nsew",
                padx=6,
                pady=6,
            )

        self.card_container.grid_columnconfigure(
            0,
            weight=1,
            uniform="studio",
        )

        self.card_container.grid_columnconfigure(
            1,
            weight=1,
            uniform="studio",
        )

        self.canvas.yview_moveto(0)

        self._update_scroll_region()
        self.update_batch_controls()

    def _update_scroll_region(self, event=None):

        self.canvas.configure(
            scrollregion=self.canvas.bbox("all"),
        )

    def _resize_card_container(self, event):

        self.canvas.itemconfigure(
            self.canvas_window,
            width=event.width,
        )

    def _bind_mousewheel(self, event=None):

        self.canvas.bind_all(
            "<MouseWheel>",
            self._on_mousewheel,
        )

    def _unbind_mousewheel(self, event=None):

        self.canvas.unbind_all(
            "<MouseWheel>",
        )

    def _on_mousewheel(self, event):

        if event.delta:
            self.canvas.yview_scroll(
                int(-event.delta / 120),
                "units",
            )

    # ========================================================
    # SUMMARY AND SELECTION
    # ========================================================

    def update_summary(self):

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

        self.summary_label.configure(
            text=(
                f"{total} studios     "
                f"{ready} ready     "
                f"{running} running     "
                f"{issues} issues"
                + (
                    f"     {checking} checking"
                    if checking else ""
                )
                + (
                    f"     {syncing} syncing"
                    if syncing else ""
                )
            ),
        )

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

        for engine in self.engines:

            if engine.selected is None:
                continue

            card = self.cards[engine.name]["frame"]

            if card.winfo_ismapped():

                if engine.ready and not engine.running:
                    engine.selected.set(True)

        self.update_batch_controls()

    def clear_selection(self):

        for engine in self.engines:

            if engine.selected is not None:
                engine.selected.set(False)

        self.update_batch_controls()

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
    # ACTIVITY CONSOLE
    # ========================================================

    def _log(self, message: str):

        timestamp = time.strftime("%H:%M:%S")

        line = f"[{timestamp}] {message}"

        if hasattr(self, "console_text"):

            self.console_text.configure(
                state="normal",
            )

            self.console_text.insert(
                "end",
                line + "\n",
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

            self.console_frame.pack_forget()

            self.console_visible = False

            self.console_toggle.configure(
                text="Show Activity",
            )

        else:

            self.console_frame.pack(
                side="bottom",
                fill="x",
                padx=22,
                pady=(0, 7),
                before=self.footer_status.master,
            )

            self.console_visible = True

            self.console_toggle.configure(
                text="Hide Activity",
            )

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