# X663 TWRP Device Tree Conventions — twrp-12.1

**Task:** TASK 15 — Official TWRP 12.1 upstream research and source plan
**Device:** Infinix Note 11 X663 (MT6768)
**Date:** 2026-11-28
**Status:** research complete; device tree not created (by design)

## 0. Scope

This document records the conventions that the X663 TWRP 12.1 device tree is
using, and the conventions the TASK 15 source plan expects, so the TASK 14
architecture is expressed in the vocabulary of the upstream source it will be
built from.

## 1. Device makefile naming

Per the `twrp-12.1` branch README special note:

> Device makefile in the device tree and dependencies file should use the "twrp" prefix.

Observed in the X663 tree (`ALBINsRAJ2025/recovery_device_infinix_Infinix-X663`,
branch `twrp12.1-fw-v670`):

| File | Content |
|---|---|
| `twrp_X663.mk` | Product definition: inherits `base.mk`, `core_64_bit_only.mk`, `gsi_keys.mk`, `device/infinix/X663/device.mk`, `vendor/twrp/config/common.mk`; sets `PRODUCT_DEVICE := X663`, `PRODUCT_NAME := twrp_X663`, brand Infinix, model Infinix NOTE 11, manufacturer infinix. |
| `device/infinix/X663/device.mk` | A/B OTA (`AB_OTA_PARTITIONS`), virtual A/B, dynamic partitions, VNDK 31, health HAL 2.1, boot HAL 1.2, fastbootd, mtk_plpath_utils, update engine, TWRP tool packages, recovery modules (`libkeymaster4`, `libkeymaster41`). |

## 2. BoardConfig variables consumed by the recovery path

Observed in the X663 `BoardConfig.mk` (branch `twrp12.1-fw-v670`):

| Variable | Value | Note |
|---|---|---|
| `TARGET_ARCH` / `TARGET_2ND_ARCH` | `arm64` / `arm` | 64-bit primary, 32-bit secondary |
| `TARGET_CPU_ABI` / `TARGET_CPU_ABI2` | `arm64-v8a` / `armeabi-v7a` | runtime A55 |
| `TARGET_CPU_VARIANT` | `generic` | cortex-a53 primary / cortex-a55 secondary |
| `TARGET_BOARD_SUFFIX` | `_64` | 64-bit build suffix |
| `TARGET_BOARD_PLATFORM` | `mt6768` | |
| `TARGET_BOOTLOADER_BOARD_NAME` | `Infinix-X663` | |
| `TARGET_NO_BOOTLOADER` | `true` | recovery-only build |
| `BOARD_KERNEL_IMAGE_NAME` | `Image` | prebuilt kernel name |
| `BOARD_KERNEL_CMDLINE` | `bootopt=64S3,32N2,64N2 buildvariant=user` | verbatim, no `androidboot.selinux` |
| `BOARD_BOOTIMG_HEADER_VERSION` | `2` | |
| `BOARD_KERNEL_BASE` | `0x40078000` | **differs from stock header value `0x40080000`** — cross-check item |
| `BOARD_KERNEL_PAGESIZE` | `2048` | |
| `BOARD_RAMDISK_OFFSET` | `0x07c08000` | **differs from stock header value `0x47c80000`** — cross-check item |
| `BOARD_KERNEL_TAGS_OFFSET` | `0x0bc08000` | **differs from stock header value `0x4bc80000`** — cross-check item |
| `BOARD_MKBOOTIMG_ARGS` | `--ramdisk_offset`, `--tags_offset`, `--dtb`, `--header_version` | |
| `BOARD_AVB_ENABLE` | `true` | |
| `BOARD_AVB_VBMETA_SYSTEM` | `system system_ext` | |
| `BOARD_AVB_VBMETA_VENDOR` | `vendor product` | |
| `BOARD_AVB_RECOVERY_KEY_PATH` / `_ALGORITHM` / `_ROLLBACK_INDEX` / `_ROLLBACK_INDEX_LOCATION` | test key / SHA256_RSA2048 / … / 3 | |
| `BOARD_AVB_MAKE_VBMETA_IMAGE_ARGS += --flags 3` | | vbmeta flags |
| `BOARD_SUPER_PARTITION_SIZE` / `BOARD_MAIN_SIZE` / `BOARD_MAIN_PARTITION_LIST` | `7755374592` / `7753277440` / `system system_ext vendor product` | |
| `BOARD_FLASH_BLOCK_SIZE` | `131072` | |
| `BOARD_USES_METADATA_PARTITION` | `true` | |
| `BOARD_USES_PRODUCTIMAGE` | `true` | |
| `TARGET_USERIMAGES_USE_EXT4` / `_F2FS` | `true` / `true` | |
| `BOARD_USERDATAIMAGE_FILE_SYSTEM_TYPE` | `f2fs` | |
| `BOARD_BUILD_SYSTEM_ROOT_IMAGE` | `false` | |
| `BOARD_SUPPRESS_SECURE_ERASE` | `true` | |
| `TARGET_RECOVERY_PIXEL_FORMAT` | `RGBX_8888` | |
| `TARGET_SCREEN_DENSITY` / `_HEIGHT` / `_WIDTH` | `420` / `2400` / `1080` | |
| `TW_THEME` | `portrait_hdpi` | |
| `TW_HAS_NO_RECOVERY_PARTITION` | `true` | recovery lives in boot |
| `BOARD_USES_RECOVERY_AS_BOOT` | `true` | recovery lives in boot |
| `TW_INCLUDE_FASTBOOTD` | `true` | |
| `TW_INCLUDE_INJECTTWRP` | `false` | |
| `TW_INCLUDE_CRYPTO` / `_FBE` / `_FBE_METADATA_DECRYPT` | `true` / `true` / `true` | |
| `BOARD_ROOT_EXTRA_FOLDERS += metadata` | | |
| `TW_INCLUDE_LPTOOLS` / `_NTFS_3G` / `_BASH` / `_NANO` / `_SUPERSU` / `_PYTHON` / `_REPACKTOOLS` / `_FB2PNG` | `true` / `true` / `true` / `true` / `true` / `true` / `true` / `true` | |
| `TW_EXCLUDE_DEFAULT_USB_INIT` | `true` | |
| `TW_EXCLUDE_TWRPAPP` | `true` | |
| `TW_EXCLUDE_APEX` | `true` | |
| `TW_USE_TOOLBOX` / `TW_ENABLE_ALL_PARTITION_TOOLS` | `true` / `true` | |
| `RECOVERY_SDCARD_ON_DATA` | `true` | |
| `BOARD_SUPPRESS_EMMC_WIPE` | `true` | |

## 3. Init rc conventions expected by the design

From the TASK 14 source findings (TeamWin recovery + X663 device tree):

| Mechanism | Value | Source |
|---|---|---|
| `LD_LIBRARY_PATH` (TWRP core) | `/sbin` | TWRP `etc/init.rc` |
| `LD_CONFIG_FILE` (TWRP core) | `/sbin/ld.config.txt` | TWRP `etc/init.rc` |
| `ldconfigtxt` oneshot | `service ldconfigtxt /sbin/touch /sbin/ld.config.txt` | TWRP `etc/init.recovery.service22.rc` |
| `LD_LIBRARY_PATH` (X663 TWRP device tree) | `/system/lib64:/vendor/lib64:/vendor/lib64/hw:/system/lib64/hw` | `on init` in X663 `init.recovery.mt6768.rc` |
| `install_keyring` | `on fs` | X663 device tree |
| HAL start gate | `on property:hwservicemanager.ready=true` | X663 device tree |
| HAL seclabel | `u:r:recovery:s0` | X663 device tree |
| HAL services | `vendor.gatekeeper-1-0`, `keymaster-4-1`, `keymaster_attestation-1-1`, `mobicore` | X663 device tree |
| State staging | `/metadata/twrp` | TWRP |
| Storage/log paths | `tw.storage.path`, `tw.log.path` | TWRP |

## 4. Fstab conventions

- TWRP recovery fstab: `TARGET_RECOVERY_FSTAB := $(DEVICE_PATH)/recovery/root/system/etc/recovery.fstab`.
- Stock template: `vendor/mediatek/proprietary/hardware/fstab/mt6768/fstab.in.mt6768`.

## 5. Conventions not yet applied

The following must be confirmed against the built ramdisk before the device tree
is written; they are recorded here as expectations, not decisions:

1. The exact shape of the built `/sbin/ld.config.txt`.
2. Whether the built ramdisk copies the X663 `LD_LIBRARY_PATH` export into the
   environment of the recovery services that need it.
3. The `recovery.fstab` v2 syntax used by this branch (the X663 tree overrides it
   via `TARGET_RECOVERY_FSTAB`).

## 6. Status

| Item | Status |
|---|---|
| Device makefile naming convention | VERIFIED (from device tree) |
| BoardConfig variables consumed | VERIFIED (from device tree) |
| Some values differ from stock boot header | VERIFIED (cross-check item open) |
| Init rc / fstab mechanism | VERIFIED (from source) |
| Built-artifact behaviour | BLOCKED — no build |
