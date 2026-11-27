# X663 Partition Layout Analysis

**Device:** Infinix X663 (MT6768), project `x663_h6915`
**Task:** TASK 08 — derive the real partition layout from the MediaTek scatter files and cross-check every value against the live dump.
**Companion document:** `docs/VENDOR_BOOT_RESOURCE_PARTITION_FEASIBILITY.md` (repurposing `vendor_boot` as a custom EXT4 resource partition).
**Date:** 2026-11-27

This document is evidence only. No partition was written, formatted, flashed, or repacked. No filesystem image was generated.

---

## 0. Status summary

| Item | Result | Class |
|---|---|---|
| Scatter `.txt` and `.xml` agree on every partition field | 52 entries, 0 field differences | VERIFIED |
| GPT contains 49 named partitions | `sgdisk` lists 1–49 | VERIFIED |
| Scatter contains 52 entries | 49 GPT partitions + `preloader`, `pgpt`, `sgpt` | VERIFIED |
| Scatter start and size match GPT for 46 of 49 partitions | 3 differences explained below | VERIFIED |
| Every GPT partition with a live block node matches `proc_partitions` | 49 of 49 | VERIFIED |
| Every fastboot-advertised size matches GPT | all advertised names | VERIFIED |
| `boot` partition is 32 MiB | `boot_a` = `boot_b` = 33,554,432 bytes | VERIFIED |
| `vendor_boot` partition is 64 MiB | `vendor_boot_a` = `vendor_boot_b` = 67,108,864 bytes | VERIFIED |
| `super` partition is 7,755,374,592 bytes | GPT, scatter, proc, fastboot, lpdump agree | VERIFIED |
| Active slot | `ro.boot.slot=a` | VERIFIED |
| Physical-device write/format test | not performed | BLOCKED |

---

## 1. Scope and constraints

In scope:

- Parse the stock MediaTek scatter table (`.txt` and `.xml`).
- Derive partition names, indices, start addresses, boundaries, byte sizes, block-device paths, partition types, filesystem information, and the capacities of `boot`, `vendor_boot`, and `super`.
- Cross-check every value against the live dump.
- Record contradictions and sentinel encodings instead of smoothing them over.

Out of scope and not performed:

- Writing, formatting, erasing, or flashing any partition.
- Generating an EXT4 image.
- Reading the raw contents of any partition from the device (no partition dump exists in `x663_stock_dump/`).
- Re-locking or modifying AVB state.

Repository rules honoured: `stock_firmware/` and `x663_stock_dump/` were read only. Extraction metadata was written to the gitignored `firmware_extracted/05_direct_partitions/` directory.

---

## 2. Sources and integrity

### 2.1 Primary layout source

| File | Bytes | SHA-256 |
|---|---:|---|
| `stock_firmware/MT6768_Android_scatter.txt` | 20,828 | `6437a119bae7c935da907ba1d9488375f17e0ac383529d341552c740316c96b8` |
| `stock_firmware/MT6768_Android_scatter.xml` | 35,020 | `7f9f607d0b1c5d7da5094bf5bb5921720da2ad770c3f388492b078752cacbe5e` |

Both files carry the same project identity:

```text
platform:      MT6768
project:       x663_h6915
storage:       EMMC
boot_channel:  MSDC_0
block_size:    0x20000
config_version: V1.1.8
modem_check:   false
```

### 2.2 Live cross-check sources

| File | Bytes | SHA-256 | Used for |
|---|---:|---|---|
| `x663_stock_dump/sgdisk_mmcblk0.txt` | 3,720 | `91a4f24f6ed35252568d4a5d6e94cb34ea77d582c26efc8ba8dd916ceed57d42` | GPT start/size/name |
| `x663_stock_dump/proc_partitions.txt` | 4,269 | `933c043d0cb8ba99ca9e423a527e3a3bfdf172c6ee9e76bccbc459ba61848278` | Kernel block devices and sizes |
| `x663_stock_dump/block_by_name.txt` | 4,729 | `5db2200b32bcfd2788fadce6f5a68defd23ad185f83541ab9d73eefc3143bdd0` | `/dev/block/by-name` mapping |
| `x663_stock_dump/bootdevice_by_name.txt` | 4,313 | `a238b9e4c0c5c2081243df4747376a354bdb9681864e1ce0570d467e462c0124` | Platform by-name mapping |
| `x663_stock_dump/fastboot_bootloader_vars.txt` | 7,346 | `a6840ae7250088ea0467c0d0736e5e3f4d74bda61b4614d6a2fa08a1eb88c916` | Bootloader partition sizes/types |
| `x663_stock_dump/fastbootd_vars.txt` | 3,985 | `c1b805d97e1ebe94dee61fdd4bab190506a147543233c8b6aff1dd2050738bcb` | fastbootd sizes, logical flags |
| `x663_stock_dump/lpdump_super.txt` | 1,900 | `835055c8c4e47d8781963b827ced4f49ee547a5bb0c3802b04b0b81f62719389` | `super` metadata and logical extents |
| `x663_stock_dump/dmesg.txt` | 1,957,528 | `3a9895c2cdfdeb6a8c57943d34f148bd9009cddc38cd356131daccf88974df0b` | MMC scan, EXT4 mounts, AVB |
| `x663_stock_dump/getprop.txt` | 59,207 | `43ee609fccd1ce0637239d4fe0e4d55722493321870eb9211711415b89afdb06` | Slot, AVB, dynamic-partition state |
| `x663_stock_dump/fstabs/fstab.mt6768` | 3,897 | `5b41970d82f8acc5331e2a79334d7ae0b82c09f53edf5fac590bb1a5667a7fe9` | Filesystem types and mount flags |

AVB sources:

| File | Bytes | SHA-256 |
|---|---:|---|
| `stock_firmware/vbmeta.img` | 4,096 | `0fd3b5a07cd7ac9d805924e62de619e979bc316b11a67bfa3bb9e797f31ce7f4` |
| `stock_firmware/vbmeta_system.img` | 4,096 | `dc6eb810bdec2a218badbf0148f86b1b9ccfb6897d9e82f2d84726574f67ebb0` |
| `stock_firmware/vbmeta_vendor.img` | 4,096 | `acd65fbed99ff030f2484e63dfa69994f58a1c90d074d8d72188444beaf29550` |
| `stock_firmware/boot.img` | 33,554,432 | `a4d6e3b7393304c7886ff12c29db63bf76e6198827c8c9933876454d973dc150` |

All hashes are recorded in `firmware_extracted/05_direct_partitions/source_hashes.txt`.

---

## 3. Method

1. Parse the scatter `.txt` with a line-oriented parser (`field: value` records separated by `- partition_index:`).
2. Parse the scatter `.xml` independently and compare every field of every entry.
3. Parse `sgdisk_mmcblk0.txt` into GPT index, start sector, end sector, size, code, and name.
4. Parse `proc_partitions.txt` into major/minor/1 KiB-block counts per `mmcblk0pN`.
5. Parse `fastboot_bootloader_vars.txt` and `fastbootd_vars.txt` for `partition-size:` and `partition-type:`.
6. Resolve each scatter name through `block_by_name.txt` and `bootdevice_by_name.txt` to a `mmcblk0pN` node.
7. Compare scatter start/size, GPT start/size, `proc_partitions` bytes, and fastboot size for every partition.
8. Read `lpdump_super.txt` for the `super` geometry and logical partitions.
9. Read the live `getprop` slot and AVB state.

The machine-readable results are in:

- `firmware_extracted/05_direct_partitions/scatter_parsed.json`
- `firmware_extracted/05_direct_partitions/partition_crosscheck.json`
- `firmware_extracted/05_direct_partitions/partition_table.csv`
- `firmware_extracted/05_direct_partitions/crosscheck.txt`
- `firmware_extracted/05_direct_partitions/vendor_boot_evidence.txt`
- `firmware_extracted/05_direct_partitions/avb_coverage.txt`

---

## 4. Disk geometry

From `sgdisk_mmcblk0.txt`:

```text
Disk /dev/block/mmcblk0: 122,142,720 sectors
Sector size (logical/physical): 512 / 512 bytes
Disk size: 122,142,720 x 512 = 62,537,072,640 bytes = 58.239 GiB
Partition table: GPT, 128 entries
Main table: sectors 2..33
First usable sector: 34
Last usable sector: 122,142,686
Alignment: 16 sectors (8,192 bytes)
Free space: 61 sectors (31,232 bytes)
```

The GPT is effectively full: `otp` and `flashinfo` end at sector 122,142,655 and the last usable sector is 122,142,686, leaving 31 sectors at the end plus the 34-sector head reservation.

### 4.1 Sector alignment of the resource candidate

`vendor_boot_a` starts at byte 547,356,672 = sector 1,069,056. Both the start and the 67,108,864-byte length are multiples of 4,096 bytes:

```text
547,356,672 / 4096 = 133,632
67,108,864 / 4096 = 16,384
```

`vendor_boot_b` starts at byte 908,066,816 = sector 1,773,568:

```text
908,066,816 / 4096 = 221,696
```

Both partitions are therefore suitable for a 4 KiB-block EXT4 filesystem without offset handling.

---

## 5. Scatter semantics

### 5.1 Entry count

The scatter contains 52 `partition_index` entries: `SYS0` through `SYS51`. The GPT exposes 49 named partitions. The three extra scatter entries are not GPT partitions:

| Scatter name | Scatter region | Meaning |
|---|---|---|
| `preloader` | `EMMC_BOOT1_BOOT2` | eMMC boot1/boot2 area, not the user area |
| `pgpt` | `EMMC_USER` | Primary GPT metadata |
| `sgpt` | `EMMC_USER` | Backup GPT metadata |

### 5.2 Regions, types, operations

| Field | Values observed | Count |
|---|---|---:|
| `region` | `EMMC_USER`, `EMMC_BOOT1_BOOT2` | 51 / 1 |
| `type` | `NORMAL_ROM`, `EXT4_IMG`, `SV5_BL_BIN` | 44 / 7 / 1 |
| `operation_type` | `INVISIBLE`, `UPDATE`, `PROTECTED`, `RESERVED`, `BOOTLOADERS`, `BINREGION` | 26 / 16 / 5 / 3 / 1 / 1 |

`EXT4_IMG` entries are `nvcfg`, `nvdata`, `persist`, `protect1`, `protect2`, `tranfs`, `userdata`. The `EXT4_IMG` type describes the factory payload format, not the live filesystem: `userdata` is formatted F2FS at runtime, and `nvdata`/`persist` are not mounted as ordinary EXT4 volumes by the stock fstab.

### 5.3 Sentinel addresses

The scatter stores `linear_start_addr` and `physical_start_addr` as 32-bit fields. Partitions near the end of the 58 GiB disk cannot be represented and use `0xFFFF....` sentinels:

| Partition | Scatter start | GPT start | GPT size |
|---|---:|---:|---:|
| `sgpt` | `0xFFFF0000` (4,294,901,760) | backup GPT, no GPT entry | 32,768 |
| `otp` | `0xFFFF01D8` (4,294,902,232) | 62,475,173,888 | 45,088,768 |
| `flashinfo` | `0xFFFF0080` (4,294,901,888) | 62,520,262,656 | 16,777,216 |

For these three entries the scatter start address is a sentinel, not a byte offset. The GPT is authoritative. This is the clearest proof that the scatter alone does not prove the live mapping.

### 5.4 `userdata` nominal size

The scatter gives `userdata` a nominal size of `0xC0000000` (3,221,225,472 bytes = 3 GiB). The live GPT, `proc_partitions`, `fastboot`, and `df` all show 53,407,088,640 bytes (49.739 GiB). The partition is resized to fill the remaining disk during factory provisioning; the scatter records the minimum factory payload, not the final partition size.

The start address agrees exactly: 9,068,085,248 bytes in both the scatter and the GPT.

---

## 6. Complete partition table

Start and end are byte offsets in the user area (`mmcblk0`). `End (excl.)` is the first byte after the partition. `Cross-check` compares the scatter start/size with the GPT start/size.

| # | Partition | Start byte | End byte (excl.) | Size (bytes) | Size | Start sector | Cross-check |
|---:|---|---:|---:|---:|---:|---:|---|
| 1 | `boot_para` | 32768 | 27295744 | 27262976 | 26.0 MiB | 64 | OK |
| 2 | `proinfo` | 27295744 | 30441472 | 3145728 | 3.0 MiB | 53312 | OK |
| 3 | `misc` | 30441472 | 30965760 | 524288 | 512 KiB | 59456 | OK |
| 4 | `para` | 30965760 | 31490048 | 524288 | 512 KiB | 60480 | OK |
| 5 | `expdb` | 31490048 | 52461568 | 20971520 | 20.0 MiB | 61504 | OK |
| 6 | `frp` | 52461568 | 53510144 | 1048576 | 1.0 MiB | 102464 | OK |
| 7 | `vbmeta_a` | 53510144 | 61898752 | 8388608 | 8.0 MiB | 104512 | OK |
| 8 | `vbmeta_system_a` | 61898752 | 70287360 | 8388608 | 8.0 MiB | 120896 | OK |
| 9 | `vbmeta_vendor_a` | 70287360 | 78675968 | 8388608 | 8.0 MiB | 137280 | OK |
| 10 | `vbmeta_b` | 78675968 | 87064576 | 8388608 | 8.0 MiB | 153664 | OK |
| 11 | `vbmeta_system_b` | 87064576 | 95453184 | 8388608 | 8.0 MiB | 170048 | OK |
| 12 | `vbmeta_vendor_b` | 95453184 | 103841792 | 8388608 | 8.0 MiB | 186432 | OK |
| 13 | `md_udc` | 103841792 | 127541248 | 23699456 | 22.6 MiB | 202816 | OK |
| 14 | `metadata` | 127541248 | 161095680 | 33554432 | 32.0 MiB | 249104 | OK |
| 15 | `nvcfg` | 161095680 | 194650112 | 33554432 | 32.0 MiB | 314640 | OK |
| 16 | `nvdata` | 194650112 | 261758976 | 67108864 | 64.0 MiB | 380176 | OK |
| 17 | `persist` | 261758976 | 312090624 | 50331648 | 48.0 MiB | 511248 | OK |
| 18 | `protect1` | 312090624 | 320479232 | 8388608 | 8.0 MiB | 609552 | OK |
| 19 | `protect2` | 320479232 | 335544320 | 15065088 | 14.4 MiB | 625936 | OK |
| 20 | `seccfg` | 335544320 | 343932928 | 8388608 | 8.0 MiB | 655360 | OK |
| 21 | `md1img_a` | 343932928 | 478150656 | 134217728 | 128.0 MiB | 671744 | OK |
| 22 | `spmfw_a` | 478150656 | 479199232 | 1048576 | 1.0 MiB | 933888 | OK |
| 23 | `scp_a` | 479199232 | 485490688 | 6291456 | 6.0 MiB | 935936 | OK |
| 24 | `sspm_a` | 485490688 | 486539264 | 1048576 | 1.0 MiB | 948224 | OK |
| 25 | `gz_a` | 486539264 | 503316480 | 16777216 | 16.0 MiB | 950272 | OK |
| 26 | `lk_a` | 503316480 | 505413632 | 2097152 | 2.0 MiB | 983040 | OK |
| 27 | `logo_a` | 505413632 | 513802240 | 8388608 | 8.0 MiB | 987136 | OK |
| 28 | `boot_a` | 513802240 | 547356672 | 33554432 | 32.0 MiB | 1003520 | OK |
| 29 | `vendor_boot_a` | 547356672 | 614465536 | 67108864 | 64.0 MiB | 1069056 | OK |
| 30 | `dtbo_a` | 614465536 | 622854144 | 8388608 | 8.0 MiB | 1200128 | OK |
| 31 | `tee_a` | 622854144 | 629145600 | 6291456 | 6.0 MiB | 1216512 | OK |
| 32 | `sec1` | 629145600 | 631242752 | 2097152 | 2.0 MiB | 1228800 | OK |
| 33 | `nvram` | 631242752 | 704643072 | 73400320 | 70.0 MiB | 1232896 | OK |
| 34 | `md1img_b` | 704643072 | 838860800 | 134217728 | 128.0 MiB | 1376256 | OK |
| 35 | `spmfw_b` | 838860800 | 839909376 | 1048576 | 1.0 MiB | 1638400 | OK |
| 36 | `scp_b` | 839909376 | 846200832 | 6291456 | 6.0 MiB | 1640448 | OK |
| 37 | `sspm_b` | 846200832 | 847249408 | 1048576 | 1.0 MiB | 1652736 | OK |
| 38 | `gz_b` | 847249408 | 864026624 | 16777216 | 16.0 MiB | 1654784 | OK |
| 39 | `lk_b` | 864026624 | 866123776 | 2097152 | 2.0 MiB | 1687552 | OK |
| 40 | `logo_b` | 866123776 | 874512384 | 8388608 | 8.0 MiB | 1691648 | OK |
| 41 | `boot_b` | 874512384 | 908066816 | 33554432 | 32.0 MiB | 1708032 | OK |
| 42 | `vendor_boot_b` | 908066816 | 975175680 | 67108864 | 64.0 MiB | 1773568 | OK |
| 43 | `dtbo_b` | 975175680 | 983564288 | 8388608 | 8.0 MiB | 1904640 | OK |
| 44 | `tee_b` | 983564288 | 989855744 | 6291456 | 6.0 MiB | 1921024 | OK |
| 45 | `super` | 989855744 | 8745230336 | 7755374592 | 7.223 GiB | 1933312 | OK |
| 46 | `tranfs` | 8745230336 | 9068085248 | 322854912 | 307.9 MiB | 17080528 | OK |
| 47 | `userdata` | 9068085248 | 62475173888 | 53407088640 | 49.739 GiB | 17711104 | DIFF |
| 48 | `otp` | 62475173888 | 62520262656 | 45088768 | 43.0 MiB | 122021824 | DIFF |
| 49 | `flashinfo` | 62520262656 | 62537039872 | 16777216 | 16.0 MiB | 122109888 | DIFF |

Pseudo-entries (no GPT partition):

| Scatter name | Start (scatter) | Size | Note |
|---|---:|---:|---|
| `preloader` | 0 | 524,288 | eMMC boot1/boot2; not in user-area GPT |
| `pgpt` | 0 | 32,768 | primary GPT metadata |
| `sgpt` | `0xFFFF0000` | 32,768 | backup GPT metadata; sentinel address |

### 6.1 The three differences

| Partition | Scatter | Live/GPT | Explanation |
|---|---|---|---|
| `userdata` | start 9,068,085,248; size 3,221,225,472 | start 9,068,085,248; size 53,407,088,640 | Scatter records the nominal factory payload; the partition is resized to the end of the disk. Start agrees. |
| `otp` | start `0xFFFF01D8`; size 45,088,768 | start 62,475,173,888; size 45,088,768 | 32-bit sentinel start. Size agrees. |
| `flashinfo` | start `0xFFFF0080`; size 16,777,216 | start 62,520,262,656; size 16,777,216 | 32-bit sentinel start. Size agrees. |

No size mismatch exists for `otp` or `flashinfo`; only the scatter start encoding differs. No start mismatch exists for `userdata`; only the size differs.

---

## 7. `boot`, `vendor_boot`, and `super`

### 7.1 `boot`

| Field | `boot_a` | `boot_b` |
|---|---:|---:|
| GPT index | 28 | 41 |
| Start byte | 513,802,240 | 874,512,384 |
| End byte (excl.) | 547,356,672 | 908,066,816 |
| Size | 33,554,432 (32 MiB) | 33,554,432 (32 MiB) |
| Block device | `/dev/block/mmcblk0p28` | `/dev/block/mmcblk0p41` |
| Scatter `file_name` | `boot.img` | `NONE` |
| Scatter `is_download` | `true` | `false` |
| Scatter `is_upgradable` | `true` | `true` |

The stock `boot.img` is exactly 33,554,432 bytes, padded to the partition size. Its AVB footer records an original image size of 27,183,104 bytes, leaving 6,371,328 bytes of padding. The boot header is version 2; recovery is inside `boot.img` (see `docs/BOOT_IMAGE_FORENSICS.md`).

### 7.2 `vendor_boot`

| Field | `vendor_boot_a` | `vendor_boot_b` |
|---|---:|---:|
| GPT index | 29 | 42 |
| Start byte | 547,356,672 | 908,066,816 |
| End byte (excl.) | 614,465,536 | 975,175,680 |
| Size | 67,108,864 (64 MiB) | 67,108,864 (64 MiB) |
| Block device | `/dev/block/mmcblk0p29` | `/dev/block/mmcblk0p42` |
| Scatter `file_name` | `NONE` | `NONE` |
| Scatter `is_download` | `false` | `false` |
| Scatter `operation_type` | `INVISIBLE` | `INVISIBLE` |
| Scatter `is_upgradable` | `false` | `false` |
| Fastboot type | `raw data` | `raw data` |

fastbootd reports `is-logical:vendor_boot_a:no`, `is-logical:vendor_boot_b:no`, and `has-slot:vendor_boot:yes`. Both are physical partitions, not `super` logical partitions.

Both entries are contiguous with the following `dtbo` partition:

```text
vendor_boot_a end (excl.) = 614,465,536 = dtbo_a start
vendor_boot_b end (excl.) = 975,175,680 = dtbo_b start
```

The stock firmware package contains no `vendor_boot.img`. The scatter never downloads either slot. The full feasibility analysis is in `docs/VENDOR_BOOT_RESOURCE_PARTITION_FEASIBILITY.md`.

### 7.3 `super`

| Field | Value |
|---|---|
| GPT index | 45 |
| Start byte | 989,855,744 |
| End byte (excl.) | 8,745,230,336 |
| Size | 7,755,374,592 bytes (7.223 GiB) |
| Block device | `/dev/block/mmcblk0p45` |
| Scatter `file_name` | `super.img` |
| Scatter `is_download` | `true` |
| Fastboot type | `raw data` |

`lpdump_super.txt` reports metadata version 10.2, metadata slot count 3, header flag `virtual_ab_device`, and a partition size of 7,755,374,592 bytes. The slot-A logical partitions and extents are:

| Logical partition | Group | Extent (sectors) | Size |
|---|---|---|---:|
| `product_a` | `main_a` | 2,048 .. 6,535,056 | 6,533,008 sectors |
| `system_a` | `main_a` | 6,535,168 .. 8,648,344 | 2,113,176 sectors |
| `system_ext_a` | `main_a` | 8,648,704 .. 12,744,864 | 4,096,160 sectors |
| `vendor_a` | `main_a` | 12,746,752 .. 14,662,680 | 1,915,928 sectors |

The slot-B logical partitions (`product_b`, `system_b`, `system_ext_b`, `vendor_b`) exist in metadata but have no extents. This is consistent with a virtual A/B device: slot B is a snapshot target, not a second full copy.

`super` is not a filesystem and is not mounted directly. It is the container for the dynamic partitions, which are exposed as `dm-0`..`dm-3` and mounted as `/product`, `/system`, `/system_ext`, and `/vendor`.

---

## 8. Live block-device mapping

### 8.1 By-name mapping (excerpt)

| Name | Block device |
|---|---|
| `boot_a` | `/dev/block/mmcblk0p28` |
| `boot_b` | `/dev/block/mmcblk0p41` |
| `vendor_boot_a` | `/dev/block/mmcblk0p29` |
| `vendor_boot_b` | `/dev/block/mmcblk0p42` |
| `dtbo_a` | `/dev/block/mmcblk0p30` |
| `dtbo_b` | `/dev/block/mmcblk0p43` |
| `super` | `/dev/block/mmcblk0p45` |
| `userdata` | `/dev/block/mmcblk0p47` |
| `metadata` | `/dev/block/mmcblk0p14` |

The same mapping is present under `/dev/block/platform/bootdevice/by-name/` in `bootdevice_by_name.txt`.

### 8.2 Kernel enumeration

`dmesg.txt` records a single MMC scan of the user area:

```text
mmcblk0: p1 p2 p3 ... p48 p49
```

`proc_partitions.txt` lists all 49 nodes with 1 KiB block counts. The relevant entries are:

| Node | 1 KiB blocks | Bytes | Partition |
|---|---:|---:|---|
| `mmcblk0p28` | 32,768 | 33,554,432 | `boot_a` |
| `mmcblk0p29` | 65,536 | 67,108,864 | `vendor_boot_a` |
| `mmcblk0p30` | 8,192 | 8,388,608 | `dtbo_a` |
| `mmcblk0p41` | 32,768 | 33,554,432 | `boot_b` |
| `mmcblk0p42` | 65,536 | 67,108,864 | `vendor_boot_b` |
| `mmcblk0p45` | 7,573,608 | 7,755,374,592 | `super` |
| `mmcblk0p47` | 52,155,360 | 53,407,088,640 | `userdata` |

The kernel enumerates every GPT partition before Android userspace starts. There is no separate "recovery" partition.

### 8.3 Dynamic partitions

`block_mapper.txt` shows the `super` logical partitions as device-mapper nodes:

```text
product_a      -> /dev/block/dm-0
system_a       -> /dev/block/dm-1
system_ext_a   -> /dev/block/dm-2
vendor_a       -> /dev/block/dm-3
```

`vendor_boot` does not appear in the device-mapper map. It is a physical partition, not a logical partition.

---

## 9. Slot behaviour

| Property | Value |
|---|---|
| `ro.boot.slot` | `a` |
| `ro.boot.slot_suffix` | `_a` |
| `ro.boot.dynamic_partitions` | `true` |
| `ro.boot.force_normal_boot` | `1` |
| `ro.boot.verifiedbootstate` | `orange` |
| `ro.boot.vbmeta.device_state` | `unlocked` |
| `ro.boot.flash.locked` | `0` |
| `ro.boot.veritymode` | `enforcing` |

The device is running slot A. Slot B partitions exist and are advertised by fastboot, but `boot_b`, `vendor_boot_b`, and `dtbo_b` have `file_name: NONE` and `is_download: false` in the scatter. Slot B is populated only by an OTA or by an explicit fastboot write.

For slot A, the physical block devices are:

```text
boot_a         -> /dev/block/mmcblk0p28
vendor_boot_a  -> /dev/block/mmcblk0p29
dtbo_a         -> /dev/block/mmcblk0p30
```

---

## 10. Filesystem and mount evidence

The live fstab (`x663_stock_dump/fstabs/fstab.mt6768`) declares:

| Mount point | Device | Type | Flags |
|---|---|---|---|
| `/system` | logical `system` | ext4 | `ro,wait,slotselect,avb=vbmeta_system,logical,first_stage_mount` |
| `/vendor` | logical `vendor` | ext4 | `ro,wait,slotselect,avb,logical,first_stage_mount` |
| `/product` | logical `product` | ext4 | `ro,wait,slotselect,avb,logical,first_stage_mount` |
| `/system_ext` | logical `system_ext` | ext4 | `ro,wait,slotselect,avb,logical,first_stage_mount` |
| `/metadata` | `/dev/block/by-name/md_udc` | ext4 | `noatime,nosuid,nodev,discard,wait,check,formattable,first_stage_mount` |
| `/data` | `/dev/block/by-name/userdata` | f2fs | `noatime,nosuid,nodev,discard,noflush_merge,...,fileencryption=aes-256-xts:aes-256-cts:v2,...` |

There is no `vendor_boot` entry. `vendor_boot` is not mounted by the stock system.

Kernel filesystem support, read from the configuration embedded in the stock `boot.img` kernel (`IKCFG_ST` payload):

| Config | Value |
|---|---|
| `CONFIG_EXT4_FS` | `y` |
| `CONFIG_EXT4_USE_FOR_EXT2` | `y` |
| `CONFIG_EXT4_FS_POSIX_ACL` | `y` |
| `CONFIG_EXT4_FS_SECURITY` | `y` |
| `CONFIG_JBD2` | `y` |
| `CONFIG_FS_MBCACHE` | `y` |
| `CONFIG_MMC` | `y` |
| `CONFIG_MMC_BLOCK` | `y` |
| `CONFIG_MMC_MTK` | `y` |
| `CONFIG_EFI_PARTITION` | `y` |
| `CONFIG_MSDOS_PARTITION` | `y` |
| `CONFIG_BLK_DEV_LOOP` | `y` |
| `CONFIG_BLK_DEV_DM` | `y` |
| `CONFIG_DM_VERITY` | `y` |
| `CONFIG_DM_CRYPT` | `y` |
| `CONFIG_F2FS_FS` | `y` |
| `CONFIG_VFAT_FS` | `y` |
| `CONFIG_EXFAT_FS` | `y` |
| `CONFIG_SQUASHFS` | absent |
| `CONFIG_EROFS_FS` | absent |

EXT4, JBD2, the MMC block driver, the GPT parser, loop devices, and device-mapper are all built into the stock kernel. A custom EXT4 image on a raw MMC partition is within the kernel's supported feature set.

`CONFIG_MMC_BLOCK_MINORS=32` is the minor-number stride per MMC disk, not a cap of 32 partitions; the live kernel enumerates 49 partitions, which confirms the interpretation.

---

## 11. Findings classification

### VERIFIED

- The scatter `.txt` and `.xml` describe the same 52 entries with identical partition fields.
- The live GPT contains 49 named partitions matching the 49 non-pseudo scatter entries.
- `boot_a` and `boot_b` are 33,554,432 bytes (32 MiB) each.
- `vendor_boot_a` and `vendor_boot_b` are 67,108,864 bytes (64 MiB) each.
- `vendor_boot_a` starts at byte 547,356,672 and ends at byte 614,465,536.
- `vendor_boot_b` starts at byte 908,066,816 and ends at byte 975,175,680.
- `vendor_boot_a` is `/dev/block/mmcblk0p29`; `vendor_boot_b` is `/dev/block/mmcblk0p42`.
- The kernel enumerates both `vendor_boot` partitions and reports 65,536 KiB each.
- `super` is 7,755,374,592 bytes and contains `product_a`, `system_a`, `system_ext_a`, `vendor_a`; slot-B logical partitions have no extents.
- The active slot is A.
- The scatter never downloads `vendor_boot` (`file_name: NONE`, `is_download: false`, `is_upgradable: false`).
- The stock firmware package contains no `vendor_boot.img`.
- The stock fstab and recovery init do not mount or reference `vendor_boot` except for a SELinux label.
- EXT4, JBD2, MMC block, GPT parsing, loop, and device-mapper are built into the stock kernel.
- The three scatter/GPT differences are explained: `userdata` nominal size, and 32-bit sentinel starts for `otp` and `flashinfo`.

### INFERRED

- The scatter's `EMMC_USER` byte offsets are relative to the start of the user area, and the GPT's sector 0 is the same origin. This is supported by the exact agreement of 46 partitions, but the scatter specification itself was not available.
- The `userdata` partition was resized to fill the disk after factory provisioning; the scatter records the nominal image size.
- `preloader` occupies the eMMC boot1/boot2 hardware area rather than a GPT partition; the live `preloader_a`/`preloader_b` symlinks point to `/dev/block/mmcblk0boot0` and `mmcblk0boot1`.
- Slot B partitions are populated only by OTA or explicit fastboot writes, not by the factory scatter.

### UNKNOWN

- The raw contents of any partition. No partition dump exists in `x663_stock_dump/`.
- The live `vbmeta` partition contents. `ro.boot.vbmeta.size` is 9,408 bytes, while the packaged `vbmeta.img` is 4,096 bytes, so the live image differs from the package.
- Whether the factory wrote a valid `vendor_boot` image through a step outside the scatter.

### BLOCKED

- Physical verification of any write or format operation. This requires device access, explicit approval, and a known recovery path.

---

## 12. Non-actions

- No file in `stock_firmware/` or `x663_stock_dump/` was modified.
- No partition was read, written, erased, formatted, or flashed.
- No filesystem image was generated.
- No AVB state was changed.
- No device-tree or makefile was edited.

---

## 13. Verification status

| Check | Status |
|---|---|
| Scatter parsed and compared (txt vs xml) | PASS |
| GPT parsed and compared with scatter | PASS (46 OK, 3 explained differences) |
| `proc_partitions` sizes compared with GPT | PASS (49 of 49) |
| Fastboot sizes compared with GPT | PASS (all advertised names) |
| `lpdump` compared with GPT for `super` | PASS |
| Slot and AVB state captured | PASS |
| Kernel filesystem and block config extracted | PASS |
| Raw partition content inspection | BLOCKED (no dump) |
| Physical write/format test | BLOCKED (not requested) |

The layout is sufficiently verified to design a resource partition on `vendor_boot`. The feasibility decision and its conditions are in `docs/VENDOR_BOOT_RESOURCE_PARTITION_FEASIBILITY.md`.
