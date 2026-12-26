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
patch("tools/redroid.sh", r'(?<!devices/)\$DEV/LSPosed', 'devices/$DEV/LSPosed')
patch("tools/redroid/generate_compose.py", r"module_dir = name\b", 'module_dir = f"devices/{name}"')
patch("tools/redroid/README.md", r"(?<!devices/)<Device>-Spoofer/Module", "devices/<Device>-Spoofer/Module")
patch("README.md", r"(?m)^<Device>-Spoofer/$", "devices/<Device>-Spoofer/")

for script in ("tools/generate.py", "tools/redroid/generate_compose.py"):
    subprocess.run([sys.executable, str(ROOT / script)], check=True)
