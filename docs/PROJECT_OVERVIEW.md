# X663 Project Overview

**Project:** TWRP 12.1 for the Infinix Note 11 X663  
**Workspace:** `/storage/emulated/0/twrp_x663`  
**Platform family:** MediaTek MT6768  
**Audit date:** 2026-11-26

## 1. Project Objective

Build a device-specific TWRP 12.1 recovery for the Infinix Note 11 X663 using the stock firmware and captured device evidence in this workspace.

This audit stage establishes only what exists and what is evidenced. It does not create a device tree, choose a recovery architecture, unpack images, or produce build configuration.

## 2. Verified Device Identity

| Property | Observed value | Source |
|---|---|---|
| Brand | `Infinix` | `x663_stock_dump/getprop.txt` |
| Model | `Infinix X663` | `x663_stock_dump/getprop.txt` |
| Product name | `X663-GL` | `x663_stock_dump/getprop.txt` |
| Device | `Infinix-X663` | `x663_stock_dump/getprop.txt` |
| Board | `Infinix-X663` | `x663_stock_dump/getprop.txt` |
| Hardware | `mt6768` | `x663_stock_dump/getprop.txt` |
| Board platform | `mt6768` | `x663_stock_dump/getprop.txt` |
| Scatter platform/project | `MT6768` / `x663_h6915` | `stock_firmware/MT6768_Android_scatter.txt` |
| Fastboot product | `x663_h6915` | `x663_stock_dump/fastboot_bootloader_vars.txt` |
| CPU hardware string | `MT6769H` | `x663_stock_dump/proc_cpuinfo.txt` |
| CPU topology | 8 processors: 6 × `0xd05`, 2 × `0xd0a` | `x663_stock_dump/proc_cpuinfo.txt` |
| CPU ABI | `arm64-v8a` | `x663_stock_dump/fastbootd_vars.txt` |

The workspace evidence identifies an Infinix X663 on the MT6768 platform. The marketing name “Note 11” is supplied by the project brief and is not independently confirmed by the captured properties.

The platform appears in evidence as both `mt6768` and `MT6769H`. Both values are recorded as observed; no equivalence claim beyond the evidence is made.

## 3. Verified Software and Build State

| Property | Observed value | Source |
|---|---|---|
| Android release | `12` | `getprop.txt` |
| SDK | `31` | `getprop.txt` |
| Security patch | `2023-09-05` | `getprop.txt` and `fastbootd_vars.txt` |
| First API level | `30` | `getprop.txt` and `fastbootd_vars.txt` |
| Build type | `user` | `getprop.txt` |
| Build tags | `release-keys` | `getprop.txt` |
| System fingerprint | `Infinix/X663-GL/Infinix-X663:12/SP1A.210812.016/230918V670:user/release-keys` | `getprop.txt` |
| Boot image fingerprint | `Infinix/X663-GL/Infinix-X663:12/SP1A.210812.016/230916V454:user/release-keys` | `getprop.txt` |
| Vendor fingerprint | `Infinix/X663-GL/Infinix-X663:12/SP1A.210812.016/230916V454:user/release-keys` | `getprop.txt` and `fastbootd_vars.txt` |
| Bootloader version string | `x663_h6915-574f43afd-20230914112109-202` | `fastboot_bootloader_vars.txt` |
| Baseband | `MOLY.LR12A.R3.MP.V214.4.P21` | `fastboot_bootloader_vars.txt` |
| Current slot at capture | `a` | `fastboot_bootloader_vars.txt` and `fastbootd_vars.txt` |
| Verified boot state | `orange` | `getprop.txt` |
| Flash locked | `0` | `getprop.txt` |
| Bootloader unlocked | `yes` | `fastboot_bootloader_vars.txt` |

The system build ID (`230918V670`) and vendor/boot image build ID (`230916V454`) differ in the captured properties. Whether the workspace firmware exactly matches either build is UNKNOWN.

## 4. Verified Partition Architecture

### 4.1 Slot and dynamic-partition model

- A/B slots are present.
- `super` is dynamic.
- Virtual A/B is enabled: `ro.virtual_ab.enabled=true` and `ro.virtual_ab.compression.enabled=true`.
- VNDK version is `31`.
- Logical partitions are `system`, `system_ext`, `vendor`, and `product`.
- Only slot A logical partitions contain extents in the captured `lpdump_super.txt`; slot B logical partition sizes are reported as zero.

### 4.2 Key partition sizes

| Partition | Size | Source |
|---|---:|---|
| `boot_a` / `boot_b` | 33,554,432 bytes (32 MiB) | Scatter, fastboot, GPT |
| `vendor_boot_a` / `vendor_boot_b` | 67,108,864 bytes (64 MiB) | Scatter, fastboot, GPT |
| `dtbo_a` / `dtbo_b` | 8,388,608 bytes (8 MiB) | Scatter, fastboot, GPT |
| `super` | 7,755,374,592 bytes | `lpdump_super.txt` and fastboot |
| `userdata` | 53,407,088,640 bytes | Fastboot and GPT physical layout; scatter declares a 3 GiB payload partition size |
| `tranfs` | 322,854,912 bytes | Scatter and GPT |

The stock `super.img` file is 7,416,581,384 bytes, smaller than the physical partition. Its format was not inspected.

### 4.3 Recovery-related observations

- A `recovery` partition is not present in the scatter, GPT dump, or block-name evidence.
- `recovery.img` is absent from `stock_firmware/`.
- `vendor_boot.img` is absent from `stock_firmware/`, although `vendor_boot_a` and `vendor_boot_b` partitions exist.
- `boot.img` is present at exactly the 32 MiB partition size.
- The boot image header, kernel, ramdisk, command line, and recovery strategy remain UNKNOWN because extraction is out of scope for this stage.

Any future recovery design must be based on those image contents and on verified bootloader behavior, not on assumptions from other MT6768 devices.

## 5. Available Evidence

### Present and verified

- 36 stock firmware files, including boot, DTBO, super, modem, preloader, TEE, and AVB payloads.
- MediaTek scatter manifest in text and XML form.
- Stock checksum manifest; values have not been validated.
- 364 device evidence files.
- Full GPT partition listing and block-device mappings.
- `super` logical partition dump.
- Stock `fstab.mt6768`.
- Build, boot-state, platform, and device properties.
- Kernel log, three logcat captures, process/service lists, HAL lists, VINTF, SELinux, and init configuration captures.
- Captured audio/media configuration.
- Stock `installed-files-vendor.txt` and a two-entry ramdisk file list.

### Absent or incomplete

- No extracted boot or vendor_boot ramdisk.
- No extracted kernel or DTBO contents.
- No extracted super logical filesystems.
- No full raw device dump of boot, vendor_boot, or super.
- No TWRP 12.1 source tree.
- No device tree, vendor tree, build scripts, CI configuration, or prior build output.
- No pstore/ramoops evidence.
- Several evidence files are empty, including kernel command line, dm setup table, hardware services, and media codec dump.
- No physical device connection is available from this workspace environment.

## 6. Project Gaps and Blockers

| Item | Classification | Effect |
|---|---|---|
| Recovery partition/image absent from all evidence | VERIFIED | Recovery placement must be determined from `boot.img` and bootloader behavior |
| `vendor_boot.img` absent | VERIFIED | No stock vendor_boot payload is available for direct analysis |
| Boot/super formats and contents uninspected | BLOCKED by audit scope | Cannot yet validate kernel, ramdisk, AVB, or logical filesystem details |
| Exact stock-firmware-to-device build match | UNKNOWN | Firmware provenance must be established before build decisions |
| Checksums unvalidated | UNKNOWN | Payload integrity is not yet confirmed |
| Empty evidence captures | VERIFIED | Limits some runtime and boot analysis |
| No TWRP source/device tree/build tooling in workspace | VERIFIED | Build cannot begin from this workspace alone |
| Credential file present | VERIFIED | Secret-handling must precede any staging or commit |
| Git history | VERIFIED empty | No baseline exists to compare or restore |
| Physical test access | BLOCKED in current environment | Hardware verification cannot be claimed |

## 7. Immediate Next Stage

The next legitimate stage is controlled firmware inspection: identify image formats, validate checksums where practical, unpack read-only working copies outside the originals, and record boot, DTBO, AVB, and super-partition facts in an evidence ledger.

No extraction or device-tree work was performed in this audit.
