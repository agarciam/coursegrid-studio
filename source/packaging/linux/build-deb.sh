#!/usr/bin/env bash
# Build the amd64 Debian package from the application source on Ubuntu 24.04.
set -euo pipefail
export LC_ALL=C
python=${PYTHON:-python3.12}

recipe=$(cd -- "$(dirname -- "$0")" && pwd)
repo=$(cd -- "$recipe/../../.." && pwd)
output=${1:-"$repo/distribution"}
mkdir -p -- "$output"
output=$(cd -- "$output" && pwd)

if [[ $(dpkg --print-architecture) != amd64 ]]; then
    echo 'Build this package on amd64.' >&2
    exit 1
fi
version=$("$python" - "$repo/pyproject.toml" <<'PY'
from pathlib import Path
import sys
import tomllib

print(tomllib.loads(Path(sys.argv[1]).read_text(encoding="utf-8"))["project"]["version"])
PY
)
work=$(mktemp -d)
trap 'rm -rf -- "$work"' EXIT
# Reuse a prepared interpreter when environment creation is prohibited.
if [[ -n ${COURSEGRID_BUILD_PYTHON:-} ]]; then
    builder=$COURSEGRID_BUILD_PYTHON
    [[ -x "$builder" ]] || { echo 'Build interpreter is not executable.' >&2; exit 1; }
else
    "$python" -m venv "$work/venv"
    builder="$work/venv/bin/python"
fi
# Stage package inputs so setuptools never writes build copies into the repository.
"$python" - "$repo" "$work/source" <<'PY_STAGE'
import importlib.util
from pathlib import Path
import sys
recipe = Path(sys.argv[1]) / "source/packaging/build_wheel.py"
spec = importlib.util.spec_from_file_location("stage_wheel", recipe)
module = importlib.util.module_from_spec(spec)
spec.loader.exec_module(module)
destination = Path(sys.argv[2])
destination.mkdir()
module.stage(destination)
PY_STAGE
if [[ -z ${COURSEGRID_BUILD_PYTHON:-} ]]; then
    "$builder" -m pip install --disable-pip-version-check --only-binary=:all: \
        -c "$repo/source/packaging/runtime-constraints.txt" "$work/source" "pyinstaller==6.22.3"
fi
"$builder" -m PyInstaller --noconfirm --clean \
    --distpath "$work/frozen" --workpath "$work/freeze-work" "$recipe/CourseGridStudio.spec"

package="$work/debian/coursegrid-studio"
payload="$package/usr/lib/coursegrid-studio"
assets="$package/usr/share/coursegrid-studio"
docs="$package/usr/share/doc/coursegrid-studio"
install -d "$package/DEBIAN" "$package/usr/bin" "$package/usr/lib" \
    "$package/usr/share/applications" "$assets/licenses" "$docs"
mv "$work/frozen/CourseGridStudio" "$payload"
install -m 0644 "$recipe/coursegrid-studio.desktop" "$package/usr/share/applications/"
cp -r "$repo/user-guide" "$docs/user-guide"
install -m 0644 "$repo/LICENSE" "$docs/copyright"
install -m 0644 /usr/share/doc/libpython3.12-stdlib/copyright "$assets/licenses/CPython.txt"
install -m 0644 /usr/share/doc/libtcl8.6/copyright "$assets/licenses/Tcl.txt"
install -m 0644 /usr/share/doc/libtk8.6/copyright "$assets/licenses/Tk.txt"
install -m 0644 /usr/share/doc/tk8.6-blt2.5/copyright "$assets/licenses/BLT.txt"
"$python" - "$repo/user-guide/examples" "$assets/examples" <<'PY_EXAMPLES'
import shutil
import sys

shutil.copytree(sys.argv[1], sys.argv[2], ignore=shutil.ignore_patterns(".~lock.*", "~$*"))
PY_EXAMPLES

cat > "$package/usr/bin/coursegrid-studio" <<'SH'
#!/bin/sh
exec /usr/lib/coursegrid-studio/CourseGridStudio --cli "$@"
SH
cat > "$package/usr/bin/coursegrid-studio-gui" <<'SH'
#!/bin/sh
exec /usr/lib/coursegrid-studio/CourseGridStudio "$@"
SH
chmod 0755 "$package/usr/bin/coursegrid-studio" "$package/usr/bin/coursegrid-studio-gui"

cat > "$work/debian/control" <<'CONTROL'
Source: coursegrid-studio

Package: coursegrid-studio
Architecture: amd64
CONTROL

# Derive the required system packages from the ELF dependencies of the frozen
# executable and its extensions. Private bundled libraries have no shlibs data.
for library in libtcl8.6.so libtk8.6.so libBLT.2.5.so.8.6; do
    if [[ ! -f "$payload/_internal/$library" ]]; then
        echo "Missing desktop library in the bundle: $library" >&2
        exit 1
    fi
done
find "$payload" -type f \( -name '*.so' -o -name '*.so.*' \) -print0 > "$work/libraries"
mapfile -d '' libraries < "$work/libraries"
depends=$(cd "$work" && dpkg-shlibdeps -O --ignore-missing-info --warnings=0 \
    -S"$package" -xcoursegrid-studio -xlibtcl8.6 -xlibtk8.6 -xtk8.6-blt2.5 -l"$payload/_internal" \
    -l"$payload/_internal/ortools/.libs" -l"$payload/_internal/ortools.libs" \
    -l"$payload/_internal/numpy.libs" -e"$payload/CourseGridStudio" "${libraries[@]}")
installed_size=$(du -sk "$package" | cut -f1)

cat > "$package/DEBIAN/control" <<CONTROL
Package: coursegrid-studio
Version: $version
Section: education
Priority: optional
Architecture: amd64
Maintainer: CourseGrid Studio Project
Installed-Size: $installed_size
Depends: ${depends#shlibs:Depends=}
Recommends: fonts-dejavu-core
Suggests: xdg-utils
Description: Joint instructor assignment and weekly course timetabling
 CourseGrid Studio uses OR-Tools CP-SAT to assign instructors, periods and rooms.
 It validates Excel or CSV inputs and exports audited schedules. The package
 contains the desktop, command line, Python runtime and synthetic examples.
CONTROL

(cd "$package" && find usr -type f -print0 | sort -z | xargs -0 md5sum > DEBIAN/md5sums)
filename="coursegrid-studio_${version}_amd64.deb"
dpkg-deb --root-owner-group -Zxz --build "$package" "$work/$filename"
install -m 0644 "$work/$filename" "$output/$filename"
(cd "$output" && sha256sum "$filename" > "$filename.sha256")
