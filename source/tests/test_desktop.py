"""Exercise offline help and the example workflow through actual Tk widgets."""
from pathlib import Path
from time import monotonic, sleep

import pytest

from coursegrid_studio import __version__
from coursegrid_studio.desktop import _license_text, _report_lines, _window


def test_license_matches_project():
    expected = (Path(__file__).resolve().parents[2] / "LICENSE").read_text(encoding="utf-8")
    assert _license_text() == expected
    assert "Copyright (c) 2026 Andrés García" in expected


def test_help_and_example_workflow(tmp_path, monkeypatch):
    tk = pytest.importorskip("tkinter")
    from tkinter import filedialog, messagebox, ttk

    monkeypatch.chdir(tmp_path)
    monkeypatch.setattr(filedialog, "askdirectory", lambda **kwargs: str(tmp_path))
    errors = []
    monkeypatch.setattr(messagebox, "showerror", lambda *args, **kwargs: errors.append(args))
    opened = []
    monkeypatch.setattr("coursegrid_studio.desktop.webbrowser.open", lambda uri: opened.append(uri))
    try:
        root = _window(tk, ttk, filedialog, messagebox)
    except tk.TclError as error:
        pytest.skip(f"A graphical display is required: {error}")

    def widgets(parent):
        for child in parent.winfo_children():
            yield child
            yield from widgets(child)

    def button(parent, label):
        return next(w for w in widgets(parent) if isinstance(w, ttk.Button) and w.cget("text") == label)

    def wait_for(predicate):
        deadline = monotonic() + 20
        while not predicate() and monotonic() < deadline:
            root.update()
            sleep(0.02)
        assert predicate(), errors
        assert not errors

    try:
        root.update()
        root.focus_force()
        root.update()
        root.event_generate("<F1>")
        root.update()
        guide = root.nametowidget("quick_start")
        text = next(w for w in widgets(guide) if isinstance(w, tk.Text))
        assert text.cget("state") == "disabled"
        content = text.get("1.0", "end")
        for label in ("01-start.xlsx", "Results folder", "Validate", "Solve",
                      "Open result", "Excel", "CSV folder"):
            assert label in content
        button(guide, "Close").invoke()

        assert not root.cget("menu")
        panel = root.winfo_children()[0]
        button(panel, "Help").invoke()
        root.update()
        button(root.nametowidget("quick_start"), "Close").invoke()
        button(panel, "About").invoke()
        about = root.nametowidget("about")
        labels = [w.cget("text") for w in widgets(about) if isinstance(w, ttk.Label)]
        assert "CourseGrid Studio" in labels
        assert f"Version {__version__}" in labels
        assert "Designed by Andrés García" in labels
        assert "Copyright (c) 2026 Andrés García" in labels
        button(about, "View MIT License").invoke()
        license_dialog = about.nametowidget("license")
        license_view = next(w for w in widgets(license_dialog) if isinstance(w, tk.Text))
        assert license_view.cget("state") == "disabled"
        assert license_view.get("1.0", "end-1c") == _license_text()
        button(license_dialog, "Close").invoke()
        button(about, "Close").invoke()

        panel = root.winfo_children()[0]
        help_button = button(panel, "Help")
        about_button = button(panel, "About")
        assert help_button is not about_button
        assert help_button.cget("image") and about_button.cget("image")
        assert help_button.cget("image") != about_button.cget("image")
        help_button.invoke()
        root.update()
        assert root.nametowidget("quick_start").winfo_exists()
        button(root.nametowidget("quick_start"), "Close").invoke()
        button(panel, "About").invoke()
        root.update()
        assert root.nametowidget("about").winfo_exists()
        button(root.nametowidget("about"), "Close").invoke()
        assert not any(isinstance(w, ttk.Button) and w.cget("text") == "Save examples" for w in widgets(panel))
        from coursegrid_studio.examples import generate_examples
        generate_examples(tmp_path / "examples")
        entries = [w for w in panel.winfo_children() if isinstance(w, ttk.Entry)]
        entries[0].insert(0, str(tmp_path / "examples/01-start.xlsx"))
        assert Path(entries[0].get()).name == "01-start.xlsx"
        assert Path(entries[0].get()).is_file()
        entries[1].delete(0, "end")
        entries[1].insert(0, str(tmp_path / "results"))
        log = next(w for w in panel.winfo_children() if isinstance(w, tk.Text))
        button(panel, "Validate").invoke()
        wait_for(lambda: "VALIDATED" in log.get("1.0", "end"))
        assert "Courses: 1" in log.get("1.0", "end")
        assert "Instructors: 2" in log.get("1.0", "end")
        button(panel, "Diagnose").invoke()
        wait_for(lambda: "DIAGNOSED" in log.get("1.0", "end"))
        assert "Diagnostic findings: 0" in log.get("1.0", "end")
        button(panel, "Solve").invoke()
        wait_for(lambda: "OPTIMAL" in log.get("1.0", "end"))
        content = log.get("1.0", "end")
        for detail in ("Objective: 0", "Best bound: 0", "Audit: passed", "Idle periods: 0",
                       "Placement variables: 4", "Model build:", "Search:"):
            assert detail in content
        saved_input = entries[0].get()
        button(panel, "Clear").invoke()
        assert log.get("1.0", "end-1c") == ""
        assert log.cget("state") == "disabled"
        assert entries[0].get() == saved_input
        button(panel, "Open result").invoke()
        assert len(opened) == 1 and opened[0].endswith("/timetable.html")
        assert list((tmp_path / "results").glob("run-*/timetable.xlsx"))
    finally:
        root.destroy()


@pytest.mark.parametrize("report", [
    {"status": "INFEASIBLE", "objective": None, "audit": None,
     "diagnostics": [{"message": "END has no legal placement."}]},
    {"status": "UNKNOWN", "objective": None, "bound": 0, "first_seconds": None},
    {"status": "CANCELLED", "cancelled": True, "objective": None},
])
def test_reports_without_an_incumbent(report):
    lines = _report_lines(report)
    assert lines[0] == report["status"]
    assert not any(line.startswith(("Objective:", "Audit:", "First solution:")) for line in lines)
    if "diagnostics" in report:
        assert "Diagnostic findings: 1" in lines
        assert "  END has no legal placement." in lines
    if report.get("cancelled"):
        assert "Cancellation requested" in lines
