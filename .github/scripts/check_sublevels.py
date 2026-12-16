#!/usr/bin/env python3
"""Check android16-6.12 branch for new sublevels.

Reports (does not update) any new sublevels found on the branch.

Usage: python check_sublevels.py
"""

import re
import subprocess
import sys
from pathlib import Path


REPO_URL = "https://gitlab.com/simonpunk/susfs4ksu.git"  # Or kernel source repo


def run_cmd(cmd: list) -> Tuple[int, str, str]:
    try:
        result = subprocess.run(cmd, capture_output=True, text=True, timeout=60)
        return result.returncode, result.stdout.strip(), result.stderr.strip()
    except subprocess.TimeoutExpired:
        return -1, "", "timeout"
    except Exception as e:
        return -1, "", str(e)


from typing import Tuple


def main():
    print("Checking android16-6.12 branch for new sublevels...\n")

    # Check SUSFS branch for any sublevel-specific commits/tags
    code, out, err = run_cmd([
        "git", "ls-remote", "--refs", "--tags",
        "https://gitlab.com/simonpunk/susfs4ksu.git"
    ])

    if code != 0:
        print(f"ERROR: Failed to fetch tags: {err}")
        sys.exit(1)

    # Look for tags matching sublevel pattern like android16-6.12.XX
    sublevel_tags = []
    for line in out.splitlines():
        if "refs/tags/" in line:
            tag = line.split()[1].replace("refs/tags/", "")
            # Match patterns like android16-6.12.69, v6.12.69-android16, etc.
            m = re.search(r'6\.12\.(\d+)', tag)
            if m:
                sublevel_tags.append((int(m.group(1)), tag))

    if sublevel_tags:
        sublevel_tags.sort()
        print(f"Found {len(sublevel_tags)} sublevel tags:")
        for sublevel, tag in sublevel_tags:
            marker = ""
            if sublevel > 69:
                marker = "  <-- NEWER than current (69)"
            print(f"  {tag} (sublevel {sublevel}){marker}")
    else:
        print("No sublevel-specific tags found.")

    # Check branch for recent commits that might indicate new sublevels
    code, out, err = run_cmd([
        "git", "ls-remote", "--heads",
        "https://gitlab.com/simonpunk/susfs4ksu.git", "refs/heads/gki-android16-6.12"
    ])

    if code == 0 and out:
        print(f"\nBranch gki-android16-6.12 exists: {out.split()[0][:12]}")
    else:
        print("\nBranch gki-android16-6.12 not found")

    print("\n✅ Check complete. (No changes made - this is a report only.)")


if __name__ == "__main__":
    main()