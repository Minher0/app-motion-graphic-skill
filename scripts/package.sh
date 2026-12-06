#!/usr/bin/env bash
# Builds dist/<skill>.skill archives (zip with the skill folder at the root) for upload to
# claude.ai or the Skills API. Usage: scripts/package.sh
set -euo pipefail
ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
mkdir -p "$ROOT/dist"
python3 - "$ROOT" <<'PY'
import os, sys, zipfile
root = sys.argv[1]
for skill in sorted(os.listdir(os.path.join(root, "skills"))):
    src = os.path.join(root, "skills", skill)
    if not os.path.isfile(os.path.join(src, "SKILL.md")):
        continue
    out = os.path.join(root, "dist", f"{skill}.skill")
    with zipfile.ZipFile(out, "w", zipfile.ZIP_DEFLATED) as z:
        for dirpath, dirnames, files in os.walk(src):
            dirnames[:] = sorted(d for d in dirnames if d not in {"__pycache__", "evals", "node_modules"})
            for f in sorted(files):
                if f.endswith(".pyc") or f == ".DS_Store":
                    continue
                full = os.path.join(dirpath, f)
                z.write(full, os.path.relpath(full, os.path.join(root, "skills")))
    print(f"built {os.path.relpath(out, root)} ({os.path.getsize(out)} bytes)")
PY
