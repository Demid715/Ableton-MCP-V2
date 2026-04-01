"""Setup script — register Ableton MCP server in Claude Code.

Usage:
    python setup_mcp.py              # Register unified server
    python setup_mcp.py --dry-run    # Show commands without executing
    python setup_mcp.py --check      # Verify registration
    python setup_mcp.py --remove     # Remove server (+ legacy names)
"""

import argparse
import shutil
import subprocess
import sys
from pathlib import Path

# Project root (where this script lives)
PROJECT_ROOT = Path(__file__).parent.resolve()
VENV_PYTHON = PROJECT_ROOT / ".venv" / ("Scripts" if sys.platform == "win32" else "bin") / ("python.exe" if sys.platform == "win32" else "python")

# Unified MCP server
SERVERS = [
    {
        "name": "ableton-mcp",
        "module": "src.server",
        "description": "Ableton MCP — DAW control + audio analysis + plugin intelligence (111 tools)",
    },
]

# Legacy server names (from when we had 3 separate servers) — cleaned up on register/remove
LEGACY_NAMES = ["ableton-control", "audio-analysis", "plugin-intelligence"]


def find_claude_cli() -> str | None:
    """Find the claude CLI binary."""
    return shutil.which("claude")


def run_command(cmd: list[str], dry_run: bool = False) -> bool:
    """Run a shell command, or print it in dry-run mode."""
    cmd_str = " ".join(cmd)
    if dry_run:
        print(f"  [DRY-RUN] {cmd_str}")
        return True

    print(f"  Running: {cmd_str}")
    try:
        result = subprocess.run(cmd, capture_output=True, text=True, timeout=30)
        if result.returncode != 0:
            print(f"  ERROR: {result.stderr.strip()}")
            return False
        if result.stdout.strip():
            print(f"  OK: {result.stdout.strip()}")
        else:
            print("  OK")
        return True
    except FileNotFoundError:
        print(f"  ERROR: Command not found: {cmd[0]}")
        return False
    except subprocess.TimeoutExpired:
        print("  ERROR: Command timed out")
        return False


def check_prerequisites() -> list[str]:
    """Check that all prerequisites are met."""
    issues = []

    # Python venv
    if not VENV_PYTHON.exists():
        issues.append(f"Virtual environment not found at {VENV_PYTHON}")

    # .env file
    env_file = PROJECT_ROOT / ".env"
    env_example = PROJECT_ROOT / ".env.example"
    if not env_file.exists():
        if env_example.exists():
            issues.append(f".env not found. Copy from .env.example:\n    cp {env_example} {env_file}")
        else:
            issues.append(".env file not found")

    # Claude CLI
    if not find_claude_cli():
        issues.append("Claude CLI ('claude') not found in PATH")

    return issues


def _remove_legacy(claude: str, dry_run: bool = False) -> None:
    """Remove legacy server names (silent, best-effort)."""
    for name in LEGACY_NAMES:
        cmd = [claude, "mcp", "remove", name]
        if dry_run:
            print(f"  [DRY-RUN] {' '.join(cmd)}")
        else:
            subprocess.run(cmd, capture_output=True, text=True, timeout=15)


def register_servers(dry_run: bool = False) -> bool:
    """Register unified MCP server in Claude Code."""
    print("\n=== Registering Ableton MCP ===\n")

    claude = find_claude_cli()
    if not claude and not dry_run:
        print("ERROR: Claude CLI not found. Install it first.")
        return False

    # Clean up legacy 3-server registrations
    print("Cleaning up legacy server names...")
    _remove_legacy(claude or "claude", dry_run)

    python_path = str(VENV_PYTHON)
    all_ok = True

    for server in SERVERS:
        print(f"\n[{server['name']}] {server['description']}")

        cmd = [
            claude or "claude",
            "mcp", "add",
            server["name"],
            "--",
            python_path, "-m", server["module"],
        ]

        if not run_command(cmd, dry_run):
            all_ok = False

    return all_ok


def remove_servers(dry_run: bool = False) -> bool:
    """Remove MCP server (+ legacy names) from Claude Code."""
    print("\n=== Removing Ableton MCP ===\n")

    claude = find_claude_cli()
    if not claude and not dry_run:
        print("ERROR: Claude CLI not found.")
        return False

    all_ok = True

    # Remove current unified server
    for server in SERVERS:
        print(f"\n[{server['name']}] Removing...")
        cmd = [claude or "claude", "mcp", "remove", server["name"]]
        if not run_command(cmd, dry_run):
            all_ok = False

    # Also remove legacy names
    print("\nCleaning up legacy names...")
    _remove_legacy(claude or "claude", dry_run)

    return all_ok


def check_registration() -> None:
    """Verify MCP servers are registered."""
    print("\n=== Checking MCP Registration ===\n")

    claude = find_claude_cli()
    if not claude:
        print("ERROR: Claude CLI not found.")
        return

    result = subprocess.run(
        [claude, "mcp", "list"],
        capture_output=True, text=True, timeout=15,
    )
    print(result.stdout if result.stdout else "(no output)")

    registered = result.stdout.lower() if result.stdout else ""
    for server in SERVERS:
        status = "✓" if server["name"] in registered else "✗"
        print(f"  {status} {server['name']}")


def create_env_if_missing() -> None:
    """Copy .env.example to .env if .env doesn't exist."""
    env_file = PROJECT_ROOT / ".env"
    env_example = PROJECT_ROOT / ".env.example"

    if env_file.exists():
        print(f"\n.env already exists at {env_file}")
        return

    if env_example.exists():
        shutil.copy2(env_example, env_file)
        print(f"\nCreated .env from .env.example at {env_file}")
        print("Edit the values to match your setup (VST paths, audio device, etc.)")
    else:
        print("\nWARNING: No .env.example found to copy.")


def main() -> None:
    parser = argparse.ArgumentParser(description="Register Ableton MCP servers in Claude Code")
    parser.add_argument("--dry-run", action="store_true", help="Show commands without executing")
    parser.add_argument("--check", action="store_true", help="Verify server registration")
    parser.add_argument("--remove", action="store_true", help="Remove all servers")
    args = parser.parse_args()

    print(f"Project root: {PROJECT_ROOT}")
    print(f"Python:       {VENV_PYTHON}")

    if args.check:
        check_registration()
        return

    if args.remove:
        remove_servers(args.dry_run)
        return

    # Pre-flight checks
    issues = check_prerequisites()
    if issues and not args.dry_run:
        print("\n=== Prerequisites Issues ===")
        for issue in issues:
            print(f"  ! {issue}")
        print("\nFix issues above before registering. Or use --dry-run to preview commands.")
        return

    # Create .env if needed
    create_env_if_missing()

    # Register servers
    ok = register_servers(args.dry_run)

    if ok:
        print("\n=== Done ===")
        print("All servers registered. Restart Claude Code to activate.")
        print("Use 'python setup_mcp.py --check' to verify.")
    else:
        print("\n=== Some errors occurred ===")
        print("Check the output above and retry.")


if __name__ == "__main__":
    main()
