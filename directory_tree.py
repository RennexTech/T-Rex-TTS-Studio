import tkinter as tk
from tkinter import filedialog, messagebox, scrolledtext
from pathlib import Path
import threading

EXCLUDED_DIRS = {
    ".venv", "__pycache__", ".git", ".pytest_cache", ".mypy_cache",
    ".ruff_cache", ".tox", ".idea", ".vscode", "node_modules",
    "site-packages", "dist", "build", ".cache", "cache", "caches",
    "logs", "temp", "tmp",
}

EXCLUDED_EXTENSIONS = {
    ".onnx", ".onnx_data", ".pt", ".pth", ".bin", ".safetensors",
    ".ckpt", ".pb", ".tflite", ".wav", ".mp3", ".flac", ".ogg",
    ".m4a", ".aac", ".pyc", ".pyo", ".log",
}

EXCLUDED_FILES = {
    "Thumbs.db", "desktop.ini", ".DS_Store",
}

MAX_DEPTH = 8


def should_skip(path: Path) -> bool:
    if path.name in EXCLUDED_DIRS:
        return True
    if path.name in EXCLUDED_FILES:
        return True
    if path.is_file() and path.suffix.lower() in EXCLUDED_EXTENSIONS:
        return True
    return False


def generate_tree(root: Path) -> str:
    lines = [f"PROJECT TREE: {root}\n"]
    file_count = 0
    dir_count = 0

    def walk(folder: Path, prefix="", depth=0):
        nonlocal file_count, dir_count

        if depth >= MAX_DEPTH:
            lines.append(prefix + "└── ... (depth limit)")
            return

        try:
            entries = sorted(
                (item for item in folder.iterdir() if not should_skip(item)),
                key=lambda p: (p.is_file(), p.name.lower()),
            )
        except PermissionError:
            lines.append(prefix + "└── [Permission denied]")
            return

        for index, item in enumerate(entries):
            last = index == len(entries) - 1
            connector = "└── " if last else "├── "
            next_prefix = prefix + ("    " if last else "│   ")

            if item.is_dir():
                dir_count += 1
                lines.append(prefix + connector + item.name + "/")
                walk(item, next_prefix, depth + 1)
            else:
                file_count += 1
                try:
                    size = item.stat().st_size
                    lines.append(prefix + connector + f"{item.name}  ({size:,} bytes)")
                except OSError:
                    lines.append(prefix + connector + item.name)

    lines.append(root.name + "/")
    walk(root)

    lines.append("\n" + "=" * 65)
    lines.append(f"Directories: {dir_count}")
    lines.append(f"Files:       {file_count}")
    lines.append("=" * 65)
    return "\n".join(lines)


def run_tree_generation():
    folder = folder_var.get().strip()
    if not folder or not Path(folder).is_dir():
        messagebox.showerror("Error", "Please pick a valid folder first.")
        return

    output_box.delete("1.0", tk.END)
    output_box.insert(tk.END, "Scanning folder, please wait...\n")
    root.update_idletasks()

    def worker():
        try:
            result = generate_tree(Path(folder))
            root.after(0, lambda: display_result(result))
        except Exception as e:
            root.after(0, lambda: messagebox.showerror("Error", f"Failed to scan folder:\n{e}"))

    threading.Thread(target=worker, daemon=True).start()


def display_result(text: str):
    output_box.delete("1.0", tk.END)
    output_box.insert(tk.END, text)


def pick_folder():
    folder = filedialog.askdirectory(title="Select folder to map")
    if folder:
        folder_var.set(folder)


def copy_to_clipboard():
    text = output_box.get("1.0", tk.END).strip()
    if text:
        root.clipboard_clear()
        root.clipboard_append(text)
        messagebox.showinfo("Copied", "Tree copied to clipboard!")
    else:
        messagebox.showwarning("Empty", "Nothing to copy yet.")


def save_to_file():
    text = output_box.get("1.0", tk.END).strip()
    if not text:
        messagebox.showwarning("Empty", "Nothing to save yet.")
        return
    path = filedialog.asksaveasfilename(
        defaultextension=".txt",
        filetypes=[("Text files", "*.txt"), ("All files", "*.*")],
        initialfile="project_tree.txt",
    )
    if path:
        with open(path, "w", encoding="utf-8") as f:
            f.write(text)
        messagebox.showinfo("Saved", f"Saved to:\n{path}")


# --- GUI Setup ---
root = tk.Tk()
root.title("Folder Tree Generator (for AI)")
root.geometry("800x600")

# Top Frame: Folder selection
top_frame = tk.Frame(root)
top_frame.pack(fill="x", padx=10, pady=10)

tk.Label(top_frame, text="Folder:").pack(side="left")
folder_var = tk.StringVar()
tk.Entry(top_frame, textvariable=folder_var).pack(side="left", fill="x", expand=True, padx=5)
tk.Button(top_frame, text="Browse...", command=pick_folder).pack(side="left", padx=2)
tk.Button(top_frame, text="Generate Tree", command=run_tree_generation,
          bg="#2e7d32", fg="white").pack(side="left", padx=2)

# Bottom Frame: Buttons
bottom_frame = tk.Frame(root)
bottom_frame.pack(fill="x", padx=10, pady=(0, 10))

tk.Button(bottom_frame, text="📋 Copy to Clipboard", command=copy_to_clipboard,
          bg="#1565c0", fg="white").pack(side="left")
tk.Button(bottom_frame, text="💾 Save as .txt", command=save_to_file).pack(side="left", padx=10)

# Main Output Area
output_box = scrolledtext.ScrolledText(root, wrap="none", font=("Consolas", 10))
output_box.pack(padx=10, pady=5, fill="both", expand=True)

root.mainloop()