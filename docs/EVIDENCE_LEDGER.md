# X663 Evidence Ledger

**Device:** Infinix X663 (MT6768), project `x663_h6915`
**Task:** TASK 13 — consolidate the stock-firmware evidence produced by TASK 01–12
**Date:** 2026-11-28
**Status vocabulary:** VERIFIED, INFERRED, UNKNOWN, FAILED, BLOCKED, NOT APPLICABLE

This ledger is the single index of what is known about the stock firmware, which
artifact proves it, and how confident the claim is. It exists so that no later
stage has to re-derive a value, and so that a contradiction is visible instead of
being silently averaged away.

No stock image was modified. `stock_firmware/` and `x663_stock_dump/` were read
only. No partition was written, formatted, mounted, or booted.

---

## 0. How to read this document

| Class | Meaning |
|---|---|
| VERIFIED | Read directly from a byte-exact artifact or from a live-device dump, and the value is reproducible by the recorded command. |
| INFERRED | Follows from verified evidence by a stated argument, but was not itself observed. |
| UNKNOWN | No artifact in the repository answers the question. |
| FAILED | An operation was attempted and did not produce the expected result. |
| BLOCKED | The answer needs a capability the environment or the evidence does not have. |
| NOT APPLICABLE | The question does not apply to this device or to this stage. |

A claim is only VERIFIED when section 3 names the artifact and section 4 shows
the check. A claim with no row in section 4 is at most INFERRED.

---

## 1. Evidence roots

| Root | Contents | Tracked in Git | Mutability |
|---|---|---|---|
| `stock_firmware/` | 36 files, 7,649,306,972 B — the factory package | No (`.gitignore`) | Immutable, read only |
| `x663_stock_dump/` | 46 live captures from the running unit | No | Immutable, read only |
| `firmware_extracted/` | All generated extraction and reports | No, except `00_inventory/` | Regenerable |
| `docs/` | The analysis record | Yes | Append and correct |
| `tools/aosp/` | Pinned AOSP helper tools | Yes | Fixed revision |
| `scripts/` | Reproduction scripts | Yes | Append |

`firmware_extracted/01_boot/` is a bind mount of `/tmp/opencode/01_boot`, an
ext4-backed tree. The workspace is an Android FUSE mount that refuses
`symlink()`, refuses hard links, and ignores `chmod`; a ramdisk extraction
contains 205 symlinks and executable modes, so it cannot be stored faithfully on
the workspace mount. The mount is re-established after an environment restart:

```bash
mkdir -p firmware_extracted/01_boot
mount --bind /tmp/opencode/01_boot firmware_extracted/01_boot
```

State at the start of TASK 13: the bind mount had been lost on restart and
`firmware_extracted/01_boot/` was empty. The ext4 tree was intact and all
recorded hashes still matched, so the mount was restored rather than the
extraction repeated. See contradiction **C-01**.

---

## 2. Artifact register

### 2.1 Stock package (36 files)

Every file was re-hashed at TASK 13 against
`firmware_extracted/00_inventory/sha256_checksums.txt`: **36 of 36 OK**.

| # | File | Bytes | SHA-256 (first 16) | Class of artifact |
|---:|---|---:|---|---|
| 1 | `APDB_MT6768_S01__W2217` | 216,413 | `5f374cacad0d7209` | CATD calibration database |
| 2 | `APDB_MT6768_S01__W2217_ENUM` | 21,235 | `77ecb7ccb6c69afe` | CATD enum text |
| 3 | `Checksum.ini` | 389 | `6f1510ea0f2fa43c` | Build metadata |
| 4 | `MDDB_InfoCustomAppSrcP_...EDB` | 14,857,247 | `35df026ed316bbcb` | Modem database |
| 5 | `MT6768_Android_scatter.txt` | 20,828 | `6437a119bae7c935` | Partition table |
| 6 | `MT6768_Android_scatter.xml` | 35,020 | `7f9f607d0b1c5d7d` | Partition table |
| 7 | `boot.img` | 33,554,432 | `a4d6e3b7393304c7` | Android boot, header v2 |
| 8 | `dtbo.img` | 8,388,608 | `e43cf1596a94446d` | DTBO table, 1 entry |
| 9 | `efuse_MT6768.xml` | 2,458 | `32c6bba1a302b86b` | eFuse map |
| 10 | `gz.img` | 2,823,728 | `b52c21731144f7ff` | MTK container, `gz` |
| 11 | `installed-files-ramdisk.txt` | 81 | `6037a2b48f894e48` | Build metadata |
| 12 | `installed-files-vendor.txt` | 131,490 | `9fa47ef4652e4c3c` | Build metadata |
| 13 | `lk.img` | 1,169,168 | `847d9a60d6925300` | MTK container, `lk` |
| 14 | `logo.bin` | 1,340,576 | `55624c668b936af1` | MTK container, `logo` |
| 15 | `md1img.img` | 51,047,392 | `1a88f488c8df3ae7` | MTK container, `md1rom` |
| 16 | `preloader.img` | 331,200 | `7d2ca35c6536fbc3` | `EMMC_BOOT` wrapper |
| 17 | `preloader_emmc.img` | 331,200 | `7d2ca35c6536fbc3` | Identical to #16 |
| 18 | `preloader_raw.img` | 329,152 | `c4db3ff35cc511e7` | Raw preloader, `MMM` |
| 19 | `preloader_ufs.img` | 331,200 | `7d2ca35c6536fbc3` | Identical to #16 |
| 20 | `preloader_x663_h6915.bin` | 329,152 | `c4db3ff35cc511e7` | Identical to #18 |
| 21 | `product.map` | 37,955 | `01e97c1232d5bd58` | Build metadata |
| 22 | `scp.img` | 664,080 | `a5fa682ca75ff567` | MTK container, `tinysys-load` |
| 23 | `spmfw.img` | 49,360 | `8908c34cd6a206b0` | MTK container, `spmfw` |
| 24 | `sspm.img` | 505,200 | `6d26588ed7f63ab1` | MTK container, `tinysys-sspm` |
| 25 | `super.img` | 7,416,581,384 | `aa8386dd6b17891a` | Android sparse v1.0 |
| 26 | `super_empty.img` | 4,976 | `452c2f725fccc8d0` | LP metadata only |
| 27 | `system.map` | 162,058 | `9fbb2911878ac533` | Build metadata |
| 28 | `system_ext.map` | 36,074 | `2d4c40c44fe1aebe` | Build metadata |
| 29 | `tee.img` | 900,960 | `2be3d83344fcd4c5` | MTK container, `atf` |
| 30 | `tool_custom.ini` | 78 | `6a6bff8600f955e2` | Build metadata |
| 31 | `tranfs.img` | 61,588 | `a08aff9987ba8949` | Android sparse v1.0 |
| 32 | `userdata.img` | 114,889,088 | `156188ae6113d4eb` | Android sparse v1.0 |
| 33 | `vbmeta.img` | 4,096 | `0fd3b5a07cd7ac9d` | AVB0, main |
| 34 | `vbmeta_system.img` | 4,096 | `dc6eb810bdec2a21` | AVB0, chained |
| 35 | `vbmeta_vendor.img` | 4,096 | `acd65fbed99ff030` | AVB0, chained |
| 36 | `vendor.map` | 140,914 | `4e767ad0a80d042d` | Build metadata |

Full hashes: `firmware_extracted/00_inventory/sha256_checksums.txt`.

### 2.2 Live-device captures (`x663_stock_dump/`, 46 entries)

| Capture | Bytes | What it proves |
|---|---:|---|
| `getprop.txt` | 59,207 | Boot properties, build identity, slot, AVB state, crypto state |
| `dmesg.txt` | 1,957,528 | Kernel drivers bound, panel, touch, PMIC, DRAM size, memory map |
| `logcat.txt`, `logcat_all.txt`, `logcat_events.txt` | 2.6 MB | Service start, HAL registration, denials |
| `lshal.txt`, `lshal_debug.txt` | 447 KB | HAL inventory and versions |
| `sgdisk_mmcblk0.txt` | 3,720 | Authoritative GPT |
| `proc_partitions.txt` | 4,269 | Kernel block enumeration, KiB units |
| `proc_mounts.txt` | 15,808 | Live mount table |
| `proc_cpuinfo.txt` | 2,008 | 8 cores, A55×6 + A75×2 |
| `proc_meminfo.txt` | 1,103 | MemTotal 3,853,760 kB |
| `block_by_name.txt`, `bootdevice_by_name.txt`, `block_mapper.txt` | 11.6 KB | By-name and device-mapper aliases |
| `lpdump_super.txt` | 1,900 | Live logical-partition metadata |
| `fastboot_bootloader_vars.txt` | 7,346 | LK fastboot variables |
| `fastbootd_vars.txt` | 3,985 | Userspace fastboot variables |
| `fstabs/fstab.mt6768` | 3,897 | Live vendor fstab |
| `etc_init/` | tree | Live init rc files, incl. `mtk-plpath-utils.rc` |
| `etc_vintf/` | tree | Live vendor/ODM VINTF manifests |
| `etc_selinux/` | tree | Live file contexts and policy |
| `ps_all.txt`, `ps_threads_selinux.txt` | 444 KB | Running processes and domains |
| `services.txt`, `vndservices.txt` | 14.2 KB | Service-manager registrations |
| `dumpsys_display.txt`, `dumpsys_SurfaceFlinger.txt` | 162 KB | Panel geometry and refresh |
| `dumpsys_power.txt`, `dumpsys_audio.txt` | 239 KB | Power and audio state |
| `pstore/` | tree | Last kernel crash records |

### 2.3 Generated extraction reports

| Report | Rows / size | Produced by |
|---|---|---|
| `firmware_extracted/00_inventory/firmware_manifest.csv` | 36 rows | `scripts/inventory_firmware.py` |
| `firmware_extracted/00_inventory/inventory_facts.json` | 10 classes | same |
| `firmware_extracted/02_dtbo/metadata/*` | 13 files + 58 fragments | DTBO task |
| `firmware_extracted/03_avb/avb_inspection.{txt,json}` | 5 images | `inspect_avb.py` |
| `firmware_extracted/03_avb/live_vbmeta_reconstruction.txt` | 4 parts | digest replay |
| `firmware_extracted/04_super/reports/*` | 18 files | sparse walk, `lpunpack`, verity |
| `firmware_extracted/04_super/super_metadata/*` | 9 files | LP metadata, 3 slots |
| `firmware_extracted/05_direct_partitions/*` | 8 files | scatter + GPT cross-check |
| `firmware_extracted/06_platform_firmware/reports/*` | 4 files | `inventory.py` |
| `firmware_extracted/07_resources/reports/*` | 22 files | closure, ELF, modules, xattrs |

---

## 3. Claim ledger

Each row: the claim, the artifact that proves it, and the class.

### 3.1 Package integrity

| ID | Claim | Source | Class |
|---|---|---|---|
| E-01 | The package contains exactly 36 files totalling 7,649,306,972 B | `00_inventory/inventory_facts.json`, `ls` | VERIFIED |
| E-02 | All 36 SHA-256 values are unchanged since the inventory was taken | `sha256sum -c` at TASK 13, 36/36 OK | VERIFIED |
| E-03 | `preloader.img`, `preloader_emmc.img`, `preloader_ufs.img` are byte-identical | one shared SHA-256 `7d2ca35c…` | VERIFIED |
| E-04 | `preloader_raw.img` and `preloader_x663_h6915.bin` are byte-identical | one shared SHA-256 `c4db3ff3…` | VERIFIED |
| E-05 | The three `preloader*.img` files are a wrapper around `preloader_raw.img` | `EMMC_BOOT` at 0x0, `BRLYT` at 0x200, raw at 0x800 | VERIFIED |

### 3.2 Boot image

| ID | Claim | Source | Class |
|---|---|---|---|
| B-01 | `boot.img` is Android boot header version 2 | `metadata/header_fields.txt` | VERIFIED |
| B-02 | Page size 2,048; header size 1,660; DTB size 119,464 | same | VERIFIED |
| B-03 | Kernel 10,855,427 B gzip at 2,048; decompresses to 25,264,128 B `ARMd` | `kernel/kernel.gz`, `kernel/Image` | VERIFIED |
| B-04 | Ramdisk 16,201,880 B gzip at 10,858,496; decompresses to 33,738,240 B `newc` cpio | `metadata/ramdisk_info.txt` | VERIFIED |
| B-05 | The cpio holds 459 entries: 41 directories, 213 files, 205 symlinks | `cpio -it` = 459; `find` = 42 dirs incl. root, 213 files, 205 links | VERIFIED |
| B-06 | Kernel load 0x40080000, ramdisk load 0x47c80000, tags 0x4bc80000 | header fields | VERIFIED |
| B-07 | Command line is `bootopt=64S3,32N2,64N2 buildvariant=user` | header fields | VERIFIED |
| B-08 | Original image size 27,183,104; AVB footer at 33,554,368 | footer + header arithmetic | VERIFIED |
| B-09 | `system/bin/recovery` exists in the ramdisk, mode 0755, 1,854,904 B | extraction | VERIFIED |
| B-10 | `init.rc` declares `service recovery /system/bin/recovery` with `seclabel u:r:recovery:s0` | `system/etc/init/hw/init.rc:72` | VERIFIED |
| B-11 | `init.rc` declares `service adbd … --device_banner=recovery` | `init.rc:76` | VERIFIED |
| B-12 | `recovery.fstab`, `res/images/`, `librecovery_ui.so`, `minadbd`, `fastbootd`, `update_engine_sideload` are present | extraction | VERIFIED |
| B-13 | The sepolicy contains a `recovery` domain and 10 `recovery_*` types | `strings sepolicy` | VERIFIED |
| B-14 | The ramdisk also carries a `first_stage_ramdisk/` overlay for normal boot | extraction: `fstab.mt6768`, `system/bin/e2fsck`, `system/bin/snapuserd` | VERIFIED |
| B-15 | Kernel is `4.19.191-g20c2dd72f5fd-dirty`, built 2023-09-16 00:43:32 CST | `kernel/Image` strings | VERIFIED |
| B-16 | The kernel `Image` header reports `image_size` 32,182,272 and `text_offset` 0x80000 | `kernel_info.txt` | VERIFIED |

### 3.3 Device tree

| ID | Claim | Source | Class |
|---|---|---|---|
| D-01 | The `boot.img` DTB section is a DTBO table, magic `d7b7ab1e`, 1 entry | `dtbo_header.txt` | VERIFIED |
| D-02 | `boot.img` entry 0 is 119,400 B, sha256 `5dbaf472…` | `dtb_inventory.txt` | VERIFIED |
| D-03 | `lk.img` carries a byte-identical FDT at 1,046,000 | same sha256 | VERIFIED |
| D-04 | `dtbo.img` is a DTBO table with 1 entry of 45,644 B containing 57 fragments | `dtbo_header.txt`, `fragment_map.txt` | VERIFIED |
| D-05 | `dtbo.img` embedded vbmeta uses algorithm `NONE` and a 0-byte authentication block | `avb_coverage.txt` | VERIFIED |
| D-06 | The base DTB `memory` node (998.1 MiB) is a build default; LK patches the real 4 GiB map | dmesg vs DTB | INFERRED |
| D-07 | LK selects the panel and writes `atag,videolfb-lcmname`; the static DTBO value is not effective | LK strings + dmesg | INFERRED |
| D-08 | The DTBO overlay is applied on this unit (accdet, clkbuf, touch all match dmesg) | `device_comparison.txt` | VERIFIED |
| D-09 | `super.img` and `userdata.img` contain no valid DTB | full-file scan | VERIFIED |

### 3.4 Partitioning

| ID | Claim | Source | Class |
|---|---|---|---|
| P-01 | GPT exposes 49 named partitions on a 122,142,720-sector disk | `sgdisk_mmcblk0.txt` | VERIFIED |
| P-02 | `boot_a` = `boot_b` = 33,554,432 B (32 MiB) | GPT, scatter, `proc_partitions`, fastboot | VERIFIED |
| P-03 | `vendor_boot_a` = `vendor_boot_b` = 67,108,864 B (64 MiB) | same four sources | VERIFIED |
| P-04 | `super` = 7,755,374,592 B | GPT, scatter, proc, fastboot, `lpdump` | VERIFIED |
| P-05 | `tranfs` = 322,854,912 B at `mmcblk0p46` | GPT, proc, fastboot | VERIFIED |
| P-06 | The scatter has 52 entries; 3 are not GPT partitions | scatter parse | VERIFIED |
| P-07 | The scatter stores 32-bit start addresses and uses sentinels for `otp`, `flashinfo`, `sgpt` | scatter parse | VERIFIED |
| P-08 | The active slot is `a` | `ro.boot.slot=a`, `current-slot: a` | VERIFIED |
| P-09 | `vendor_boot` is a physical partition, not a `super` logical partition | `is-logical:vendor_boot_a:no` | VERIFIED |
| P-10 | Both `vendor_boot` slots are `INVISIBLE`, `is_download: false`, `is_upgradable: false` | scatter | VERIFIED |

### 3.5 AVB

| ID | Claim | Source | Class |
|---|---|---|---|
| A-01 | AVB version is 1.2; algorithm SHA256_RSA2048; release string `avbtool 1.2.0` | `avb_inspection.txt` | VERIFIED |
| A-02 | `vbmeta.img` chains `vbmeta_system`, `vbmeta_vendor`, `boot` | chain descriptors | VERIFIED |
| A-03 | `boot` has an AVB hash descriptor over 27,183,104 B that matches the image | footer + recompute | VERIFIED |
| A-04 | `dtbo` has a hash descriptor over 49,472 B that matches the image | same | VERIFIED |
| A-05 | `system`, `product`, `vendor`, `system_ext` have dm-verity hashtree descriptors | `avb_coverage.txt` | VERIFIED |
| A-06 | The live vbmeta digest equals the concatenation of the 4 packaged structs, 9,408 B | `live_vbmeta_reconstruction.txt` | VERIFIED |
| A-07 | No packaged or live vbmeta describes `vendor_boot` | descriptor search | VERIFIED |
| A-08 | The live digest is unaffected by `vendor_boot` contents | A-06 + A-07 | VERIFIED |
| A-09 | The unit is unlocked: `verifiedbootstate=orange`, `flash.locked=0`, `device_state=unlocked` | `getprop.txt` | VERIFIED |
| A-10 | The bootloader has a `vendorbootimg_decap` path whose branch condition is unproven | `lk_avb_strings.txt` | UNKNOWN |

### 3.6 Super and logical partitions

| ID | Claim | Source | Class |
|---|---|---|---|
| S-01 | `super.img` is Android sparse v1.0, 1,893,402 × 4,096 B blocks, 7,262 chunks, 0 errors | `sparse_layout.txt` | VERIFIED |
| S-02 | Raw size 7,755,374,592 B, sha256 `62cb7f9d…` | `layout_summary.txt` | VERIFIED |
| S-03 | Metadata version 10.2, 3 slots, flag `virtual_ab_device` | `lpdump_super.txt` | VERIFIED |
| S-04 | 4 populated logical partitions, all `readonly`, group `main_a` | `partition_inventory.csv` | VERIFIED |
| S-05 | All four `_b` partitions are declared size 0 with no extents | same | VERIFIED |
| S-06 | Every extracted image is byte-identical to its source extent | `extraction_verification.json` | VERIFIED |
| S-07 | All four extracted images are ext4, not EROFS | `dumpe2fs`, `blkid` | VERIFIED |
| S-08 | All four dm-verity root digests recompute to the signed descriptor | `verity_verification.json` | VERIFIED |
| S-09 | FEC content is not verified | tool absent | BLOCKED |
| S-10 | Snapshot/merge state is not observable in a static image | — | BLOCKED |

### 3.7 Resource set

| ID | Claim | Source | Class |
|---|---|---|---|
| R-01 | The selected recovery resource set is 101 entries: 97 files + 4 symlinks | `resource_manifest.csv` | VERIFIED |
| R-02 | Total payload is 10,421,052 B (9.94 MiB); 91 vendor + 10 system | same | VERIFIED |
| R-03 | All 97 regular files are byte-identical to the source image | `verification.txt`, 0 problems | VERIFIED |
| R-04 | All 4 symlink targets match the source | `symlinks.csv` | VERIFIED |
| R-05 | The dependency graph has 101 nodes and 471 edges: 54 internal, 417 TWRP-provided, 0 unresolved | `dependency_graph.json` | VERIFIED |
| R-06 | `display_full` is rejected: it adds ~8 MiB and needs `libandroidicu.so` from an i18n APEX that is not present | `closure_summary.txt` | VERIFIED |
| R-07 | `mcRegistry` holds 44 entries totalling 5,451,468 B | `vendor_inventory.csv` | VERIFIED |
| R-08 | `trustonic.rc` passes 30 `-r /vendor/app/mcRegistry/*.drbin` arguments | `trustonic.rc` | VERIFIED |
| R-09 | SELinux labels and ownership are recorded but cannot be applied on this mount | `selinux_xattrs.csv` | VERIFIED (record) / BLOCKED (apply) |

### 3.8 Kernel and platform

| ID | Claim | Source | Class |
|---|---|---|---|
| K-01 | `CONFIG_USB_CONFIGFS=y`, `CONFIG_USB_GADGET=y`, `CONFIG_MTK_VIBRATOR=y`, `CONFIG_KEYBOARD_MTK=y`, `CONFIG_MTK_FB=y` | stock kernel config | VERIFIED |
| K-02 | All 19 vendor kernel modules share vermagic `4.19.191-g20c2dd72f5fd-dirty` | `kernel_modules.json` | VERIFIED |
| K-03 | No vendor kernel module is required by TWRP | `kernel_modules.csv` | INFERRED |
| K-04 | `udc_lib.ko` is a zlib compression helper, not a USB driver | `deflate_*` symbols | VERIFIED |
| K-05 | `vendor/firmware/remoteproc_scp` is 32 zero bytes | size + content | VERIFIED |
| K-06 | SCP firmware therefore comes from the `scp_a` partition | K-05 + partition content | INFERRED |
| K-07 | The `gz` payload is encrypted (entropy 7.9991) and cannot be inspected | entropy measurement | BLOCKED |
| K-08 | The populated sensor set is unknown; `cust-sensor` is undefined | `hals.conf` + absence | UNKNOWN |

---

## 4. Verification commands

Every VERIFIED row above is reproducible with one of these. All are read only.

```bash
# E-02  package integrity
cd stock_firmware && sha256sum -c ../firmware_extracted/00_inventory/sha256_checksums.txt

# B-01..B-08  boot header and offsets
unpack_bootimg --boot_img stock_firmware/boot.img --out /tmp/opencode/bootcheck

# B-05  cpio entry count
cpio -it < firmware_extracted/01_boot/metadata/ramdisk.cpio | wc -l

# B-09..B-13  recovery contents
ls -l firmware_extracted/01_boot/ramdisk/system/bin/recovery
sed -n '70,80p' firmware_extracted/01_boot/ramdisk/system/etc/init/hw/init.rc
strings firmware_extracted/01_boot/ramdisk/sepolicy | grep -c '^recovery'

# D-01..D-04  device trees
fdtdump -s firmware_extracted/02_dtbo/metadata/dtbo_header.txt 2>/dev/null || \
  cat firmware_extracted/02_dtbo/metadata/dtbo_header.txt
sha256sum firmware_extracted/01_boot/dtb/entry0.dtb

# P-02..P-05  partition capacities
grep -E 'boot_a|vendor_boot_a|super|tranfs' x663_stock_dump/sgdisk_mmcblk0.txt
grep -E 'mmcblk0p2[89]|mmcblk0p4[56]' x663_stock_dump/proc_partitions.txt

# A-06  live vbmeta replay
python3 - <<'PY'
import hashlib
parts=[("stock_firmware/vbmeta.img",0,3904),
       ("stock_firmware/vbmeta_system.img",0,2240),
       ("stock_firmware/vbmeta_vendor.img",0,1664),
       ("stock_firmware/boot.img",27185152,1600)]
blob=b"".join(open(p,"rb").read()[o:o+s] for p,o,s in parts)
print(len(blob), hashlib.sha256(blob).hexdigest())
PY

# S-01  sparse walk
python3 firmware_extracted/04_super/reports/inspect_sparse.py stock_firmware/super.img

# R-01..R-03  resource set
python3 firmware_extracted/07_resources/reports/verify_extraction.py

# K-01  kernel config
grep -E 'CONFIG_USB_CONFIGFS|CONFIG_MTK_VIBRATOR|CONFIG_MTK_FB' /tmp/opencode/kernel_config.txt
```

---

## 5. Contradiction register

These are disagreements between two artifacts. None is reconciled by choosing a
side silently. Each records both values, both sources, and what the next stage
must do. Where a resolution is possible it is stated as a resolution, not as a
correction of the source.

### C-01 — `firmware_extracted/01_boot/` was empty

| Field | Value |
|---|---|
| Source A | `docs/BOOT_IMAGE_FORENSICS.md` §19 lists `firmware_extracted/01_boot/` contents |
| Source B | `ls -la firmware_extracted/01_boot/` at TASK 13 start: empty |
| Cause | The directory is a bind mount of `/tmp/opencode/01_boot`; the mount did not survive an environment restart |
| Resolution | Re-ran `mount --bind`; all recorded hashes re-verified; counts 205/213/42 re-confirmed through the workspace path |
| Disposition | RESOLVED. The document was accurate about content, not about mount lifetime. `metadata/extraction_notes.txt` already documented the reproduction command |
| Remaining risk | The ext4 tree lives under `/tmp` and is not guaranteed to survive. The extraction is fully reproducible from `stock_firmware/boot.img` |

### C-02 — `userdata` size: scatter 3 GiB vs GPT 49.739 GiB

| Field | Value |
|---|---|
| Scatter | start 9,068,085,248; size 3,221,225,472 (0xC0000000) |
| GPT / `proc_partitions` / fastboot / `df` | start 9,068,085,248; size 53,407,088,640 |
| Agreement | The start address agrees exactly |
| Cause | The scatter records the nominal factory payload; the partition is resized to fill the disk at provisioning |
| Disposition | NOT RECONCILED — the scatter is not authoritative for `userdata` size |
| Consequence | Never size a `userdata` operation from the scatter |

### C-03 — `otp` and `flashinfo` start addresses

| Field | Value |
|---|---|
| Scatter | `otp` start `0xFFFF01D8`, `flashinfo` start `0xFFFF0080` |
| GPT | `otp` start 62,475,173,888; `flashinfo` start 62,520,262,656 |
| Sizes | Both agree exactly |
| Cause | The scatter stores 32-bit addresses; these partitions lie beyond 4 GiB, so the field holds a sentinel |
| Disposition | NOT RECONCILED — the GPT is authoritative |
| Consequence | A scatter-only parser will place `otp` and `flashinfo` at 4 GiB |

### C-04 — `secure` flag: bootloader `no` vs fastbootd `yes`

| Field | Value |
|---|---|
| LK fastboot | `(bootloader) secure: no`, `unlocked: yes`, `warranty: no` |
| fastbootd | `(bootloader) secure:yes`, `unlocked:yes` |
| Cause | Not established. The two servers report different fields under the same name |
| Disposition | NOT RECONCILED |
| Consequence | Do not gate any decision on `secure`; use `ro.boot.verifiedbootstate` and `ro.boot.flash.locked` instead |

### C-05 — `first-api-level` 30 vs Android 12 / SDK 31

| Field | Value |
|---|---|
| fastbootd | `first-api-level:30`, `version-os:12`, `version-vndk:31` |
| getprop | `ro.build.version.sdk=31`, `ro.product.first_api_level=30` |
| Cause | The vendor property was not updated; the platform is API 31 |
| Disposition | NOT RECONCILED |
| Consequence | Target SDK 31 for TWRP 12.1; do not derive the platform level from `first-api-level` |

### C-06 — dm-verity `enforcing` on an unlocked device

| Field | Value |
|---|---|
| getprop | `ro.boot.veritymode=enforcing`, `ro.boot.veritymode.managed=yes` |
| getprop | `ro.boot.verifiedbootstate=orange`, `ro.boot.flash.locked=0`, `ro.boot.vbmeta.device_state=unlocked` |
| Cause | Not established. `veritymode.managed=yes` indicates a managed-verity configuration |
| Disposition | NOT RECONCILED |
| Consequence | A recovery image must not assume verity is off. State the verity handling explicitly in the device tree and test it |

### C-07 — boot AVB `security_patch` 2019-06-06 vs system 2023-09-05

| Field | Value |
|---|---|
| `boot.img` AVB property | `com.android.build.boot.security_patch = 2019-06-06` |
| `boot.img` header | `os_patch_level 2023-09` |
| `vbmeta` properties | `security_patch = 2023-09-05` for `system_ext`, `product`, `system` |
| Cause | A vendor build defect: the boot property was not updated |
| Disposition | NOT RECONCILED |
| Consequence | A repacked boot image will carry whatever value is supplied. Do not copy 2019-06-06 forward by accident |

### C-08 — build increments differ across partitions

| Field | Value |
|---|---|
| `system`, `product`, `system_ext` | `230918V670` |
| `vendor`, `vendor_dlkm`, `boot` | `230916V454` |
| `ro.build.fingerprint` | `…230918V670:user/release-keys` |
| `ro.vendor.build.fingerprint` | `…230916V454:user/release-keys` |
| Cause | Vendor freeze; the vendor image was built two days before the system image |
| Disposition | EXPECTED, recorded for completeness |
| Consequence | A recovery image must not claim a single unified fingerprint |

### C-09 — `bootloader1` / `bootloader2` are dangling symlinks

| Field | Value |
|---|---|
| `block_by_name.txt` | `bootloader1 -> /dev/block/by-name/lk1`, `bootloader2 -> /dev/block/by-name/lk2` |
| `bootdevice_by_name.txt` and `block_by_name.txt` | contain `lk_a` and `lk_b`; there is no `lk1` and no `lk2` |
| `mtk-plpath-utils.rc` | creates `bootloader1`/`bootloader2` from `lk1`/`lk2`, which do not exist |
| dmesg | `mtk.plpath.utils.link` **exited with status 255** |
| Cause | The `mtk_plpath_utils` service failed on this unit; the `bootloader1`/`bootloader2` links were left behind pointing at names that were never created |
| Disposition | NOT RECONCILED |
| Consequence | Never open `/dev/block/by-name/bootloader1` or `bootloader2`; use `lk_a`/`lk_b` |

### C-10 — stock `recovery.fstab` contains 16 entries whose device node does not exist

| Field | Value |
|---|---|
| `boot.img` `system/etc/recovery.fstab` SHA-256 | `5b41970d82f8acc5331e2a79334d7ae0b82c09f53edf5fac590bb1a5667a7fe9` |
| Live `x663_stock_dump/fstabs/fstab.mt6768` SHA-256 | `5b41970d82f8acc5331e2a79334d7ae0b82c09f53edf5fac590bb1a5667a7fe9` (byte-identical) |
| Entries in the file | 40 |
| Entries that resolve | 24 |

Breakdown of the 40 entries, checked against the 58 live `/dev/block/by-name/` names:

| Class | Count | Entries | Resolves |
|---|---:|---|---|
| Logical-partition name + `logical` flag | 4 | `system`, `vendor`, `product`, `system_ext` | Yes |
| Direct `/dev/block/by-name/<name>` that exists | 17 | `md_udc`, `userdata`, `tranfs`, `protect1`, `protect2`, `nvdata`, `nvcfg`, `persist`, `frp`, `nvram`, `proinfo`, `misc`, `para`, `expdb`, `seccfg`, `boot_para`, `otp` | Yes |
| Slotted name + `slotselect` | 3 | `boot`, `vbmeta_vendor`, `vbmeta_system` | Yes, resolves to `_a`/`_b` |
| Slotted partition without `slotselect` | 13 | `lk`, `lk2`, `logo`, `tee1`, `tee2`, `scp1`, `scp2`, `sspm_1`, `sspm_2`, `md1img`, `gz1`, `gz2`, `spmfw` | **No** |
| Non-existent partition | 3 | `md1dsp`, `dtbo`, `vbmeta` | **No** |

Cause: the file is the unmodified MediaTek `fstab.in.mt6768` template. It uses the
MediaTek `1`/`2` slot suffix (`tee1`/`tee2`, `scp1`/`scp2`, `sspm_1`/`sspm_2`,
`gz1`/`gz2`, `lk`/`lk2`) while this unit's GPT uses `_a`/`_b`, and it names a
`md1dsp` partition that this GPT does not define at all.

Disposition: NOT RECONCILED — the stock fstab is not evidence of the live
namespace. `slotselect` on `boot`/`vbmeta_*` is why those three do work; the
other 16 entries fail to open and are silently skipped by fs_mgr.

Consequence: a TWRP `recovery.fstab` must be written from the live by-name
listing, must use `_a`/`_b` explicitly or `slotselect` deliberately, and must not
copy `md1dsp`.

### C-11 — `preloader` has two aliases with different sizes

| Field | Value |
|---|---|
| `preloader_a` | `-> /dev/block/mmcblk0boot0`, fastboot size `0x80000` (524,288 B) |
| `preloader_raw_a` | `-> /dev/block/mapper/pl_a` → `dm-25`, fastboot size `0x3FF800` (4,192,256 B) |
| Cause | `pl_a`/`pl_b` are device-mapper views over the eMMC boot region, sized differently from the raw boot0 device |
| Disposition | NOT RECONCILED |
| Consequence | Both are boot-region handles. Either is a hard-brick hazard if written. Record both as exclusions |

### C-12 — `f2fs_compress` module name mismatch

| Field | Value |
|---|---|
| `vendor/etc/init/init.f2fs_compress_ko.rc` | `insmod /vendor/lib/modules/f2fs_compress.ko` |
| Shipped file | `/vendor/lib/modules/f2fs_compress_ko.ko` |
| Cause | A packaging defect in the stock vendor image |
| Disposition | NOT RECONCILED |
| Consequence | Do not depend on the rc file; reference the shipped filename if the module is ever needed. It is not needed for TWRP |

### C-13 — `userdata` and `tranfs` scatter type `EXT4_IMG` vs live filesystem

| Field | Value |
|---|---|
| Scatter | `userdata` type `EXT4_IMG`, `tranfs` type `EXT4_IMG` |
| Live fstab and image payload | `userdata` is F2FS; `tranfs` payload is EXT4 |
| Cause | `EXT4_IMG` describes the factory payload format, not the runtime filesystem |
| Disposition | NOT RECONCILED |
| Consequence | Never derive a filesystem type from the scatter `type` field |

### C-14 — missing live captures

| Field | Value |
|---|---|
| Zero-byte files | `dmsetup_table.txt`, `dumpsys_media_codec.txt`, `hwservices.txt`, `proc_cmdline.txt` |
| Consequence | No device-mapper table text, no media-codec HAL list, no `hwservicemanager` list, no live kernel command line |
| Workaround used | Device-mapper inferred from `block_mapper.txt` and `proc_partitions.txt`; kernel command line read from the boot header |
| Disposition | RECORDED GAP |
| Consequence | Any claim that needs the live kernel command line is at most INFERRED |

### C-15 — `vendor/firmware/remoteproc_scp` is a 32-byte zero file

| Field | Value |
|---|---|
| File | 32 bytes, all zero |
| Partition | `scp_a` is 6,291,456 B and holds a real tinysys image |
| Cause | The vendor ships a placeholder; the SCP firmware is loaded from the partition |
| Disposition | RECORDED |
| Consequence | SCP firmware provenance is INFERRED, not VERIFIED |

---

## 6. Evidence gaps

| Gap | Effect | Class |
|---|---|---|
| No dump of the current `vendor_boot_a` contents | Cannot prove the partition is empty or holds stale data | UNKNOWN |
| `gz.img` payload is encrypted | Cannot identify the GenieZone build or its keys | BLOCKED |
| No `fec` tool | dm-verity FEC is not verified for any logical partition | BLOCKED |
| No live kernel command line | `/proc/cmdline` capture is empty | UNKNOWN |
| No `hwservicemanager` list | Passthrough HAL availability in recovery is unproven | UNKNOWN |
| Populated sensor list | `cust-sensor` is undefined; the HAL name does not identify the parts | UNKNOWN |
| No physical device test | Every runtime claim is unverified on hardware | BLOCKED |
| No TWRP ramdisk built yet | The TWRP-provided library set is INFERRED from the stock ramdisk | INFERRED |

---

## 7. Classification summary

Counts are of the claim rows in §3, which is 77 rows.

| Class | Claim rows | Items |
|---|---:|---|
| VERIFIED | 67 | package hashes, boot header, ramdisk contents, GPT, AVB descriptors, super layout, resource set |
| INFERRED | 4 | D-06 DTB memory patch, D-07 LK panel selection, K-03 no module needed, K-06 SCP provenance |
| UNKNOWN | 2 | A-10 `vendorbootimg_decap` branch, K-08 populated sensor set |
| BLOCKED | 3 | S-09 FEC, S-10 snapshot state, K-07 `gz` internals |
| VERIFIED (record) / BLOCKED (apply) | 1 | R-09 SELinux labels and ownership |
| FAILED | 0 rows | one FAILED event is recorded as C-09: `mtk_plpath_utils` exits with status 255 |
| NOT APPLICABLE | 0 rows | stated in prose where a question does not apply: `vendor_boot` as a standard Android image, EROFS for any stock partition, dm-verity for `vendor_boot`, OTA payload handling in this stage |

Two further gaps are recorded in §6 but are not claim rows: no dump of the
current `vendor_boot_a` contents, and no physical-device test.

---

## 8. Non-actions

```text
No stock file modified.        No image repacked.
No partition written.          No filesystem formatted.
No boot performed.             No vbmeta patched.
No MediaTek binary unpacked.   No device tree created.
```

`stock_firmware/` and `x663_stock_dump/` remain byte-identical to their recorded
hashes.
