#!/usr/bin/env python3
"""Adapt 50_add_susfs_in_gki-*.patch across Linux 6.12 sublevels.

Handles kernel sublevel discrepancies across Linux 6.12 (e.g., 6.12.30,
6.12.69, 6.12.92+):
  1. fs/exec.c: Removes #include <linux/dma-buf.h> context line when absent.
  2. fs/proc/task_mmu.c: Aligns vma_data_pages(vma) vs vma_pages(vma).
  3. fs/proc/task_mmu.c: For pre-6.12.92 show_smaps_rollup loops, drops the
     6.12.92+ bypass_orig_flow hunks from the patch and (with --guard-rollup)
     inserts CONFIG_KSU_SUSFS_SUS_MAP guards around smap_gather_stats() calls.
  4. fs/proc/base.c: Removes #include <linux/dma-buf.h> context line when absent.
  5. security/selinux/hooks.c: Aligns ANDROID KMI vs SECMARK context comment.

Usage:
  adapt_susfs_patch.py --patch <50_add_susfs.patch> --kernel-dir <kernel/common>
  adapt_susfs_patch.py --guard-rollup --kernel-dir <kernel/common>
"""

import argparse
import re
import sys
from pathlib import Path


def _is_old_rollup(mmu_source: str) -> bool:
    return (
        "\tvma_start = vma->vm_start;\n\tdo {\n"
        "\t\tsmap_gather_stats(vma, &mss, 0);"
    ) in mmu_source


def _drop_context_line_from_first_hunk(section: str, line_needle: str) -> tuple[str, bool]:
    hunks = re.split(r"(?=^@@ )", section, flags=re.M)
    if len(hunks) < 2 or hunks[1].count(line_needle) != 1:
        return section, False
    hunks[1] = hunks[1].replace(line_needle, "", 1)
    match = re.match(r"@@ -(\d+),(\d+) \+(\d+),(\d+) @@", hunks[1])
    if not match:
        return section, False
    old_line, old_count, new_line, new_count = map(int, match.groups())
    hunks[1] = re.sub(
        r"^@@ [^\n]+@@",
        f"@@ -{old_line},{old_count - 1} +{new_line},{new_count - 1} @@",
        hunks[1],
        count=1,
    )
    return "".join(hunks), True


def adapt_patch(patch_path: Path, kernel_dir: Path) -> None:
    if not patch_path.is_file():
        sys.exit(f"[ERROR] Patch file not found: {patch_path}")

    patch_text = patch_path.read_text(encoding="utf-8", errors="replace")
    sections = re.split(r"(?=^diff --git )", patch_text, flags=re.M)
    modified = False

    exec_path = kernel_dir / "fs" / "exec.c"
    exec_source = exec_path.read_text(encoding="utf-8", errors="replace") if exec_path.is_file() else ""

    mmu_path = kernel_dir / "fs" / "proc" / "task_mmu.c"
    mmu_source = mmu_path.read_text(encoding="utf-8", errors="replace") if mmu_path.is_file() else ""

    base_path = kernel_dir / "fs" / "proc" / "base.c"
    base_source = base_path.read_text(encoding="utf-8", errors="replace") if base_path.is_file() else ""

    hooks_path = kernel_dir / "security" / "selinux" / "hooks.c"
    hooks_source = hooks_path.read_text(encoding="utf-8", errors="replace") if hooks_path.is_file() else ""

    for index, section in enumerate(sections):
        if section.startswith("diff --git a/fs/exec.c "):
            if exec_source and "#include <linux/dma-buf.h>" not in exec_source:
                updated, changed = _drop_context_line_from_first_hunk(
                    section, " #include <linux/dma-buf.h>\n"
                )
                if changed:
                    print("[INFO] fs/exec.c lacks <linux/dma-buf.h>; adapted hunk #1")
                    sections[index] = updated
                    modified = True

        elif section.startswith("diff --git a/fs/proc/task_mmu.c "):
            if mmu_source:
                if "if (!vma_pages(vma))" in mmu_source and " \tif (!vma_data_pages(vma))\n" in section:
                    print("[INFO] fs/proc/task_mmu.c uses vma_pages(); adapting show_smap hunk")
                    section = section.replace(
                        " \tif (!vma_data_pages(vma))\n",
                        " \tif (!vma_pages(vma))\n",
                        1,
                    )
                    modified = True
                elif "if (!vma_data_pages(vma))" in mmu_source and " \tif (!vma_pages(vma))\n" in section:
                    print("[INFO] fs/proc/task_mmu.c uses vma_data_pages(); adapting show_smap hunk")
                    section = section.replace(
                        " \tif (!vma_pages(vma))\n",
                        " \tif (!vma_data_pages(vma))\n",
                        1,
                    )
                    modified = True

                if _is_old_rollup(mmu_source):
                    hunks = re.split(r"(?=^@@ )", section, flags=re.M)
                    discarded = [
                        h
                        for h in hunks[1:]
                        if "show_smaps_rollup" in h.split("\n", 1)[0]
                        and ("goto bypass_orig_flow;\n" in h or "\n+bypass_orig_flow:\n" in h)
                    ]
                    if discarded:
                        print(
                            f"[INFO] fs/proc/task_mmu.c has pre-92 show_smaps_rollup; "
                            f"stripped {len(discarded)} incompatible rollup hunk(s)"
                        )
                        section = "".join(h for h in hunks if h not in discarded)
                        modified = True

                sections[index] = section

        elif section.startswith("diff --git a/fs/proc/base.c "):
            if base_source and "<linux/dma-buf.h>" not in base_source:
                updated, changed = _drop_context_line_from_first_hunk(
                    section, " #include <linux/dma-buf.h>\n"
                )
                if changed:
                    print("[INFO] fs/proc/base.c lacks <linux/dma-buf.h>; adapted hunk #1")
                    sections[index] = updated
                    modified = True

        elif section.startswith("diff --git a/security/selinux/hooks.c "):
            patch_hooks_ctx = (
                " /*\n"
                "  * ANDROID: selinux_state is part of the KMI, and backporting capabilities into"
            )
            if (
                hooks_source
                and "ANDROID: selinux_state is part of the KMI" not in hooks_source
                and patch_hooks_ctx in section
                and "/* SECMARK reference count */" in hooks_source
            ):
                print("[INFO] security/selinux/hooks.c uses SECMARK comment; adapted context")
                sections[index] = section.replace(
                    patch_hooks_ctx,
                    " /* SECMARK reference count */\n static atomic_t selinux_secmark_refcount = ATOMIC_INIT(0);",
                )
                modified = True

    if modified:
        patch_path.write_text("".join(sections), encoding="utf-8")
        print(f"[SUCCESS] Adapted SUSFS patch: {patch_path}")
    else:
        print("[INFO] SUSFS patch already matches kernel source tree; no adaptation needed.")


def guard_old_rollup(kernel_dir: Path) -> None:
    mmu_path = kernel_dir / "fs" / "proc" / "task_mmu.c"
    if not mmu_path.is_file():
        return
    mmu_source = mmu_path.read_text(encoding="utf-8", errors="replace")
    if not _is_old_rollup(mmu_source):
        print("[INFO] show_smaps_rollup uses post-92 layout; no pre-92 rollup guard needed.")
        return

    start = mmu_source.index("static int show_smaps_rollup(")
    end = mmu_source.index("\nstatic const struct seq_operations proc_pid_smaps_op", start)
    rollup = mmu_source[start:end]

    if "SUSFS_IS_INODE_SUS_MAP" in rollup:
        print("[INFO] pre-92 show_smaps_rollup already guarded for CONFIG_KSU_SUSFS_SUS_MAP.")
        return

    call = re.compile(
        r"(?m)^(\t+)smap_gather_stats\(vma, &mss, (0|last_vma_end)\);$"
    )
    matches = call.findall(rollup)
    if len(matches) != 3:
        sys.exit(f"[ERROR] Expected 3 pre-refactor smap_gather_stats calls, found {len(matches)}")

    def guarded(match: re.Match) -> str:
        indent, offset = match.groups()
        return (
            "#ifdef CONFIG_KSU_SUSFS_SUS_MAP\n"
            f"{indent}if (!vma->vm_file || "
            "!(SUSFS_IS_INODE_SUS_MAP(file_inode(vma->vm_file))))\n"
            "#endif\n"
            f"{indent}\tsmap_gather_stats(vma, &mss, {offset});"
        )

    rollup = call.sub(guarded, rollup)
    mmu_path.write_text(mmu_source[:start] + rollup + mmu_source[end:], encoding="utf-8")
    print("[SUCCESS] Guarded pre-92 show_smaps_rollup calls with CONFIG_KSU_SUSFS_SUS_MAP.")


def main() -> None:
    parser = argparse.ArgumentParser(description="Adapt SUSFS patch to target kernel sublevel.")
    parser.add_argument("--patch", help="Path to 50_add_susfs_in_gki-*.patch")
    parser.add_argument("--kernel-dir", default=".", help="Path to kernel source root (e.g. kernel/common)")
    parser.add_argument(
        "--guard-rollup",
        action="store_true",
        help="Post-patch step: guard pre-6.12.92 show_smaps_rollup calls in fs/proc/task_mmu.c",
    )
    args = parser.parse_args()

    kernel_dir = Path(args.kernel_dir)
    if not kernel_dir.is_dir():
        sys.exit(f"[ERROR] Kernel directory not found: {kernel_dir}")

    if args.guard_rollup:
        guard_old_rollup(kernel_dir)
    elif args.patch:
        adapt_patch(Path(args.patch), kernel_dir)
    else:
        parser.error("either --patch or --guard-rollup is required")


if __name__ == "__main__":
    main()
