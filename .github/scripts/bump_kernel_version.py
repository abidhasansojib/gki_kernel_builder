#!/usr/bin/env python3
"""Bump kernel version across all project files.

Single source of truth: .github/config/kernel_version.json
Updates all hardcoded references automatically.

Usage:
  python bump_kernel_version.py --sublevel 69 --patch 2026-03
  python bump_kernel_version.py --config .github/config/kernel_version.json
"""

import json
import re
import sys
from pathlib import Path
from typing import Dict, Any


REPO_ROOT = Path(__file__).parent.parent.parent


def load_config(config_path: Path) -> Dict[str, Any]:
    """Load kernel version config."""
    return json.loads(config_path.read_text())


def save_config(config_path: Path, config: Dict[str, Any]) -> None:
    """Save kernel version config."""
    config_path.write_text(json.dumps(config, indent=2) + "\n")


def derive_fields(config: Dict[str, Any]) -> Dict[str, Any]:
    """Derive computed fields from base config."""
    return {
        "full_version": f"{config['kernel_version']}.{config['sublevel']}-{config['android_version']}",
        "release_tag_prefix": f"v{config['kernel_version']}.{config['sublevel']}-{config['android_version']}",
    }


def update_sublevels_json(config: Dict[str, Any]) -> None:
    """Update .github/config/<version_string>.json with new sublevel."""
    path = REPO_ROOT / ".github" / "config" / f"{config['version_string']}.json"
    data = json.loads(path.read_text())

    # Find and update the matching sublevel entry, or add new one
    found = False
    for entry in data["include"]:
        if entry.get("sublevel") == config["sublevel"]:
            entry["date"] = config["os_patch_level"]
            entry.pop("disabled", None)
            found = True
            break

    if not found:
        data["include"].append({
            "sublevel": config["sublevel"],
            "date": config["os_patch_level"]
        })

    # Sort by sublevel (X goes to end)
    def sort_key(e):
        try:
            return int(e["sublevel"])
        except ValueError:
            return 9999

    data["include"].sort(key=sort_key)
    path.write_text(json.dumps(data, indent=2) + "\n")
    print(f"  Updated {path.relative_to(REPO_ROOT)}")


def update_readme(config: Dict[str, Any]) -> None:
    """Update README.md version badges and description."""
    path = REPO_ROOT / "README.md"
    text = path.read_text()

    # Update kernel badge
    text = re.sub(
        r'\[!\[Linux\]\(https://img\.shields\.io/badge/Kernel-6\.12\.\d+-red\)',
        f'[![Linux](https://img.shields.io/badge/Kernel-{config["kernel_version"]}.{config["sublevel"]}-red)',
        text
    )

    # Update version string in description
    text = re.sub(
        r'`6\.12\.\d+-android16`, `\d{4}-\d{2}`',
        f'`{config["full_version"]}`, `{config["os_patch_level"]}`',
        text
    )

    path.write_text(text)
    print(f"  Updated {path.relative_to(REPO_ROOT)}")


def update_agents_md(config: Dict[str, Any]) -> None:
    """Update AGENTS.md target kernel."""
    path = REPO_ROOT / "AGENTS.md"
    text = path.read_text()

    text = re.sub(
        r'\*\*Target Kernel:\*\* Android 16 GKI \(`6\.12\.\d+-android16`, Sublevel `\d+`, OS Patch Level `\d{4}-\d{2}`\)',
        f'**Target Kernel:** Android 16 GKI (`{config["full_version"]}`, Sublevel `{config["sublevel"]}`, OS Patch Level `{config["os_patch_level"]}`)',
        text
    )

    path.write_text(text)
    print(f"  Updated {path.relative_to(REPO_ROOT)}")


def update_root_variants(config: Dict[str, Any]) -> None:
    """Update docs/ROOT_VARIANTS.md header."""
    path = REPO_ROOT / "docs" / "ROOT_VARIANTS.md"
    text = path.read_text()

    text = re.sub(
        r'# GKI Root, Stealth, & NetHunter Variants \(Android 16 - 6\.12\.\d+\)',
        f'# GKI Root, Stealth, & NetHunter Variants (Android 16 - {config["kernel_version"]}.{config["sublevel"]})',
        text
    )

    text = re.sub(
        r'Android 16 GKI \(Kernel 6\.12\.\d+ / \d{4}-\d{2}\)',
        f'Android 16 GKI (Kernel {config["kernel_version"]}.{config["sublevel"]} / {config["os_patch_level"]})',
        text
    )

    path.write_text(text)
    print(f"  Updated {path.relative_to(REPO_ROOT)}")


def update_build_workflow(config: Dict[str, Any]) -> None:
    """Update .github/workflows/build-kernel.yml version references."""
    path = REPO_ROOT / ".github" / "workflows" / "build-kernel.yml"
    text = path.read_text()

    # SUBLEVEL env
    text = re.sub(r'SUBLEVEL: "\d+"', f'SUBLEVEL: "{config["sublevel"]}"', text)
    # sublevel step inputs
    text = re.sub(r'sublevel: "\d+"', f'sublevel: "{config["sublevel"]}"', text)
    # OS_PATCH_LEVEL env
    text = re.sub(r'OS_PATCH_LEVEL: "\d{4}-\d{2}"', f'OS_PATCH_LEVEL: "{config["os_patch_level"]}"', text)
    # os_patch_level inputs
    text = re.sub(r'os_patch_level: "\d{4}-\d{2}"', f'os_patch_level: "{config["os_patch_level"]}"', text)
    # FIXED_BUILD_DATE (use first day of patch month)
    year, month = config["os_patch_level"].split("-")
    text = re.sub(
        r'FIXED_BUILD_DATE="\d{4}-\d{2}-\d{2} \d{2}:\d{2}:\d{2} UTC"',
        f'FIXED_BUILD_DATE="{year}-{month}-01 04:20:00 UTC"',
        text
    )
    # tag_name
    text = re.sub(
        r'tag_name: "v6\.12\.\d+-android16-\$\{\{? github\.run_number \}\}"',
        f'tag_name: "{config["release_tag_prefix"]}-${{{{ github.run_number }}}}"',
        text
    )
    # Release body
    text = re.sub(
        r'echo "## Android 16 GKI Kernel \(\\`6\.12\.\d+-android16\\`, \\`\d{4}-\d{2}\\`\)"',
        f'echo "## Android 16 GKI Kernel (\\`{config["full_version"]}\\`, \\`{config["os_patch_level"]}\\`)"',
        text
    )
    # Build summary display
    text = re.sub(
        r'- \*\*Kernel Version:\*\* 6\.12\.\d+-android16',
        f'- **Kernel Version:** {config["full_version"]}',
        text
    )
    text = re.sub(
        r'- \*\*OS Patch Level:\*\* \d{4}-\d{2}',
        f'- **OS Patch Level:** {config["os_patch_level"]}',
        text
    )

    path.write_text(text)
    print(f"  Updated {path.relative_to(REPO_ROOT)}")


def update_action_defaults(config: Dict[str, Any]) -> None:
    """Update default values in action.yml files."""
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

    for rel_path in action_files:
        path = REPO_ROOT / rel_path
        if not path.exists():
            continue
        text = path.read_text()
        changed = False

        # Update sublevel default (preserve single vs double quotes)
        new_text = re.sub(
            r"(sublevel:\s*\n(?:[^\n]*\n){0,3}?\s*default:\s*)(['\"])\d+\2",
            lambda m: f"{m.group(1)}{m.group(2)}{config['sublevel']}{m.group(2)}",
            text,
        )
        if new_text != text:
            changed = True
            text = new_text

        # Update os_patch_level default (preserve single vs double quotes)
        new_text = re.sub(
            r"(os_patch_level:\s*\n(?:[^\n]*\n){0,3}?\s*default:\s*)(['\"])\d{4}-\d{2}\2",
            lambda m: f"{m.group(1)}{m.group(2)}{config['os_patch_level']}{m.group(2)}",
            text,
        )
        if new_text != text:
            changed = True
            text = new_text

        if changed:
            path.write_text(text)
            print(f"  Updated {rel_path}")


def update_kernel_fixes_summary(config: Dict[str, Any]) -> None:
    """Update kernel-fixes action summary text."""
    path = REPO_ROOT / ".github" / "actions" / "kernel-fixes" / "action.yml"
    if not path.exists():
        return
    text = path.read_text()

    text = re.sub(
        r'Android 16 \(6\.12\.\d+\) compatibility validated',
        f'Android 16 ({config["kernel_version"]}.{config["sublevel"]}) compatibility validated',
        text
    )

    path.write_text(text)
    print(f"  Updated {path.relative_to(REPO_ROOT)}")


def main():
    import argparse

    parser = argparse.ArgumentParser(description="Bump kernel version across project")
    parser.add_argument("--sublevel", help="Kernel sublevel (e.g., 69)")
    parser.add_argument("--patch", help="OS patch level (e.g., 2026-03)")
    parser.add_argument("--config", default=".github/config/kernel_version.json", help="Config file path")
    parser.add_argument("--dry-run", action="store_true", help="Show what would change without writing")

    args = parser.parse_args()

    config_path = REPO_ROOT / args.config
    config = load_config(config_path)

    if args.sublevel:
        config["sublevel"] = args.sublevel
    if args.patch:
        config["os_patch_level"] = args.patch

    # Derive computed fields
    config.update(derive_fields(config))

    if not args.dry_run:
        save_config(config_path, config)
        print(f"Updated {config_path.relative_to(REPO_ROOT)}")

    print("\nApplying version updates...")
    if not args.dry_run:
        update_sublevels_json(config)
        update_readme(config)
        update_agents_md(config)
        update_root_variants(config)
        update_build_workflow(config)
        update_action_defaults(config)
        update_kernel_fixes_summary(config)
    else:
        print("  [DRY RUN] Would update:")
        print(f"   - .github/config/{config['version_string']}.json")
        print("   - README.md")
        print("   - AGENTS.md")
        print("   - docs/ROOT_VARIANTS.md")
        print("   - .github/workflows/build-kernel.yml")
        print("   - action.yml defaults (12 files)")
        print("   - .github/actions/kernel-fixes/action.yml")

    print("\nDone!")


if __name__ == "__main__":
    main()