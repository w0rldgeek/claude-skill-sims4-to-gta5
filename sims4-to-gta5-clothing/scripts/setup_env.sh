#!/usr/bin/env bash
# Installs Blender 4.5 LTS + Sollumz (+ szio, scipy) into /opt. Needs network access to
# download.blender.org, github.com, codeload.github.com, pypi.org, files.pythonhosted.org.
set -euo pipefail
BL_SERIES=${BL_SERIES:-4.5}
PREFIX=${PREFIX:-/opt}
cd "$PREFIX"
if [ ! -x "$PREFIX/blender/blender" ]; then
  VER=$(curl -sS "https://download.blender.org/release/Blender${BL_SERIES}/" | grep -o "blender-${BL_SERIES}\.[0-9]*-linux-x64\.tar\.xz" | sort -uV | tail -1)
  echo "downloading $VER"
  curl -sS -o blender.tar.xz "https://download.blender.org/release/Blender${BL_SERIES}/$VER"
  tar xf blender.tar.xz && rm blender.tar.xz
  ln -sfn "$PREFIX/${VER%.tar.xz}" "$PREFIX/blender"
fi
B="$PREFIX/blender"
PY=$(ls "$B"/*/python/bin/python3* | head -1)
if [ ! -d "$PREFIX/Sollumz" ]; then
  TAG=$(git ls-remote --tags --sort=v:refname https://github.com/Sollumz/Sollumz | grep -o 'refs/tags/v[0-9.]*$' | tail -1 | sed 's#refs/tags/##')
  echo "cloning Sollumz $TAG"
  git clone -q --depth 1 --branch "$TAG" https://github.com/Sollumz/Sollumz.git "$PREFIX/Sollumz"
fi
SZIO=$(grep -o 'szio==[^"'"'"' ]*' "$PREFIX/Sollumz/dependencies.py" | head -1 || true)
"$PY" -m ensurepip -q >/dev/null 2>&1 || true
"$PY" -m pip install -q ${SZIO:+--pre "$SZIO"} scipy
BV=$("$B/blender" -b --factory-startup --python-expr "import bpy;print('BV',bpy.app.version_string)" 2>/dev/null | grep '^BV' | awk '{print $2}' | cut -d. -f1,2)
mkdir -p ~/.config/blender/$BV/scripts/addons
ln -sfn "$PREFIX/Sollumz" ~/.config/blender/$BV/scripts/addons/Sollumz
"$B/blender" -b --factory-startup --python-expr "import addon_utils,bpy;addon_utils.enable('Sollumz',default_set=True,persistent=True);print('SOLLUMZ_OK','Sollumz' in bpy.context.preferences.addons)" 2>&1 | grep SOLLUMZ_OK
echo "BLENDER=$B/blender"
