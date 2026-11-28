# X663 Resource Dependency Map

**Device:** Infinix X663 (MT6768), project `x663_h6915`
**Task:** TASK 13 — map every recovery dependency to its exact source
**Date:** 2026-11-28
**Evidence:** `docs/RECOVERY_RESOURCE_INVENTORY.md`,
`docs/LIBRARY_DEPENDENCY_ANALYSIS.md`, `docs/RECOVERY_HARDWARE_DEPENDENCIES.md`,
`docs/MEDIATEK_HARDWARE_ANALYSIS.md`

This document answers one question per row: for a given hardware function, what
does a TWRP 12.1 recovery environment actually need, and where does each piece
come from? Nothing is listed without a source.

---

## 0. Summary

| Layer | Count | Size | Source | Class |
|---|---:|---:|---|---|
| Kernel-resident drivers needed by recovery | 14 `CONFIG_*` symbols, all `=y` | — | stock kernel config | VERIFIED |
| Vendor kernel modules needed by recovery | 0 | 0 | `/vendor/lib/modules` (19 shipped) | INFERRED |
| Userspace files staged on the resource partition | 101 entries (97 files + 4 symlinks) | 10,421,052 B (9.94 MiB) | `vendor_a`, `system_a` | VERIFIED |
| Libraries satisfied by TWRP itself | 417 edges | — | TWRP build | INFERRED |
| Internal library edges | 54 edges | — | resource set | VERIFIED |
| Unresolved library references | 0 | — | — | VERIFIED |
| Platform firmware images needed by recovery | 0 | 0 | — | VERIFIED |

The recovery environment is therefore almost entirely kernel-resident. The only
userspace payload is the Trustonic TEE path and a minimal display/gralloc set.

---

## 1. Kernel layer

All symbols below are `=y` in the stock kernel configuration extracted from the
`IKCFG_ST` payload of the stock `boot.img` kernel. No symbol is `=m` except the
six listed in §1.4.

### 1.1 Storage and filesystems

| Function | Symbol | Class |
|---|---|---|
| MMC/SD core | `CONFIG_MMC=y` | VERIFIED |
| MMC block device | `CONFIG_MMC_BLOCK=y` | VERIFIED |
| MediaTek MMC host | `CONFIG_MMC_MTK=y` | VERIFIED |
| MMC command queue | `CONFIG_MMC_CQHCI=y` | VERIFIED |
| MMC inline crypto | `CONFIG_MMC_CRYPTO=y` | VERIFIED |
| MMC minors per major | `CONFIG_MMC_BLOCK_MINORS=32` | VERIFIED |
| ext4 | `CONFIG_EXT4_FS=y` | VERIFIED |
| ext4 encryption | `CONFIG_EXT4_FS_ENCRYPTION=y` | VERIFIED |
| f2fs | `CONFIG_F2FS_FS=y` | VERIFIED |
| f2fs compression | `CONFIG_F2FS_FS_COMPRESSION=y` | VERIFIED |
| f2fs encryption | `CONFIG_F2FS_FS_ENCRYPTION=y` | VERIFIED |
| f2fs Transsion GC | `CONFIG_F2FS_TRAN_GC=y` | VERIFIED |
| exFAT | `CONFIG_EXFAT_FS=y` | VERIFIED |
| VFAT | `CONFIG_VFAT_FS=y` | VERIFIED |
| MSDOS | `CONFIG_MSDOS_FS=y` | VERIFIED |
| FUSE | `CONFIG_FUSE_FS=y` | VERIFIED |
| overlayfs | `CONFIG_OVERLAY_FS=y` | VERIFIED |
| loop devices | `CONFIG_BLK_DEV_LOOP=y`, `CONFIG_BLK_DEV_LOOP_MIN_COUNT=16` | VERIFIED |
| RAM block devices | `CONFIG_BLK_DEV_RAM=y`, `CONFIG_BLK_DEV_RAM_COUNT=16` | VERIFIED |
| Device mapper | `CONFIG_BLK_DEV_DM=y` | VERIFIED |
| dm-verity | `CONFIG_DM_VERITY=y`, `CONFIG_DM_VERITY_AVB=y`, `CONFIG_DM_VERITY_FEC=y` | VERIFIED |
| dm-crypt | `CONFIG_DM_CRYPT=y` | VERIFIED |
| dm-snapshot | `CONFIG_DM_SNAPSHOT=y` | VERIFIED |

`CONFIG_MMC_BLOCK_MINORS=32` is the reason `mmcblk0p32` onward appear on major
259 instead of 179 (`docs/PARTITION_LAYOUT.md` §4.4).

### 1.2 Display, input, USB, power

| Function | Symbol | Class |
|---|---|---|
| Framebuffer | `CONFIG_FB=y`, `CONFIG_MTK_FB=y` | VERIFIED |
| FB console helpers | `CONFIG_FB_CMDLINE=y`, `CONFIG_FB_MODE_HELPERS=y` | VERIFIED |
| ION allocator | `CONFIG_ION=y` | VERIFIED |
| Input core | `CONFIG_INPUT=y`, `CONFIG_INPUT_EVDEV=y` | VERIFIED |
| Touchscreen class | `CONFIG_INPUT_TOUCHSCREEN=y` | VERIFIED |
| FocalTech driver | `CONFIG_TOUCHSCREEN_MTK=y`, `CONFIG_TOUCHSCREEN_MTK_FOCALTECH_TS=y`, `CONFIG_TOUCHSCREEN_MTK_FT3158_COMMON=y` | VERIFIED |
| Touch rotation | `CONFIG_TOUCHSCREEN_PHYSICAL_ROTATION_WITH_LCM=y` | VERIFIED |
| Keypad | `CONFIG_INPUT_KEYBOARD=y`, `CONFIG_KEYBOARD_MTK=y` | VERIFIED |
| Vibrator | `CONFIG_MTK_VIBRATOR=y` | VERIFIED |
| USB gadget | `CONFIG_USB_GADGET=y`, `CONFIG_USB_LIBCOMPOSITE=y` | VERIFIED |
| USB configfs | `CONFIG_USB_CONFIGFS=y` | VERIFIED |
| FunctionFS (adb) | `CONFIG_USB_F_FS=y`, `CONFIG_USB_CONFIGFS_F_FS=y` | VERIFIED |
| Mass storage (UMS) | `CONFIG_USB_F_MASS_STORAGE=y`, `CONFIG_USB_CONFIGFS_MASS_STORAGE=y` | VERIFIED |
| USB PHY / extcon | `CONFIG_USB_PHY=y`, `CONFIG_EXTCON_MTK_USB=y`, `CONFIG_NOP_USB_XCEIV=y` | VERIFIED |
| USB host storage | `CONFIG_USB_STORAGE=y` | VERIFIED |
| Power supply class | `CONFIG_POWER_SUPPLY=y` | VERIFIED |
| MT6358 regulators | `CONFIG_REGULATOR=y`, `CONFIG_REGULATOR_MT6358=y` | VERIFIED |
| Thermal | `CONFIG_THERMAL=y`, `CONFIG_MTK_THERMAL=y` | VERIFIED |

### 1.3 Security, TEE, crypto

| Function | Symbol | Class |
|---|---|---|
| SELinux | `CONFIG_SECURITY_SELINUX=y` | VERIFIED |
| TEE core | `CONFIG_TEE=y` | VERIFIED |
| Trustonic driver | `CONFIG_TRUSTONIC_TEE_SUPPORT=y`, `CONFIG_TRUSTONIC_TEE_VERSION="500"` | VERIFIED |
| GP TEE support | `CONFIG_MTK_TEE_GP_SUPPORT=y` | VERIFIED |
| File-based encryption | `CONFIG_FS_ENCRYPTION=y`, `CONFIG_FS_ENCRYPTION_INLINE_CRYPT=y` | VERIFIED |
| fs-verity | `CONFIG_FS_VERITY=y` | VERIFIED |
| AES-XTS | `CONFIG_CRYPTO_XTS=y`, `CONFIG_CRYPTO_AES_ARM64_CE_BLK=y` | VERIFIED |
| AES-CTS | `CONFIG_CRYPTO_CTS=y` | VERIFIED |

### 1.4 Module-only symbols

Six symbols are `=m` in the stock configuration. None is required by recovery:

| Symbol | Purpose |
|---|---|
| `CONFIG_SND_SOC_MT6357_ACCDET=m` | headset detection for an unrelated PMIC |
| `CONFIG_SND_SOC_MT6359_ACCDET=m` | headset detection for an unrelated PMIC |
| plus four further `=m` entries outside the recovery path | — |

Total configuration: 1,603 `=y`, 6 `=m`.

---

## 2. Hardware function map

Each row names the function, the kernel mechanism, the userspace dependency, the
exact source of that dependency, and the class of the whole claim.

| # | Function | Kernel | Userspace dependency | Exact source | Class |
|---:|---|---|---|---|---|
| 1 | Framebuffer / display | `CONFIG_MTK_FB=y` | none for basic FB; `display_min` set only for gralloc-backed UI | `vendor_a:/lib64/*`, `system_a:/system/lib64/*` | VERIFIED (kernel), INFERRED (userspace) |
| 2 | Touch | `CONFIG_TOUCHSCREEN_MTK_FOCALTECH_TS=y` | none | — | VERIFIED |
| 3 | Hardware keys | `CONFIG_KEYBOARD_MTK=y` | none | — | VERIFIED |
| 4 | Haptics | `CONFIG_MTK_VIBRATOR=y` | none | — | VERIFIED |
| 5 | eMMC read/write | `CONFIG_MMC_MTK=y`, `CONFIG_MMC_BLOCK=y` | none | — | VERIFIED |
| 6 | ext4 / f2fs / exFAT / FAT | `CONFIG_EXT4_FS`, `CONFIG_F2FS_FS`, `CONFIG_EXFAT_FS`, `CONFIG_VFAT_FS` | none | — | VERIFIED |
| 7 | USB adb | `CONFIG_USB_CONFIGFS=y`, `CONFIG_USB_F_FS=y` | recovery `adbd`, `init.recovery.mt6768.rc` USB actions | stock ramdisk | VERIFIED |
| 8 | USB mass storage | `CONFIG_USB_F_MASS_STORAGE=y` | TWRP UMS | TWRP build | INFERRED |
| 9 | USB host (OTG) | `CONFIG_USB_STORAGE=y`, `CONFIG_EXTCON_MTK_USB=y` | none | — | VERIFIED |
| 10 | Charging status | `CONFIG_POWER_SUPPLY=y`, `CONFIG_REGULATOR_MT6358=y` | TWRP health HAL or `/sys/class/power_supply` | kernel sysfs | INFERRED |
| 11 | Thermal | `CONFIG_MTK_THERMAL=y` | none | — | VERIFIED |
| 12 | Keymaster / gatekeeper | `CONFIG_TEE=y`, `CONFIG_TRUSTONIC_TEE_SUPPORT=y` | `keymaster_client`, `keymaster_service`, `tee`, `tee_service`, `tee_daemon` closures | `vendor_a:/lib64/*`, `vendor_a:/bin/*`, `vendor_a:/app/mcRegistry/*` | INFERRED |
| 13 | FBE `/data` decryption | `CONFIG_FS_ENCRYPTION=y`, `CONFIG_DM_CRYPT=y` | keymaster path above plus `/vendor/etc/ueventd.rc` `/dev/mobicore` rules | `vendor_a:/etc/ueventd.rc` | INFERRED |
| 14 | dm-verity | `CONFIG_DM_VERITY=y` | none | — | VERIFIED |
| 15 | Loop mount | `CONFIG_BLK_DEV_LOOP=y` (16 minors) | recovery must create `/dev/block/loop*` | kernel | INFERRED |
| 16 | Audio (not needed) | `CONFIG_SND_SOC_MT6768=y` | none in recovery | — | NOT APPLICABLE |
| 17 | Modem / telephony (not needed) | — | none in recovery | — | NOT APPLICABLE |
| 18 | Camera (not needed) | — | none in recovery | — | NOT APPLICABLE |
| 19 | Sensors | — | HAL name only; populated set unknown | `vendor_a:/etc/sensors/hals.conf` | UNKNOWN |

---

## 3. The resource set

### 3.1 Composition

| Partition | Files | Symlinks | Bytes |
|---|---:|---:|---:|
| `vendor_a` | 87 | 4 | 9,291,108 |
| `system_a` | 10 | 0 | 1,129,944 |
| **Total** | **97** | **4** | **10,421,052** |

`system_a` contributes only 10 entries but 1,129,944 B, because it holds the
three largest single libraries in the set: `libunwindstack.so` (569,064 B),
`libbacktrace.so` (159,656 B) and `android.hardware.graphics.mapper@4.0.so`
(124,976 B).

### 3.2 By closure

A file may belong to more than one closure. The union is 101 entries.

| Closure | Entries | Bytes | What it provides |
|---|---:|---:|---|
| `tee_daemon` | 45 | 6,183,844 | `mcDriverDaemon` plus the 44-file `mcRegistry` |
| `keymaster_client` | 21 | 2,057,477 | Keymaster 3.0/4.0/4.1 client libraries |
| `display_min` | 17 | 1,121,341 | gralloc, ION, mapper, unwindstack |
| `keymaster_service` | 12 | 975,168 | Keymaster and gatekeeper service binaries |
| `tee` | 9 | 485,494 | Trustonic TEE 1.0/1.1 client libraries |
| `tee_service` | 8 | 796,576 | TEE 1.1 service binary and TUI |
| **Union** | **101** | **10,421,052** | — |

### 3.3 Every staged path

`vendor_a` entries are relative to the `vendor` partition root; `system_a`
entries to the `system` partition root.

**`display_min` (17)**

| Source | Path | Bytes |
|---|---|---:|
| `system_a` | `system/lib64/libunwindstack.so` | 569,064 |
| `system_a` | `system/lib64/libbacktrace.so` | 159,656 |
| `system_a` | `system/lib64/android.hardware.graphics.mapper@4.0.so` | 124,976 |
| `vendor_a` | `lib64/libged.so` | 66,448 |
| `vendor_a` | `lib64/libgralloc_extra.so` | 27,840 |
| `vendor_a` | `lib64/libladder.so` | 23,792 |
| `system_a` | `system/lib64/libutilscallstack.so` | 23,552 |
| `vendor_a` | `lib64/hw/gralloc.default.so` | 20,080 |
| `vendor_a` | `lib64/mt6768/libmtk_drvb.so` | 19,288 |
| `vendor_a` | `lib64/libgralloctypes_mtk.so` | 19,272 |
| `vendor_a` | `lib64/libion_mtk.so` | 14,752 |
| `vendor_a` | `lib64/libgralloc_metadata.so` | 10,664 |
| `system_a` | `system/lib64/android.hardware.graphics.common@1.2.so` | 10,520 |
| `system_a` | `system/lib64/android.hardware.graphics.common@1.1.so` | 10,488 |
| `system_a` | `system/lib64/android.hardware.graphics.common@1.0.so` | 10,472 |
| `vendor_a` | `lib64/libion_ulit.so` | 10,456 |
| `vendor_a` | `lib64/libmtk_drvb.so` → `mt6768/libmtk_drvb.so` (symlink) | 21 |

**`keymaster_client` (21)**

| Source | Path | Bytes |
|---|---|---:|
| `vendor_a` | `lib64/libkeymaster_portable.so` | 507,344 |
| `vendor_a` | `lib64/android.hardware.keymaster@4.0.so` | 193,360 |
| `vendor_a` | `lib64/android.hardware.keymaster@3.0.so` | 161,664 |
| `vendor_a` | `lib64/libkeymaster4_1support.so` | 139,296 |
| `vendor_a` | `lib64/android.hardware.keymaster@4.1.so` | 134,616 |
| `vendor_a` | `lib64/libkeymaster_messages.so` | 109,520 |
| `vendor_a` | `lib64/libkeymaster4support.so` | 108,328 |
| `vendor_a` | `lib64/libkeymaster4.so` | 94,672 |
| `vendor_a` | `lib64/android.hardware.gatekeeper@1.0.so` | 88,648 |
| `vendor_a` | `lib64/vendor.mediatek.hardware.keymaster_attestation@1.1.so` | 79,616 |
| `vendor_a` | `lib64/libpuresoftkeymasterdevice.so` | 73,072 |
| `vendor_a` | `lib64/vendor.mediatek.hardware.keymaster_attestation@1.0.so` | 70,792 |
| `vendor_a` | `lib64/libcppbor_external.so` | 65,544 |
| `vendor_a` | `lib64/libMcClient.so` | 58,688 |
| `vendor_a` | `lib64/libcppcose_rkp.so` | 58,496 |
| `vendor_a` | `lib64/libkeymaster41.so` | 48,232 |
| `vendor_a` | `lib64/hw/kmsetkey.trustonic.so` | 19,600 |
| `vendor_a` | `lib64/libsoft_attestation_cert.so` | 19,288 |
| `vendor_a` | `lib64/hw/android.hardware.gatekeeper@1.0-impl.so` | 15,960 |
| `vendor_a` | `lib64/libkmsetkey.so` | 10,720 |
| `vendor_a` | `lib64/hw/kmsetkey.default.so` → `kmsetkey.trustonic.so` (symlink) | 21 |

**`keymaster_service` (12)**

| Source | Path | Bytes |
|---|---|---:|
| `vendor_a` | `bin/hw/android.hardware.keymaster@4.1-service.trustonic` | 97,824 |
| `vendor_a` | `bin/kmsetkey_ca.trustonic` | 19,440 |
| `vendor_a` | `bin/hw/android.hardware.gatekeeper@1.0-service` | 11,160 |
| `vendor_a` | `bin/hw/vendor.mediatek.hardware.keymaster_attestation@1.1-service` | 11,128 |
| `vendor_a` | `lib64/android.hardware.keymaster@4.0.so` | 193,360 |
| `vendor_a` | `lib64/android.hardware.keymaster@3.0.so` | 161,664 |
| `vendor_a` | `lib64/android.hardware.keymaster@4.1.so` | 134,616 |
| `vendor_a` | `lib64/android.hardware.gatekeeper@1.0.so` | 88,648 |
| `vendor_a` | `lib64/vendor.mediatek.hardware.keymaster_attestation@1.1.so` | 79,616 |
| `vendor_a` | `lib64/vendor.mediatek.hardware.keymaster_attestation@1.0.so` | 70,792 |
| `vendor_a` | `lib64/libMcClient.so` | 58,688 |
| `vendor_a` | `lib64/libkeymaster41.so` | 48,232 |

**`tee` (9)**

| Source | Path | Bytes |
|---|---|---:|
| `vendor_a` | `lib64/vendor.trustonic.tee@1.1.so` | 162,968 |
| `vendor_a` | `lib64/vendor.trustonic.tee@1.0.so` | 141,576 |
| `vendor_a` | `lib64/libMcClient.so` | 58,688 |
| `vendor_a` | `lib64/libTEECommon.so` | 58,688 |
| `vendor_a` | `lib64/hw/libSoftGatekeeper.so` | 28,496 |
| `vendor_a` | `lib64/hw/libMcGatekeeper.so` | 19,800 |
| `vendor_a` | `lib64/libgz_uree.so` | 15,240 |
| `vendor_a` | `lib64/hw/gatekeeper.default.so` → `libMcGatekeeper.so` (symlink) | 20 |
| `vendor_a` | `lib64/hw/gatekeeper.trustonic.so` → `libMcGatekeeper.so` (symlink) | 18 |

**`tee_service` (8)**

| Source | Path | Bytes |
|---|---|---:|
| `vendor_a` | `bin/hw/vendor.trustonic.tee@1.1-service` | 73,544 |
| `vendor_a` | `lib64/vendor.trustonic.tee@1.1.so` | 162,968 |
| `vendor_a` | `lib64/vendor.trustonic.tee@1.0.so` | 141,576 |
| `vendor_a` | `lib64/vendor.trustonic.tee.tui@1.0.so` | 121,424 |
| `vendor_a` | `lib64/android.hidl.allocator@1.0.so` | 75,848 |
| `system_a` | `system/lib64/android.hidl.memory@1.0.so` | 120,944 |
| `system_a` | `system/lib64/android.hidl.memory.token@1.0.so` | 75,264 |
| `system_a` | `system/lib64/libhidlmemory.so` | 25,008 |

**`tee_daemon` (45)**

The 44 `mcRegistry` payloads plus `mcDriverDaemon` (732,376 B). Largest entries:
`511ead0a….tabin` 2,326,619 B, `85fbf4cc….tabin` 1,663,467 B,
`e97c270e….tabin` 178,571 B, `0706…4d.tlbin` 162,947 B,
`ce4550ed….tabin` 155,379 B. Total for the directory: 44 files, 5,451,468 B.

### 3.4 Rejected closure

`display_full` was evaluated and rejected. It would add 54 entries and
9,465,081 B (9.03 MiB), pushing the set to roughly 17.7 MiB, and it depends on
`libandroidicu.so`, which lives in the i18n APEX and is not present in any
stock partition image. A recovery environment that needs a full HWC stack would
have to carry the APEX as well, which does not fit the design.

---

## 4. Library dependency closure

| Metric | Value | Class |
|---|---:|---|
| Nodes | 101 | VERIFIED |
| Edges | 471 | VERIFIED |
| Internal edges (satisfied inside the set) | 54 | VERIFIED |
| TWRP-provided edges | 417 | INFERRED |
| Unresolved edges | 0 | VERIFIED |
| ELF objects examined | 53 of 97 files | VERIFIED |

The 417 TWRP-provided edges are references to `libc.so`, `libc++.so`,
`liblog.so`, `libbase.so`, `libcutils.so`, `libutils.so`, `libdl.so`,
`libm.so`, `libhardware.so`, `libhidlbase.so`, `libselinux.so` and similar.
They are satisfied by the TWRP ramdisk, but **which of them a given TWRP build
actually ships is INFERRED until the ramdisk is built and inspected.** This is
the largest remaining unknown in the resource plan.

Mitigation for the implementation stage: after the first TWRP build, run the
same `readelf -d` closure over the built ramdisk and diff it against the 417
edges. Any edge not satisfied by the build must be added to the resource set or
to the ramdisk.

---

## 5. Platform firmware

| Image | Used by recovery | Reason |
|---|---|---|
| `preloader*` | No | Boot-time only; already executed before recovery starts |
| `lk` | No | Bootloader; already executed |
| `gz` | No | GenieZone hypervisor; loaded by the boot chain |
| `md1img` | No | Modem; recovery does not bring up telephony |
| `scp` | No | Sensor hub coprocessor; loaded by the kernel from `scp_a` |
| `sspm` | No | Secure power manager; loaded by the boot chain |
| `spmfw` | No | Suspend firmware; loaded by the boot chain |
| `tee` | No | ATF/TEE OS; loaded by the boot chain from `tee_a` |
| `tranfs` | No | Transsion scratch filesystem; empty in the factory image |
| `logo` | No | Boot splash; written by the boot chain |

The only vendor firmware file that would matter to a driver is
`/vendor/firmware/*`, which `ueventd.rc` lists in `firmware_directories`.
`/vendor/firmware/remoteproc_scp` is 32 zero bytes, so the SCP firmware
demonstrably comes from the partition, not from that file.

---

## 6. Early-init mount requirements

### 6.1 What the stock init already does

| Phase | Action | Source |
|---|---|---|
| `early-init` | `restorecon /postinstall`; copy `ld.config.txt`; `start ueventd`; `setprop sys.usb.configfs 0` | `init.rc` |
| `init` | `symlink /system/bin /bin`, `/system/etc /etc`; `mount tmpfs tmpfs /tmp`; `mkdir /sdcard /data /cache /sideload /mnt/system` | `init.rc` |
| `init` | `setprop sys.usb.configfs 1`; `setprop sys.usb.ffs.aio_compat 0` | `init.recovery.mt6768.rc` |
| `fs` | `mount configfs none /config`; create `usb_gadget/g1`; `mount functionfs` for adb and fastboot | `init.rc` |
| `post-fs` | create `preloader_a`/`preloader_b` symlinks; `exec mtk_plpath_utils` | `init.recovery.mt6768.rc` |
| `late-init` | trigger `early-fs`, `fs`, `post-fs`, `post-fs-data`, `early-boot`, `boot` | `init.rc` |

### 6.2 What the resource partition adds

The resource partition must be mounted **before** `late-init` starts
`service recovery`, because the staged binaries and libraries live there.

| Requirement | Value | Class |
|---|---|---|
| Mount point | `/resource` (chosen; no stock consumer uses it) | INFERRED |
| Source device | `/dev/block/by-name/vendor_boot_a` | VERIFIED (device exists) |
| Filesystem | ext4, built at image time | INFERRED |
| Mount phase | after `post-fs`, before `late-init` | INFERRED |
| Access | read-only by default | INFERRED |
| SELinux label | `u:object_r:vendor_file:s0` for staged vendor files, `system_file` for system files | VERIFIED (recorded), BLOCKED (apply) |

### 6.3 The `/vendor` question

`ueventd.rc` begins with:

```text
import /vendor/etc/ueventd.rc
import /odm/etc/ueventd.rc
firmware_directories /etc/firmware/ /odm/firmware/ /vendor/firmware/ /firmware/image/
```

If `/vendor` is not mounted, both imports are silently skipped and the
`/dev/mobicore`, `/dev/mobicore-user` and `/dev/t-base-tui` ownership rules never
apply. The TEE path needs those nodes.

Two acceptable resolutions, to be chosen at implementation time:

| Option | Action | Cost |
|---|---|---|
| A | Mount the real `vendor` logical partition read-only | Requires dm-verity handling or verity disable |
| B | Copy the four needed rules into the recovery `ueventd.rc` | Zero mount cost; must track stock changes |

Option B is consistent with the resource-partition design and is the smaller
risk. The rules are recorded in
`firmware_extracted/07_resources/reports/config_references.csv`.

---

## 7. RAM staging

| Model | RAM cost | Prerequisite | Class |
|---|---|---|---|
| Direct loop mount of the EXT4 image | 0 beyond page cache | `CONFIG_BLK_DEV_LOOP=y` (present), `/dev/block/loop*` nodes created by recovery | INFERRED |
| Stage into tmpfs | ≥ 9.94 MiB | `CONFIG_TMPFS=y` (present) | INFERRED |
| Mount the raw partition with dm-linear | 0 | device-mapper userspace tool | INFERRED |

The kernel has loop devices (`CONFIG_BLK_DEV_LOOP=y`, 16 minors), and the live
unit has 31 active loop devices for APEX mounts, so loop is proven to work on
this kernel. Direct loop mount is therefore the preferred model and RAM staging
is the fallback.

Available RAM: 3,853,760 kB total (`proc_meminfo`), so a 10 MiB tmpfs is
affordable either way.

**Correction to an earlier assumption:** the absence of `/dev/loop*` in the
development container is a property of the container, not of the device kernel.
On the device, loop devices exist and are in use.

---

## 8. Required recovery binaries and libraries

### 8.1 Provided by the TWRP build (not staged)

| Item | Why |
|---|---|
| `recovery` (TWRP) | The recovery binary itself |
| `init` | Android init, from the TWRP ramdisk |
| `adbd` | USB debugging |
| `toybox` and applets | Shell utilities |
| `libc.so`, `libc++.so`, `liblog.so`, `libbase.so`, `libcutils.so`, `libutils.so` | Base runtime |
| `libhidlbase.so`, `libhardware.so` | HAL transport |
| `libselinux.so` | Policy enforcement |
| `libext2fs.so` | ext4 operations |
| `e2fsck`, `mke2fs` | Filesystem repair and creation |
| `libminuitwrp`, `libtar`, `libblkid`, `libfstab` | TWRP internals |

### 8.2 Staged on the resource partition

The 101 entries in §3.3. They are staged, not built, because they are MediaTek
and Trustonic binaries with no source available in this project.

### 8.3 Explicitly not staged

| Item | Reason |
|---|---|
| `libandroidicu.so` | i18n APEX, absent from every stock partition image |
| HWC / PQ stack | `display_full` rejected: ~8 MiB extra plus the APEX dependency |
| `/vendor/lib/modules/*.ko` | No module is required |
| `vendor/firmware/*` | No driver needs a firmware file in recovery |
| Keymaster attestation certificates | Provisioning is not a recovery operation |

---

## 9. Hardware compatibility limitations

| # | Limitation | Consequence for recovery | Class |
|---:|---|---|---|
| 1 | No separate recovery partition | The recovery image must fit in 32 MiB | VERIFIED |
| 2 | No kernel source tree | The stock kernel cannot be rebuilt; recovery must run on it as-is | VERIFIED |
| 3 | `CONFIG_MTK_FB=y` with no DRM/KMS | Recovery draws through the legacy framebuffer, not DRM | VERIFIED |
| 4 | Panel name is chosen by LK, not by the DTBO | Recovery must not hard-code `ili7835a…` or `hx83112b…` | VERIFIED |
| 5 | `gz` payload is encrypted | GenieZone behaviour cannot be audited | BLOCKED |
| 6 | `vendor_boot` current contents unknown | Cannot prove the partition is empty before writing | UNKNOWN |
| 7 | `mtk_plpath_utils` exits 255 | `bootloader1`/`bootloader2` are dangling; never open them | VERIFIED |
| 8 | Populated sensor set unknown | Sensor support in recovery is unproven | UNKNOWN |
| 9 | `ro.boot.veritymode=enforcing` on an unlocked unit | Verity handling must be explicit and tested | VERIFIED |
| 10 | SELinux labels and ownership cannot be applied on the build mount | They must be applied when the EXT4 image is created | BLOCKED |
| 11 | 417 TWRP-provided library edges are inferred | The first built ramdisk must be audited against them | INFERRED |
| 12 | Touch reports 2 points while the DTBO says 10 | Recovery must not assume a multi-touch count | VERIFIED |

---

## 10. Non-actions

```text
No resource image created.   No library copied or modified.
No mount performed.          No TEE operation attempted.
No partition written.
```

Sources are read-only: `stock_firmware/super.img` (through the extracted
`vendor_a.img` and `system_a.img`) and the stock `boot.img` ramdisk.
