# X663 Project Status and TWRP 12.1 Implementation Specification

**Device:** Infinix X663 (project `x663_h6915`, platform `mt6768`, SoC reported as
MT6769H), Android 12 / SDK 31, virtual A/B, slot A active
**Task:** TASK 17 — device-tree implementation and static review
**Date:** 2026-11-30
**Status vocabulary:** VERIFIED, INFERRED, UNKNOWN, FAILED, BLOCKED, NOT APPLICABLE

This is the closing document of the stock-firmware investigation. It states what
is known, what is inferred, what is blocked, and what the next stage must build.
The companion documents are:

| Document | Answers |
|---|---|
| `docs/EVIDENCE_LEDGER.md` | what is known, from which artifact, with which confidence |
| `docs/BOOT_ARCHITECTURE.md` | how the unit boots and what `boot.img` can hold |
| `docs/PARTITION_LAYOUT.md` | the complete partition map and the block namespace |
| `docs/RESOURCE_DEPENDENCY_MAP.md` | every recovery dependency and its exact source |
| `docs/FIRMWARE_EXTRACTION_SUMMARY.md` | what was extracted and how it was verified |

Nothing was flashed, written, mounted or booted to produce this document.

---

## 0. Status at a glance

| Dimension | State |
|---|---|
| Stock firmware evidence | **COMPLETE** — 36 of 36 files hashed and verified |
| Boot architecture | **COMPLETE** — header v2, recovery already in `boot.img` |
| Partition and block map | **COMPLETE** — 49 GPT entries agreed by four sources |
| AVB chain | **COMPLETE** — live digest reproduced byte-exactly; FEC BLOCKED |
| Logical partitions | **COMPLETE** — 4 of 4 extracted byte-identically; FEC BLOCKED |
| Resource dependency closure | **COMPLETE** — 101 entries, 0 unresolved references |
| Kernel and hardware capability | **COMPLETE** — 1,603 `=y` symbols enumerated |
| Platform firmware | **COMPLETE except `gz`** — encrypted payload BLOCKED |
| Device tree | **IMPLEMENTED** — 13 files, static validation PASS; no boot image built |
| EXT4 resource image | **BASELINE BUILD VERIFIED** — two reproducible data-only images verified in temporary VM directories; not flashed |
| TWRP build | **NOT STARTED** — product discovery PASS; no `mka bootimage` run |
| Hardware verification | **BLOCKED** — requires authorised physical testing |

Read this row honestly: the investigation is finished, the product is not. There
is no TWRP image for this device yet, and no claim in this repository has been
tested on hardware.

---

## 1. Status register

### 1.1 VERIFIED

Established by a byte-exact artifact or a live-device capture, reproducible with a
recorded command. Full list: `docs/EVIDENCE_LEDGER.md` §3 (67 rows).

| Area | Verified facts |
|---|---|
| Package | 36 files, 7,649,306,972 B, all hashes unchanged |
| Boot header | version 2, page 2,048, header 1,660, kernel 10,855,427, ramdisk 16,201,880, DTB 119,464, original image 27,183,104 |
| Recovery payload | `system/bin/recovery`, `recovery.fstab`, `init.recovery.mt6768.rc`, `res/images/` (93 files), `librecovery_ui*.so`, `minadbd`, `fastbootd`, `update_engine_sideload` |
| Kernel | `4.19.191-g20c2dd72f5fd-dirty`, 25,264,128 B decompressed, `image_size` 32,182,272 |
| Device tree | `boot.img` DTBO 1 entry (119,400 B) identical to the FDT inside `lk.img`; `dtbo.img` 1 entry, 57 fragments |
| GPT | 49 partitions, 122,142,720 sectors, no gaps between partitions |
| `boot_a`/`boot_b` | 33,554,432 B each, agreed by GPT, scatter, `proc_partitions`, fastboot, fastbootd |
| `vendor_boot_a`/`_b` | 67,108,864 B each, `mmcblk0p29`/`p42`, `INVISIBLE`, no packaged image |
| `super` | 7,755,374,592 B, sparse v1.0, 7,262 chunks, 0 errors, metadata 10.2, `virtual_ab_device` |
| Logical partitions | `product_a`, `system_a`, `system_ext_a`, `vendor_a` ext4, byte-identical to their extents, verity roots recompute |
| AVB | SHA256_RSA2048, live digest `f65d8f58…` over 9,408 B reproduced exactly, `vendor_boot` absent |
| Device state | unlocked, `verifiedbootstate=orange`, slot A, build `230918V670` |
| Resources | 101 entries, 10,421,052 B, 0 verification problems, 471 dependency edges, 0 unresolved |
| Kernel config | 1,603 `=y`, 6 `=m`; FB, keypad, vibrator, USB configfs, FFS, mass storage, ext4, f2fs, exFAT, loop, dm-verity, dm-crypt, Trustonic TEE |
| Display | 1080 × 2400, 60 Hz, density 480 |
| CPU | 6 × Cortex-A55 (`0xd05`) + 2 × Cortex-A75 (`0xd0a`) |

### 1.2 INFERRED

Follows from verified evidence by a stated argument, but was not observed.

| # | Inference | Basis | What would confirm it |
|---:|---|---|---|
| 1 | Base DTB `memory` node (998.1 MiB) is a build default that LK patches to 4 GiB | dmesg reports 4 GiB; DTB node cannot be the booted map | reading the atags LK passes at boot |
| 2 | LK detects the panel and writes `atag,videolfb-lcmname`; the DTBO panel name is not effective | DTBO says `hx83112b…`, the unit reports `ili7835a…` | LK source or a live atag dump |
| 3 | No vendor kernel module is required by recovery | every needed driver is `=y`; modules match vermagic if ever needed | booting a recovery without `/vendor` mounted |
| 4 | SCP firmware comes from the `scp_a` partition | `vendor/firmware/remoteproc_scp` is 32 zero bytes; `scp_a` holds a real image | SCP driver trace at boot |
| 5 | A custom EXT4 filesystem on `vendor_boot_a` is usable | 64 MiB raw block device, ext4 built in, outside AVB, absent from live digest | writing it and booting recovery |
| 6 | The 417 TWRP-provided library edges are satisfied by a TWRP build | they are base-runtime libraries TWRP always ships | auditing the first built ramdisk |
| 7 | Direct loop mount of the resource image is preferable to RAM staging | `CONFIG_BLK_DEV_LOOP=y`, 31 live loop devices | mounting it in recovery |
| 8 | `system_a`'s ext4 volume label `/` means it is the system root | label is literally `/` | none needed; cosmetic |

### 1.3 UNKNOWN

No artifact in the repository answers the question.

| # | Unknown | Why it matters |
|---:|---|---|
| 1 | Current raw contents of `vendor_boot_a` | cannot prove the partition is empty before writing |
| 2 | The branch condition of LK's `vendorbootimg_decap` path | a decode attempt would change how the partition is treated |
| 3 | Live kernel command line | `/proc/cmdline` capture is empty; only the boot header is known |
| 4 | Populated sensor set | `cust-sensor` is undefined; sensor support in recovery is unproven |
| 5 | Passthrough HAL availability in recovery | `hwservices.txt` is empty |
| 6 | Whether `ro.hardware` inside recovery will be `mt6768` | the recovery init import depends on it |
| 7 | TWRP ramdisk size before it is built | determines whether the image fits 32 MiB |

### 1.4 FAILED

An operation was attempted and did not produce the expected result.

| # | Failure | Evidence | Consequence |
|---:|---|---|---|
| 1 | `mtk.plpath.utils.link` service exits with status **255** | dmesg; `mtk-plpath-utils.rc` | `bootloader1`/`bootloader2` remain dangling symlinks; never open them |
| 2 | Packaged `mkbootimg 1:34.0.4-1build3` aborts with `ModuleNotFoundError: No module named 'gki'` | every invocation | use the vendored pinned `tools/aosp/mkbootimg/mkbootimg.py` instead |

Neither failure was suppressed or retried. Both are recorded with their original
error text.

### 1.5 BLOCKED

The answer needs a capability the environment or the evidence does not have.

| # | Blocked item | Missing capability | Workaround |
|---:|---|---|---|
| 1 | `gz.img` internals | MediaTek keys for the encrypted payload (entropy 7.9991) | none; record as un-auditable |
| 2 | dm-verity FEC for all four logical partitions | no `fec` tool | tree and root digest verified instead; FEC content unverified |
| 3 | Snapshot/merge state of `super` | not observable in a static image | none; not needed for recovery |
| 4 | Applying SELinux labels and ownership | workspace FUSE mount rejects `setxattr`; `chown` is a silent no-op | apply at EXT4 image build time |
| 5 | Loop-mounting an image in this container | no `/dev/loop*`, `losetup` denied | the device kernel has 31 live loop devices, so this is a container limit only |
| 6 | Physical write / mount / boot test | requires explicit user authorisation and a known recovery path | none; must not be attempted automatically |

### 1.6 NOT APPLICABLE

| Item | Why it does not apply |
|---|---|
| `vendor_boot` as a standard Android `vendor_boot` image | boot header is v2; the partition carries no image and no AVB descriptor |
| EROFS for any stock partition | all four logical partitions are ext4, verified from their superblocks |
| dm-verity for `vendor_boot` | no descriptor, no hashtree, absent from the live vbmeta digest |
| A/B OTA payload handling | this stage produces no OTA and `super` `_b` slots are zero-size |
| Separate recovery partition | none exists in the 49-entry GPT |
| Rebuilding the kernel | no kernel source tree exists for this build |
| Camera, telephony, sensors in recovery | no recovery function depends on them |
| `lpunpack`/`lpdump` as missing tools | both were built from pinned AOSP and used |

---

## 2. Architecture decisions

Ten decisions carry the design. Each states the decision, the evidence, the class,
and what the next stage must therefore do.

### 2.1 Decision 1 — The boot header is version 2, and stays version 2

| Field | Value |
|---|---|
| Decision | Build the recovery image as an Android boot header **v2** image |
| Evidence | `header_version 2`; v2-only fields `header_size`, `dtb_size`, `dtb_addr`; no v3/v4 field; the stock package boots with no `vendor_boot.img` |
| Class | VERIFIED |
| Consequence | Kernel, ramdisk and DTB all live in `boot.img`. Do not adopt a v3/v4 layout. Do not create a `vendor_boot` image. |

Exact header values to reproduce:

| Field | Value |
|---|---|
| `page_size` | 2,048 |
| `kernel_size` | 10,855,427 |
| `kernel_addr` | `0x40080000` |
| `ramdisk_addr` | `0x47c80000` |
| `second_addr` | 0 |
| `tags_addr` | `0x4bc80000` |
| `dtb_size` | 119,464 |
| `dtb_addr` | `0x4bc80000` |
| `cmdline` | `bootopt=64S3,32N2,64N2 buildvariant=user` |
| `os_version` | 12.0.0, patch 2023-09 |
| `board` / product | `CY-X663-H6915` |

The three load addresses are VERIFIED. Their encoding as `BOARD_KERNEL_BASE` plus
offsets is a free choice: base `0x40080000` with zero offsets, or base
`0x40000000` with offsets `0x80000`, `0x7C00000`, `0xBC00000`, both emit the same
header. What matters is that the emitted addresses equal the table above.

### 2.2 Decision 2 — Recovery lives inside `boot.img`

| Field | Value |
|---|---|
| Decision | Replace or extend the recovery payload inside `boot.img`; there is no other place to put it |
| Evidence | `system/bin/recovery` (1,854,904 B), `recovery.fstab`, `init.recovery.mt6768.rc`, `init.rc` with `service recovery`, the `recovery` SELinux domain and 10 `recovery_*` types, `res/images/` with 93 files, `librecovery_ui.so`, `librecovery_ui_ext.so`, `minadbd`, `fastbootd`, `update_engine_sideload` |
| Class | VERIFIED |
| Consequence | The 32 MiB budget is the hard constraint on the whole project. The stock ramdisk is dual-purpose (`first_stage_ramdisk/` overlay), so the normal-boot path is collateral risk. |

### 2.3 Decision 3 — The boot capacity is exactly 32 MiB

| Source | `boot_a` size |
|---|---:|
| GPT (`sgdisk`) | 33,554,432 |
| Scatter `.txt` | 33,554,432 |
| `proc_partitions` (32,768 KiB) | 33,554,432 |
| LK fastboot `partition-size:boot_a` | `0x2000000` = 33,554,432 |
| fastbootd `partition-size:boot_a` | `0x2000000` = 33,554,432 |

| Class | VERIFIED |
|---|---|
| Stock original image | 27,183,104 B |
| Headroom | **6,371,328 B (6.08 MiB)** |
| Conservative compressed-ramdisk cap after kernel, DTB, header, alignment and AVB packaging | **21,526,528 B** |
| Conservative `original_image_size` cap with 1 MiB safety margin | **32,505,856 B**; exact derivation in `docs/BOOT_IMAGE_SIZE_BUDGET.md` |
| Stock ramdisk, compressed | 16,201,880 B |

The build must **fail** when the image exceeds 33,554,432 B. Truncating, padding
past the limit, or shipping an image that only fits because a component was
silently dropped are all forbidden.

### 2.4 Decision 4 — `vendor_boot` is unused by the boot chain

| Property | `vendor_boot_a` | `vendor_boot_b` |
|---|---:|---:|
| Size | 67,108,864 | 67,108,864 |
| GPT index | 29 | 42 |
| Block device | `mmcblk0p29` | `mmcblk0p42` |
| Packaged image | none | none |
| Scatter `file_name` | `NONE` | `NONE` |
| Scatter operation | `INVISIBLE` | `INVISIBLE` |
| `is_download` / `is_upgradable` | false / false | false / false |
| AVB descriptor | none | none |
| In live vbmeta digest | no | no |

| Class | VERIFIED as unused |
|---|---|

Android only requires `vendor_boot` from header v3. This device is v2, ships no
such image, and no vbmeta describes the partition. The 64 MiB is genuinely free.

### 2.5 Decision 5 — A custom EXT4 filesystem on `vendor_boot_a` is feasible, with conditions

| Support | Class |
|---|---|
| Real, kernel-enumerated 64 MiB raw block device | VERIFIED |
| EXT4 built into the kernel | VERIFIED |
| Nothing in the stock system mounts or updates it | VERIFIED |
| Outside the AVB chain and the live vbmeta digest | VERIFIED |
| Current contents unknown | UNKNOWN |
| LK `vendorbootimg_decap` branch unproven | UNKNOWN |

Overall: **INFERRED, with conditions.** The conditions are binding:

1. Use slot A only; leave `vendor_boot_b` untouched as a fallback.
2. Write a **raw ext4 filesystem image**, never an Android `vendor_boot` image.
3. Mount read-only by default.
4. Never let a write to this partition participate in the boot decision.
5. Confirm on hardware that LK does not attempt to decode the partition.
6. Never write slot B in the same operation as slot A.

### 2.6 Decision 6 — Early-init mount ordering

The stock recovery init establishes the order. The resource partition is an
addition and must be inserted before the recovery service starts.

| Phase | Stock action (VERIFIED from `init.rc` and `init.recovery.mt6768.rc`) |
|---|---|
| `early-init` | `restorecon /postinstall`; copy `ld.config.txt`; `start ueventd`; `setprop sys.usb.configfs 0` |
| `init` | export `ANDROID_ROOT`/`ANDROID_DATA`/`EXTERNAL_STORAGE`; `symlink /system/bin /bin`, `/system/etc /etc`; `mkdir /sdcard /system /data /cache /sideload /mnt/system`; `mount tmpfs /tmp`; `setprop sys.usb.configfs 1`; `setprop sys.usb.ffs.aio_compat 0` |
| `fs` | `mount configfs none /config`; create `usb_gadget/g1`; `mkdir /dev/usb-ffs/adb` and `/dev/usb-ffs/fastboot`; `mount functionfs` for both |
| `post-fs` | create `preloader_a`/`preloader_b` symlinks; `exec u:r:update_engine:s0 -- /system/bin/mtk_plpath_utils` |
| `late-init` | trigger `early-fs`, `fs`, `post-fs`, `post-fs-data`, `firmware_mounts_complete`, `early-boot`, `boot` |
| `boot` | `class_start default` → `service recovery` starts |

Required addition: mount the resource filesystem **after `post-fs` and before
`late-init` reaches `boot`**, because the staged binaries and libraries must
exist before `service recovery` execs.

Two further requirements:

- `ueventd.rc` imports `/vendor/etc/ueventd.rc` and `/odm/etc/ueventd.rc` and sets
  `firmware_directories … /vendor/firmware/`. If `/vendor` is not mounted, the
  `/dev/mobicore`, `/dev/mobicore-user` and `/dev/t-base-tui` ownership rules
  never apply and the TEE path cannot open its nodes.
- The stock `post-fs` `exec … mtk_plpath_utils` fails with status 255 on this unit.
  Do not depend on it, and do not depend on the `bootloader1`/`bootloader2` links
  it was supposed to create.

### 2.7 Decision 7 — RAM staging model

| Model | RAM cost | Prerequisite | Class |
|---|---|---|---|
| Loop-mount the ext4 image directly | page cache only | `CONFIG_BLK_DEV_LOOP=y` (present), 16 minors, `/dev/block/loop*` created by recovery | INFERRED (preferred) |
| Stage into tmpfs | ≥ 9.94 MiB | `CONFIG_TMPFS=y` (present) | INFERRED (fallback) |
| dm-linear over the raw partition | page cache only | device-mapper userspace tool | INFERRED |

The kernel has loop support and the live unit already runs 31 loop devices
(`loop0`–`loop30`), so loop is proven on this kernel. The absence of `/dev/loop*`
in the development container is a container property, not a device property.
`MemTotal` is 3,853,760 kB, so a 10 MiB tmpfs is affordable either way.

Preferred: loop-mount. Fallback: tmpfs staging. Both must be tested on hardware.

### 2.8 Decision 8 — Kernel and device-tree strategy

| Element | Decision | Class |
|---|---|---|
| Kernel | Use the stock kernel byte-for-byte, offset 2,048, length 10,855,427 | VERIFIED |
| Kernel modules | Stage none; no module is required | INFERRED |
| `boot.img` DTB section | Copy the stock DTBO table unchanged (119,464 B) | VERIFIED |
| `dtbo` partition | Never rewrite it; its hash descriptor lives in the main `vbmeta` | VERIFIED |
| Panel name | Do not hard-code either `hx83112b…` or `ili7835a…` | VERIFIED |
| `memory` node | Do not "correct" the 998.1 MiB value | INFERRED |

Reasoning: there is no kernel source tree for `4.19.191-g20c2dd72f5fd-dirty`, so a
rebuild cannot be reproduced or verified; every driver recovery needs is built in;
all 19 vendor modules share the exact vermagic if ever needed; and replacing the
kernel would change the AVB hash descriptor for no recovery benefit.

### 2.9 Decision 9 — Required recovery binaries and libraries

| Layer | Content | Class |
|---|---|---|
| Kernel-resident | framebuffer, touch, keypad, vibrator, MMC, ext4/f2fs/exFAT, USB gadget+configfs+FFS+mass storage, loop, dm-verity, dm-crypt, TEE, FBE | VERIFIED |
| Provided by the TWRP build | `recovery`, `init`, `adbd`, `toybox`, base runtime (`libc`, `libc++`, `liblog`, `libbase`, `libcutils`, `libutils`, `libhidlbase`, `libhardware`, `libselinux`, `libext2fs`), `e2fsck`, `mke2fs`, TWRP internals | INFERRED |
| Staged on the resource partition | 101 entries / 97 files / 4 symlinks / 10,421,052 B across six closures: `tee_daemon` (45), `keymaster_client` (21), `display_min` (17), `keymaster_service` (12), `tee` (9), `tee_service` (8) | VERIFIED |
| Rejected | `display_full` (54 entries, 9,465,081 B) — needs `libandroidicu.so` from the i18n APEX, which is in no stock partition image | VERIFIED |
| Unresolved references | 0 of 471 edges | VERIFIED |
| TWRP-satisfied edges | 417 | INFERRED |

The 417 inferred edges are the largest open item in the resource plan. The first
built ramdisk must be audited with the same `readelf -d` closure and any
unsatisfied edge added to the resource set or the ramdisk.

### 2.10 Decision 10 — Genuine hardware compatibility limitations

| # | Limitation | Consequence | Class |
|---:|---|---|---|
| 1 | No separate recovery partition | The whole recovery must fit 32 MiB | VERIFIED |
| 2 | No kernel source tree | Recovery runs on the stock kernel as-is; no patch is possible | VERIFIED |
| 3 | Legacy framebuffer only (`CONFIG_MTK_FB=y`, no DRM/KMS) | TWRP draws through FB; the gralloc path needs the `display_min` set | VERIFIED |
| 4 | Panel identity comes from LK, not the DTBO | Never hard-code a panel name | VERIFIED |
| 5 | Touch reports 2 points while the DTBO says 10 | Do not assume a multi-touch count | VERIFIED |
| 6 | `gz` payload encrypted | GenieZone cannot be audited | BLOCKED |
| 7 | `vendor_boot` contents unknown | Cannot prove the partition is empty before writing | UNKNOWN |
| 8 | `mtk_plpath_utils` exits 255 | `bootloader1`/`bootloader2` are dangling; never open them | VERIFIED |
| 9 | `veritymode=enforcing` on an unlocked unit | Verity handling must be explicit and tested, not assumed off | VERIFIED |
| 10 | SELinux labels cannot be applied on the build mount | They must be applied when the EXT4 image is created | BLOCKED |
| 11 | Populated sensor set unknown | Sensor support in recovery is unproven and unnecessary | UNKNOWN |

---

## 3. Implementation specification for the TWRP 12.1 stage

This section is the handover. It states what to create, with which values, and
with which evidence. Values marked **VERIFIED** come from the artifacts above.
Values marked **DECIDE** are implementation choices that must be made and
justified at the time, not invented here.

### 3.1 Target

| Property | Value | Evidence |
|---|---|---|
| TWRP branch | `twrp-12.1` (Android 12.1 / SDK 31) | `ro.build.version.sdk=31`, `ro.build.version.release=12`, `ro.vndk.version=31` |
| Device tree path | `device/infinix/X663` | project convention |
| `ro.product.device` | `Infinix-X663` | `getprop` |
| `ro.product.name` | `X663-GL` | `getprop` |
| `ro.build.product` | `tssi_64_infinix` | `getprop` |
| Platform | `mt6768` | `ro.board.platform`, `ro.hardware`, `ro.boot.hardware` |
| SoC | MT6769H, 2 × A75 + 6 × A55 | `ro.soc.model`, `proc_cpuinfo` (`0xd0a`, `0xd05`) |
| ABI | `arm64-v8a` primary, `armeabi-v7a,armeabi` secondary | `ro.product.cpu.abilist*` |
| Treble / VNDK | enabled, VNDK 31 | `ro.treble.enabled=true`, `ro.vndk.version=31` |
| Display | 1080 × 2400, 60 Hz, density 480 | `dumpsys_display` |
| Security patch | 2023-09-05 | `ro.build.version.security_patch` |

### 3.2 Device tree file set

Create only these, and keep implementation files free of comments per
`AGENTS.md`:

```text
device/infinix/X663/
├── Android.mk
├── AndroidProducts.mk
├── BoardConfig.mk
├── device.mk
├── lineage_X663.mk            (or the TWRP product makefile)
├── init/
│   ├── init.recovery.mt6768.rc
│   └── ueventd.rc
├── prebuilt/
│   └── kernel               stock kernel, 10,855,427 B
├── recovery/
│   ├── root/
│   │   └── init.rc          only if the stock one is replaced
│   └── recovery.fstab
├── sepolicy/                only if a policy change is required
└── vendorsetup.sh           optional
```

`prebuilt/kernel` is the gzip `Image` extracted from `stock_firmware/boot.img` at
offset 2,048 (SHA-256 `2a9dc963…` for `kernel.gz`, `6828431b…` for the
decompressed `Image`). The DTB is not a separate prebuilt: it is the stock
`boot.img` DTBO section (SHA-256 `6265c98f…`) supplied as `BOARD_PREBUILT_DTBIMAGE_DIR`
or equivalent.

### 3.3 `BoardConfig.mk` values

| Variable | Value | Basis | Class |
|---|---|---|---|
| `TARGET_ARCH` | `arm64` | `abilist64=arm64-v8a` | VERIFIED |
| `TARGET_2ND_ARCH` | `arm` | `abilist32=armeabi-v7a,armeabi` | VERIFIED |
| `TARGET_CPU_ABI` | `arm64-v8a` | `getprop` | VERIFIED |
| `TARGET_CPU_ABI2` | `armeabi-v7a` | `getprop` | VERIFIED |
| `TARGET_CPU_VARIANT` | **DECIDE** | cores are A55/A75; `generic` is the safe choice | — |
| `TARGET_BOARD_PLATFORM` | `mt6768` | `ro.board.platform` | VERIFIED |
| `TARGET_BOOTLOADER_BOARD_NAME` | `mt6768` | `ro.hardware` | VERIFIED |
| `TARGET_OTA_ASSERT_DEVICE` | `Infinix-X663,X663-GL` | `getprop` | VERIFIED |
| `TARGET_USES_64_BIT_BINDER` | `true` | `ro.treble.enabled=true`, arm64 | VERIFIED |
| `BOARD_VNDK_VERSION` | `current` | `ro.vndk.version=31` | VERIFIED |
| `BOARD_KERNEL_CMDLINE` | `bootopt=64S3,32N2,64N2 buildvariant=user` | boot header | VERIFIED |
| `BOARD_KERNEL_BASE` | `0x40080000` | boot header, see §2.1 | VERIFIED (encoding DECIDE) |
| `BOARD_KERNEL_PAGESIZE` | `2048` | boot header | VERIFIED |
| `BOARD_BOOTIMG_HEADER_VERSION` | `2` | boot header | VERIFIED |
| `BOARD_BOOTIMAGE_PARTITION_SIZE` | `33554432` | five sources agree | VERIFIED |
| `BOARD_DTBOIMG_PARTITION_SIZE` | `8388608` | GPT | VERIFIED |
| `BOARD_SUPER_PARTITION_SIZE` | `7755374592` | GPT, fastboot, `lpdump` | VERIFIED |
| `BOARD_SUPER_PARTITION_GROUPS` | `main_a main_b` | LP metadata | VERIFIED |
| `BOARD_MAIN_A_PARTITION_LIST` | `system vendor product system_ext` | LP metadata | VERIFIED |
| `BOARD_MAIN_B_PARTITION_LIST` | `system vendor product system_ext` | LP metadata | VERIFIED |
| `BOARD_PRODUCTIMAGE_PARTITION_SIZE` | `3344900096` | LP metadata | VERIFIED |
| `BOARD_SYSTEMIMAGE_PARTITION_SIZE` | `1081946112` | LP metadata | VERIFIED |
| `BOARD_SYSTEM_EXTIMAGE_PARTITION_SIZE` | `2097233920` | LP metadata | VERIFIED |
| `BOARD_VENDORIMAGE_PARTITION_SIZE` | `980955136` | LP metadata | VERIFIED |
| `BOARD_USES_METADATA_PARTITION` | `true` | `md_udc` mounted at `/metadata` | VERIFIED |
| `BOARD_BUILD_SYSTEM_ROOT_IMAGE` | **DECIDE** | no evidence either way; TWRP 12.1 convention decides | — |
| `TARGET_RECOVERY_PIXEL_FORMAT` | **DECIDE** | FB is 32 bpp; confirm the byte order on hardware | — |
| `TW_THEME` / `TW_DEVICE_VERSION` | **DECIDE** | cosmetic | — |
| `TARGET_RECOVERY_FSTAB` | `recovery/recovery.fstab` | this spec | — |

Do **not** set `BOARD_VENDOR_BOOTIMAGE_PARTITION_SIZE` to anything that would
cause a `vendor_boot` image to be built. That partition is the resource
filesystem, not a boot image (§2.5).

### 3.4 `device.mk` requirements

| Requirement | Reason |
|---|---|
| Copy the 101-entry resource set into the resource image staging tree | the only userspace payload recovery needs |
| Apply the recorded `uid`/`gid` and `security.selinux` values from `resource_manifest.csv` | they cannot be applied on this mount and must be applied at image build time |
| Ship `ueventd.rc` with the `/dev/mobicore*` and `/dev/t-base-tui` rules | the TEE path needs those nodes; the `/vendor` import will not run |
| Do not ship `/vendor/lib/modules/*.ko` | no module is required, and the `f2fs_compress` rc/file name mismatch makes them unreliable |
| Do not ship `libandroidicu.so`-dependent components | the i18n APEX is in no stock partition |

### 3.5 `recovery.fstab`

Write it from the live namespace, in TWRP 12.1's fstab v2 form. The device paths
below are VERIFIED; the flag set for each entry must be taken from the selected
TWRP 12.1 revision, not invented here.

| Mount point | Type | Device | Evidence |
|---|---|---|---|
| `/boot` | `emmc` | `/dev/block/by-name/boot_a` | GPT 28, live symlink |
| `/dtbo` | `emmc` | `/dev/block/by-name/dtbo_a` | GPT 30 |
| `/vbmeta` | `emmc` | `/dev/block/by-name/vbmeta_a` | GPT 7 |
| `/system` | `ext4` | `system` (logical, slotselect) | LP metadata, live `dm-1` |
| `/system_ext` | `ext4` | `system_ext` (logical, slotselect) | LP metadata, live `dm-2` |
| `/vendor` | `ext4` | `vendor` (logical, slotselect) | LP metadata, live `dm-3` |
| `/product` | `ext4` | `product` (logical, slotselect) | LP metadata, live `dm-0` |
| `/data` | `f2fs` | `/dev/block/by-name/userdata` | live fstab, GPT 47 |
| `/metadata` | `ext4` | `/dev/block/by-name/md_udc` | live fstab, GPT 13 |
| `/cache` | — | none | no cache partition exists; use `/tmp` |
| `/misc` | `emmc` | `/dev/block/by-name/misc` | GPT 3 |
| `/persist` | `ext4` | `/dev/block/by-name/persist` | GPT 17 |
| `/resource` | `ext4` | `/dev/block/by-name/vendor_boot_a` | new, see §2.5 |
| external SD | `auto` | `/devices/platform/externdevice*` | live fstab |
| USB OTG | `vfat` | `/devices/platform/mt_usb*` | live fstab |

Hard exclusions — never place these in a fstab, never offer them for backup,
never write them:

```text
/dev/block/mmcblk0boot0        /dev/block/mmcblk0boot1
/dev/block/mapper/pl_a         /dev/block/mapper/pl_b
/dev/block/by-name/preloader_a /dev/block/by-name/preloader_b
/dev/block/by-name/preloader_raw_a /dev/block/by-name/preloader_raw_b
/dev/block/by-name/lk_a        /dev/block/by-name/lk_b
/dev/block/by-name/seccfg      /dev/block/by-name/nvram
/dev/block/by-name/bootloader1 /dev/block/by-name/bootloader2
```

`/cache` does not exist on this device. TWRP must be configured to use `/tmp`,
which the stock init already mounts as tmpfs.

### 3.6 init and ueventd

`init.recovery.mt6768.rc` must:

1. Keep `setprop sys.usb.configfs 1` and `setprop sys.usb.ffs.aio_compat 0`.
2. Create the USB gadget and functionfs mounts the stock script relies on, or
   inherit them from the stock `init.rc`.
3. Mount the resource filesystem after `post-fs`, before `boot`.
4. Not depend on `mtk_plpath_utils`, which fails with status 255.

`ueventd.rc` must carry the `/dev/mobicore`, `/dev/mobicore-user` and
`/dev/t-base-tui` ownership rules copied from `vendor/etc/ueventd.rc` (6,038 B),
because the `/vendor` import will not run in recovery.

### 3.7 Resource EXT4 image specification

| Property | Value | Basis |
|---|---|---|
| Target device | `/dev/block/by-name/vendor_boot_a` | GPT 29, `mmcblk0p29` |
| Size | 67,108,864 B (64 MiB) | GPT, scatter, `proc_partitions`, fastboot |
| Filesystem | ext4 | kernel `CONFIG_EXT4_FS=y` |
| Payload | 10,421,052 B (9.94 MiB), 101 entries | `resource_manifest.csv`, 0 problems |
| Free space after payload | ≈ 54 MiB | arithmetic |
| Block size | **DECIDE** (4,096 is the partition's logical block size) | LP metadata |
| Volume label | **DECIDE** — `resource` is consistent with the mount point | — |
| Reserved blocks | **DECIDE** — 0 % is appropriate for a fixed-size payload | — |
| Ownership / labels | applied at image build time from `resource_manifest.csv` | BLOCKED on the workspace mount |
| Slot B | not written | §2.5 condition 1 |
| Image format | raw ext4, never an Android `vendor_boot` image | §2.5 condition 2 |

The image must be reproducible: the same manifest must produce a byte-identical
image, and the build must record the manifest hash, the label, the UUID policy and
the tool version used.

### 3.8 Boot image assembly and the size gate

Assembly order, matching the verified stock layout:

```text
page 0      header v2, page_size 2048
+2048       kernel        10,855,427 B
            pad to 2048
            ramdisk       TWRP ramdisk, gzip
            pad to 2048
            second        0 B
            pad to 2048
            dtb           stock DTBO section, 119,464 B
            pad to 2048
            vbmeta        1,600 B
            pad to page boundary
last 64 B   AVB footer
```

Gates, all mandatory:

| Gate | Rule |
|---|---|
| Size | total ≤ 33,554,432 B, else fail the build |
| Header | `header_version == 2`, `page_size == 2048` |
| Addresses | kernel `0x40080000`, ramdisk `0x47c80000`, tags/dtb `0x4bc80000` |
| Kernel | byte-identical to stock, 10,855,427 B |
| DTB | byte-identical to stock, 119,464 B |
| Ramdisk | decompresses, contains `system/bin/recovery` and `recovery.fstab` |
| Footer | `AVBf` at offset 33,554,368 |

### 3.9 AVB strategy

The unit is unlocked (`verifiedbootstate=orange`, `flash.locked=0`), so the
bootloader does not refuse a modified `boot.img`. The `boot` hash descriptor
inside the embedded vbmeta will no longer match, and the live
`ro.boot.vbmeta.digest` will no longer describe the flashed set.

| Option | Effect | Cost |
|---|---|---|
| Re-sign the embedded vbmeta with an AVB test key | descriptor matches; device stays orange | needs the key and a re-signed chain |
| Leave the descriptor stale | bootloader is already orange and does not enforce | `ro.boot.vbmeta.digest` no longer matches |

**DECIDE at implementation time.** Do not silently disable verity and do not
claim AVB still passes. Record which option was taken and why.

`dtbo` is signed with algorithm `NONE`; its integrity comes from a hash descriptor
in the main `vbmeta`. Rewriting `dtbo` therefore breaks the descriptor. Do not
rewrite it.

### 3.10 GitHub Actions constraints

| Constraint | Reason |
|---|---|
| No credentials in the workflow; use repository secrets | `git_token.txt` is gitignored and must never be committed |
| Pin the TWRP 12.1 revision and the device-tree revision | reproducibility |
| Cache only the source tree, never the 7.65 GB stock package | `stock_firmware/` is not committed |
| Enforce the 33,554,432 B gate as a job step, not a warning | a warning is not a gate |
| Publish the image hash and the size alongside the artifact | verification |
| Never run a flash step | flashing requires explicit user action |
| Record the runner image and tool versions | reproducibility |

---

## 4. Validation gates

| Stage | Gate | State |
|---|---|---|
| 01 Evidence inventory | 36 of 36 hashes verified | **PASS** |
| 02 Firmware extraction | all 14 review items | **PASS** with FEC BLOCKED |
| 03 Live evidence | 46 captures cross-checked | **PASS** with 4 empty files recorded |
| 04 Boot and partition architecture | header, capacity, `vendor_boot`, AVB | **PASS** |
| 05 Kernel and hardware | 1,603 `=y` symbols, 19 modules | **PASS** |
| 06 TWRP 12.1 upstream research | branch, interfaces, fstab form | **PASS** |
| 07 Device-tree implementation | the file set in §3.2 | **PASS** — static validation and synced-source product discovery pass |
| 08 EXT4 resource filesystem | the image in §3.7 | **PASS** — reproducible baseline built and verified in temporary VM directories; not flashed |
| 09 GitHub Actions | the workflow in §3.10 | **NOT STARTED** |
| 10 Static validation | header, size, fstab paths, exclusions | **PASS** |
| 11 Build and image validation | build succeeds, image ≤ 32 MiB | **BLOCKED** — focused `mka bootimage` not run |
| 12 Physical device testing | boot, display, touch, adb, mount, flash | **BLOCKED** — needs authorisation |
| 13 Stability and maintenance | repeat build, regression | **NOT STARTED** |

Static validation for stage 10 must at minimum assert:

1. Every `/dev/block/by-name/<name>` in `recovery.fstab` exists in the 58-name
   live list.
2. No hard-excluded path appears in any fstab, backup list or wipe list.
3. `BOARD_BOOTIMAGE_PARTITION_SIZE` is 33,554,432.
4. The built image header is v2 with the verified addresses.
5. The kernel and DTB are byte-identical to stock.
6. The resource manifest has 101 entries and 10,421,052 B before image creation.

---

## 5. Open items

| # | Item | Owner stage | Blocking |
|---:|---|---|---|
| 1 | Confirm the current live `vendor_boot_a` contents with a fresh read-only dump before any write | 08 | writing the resource image |
| 2 | AVB option is decided: public AOSP RSA2048 test key, `BOOT_SECURITY_PATCH=2019-06-06`; no OEM trust claimed | 07/11 | image signing validation |
| 3 | Board/display/label values are decided: `generic`, `RGBX_8888`, 1080×2400, density 480, label `X663RES`, block size 4096 | 07/08 | implementation |
| 4 | Audit the 417 TWRP-provided library edges against the first built ramdisk | 11 | runtime library closure |
| 5 | Prove direct read-only resource mount and degradation on hardware | 12 | resource mounted use |
| 6 | Prove the `ueventd` `/dev/mobicore` path reaches the TEE | 12 | `/data` decryption |
| 7 | Confirm LK does not decode `vendor_boot` before boot | 12 | resource partition safety |
| 8 | Measure the built ramdisk and confirm 21,526,528 B / 32,505,856 B gates | 11 | boot image ready claim |
| 9 | Obtain an independent device-tree reviewer report | 17 | final countersignature |

---

## 6. Risk register

| Risk | Impact | Mitigation |
|---|---|---|
| TWRP ramdisk exceeds the 32 MiB budget | no bootable image | hard size gate; drop `update_engine_sideload`, `snapuserd`, `fastbootd` if needed |
| Writing `vendor_boot_a` breaks the boot chain | possible brick | slot A only, slot B untouched, raw ext4 not a boot image, hardware confirmation before writing |
| A wipe or backup loop touches the preloader aliases | hard brick | the hard-exclusion list in §3.5 is a build-time assertion |
| Resource mount fails, TEE unavailable | `/data` not decryptable | tmpfs staging fallback; TEE not required for basic recovery |
| Stock `recovery.fstab` copied verbatim | 16 entries silently fail | write the fstab from the live namespace; assert every path |
| Stale AVB descriptor claimed as valid | wrong status reporting | record the chosen option; never claim verification passed |
| `01_boot` bind mount lost again | analysis path breaks | extraction is reproducible from `stock_firmware/boot.img`; mount command recorded |

---

## 7. Non-actions

```text
Device tree created and statically validated.
Baseline EXT4 resource images created in temporary VM directories and verified.
No boot.img built or repacked.   No partition written or formatted.
No partition mounted on hardware. No vbmeta patched or signed.
No key generated or used.         No GitHub Actions workflow run.
No stock file modified.           No device booted or rebooted.
```

`stock_firmware/` and `x663_stock_dump/` remain byte-identical to their recorded
hashes. The baseline EXT4 images are untracked working artifacts and are not
committed.

---

## 8. Handover

The device-tree implementation stage is complete. The next stage is the focused
build and image validation stage on the VM. It must:

1. Read this document, `docs/EVIDENCE_LEDGER.md` and
   `docs/DEVICE_TREE_IMPLEMENTATION_REPORT.md` before changing any file.
2. Use the existing synced TWRP source at `/home/albinsraj/twrp-12.1`, whose
   manifest resolves to `075393cd75164121760fd7adaa048156c6a8d9f0`.
3. Run `lunch twrp_X663-user` and the static validator before any build.
4. Build only `mka bootimage`. Do not build a full GitHub build in this stage.
5. Enforce the 21,526,528 B compressed-ramdisk cap, 32,505,856 B
   `original_image_size` cap and 33,554,432 B final-image cap as failures.
6. Verify the emitted HeaderVersion 2 address/field set, cmdline
   `bootopt=64S3,32N2,64N2 buildvariant=user`, and stock kernel/DTB hashes before
   claiming a boot image.
7. Keep the resource profile data-only until linker, SELinux, ABI and service
   tests prove the conditional `vendor-elf` model.
8. Never flash, never reboot, never write a partition, and never run a destructive
   operation without explicit approval and a demonstrated restore path.
9. Treat every runtime claim in this repository as unverified until stage 12
   passes on hardware.

The stock investigation is complete and the device tree is implemented, but the
recovery image is not built and nothing has run on the device.
