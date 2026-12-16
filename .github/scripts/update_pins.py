#!/usr/bin/env python3
"""Update dependency pins in commits.json by fetching latest commits.

Fetches latest from upstream repos and optionally tests patch application.

Usage:
  python update_pins.py --check          # Only check for updates
  python update_pins.py --update         # Update commits.json
  python update_pins.py --test-apply     # Test patches apply cleanly
"""

import json
import subprocess
import sys
from pathlib import Path
from typing import Dict, Tuple


REPO_ROOT = Path(__file__).parent.parent.parent
COMMITS_PATH = REPO_ROOT / ".github" / "config" / "commits.json"


def run_cmd(cmd: list, cwd: Path = None) -> Tuple[int, str, str]:
    """Run command and return (exit_code, stdout, stderr)."""
    try:
        result = subprocess.run(cmd, cwd=cwd, capture_output=True, text=True, timeout=60)
        return result.returncode, result.stdout.strip(), result.stderr.strip()
    except subprocess.TimeoutExpired:
        return -1, "", "timeout"
    except Exception as e:
        return -1, "", str(e)


def fetch_latest_commit(repo_url: str, ref: str = "HEAD") -> str:
    """Fetch latest commit SHA from remote repo."""
    code, out, err = run_cmd(["git", "ls-remote", repo_url, ref])
    if code != 0 or not out:
        raise RuntimeError(f"Failed to fetch {repo_url}@{ref}: {err}")
    return out.split()[0]


def get_pinned_commits() -> Dict:
    """Load current pinned commits."""
    return json.loads(COMMITS_PATH.read_text())


def check_susfs_update() -> Tuple[str, str]:
    """Check SUSFS for updates on gki-android16-6.12 branch."""
    repo = "https://gitlab.com/simonpunk/susfs4ksu.git"
    branch = "gki-android16-6.12"
    latest = fetch_latest_commit(repo, f"refs/heads/{branch}")
    return "susfs", latest


def check_nomount_update() -> Tuple[str, str]:
    """Check NoMount for latest release tag."""
    repo = "https://github.com/maxsteeel/nomount.git"
    # Get latest tag
    code, out, err = run_cmd(["git", "ls-remote", "--tags", repo])
    if code != 0:
        raise RuntimeError(f"Failed to fetch nomount tags: {err}")
    tags = [line.split()[1].replace("refs/tags/", "") for line in out.splitlines() if "refs/tags/v" in line]
    if not tags:
        raise RuntimeError("No nomount tags found")
    # Sort by version
    tags.sort(key=lambda x: [int(p) for p in x.lstrip("v").split(".")])
    latest_tag = tags[-1]
    # Get commit for that tag
    code, out, err = run_cmd(["git", "ls-remote", repo, f"refs/tags/{latest_tag}"])
    latest = out.split()[0]
    return "nomount", latest


def check_sukisu_nova_update() -> Tuple[str, str]:
    """Check SukiSU-Nova builtin branch."""
    repo = "https://github.com/SukiSU-Nova/SukiSU-Nova.git"
    branch = "builtin"
    latest = fetch_latest_commit(repo, f"refs/heads/{branch}")
    return "sukisu_nova", latest


def update_commits_json(updates: Dict[str, str], dry_run: bool = False) -> None:
    """Update commits.json with new pins."""
    data = get_pinned_commits()

    for key, new_sha in updates.items():
        if key == "susfs":
            data["susfs"]["gki-android16-6.12"] = new_sha
            print(f"  SUSFS: {data['susfs']['gki-android16-6.12'][:12]} -> {new_sha[:12]}")
        elif key == "nomount":
            data["nomount"]["release"] = new_sha
            print(f"  NoMount: {data['nomount']['release'][:12]} -> {new_sha[:12]}")
        elif key == "sukisu_nova":
            data["sukisu_nova"]["builtin"] = new_sha
            print(f"  SukiSU-Nova: {data['sukisu_nova']['builtin'][:12]} -> {new_sha[:12]}")

    if not dry_run:
        COMMITS_PATH.write_text(json.dumps(data, indent=2) + "\n")
        print(f"\nUpdated {COMMITS_PATH.relative_to(REPO_ROOT)}")


def test_patch_apply(susfs_sha: str) -> bool:
    """Test if SUSFS patches apply cleanly (placeholder)."""
    print("  [TEST] Patch apply test not yet implemented")
    print("  Would: clone kernel, apply SUSFS patches, verify no rejects")
    return True


def main():
    import argparse

    parser = argparse.ArgumentParser(description="Update dependency pins")
    parser.add_argument("--check", action="store_true", help="Only check for updates")
    parser.add_argument("--update", action="store_true", help="Update commits.json")
    parser.add_argument("--test-apply", action="store_true", help="Test patch application")
    parser.add_argument("--all", action="store_true", help="Check all dependencies")

    args = parser.parse_args()

    if not (args.check or args.update or args.test_apply):
        args.check = True

    print("Checking for dependency updates...\n")

    updates = {}

    try:
        name, latest = check_susfs_update()
        current = get_pinned_commits()["susfs"]["gki-android16-6.12"]
        if latest != current:
            print(f"  {name}: UPDATE AVAILABLE")
            print(f"    Current: {current[:12]}")
            print(f"    Latest:  {latest[:12]}")
            updates[name] = latest
        else:
            print(f"  {name}: up to date ({current[:12]})")
    except Exception as e:
        print(f"  susfs: ERROR - {e}")

    try:
        name, latest = check_nomount_update()
        current = get_pinned_commits()["nomount"]["release"]
        if latest != current:
            print(f"  {name}: UPDATE AVAILABLE")
            print(f"    Current: {current[:12]}")
            print(f"    Latest:  {latest[:12]}")
            updates[name] = latest
        else:
            print(f"  {name}: up to date ({current[:12]})")
    except Exception as e:
        print(f"  nomount: ERROR - {e}")

    try:
        name, latest = check_sukisu_nova_update()
        current = get_pinned_commits()["sukisu_nova"]["builtin"]
        if latest != current:
            print(f"  {name}: UPDATE AVAILABLE")
            print(f"    Current: {current[:12]}")
            print(f"    Latest:  {latest[:12]}")
            updates[name] = latest
        else:
            print(f"  {name}: up to date ({current[:12]})")
    except Exception as e:
        print(f"  sukisu_nova: ERROR - {e}")

    if args.update and updates:
        print("\nUpdating commits.json...")
        update_commits_json(updates)

    if args.test_apply:
        susfs_sha = updates.get("susfs", get_pinned_commits()["susfs"]["gki-android16-6.12"])
        print("\nTesting patch application...")
        test_patch_apply(susfs_sha)

    if not updates:
        print("\n✅ All dependencies up to date!")
    else:
        print(f"\n📦 {len(updates)} update(s) available")


if __name__ == "__main__":
    main()