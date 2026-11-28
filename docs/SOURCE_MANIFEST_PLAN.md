# TWRP Source Manifest Plan — twrp-12.1 for the X663

**Task:** TASK 15 — Official TWRP 12.1 upstream research and source plan
**Device:** Infinix Note 11 X663 (MT6768)
**Date:** 2026-11-28
**Status:** plan complete; build environment not initialised (see `docs/TWRP_UPSTREAM_RESEARCH.md`)

## 0. Purpose

This document converts the verified state of the `twrp-12.1` upstream source into
an explicit, minimal, and auditable source plan for the TASK 14 recovery design.

## 1. Source selection

> Branch-set note (TASK 15, verified 2026-11-28): the platform manifest currently
> exposes `twrp-11`, `twrp-12.1`, `twrp-14` and `twrp-14.1`. The task-mandated
> target `twrp-12.1` was selected and is not renamed or deleted; it is, however,
> no longer the newest branch. Commit-level pinning is recommended regardless.

| # | Source repository | Branch / tag / commit | Destination path in source tree | Purpose | Class |
|---|---|---|---|---|---|
| S-01 | `minimal-manifest-twrp/platform_manifest_twrp_aosp` | branch `twrp-12.1` @ `6dc117d9cbd08430daa16db2013560e1c4017fa8` | (repo root) | Official TWRP 12.1 integration manifest | REQUIRED |
| S-02 | `TeamWin/android_build` | branch `android-12.1` @ `1b692e2248609f50a27c48cce53b7445cecdcfc5` | `build/make` | TWRP recovery build system | REQUIRED |
| S-03 | `TeamWin/android_bootable_recovery` | branch `android-12.1` @ `5c3d206a5eeb3d446bcda8248a405a4b278bab5c` | `bootable/recovery` | Recovery source (C++, init rc, sepolicy, resources) | REQUIRED |
| S-04 | `TeamWin/android_vendor_twrp` | branch `android-12.1` @ `664ac3aa7a569d28d902734c741a629a59bab32d` | `vendor/twrp` | TWRP vendor overlay hooks and recovery dependencies | REQUIRED |
| S-05 | `ALBINsRAJ2025/recovery_device_infinix_Infinix-X663` | branch `twrp12.1-fw-v670` @ `3b778d5daefef99f016311b5ab278e0b1f97bda6` | `device/infinix/X663` | X663 TWRP 12.1 device tree and recovery ramdisk content | REQUIRED |

### 1.1 AOSP platform baseline

| Field | Value |
|---|---|
| Platform | Android 12.1 |
| Tag | `android-12.1.0_r4` |
| Ref | `refs/tags/android-12.1.0_r4` |
| `sync-j` | 4 |
| Superproject | `platform/superproject` @ `android-12.1.0_r4` |

### 1.2 Required supporting repositories (as referenced by `twrp-default.xml`)

| # | Repository | Branch | Destination | Purpose |
|---|---|---|---|---|
| S-06 | `TeamWin/android_system_core` | `android-12.1` | `system/core` | Recovery core daemons referenced by recovery init |
| S-07 | `TeamWin/android_system_security` | `android-12.1` | `system/security` | SELinux policy baseline |
| S-08 | `TeamWin/android_system_update_engine` | `android-12.1` | `system/update_engine` | OTA/update verification used by recovery |
| S-09 | `TeamWin/android_system_vold` | `android-12.1` | `system/vold` | FBE/file-based encryption support |
| S-10 | `TeamWin/android_system_extras` | `android-12.1` | `system/extras` | Extras daemon used by recovery |
| S-11 | `TeamWin/android_packages_modules_adb` | `android-12.1` | `packages/modules/adb` | adb daemon in recovery |
| S-12 | `TeamWin/android_external_zip` | `android-12.1` | `external/zip` | ZIP support in recovery |
| S-13 | `TeamWin/external_magisk-prebuilt` | `android-11` | `external/magisk-prebuilt` | Magisk repack binaries referenced by recovery |
| S-14 | `phhusson/vendor_lptools` | `master` | `external/lptools` | Little Partition Tools (MTK partition helpers) |
| S-15 | `TeamWin/external/bash` | `android-12.1` | `external/bash` | bash in recovery |
| S-16 | `TeamWin/external/libncurses` | `lineage-19.1` | `external/libncurses` | ncurses for bash/nano |
| S-17 | `TeamWin/external/nano` | `lineage-19.1` | `external/nano` | nano text editor for recovery |
| S-18 | `LineageOS/android_external_ntfs-3g` | `lineage-18.1` | `external/ntfs-3g` | NTFS support in recovery |
| S-19 | `LineageOS/hardware_interfaces` | `lineage-19.1` | `hardware/interfaces` | HIDL interfaces for recovery HAL hosting |
| S-20 | `LineageOS/prebuilts_tools-lineage` | `lineage-19.1` | `prebuilts/tools-lineage` | lineage-tools (lzma) for recovery |
| S-21 | `TeamWin/android_device_qcom_common` | `android-12.1` | `device/qcom/common` | QCOM device abstraction used by recovery |
| S-22 | `TeamWin/android_device_qcom_twrp-common` | `android-12.1` | `device/qcom/twrp-common` | TWRP QCOM common bits |
| S-23 | `LineageOS/hardware_qcom-caf/bootctrl` | `lineage-19.1-caf` | `hardware/qcom-caf/bootctrl` | Boot control for recovery |
| S-24 | `LineageOS/vendor_qcom_opensource_*` | `lineage-19.1` | `vendor/qcom/opensource/*` | Open-source QCOM HALs used by recovery |

## 2. Required / optional / rejected classification

### 2.1 Required

The set in §1 is the required source set for the TASK 14 recovery design: a
recovery that boots from `boot.img` (kernel + ramdisk + DTB + header v2) and mounts
a raw EXT4 resource filesystem on the physical `vendor_boot` partition.

### 2.2 Optional

- `TeamWin/twrpme` (`master`) — documentation only; not a build source.

### 2.3 Rejected for this build

- `LineageOS/platform/*` repositories listed in `remove-minimal.xml` — removed by
  the manifest.
- `platform/bootable/recovery`, `platform/build`, `platform/build/soong`,
  `platform/external/icu`, `platform/external/libxml2`, `platform/external/sqlite`,
  `platform/packages/modules/adb`, `platform/system/core`, `platform/system/libhidl`,
  `platform/system/libhwbinder`, `platform/system/security`,
  `platform/system/update_engine`, `platform/system/vold`, `platform/system/extras`,
  `platform/hardware/interfaces`, `platform/prebuilts/gcc/*` — all removed or
  substituted by TeamWin / LineageOS forks per `twrp-default.xml`.

## 3. Pinning policy

For reproducible CI:

1. Pin the platform baseline to tag `android-12.1.0_r4`.
2. Pin TeamWin recovery sources to branch head commits recorded in §1
   (`1b692e22…` build, `5c3d206a…` bootable recovery, `664ac3aa…` vendor twrp).
3. Pin the X663 device tree to branch head `3b778d5d…` of `twrp12.1-fw-v670`.
4. Pin LineageOS recovery-support forks to the revisions named in `twrp-default.xml`.

## 5. Source plan status

| Item | Status |
|---|---|
| Manifest branch verified | PASS (HEAD `6dc117d9…`) |
| Recovery source branch verified | PASS (`android-12.1`, head `5c3d206a…`) |
| Build source branch verified | PASS (`android-12.1`, head `1b692e22…`) |
| Device source branch verified | PASS (`twrp12.1-fw-v670`, head `3b778d5d…`) |
| Source tree initialised (repo init/sync) | BLOCKED — environment |
| Source tree synced to full depth | BLOCKED — environment |
| Build executed | BLOCKED — environment |

## 6. Independent review — branch selection and build target (TASK 15)

Read-only, performed directly during TASK 15 (subagent reviewers unavailable —
see R-19 in `docs/ARCHITECTURE_RISK_REGISTER.md`).

| Question | Finding | Verdict |
|---|---|---|
| Is the `twrp-12.1` branch the correct target? | VERIFIED against live manifest; branch not renamed/deleted; however four branches now exist (`twrp-11`, `twrp-12.1`, `twrp-14`, `twrp-14.1`), and `twrp-12.1` is no longer the newest. Task mandate (`Target: TWRP 12.1`) retains the selection. | SELECTED (task-mandated); supersession flagged |
| Is `mka bootimage` the correct build target? | VERIFIED from `BoardConfig.mk` (`BOARD_USES_RECOVERY_AS_BOOT := true`, `TW_HAS_NO_RECOVERY_PARTITION := true`) and branch README (build target reflects stock recovery location; `mka bootimage` = boot image ramdisk). | SELECTED |
| Is `mka recoveryimage` acceptable? | NO — no stock recovery partition on this device. | REJECTED |
| Is `mka vendorbootimage` acceptable? | NO — design rejects a standard Android `vendor_boot` image. | REJECTED |

## 7. Conclusion of the source plan

The source plan for the TASK 14 architecture is written and internally consistent
with the official `twrp-12.1` upstream evidence. The remaining blockers are all
environmental (repo tool, full source tree, build host, build execution) and are
recorded in `docs/TWRP_UPSTREAM_RESEARCH.md` §5.

