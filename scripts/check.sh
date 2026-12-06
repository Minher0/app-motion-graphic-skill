#!/usr/bin/env bash
# Validates the repository: frontmatter, internal links, JSON manifests, and that both
# bundled scripts run. Usage: scripts/check.sh
set -euo pipefail
ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
cd "$ROOT"

python3 - <<'PY'
import json, os, re, sys
ok = True
def fail(msg):
    global ok; ok = False; print("FAIL", msg)

# 1. Frontmatter
for skill in sorted(os.listdir("skills")):
    p = os.path.join("skills", skill, "SKILL.md")
    if not os.path.isfile(p):
        continue
    text = open(p, encoding="utf-8").read()
    m = re.match(r"^---\n(.*?)\n---", text, re.S)
    if not m:
        fail(f"{p}: missing frontmatter"); continue
    fm = dict(re.findall(r"^([a-zA-Z-]+):\s*(.*)$", m.group(1), re.M))
    if fm.get("name") != skill: fail(f"{p}: name '{fm.get('name')}' != folder '{skill}'")
    desc = fm.get("description", "")
    if not desc or len(desc) > 1024: fail(f"{p}: description length {len(desc)}")
    if "<" in desc or ">" in desc: fail(f"{p}: angle brackets in description")
    extra = set(fm) - {"name", "description", "license", "allowed-tools", "metadata", "compatibility"}
    if extra: fail(f"{p}: frontmatter keys not portable to .skill packages: {sorted(extra)}")
    lines = text.count("\n")
    if lines > 500: fail(f"{p}: {lines} lines (keep under 500)")
    print(f"ok   {p} ({lines} lines, description {len(desc)} chars)")

# 2. Internal links: references/*.md, scripts/*.py and ../app-motion-design paths mentioned in markdown
pattern = re.compile(r"(?:\.\./)*(?:app-motion-design/|motion-audit/)?(?:references|scripts)/[\w.-]+\.(?:md|py)")
for dirpath, _, files in os.walk("skills"):
    for f in files:
        if not f.endswith(".md"):
            continue
        path = os.path.join(dirpath, f)
        skill_dir = os.path.join("skills", path.split(os.sep)[1])
        for ref in set(pattern.findall(open(path, encoding="utf-8").read())):
            candidates = [os.path.normpath(os.path.join(os.path.dirname(path), ref)),
                          os.path.normpath(os.path.join(skill_dir, ref)),
                          os.path.normpath(os.path.join("skills", ref.split("../")[-1]))]
            if not any(os.path.exists(c) for c in candidates):
                fail(f"{path}: broken reference {ref}")
        # bare reference file names mentioned in backticks (e.g. `gestures-physics.md`)
        for name in set(re.findall(r"`([\w-]+\.md)`", open(path, encoding="utf-8").read())):
            if name in {"SKILL.md", "AGENTS.md", "CLAUDE.md", "README.md", "report.md", "motion-audit-report.md", "ui-audit.md"}:
                continue
            found = any(os.path.exists(os.path.join("skills", s, "references", name)) for s in os.listdir("skills"))
            if not found:
                fail(f"{path}: mentions missing file {name}")

# 3. JSON manifests
for j in (".claude-plugin/plugin.json", ".claude-plugin/marketplace.json", "hooks/hooks.json"):
    try:
        json.load(open(j)); print(f"ok   {j}")
    except Exception as e:
        fail(f"{j}: {e}")

sys.exit(0 if ok else 1)
PY

python3 -I skills/app-motion-design/scripts/spring_tokens.py --token defaultSpatial >/dev/null && echo "ok   spring_tokens.py"
python3 -I skills/motion-audit/scripts/motion_scan.py skills --format json >/dev/null && echo "ok   motion_scan.py"
echo "All checks passed."
