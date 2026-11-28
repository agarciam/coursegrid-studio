"""Regression checks for the Windows embedded runtime assembly."""
import importlib.util
from pathlib import Path
from zipfile import ZipFile


def test_windows_runtime_includes_tcltk_zlib(tmp_path, monkeypatch):
    recipe = Path(__file__).resolve().parents[1] / "packaging/windows/build_embedded.py"
    spec = importlib.util.spec_from_file_location("build_embedded", recipe)
    builder = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(builder)

    python_zip = tmp_path / "python.zip"
    with ZipFile(python_zip, "w") as archive:
        archive.writestr("python.exe", b"embedded interpreter fixture")

    dlls = ("_tkinter.pyd", "tcl86t.dll", "tk86t.dll", "zlib1.dll")

    def extract_msi(command, **kwargs):
        assert command[0] == "fixture-msiextract"
        root = Path(command[2]) / "Python312"
        for name in dlls:
            target = root / "DLLs" / name
            target.parent.mkdir(parents=True, exist_ok=True)
            target.write_bytes(name.encode("ascii"))
        for folder in ("Lib/tkinter", "tcl/tcl8.6", "tcl/tk8.6"):
            target = root / folder / "fixture.txt"
            target.parent.mkdir(parents=True, exist_ok=True)
            target.write_text(folder, encoding="utf-8")

    monkeypatch.setattr(builder.subprocess, "run", extract_msi)
    runtime = tmp_path / "runtime"
    builder.copy_python(runtime, python_zip, tmp_path / "tcltk.msi", tmp_path,
                        "fixture-msiextract")

    for name in dlls:
        assert (runtime / "DLLs" / name).read_bytes() == name.encode("ascii")
    assert (runtime / "Lib/tkinter/fixture.txt").is_file()
    assert (runtime / "tcl/tcl8.6/fixture.txt").is_file()
    assert (runtime / "tcl/tk8.6/fixture.txt").is_file()
