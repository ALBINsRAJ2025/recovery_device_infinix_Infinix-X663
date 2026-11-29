# TWRP Build Target Specification — recovery-in-boot

**Task:** TASK 15 — Official TWRP 12.1 upstream research and source plan
**Device:** Infinix Note 11 X663 (MT6768)
**Date:** 2026-11-28
**Status:** spec written; build not run (BLOCKED)

## 0. Decision

For the TASK 14 architecture — recovery shipped inside `boot.img`, secondary raw
EXT4 resource filesystem on the physical `vendor_boot` partition — the build
target of record is:

```text
mka bootimage
```

## 1. Evidence

| # | Evidence | Source | Result |
|---|---|---|---|
| 1 | `BOARD_USES_RECOVERY_AS_BOOT := true` | `ALBINsRAJ2025/recovery_device_infinix_Infinix-X663`, `BoardConfig.mk` | VERIFIED |
| 2 | `TW_HAS_NO_RECOVERY_PARTITION := true` | same | VERIFIED |
| 3 | `TARGET_NO_BOOTLOADER := true` | same | VERIFIED |
| 4 | `TARGET_RECOVERY_FSTAB := $(DEVICE_PATH)/recovery/root/system/etc/recovery.fstab` | same | VERIFIED |
| 5 | Branch README: "The build target is dependent on the device, and should reflect the location of stock recovery on the device." | `minimal-manifest-twrp/platform_manifest_twrp_aosp`, `twrp-12.1` README.md | VERIFIED |
| 6 | Branch README: three image targets — `mka recoveryimage`, `mka bootimage`, `mka vendorbootimage` | same | VERIFIED |
| 7 | TASK 14 verdict: recovery must start without the resource partition and must live in `boot.img` | `docs/TWRP_ARCHITECTURE_DESIGN.md` | VERIFIED (internal) |

Because stock recovery on this device is located in `boot.img`, the architecture
under review places recovery in `boot.img`. The build command that produces a boot
image containing the recovery ramdisk is:

```text
mka bootimage
```

## 2. Targets explicitly not selected

| Target | Command | Disposition |
|---|---|---|
| Standalone recovery image | `mka recoveryimage` | NOT SELECTED — corresponds to a stock recovery partition, which the X663 does not have |
| Vendor boot image | `mka vendorbootimage` | NOT SELECTED — the TASK 14 design rejects a standard Android `vendor_boot` image in favour of a raw EXT4 filesystem |
| GSI / developer image | `mka gsi_*image` | NOT SELECTED — out of scope |

## 3. Image requirements carried from TASK 14 into this build

These are the acceptance criteria the `mka bootimage` output must satisfy; they are
restated here so the build target specification and the implementation
specification cannot drift apart:

| # | Requirement | Acceptance | Status |
|---|---|---|---|
| REQ-BOOT-01 | Boot header version 2 | header_version 2, header_size 1660, v2-only fields | UNVERIFIED (no build) |
| REQ-BOOT-02 | Geometry reproduced exactly | kernel 0x40080000, ramdisk 0x47c80000, tags 0x4bc80000, page 2048, board `CY-X663-H6915`, os_version 12.0.0, os_patch_level 2023-09 | UNVERIFIED (no build) |
| REQ-BOOT-03 | Kernel reused byte-for-byte | SHA-256 equal to stock region | UNVERIFIED (no build) |
| REQ-BOOT-04 | DTB reused byte-for-byte | SHA-256 equal; `dtbo_a` untouched | UNVERIFIED (no build) |
| REQ-BOOT-05 | Command line verbatim | `bootopt=64S3,32N2,64N2 buildvariant=user`, no `androidboot.selinux` | UNVERIFIED (no build) |
| REQ-BOOT-06 | Size ceiling | image ≤ 33,554,432 B; build fails rather than truncates/pads | UNVERIFIED (no build) |
| REQ-BOOT-07 | AVB decision recorded | re-sign with test key or stale descriptor; recorded | BLOCKED (no build) |

### 3.1 Ramdisk budget arithmetic for the recovery-in-boot image

The operative limits are:

```text
compressed recovery ramdisk <= 21,526,528 B
original_image_size        <= 32,505,856 B
final fixed-partition file  = 33,554,432 B on successful AVB packaging
```

These limits reserve 1 MiB between `original_image_size` and the partition end.
The exact component/AVB alignment formula is in
`docs/BOOT_IMAGE_SIZE_BUDGET.md`. The physical zero-slack ramdisk ceiling of
22,566,912 B and the generic `avbtool` acceptance boundary of 22,505,472 B are
validation context, not implementation targets.

The stock recovery ramdisk is 16,201,880 B compressed.

## 4. Host build requirements (expected)

| Item | Expected |
|---|---|
| OS | Ubuntu 20.04 LTS (Android build host) or newer |
| Java | OpenJDK 8/11 |
| Python | 3.x with required modules |
| Repo tool | version supporting `sync-j` |
| Disk | ≥ 250 GB free for the full source tree |
| Toolchain | AOSP GCC 4.9 / Clang |

These are expectations from the AOSP/TWRP build environment, not measurements
taken during TASK 15; the full verification is BLOCKED until the source tree is
initialised.

## 5. Status

| Item | Status |
|---|---|
| Target selected | **PASS** (`mka bootimage`) |
| Target rationale | **VERIFIED** (device tree + README + TASK 14 design) |
| Image requirements validated | BLOCKED (no build) |
| Ramdisk budget arithmetic | PASS (computed) |
| Host build requirements verified | BLOCKED (no source tree) |
