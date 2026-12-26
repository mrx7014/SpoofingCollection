#!/usr/bin/env python3
"""Move every *-Spoofer folder into devices/ and fix the paths. Safe to run more than once."""
import pathlib, re, shutil, subprocess, sys

ROOT = pathlib.Path(__file__).resolve().parent.parent
DEVICES = ROOT / "devices"
DEVICES.mkdir(exist_ok=True)

for folder in sorted(ROOT.glob("*-Spoofer")):
    shutil.copytree(folder, DEVICES / folder.name, dirs_exist_ok=True)
    shutil.rmtree(folder)
    print("moved", folder.name)

def patch(name, pattern, repl):
    path = ROOT / name
    path.write_text(re.sub(pattern, repl, path.read_text()))

patch("tools/generate.py", r"ROOT / TEMPLATE\b", 'ROOT / "devices" / TEMPLATE')
patch("tools/generate.py", r"ROOT / folder\b", 'ROOT / "devices" / folder')
patch("tools/generate.py", r'ROOT / "S26Ultra-Spoofer/', 'ROOT / "devices/S26Ultra-Spoofer/')
patch("tools/generate.py", r'f"\| `\{f\}` \|', 'f"| [`{f}`](devices/{f}) |')
patch("README.md", r"(?m)^<Device>-Spoofer/$", "devices/<Device>-Spoofer/")

# Docker files are not used here; delete them if an upstream sync brings them back
for name in ("docker-compose.redroid.yml", "docker-compose.web.yml", "web",
             "tools/redroid", "tools/redroid.sh"):
    target = ROOT / name
    if target.is_dir():
        shutil.rmtree(target)
    else:
        target.unlink(missing_ok=True)

for script in ("tools/generate.py",):
    subprocess.run([sys.executable, str(ROOT / script)], check=True)
