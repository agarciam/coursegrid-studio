"""Build the Windows x64 setup from Windows runtime files using NSIS."""
import argparse
from pathlib import Path
import shutil
import subprocess
import sys
from tempfile import TemporaryDirectory
import tomllib
from zipfile import ZipFile


HERE = Path(__file__).resolve().parent
REPO = HERE.parent.parent.parent


def copy_python(runtime, python_zip, tk_msi, staging, msiextract):
    runtime.mkdir()
    with ZipFile(python_zip) as archive:
        archive.extractall(runtime)
    tk = staging / "tk"
    tk.mkdir()
    subprocess.run([msiextract, "--directory", str(tk), str(tk_msi)], check=True,
                   stdout=subprocess.DEVNULL)
    tkinter_root = next(tk.rglob("_tkinter.pyd")).parent.parent
    (runtime / "DLLs").mkdir()
    # Tcl/Tk must load before any solver library happens to preload zlib.
    for name in ("_tkinter.pyd", "tcl86t.dll", "tk86t.dll", "zlib1.dll"):
        shutil.copyfile(tkinter_root / "DLLs" / name, runtime / "DLLs" / name)
    shutil.copytree(tkinter_root / "Lib" / "tkinter", runtime / "Lib" / "tkinter")
    for name in ("tcl8.6", "tk8.6"):
        shutil.copytree(tkinter_root / "tcl" / name, runtime / "tcl" / name)
    (runtime / "python312._pth").write_text(
        "python312.zip\n.\nDLLs\nLib\nLib\\site-packages\nimport site\n", encoding="ascii"
    )


def build(args):
    with (REPO / "pyproject.toml").open("rb") as metadata:
        version = tomllib.load(metadata)["project"]["version"]
    if args.wheel.name != f"coursegrid_studio-{version}-py3-none-any.whl":
        raise ValueError(f"Supply the application wheel for CourseGrid Studio {version}.")
    output = args.output.resolve()
    output.parent.mkdir(parents=True, exist_ok=True)
    with TemporaryDirectory(prefix="coursegrid-windows-", dir=output.parent) as directory:
        staging = Path(directory)
        payload = staging / "payload"
        payload.mkdir()
        runtime = payload / "runtime"
        copy_python(runtime, args.python_zip.resolve(), args.tk_msi.resolve(), staging, args.msiextract)
        packages = runtime / "Lib" / "site-packages"
        subprocess.run([
            sys.executable, "-m", "pip", "install", "--disable-pip-version-check", "--no-index",
            "--find-links", str(args.wheelhouse.resolve()), "--only-binary=:all:",
            "--platform", "win_amd64", "--python-version", "3.12", "--implementation", "cp",
            "--abi", "cp312", "--no-compile", "--target", str(packages),
            str(args.wheel.resolve()),
        ], check=True)
        # pip creates command wrappers for its host OS. The setup has its own launcher.
        scripts = packages / "bin"
        if scripts.is_dir():
            shutil.rmtree(scripts)
        shutil.copyfile(HERE.parent / "launcher.py", payload / "launcher.py")
        shutil.copyfile(HERE / "embedded-readme.txt", payload / "README.txt")
        shutil.copyfile(REPO / "LICENSE", payload / "LICENSE.txt")
        shutil.copytree(REPO / "user-guide" / "examples", payload / "examples",
                        ignore=shutil.ignore_patterns(".~lock.*", "~$*"))
        shutil.copytree(REPO / "user-guide", payload / "user-guide",
                        ignore=shutil.ignore_patterns(".~lock.*", "~$*"))
        setup = staging / output.name
        subprocess.run([
            args.makensis, "-V3", f"-DAPP_VERSION={version}", f"-DPAYLOAD_DIR={payload}", f"-DSETUP_PATH={setup}",
            f"-DVC_REDIST={args.vc_redist.resolve()}", str(HERE / "embedded.nsi"),
        ], check=True)
        setup.replace(output)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--python-zip", type=Path, required=True)
    parser.add_argument("--tk-msi", type=Path, required=True)
    parser.add_argument("--vc-redist", type=Path, required=True)
    parser.add_argument("--wheel", type=Path, required=True, help="Application wheel built from this repository")
    parser.add_argument("--wheelhouse", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--makensis", default="makensis")
    parser.add_argument("--msiextract", default="msiextract")
    build(parser.parse_args())


if __name__ == "__main__":
    main()
