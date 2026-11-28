# TWRP Upstream Compatibility Matrix — twrp-12.1 vs the TASK 14 design

**Task:** TASK 15 — Official TWRP 12.1 upstream research and source plan
**Device:** Infinix Note 11 X663 (MT6768)
**Date:** 2026-11-28
**Status:** matrix written; live compatibility not tested (BLOCKED)

## 0. Method

Each upstream source selected in `docs/SOURCE_MANIFEST_PLAN.md` is checked against
the corresponding TASK 14 design element, using the source-level evidence gathered
during TASK 14 and TASK 15. Statuses are PASS, FAIL, BLOCKED, UNVERIFIED.

## 1. Matrix

| Upstream source | Design element it serves | Compatibility verdict | Evidence | Gap |
|---|---|---|---|---|
| `minimal-manifest-twrp/platform_manifest_twrp_aosp` @ `twrp-12.1` | whole build | **VERIFIED** | branch HEAD `6dc117d9…`; README build procedure; three mka targets | build not executed |
| `TeamWin/android_bootable_recovery` @ `android-12.1` | recovery source | **PARTIAL** | source read; built-artifact behaviour unverified | ld.config shape, fstab v2 syntax |
| `TeamWin/android_build` @ `android-12.1` | build system | **VERIFIED** (source-level) | mkbootimg hooks read during TASK 14 | mkbootimg behaviour unverified in build |
| `TeamWin/android_vendor_twrp` @ `android-12.1` | vendor overlay | **PARTIAL** | vendor overlay hooks read during TASK 14 | full HAL library set unverified |
| `ALBINsRAJ2025/recovery_device_infinix_Infinix-X663` @ `twrp12.1-fw-v670` | device + recovery ramdisk | **VERIFIED** (source-level) | BoardConfig, device.mk, twrp_X663.mk, init rc, HAL services | built ramdisk unverified |
| `TeamWin/android_system_security` @ `android-12.1` | SELinux | **PARTIAL** | stock recovery sepolicy read during TASK 14 | allow rules for `/resource` unverified |
| `TeamWin/android_system_vold` @ `android-12.1` | FBE | **VERIFIED** (source-level) | `TW_INCLUDE_CRYPTO_FBE := true` in X663 tree | end-to-end decryption unverified |

## 2. Design elements and their upstream verdicts

### 2.1 Recovery-in-boot (`mka bootimage`)

| Design element | Verdict | Reasoning |
|---|---|---|
| Recovery inside `boot.img` | **APPROVED WITH CONDITIONS** | `BOARD_USES_RECOVERY_AS_BOOT := true` and `TW_HAS_NO_RECOVERY_PARTITION := true` in the X663 tree VERIFY the intended shape; the branch README VERIFIES that the build command must reflect stock recovery location, i.e. `mka bootimage` |
| Standalone `recovery.img` | **REJECTED for this device** | No recovery partition exists by design (`TW_HAS_NO_RECOVERY_PARTITION`) |

### 2.2 Boot header v2 and geometry

| Design element | Verdict | Reasoning |
|---|---|---|
| Header v2 | **APPROVED** | `BOARD_BOOTIMG_HEADER_VERSION := 2` in the X663 tree |
| Geometry reproduction | **APPROVED WITH CONDITIONS** | X663 tree declares `BOARD_KERNEL_BASE 0x40078000`, `BOARD_RAMDISK_OFFSET 0x07c08000`, `BOARD_KERNEL_TAGS_OFFSET 0x0bc08000`, which **differ** from the stock header values `0x40080000`, `0x47c80000`, `0x4bc80000`; the build must force the stock values (Task 14 REQ-BOOT-02) |
| Size ceiling | **APPROVED WITH CONDITIONS** | `BOARD_BOOTIMAGE_PARTITION_SIZE := 33554432`; build must fail rather than truncate (Task 14 REQ-BOOT-06) |

### 2.3 Linker / dynamic loading

| Design element | Verdict | Reasoning |
|---|---|---|
| `ld.config.txt` two-section design | **APPROVED WITH CONDITIONS** | stock recovery has one section (TASK 14 finding); TWRP core + X663 tree supply an alternative (`LD_CONFIG_FILE=/sbin/ld.config.txt`, `LD_LIBRARY_PATH=/system/lib64:/vendor/lib64:/vendor/lib64/hw:/system/lib64/hw`); built-artifact behaviour unverified |
| No `DT_NEEDED` resolution from `/resource` | **APPROVED** (design rule) | TASK 14 REQ-RAM-01/REQ-RAM-02 |

### 2.4 HAL hosting and keymaster

| Design element | Verdict | Reasoning |
|---|---|---|
| HAL services under `u:r:recovery:s0` | **VERIFIED** (source) | `on property:hwservicemanager.ready=true` gate in X663 tree |
| `mcDriverDaemon` device nodes | **APPROVED WITH CONDITIONS** | rules must be in ramdisk `ueventd.rc`; TASK 14 R-06 |
| `libkeymaster4` / `libkeymaster41` in recovery ramdisk | **VERIFIED** (source) | `TARGET_RECOVERY_DEVICE_MODULES` and `RECOVERY_LIBRARY_SOURCE_FILES` in X663 tree |

### 2.5 Encryption

| Design element | Verdict | Reasoning |
|---|---|---|
| FBE / file-based decryption support | **VERIFIED** (source) | `TW_INCLUDE_CRYPTO := true`, `TW_INCLUDE_CRYPTO_FBE := true`, `TW_INCLUDE_FBE_METADATA_DECRYPT := true`; branch note says FDE is not supported, which is compatible with the X663's file-based scheme |
| End-to-end decryption | **UNVERIFIED** | no build, no device test |

### 2.6 SELinux

| Design element | Verdict | Reasoning |
|---|---|---|
| Recovery policy defines vendor types | **VERIFIED** (source) | all eight labels present in stock recovery sepolicy |
| Allow rules for `/resource` | **BLOCKED** | not enumerable without build/policy tooling |
| TWRP policy contents | **UNVERIFIED** | TWRP policy source not yet read in detail |

## 3. Verdicts by design element

| Design element | TASK 14 status | Upstream compatibility verdict | Updated |
|---|---|---|---|
| Boot header v2 + geometry | APPROVED | APPROVED WITH CONDITIONS (device-tree value drift) | 2026-11-28 |
| Minimal recovery kernel | REJECTED → stock kernel | APPROVED (no kernel source) | TASK 14 |
| TWRP bootstrap in ramdisk | APPROVED | PARTIAL | 2026-11-28 |
| Raw EXT4 on `vendor_boot` | APPROVED WITH CONDITIONS | APPROVED (upstream does not consume `vendor_boot` for this) | TASK 14 |
| Libraries from resource partition | REJECTED → two-section linker fix | PARTIAL (mechanism found) | 2026-11-28 |
| Hardware data on partition | APPROVED WITH CONDITIONS | APPROVED | TASK 14 |
| Config files on partition | REJECTED | APPROVED | TASK 14 |
| Recovery must start without partition | APPROVED | APPROVED | TASK 14 |

## 4. Cross-cutting open questions

| # | Question | Blocks | Status |
|---|---|---|---|
| C-1 | Do the X663 device-tree `BOARD_KERNEL_*` values need overriding to the stock header values before `mka bootimage`? | REQ-BOOT-02 | OPEN |
| C-2 | Does the built TWRP 12.1 ramdisk use the X663 `LD_LIBRARY_PATH` export and the `/sbin/ld.config.txt` mechanism? | REQ-RAM-02 | BLOCKED (no build) |
| C-3 | FDE support: irrelevant for X663 (FBE), but confirm TWP's FBE path covers the Trustonic gatekeeper flow. | REQ-RT-04 | BLOCKED (no device test) |
| C-4 | TWRP policy allow rules for `/resource` and recovery exec. | REQ-SEC-02/REQ-SEC-03 | BLOCKED (no build) |

## 5. Conclusion

The `twrp-12.1` upstream source is compatible with the TASK 14 architecture at the
source level, with two conditions that the source evidence has surfaced:

1. The X663 device tree declares boot-geometry values that differ from the stock
   boot header; the build must force the stock values (TASK 14 REQ-BOOT-02).
2. The linker and policy mechanisms the design depends on are source-verified but
   build-verified only.

The remaining work is entirely in the build environment, which this task did not
have.
