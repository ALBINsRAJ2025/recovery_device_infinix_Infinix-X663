# X663 Boot Architecture

**Device:** Infinix X663 (MT6768), project `x663_h6915`
**Task:** TASK 13 — consolidated boot architecture for the TWRP 12.1 stage
**Date:** 2026-11-28
**Evidence:** `docs/EVIDENCE_LEDGER.md` §3.2, §3.3, §3.5

This document states how the unit boots, what the boot partition can hold, and
which parts of the boot chain a recovery image may and may not touch. Every
number is taken from a verified artifact; the ledger row is cited inline.

No image was repacked. No partition was written. No boot was performed.

---

## 0. Summary

| Question | Answer | Class |
|---|---|---|
| Boot header format | Android boot header **version 2** | VERIFIED (B-01) |
| Partition holding the boot image | `boot_a`, 33,554,432 B | VERIFIED (P-02) |
| Does recovery already live in `boot.img` | **Yes** — AOSP recovery binaries, fstab, resources, policy | VERIFIED (B-09…B-13) |
| Headroom under the 32 MiB limit | 6,371,328 B (6.08 MiB) | VERIFIED (B-08) |
| Kernel | `4.19.191-g20c2dd72f5fd-dirty`, in `boot.img` | VERIFIED (B-15) |
| Device tree | DTBO table in `boot.img` (1 entry) + `dtbo.img` overlay (1 entry, 57 fragments) | VERIFIED (D-01…D-04) |
| `vendor_boot` required by the bootloader | No packaged image; no AVB descriptor; header v2 does not use it | VERIFIED (P-03, A-07) |
| `vendor_boot` covered by AVB | No | VERIFIED (A-07) |
| Separate recovery partition | None exists | VERIFIED (P-01) |
| Bootloader non-AVB `vendor_boot` decode | Code present in LK; branch condition unproven | UNKNOWN (A-10) |

---

## 1. Boot header version 2

The header is read from `stock_firmware/boot.img` and cross-checked against the
offsets of every component's magic bytes.

| Field | Value | Class |
|---|---|---|
| Magic | `ANDROID!` | VERIFIED |
| Header version | **2** | VERIFIED |
| Header size | 1,660 B | VERIFIED |
| Page size | 2,048 B | VERIFIED |
| OS version | 12.0.0 | VERIFIED |
| OS patch level | 2023-09 | VERIFIED |
| Product name / board | `CY-X663-H6915` | VERIFIED |
| Kernel size | 10,855,427 B | VERIFIED |
| Kernel load address | `0x40080000` | VERIFIED |
| Ramdisk size | 16,201,880 B | VERIFIED |
| Ramdisk load address | `0x47c80000` | VERIFIED |
| Second bootloader size | 0 | VERIFIED |
| Kernel tags address | `0x4bc80000` | VERIFIED |
| DTB size | 119,464 B | VERIFIED |
| DTB address | `0x4bc80000` | VERIFIED |
| Recovery DTBO size / offset | 0 / 0 | VERIFIED |
| Command line | `bootopt=64S3,32N2,64N2 buildvariant=user` | VERIFIED |

Header v2 is the decisive fact. Under version 2 the bootloader reads the kernel,
the ramdisk and the DTB **from `boot.img` itself**. It does not load a separate
`vendor_boot` image. That is why the unit can ship without a `vendor_boot.img`
and still boot.

### 1.1 Component offsets

| Component | Offset | Size | End | Magic at offset |
|---|---:|---:|---:|---|
| Header | 0 | 1,660 | 1,660 | `ANDROID!` |
| Kernel | 2,048 | 10,855,427 | 10,857,475 | `1f 8b` gzip |
| Ramdisk | 10,858,496 | 16,201,880 | 27,060,376 | `1f 8b` gzip |
| Second | 27,062,272 | 0 | 27,062,272 | — |
| DTB | 27,062,272 | 119,464 | 27,181,736 | `d7 b7 ab 1e` DTBO |
| Aligned image end | — | — | 27,183,104 | — |
| Embedded vbmeta | 27,185,152 | 1,600 | 27,186,752 | `AVB0` |
| AVB footer | 33,554,368 | 64 | 33,554,432 | `AVBf` |

All four magic checks pass. The gap between the aligned image end (27,183,104)
and the vbmeta offset (27,185,152) is 2,048 B of page alignment.

---

## 2. Recovery already lives in `boot.img`

This is the single most important architectural fact for the TWRP stage, and it
is established by ten independent artifacts inside one image.

| # | Artifact | Path in ramdisk | Size | Class |
|---:|---|---|---:|---|
| 1 | Recovery binary | `system/bin/recovery` | 1,854,904 | VERIFIED |
| 2 | Recovery fstab | `system/etc/recovery.fstab` | 3,897 | VERIFIED |
| 3 | Recovery init | `init.recovery.mt6768.rc` | 846 | VERIFIED |
| 4 | Recovery init script | `system/etc/init/hw/init.rc` | 6,003 | VERIFIED |
| 5 | Recovery UI library | `system/lib64/librecovery_ui.so` | 330,016 | VERIFIED |
| 6 | Recovery UI extension | `system/lib64/librecovery_ui_ext.so` | 11,288 | VERIFIED |
| 7 | Minimal adbd | `system/bin/minadbd` | 202,792 | VERIFIED |
| 8 | Sideload engine | `system/bin/update_engine_sideload` | 2,223,160 | VERIFIED |
| 9 | Userspace fastboot | `system/bin/fastbootd` | 1,240,096 | VERIFIED |
| 10 | Recovery images | `res/images/` | 93 files | VERIFIED |

The init script confirms it is a recovery init, not a normal-boot init:

```text
import /init.recovery.${ro.hardware}.rc          # -> init.recovery.mt6768.rc

service recovery /system/bin/recovery
    socket recovery stream 422 system system
    seclabel u:r:recovery:s0

service adbd /system/bin/adbd --root_seclabel=u:r:su:s0 --device_banner=recovery
service fastbootd /system/bin/fastbootd
```

The sepolicy contains the `recovery` domain plus ten `recovery_*` types
(`recovery_block_device`, `recovery_data_file`, `recovery_service`,
`recovery_persist`, …), so the policy is compiled for a recovery boot.

### 2.1 The ramdisk is dual-purpose

The same ramdisk also carries a `first_stage_ramdisk/` overlay:

```text
first_stage_ramdisk/fstab.mt6768
first_stage_ramdisk/system/bin/e2fsck
first_stage_ramdisk/system/bin/snapuserd
```

`init` is `/system/bin/init`. When the bootloader sets
`androidboot.force_normal_boot=1` — which the live unit reports as
`ro.boot.force_normal_boot=1` — init chroots into `first_stage_ramdisk/` and
performs a normal Android first-stage mount. Otherwise it starts
`/system/bin/recovery`.

Consequence for TWRP: the stock `boot.img` is **already** the recovery image.
A TWRP build either replaces the recovery payload inside this ramdisk or
replaces the whole ramdisk. Either way the normal-boot path is the collateral
risk, and the 32 MiB limit is the hard constraint.

---

## 3. The 32 MiB limit

| Quantity | Bytes | MiB | Source |
|---|---:|---:|---|
| Partition size (`boot_a` = `boot_b`) | 33,554,432 | 32.000 | GPT, scatter, `proc_partitions`, fastboot — all agree |
| Stock image file size | 33,554,432 | 32.000 | `ls` |
| Stock original image size (AVB footer) | 27,183,104 | 25.925 | footer |
| **Headroom** | **6,371,328** | **6.076** | difference |

The stock image is padded to the full partition so the AVB footer sits at the
last 64 bytes. A repacked image must be measured against **33,554,432 B**, not
against 27,183,104 B, and must not be padded past 33,554,432 B to hide an
oversized payload.

### 3.1 What the 6.08 MiB must absorb

A TWRP ramdisk is larger than the AOSP recovery payload it replaces. The
reclaimable stock payload, measured from the extraction, is:

| Item | Bytes | Reclaimable |
|---|---:|---|
| `system/bin/update_engine_sideload` | 2,223,160 | Yes, TWRP does not use it |
| `system/bin/adbd` | 2,104,192 | Replaceable by TWRP's adbd |
| `system/bin/fastbootd` | 1,240,096 | Only if fastbootd is dropped |
| `system/bin/snapuserd` (2 copies) | 1,713,168 | Only if snapshot boot is dropped |
| `first_stage_ramdisk/system/bin/e2fsck` | 841,768 | Only if normal boot is dropped |
| `res/images/wipe_data_*.png` | 2,081,301 | Replaceable by TWRP theme assets |

The compression ratio matters as much as the raw size: the stock ramdisk
compresses 33,738,240 B to 16,201,880 B, a ratio of 2.08:1. A TWRP ramdisk of
the same composition therefore costs about half its uncompressed size against
the limit.

**This is a design constraint, not a solved problem.** The exact TWRP ramdisk
size is UNKNOWN until it is built, and the build must fail rather than truncate
or pad when the image exceeds 33,554,432 B.

---

## 4. Kernel strategy

| Property | Value | Class |
|---|---|---|
| Version | `4.19.191-g20c2dd72f5fd-dirty` | VERIFIED |
| Build host | `nobody@android-build`, clang 11.0.1, LLD 11.0.1 | VERIFIED |
| Build time | Sat Sep 16 00:43:32 CST 2023 | VERIFIED |
| Format | gzip-compressed ARM64 `Image`, `ARMd` magic | VERIFIED |
| Decompressed size | 25,264,128 B | VERIFIED |
| `image_size` header field | 32,182,272 B (30.69 MiB RAM footprint) | VERIFIED |
| `text_offset` | 0x80000 | VERIFIED |
| Pages | 4 KiB | VERIFIED |
| Source | Stock only; no kernel source tree in the repository | — |

### 4.1 Decision: keep the stock kernel

The stock kernel is used unchanged, for four reasons:

1. No kernel source tree for `4.19.191-g20c2dd72f5fd-dirty` exists in the
   repository, so a rebuild cannot be reproduced or verified.
2. Every driver recovery needs is a built-in (`=y`): USB gadget and configfs,
   MUSB HDRC dual-role, MTK framebuffer, MTK keypad, MTK vibrator, ext4, f2fs,
   exFAT via the vendor module set, and the MMC/SD stack.
3. All 19 vendor kernel modules share the exact vermagic
   `4.19.191-g20c2dd72f5fd-dirty`, so they remain loadable if ever needed.
4. Replacing the kernel would require re-signing the boot image and would
   change the AVB hash descriptor, adding risk with no recovery benefit.

The kernel is copied byte-for-byte from `stock_firmware/boot.img` at offset
2,048, length 10,855,427.

### 4.2 Kernel modules

| Fact | Value | Class |
|---|---|---|
| Modules shipped | 19 in `/vendor/lib/modules` | VERIFIED |
| Vermagic | all match the kernel exactly | VERIFIED |
| Modules required by TWRP | none | INFERRED |
| `udc_lib.ko` | a zlib compression helper, not a USB driver | VERIFIED |

Recovery must not depend on `/vendor/lib/modules` being mounted. The
`init.f2fs_compress_ko.rc` reference to `f2fs_compress.ko` does not match the
shipped `f2fs_compress_ko.ko` (contradiction C-12), so it cannot be relied on
even if the module were needed.

---

## 5. Device tree strategy

There are three separate device-tree artifacts. They are not interchangeable.

| Artifact | Location | Size | Entries | Role | Class |
|---|---|---:|---:|---|---|
| `boot.img` DTB section | `boot.img` @ 27,062,272 | 119,464 | 1 | DTBO table consumed by the bootloader | VERIFIED |
| `dtbo.img` | partition `dtbo_a`, `mmcblk0p30` | 8,388,608 (49,472 used) | 1, 57 fragments | Overlay applied by the bootloader | VERIFIED |
| `lk.img` embedded FDT | `lk.img` @ 1,046,000 | 119,400 | — | Byte-identical to the `boot.img` entry 0 | VERIFIED |

### 5.1 What each contributes

- **`boot.img` entry 0** is the base device tree: `model MT6768`, 6× Cortex-A55
  + 2× Cortex-A75, eMMC at `11230000.mmc`, SD at `11240000.msdc`, USB at
  `11200000.usb0` (`dr_mode otg`), MT6358 PMIC, keypad at `10010000.kp`, and
  i2c0–i8 at their real addresses. All of these match dmesg.
- **`dtbo.img` entry 0** is an overlay of 57 fragments: accdet, PMIC clock
  buffer, touch, charger, and panel defaults. The live unit proves the overlay
  is applied — all eight `headset-mode-setting` cells and all three key
  thresholds in fragment 7 match dmesg exactly, and fragment 23's
  `clkbuf-config` matches the overlay rather than the base.
- **`lk.img`'s embedded FDT** is a second copy of the base tree, used by the
  bootloader itself.

### 5.2 Decision: preserve all three unchanged

The recovery image carries the stock DTB section and the stock `dtbo.img`
content unchanged. Reasons:

1. The overlay is demonstrably active on this unit; dropping it would change
   touch, charger and audio-jack behaviour.
2. The base tree's `memory` node is a build default (998.1 MiB) that LK patches
   to the real 4 GiB map. The recovery image must not attempt to correct it.
3. The panel name in the DTBO (`hx83112b_fhdp_dsi_cmd_auo_rt5081_drv`) is **not**
   the effective panel. LK detects the panel and writes
   `atag,videolfb-lcmname`, and the unit reports
   `ili7835a_fhdp_dsi_cmd_edo_edo_x663`. A recovery image must not hard-code
   either string.
4. `dtbo.img` is signed with algorithm `NONE` and its integrity comes from a
   hash descriptor inside the main `vbmeta`. Rewriting it would break that
   descriptor and require re-signing `vbmeta`.

### 5.3 Known device-tree mismatches, recorded not reconciled

| Property | DTBO value | Live value | Disposition |
|---|---|---|---|
| `atag,videolfb-lcmname` | `hx83112b_fhdp_dsi_cmd_auo_rt5081_drv` | `ili7835a_fhdp_dsi_cmd_edo_edo_x663` | LK overrides; do not hard-code |
| `tpd-max-touch-num` | 10 | FTS driver reports 2 | Driver ignores the property |
| `memory` | 998.1 MiB | 4.0 GiB (dmesg), 3.67 GiB usable | LK patches; do not correct |

---

## 6. AVB and the boot chain

| Item | Value | Class |
|---|---|---|
| AVB version | 1.2 | VERIFIED |
| Algorithm | SHA256_RSA2048 | VERIFIED |
| `vbmeta` public key SHA-1 | `cdbb77177f731920bbe0a0f94f84d9038ae0617d` | VERIFIED |
| Chain partitions | `vbmeta_system`, `vbmeta_vendor`, `boot` | VERIFIED |
| `boot` descriptor | hash, 27,183,104 B, salt `768a0ac9…`, digest `efdc34d5…` | VERIFIED |
| `dtbo` descriptor | hash, 49,472 B, salt `e0fe61ff…`, digest `b69206ec…` | VERIFIED |
| Live vbmeta digest | `f65d8f58…` over 9,408 B, byte-identical to packaged | VERIFIED |
| Device state | unlocked, `verifiedbootstate=orange` | VERIFIED |
| Verity mode | `enforcing`, `managed=yes` | VERIFIED (contradiction C-06) |

### 6.1 The verification graph

```text
vbmeta.img (root of trust for this package)
├── chain → vbmeta_system.img
│   ├── hashtree → system
│   └── hashtree → product
├── chain → vbmeta_vendor.img
│   └── hashtree → vendor
├── chain → boot.img (embedded vbmeta)
│   └── hash → boot
├── hash → dtbo
└── hashtree → system_ext
```

`vendor_boot` appears nowhere in this graph. There is no descriptor, no
hashtree, no chain relationship, and no contribution to the live digest.

### 6.2 What a recovery image must do about AVB

Because the unit is unlocked (`verifiedbootstate=orange`), the bootloader does
not refuse a modified `boot.img`. But the `boot` hash descriptor inside the
embedded vbmeta will no longer match. Two options exist and the choice belongs
to the implementation stage, not to this one:

| Option | Effect | Risk |
|---|---|---|
| Re-sign the boot image's embedded vbmeta with a test key | Descriptor matches; device stays orange | Requires the AVB test key and a re-signed `vbmeta` chain |
| Leave the descriptor stale | Bootloader is already orange, so it does not enforce | `ro.boot.vbmeta.digest` no longer matches the packaged set |

Neither option is exercised here. No vbmeta was patched and no key was used.

---

## 7. `vendor_boot`: unused, and available

| Field | `vendor_boot_a` | `vendor_boot_b` |
|---|---:|---:|
| GPT index | 29 | 42 |
| Start byte | 547,356,672 | 908,066,816 |
| End byte (excl.) | 614,465,536 | 975,175,680 |
| Size | 67,108,864 (64 MiB) | 67,108,864 (64 MiB) |
| Block device | `mmcblk0p29` | `mmcblk0p42` |
| Scatter `file_name` | `NONE` | `NONE` |
| Scatter operation | `INVISIBLE` | `INVISIBLE` |
| Scatter `is_download` | false | false |
| Scatter `is_upgradable` | false | false |
| fastboot type | `raw data` | `raw data` |
| AVB descriptor | none | none |
| Packaged image | none | none |

Both slots are contiguous with the following `dtbo` partition, so neither is a
partial tail region.

### 7.1 Why the bootloader does not need it

Header version 2 places the kernel, ramdisk and DTB in `boot.img`. Android only
requires `vendor_boot` from header version 3 onward. The stock package contains
no `vendor_boot.img`, the scatter marks both slots non-downloadable, and no
vbmeta describes them.

### 7.2 What remains unproven

LK contains strings for a `vendorbootimg_decap` path. Whether LK actually
attempts to decode `vendor_boot` on this unit, and under what condition, is
UNKNOWN. The current raw contents of the partition are also UNKNOWN — no dump
exists.

Both are recorded as conditions on the decision to use the partition, not as
disproofs of it. The feasibility verdict is therefore **INFERRED, with
conditions**, not VERIFIED.

---

## 8. Architecture decisions

Each decision below is stated with the evidence that supports it and the class
of that evidence.

### 8.1 Stock boot header v2 — VERIFIED

Established by the header field (`header_version 2`), by the presence of the
v2-only fields (`header_size`, `dtb_size`, `dtb_addr`), by the absence of any
v3/v4 field, and by the fact that the bootloader boots the unit with no
`vendor_boot.img` in the package. See §1.

### 8.2 Recovery inside `boot.img` — VERIFIED

Established by ten independent artifacts inside the ramdisk (§2), by the
recovery init script, and by the compiled `recovery` SELinux domain. There is no
separate recovery partition in the GPT.

### 8.3 Actual 32 MiB boot capacity — VERIFIED

`boot_a` and `boot_b` are both 33,554,432 B, agreed by four independent sources:
the GPT (`sgdisk`), the scatter, `proc_partitions` (32,768 KiB), and the
bootloader's `partition-size:boot_a: 0x2000000`. See §3.

### 8.4 Unused `vendor_boot` — VERIFIED as unused, INFERRED as usable

Unused is VERIFIED: no packaged image, no AVB descriptor, `INVISIBLE`,
`is_download: false`, `is_upgradable: false`. Usable is INFERRED, because the
current contents are unknown and the LK decode path is unproven.

### 8.5 Custom EXT4 storage on `vendor_boot` — INFERRED, feasible with conditions

Supported by: the partition is a real, kernel-enumerated, 64 MiB raw block
device; the kernel has EXT4 built in; nothing in the stock system mounts or
updates it; it is outside AVB; and it is not in the live vbmeta digest.

Conditions that must hold before an image is generated:

1. Use slot A only, and leave slot B untouched as a fallback.
2. Write a raw filesystem image, not an Android `vendor_boot` image.
3. Mount read-only at a fixed path, or read-only by default with an explicit
   opt-in for writes.
4. Never let a `vendor_boot` write participate in the boot decision.
5. Confirm on hardware that LK does not decode the partition before booting.

### 8.6 Early-init mount requirements — VERIFIED inputs, INFERRED ordering

The recovery init script and the stock `recovery.fstab` establish what must be
mounted and in which phase:

| Phase | Requirement | Evidence |
|---|---|---|
| `early-init` | start `ueventd`; copy `ld.config.txt`; `setprop sys.usb.configfs 0` | `init.rc` |
| `init` | `symlink /system/bin /bin`, `/system/etc /etc`; `mount tmpfs /tmp`; create `/sdcard`, `/data`, `/sideload`, `/mnt/system` | `init.rc` |
| `fs` | mount `configfs`, create the USB gadget, mount `functionfs` for adb and fastboot | `init.rc` |
| `post-fs` | create the `preloader_a`/`preloader_b` symlinks; run `mtk_plpath_utils` | `init.recovery.mt6768.rc` |
| `late-init` | trigger `early-fs`, `fs`, `post-fs`, `post-fs-data`, `early-boot`, `boot` | `init.rc` |

The resource partition is not part of the stock boot. It must be mounted before
any staged binary or library is executed, which means before `late-init` starts
`recovery`. That ordering is a design requirement, not an observed behaviour.

`ueventd.rc` imports `/vendor/etc/ueventd.rc` and `/odm/etc/ueventd.rc`, and
declares `firmware_directories … /vendor/firmware/`. If `/vendor` is not
mounted, those imports silently do nothing and firmware loading fails. The
`/dev/mobicore` ownership rules that the TEE path needs live in
`/vendor/etc/ueventd.rc`, so they must be carried into the recovery `ueventd.rc`
or `/vendor` must be mounted.

### 8.7 Required RAM staging — INFERRED

The resource set is 9.94 MiB. Two staging models are possible:

| Model | Requirement | Trade-off |
|---|---|---|
| Mount the EXT4 image directly | none beyond the mount | Needs a working loop or dm-linear path in recovery |
| Stage into a tmpfs | ≥ 9.94 MiB tmpfs plus the libraries actually mapped | Independent of loop support |

The unit has 3.67 GiB of usable RAM, so a 10 MiB tmpfs is affordable. The
choice depends on whether recovery can attach a loop device to a partition,
which is not yet proven on this kernel. RAM staging is the safer default.

### 8.8 Kernel and DTB strategy — VERIFIED inputs, decision stated

Keep the stock kernel and both stock device trees unchanged (§4, §5). Replace
neither, re-sign only if the implementation stage chooses to.

### 8.9 Required recovery binaries and libraries — VERIFIED inventory, INFERRED sufficiency

The resource set is 101 entries and 9.94 MiB (`docs/RECOVERY_RESOURCE_INVENTORY.md`).
The dependency graph resolves 471 edges with zero unresolved references, but 417
of them are satisfied by libraries TWRP itself provides. Which of those 417 are
actually present in a built TWRP ramdisk is INFERRED until the ramdisk exists.

### 8.10 Genuine hardware limitations — VERIFIED

| Limitation | Consequence | Evidence |
|---|---|---|
| No separate recovery partition | The recovery image must fit in 32 MiB | GPT |
| No kernel source tree | The stock kernel cannot be rebuilt or patched reproducibly | repository |
| `gz` payload encrypted | GenieZone internals cannot be audited | entropy 7.9991 |
| `vendor_boot` contents unknown | Cannot prove the partition is empty before writing | no dump |
| `mtk_plpath_utils` fails (exit 255) | The `bootloader1`/`bootloader2` links are dangling | dmesg, C-09 |
| Populated sensor set unknown | Sensor HAL support in recovery is unproven | `hals.conf` |
| No live kernel command line | Boot arguments are known only from the header | empty capture |
| `chown` and `security.selinux` cannot be set on this mount | Labels and ownership must be applied at image build time | `selinux_xattrs.csv` |

---

## 9. Boot flow as it must work

```text
LK (bootloader)
 ├─ reads boot_a header v2
 ├─ loads kernel   @ 0x40080000
 ├─ loads ramdisk  @ 0x47c80000
 ├─ loads dtb      @ 0x4bc80000
 ├─ applies dtbo_a overlay
 ├─ writes atag,videolfb-lcmname after panel detection
 ├─ sets androidboot.force_normal_boot
 │    = 1 → init chroots to first_stage_ramdisk, normal Android boot
 │    = 0 → init runs /system/bin/recovery
 └─ verifies boot hash descriptor (skipped in orange state)

recovery path
 ├─ init reads /init.recovery.mt6768.rc
 ├─ ueventd starts; /vendor/etc/ueventd.rc import is skipped unless /vendor is mounted
 ├─ fs: configfs, USB gadget, functionfs
 ├─ [resource partition mounted here — new requirement]
 ├─ late-init → service recovery starts
 └─ TWRP UI
```

---

## 10. Non-actions

```text
No boot.img repacked.        No kernel modified.
No ramdisk modified.         No DTB or DTBO modified.
No vbmeta patched.           No AVB state changed.
No partition written.        No boot performed.
```

`stock_firmware/boot.img` SHA-256 remains
`a4d6e3b7393304c7886ff12c29db63bf76e6198827c8c9933876454d973dc150`.
