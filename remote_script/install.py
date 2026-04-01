"""
Install AbletonMCP Remote Script into Ableton Live's MIDI Remote Scripts folder.

Usage:
    python remote_script/install.py

Creates a directory junction (symlink) from the Ableton Remote Scripts folder
to the AbletonMCP folder in this repo. This way, edits to the remote script
are immediately reflected in Ableton (after reload).
"""

import os
import sys
import subprocess
import shutil

# Source: our forked remote script
SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
SOURCE = os.path.join(SCRIPT_DIR, "AbletonMCP")

# Target: Ableton's MIDI Remote Scripts folder
REMOTE_SCRIPTS_PATHS = [
    r"C:\ProgramData\Ableton\Live 11 Suite\Resources\MIDI Remote Scripts",
    r"C:\ProgramData\Ableton\Live 11 Standard\Resources\MIDI Remote Scripts",
    r"C:\ProgramData\Ableton\Live 11 Intro\Resources\MIDI Remote Scripts",
]

def find_remote_scripts_dir() -> str:
    for path in REMOTE_SCRIPTS_PATHS:
        if os.path.isdir(path):
            return path
    raise FileNotFoundError(
        "Could not find Ableton MIDI Remote Scripts directory. "
        "Checked: %s" % ", ".join(REMOTE_SCRIPTS_PATHS)
    )

def install():
    remote_scripts = find_remote_scripts_dir()
    target = os.path.join(remote_scripts, "AbletonMCP")

    print(f"Source: {SOURCE}")
    print(f"Target: {target}")

    if os.path.exists(target):
        if os.path.islink(target) or os.path.isdir(target):
            print(f"AbletonMCP already exists at {target}")
            response = input("Remove and reinstall? [y/N]: ").strip().lower()
            if response != "y":
                print("Aborted.")
                return
            if os.path.islink(target) or os.path.isdir(target):
                # On Windows, junction points are removed with rmdir
                subprocess.run(["cmd", "/c", "rmdir", target], check=True)
                print(f"Removed existing: {target}")

    # Create directory junction (Windows symlink for directories)
    subprocess.run(
        ["cmd", "/c", "mklink", "/J", target, SOURCE],
        check=True
    )
    print(f"Created junction: {target} -> {SOURCE}")
    print()
    print("Installation complete!")
    print("Next steps:")
    print("  1. Restart Ableton Live (or use /live/api/reload)")
    print("  2. Go to Preferences -> Link/Tempo/MIDI -> Control Surface")
    print("  3. Select 'AbletonMCP' from the dropdown")
    print("  4. AbletonMCP will listen on port 11000, respond on 11001")

if __name__ == "__main__":
    install()
