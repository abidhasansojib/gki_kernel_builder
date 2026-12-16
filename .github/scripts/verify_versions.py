#!/usr/bin/env python3
"""Verify all version references match the central kernel_version.json.

Run in CI to catch drift early.

Usage: python verify_versions.py
Exit code 0 = all match, 1 = mismatches found
"""

import json
import re
import sys
from pathlib import Path
from typing import Dict, List, Tuple


REPO_ROOT = Path(__file__).parent.parent.parent
CONFIG_PATH = REPO_ROOT / ".github" / "config" / "kernel_version.json"


def load_config() -> Dict:
    return json.loads(CONFIG_PATH.read_text())


def check_file(path: Path, patterns: List[Tuple[str, str]]) -> List[str]:
    """Check a file for expected version patterns.

    patterns: list of (description, regex) where regex should match exactly once
    Returns list of error messages.
    """
    if not path.exists():
        return [f"File not found: {path.relative_to(REPO_ROOT)}"]

    text = path.read_text()
    errors = []

    for desc, pattern in patterns:
        matches = list(re.finditer(pattern, text))
        if not matches:
            errors.append(f"  {path.relative_to(REPO_ROOT)}: MISSING '{desc}' (pattern: {pattern})")
        elif len(matches) > 1:
            errors.append(f"  {path.relative_to(REPO_ROOT)}: MULTIPLE ({len(matches)}) '{desc}' matches")

    return errors


def main() -> int:
    config = load_config()
    sublevel = config["sublevel"]
    patch = config["os_patch_level"]
    full = config["full_version"]
    tag = config["release_tag_prefix"]
    kernel_ver = config["kernel_version"]

    print(f"Verifying against: sublevel={sublevel}, patch={patch}, full={full}")

    all_errors = []

    # 1. README.md
    all_errors += check_file(REPO_ROOT / "README.md", [
        ("Kernel badge", rf'Kernel-{kernel_ver}\.{sublevel}-red'),
        ("Version string", rf'`{full}`, `{patch}`'),
    ])

    # 2. AGENTS.md
    all_errors += check_file(REPO_ROOT / "AGENTS.md", [
        ("Target kernel", rf'Target Kernel:\*\* Android 16 GKI \(`{full}`, Sublevel `{sublevel}`, OS Patch Level `{patch}`\)'),
    ])

    # 3. docs/ROOT_VARIANTS.md
    all_errors += check_file(REPO_ROOT / "docs" / "ROOT_VARIANTS.md", [
        ("Header", rf'Android 16 - {kernel_ver}\.{sublevel}'),
        ("Target description", rf'Kernel {kernel_ver}\.{sublevel} / {patch}'),
    ])

    # 4. build-kernel.yml
    build_yml = REPO_ROOT / ".github" / "workflows" / "build-kernel.yml"
    if build_yml.exists():
        text = build_yml.read_text()
        year, month = patch.split("-")
        checks = [
            (rf'SUBLEVEL: "{re.escape(sublevel)}"', "SUBLEVEL env"),
            (rf'OS_PATCH_LEVEL: "{re.escape(patch)}"', "OS_PATCH_LEVEL env"),
            (rf'os_patch_level: "{re.escape(patch)}"', "os_patch_level input"),
            (rf'sublevel: "{re.escape(sublevel)}"', "sublevel step input"),
            (rf'FIXED_BUILD_DATE="{year}-{month}-\d{{2}} 04:20:00 UTC"', "FIXED_BUILD_DATE"),
            (rf'tag_name: "{re.escape(tag)}-\$\{{\{{ github\.run_number \}}\}}"', "tag_name"),
            (rf"Android 16 GKI Kernel \(\\?`{re.escape(full)}\\?`, \\?`{re.escape(patch)}\\?`\)", "Release body"),
            (rf"- \*\*Kernel Version:\*\* {re.escape(full)}", "Build summary kernel"),
            (rf"- \*\*OS Patch Level:\*\* {re.escape(patch)}", "Build summary patch"),
        ]
        for pattern, desc in checks:
            if not re.search(pattern, text):
                all_errors.append(f"  build-kernel.yml: MISSING '{desc}'")

    # 5. kernel-fixes/action.yml
    kf = REPO_ROOT / ".github" / "actions" / "kernel-fixes" / "action.yml"
    if kf.exists():
        text = kf.read_text()
        if f'Android 16 ({kernel_ver}.{sublevel}) compatibility validated' not in text:
            all_errors.append("  kernel-fixes/action.yml: MISSING summary version")

    # 6. action.yml defaults
    action_files = [
        ".github/actions/kernel-fixes/action.yml",
        ".github/actions/download-kernel/action.yml",
        ".github/actions/setup-build-environment/action.yml",
        ".github/actions/extract-sublevel-file-name/action.yml",
        ".github/actions/susfs/action.yml",
        ".github/actions/networking/action.yml",
        ".github/actions/ntsync/action.yml",
        ".github/actions/btf/action.yml",
        ".github/actions/droidspaces/action.yml",
        ".github/actions/apply-kernel-branding/action.yml",
        ".github/actions/misc/action.yml",
        ".github/actions/cache-setup/action.yml",
    ]

    for rel in action_files:
        path = REPO_ROOT / rel
        if path.exists():
            text = path.read_text()
            if f"default: '{sublevel}'" not in text and f'default: "{sublevel}"' not in text and 'sublevel:' in text:
                all_errors.append(f"  {rel}: sublevel default not {sublevel}")
            if f"default: '{patch}'" not in text and f'default: "{patch}"' not in text and 'os_patch_level:' in text:
                all_errors.append(f"  {rel}: os_patch_level default not {patch}")

    # 7. android16-6.12.json has the sublevel entry, and commits.json has pins
    sublevels_cfg = REPO_ROOT / ".github" / "config" / f"{config['version_string']}.json"
    if sublevels_cfg.exists():
        data = json.loads(sublevels_cfg.read_text())
        found = any(e.get("sublevel") == sublevel and e.get("date") == patch and not e.get("disabled") for e in data.get("include", []))
        if not found:
            all_errors.append(f"  {sublevels_cfg.name}: missing active entry for sublevel {sublevel} / {patch}")
    else:
        all_errors.append(f"  {sublevels_cfg.relative_to(REPO_ROOT)}: file not found")

    commits = REPO_ROOT / ".github" / "config" / "commits.json"
    if commits.exists():
        cdata = json.loads(commits.read_text())
        for req_key in ("sukisu_nova", "susfs", "nomount"):
            if req_key not in cdata:
                all_errors.append(f"  commits.json: missing pin section '{req_key}'")
    else:
        all_errors.append("  .github/config/commits.json: file not found")

    if all_errors:
        print("\n❌ VERSION MISMATCHES FOUND:")
        for e in all_errors:
            print(e)
        return 1
    else:
        print("\n✅ All version references match!")
        return 0


if __name__ == "__main__":
    sys.exit(main())