"""Start the installed desktop or exercise its audited example."""
import json
import os
from pathlib import Path
import sys


def bundled_tk():
    base = Path(sys.executable).parent / "tcl"
    if (base / "tcl8.6").is_dir():
        os.environ["TCL_LIBRARY"] = str(base / "tcl8.6")
        os.environ["TK_LIBRARY"] = str(base / "tk8.6")


def check_desktop(source, destination):
    """Operate the same Solve control used by an interactive user."""
    import tkinter as tk
    from tkinter import filedialog, messagebox, ttk
    from coursegrid_studio.desktop import _window

    destination.mkdir(parents=True, exist_ok=False)
    root = _window(tk, ttk, filedialog, messagebox)
    # Exercise installed help and license resources before testing the solver.
    root.update()
    root.focus_force()
    root.update()
    root.event_generate("<F1>")
    root.update()
    guide = root.nametowidget("quick_start")
    guide.destroy()
    panel = root.winfo_children()[0]
    help_buttons = [widget for frame in panel.winfo_children() for widget in frame.winfo_children()
                    if isinstance(widget, ttk.Button)]
    next(button for button in help_buttons if button.cget("text") == "About").invoke()
    about = root.nametowidget("about")
    about_buttons = [widget for frame in about.winfo_children() for widget in frame.winfo_children()
                     if isinstance(widget, ttk.Button)]
    next(button for button in about_buttons if button.cget("text") == "View MIT License").invoke()
    license_dialog = about.nametowidget("license")
    viewer = next(widget for frame in license_dialog.winfo_children() for widget in frame.winfo_children()
                  if isinstance(widget, tk.Text))
    from coursegrid_studio.desktop import _license_text

    license_text = _license_text()
    if (viewer.cget("state") != "disabled" or viewer.get("1.0", "end-1c") != license_text
            or "Copyright (c) 2026 Andrés García" not in license_text
            or "THE SOFTWARE IS PROVIDED" not in license_text):
        raise RuntimeError("The installed application did not display the complete MIT license.")
    about.destroy()
    panel = root.winfo_children()[0]
    entries = [widget for widget in panel.winfo_children() if isinstance(widget, ttk.Entry)]
    entries[0].insert(0, str(source.resolve()))
    entries[1].delete(0, "end")
    entries[1].insert(0, str(destination.resolve()))
    buttons = [widget for container in panel.winfo_children()
               for widget in container.winfo_children() if isinstance(widget, ttk.Button)]
    solve = next(button for button in buttons if button.cget("text") == "Solve")
    direct_buttons = [w for w in panel.winfo_children() if isinstance(w, ttk.Button)]
    all_buttons = buttons + direct_buttons
    if any(w.cget("text") == "Save examples" for w in all_buttons):
        raise RuntimeError("The obsolete Save examples button is still present.")
    clear = next(w for w in all_buttons if w.cget("text") == "Clear")
    log = next(w for w in panel.winfo_children() if isinstance(w, tk.Text))
    checked = None

    def inspect():
        nonlocal checked
        reports = list(destination.glob("run-*/summary.json"))
        if not reports or "disabled" in solve.state():
            root.after(100, inspect)
            return
        report = reports[0]
        checked = json.loads(report.read_text(encoding="utf-8"))
        checked["html_export"] = report.with_name("timetable.html").is_file()
        content = log.get("1.0", "end")
        checked["desktop_summary"] = all(value in content for value in
            ("Objective: 0", "Audit: passed", "Best bound:", "Placement variables:", "Search:"))
        original_input = entries[0].get()
        clear.invoke()
        checked["clear_log"] = log.get("1.0", "end-1c") == "" and entries[0].get() == original_input
        root.destroy()

    root.after(100, solve.invoke)
    root.after(200, inspect)
    root.after(45_000, root.destroy)
    root.mainloop()
    if checked is None:
        raise RuntimeError("The installed desktop did not export a timetable.")
    if (checked.get("status"), checked.get("objective"), checked.get("audit"), checked["html_export"]) != (
        "OPTIMAL", 0, "passed", True
    ):
        raise RuntimeError("The installed desktop did not return the expected audited optimum.")
    if not checked["desktop_summary"] or not checked["clear_log"]:
        raise RuntimeError("The desktop summary or Clear control failed its check.")
    checked["help_and_license"] = "passed"
    (destination / "installer-check.json").write_text(json.dumps(checked, indent=2), encoding="utf-8")


def main():
    bundled_tk()
    if len(sys.argv) == 4 and sys.argv[1] == "--installer-check":
        check_desktop(Path(sys.argv[2]), Path(sys.argv[3]))
        return 0
    from coursegrid_studio.desktop import main as desktop_main

    os.chdir(Path.home())
    return desktop_main()


if __name__ == "__main__":
    raise SystemExit(main())
