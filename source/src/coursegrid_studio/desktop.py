"""A small local desktop that runs the shared workflow off the UI thread."""
from datetime import datetime
from importlib.metadata import PackageNotFoundError, distribution
from pathlib import Path
from queue import Empty, Queue
from threading import Event, Thread
import webbrowser

from . import __version__
from .model import Options
from .workflow import run


QUICK_START = """Create your first timetable

1. Click Excel and open 01-start.xlsx from the supplied examples folder. Linux installs examples in /usr/share/coursegrid-studio/examples; Windows provides a CourseGrid Studio Example Files shortcut.

2. Choose a writable Results folder using Browse. Each Solve or Diagnose operation creates a new run subfolder there.

3. Click Validate to check the input. Wait for VALIDATED in the status and log. Validation does not create a timetable.

4. Click Solve to generate the timetable. With 01-start.xlsx, the expected result is OPTIMAL, objective 0, and audit passed. The log shows the objective, best bound, cost breakdown, model size, and timings.

5. Click Open result to view the timetable in your browser.

Load your own input

Click Excel to select an .xlsx workbook, or CSV folder to select a folder containing your input tables. Then choose a Results folder, Validate, and Solve as above.

Search settings

Seconds limits solver search time (default 60). Workers controls parallel search (default 1). Seed controls search randomization (default 42). First feasible timetable stops after the first valid schedule; leave it unchecked to continue improving the result within the search limit.

Diagnose checks for capacity and placement contradictions without solving. Cancel requests that an active Solve stop. Open result displays the timetable when available, otherwise the diagnostic report.

Clear empties the displayed log without changing inputs, saved results, or an active operation.

Press F1 or click Help to open this guide offline.
"""


def _license_text():
    """Read the project license from source or installed distribution metadata."""
    source = Path(__file__).resolve().parents[3] / "LICENSE"
    if source.is_file():
        return source.read_text(encoding="utf-8")
    text = distribution("coursegrid-studio").read_text("licenses/LICENSE")
    if not text:
        raise FileNotFoundError("The installed MIT license could not be found.")
    return text


def _text_dialog(tk, ttk, parent, title, content, *, name):
    dialog = tk.Toplevel(parent, name=name)
    dialog.title(title)
    dialog.transient(parent)
    dialog.geometry("680x520")
    dialog.minsize(420, 300)
    frame = ttk.Frame(dialog, padding=16)
    frame.pack(fill="both", expand=True)
    frame.rowconfigure(0, weight=1)
    frame.columnconfigure(0, weight=1)
    text = tk.Text(frame, wrap="word", padx=10, pady=10)
    scroll = ttk.Scrollbar(frame, orient="vertical", command=text.yview)
    text.configure(yscrollcommand=scroll.set)
    text.grid(row=0, column=0, sticky="nsew")
    scroll.grid(row=0, column=1, sticky="ns")
    text.insert("1.0", content)
    text.configure(state="disabled")
    ttk.Button(frame, text="Close", command=dialog.destroy).grid(row=1, column=0, columnspan=2, pady=(12, 0))
    dialog.bind("<Escape>", lambda _event: dialog.destroy())
    text.focus_set()
    return dialog


def _help_icon(tk, parent, symbol):
    """Draw portable question/info icons without font or external file dependencies."""
    image = tk.PhotoImage(master=parent, width=24, height=24)
    for y in range(24):
        for x in range(24):
            if (x - 11.5) ** 2 + (y - 11.5) ** 2 <= 11 ** 2:
                image.put("#245c9c", (x, y))
    glyphs = {
        "?": ("01110", "10001", "00001", "00010", "00100", "00000", "00100"),
        "i": ("00100", "00000", "01100", "00100", "00100", "00100", "01110"),
    }
    for y, row in enumerate(glyphs[symbol]):
        for x, pixel in enumerate(row):
            if pixel == "1":
                image.put("white", to=(7 + x * 2, 5 + y * 2, 9 + x * 2, 7 + y * 2))
    return image


def _report_lines(report):
    """Present completed workflow reports without inventing unavailable values."""
    lines = [report["status"]]
    fields = (
        ("courses", "Courses"), ("instructors", "Instructors"),
        ("objective", "Objective"), ("bound", "Best bound"), ("audit", "Audit"),
        ("subject_cost", "Subject cost (before weight)"),
        ("time_cost", "Time cost (before weight)"), ("idle_periods", "Idle periods"),
        ("gap_cost", "Gap cost"), ("placement_variables", "Placement variables"),
        ("labelled_placement_variables", "Labelled placement variables"),
    )
    for key, label in fields:
        if report.get(key) is not None:
            lines.append(f"{label}: {report[key]}")
    if "weights" in report:
        weights = report["weights"]
        lines.append(f"Objective weights: subject={weights['subject']}, time={weights['time']}")
    for key, label in (("build_seconds", "Model build"), ("first_seconds", "First solution"),
                       ("search_seconds", "Search")):
        if report.get(key) is not None:
            lines.append(f"{label}: {report[key]:.3f} s")
    if report.get("cancelled"):
        lines.append("Cancellation requested")
    if "diagnostics" in report:
        findings = report["diagnostics"]
        lines.append(f"Diagnostic findings: {len(findings)}")
        lines.extend(f"  {finding['message']}" for finding in findings)
    for exception in report.get("review_exceptions", ()):
        lines.append(f"Review exception: {exception}")
    return lines


def _window(tk, ttk, filedialog, messagebox):
    root = tk.Tk()
    root.title("CourseGrid Studio")
    root.minsize(690, 305)
    panel = ttk.Frame(root, padding=20)
    panel.grid(sticky="nsew")
    root.columnconfigure(0, weight=1)
    root.rowconfigure(0, weight=1)
    panel.columnconfigure(1, weight=1)
    panel.rowconfigure(6, weight=1)
    source = tk.StringVar()
    parent = tk.StringVar(value=str(Path.cwd() / "runs"))
    seconds = tk.StringVar(value="60")
    seed = tk.StringVar(value="42")
    workers = tk.StringVar(value="1")
    first = tk.BooleanVar(value=False)
    messages = Queue()
    cancel = Event()
    active = False
    closing = False
    destination = None

    def browse(variable, kind):
        if kind == "workbook":
            selection = filedialog.askopenfilename(filetypes=[("Excel workbook", "*.xlsx")])
        else:
            selection = filedialog.askdirectory()
        if selection:
            variable.set(selection)

    for index, (label, variable) in enumerate((("Input", source), ("Results folder", parent))):
        ttk.Label(panel, text=label).grid(row=index, column=0, sticky="w", padx=(0, 10), pady=5)
        ttk.Entry(panel, textvariable=variable).grid(row=index, column=1, sticky="ew", pady=5)
    inputs = ttk.Frame(panel)
    inputs.grid(row=0, column=2, sticky="w", padx=8)
    ttk.Button(inputs, text="Excel", command=lambda: browse(source, "workbook")).pack(side="left")
    ttk.Button(inputs, text="CSV folder", command=lambda: browse(source, "folder")).pack(side="left", padx=(4, 0))
    ttk.Button(panel, text="Browse", command=lambda: browse(parent, "folder")).grid(row=1, column=2, sticky="w", padx=8)

    settings = ttk.Frame(panel)
    settings.grid(row=2, column=0, columnspan=3, sticky="w", pady=8)
    for text, variable in (("Seconds", seconds), ("Workers", workers), ("Seed", seed)):
        ttk.Label(settings, text=text).pack(side="left", padx=(0, 5))
        ttk.Entry(settings, textvariable=variable, width=6).pack(side="left", padx=(0, 12))
    ttk.Checkbutton(settings, text="First feasible timetable", variable=first).pack(side="left")

    status = tk.StringVar(value="Select an Excel workbook or a CSV input folder.")
    ttk.Label(panel, textvariable=status, wraplength=650).grid(row=5, column=0, columnspan=3, sticky="w", pady=(12, 4))
    log = tk.Text(panel, height=7, wrap="word", state="disabled")
    log.grid(row=6, column=0, columnspan=3, sticky="nsew")

    def append(message):
        log.configure(state="normal")
        log.insert("end", message + "\n")
        log.see("end")
        log.configure(state="disabled")

    def clear_log():
        log.configure(state="normal")
        log.delete("1.0", "end")
        log.configure(state="disabled")


    def timestamp():
        return datetime.now().strftime("%Y%m%d-%H%M%S-%f")

    def start(action):
        nonlocal active, destination
        if active:
            return
        if not source.get().strip() or (action != "validate" and not parent.get().strip()):
            messagebox.showerror("Input", "Select an input and, for a run, a results folder.")
            return
        try:
            options = Options(float(seconds.get()), int(seed.get()), int(workers.get()), first=first.get()) if action == "solve" else Options()
        except ValueError:
            messagebox.showerror("Search settings", "Enter a number for seconds and integers for workers and seed.")
            return
        src = Path(source.get().strip()).expanduser()
        out = Path(parent.get().strip()).expanduser() / f"run-{timestamp()}" if action != "validate" else None
        destination = out
        cancel.clear()
        active = True
        status.set("Working…")
        for button in actions:
            button.configure(state="disabled")
        stop.configure(state="normal" if action == "solve" else "disabled")
        open_button.configure(state="disabled")

        def worker():
            try:
                report = run(src, out, mode=action, options=options, cancel=cancel,
                             progress=lambda message: messages.put(("progress", message)))
            except Exception as error:
                messages.put(("error", str(error)))
            else:
                messages.put(("done", report))

        Thread(target=worker, daemon=True).start()

    def stop_search():
        cancel.set()
        stop.configure(state="disabled")
        status.set("Stopping search. An incumbent will be audited before export.")

    def open_result():
        if destination and destination.exists():
            timetable = destination / "timetable.html"
            target = timetable if timetable.is_file() else destination / "diagnostic.txt"
            webbrowser.open(target.resolve().as_uri())

    controls = ttk.Frame(panel)
    controls.grid(row=4, column=0, columnspan=3, sticky="w")
    actions = []
    for label, command in (("Validate", lambda: start("validate")), ("Diagnose", lambda: start("diagnose")),
                           ("Solve", lambda: start("solve"))):
        button = ttk.Button(controls, text=label, command=command)
        button.pack(side="left", padx=(0, 5))
        actions.append(button)
    stop = ttk.Button(controls, text="Cancel", command=stop_search, state="disabled")
    stop.pack(side="left", padx=(0, 5))
    open_button = ttk.Button(controls, text="Open result", command=open_result, state="disabled")
    open_button.pack(side="left", padx=(0, 5))
    ttk.Button(controls, text="Clear", command=clear_log).pack(side="left")

    def poll():
        nonlocal active
        try:
            while True:
                event, text = messages.get_nowait()
                if event == "progress":
                    append(text)
                    continue
                active = False
                if closing:
                    root.destroy()
                    return
                if event == "done":
                    report = text
                    summary = [report["status"]]
                    if report.get("objective") is not None:
                        summary.append(f"Objective: {report['objective']}")
                    if report.get("audit") is not None:
                        summary.append(f"Audit: {report['audit']}")
                    status.set(" | ".join(summary))
                    for line in _report_lines(report):
                        append(line)
                else:
                    status.set(text)
                    append(text)
                if destination and destination.exists():
                    append(f"Results folder {destination}")
                    open_button.configure(state="normal")
                for button in actions:
                    button.configure(state="normal")
                stop.configure(state="disabled")
        except Empty:
            root.after(100, poll)

    def close():
        nonlocal closing
        if active:
            closing = True
            stop_search()
        else:
            root.destroy()

    dialogs = {}

    def show_text(title, content, name, parent=root):
        existing = dialogs.get(name)
        if existing is not None and existing.winfo_exists():
            existing.deiconify()
            existing.lift()
            existing.focus_set()
            return
        dialogs[name] = _text_dialog(tk, ttk, parent, title, content, name=name)

    def quick_start(_event=None):
        show_text("Quick Start", QUICK_START, "quick_start")
        return "break"

    def view_license():
        try:
            content = _license_text()
        except (OSError, PackageNotFoundError) as error:
            messagebox.showerror("MIT License", str(error), parent=root)
            return
        show_text("MIT License", content, "license", dialogs["about"])

    def about():
        existing = dialogs.get("about")
        if existing is not None and existing.winfo_exists():
            existing.deiconify()
            existing.lift()
            existing.focus_set()
            return
        try:
            notice = next(line for line in _license_text().splitlines() if line.startswith("Copyright"))
        except (OSError, PackageNotFoundError, StopIteration) as error:
            messagebox.showerror("About CourseGrid Studio", f"Unable to read the license: {error}", parent=root)
            return
        dialog = tk.Toplevel(root, name="about")
        dialogs["about"] = dialog
        dialog.title("About CourseGrid Studio")
        dialog.transient(root)
        dialog.resizable(False, False)
        frame = ttk.Frame(dialog, padding=24)
        frame.pack(fill="both", expand=True)
        for text in ("CourseGrid Studio", f"Version {__version__}",
                     "Designed by Andrés García", notice):
            ttk.Label(frame, text=text).pack(pady=5)
        ttk.Button(frame, text="View MIT License", command=view_license).pack(pady=(16, 5))
        ttk.Button(frame, text="Close", command=dialog.destroy).pack(pady=5)
        dialog.bind("<Escape>", lambda _event: dialog.destroy())
        dialog.focus_set()

    help_controls = ttk.Frame(panel)
    help_controls.grid(row=3, column=0, columnspan=3, sticky="e", pady=(0, 8))
    for label, symbol, command in (("Help", "?", quick_start), ("About", "i", about)):
        icon = _help_icon(tk, root, symbol)
        button = ttk.Button(help_controls, text=label, image=icon, compound="left", command=command)
        button.image = icon  # Keep the Tk image alive for the lifetime of the button.
        button.pack(side="left", padx=(6, 0), ipadx=6, ipady=3)

    root.bind("<F1>", quick_start)
    root.protocol("WM_DELETE_WINDOW", close)
    root.after(100, poll)
    return root


def main():
    try:
        import tkinter as tk
        from tkinter import filedialog, messagebox, ttk
    except ImportError:
        print("Tkinter is required for the desktop. See the installation instructions in README.md.")
        return 1
    try:
        root = _window(tk, ttk, filedialog, messagebox)
    except tk.TclError as error:
        print(f"The desktop requires a graphical session with Tk. {error}")
        return 1
    root.mainloop()
    return 0
