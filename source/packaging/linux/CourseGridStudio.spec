# Bundle CP-SAT and the desktop with their Python distribution metadata.
from pathlib import Path

from PyInstaller.utils.hooks import copy_metadata

recipe = Path(SPECPATH)
application = Analysis(
    [str(recipe / "entry.py")],
    pathex=[str(recipe.parent)],
    datas=copy_metadata("coursegrid-studio", recursive=True) + copy_metadata("pyinstaller"),
)
# Leave the operating system's shared libraries to APT. Keep Tcl/Tk and the
# BLT library linked by Ubuntu's tkinter extension, along with Python.
application.exclude_system_libraries(["*libtcl*", "*libtk*", "*libBLT*"])
modules = PYZ(application.pure)
executable = EXE(modules, application.scripts, [], name="CourseGridStudio", exclude_binaries=True, upx=False)
distribution = COLLECT(executable, application.binaries, application.datas, name="CourseGridStudio", upx=False)
