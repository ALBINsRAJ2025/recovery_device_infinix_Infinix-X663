# X663 Partition Layout

**Device:** Infinix X663 (MT6768), project `x663_h6915`
**Task:** TASK 13 — consolidated partition map for the TWRP 12.1 stage
**Date:** 2026-11-28
**Derivation:** `docs/PARTITION_LAYOUT_ANALYSIS.md` (TASK 07) holds the full
scatter parse and the method. This document is the consolidated reference; it
does not replace the derivation.

No partition was written, formatted, erased, or flashed.

---

## 0. Disk geometry

| Property | Value | Source | Class |
|---|---|---|---|
| Block device | `/dev/block/mmcblk0` | `proc_partitions`, `sgdisk` | VERIFIED |
| Total sectors | 122,142,720 | `sgdisk` | VERIFIED |
| Logical / physical sector | 512 / 512 B | `sgdisk` | VERIFIED |
| Total size | 62,537,072,640 B (58.23 GiB) | sectors × 512 | VERIFIED |
| `proc_partitions` size | 61,071,360 blocks | `proc_partitions` | VERIFIED |
| Unit of `proc_partitions` | 1,024 B, not 512 B | 61,071,360 × 1,024 = 62,537,072,640 | VERIFIED |
| GPT entries | 128 | `sgdisk` | VERIFIED |
| First usable sector | 34 | `sgdisk` | VERIFIED |
| Last usable sector | 122,142,686 | `sgdisk` | VERIFIED |
| Free space | 61 sectors (30.5 KiB) | `sgdisk` | VERIFIED |
| Alignment | 16-sector boundaries | `sgdisk` | VERIFIED |
| Disk GUID | all zeros | `sgdisk` | VERIFIED |
| Media | eMMC, 58.2 GiB | `dmesg`, `sgdisk` | VERIFIED |

`proc_partitions` reports 1,024-byte blocks, so every value in that file is
double the 512-byte sector count. This is the source of the only apparent
capacity disagreement in the dump set, and it is not a disagreement:
`mmcblk0p28 = 32,768` blocks = 33,554,432 B.

---

## 1. Complete GPT

Byte offsets are in the user area. `End (excl.)` is the first byte after the
partition. `Scatter` compares the scatter's start and size with the GPT.

| # | Partition | Start byte | End byte (excl.) | Size (B) | Size | Block device | Scatter |
|---:|---|---:|---:|---:|---|---|---|
| 1 | `boot_para` | 32,768 | 27,295,744 | 27,262,976 | 26.0 MiB | `mmcblk0p1` | OK |
| 2 | `proinfo` | 27,295,744 | 30,441,472 | 3,145,728 | 3.0 MiB | `mmcblk0p2` | OK |
| 3 | `misc` | 30,441,472 | 30,965,760 | 524,288 | 512 KiB | `mmcblk0p3` | OK |
| 4 | `para` | 30,965,760 | 31,490,048 | 524,288 | 512 KiB | `mmcblk0p4` | OK |
| 5 | `expdb` | 31,490,048 | 52,461,568 | 20,971,520 | 20.0 MiB | `mmcblk0p5` | OK |
| 6 | `frp` | 52,461,568 | 53,510,144 | 1,048,576 | 1.0 MiB | `mmcblk0p6` | OK |
| 7 | `vbmeta_a` | 53,510,144 | 61,898,752 | 8,388,608 | 8.0 MiB | `mmcblk0p7` | OK |
| 8 | `vbmeta_system_a` | 61,898,752 | 70,287,360 | 8,388,608 | 8.0 MiB | `mmcblk0p8` | OK |
| 9 | `vbmeta_vendor_a` | 70,287,360 | 78,675,968 | 8,388,608 | 8.0 MiB | `mmcblk0p9` | OK |
| 10 | `vbmeta_b` | 78,675,968 | 87,064,576 | 8,388,608 | 8.0 MiB | `mmcblk0p10` | OK |
| 11 | `vbmeta_system_b` | 87,064,576 | 95,453,184 | 8,388,608 | 8.0 MiB | `mmcblk0p11` | OK |
| 12 | `vbmeta_vendor_b` | 95,453,184 | 103,841,792 | 8,388,608 | 8.0 MiB | `mmcblk0p12` | OK |
| 13 | `md_udc` | 103,841,792 | 127,541,248 | 23,699,456 | 22.6 MiB | `mmcblk0p13` | OK |
| 14 | `metadata` | 127,541,248 | 161,095,680 | 33,554,432 | 32.0 MiB | `mmcblk0p14` | OK |
| 15 | `nvcfg` | 161,095,680 | 194,650,112 | 33,554,432 | 32.0 MiB | `mmcblk0p15` | OK |
| 16 | `nvdata` | 194,650,112 | 261,758,976 | 67,108,864 | 64.0 MiB | `mmcblk0p16` | OK |
| 17 | `persist` | 261,758,976 | 312,090,624 | 50,331,648 | 48.0 MiB | `mmcblk0p17` | OK |
| 18 | `protect1` | 312,090,624 | 320,479,232 | 8,388,608 | 8.0 MiB | `mmcblk0p18` | OK |
| 19 | `protect2` | 320,479,232 | 335,544,320 | 15,065,088 | 14.4 MiB | `mmcblk0p19` | OK |
| 20 | `seccfg` | 335,544,320 | 343,932,928 | 8,388,608 | 8.0 MiB | `mmcblk0p20` | OK |
| 21 | `md1img_a` | 343,932,928 | 478,150,656 | 134,217,728 | 128.0 MiB | `mmcblk0p21` | OK |
| 22 | `spmfw_a` | 478,150,656 | 479,199,232 | 1,048,576 | 1.0 MiB | `mmcblk0p22` | OK |
| 23 | `scp_a` | 479,199,232 | 485,490,688 | 6,291,456 | 6.0 MiB | `mmcblk0p23` | OK |
| 24 | `sspm_a` | 485,490,688 | 486,539,264 | 1,048,576 | 1.0 MiB | `mmcblk0p24` | OK |
| 25 | `gz_a` | 486,539,264 | 503,316,480 | 16,777,216 | 16.0 MiB | `mmcblk0p25` | OK |
| 26 | `lk_a` | 503,316,480 | 505,413,632 | 2,097,152 | 2.0 MiB | `mmcblk0p26` | OK |
| 27 | `logo_a` | 505,413,632 | 513,802,240 | 8,388,608 | 8.0 MiB | `mmcblk0p27` | OK |
| **28** | **`boot_a`** | **513,802,240** | **547,356,672** | **33,554,432** | **32.0 MiB** | **`mmcblk0p28`** | **OK** |
| **29** | **`vendor_boot_a`** | **547,356,672** | **614,465,536** | **67,108,864** | **64.0 MiB** | **`mmcblk0p29`** | **OK** |
| 30 | `dtbo_a` | 614,465,536 | 622,854,144 | 8,388,608 | 8.0 MiB | `mmcblk0p30` | OK |
| 31 | `tee_a` | 622,854,144 | 629,145,600 | 6,291,456 | 6.0 MiB | `mmcblk0p31` | OK |
| 32 | `sec1` | 629,145,600 | 631,242,752 | 2,097,152 | 2.0 MiB | `mmcblk0p32` | OK |
| 33 | `nvram` | 631,242,752 | 704,643,072 | 73,400,320 | 70.0 MiB | `mmcblk0p33` | OK |
| 34 | `md1img_b` | 704,643,072 | 838,860,800 | 134,217,728 | 128.0 MiB | `mmcblk0p34` | OK |
| 35 | `spmfw_b` | 838,860,800 | 839,909,376 | 1,048,576 | 1.0 MiB | `mmcblk0p35` | OK |
| 36 | `scp_b` | 839,909,376 | 846,200,832 | 6,291,456 | 6.0 MiB | `mmcblk0p36` | OK |
| 37 | `sspm_b` | 846,200,832 | 847,249,408 | 1,048,576 | 1.0 MiB | `mmcblk0p37` | OK |
| 38 | `gz_b` | 847,249,408 | 864,026,624 | 16,777,216 | 16.0 MiB | `mmcblk0p38` | OK |
| 39 | `lk_b` | 864,026,624 | 866,123,776 | 2,097,152 | 2.0 MiB | `mmcblk0p39` | OK |
| 40 | `logo_b` | 866,123,776 | 874,512,384 | 8,388,608 | 8.0 MiB | `mmcblk0p40` | OK |
| 41 | `boot_b` | 874,512,384 | 908,066,816 | 33,554,432 | 32.0 MiB | `mmcblk0p41` | OK |
| 42 | `vendor_boot_b` | 908,066,816 | 975,175,680 | 67,108,864 | 64.0 MiB | `mmcblk0p42` | OK |
| 43 | `dtbo_b` | 975,175,680 | 983,564,288 | 8,388,608 | 8.0 MiB | `mmcblk0p43` | OK |
| 44 | `tee_b` | 983,564,288 | 989,855,744 | 6,291,456 | 6.0 MiB | `mmcblk0p44` | OK |
| 45 | `super` | 989,855,744 | 8,745,230,336 | 7,755,374,592 | 7.223 GiB | `mmcblk0p45` | OK |
| 46 | `tranfs` | 8,745,230,336 | 9,068,085,248 | 322,854,912 | 307.9 MiB | `mmcblk0p46` | OK |
| 47 | `userdata` | 9,068,085,248 | 62,475,173,888 | 53,407,088,640 | 49.739 GiB | `mmcblk0p47` | **DIFF** |
| 48 | `otp` | 62,475,173,888 | 62,520,262,656 | 45,088,768 | 43.0 MiB | `mmcblk0p48` | **DIFF** |
| 49 | `flashinfo` | 62,520,262,656 | 62,537,039,872 | 16,777,216 | 16.0 MiB | `mmcblk0p49` | **DIFF** |

Total allocated by GPT = 62,537,007,104 B. The remaining 65,536 B is metadata
outside the usable range: the primary GPT area (sectors 0–63, 32 KiB) and the
backup GPT area (last 64 sectors, 32 KiB). Usable free space is 61 sectors
(31,232 B) — 30 sectors before `boot_para` and 31 sectors after `flashinfo`.

### 1.1 The three DIFF rows

| Partition | Scatter | GPT / live | Nature of the difference |
|---|---|---|---|
| `userdata` | start 9,068,085,248, size 3,221,225,472 | start 9,068,085,248, size 53,407,088,640 | Start agrees; the scatter holds the nominal factory payload, the partition is resized to fill the disk |
| `otp` | start `0xFFFF01D8`, size 45,088,768 | start 62,475,173,888, size 45,088,768 | Size agrees; the scatter start is a 32-bit sentinel |
| `flashinfo` | start `0xFFFF0080`, size 16,777,216 | start 62,520,262,656, size 16,777,216 | Size agrees; the scatter start is a 32-bit sentinel |

`sgpt` is also a sentinel (`0xFFFF0000`) but has no GPT entry. See
`docs/EVIDENCE_LEDGER.md` C-02 and C-03.

### 1.2 Pseudo-entries that are not GPT partitions

| Scatter name | Region | Start | Size | Meaning |
|---|---|---:|---:|---|
| `preloader` | `EMMC_BOOT1_BOOT2` | 0 | 524,288 | eMMC boot1/boot2 area |
| `pgpt` | `EMMC_USER` | 0 | 32,768 | Primary GPT |
| `sgpt` | `EMMC_USER` | `0xFFFF0000` | 32,768 | Backup GPT |

The scatter has 52 entries; the GPT has 49. The three extra entries are these.

---

## 2. Slot structure

| Slot A | Slot B | Size each | `has-slot` |
|---|---|---|---|
| `vbmeta_a` (7) | `vbmeta_b` (10) | 8 MiB | yes |
| `vbmeta_system_a` (8) | `vbmeta_system_b` (11) | 8 MiB | yes |
| `vbmeta_vendor_a` (9) | `vbmeta_vendor_b` (12) | 8 MiB | yes |
| `md1img_a` (21) | `md1img_b` (34) | 128 MiB | yes |
| `spmfw_a` (22) | `spmfw_b` (35) | 1 MiB | yes |
| `scp_a` (23) | `scp_b` (36) | 6 MiB | yes |
| `sspm_a` (24) | `sspm_b` (37) | 1 MiB | yes |
| `gz_a` (25) | `gz_b` (38) | 16 MiB | yes |
| `lk_a` (26) | `lk_b` (39) | 2 MiB | yes |
| `logo_a` (27) | `logo_b` (40) | 8 MiB | yes |
| `boot_a` (28) | `boot_b` (41) | 32 MiB | yes |
| `vendor_boot_a` (29) | `vendor_boot_b` (42) | 64 MiB | yes |
| `dtbo_a` (30) | `dtbo_b` (43) | 8 MiB | yes |
| `tee_a` (31) | `tee_b` (44) | 6 MiB | yes |

Single-instance partitions: `boot_para`, `proinfo`, `misc`, `para`, `expdb`,
`frp`, `md_udc`, `metadata`, `nvcfg`, `nvdata`, `persist`, `protect1`,
`protect2`, `seccfg`, `sec1`, `nvram`, `super`, `tranfs`, `userdata`, `otp`,
`flashinfo`.

Active slot: **A** (`ro.boot.slot=a`, `current-slot: a`,
`ro.boot.slot_suffix=_a`, `slot-successful:a=yes`, `slot-retry-count:a=7`).

### 2.1 Slot B is present but not populated

| Observation | Value | Class |
|---|---|---|
| All logical `_b` partitions declared size | 0, no extents | VERIFIED |
| `product_b`, `system_b`, `system_ext_b`, `vendor_b` fastboot size | `0x0` | VERIFIED |
| `vendor_boot_b` scatter | `is_download: false`, `INVISIBLE` | VERIFIED |
| `boot_b` scatter | `is_download: false` | VERIFIED |
| `md1img_b`, `scp_b`, `gz_b`, `lk_b`, `tee_b`, `dtbo_b`, `logo_b` scatter | present, sizes match slot A | VERIFIED |

The unit is a virtual-A/B device whose inactive slot has no `super` extents. The
physical `_b` partitions exist at full size, so slot B is a genuine fallback for
`boot`, `vendor_boot`, `dtbo`, `lk` and the MTK firmware partitions, but not for
the logical system partitions.

---

## 3. Capacity reference

| Partition | Bytes | MiB | GiB | Used by stock |
|---|---:|---:|---:|---:|
| `boot_a` / `boot_b` | 33,554,432 | 32.000 | 0.031 | 27,183,104 |
| `vendor_boot_a` / `_b` | 67,108,864 | 64.000 | 0.0625 | 0 |
| `dtbo_a` / `_b` | 8,388,608 | 8.000 | 0.0078 | 49,472 |
| `lk_a` / `_b` | 2,097,152 | 2.000 | 0.0020 | 1,169,168 |
| `tee_a` / `_b` | 6,291,456 | 6.000 | 0.0059 | 900,960 |
| `gz_a` / `_b` | 16,777,216 | 16.000 | 0.0156 | 2,823,728 |
| `scp_a` / `_b` | 6,291,456 | 6.000 | 0.0059 | 664,080 |
| `sspm_a` / `_b` | 1,048,576 | 1.000 | 0.0010 | 505,200 |
| `spmfw_a` / `_b` | 1,048,576 | 1.000 | 0.0010 | 49,360 |
| `md1img_a` / `_b` | 134,217,728 | 128.000 | 0.125 | 51,047,392 |
| `logo_a` / `_b` | 8,388,608 | 8.000 | 0.0078 | 1,340,576 |
| `super` | 7,755,374,592 | 7,396.1 | 7.223 | 7,505,035,264 |
| `tranfs` | 322,854,912 | 307.9 | 0.301 | 322,854,912 (sparse) |
| `userdata` | 53,407,088,640 | 50,933.0 | 49.739 | 114,889,088 (sparse) |

`vendor_boot` is 64 MiB of which the stock system uses none. `boot` is 32 MiB of
which the stock image uses 27,183,104 B, leaving 6,371,328 B. See
`docs/BOOT_ARCHITECTURE.md` §3.

---

## 4. Block-device namespace

### 4.1 By-name

`/dev/block/by-name/` contains **58** entries: the 49 GPT partitions, the four
preloader aliases (`preloader_a`, `preloader_b`, `preloader_raw_a`,
`preloader_raw_b`), the two dangling `bootloader1`/`bootloader2` links, plus
`mmcblk0`, `mmcblk0boot0` and `mmcblk0boot1`. Every GPT partition is present
under its GPT name; there is no non-suffixed alias for the slotted partitions.

```
boot_a        -> /dev/block/mmcblk0p28     boot_b        -> /dev/block/mmcblk0p41
vendor_boot_a -> /dev/block/mmcblk0p29     vendor_boot_b -> /dev/block/mmcblk0p42
dtbo_a        -> /dev/block/mmcblk0p30     dtbo_b        -> /dev/block/mmcblk0p43
lk_a          -> /dev/block/mmcblk0p26     lk_b          -> /dev/block/mmcblk0p39
tee_a         -> /dev/block/mmcblk0p31     tee_b         -> /dev/block/mmcblk0p44
super         -> /dev/block/mmcblk0p45     tranfs        -> /dev/block/mmcblk0p46
userdata      -> /dev/block/mmcblk0p47     metadata      -> /dev/block/mmcblk0p14
```

Two entries are **dangling** and must never be opened:

```
bootloader1   -> /dev/block/by-name/lk1    (lk1 does not exist)
bootloader2   -> /dev/block/by-name/lk2    (lk2 does not exist)
```

Cause: the `mtk_plpath_utils` service exits with status 255 on this unit
(`dmesg`), leaving the `bootloader1`/`bootloader2` links pointing at names that
were never created. See `docs/EVIDENCE_LEDGER.md` C-09.

### 4.2 Boot region

The eMMC boot region is exposed under four names:

| Name | Target | fastboot size | Hazard |
|---|---|---:|---|
| `preloader_a` | `/dev/block/mmcblk0boot0` | `0x80000` (524,288) | **hard brick** |
| `preloader_b` | `/dev/block/mmcblk0boot1` | `0x80000` (524,288) | **hard brick** |
| `preloader_raw_a` | `/dev/block/mapper/pl_a` → `dm-25` | `0x3FF800` (4,192,256) | **hard brick** |
| `preloader_raw_b` | `/dev/block/mapper/pl_b` → `dm-26` | `0x3FF800` (4,192,256) | **hard brick** |

The same physical boot region is reachable through four names with two different
sizes. A naive "back up every partition" or "wipe every partition" loop will
find writable handles to the bootloader. All four are hard exclusions.

### 4.3 Dynamic partitions

`super` is `/dev/block/mmcblk0p45`. The four populated logical partitions appear
as device-mapper devices and again as dm-verity devices:

| Logical partition | dm device | Verity device | Size (B) |
|---|---|---|---:|
| `product_a` | `dm-0` | `dm-6` | 3,344,900,096 |
| `system_a` | `dm-1` | `dm-4` | 1,081,946,112 |
| `system_ext_a` | `dm-2` | `dm-7` | 2,097,233,920 |
| `vendor_a` | `dm-3` | `dm-5` | 980,955,136 |
| `userdata` | `dm-8` | — | 53,407,088,640 |

The Apex payloads occupy `dm-9` … `dm-24`. `pl_a`/`pl_b` are `dm-25`/`dm-26`.

### 4.4 Major/minor split

`mmcblk0p1` … `mmcblk0p31` are major 179. `mmcblk0p32` … `mmcblk0p49` are
major 259, minors 0–17, because the MMC block driver caps a major at 16 minors.
This is a kernel detail, not a layout difference: `sec1` is still GPT 32 and
`flashinfo` is still GPT 49.

---

## 5. Logical partition table

Metadata version 10.2, 3 metadata slots, header flag `virtual_ab_device`,
logical block size 4,096 B.

| Partition | Group | Attributes | Sectors | Bytes | Extent start sector |
|---|---|---|---:|---:|---:|
| `product_a` | `main_a` | readonly | 6,533,008 | 3,344,900,096 | 2,048 |
| `system_a` | `main_a` | readonly | 2,113,176 | 1,081,946,112 | 6,535,168 |
| `system_ext_a` | `main_a` | readonly | 4,096,160 | 2,097,233,920 | 8,648,704 |
| `vendor_a` | `main_a` | readonly | 1,915,928 | 980,955,136 | 12,746,752 |
| `product_b` | `main_b` | readonly | 0 | 0 | — |
| `system_b` | `main_b` | readonly | 0 | 0 | — |
| `system_ext_b` | `main_b` | readonly | 0 | 0 | — |
| `vendor_b` | `main_b` | readonly | 0 | 0 | — |

Group accounting: `main_a` maximum 7,753,277,440 B, used 7,505,035,264 B
(96.80 %), free 236.74 MiB. `main_b` maximum 7,753,277,440 B, used 0.

Unallocated `super` ranges: 56 KiB, 180 KiB, 944 KiB, and a 236.59 MiB tail.

The live `lpdump_super.txt` and the metadata parsed out of `super.img` agree
exactly on every row.

---

## 6. Mount map (stock)

From `x663_stock_dump/fstabs/fstab.mt6768` and `proc_mounts.txt`:

| Mount point | Source | Type | Notes |
|---|---|---|---|
| `/system` | `system` (logical) | ext4 | `avb=vbmeta_system`, `logical`, `first_stage_mount` |
| `/system_ext` | `system_ext` (logical) | ext4 | `avb`, `logical` |
| `/product` | `product` (logical) | ext4 | `avb`, `logical` |
| `/vendor` | `vendor` (logical) | ext4 | `avb`, `logical` |
| `/metadata` | `md_udc` | ext4 | FBE key directory |
| `/data` | `userdata` | f2fs | `fileencryption=aes-256-xts:aes-256-cts:v2`, `fscompress`, `quota` |
| `/tranfs` | `tranfs` | ext4 | `nofail`, `formattable` |
| `/mnt/vendor/protect_f` | `protect1` | ext4 | `commit=1`, `nodelalloc` |
| `/mnt/vendor/protect_s` | `protect2` | ext4 | `commit=1`, `nodelalloc` |
| `/mnt/vendor/nvdata` | `nvdata` | ext4 | `commit=1`, `nodelalloc` |
| `/mnt/vendor/nvcfg` | `nvcfg` | ext4 | `commit=1`, `nodelalloc` |
| `/mnt/vendor/persist` | `persist` | ext4 | `commit=1`, `nodelalloc` |

The stock `recovery.fstab` is byte-identical to the live `fstab.mt6768`
(SHA-256 `5b41970d…`) and has 40 entries. 24 resolve against the live namespace;
16 do not: 13 slotted partitions named without `slotselect` (`lk`, `lk2`, `logo`,
`tee1`, `tee2`, `scp1`, `scp2`, `sspm_1`, `sspm_2`, `md1img`, `gz1`, `gz2`,
`spmfw`) and 3 names that exist nowhere (`md1dsp`, `dtbo`, `vbmeta`). See
`docs/EVIDENCE_LEDGER.md` C-10. A TWRP `recovery.fstab` must be written from
§4.1, not copied from the stock file.

---

## 7. Operations the layout forbids

| Operation | Why | Severity |
|---|---|---|
| Write `mmcblk0boot0` / `mmcblk0boot1` | preloader | hard brick |
| Write `/dev/block/mapper/pl_a` / `pl_b` | preloader alias | hard brick |
| Write `lk_a` / `lk_b` | bootloader | hard brick |
| Write `seccfg` | unlock state | brick or re-lock |
| Write `nvram`, `nvdata`, `nvcfg`, `proinfo` | radio and calibration identity | permanent loss |
| Write `persist`, `protect1`, `protect2` | DRM keys, sensor calibration, widevine | permanent loss |
| Write `otp`, `flashinfo` | factory data | permanent loss |
| Format `md_udc` | FBE metadata; destroys `/data` access | data loss |
| Write `super` without re-signing | breaks dm-verity and AVB | no boot |

---

## 8. Non-actions

```text
No partition written.      No partition formatted.
No GPT modified.           No super repacked.
No vendor_boot written.    No boot performed.
```

Sources: `stock_firmware/MT6768_Android_scatter.{txt,xml}`,
`x663_stock_dump/sgdisk_mmcblk0.txt`, `proc_partitions.txt`,
`block_by_name.txt`, `bootdevice_by_name.txt`, `block_mapper.txt`,
`fastboot_bootloader_vars.txt`, `fastbootd_vars.txt`, `lpdump_super.txt`.
