#!/bin/sh
# Build installable zips for both RTV addons.
#
# shared/main.py is the single source of truth. It is copied into each addon
# here rather than symlinked, because Kodi's zip installer does not preserve
# symlinks - a symlinked main.py would arrive as a broken file.
#
# Zipping uses python3's zipfile module rather than the zip binary, so the
# script works on any machine with python3 and no extra packages.
set -eu

cd "$(dirname "$0")"

# Anchored to the attribute's own line: the XML declaration on line 1 also
# contains version="1.0", which an unanchored pattern would pick up first.
VERSION=$(sed -n 's/^[[:space:]]*version="\([^"]*\)".*/\1/p' plugin.video.rtvslo365/addon.xml | head -1)
OUT=build

mkdir -p "$OUT"

for addon in plugin.video.rtvslo365 plugin.audio.rtvslo365; do
	cp shared/main.py "$addon/main.py"
	python3 - "$addon" "$OUT/$addon-$VERSION.zip" <<'PY'
import os
import sys
import zipfile

addon, target = sys.argv[1], sys.argv[2]
with zipfile.ZipFile(target, 'w', zipfile.ZIP_DEFLATED) as archive:
    for root, dirs, files in os.walk(addon):
        dirs[:] = [d for d in dirs if d != '__pycache__']
        for name in sorted(files):
            if name.endswith('.pyc') or name == '.DS_Store':
                continue
            full = os.path.join(root, name)
            archive.write(full, full)
print('built %s' % target)
PY
done

echo
echo "Attach these to a GitHub release tagged v$VERSION:"
ls -1 "$OUT"/*-"$VERSION".zip
