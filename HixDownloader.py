
import json, os, queue, re, shutil, signal, subprocess, sys, tempfile, threading
from pathlib import Path
from urllib.parse import parse_qs, urlsplit
import tkinter as tk
from tkinter import ttk, filedialog, simpledialog, messagebox

NAME = "HixDownloader"
BASE = Path(getattr(sys, "_MEIPASS", Path(__file__).resolve().parent))
def settings_path():
    home = Path.home()
    if sys.platform == "darwin":
        root = home / "Library/Application Support"
    elif os.name == "nt":
        root = Path(os.getenv("APPDATA") or home / "AppData/Roaming")
    else:
        xdg = Path(os.getenv("XDG_CONFIG_HOME") or home / ".config")
        root = xdg if xdg.is_absolute() else home / ".config"
    return root / NAME / "settings.json"

SETTINGS = settings_path()
VIDEO = ("Best", "2160p", "1440p", "1080p", "720p", "480p", "360p")
LEGACY_BEST_QUALITY = "En iyi"  # Stored by the original Turkish release.
AUDIO = ("320 kbps", "256 kbps", "192 kbps", "128 kbps")
BUILTIN = {"Full HD · MP4": ["MP4", "1080p"], "Compact · MP4": ["MP4", "720p"], "Music · MP3": ["MP3", "192 kbps"]}
BG, PANEL, INK, MUTE, ACCENT = "#0e121d", "#171f30", "#eef2ff", "#a7b3ce", "#74e4d3"

def canonical(raw):
    try:
        p = urlsplit(raw.strip())
        h = (p.hostname or "").lower()
        if (p.scheme != "https" or p.username or p.password or p.port not in (None, 443)):
            raise ValueError()
        parts = p.path.strip("/").split("/")
        if h == "youtu.be" and len(parts) == 1:
            key = parts[0]
        elif h in ("youtube.com", "www.youtube.com", "m.youtube.com", "music.youtube.com"):
            key = parse_qs(p.query).get("v", [""])[0] if p.path == "/watch" else (
                parts[1] if len(parts) == 2 and parts[0] in ("shorts", "live", "embed") else "")
        else:
            key = ""
        if re.fullmatch(r"[A-Za-z0-9_-]{11}", key):
            return f"https://www.youtube.com/watch?v={key}"
    except (ValueError, AttributeError):
        pass
    raise ValueError("Paste a valid YouTube video link.")

def tool(name):
    home = Path.home()
    if os.name == "nt":
        local = Path(os.getenv("LOCALAPPDATA") or home / "AppData/Local")
        roots = [local / "Microsoft/WinGet/Links", local / "HixDownloader/agent/venv/Scripts"]
        if os.getenv("ProgramFiles"): roots.append(Path(os.environ["ProgramFiles"]) / "nodejs")
        filename = name + ".exe"
    else:
        roots = [home / ".local/bin", home / ".local/share/hixdownloader-mcp/venv/bin", Path("/usr/local/bin")]
        if sys.platform == "darwin": roots.insert(0, Path("/opt/homebrew/bin"))
        filename = name
    for root in roots:
        p = root / filename
        if p.is_file() and os.access(p, os.X_OK): return str(p)
    return shutil.which(name)

def dependency_hint():
    if sys.platform == "darwin":
        return "Install the dependencies with: brew install yt-dlp ffmpeg node"
    if os.name == "nt":
        return "Install yt-dlp, FFmpeg and Node.js (22+) via WinGet, then reopen the app."
    return "Install yt-dlp, FFmpeg and Node.js (22+) or Deno (2.3+); see the README."

def engine(url, backend=None, runtime=True):
    url = canonical(url)
    backend = backend or tool("yt-dlp")
    if not backend: raise ValueError("yt-dlp not found. " + dependency_hint())
    a = [backend, "--ignore-config", "--no-plugin-dirs", "--no-playlist", "--no-colors",
         "--no-cache-dir", "--encoding", "utf-8", "--socket-timeout", "20", "--retries", "2"]
    if runtime:
        if node := tool("node"): a += ["--js-runtimes", f"node:{node}"]
        if deno := tool("deno"): a += ["--js-runtimes", f"deno:{deno}"]
    return a, url

def download_args(url, kind, qual, folder, *, backend=None, ffmpeg=None, runtime=True):
    if kind not in ("MP4", "MP3") or qual not in (VIDEO if kind == "MP4" else AUDIO):
        raise ValueError("Invalid format or quality.")
    a, url = engine(url, backend, runtime)
    ffmpeg = ffmpeg or tool("ffmpeg")
    if not ffmpeg: raise ValueError("FFmpeg not found. " + dependency_hint())
    a += ["--ffmpeg-location", str(Path(ffmpeg).parent), "--no-simulate", "--newline",
          "--progress", "--progress-template", "download:HIX_PROGRESS %(progress._percent_str)s",
          "--print", "after_move:HIX_FILE %(filepath)s", "--no-overwrites",
          "-P", str(folder), "-o", "%(title).160B [%(id)s].%(ext)s"]
    if kind == "MP3":
        a += ["-f", "bestaudio/best", "-x", "--audio-format", "mp3", "--audio-quality", qual.split()[0] + "K"]
    else:
        cap = "" if qual == "Best" else f"[height<={int(qual[:-1])}]"
        a += ["-f", f"bv[ext=mp4]{cap}+ba[ext=m4a]/b[ext=mp4]{cap}/bv{cap}+ba/b{cap}",
              "--merge-output-format", "mp4", "--remux-video", "mp4"]
    return a + ["--", url]

def get_settings():
    try:
        obj = json.loads(SETTINGS.read_text(encoding="utf-8"))
        return obj if isinstance(obj, dict) else {}
    except (OSError, ValueError):
        return {}

def save_settings(data):
    SETTINGS.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.NamedTemporaryFile(mode="w", encoding="utf-8", dir=SETTINGS.parent, delete=False) as f:
        json.dump(data, f, ensure_ascii=False, indent=2)
    os.replace(f.name, SETTINGS)

def default_downloads():
    folder = Path.home() / "Downloads"
    return folder if folder.is_dir() else Path.home()

def worker_options():
    if os.name == "nt":
        return {"creationflags": subprocess.CREATE_NO_WINDOW | subprocess.CREATE_NEW_PROCESS_GROUP}
    return {"start_new_session": True}

def stop_worker(process):
    if process.poll() is not None: return
    if os.name == "nt":
        root = Path(os.getenv("SystemRoot", r"C:\Windows"))
        try:
            subprocess.run([str(root / "System32/taskkill.exe"), "/PID", str(process.pid), "/T", "/F"],
                           timeout=3, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
                           creationflags=subprocess.CREATE_NO_WINDOW)
        except (OSError, subprocess.SubprocessError):
            pass
        if process.poll() is None:
            try: process.kill()
            except ProcessLookupError: pass
    else:
        try: os.killpg(process.pid, signal.SIGTERM)
        except ProcessLookupError: pass

class App:
    def __init__(self, root, test=False):
        self.root = root
        self.test = test
        self.settings = {} if test else get_settings()
        self.custom = self.settings.get("profiles", {})
        if not isinstance(self.custom, dict): self.custom = {}
        self.profiles = dict(BUILTIN)
        self.profiles.update(self.custom)
        self.events = queue.Queue()
        self.process = None
        self.cancelled = threading.Event()
        self.pending = False
        self.result = None
        self.kind = tk.StringVar(value="MP4")
        self.quality = tk.StringVar(value="1080p")
        self.link = tk.StringVar()
        self.path = tk.StringVar(value=str(self.settings.get("folder", default_downloads())))
        self.profile = tk.StringVar(value="Choose a preset")
        self.status = tk.StringVar(value="Ready. Paste a link to get started.")
        self.progress = tk.DoubleVar(value=0)
        root.title(NAME)
        root.geometry("690x580")
        root.minsize(620, 555)
        root.configure(bg=BG)
        root.protocol("WM_DELETE_WINDOW", self.close)
        self.make()
        self.root.after(100, self.poll)
        self.root.after(100, self.url_entry.focus_set)

    def label(self, parent, text, color=INK, size=13, bold=False, var=None):
        args = {"textvariable": var} if var else {"text": text}
        return tk.Label(parent, **args, bg=parent["bg"], fg=color,
                        font=("Helvetica Neue", size, "bold" if bold else "normal"), anchor="w",
                        justify="left", wraplength=590)

    def make(self):
        style = ttk.Style()
        style.theme_use("clam")
        style.configure("Hix.TCombobox", fieldbackground=PANEL, foreground=INK, background=PANEL,
                        arrowcolor=ACCENT, padding=6, bordercolor="#36435c")
        style.map("Hix.TCombobox", fieldbackground=[("readonly", PANEL)],
                  foreground=[("readonly", INK)], selectbackground=[("readonly", PANEL)],
                  selectforeground=[("readonly", INK)])
        style.configure("Hix.Horizontal.TProgressbar", troughcolor="#28344a", background=ACCENT,
                        bordercolor=BG, lightcolor=ACCENT, darkcolor=ACCENT, thickness=6)
        for name in ("TButton",):
            style.configure(name, padding=(11, 7), background="#26334d", foreground=INK, bordercolor="#384766")
            style.map(name, background=[("active", "#344668")], foreground=[("disabled", "#7c88a1")])
        style.configure("Main.TButton", padding=(20, 9), background=ACCENT, foreground=BG, bordercolor=ACCENT, font=("Helvetica Neue", 14, "bold"))
        style.map("Main.TButton", background=[("active", "#a0f3e7"), ("disabled", "#293749")], foreground=[("disabled", MUTE)])
        outer = tk.Frame(self.root, bg=BG, padx=31, pady=23)
        outer.pack(fill="both", expand=True)
        header = tk.Frame(outer, bg=BG); header.pack(fill="x", pady=(0, 17))
        logo = BASE / "assets/icon64.png"
        if logo.is_file():
            self.brand = tk.PhotoImage(file=logo)
            tk.Label(header, image=self.brand, bg=BG, borderwidth=0).pack(side="left", padx=(0, 14))
        stack = tk.Frame(header, bg=BG); stack.pack(side="left", fill="x", expand=True)
        self.label(stack, "HIX  /  MEDIA TOOL", ACCENT, 10, True).pack(fill="x")
        self.label(stack, NAME, INK, 29, True).pack(fill="x")
        self.label(outer, "01  YouTube link", INK, 13, True).pack(fill="x")
        r = tk.Frame(outer, bg=BG); r.pack(fill="x", pady=(5, 14))
        self.url_entry = tk.Entry(r, textvariable=self.link, bg=PANEL, fg=INK, insertbackground=INK,
                                  relief="flat", font=("Helvetica Neue", 14), highlightthickness=1,
                                  highlightbackground="#384766", highlightcolor=ACCENT)
        self.url_entry.pack(side="left", fill="x", expand=True, ipady=8)
        self.url_entry.bind("<Return>", lambda _: self.start())
        ttk.Button(r, text="Paste", command=self.paste).pack(side="right", padx=(9, 0))
        self.label(outer, "02  Format and quality", INK, 13, True).pack(fill="x")
        r = tk.Frame(outer, bg=BG); r.pack(fill="x", pady=(5, 8))
        fmt = ttk.Combobox(r, textvariable=self.kind, values=("MP4", "MP3"), state="readonly", width=8, style="Hix.TCombobox")
        fmt.pack(side="left"); fmt.bind("<<ComboboxSelected>>", lambda _: self.set_choices())
        self.qual = ttk.Combobox(r, textvariable=self.quality, values=VIDEO, state="readonly", width=13, style="Hix.TCombobox")
        self.qual.pack(side="left", padx=(8, 0))
        self.profilebox = ttk.Combobox(r, textvariable=self.profile, values=list(self.profiles), state="readonly", width=19, style="Hix.TCombobox")
        self.profilebox.pack(side="left", fill="x", expand=True, padx=(13, 0))
        self.profilebox.bind("<<ComboboxSelected>>", self.apply_profile)
        ttk.Button(r, text="+ Profile", command=self.save_profile).pack(side="right", padx=(7, 0))
        self.label(outer, "MP4 uses a maximum resolution. MP3 uses an audio bitrate.", MUTE, 11).pack(fill="x", pady=(0, 16))
        self.label(outer, "03  Save folder", INK, 13, True).pack(fill="x")
        r = tk.Frame(outer, bg=BG); r.pack(fill="x", pady=(5, 17))
        e = tk.Entry(r, textvariable=self.path, bg=PANEL, fg=INK, insertbackground=INK, highlightthickness=1,
                     highlightbackground="#384766", highlightcolor=ACCENT, relief="flat", font=("Helvetica Neue", 12))
        e.pack(side="left", fill="x", expand=True, ipady=8)
        ttk.Button(r, text="Choose Folder", command=self.choose).pack(side="right", padx=(9, 0))
        ttk.Progressbar(outer, variable=self.progress, maximum=100, style="Hix.Horizontal.TProgressbar").pack(fill="x")
        self.label(outer, "", MUTE, 11, var=self.status).pack(fill="x", pady=(8, 13))
        r = tk.Frame(outer, bg=BG); r.pack(fill="x")
        self.start_btn = ttk.Button(r, text="Download", style="Main.TButton", command=self.start)
        self.start_btn.pack(side="left")
        self.cancel_btn = ttk.Button(r, text="Cancel", command=self.cancel, state="disabled")
        self.cancel_btn.pack(side="left", padx=8)
        self.show_btn = ttk.Button(r, text="Show in Finder", command=self.reveal, state="disabled")
        self.show_btn.pack(side="right")
        self.label(outer, "Only download content you own or have permission to download.", MUTE, 10).pack(fill="x", pady=(14, 0))

    def paste(self):
        try: self.link.set(self.root.clipboard_get().strip())
        except tk.TclError: self.status.set("There is no link on the clipboard.")

    def choose(self):
        result = filedialog.askdirectory(initialdir=self.path.get(), mustexist=True, title="Choose a save folder")
        if result: self.path.set(result); self.persist()

    def persist(self):
        if self.test: return
        try: save_settings({"profiles": self.custom, "folder": self.path.get()})
        except OSError: self.status.set("Could not save settings.")

    def set_choices(self):
        values = VIDEO if self.kind.get() == "MP4" else AUDIO
        self.qual.configure(values=values)
        if self.quality.get() not in values: self.quality.set("1080p" if self.kind.get() == "MP4" else "192 kbps")

    def apply_profile(self, _=None):
        v = self.profiles.get(self.profile.get())
        if isinstance(v, list) and len(v) in (2, 3) and v[0] in ("MP4", "MP3"):
            self.kind.set(v[0])
            self.quality.set("Best" if v[0] == "MP4" and v[1] == LEGACY_BEST_QUALITY else v[1])
            self.set_choices()
            if len(v) == 3 and isinstance(v[2], str) and Path(v[2]).is_dir(): self.path.set(v[2])

    def save_profile(self):
        name = simpledialog.askstring("New Profile", "Profile name:", parent=self.root)
        if not name or not name.strip(): return
        name = name.strip()[:45]
        if name in BUILTIN:
            messagebox.showinfo(NAME, "Choose a different name. Built-in profiles cannot be overwritten.", parent=self.root); return
        if name in self.custom and not messagebox.askyesno(NAME, "Update this profile?", parent=self.root): return
        self.custom[name] = [self.kind.get(), self.quality.get(), self.path.get()]
        self.profiles[name] = self.custom[name]
        self.profilebox.configure(values=list(self.profiles))
        self.profile.set(name); self.persist()

    def start(self):
        if self.pending: return
        try:
            folder = Path(self.path.get()).expanduser().resolve()
            if not folder.is_dir() or not os.access(folder, os.W_OK):
                raise ValueError("Choose a folder you can write to.")
            cmd = download_args(self.link.get(), self.kind.get(), self.quality.get(), folder)
        except (ValueError, OSError) as e:
            self.status.set(str(e)); return
        self.path.set(str(folder)); self.persist()
        self.pending = True; self.cancelled.clear(); self.result = None
        self.progress.set(0); self.status.set("Connecting…")
        self.start_btn.configure(state="disabled"); self.cancel_btn.configure(state="normal")
        self.show_btn.configure(state="disabled")
        threading.Thread(target=self.worker, args=(cmd, folder), daemon=True).start()

    def worker(self, cmd, folder):
        error, out = "", None
        try:
            with subprocess.Popen(cmd, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, encoding="utf-8",
                                  errors="replace", stdin=subprocess.DEVNULL, **worker_options()) as p:
                self.process = p
                if self.cancelled.is_set(): self.stop_process()
                for line in p.stdout:
                    if line.startswith("HIX_PROGRESS "):
                        m = re.search(r"(\d+(?:\.\d+)?)\s*%", line)
                        if m: self.events.put(("progress", float(m[1])))
                    elif line.startswith("HIX_FILE "):
                        candidate = Path(line.removeprefix("HIX_FILE ").rstrip("\r\n"))
                        if not candidate.is_absolute(): candidate = folder / candidate
                        if candidate.resolve().parent == folder: out = candidate
                    elif line.startswith("ERROR:"):
                        error = line[6:].strip()
                code = p.wait()
            if self.cancelled.is_set(): self.events.put(("cancel", None))
            elif not code and out is not None and out.is_file(): self.events.put(("done", out))
            else: self.events.put(("error", error or "Download did not finish: output file not found."))
        except OSError as e: self.events.put(("error", str(e)))
        finally: self.process = None

    def poll(self):
        try:
            while True:
                key, value = self.events.get_nowait()
                if key == "progress":
                    self.progress.set(min(98, value)); self.status.set("Downloading or converting…")
                else:
                    self.pending = False
                    self.start_btn.configure(state="normal"); self.cancel_btn.configure(state="disabled")
                    if key == "done":
                        self.result = value; self.progress.set(100)
                        self.status.set(f"Saved: {value.name}")
                        self.show_btn.configure(state="normal")
                    elif key == "cancel":
                        self.progress.set(0); self.status.set("Download canceled.")
                    else:
                        self.progress.set(0)
                        self.status.set("Download failed: " + str(value)[:235])
        except queue.Empty:
            pass
        self.root.after(100, self.poll)

    def stop_process(self):
        p = self.process
        if p is not None: stop_worker(p)

    def cancel(self):
        self.cancelled.set(); self.stop_process()

    def reveal(self):
        if not (self.result and self.result.is_file()): return
        try:
            if os.name == "nt":
                os.startfile(str(self.result.parent))
            elif sys.platform == "darwin":
                subprocess.Popen(["/usr/bin/open", "-R", str(self.result)], stdin=subprocess.DEVNULL)
            else:
                opener = shutil.which("xdg-open")
                if not opener:
                    self.status.set(f"Saved to: {self.result.parent}"); return
                subprocess.Popen([opener, str(self.result.parent)], stdin=subprocess.DEVNULL)
        except OSError:
            self.status.set(f"Saved to: {self.result.parent}")

    def close(self):
        if self.pending and not messagebox.askyesno(NAME, "Cancel the download and quit?", parent=self.root): return
        self.cancel()
        self.root.destroy()

def smoke(path):
    assert canonical("https://youtu.be/aqz-KE-bpKQ?t=3") == "https://www.youtube.com/watch?v=aqz-KE-bpKQ"
    for attack in ("https://youtube.com.evil.invalid/watch?v=aqz-KE-bpKQ", "file:///etc/passwd", 
                   "https://www.youtube.com@elsewhere.invalid/watch?v=aqz-KE-bpKQ"):
        try: canonical(attack)
        except ValueError: pass
        else: raise AssertionError("Unexpected URL acceptance")
    a = download_args("https://youtu.be/aqz-KE-bpKQ", "MP4", "720p", Path.home(), backend="yt-dlp", ffmpeg="ffmpeg", runtime=False)
    assert "[height<=720]" in a[a.index("-f")+1] and a[-2] == "--"
    a = download_args("https://youtu.be/aqz-KE-bpKQ", "MP3", "192 kbps", Path.home(), backend="yt-dlp", ffmpeg="ffmpeg", runtime=False)
    assert a[a.index("--audio-quality")+1] == "192K"
    root = tk.Tk(); app = App(root, test=True)
    app.profile.set("Music · MP3"); app.apply_profile()
    assert (app.kind.get(), app.quality.get()) == ("MP3", "192 kbps")
    app.profiles["Legacy preset"] = ["MP4", LEGACY_BEST_QUALITY]
    app.profile.set("Legacy preset"); app.apply_profile()
    assert (app.kind.get(), app.quality.get()) == ("MP4", "Best")
    root.update()
    Path(path).write_text("URL, MP4/MP3 options, profile and graphical UI smoke passed.", encoding="utf-8")
    root.destroy()

if __name__ == "__main__":
    if len(sys.argv) == 3 and sys.argv[1] == "--smoke":
        smoke(sys.argv[2])
    else:
        root = tk.Tk(); App(root); root.mainloop()

