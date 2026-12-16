# 🤖 AGENTS.md — Developer & AI Agent Guide

## 📌 Project Overview & Architecture
* **Project Name:** `gki_kernel_builder`
* **Target Kernel:** Android 16 GKI (`6.12.69-android16`, Sublevel `69`, OS Patch Level `2026-03`)
* **Primary Build Platform:** **GitHub Actions CI/CD** &mdash; *Notice: The developer's local environment/device does NOT have local compilation toolchains (no Bazel, Clang, or AOSP cross-compilers). All kernel compilation, toolchains, and module packaging are strictly orchestrated in the cloud via GitHub Actions workflows.*
* **Primary Tested Device:** Redmi Note 14 4G (`tanzanite`) on Xiaomi HyperOS 4 (Android 17, `android16-6.12` GKI kernel).

---

## ⚡ Flashing Architecture: Default Vendor Module Version Bypass
> [!IMPORTANT]
> **Vendor Module Version-Check Bypass Baked In:**
> Modern OEM skins (especially Xiaomi HyperOS 4, Samsung OneUI, etc.) enforce strict kernel module CRC and sublevel version verification against OEM vendor modules on boot. 
> In this project, the **kernel version-check bypass hack (`bad_version: return 1;`) is applied automatically by default** during compilation.
>
> **How It Works:**
> 1. The build pipeline generates a single, fully bypassed kernel binary: `Image`.
> 2. `Image` is packaged directly into **`*-AnyKernel3.zip`**.
> 3. Flashing in **[Kernel Flasher](https://github.com/fatalcoder524/KernelFlasher/releases)** or Recovery flashes directly without requiring dual images or interactive volume button prompts.

---

## 🛠️ Comprehensive Feature Implementations

### 1. Root Implementation: SukiSU-Nova (formerly SukiSU-Ultra) Exclusively
The project exclusively uses **SukiSU-Nova** (`https://github.com/SukiSU-Nova/SukiSU-Nova`) as its kernel root implementation (KernelSU-Next and ReSukiSU removed; no selection menu required):
* **SukiSU-Nova (`nova` / `sukisu-nova`):**
  * Cloned from upstream `SukiSU-Nova/SukiSU-Nova` official in-tree `builtin` branch (with automatic fallback/adaptation for `main`).
  * Native SUSFS v2.4.0 compatibility, `ksu_handle_sys_reboot` command dispatcher (`magic2 == SUSFS_MAGIC`), and symbol linkage.
  * Native Kernel Patch Module (KPM) engine (`CONFIG_KPM=y`, `CONFIG_KALLSYMS=y`, `CONFIG_KALLSYMS_ALL=y`) enabling extension features and runtime module loading.
  * Direct `arm64-v8a` manager APK (`SukiSU_Nova_*-arm64-v8a-release.apk`, package `com.sukisu.nova`) fetching via `fetch-root-managers`.
  * Complete support for both "kpm" and "susfs" under Manager -> "Extension features".

### 2. Stealth & Root Hiding Stack
* **SUSFS v2.4.0:**
  * In-tree kernel patches applied to `fs/`, `kernel/`, and `security/` for kernel-level mount isolation, process masking, `sus_path_uid_filter`, `priority_uid_filter`, SELinux `inode_setxattr` hooks, and symbol hiding. Pinned to verified commit `9b0b13f069673b9b07b713a5c66977de4d62b175`.
  * **Unconditional Open Redirect:** `CONFIG_KSU_SUSFS_OPEN_REDIRECT=y` is always enabled, ensuring path redirection works seamlessly alongside NoMount.
* **NoMount v2.3.1 VFS Redirection Metamodule:**
  * Kernel source pinned to official release tag commit `dcd77d03e9912f397a586d7da81694d1628f170e` (`v2.3.1`) so the built-in kernel driver (`CONFIG_NOMOUNT=y`) matches the official release ABI.
  * Automatically fetches the official prebuilt, LTO/sstrip-optimized, esbuild-minified release ZIP (`NoMount-v2.3.1-release-785.zip`) from `maxsteeel/nomount/releases/latest` via `nomount-metamodule/action.yml`, eliminating the separate Zig compilation job.
* **Scoped-Storage Unicode Path Filter (`unicode_scoped_6.12.patch`):**
  * Hooks `openat`, `openat2`, `faccessat2`, and `newfstatat` via `include/linux/ucpath.h` (`uc_path_check()`) to strip zero-width/bidi formatting characters and prevent unauthorized `/storage/emulated/<user>/Android/{data,obb}` access over FUSE mounts while preserving emoji filenames.

### 3. Automated Root Manager App Fetching
* **`fetch-root-managers` Action & `managers.yml` Workflow:**
  * Automatically fetches the official SukiSU-Ultra manager APK during the kernel build or via standalone dispatch workflow.
  * Uploads the manager APK artifact directly alongside build releases.

### 4. Kali NetHunter & Penetration Testing Stack
* **BadUSB / Rubber Ducky HID:**
  * Enabled native ConfigFS USB gadget keyboard (`/dev/hidg1`) and mouse (`/dev/hidg2`) emulation for DuckHunter and mobile penetration testing payloads.
* **75+ Modular Wireless WiFi Drivers (`=m`):**
  * **Realtek:** `rtw88` (8822bu, 8822cu, 8821cu, 8723du), `rtl8xxxu` (8188eus, 8192eu), `rtl8187`.
  * **Atheros:** `ath9k_htc` (AR9271 / TP-Link WN722N v1), `carl9170`.
  * **MediaTek / Ralink:** `mt76x2u` (Alfa AWUS036ACM), `mt76x0u` (Alfa AWUS036ACHM), `mt7601u`, `rt2800usb` (Alfa AWUS036NH / RT3070).
* **Software Defined Radio (SDR):**
  * RTL-SDR / RTL2832U (`dvb_usb_rtl28xxu`, `rtl2832_sdr`), HackRF One (`hackrf.ko`), AirSpy (`airspy.ko`), Mirics (`msi2500.ko`).
* **Automotive & Hardware Hacking:**
  * SocketCAN framework (`can.ko`, `can-raw.ko`, `can-bcm.ko`, `vcan.ko`, `slcan.ko`, `peak_usb.ko`, `kvaser_usb.ko`, `ems_usb.ko`).
  * USB Serial dongles: FTDI (`ftdi_sio.ko`), WCH (`ch341.ko`), Silicon Labs (`cp210x.ko`), Prolific (`pl2303.ko`), CDC-ACM.
* **Bluetooth Attacks:**
  * USB Bluetooth dongles via `btusb.ko` with RFCOMM TTY (`rfcomm.ko`), BNEP, and HIDP.
* **Integrated Material 3 WebUI Dashboard & Action Launcher:**
  * **Module Staging:** `webroot/index.html` (embedded within `Nethunter-Wireless-Modules.zip`).
  * **4 Streamlined Modules:** Network, Drivers, Memory, and Logs.
  * **Root Bridge Execution:** Supports KernelSU-Next (`window.ksu`), SukiSU-Ultra, and ReSukiSU (`window.suki`). Automatically falls back to safe read-only preview mode when opened in standard web browsers.
  * **Zero Fake Telemetry:** Fully dynamic real-time parsing from kernel filesystems:
    * Available TCP algorithms dynamically queried from `/proc/sys/net/ipv4/tcp_available_congestion_control`.
    * True RAM usage calculated dynamically via $\text{Used} = \text{MemTotal} - \text{MemAvailable}$ from `/proc/meminfo`.
    * MGLRU capabilities inspected from `/sys/kernel/mm/lru_gen/enabled` (with one-tap `0x0007` locking).
    * ZRAM compression algorithm and disk size extracted directly from `/sys/block/zram0/`.
  * **Driver Manager:** Dynamic category filtering, multi-tier dependency auto-loading from `lkm/`, and safe reverse-order driver unbinding.
  * **Subsystem Reset Buttons:** One-tap Reset buttons to restore network, driver, and memory parameters back to kernel defaults.
  * **Testing Mirror & Recovery Resilience:** Automatically synced to internal storage during development/testing (`customize.sh` and `service.sh`) for inspection, while end users interact natively through the root manager's built-in WebUI.
  * **Safe Action Launcher (`action.sh`):** Launches the WebUI avoiding Android cross-app `ERR_ACCESS_DENIED` errors from `/data/adb`.
* **Single-Storage Packaging (`Nethunter-Wireless-Modules.zip`):**
  * Module ID: `nethunter_wireless_modules` | Name: `Nethunter Wireless,HID Driver & Modules` | Author: `abidhasansojib`.
  * Packaged in a lightweight single `lkm/` storage directory and firmware in `system/etc/firmware/` (canonical path for Android `ueventd` without vendor partition collisions).
  * `post-fs-data.sh`: Fast, non-blocking early node and device permission setup (`/dev/net/tun`, `/dev/uhid`, etc.).
  * `service.sh`: Orderly driver loader in late boot (core dependencies first, then peripheral drivers), enforces BBR3, MGLRU, `schedutil`, and syncs WebUI.

### 5. Performance, Networking & Security Enhancements
* **Performance Patch Suite (`performance/action.yml`):**
  * 17+ low-overhead memory, caching, scheduler, and filesystem optimizations (optimized memory operations, memory prefetch, 16-byte clear page alignment, memcmp optimization, cache pressure reduction, F2FS congestion reduction, ext4 commit age increase, wake attempt reductions).
* **Instant Background Disk Cleanup (`disk-cleanup/action.yml`):**
  * Sub-2-second folder relocation into background trash followed by low-priority disowned background purge, speeding up CI builds.
* **Baseband Guard (BBG):** LSM protection module preventing unauthorized writes to radio/modem partitions.
* **DroidSpaces-OSS:** Lightweight container runtime support with SYSVIPC compatibility.
* **Mainline TCP Congestion Control & CAKE Qdisc:** In-tree BBR (`bbr` default), CUBIC, Westwood+, BIC, HTCP, and CAKE/FQ/FQ_CODEL packet queuing algorithms (matching `GKI_KernelSU_SUSFS` without out-of-tree BBRv3 thermal overhead).
* **WireGuard & IP Set:** High-speed in-kernel VPN and firewall rule acceleration.
* **NTSync:** Low-latency NT synchronization primitives for high-performance wine/gaming emulation.
* **BTF / eBPF & FUSE-BPF:** In-tree BTF metadata generation, in-kernel eBPF kprobe/uprobe events, and FUSE-BPF (`CONFIG_FUSE_BPF=y`) support.

---

## 📦 Build Artifacts Guide
| Artifact | Flash? | Purpose |
|---|---|---|
| `*-Bundle.zip` | 📦 All-in-One Release | Complete root-flavor bundle containing `AnyKernel3.zip`, matching Manager `APK`, NetHunter & NoMount modules |
| `*-AnyKernel3.zip` | ✅ Flash via Recovery / Kernel Flasher | Single flashable kernel image (`Image`) with vendor bypass baked in |
| `Nethunter-Wireless-Modules.zip` | ✅ Flash via Root Manager | USB WiFi, BadUSB HID, SDR, SocketCAN drivers & firmware |
| `NoMount-*.zip` | ✅ Flash via Root Manager | Root-hiding VFS metamodule (ko-loader + nm binaries) |
| `*-Manager.apk` | 📲 Install on Android | Matching Root Manager APK for the selected root flavor |
| `*-Rejects.zip` | ❌ Do NOT flash | Diagnostic only &mdash; shows which patches failed to apply |
| `*-Summary.md` | ❌ Do NOT flash | Build metadata summary (versions, commits, status) |
| `NoMount-Metamodule` | ❌ Internal artifact | Raw metamodule binary, packaged into NoMount zip |

---

## 🚀 Recent Architecture Improvements & Fixes
* **Pinned Commit Support for Root Flavors:** Passed `matrix.commit` into `kernelsu/action.yml` so `commit_mode: verified` strictly checks out the audited commit SHA instead of branch tips.
* **Isolated Pin Promotion Job:** Moved pin promotion from inside the matrix runner into a post-build `promote-pins` job, eliminating multi-runner git race conflicts and premature promotions.
* **Real Bazel Cache Restoration:** Integrated `actions/cache@v4` in `cache-setup/action.yml` to restore and save `/home/runner/.cache/bazel` across runs.
* **CIFS Input Decoupling:** Removed unconditional CIFS invocation inside `networking/action.yml`, restoring granular control via `use_cifs`.
* **Full Inline Shell Script Validation:** Enhanced `validate_shell.py` to extract all 60+ inline `run:` blocks from workflows and composite actions and validate their syntax via `bash -n`.
* **SukiSU-Ultra Linux 6.12 & SUSFS LSM Hook Bypass (`patch_lsm_hook.py`):** In Linux 6.12, LSM uses static calls and compile-time fixed `MAX_LSM_COUNT` slots allocated during early boot (`security_init`). When SukiSU-Ultra initializes at `device_initcall`, calling `security_add_hooks()` triggers an unconditional kernel panic (`panic("security_add_hooks Too many LSMs registered.\n")`) causing a bootloop. Furthermore, under SUSFS (`CONFIG_KSU_SUSFS=y`), all credential and setresuid hooks are handled inline via `ksu_handle_setresuid` in `kernel/sys.c`, making `security_add_hooks()` completely unnecessary. Updated `patch_lsm_hook.py` to bypass `security_add_hooks()` on Linux 6.12+ and SUSFS, and marked `ksu_hooks` as `__maybe_unused` to ensure zero compilation warnings and clean boot.
* **Native KPM & SUSFS Extension Support in SukiSU-Ultra:** Integrated `CONFIG_KPM=y`, `CONFIG_KALLSYMS=y`, `CONFIG_KALLSYMS_ALL=y`, and verified native SUSFS integration (`ksu_handle_sys_reboot`, `susfs_set_batch_sid`, `CMD_SUSFS_*`) so that under SukiSU-Ultra Manager -> Extension features, both "kpm" and "susfs" are active and functional.
* **Heredoc Compliance in FUSE-BPF:** Replaced base64 string dumps with clean, standard heredocs in `fuse-bpf/action.yml`.
* **Stable Zig Compiler Pinning:** Pinned Zig version to `0.13.0` in `nomount-metamodule/action.yml` for CI build stability.
* **Idempotent IPC Symbol Exports:** Protected `EXPORT_SYMBOL_GPL(put_ipc_ns)` and `EXPORT_SYMBOL_GPL(init_ipc_ns)` in `droidspaces/action.yml` against duplicate symbol appends.
* **Automatic Sublevel Detection:** Fixed Makefile sublevel extraction in `extract-sublevel-file-name/action.yml`.
* **Optimized Docker Cache Pruning:** Switched to `docker system prune -af --volumes` in `disk-cleanup/action.yml` to maximize free runner disk space.
* **Patch Rejection Step Summary:** Added rejection count reporting directly into `build-summary` to surface patch collisions immediately.
* **Documentation Alignment:** Updated `docs/ROOT_VARIANTS.md` to reflect unconditional `CONFIG_KSU_SUSFS_OPEN_REDIRECT=y`.
* **Prerequisite Job Early-Abort:** Updated `build-kernel` condition to abort early if `build-nomount-module` fails, saving runner time.
* **Shallow Git Clones:** Added `--depth=1` to dependency clones in `setup-build-environment/action.yml` to minimize bandwidth and checkout latency.
* **Misc BPF Config Decoupling:** Removed duplicate BPF configs from `misc/action.yml` so `use_bpf` maintains strict control.
* **Robust Kernel Branding Script:** Replaced `$d` deletion in `apply-kernel-branding/action.yml` with top-of-file injection to guarantee script integrity.
* **NetHunter WebUI Dynamic Telemetry & Anti-Simulation:** Completely removed mock/simulated data; implemented strict multi-bridge detection (`KernelSU-Next`, `SukiSU-Ultra`, `ReSukiSU`), dynamic `/proc/meminfo` calculation ($Used = Total - Available$), live TCP congestion control discovery, and live MGLRU/ZRAM telemetry.
* **Action Launcher Public Storage Transition:** Updated `action.sh` to avoid restricted `/data/adb` paths for browser inspection and added operational guidance directing users to the root manager WebUI button.
* **Late-Boot WebUI Sync for TWRP Installs:** Integrated automated storage sync into `service.sh` in `nethunter-module/action.yml` to mirror `webroot/index.html` on boot, ensuring recovery-flashed installations have internal storage WebUI mirrors populated once decrypted.
* **RTW88 Silicon Base Module Dependency Resolution:** Added missing base silicon modules (`rtw88_8822c`, `rtw88_8821c`) to the dependency tree for `rtw88_8822cu` and `rtw88_8821cu` in WebUI module loader, preventing symbol resolution errors during insmod.
* **Reverse Iterative Module Unloading:** Enhanced `resetDriversDefaults()` to unload modules in reverse dependency order in an iterative shell loop, eliminating toybox `rmmod` resource busy failures.
* **Workflow Dead Code Elimination:** Cleaned out redundant `touch gki.fragment` step in `build.yml`.
* **Dual-Path Firmware Placement & Subdirectory Lookup:** Added dual-staging for all firmware binaries (`rtw88/`, `rtlwifi/`, `mediatek/`, `ath9k_htc/`) to exist at both root and driver subfolders, and updated WebUI firmware checker to resolve subpaths across all candidate module folders.
* **Dynamic Kernel Firmware Search Path Integration:** Configured `/sys/module/firmware_class/parameters/path` in `post-fs-data.sh`, `service.sh`, and WebUI loader, ensuring kernel `request_firmware()` directly resolves module firmware without vendor partition modification.
* **Core GKI System Module Packaging Exclusions:** Excluded conflicting core system modules (`zram`, `zsmalloc`, `binder`, `gzvm`, `virtio`, `open-dice`, `pwrseq`, `vsock`, `kheaders`) from being bundled into `lkm/`.
* **Bootloop Elimination in NetHunter Service Loader:** Replaced the unconditional boot-time blind insmod loop of 200+ hardware drivers with on-demand loading, initializing only foundation stacks (`cfg80211`, `mac80211`, `usbnet`) on boot to prevent watchdog timeouts and driver collisions with NoMount.
* **Release Title Simplification:** Updated release naming format in `build.yml` to `Release #${{ github.run_number }} (All Flavors)` (or `(${FLAVOR})`), omitting the redundant kernel version prefix from the title.
* **Upstream SUSFS Open Redirect Symbol Self-Healing:** Added an idempotent definition fallback for `susfs_open_redirect_spoof_vfs_statfs` in `susfs-patches/action.yml`, preventing linker failures (`ld.lld: error: undefined symbol: susfs_open_redirect_spoof_vfs_statfs`) when building with upstream SUSFS commits where the symbol was omitted from `fs/susfs.c` while still invoked in `50_add_susfs_in_gki-android16-6.12.patch`.
* **NetHunter skip_mount Decoupling & Vendor Firmware Path Preservation:** Injected `skip_mount` into the NetHunter module package to permanently eliminate `/system` partition hijacking and VFS collisions with NoMount. Replaced unconditional `/sys/module/firmware_class/parameters/path` overwrites with safe prepends (`$MODDIR/firmware,$CURR_FW`), ensuring internal device Wi-Fi/modem/DSP vendor firmware paths (`/vendor/firmware`) remain fully intact while seamlessly loading external USB Wi-Fi dongle firmwares.
* **Expanded USB ConfigFS & NetHunter Subsystem Gadget Configs:** Added extended USB Gadget ConfigFS functions and subsystem configuration options (`CONFIG_USB_CONFIGFS_UEVENT`, `CONFIG_USB_CONFIGFS_F_AC`, `CONFIG_USB_CONFIGFS_F_AUDIO_SRC`, `CONFIG_USB_CONFIGFS_F_CCID`, `CONFIG_USB_CONFIGFS_F_CDEV`, `CONFIG_USB_CONFIGFS_F_DIAG`, `CONFIG_USB_CONFIGFS_F_GSI`, `CONFIG_USB_CONFIGFS_F_LB_SS`, `CONFIG_USB_CONFIGFS_F_PRINTER`, `CONFIG_USB_CONFIGFS_F_QDSS`, `CONFIG_USB_CONFIGFS_F_UAC1`, `CONFIG_USB_CONFIGFS_F_UAC1_LEGACY`, `CONFIG_IIO_CONFIGFS`, `CONFIG_PCI_ENDPOINT_CONFIGFS`) into `nethunter/action.yml` for comprehensive USB gadget capabilities.
* **Robust WebUI BadUSB ConfigFS & UDC Binding Sequence:** Updated NetHunter WebUI (`webroot/index.html`) USB HID configuration to adopt robust ConfigFS discovery, UDC conflict unbinding/binding loop, standard 63-byte keyboard descriptor, 52-byte 4-report mouse descriptor (with wheel support), dual test injection buttons (keystroke 'a' & mouse left-click), and clean stock Android restoration.
* **Dynamic BadUSB Device Node Auto-Healing (`/dev/hidg0` & `/dev/hidg1`):** Discovered that Android stock init pre-allocates minor 0 at `/config/usb_gadget/g1/functions/hid.gs0`, causing custom gadget `f_hid` functions to receive minor offsets (`485:1` for Keyboard and `485:2` for Mouse), while Android `ueventd` fails to auto-create character nodes for dynamic majors (> 255). Implemented dynamic `mknod -m 666` auto-healing in `setUsbMode('hid')` and `checkUsbStatus()` to guarantee both `/dev/hidg0` (Keyboard) and `/dev/hidg1` (Mouse) are created and active. Added proper ConfigFS teardown (unbinding UDC first, using `rmdir` for functions, absolute symlinks, and device node cleanup upon stock reset).
* **NetHunter WebUI 4-Tab Streamlining & Mobile UX:** Streamlined navigation into 4 dedicated tabs (Network, USB, Drivers, Memory) by removing the redundant Terminal tab in favor of the integrated Process & Activity Log.
* **Process & Activity Log Modernization:** Enhanced the mobile activity drawer with Material 3 pill counters, command execution tracking, and one-tap Copy/Clear controls; removed the intrusive autoscroll toggle button in favor of native mobile touch scrolling.
* **Sequential Driver Loading Queue & Variable Escaping:** Resolved WebUI browser lockups during "Load All Modules" by replacing parallel shell execution with a sequential asynchronous queue providing real-time UI progress feedback. Fixed a JavaScript `ReferenceError: base is not defined` caused by unescaped `${base}` template literal parsing in `autoLoadModule()` and `loadAllAvailableModules()`.
* **MGLRU & Kernel Memory Tuning Alignment:** Documented MGLRU bitmask architectures (`0x0001` core, `0x0002` leaf, `0x0004` non-leaf = `0x0007` full acceleration), verified in-tree kernel patches (`performance/action.yml`), module boot services (`service.sh`), and WebUI one-tap locking with architecture clipping detection.
* **mac80211 Stock GKI Detection & Dynamic Module Cycling:** Resolved module loading failures (`err -2: Unknown symbol __ieee80211_*_led_*` and CRC divergence) for `ath9k_htc`, `carl9170`, `rtl8187`, and `rt2800usb` (via `rt2x00lib`). Discovered that stock Android GKI early init mounts `/system_dlkm` and loads a stripped `mac80211.ko` lacking `CONFIG_MAC80211_LEDS=y`. Because `/sys/module/mac80211` was already present, previous loader scripts bypassed loading the NetHunter `mac80211.ko`. Implemented `ensure_mac80211()` across `index.html`, `post-fs-data.sh`, and `service.sh` to audit `/proc/kallsyms` for `__ieee80211_create_tpt_led_trigger`, dynamically unload dependent holders across 3 passes, swap the stock module for the full NetHunter `mac80211.ko`, and restore dependent drivers seamlessly.
* **USB Gadget ConfigFS Multi-Gadget Support (`patch_usb_gadget.py`):** Fixed `mkdir /config/usb_gadget/<custom_gadget>` failing with false `Out of memory` (`ENOMEM`) in Android GKI kernels. Discovered via live dynamic `ftrace` + `kprobe_events` and dmesg audit that `android_device_create()` collided on duplicate sysfs entries `/sys/class/android_usb/android1` (`-EEXIST`), which `configfs.c` masked as `-ENOMEM`. Created `.github/scripts/patch_usb_gadget.py` and integrated into `kernel-fixes/action.yml` to allow non-system gadgets (e.g., `gadgetfs_*`, Stryker) to bypass `android_device_create()` while preserving full Android OS uevent delivery for the primary `g1`/`g0` gadget, with NULL-safe `android_device_destroy()` guard in `gadgets_drop()`.
* **NetHunter WebUI USB & HID Tab Decoupling:** Removed the USB & HID tab from the WebUI (`webroot/index.html`) per user request to delegate USB HID and BadUSB attack orchestration directly to dedicated Android apps (e.g., Kali NetHunter app, Tap Ducky, Stryker). Streamlined the WebUI navigation bar to 4 balanced primary modules (Network, Drivers, Memory, Logs) and synced changes across repository and local internal storage mirrors.
* **Repository Cleanup & Documentation Audit:** Removed `.vscode/` editor directory and ignored it in `.gitignore`; rewrote project `LICENSE` specifically for `gki_kernel_builder` under GPL-3.0-or-later with full unabridged GPLv3 text; added automated developer/testing warning notices to GitHub Pre-Release builds in `build.yml`; audited BadUSB device node mappings (`/dev/hidg1` keyboard, `/dev/hidg2` mouse); and verified the supported wireless Wi-Fi adapter table in `README.md` and `docs/ROOT_VARIANTS.md`.
* **Release, Tag & Workflow History Reset:** Purged all historical releases and Git tags from the repository, cleaned out past GitHub Actions run history, and renamed `.github/workflows/build.yml` to `.github/workflows/build-kernel.yml` to reset GitHub's internal workflow run counter so the next dispatched build begins cleanly at Run #1.
* **SukiSU-Ultra Exclusivity & Flavor Menu Simplification:** Consolidated the entire kernel root pipeline exclusively onto **SukiSU-Ultra**, completely removing KernelSU-Next and ReSukiSU. Removed the `root_flavor` selection menu from `.github/workflows/build-kernel.yml` and `.github/workflows/managers.yml` so builds trigger directly without manual flavor selection. Streamlined dependency commit resolution, manager APK downloads, and pin promotion specifically for SukiSU-Ultra.
* **Release Type Menu Streamlining:** Removed the redundant `Action` release type option from `.github/workflows/build-kernel.yml`, leaving direct choices between `Pre-Release` (default) and `Release`. The `release` job now publishes releases directly on successful kernel builds.
* **Dynamic SUSFS Sublevel Patch Adaptation (`adapt_susfs_patch.py`):** Resolved patch rejection failures (`fs/exec.c.rej` and `fs/proc/task_mmu.c.rej`) caused by upstream SUSFS rebasing `50_add_susfs_in_gki-android16-6.12.patch` onto `android16-6.12.92` (`bd27568`). Implemented `.github/scripts/adapt_susfs_patch.py` and integrated into `susfs-patches/action.yml` to dynamically inspect the target kernel source tree and align `#include <linux/dma-buf.h>` context in `fs/exec.c`, `vma_data_pages(vma)` vs `vma_pages(vma)` in `show_smap`, and substitute legacy vs modern `show_smaps_rollup` hunks. This eliminates hardcoded sublevel fake-patch hacks and ensures seamless patch application across all Linux 6.12 sublevels (both 30 and 92+).
* **Kernel-Native `scripts/config` Defconfig Engine (`set-kernel-config`):** Upgraded `.github/actions/set-kernel-config/action.yml` from fragile `sed` regexes to the kernel's native `bash scripts/config --file $DEFCONFIG --keep-case`. Strictly enforces `--file` as first argument for Linux 6.12 option-parser compatibility, preserves exact casing for mixed-case symbols (e.g. `CONFIG_MT76x02_LIB`), enables robust `=n` symbol disabling (`# CONFIG_FOO is not set`), protects quoted values (e.g. `CONFIG_DEFAULT_TCP_CONG="cubic"`), eliminates delimiter corruption, and strictly asserts that every requested configuration exists in the target defconfig before proceeding.
* **UFW REJECT Target & Complete DroidSpaces Container Suite:** Fixed missing/misnamed UFW reject targets in `networking-config/action.yml` and `droidspaces/action.yml` by setting the true Linux 6.12 symbols `CONFIG_IP_NF_TARGET_REJECT=y` and `CONFIG_IP6_NF_TARGET_REJECT=y`. Added full DroidSpaces container runtime support configs: `CONFIG_TMPFS_POSIX_ACL=y`, `CONFIG_TMPFS_XATTR=y`, and `CONFIG_MACVLAN=y`.
* **Filesystem Access Notification & Permission Subsystem (`FANOTIFY`) Removed:** Removed `CONFIG_FANOTIFY=y` and `CONFIG_FANOTIFY_ACCESS_PERMISSIONS=y` from `misc/action.yml` (unused by the stack, and enabling `CONFIG_FANOTIFY` mutates `struct user_namespace` and `struct fsnotify_group` ABI layouts). `susfs_fdinfo_fanotify_arity.py` remains in `susfs/action.yml` as a no-op safety guard.
* **SukiSU-Ultra Native KPM & SUSFS Extension Support:** Integrated native Kernel Patch Module (KPM) and SUSFS v2.3.0 support into SukiSU-Ultra so both extensions report fully supported and functional under Manager -> "Extension features" -> "kpm" and "susfs". Switched SukiSU-Ultra checkout to the official in-tree `builtin` branch (pinned to audited commit `f9aa2fec`), which natively implements in-tree SUSFS static hooks (`SUSFS_INLINE_HOOK`), `menu "KernelSU - SUSFS"`, `ksu_handle_sys_reboot` command routing (`magic2 == SUSFS_MAGIC`), and `CONFIG_KPM`. Enabled `CONFIG_KPM=y`, `CONFIG_KALLSYMS=y`, and `CONFIG_KALLSYMS_ALL=y` in `kernelsu/action.yml`. Created `.github/scripts/patch_sukisu_susfs.py` and integrated into `.github/actions/susfs/action.yml` to bridge Kconfig symbols, SELinux batch SIDs, priority UID filter (`CONFIG_KSU_SUSFS_PRIORITY_UID_FILTER=y`), and un-static `ksu_selinux_hide_running`/`ksu_selinux_hide_enabled` across both `builtin` and `main` branches with 100% idempotency.
* **FANOTIFY & SUSFS fdinfo Function Pointer Alignment:** Resolved compilation failure in `fs/notify/fdinfo.c:213` (`error: incompatible function pointer types passing 'void (*)(seq_file*, fsnotify_mark*)' to parameter of type 'void (*)(seq_file*, fsnotify_mark*, file*)'`). When `CONFIG_FANOTIFY=y` is enabled alongside SUSFS mount/kstat hiding (`CONFIG_KSU_SUSFS_SUS_MOUNT` / `CONFIG_KSU_SUSFS_SUS_KSTAT`), SUSFS patches `show_fdinfo` to pass 3 arguments to its `show` callback (`show(m, mark, f)`). While upstream SUSFS adapted `inotify_fdinfo`, it neglected `fanotify_fdinfo`. Added an automated post-patch signature alignment in `.github/actions/susfs-patches/action.yml` ensuring `fanotify_fdinfo` accepts `(struct seq_file *m, struct fsnotify_mark *mark, struct file *file)` when SUSFS hiding is enabled.
* **SUSFS v2.4.0 (`9b0b13f0`), SukiSU-Ultra (`4bec532d`) & NoMount v2.3.1 (`5f33211e`) Upgrade:**
  * Upgraded verified dependency pins in `.github/config/commits.json` to SukiSU-Ultra `4bec532dd447e2852aa8932afa768255350c103a`, SUSFS `9b0b13f069673b9b07b713a5c66977de4d62b175` (v2.4.0), and NoMount `5f33211ea464a8e8b5fe7c22b79787dcc4f494e9` (v2.3.1).
  * Updated `.github/scripts/patch_sukisu_susfs.py` to wire `CMD_SUSFS_SET_SUS_PATH_UID_FILTER` into `ksu_handle_sys_reboot` (`dispatch.c`) and `susfs_parse_sus_path_app_strings()` into `ksu_track_throne_tw_func` (`pkg_observer.c`).
  * Added `.github/scripts/susfs_guard_priority_helpers.py` into `.github/actions/susfs-patches/action.yml` to mark `susfs_switch_to_ksu_domain` and `susfs_restore_creds` as `__maybe_unused`, preventing `-Wunused-function` failures under `-Werror`.
  * Enhanced `.github/scripts/adapt_susfs_patch.py` to dynamically align `fs/proc/base.c` (`<linux/dma-buf.h>`) and `security/selinux/hooks.c` (`/* SECMARK reference count */`) hunk context so all 27 files in `50_add_susfs_in_gki-android16-6.12.patch` apply with zero fuzz on `6.12.30`.
  * Updated `.github/actions/nomount-metamodule/action.yml` to compile NoMount v2.3.1's libc-based `nm.c` without `-nostdlib`/`--entry=_start` (with automatic fallback for legacy commits) and build `maxsteeel/lkmloader` (`TARGET=aarch64`/`TARGET=arm`), staging `lkmloader` in both `bin/` and `lkm/lkmloader`.
* **USB Arsenal 6.12 Kernel Patches & NAT Integration:**
  * Added `.github/patches/usb-arsenal/0001-pikvm-msd-dvd-support.patch` (PiKVM DVD-ROM emulation in `f_mass_storage.c` / `storage_common.{c,h}` for booting ISO images > 2.36 GB) and `.github/patches/usb-arsenal/0002-usb-gadget-hid-add-a-writable-bInterval-configfs-att.patch` (writable `interval` attribute in ConfigFS `f_hid` for custom HID polling rates) into `.github/actions/kernel-fixes/action.yml`.
  * Explicitly enabled `CONFIG_IP_NF_NAT=y` and `CONFIG_IP_NF_TARGET_MASQUERADE=y` in `.github/actions/networking-config/action.yml` for USB Arsenal `tether` NAT routing.
* **Scoped-Storage Unicode Path Filter (`unicode_scoped_6.12.patch`):**
  * Replaced the legacy `fs/unicode` blob patch with `.github/patches/unicode-scoped/unicode_scoped_6.12.patch` in `.github/actions/unicode-fix/action.yml`, hooking `openat`, `openat2`, `faccessat2`, and `newfstatat` via `include/linux/ucpath.h` to block zero-width/bidi scoped-storage bypasses on FUSE mounts while preserving emoji filenames.
* **DroidSpaces Container CPU Bandwidth Limits & CI Hardening:**
  * Enabled `CONFIG_CFS_BANDWIDTH=y` and retry cleanup in `.github/actions/droidspaces/action.yml` for cgroup v2 `cpu.max` container CPU throttling.
  * Injected `SOURCE_DATE_EPOCH` and `KBUILD_BUILD_TIMESTAMP` into `common/build.config.gki.aarch64` and added post-build `.config` and `Image` SUSFS verification in `.github/actions/build-kernel/action.yml`.
  * Upgraded `.github/actions/download-kernel/action.yml` with `http.lowSpeedLimit=1024` / `http.lowSpeedTime=60` stall aborts, 5 graduated retries, `20m` timeout, and `-j16 --jobs-checkout=$(nproc)` concurrency.
  * Added `common/mm/rmap.c.rej` factory reject filtering to `.github/actions/scan-patch-rejects/action.yml`.
* **SukiSU-Ultra to SukiSU-Nova (`SukiSU-Nova/SukiSU-Nova` v3.0.0+) Migration:**
  * Migrated root repository endpoints, workflow matrix, pin promotion (`sukisu_nova`), and documentation from `SukiSU-Ultra/SukiSU-Ultra` to `SukiSU-Nova/SukiSU-Nova` (`com.sukisu.nova`).
  * Updated `.github/actions/fetch-root-managers/action.yml` to fetch from `SukiSU-Nova/SukiSU-Nova` and filter strictly for `arm64` (`arm64-v8a`) release APKs (`SukiSU_Nova_v3.0.0_35000-arm64-v8a-release.apk`) so other architecture or universal APKs are never bundled.
* **Mainline TCP Congestion Control Alignment with `GKI_KernelSU_SUSFS`:**
  * Disabled out-of-tree BBRv3 patch application in `.github/actions/networking/action.yml` to eliminate CPU softirq wakeups and device thermal heating on MediaTek SoCs.
  * Aligned `.github/actions/networking-config/action.yml` with `GKI_KernelSU_SUSFS` (`CONFIG_TCP_CONG_ADVANCED=y`, `CONFIG_TCP_CONG_BBR=y`, `CONFIG_TCP_CONG_CUBIC=y`, `CONFIG_TCP_CONG_BIC=y`, `CONFIG_TCP_CONG_WESTWOOD=y`, `CONFIG_TCP_CONG_HTCP=y`, `CONFIG_DEFAULT_BBR=y`, `CONFIG_DEFAULT_TCP_CONG="bbr"`), and updated the NetHunter WebUI (`webroot/index.html`) to use mainline `bbr`.
* **Official Prebuilt NoMount Release ZIP Integration:**
  * Removed the separate `build-nomount-module` Zig compilation job from `.github/workflows/build-kernel.yml` so `build-kernel` starts immediately after `resolve-sources`.
  * Updated `.github/actions/nomount-metamodule/action.yml` to fetch `maxsteeel/nomount`'s official prebuilt release ZIP (`NoMount-v2.3.1-release-785.zip`), and updated `resolve-sources` / `.github/config/commits.json` (`nomount.release`: `dcd77d03e9912f397a586d7da81694d1628f170e`) to resolve the matching release tag commit for in-tree `CONFIG_NOMOUNT=y` integration.
* **Workflow Action Cleanup, CIFS-Networking Consolidation & Config Deduplication:**
  * Removed dead Linux <5.16 ptrace action (`.github/actions/ptrace`) and `use_ptrace` input, unused `fuse-bpf` userspace selftest compiler action (`.github/actions/fuse-bpf`), and no-op actions (`.github/actions/apply-device-patches`, `.github/actions/susfs-revert-patches`, `.github/actions/kernelsu/patches`).
  * Flattened `.github/actions/networking-config` and `.github/actions/cifs` directly into `.github/actions/networking/action.yml` (including `modules.bzl` `netfs.ko`/`cifs.ko` sanitization), removed the extra `use_cifs` workflow checkbox, and removed duplicate CIFS configs from `.github/actions/nethunter/action.yml`.
  * Consolidated `selinux_hide.c` static symbol un-hiding and Clang 6.12 pointer-bool-conversion patching into a single step in `.github/actions/kernelsu/action.yml`, and deduplicated overlapping kernel configs across `droidspaces/action.yml` and `misc/action.yml`.
  * Added `CONFIG_CGROUP_PIDS=y` to `.github/actions/droidspaces/action.yml` to enable cgroup `pids` controller (`pids.max` / `--pids-limit`) so all Droidspaces v7.2.0 requirements checks pass (`[✓] Process limit support`).
* **USB Arsenal Core Decoupling & Streamlined DroidSpaces/Wireless Driver Stack:**
  * Moved built-in USB Arsenal and BadUSB ConfigFS gadget configs (`CONFIG_USB_CONFIGFS_F_HID=y`, `MASS_STORAGE=y`, `RNDIS=y`, `ECM=y`, `NCM=y`, `EEM=y`, `ACM=y`, `SERIAL=y`, `OBEX=y`, `F_CCID=y`, `F_UAC1=y`, `UHID=y`) into `.github/actions/kernel-fixes/action.yml` so USB Arsenal, BadUSB HID, >2.36GB ISO booting, and USB Ethernet tethering work natively in the base kernel `Image`.
  * Trimmed `.github/actions/nethunter/action.yml` and `.github/actions/nethunter-module/action.yml` to focus cleanly on modern USB Wi-Fi (`mt76x2u`, `mt76x0u`, `mt7601u`, `rtw88` 8822bu/8822cu/8821cu/8723du, `rtl8xxxu`, `ath9k_htc`, `carl9170`, `rt2800usb`), USB Gigabit Ethernet (`r8152`, `ax88179_178a`, `asix`, `cdc_ether`, `cdc_ncm`), USB Serial (`ch341`, `ftdi_sio`, `cp210x`, `pl2303`, `cdc-acm`), and Bluetooth USB (`btusb`, `rfcomm`, `bnep`, `hidp`), removing unused Qualcomm/industrial ConfigFS bloat (`QDSS`, `DIAG`, `GSI`, `IIO_CONFIGFS`, `PCI_ENDPOINT_CONFIGFS`), legacy 2004 drivers (`zd1211rw`, `rt73usb`, `rt2500usb`, `ath6kl`, `rtl8187`, `bcm203x`), CAN-Bus, SDR/DVB, and kernel `NFSD`.
  * Updated `service.sh` in `nethunter-module/action.yml` to load only `cfg80211.ko`/`mac80211.ko` on boot (loading peripheral dongle drivers on demand via the WebUI), removed redundant individual CI artifact upload steps in `build-kernel.yml` (keeping `*-Bundle.zip` and `*-Rejects`), and synced the WebUI driver catalog (`webroot/index.html`) to expose all 26 modern Wi-Fi, Serial, Ethernet, and Bluetooth modules.
* **Orphaned File Removal & Action Directory Flattening (`susfs`, `cache-setup`):**
  * Deleted orphaned legacy files (`.github/scripts/render_release_body.py`, `.github/config/RELEASE_NOTES.md`, `.github/config/android16-6.12.json`, `.github/pins/history/*.json`).
  * Flattened `.github/actions/cache-bazel-setup` into `.github/actions/cache-setup/action.yml`, and consolidated `.github/actions/susfs-setup`, `.github/actions/susfs-config`, and `.github/actions/susfs-patches` into a single `.github/actions/susfs/action.yml`.
  * Cleaned dead legacy code paths across active actions (`Enable SUSFS for KernelSU (tiann)`, `Kbuild` fallback in `kernelsu/action.yml`, legacy `unicode_bypass_fix_6.1+.patch` fallback, Linux <5.19 `kernel/module.c` fallback, and unused `BOOT_SIGN_KEY` / `VARIANT: "Normal"` boilerplate).
* **Smart `/proc/config.gz` Sanitization, SukiSU-Nova Manager Cert Trimming, SUSFS Context Self-Healing & Official Kleaf Build Metadata:**
  * Patched `kernel/Makefile` (`filechk_cat`) in `.github/actions/kernel-fixes/action.yml` to strip root and stealth symbols (`CONFIG_KSU*`, `CONFIG_KPM`, `CONFIG_NOMOUNT`, `CONFIG_BBG`, and `,baseband_guard` in `CONFIG_LSM`) from the embedded `/proc/config.gz` while preserving all DroidSpaces (`CONFIG_SYSVIPC=y`, `CONFIG_CGROUP_PIDS=y`) and NetHunter configs, with post-build `extract-ikconfig` verification in `.github/actions/build-kernel/action.yml`.
  * Added `.github/scripts/trim_sukisu_managers.py` and integrated it into `.github/actions/kernelsu/action.yml` to trim `apk_sign_keys[]` in `apk_sign.c` from 7 multi-fork certificates down to the single official SukiSU-Nova signing key (`0x35c`, `947ae944...`).
  * Added `.github/scripts/susfs_restore_context.py` into `.github/actions/susfs/action.yml` to automatically self-heal missing `#include <trace/hooks/*.h>` hunk context lines (and create stub headers if needed) before applying `50_add_susfs_in_gki-android16-6.12.patch`.
  * Exported `KBUILD_BUILD_USER=kleaf` and `KBUILD_BUILD_HOST=build-host` in `.github/workflows/build-kernel.yml` and inside `common/build.config.gki.aarch64` in `.github/actions/build-kernel/action.yml` so `/proc/version` matches official Google Kleaf GKI build metadata (`kleaf@build-host`).

---

## ⚠️ Strict Operational Rules for AI Agents

1. **Zero-Tolerance for Errors & Bootloop Prevention:**
   * Kernel modifications directly affect hardware stability. A bad patch or syntax error will break the build or cause a **device bootloop**.
   * Always verify shell syntax with `bash -n <script>`, validate workflow manifests with `python3 .github/scripts/validate_workflows.py`, and inspect git diffs thoroughly before committing.
2. **Online Research & Upstream Documentation:**
   * When dealing with unfamiliar kernel configs, compiler warnings, upstream symbol deprecations, or toolchain changes, **search the internet and consult official documentation** (kernel.org, AOSP, LLVM Clang, KernelSU/SUSFS repos).
3. **Ask for Clarification When Uncertain:**
   * Never guess or make unverified assumptions about user preferences or critical build settings. **Ask the user first** if anything is ambiguous.
4. **Log Retention:**
   * **NEVER** delete GitHub Actions workflow run logs automatically. Only delete logs when **explicitly commanded** by the user.
5. **Continuous Documentation & AGENTS.md Updates:**
   * Keep `AGENTS.md` continuously updated with all chat decisions, completed milestones, technical fixes, and workflow structural changes.
6. **Workflow & Repository Architecture Constraints:**
   * **Primary Build Workflow:** `.github/workflows/build-kernel.yml` (direct build with vendor bypass and artifact packaging).
   * **Root Implementation:** Exclusively **SukiSU-Nova** (no menu selection required; KernelSU-Next and ReSukiSU fully removed).
   * **Commit Modes:** `verified` (audited pins in `commits.json`), `latest` (branch tips), and `update` (builds latest then auto-promotes pins on success).
   * **Feature Toggles:** Granular boolean checkboxes for `NoMount`, `Baseband Guard`, `Networking` (includes CIFS/SMB), `DroidSpaces`, `NTSync`, `Unicode Fix`, `BPF Stack`, `Performance`, `Kali NetHunter`, and `Cache`.
   * **Vendor Module Bypass:** Built-in by default as a single bypassed kernel image (`Image`) without requiring a separate bypass checkbox.
   * **NetHunter Module Metadata:** Name must always be `Nethunter Wireless,HID Driver & Modules`, ID `nethunter_wireless_modules`, ZIP `Nethunter-Wireless-Modules.zip`, and author `abidhasansojib`.
   * **Heredocs in Composite Actions:** Always write inline scripts via clean heredocs (`cat << 'EOF' > file`) with 8-space YAML indentation and trailing `sed -i 's/^[[:space:]]*//' file`. Never use base64 encoding.

- **Upstream note (SukiSU-Nova `builtin`):** no `Kbuild`; versioning lives in `kernel/Makefile` (`30000 + commits(main) - 4001`). `kernelsu` action mirrors this formula for release notes; `setup.sh` clones into `KernelSU/`.
