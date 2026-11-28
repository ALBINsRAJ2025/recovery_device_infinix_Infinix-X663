# X663 Firmware Extraction Summary

**Device:** Infinix X663 (MT6768), project `x663_h6915`
**Task:** TASK 13 — audit every completed extraction stage against the 14 review items
**Date:** 2026-11-28

This document reviews the extraction work already performed. No extraction was
repeated except where evidence showed a missing result (`01_boot`, item 3).

Result at a glance:

| # | Review item | Result |
|---:|---|---|
| 1 | Original firmware integrity | PASS — 36/36 |
| 2 | Source checksums | PASS — all recorded |
| 3 | Boot header and ramdisk analysis | PASS — restored, hashes re-verified |
| 4 | DTBO and DTB extraction | PASS |
| 5 | Partition mappings | PASS — 3 documented differences |
| 6 | Boot partition capacity | PASS — 32 MiB, 6.08 MiB headroom |
| 7 | `vendor_boot` capacity and block mapping | PASS — 64 MiB, `mmcblk0p29` |
| 8 | AVB and integrity constraints | PASS, with one BLOCKED sub-item |
| 9 | `super` image metadata | PASS |
| 10 | Logical partition extraction | PASS — 4/4 byte-identical |
| 11 | Vendor/ODM resource inventory | PASS — 2,507 entries |
| 12 | Library dependencies | PASS — 0 unresolved |
| 13 | MediaTek platform dependencies | PASS, one BLOCKED image |
| 14 | Extraction toolchain completeness | PASS with 1 defect, 4 gaps |

---

## 1. Original firmware integrity

| Check | Result |
|---|---|
| Files in `stock_firmware/` | 36 |
| Total bytes | 7,649,306,972 |
| Re-hashed at TASK 13 | 36 of 36 OK |
| Files modified since inventory | 0 |

Command:

```bash
cd stock_firmware && sha256sum -c ../firmware_extracted/00_inventory/sha256_checksums.txt
```

Classification breakdown from `inventory_facts.json`:

| Class | Count | Bytes |
|---|---:|---:|
| `android_boot` | 1 | 33,554,432 |
| `android_sparse` | 3 | 7,531,532,060 |
| `avb_vbmeta` | 3 | 12,288 |
| `dtbo_table` | 1 | 8,388,608 |
| `lp_metadata` | 1 | 4,976 |
| `mtk_catd_database` | 2 | 15,073,660 |
| `mtk_firmware` | 8 | 58,500,464 |
| `mtk_preloader_raw` | 2 | 658,304 |
| `mtk_preloader_wrapped` | 3 | 993,600 |
| `text` | 12 | 588,580 |

**Class: VERIFIED.**

Three byte-identical duplicate pairs are recorded rather than deduplicated:

| Group | Members | Shared SHA-256 |
|---|---|---|
| Preloader wrapper | `preloader.img`, `preloader_emmc.img`, `preloader_ufs.img` | `7d2ca35c6536fbc3…` |
| Raw preloader | `preloader_raw.img`, `preloader_x663_h6915.bin` | `c4db3ff35cc511e7…` |

---

## 2. Source checksums

Every extraction stage recorded the hashes of its inputs before touching them.
The three source-hash files agree with the inventory.

| File | Rows | Scope |
|---|---:|---|
| `firmware_extracted/00_inventory/sha256_checksums.txt` | 36 | Whole package |
| `firmware_extracted/03_avb/source_hashes.txt` | 16 | AVB inputs and artifacts |
| `firmware_extracted/04_super/reports/source_hashes.txt` | — | `super` inputs and artifacts |
| `firmware_extracted/05_direct_partitions/source_hashes.txt` | 18 | Layout inputs |

Cross-check: `stock_firmware/boot.img` appears in the inventory as
`a4d6e3b7393304c7…` and in `03_avb/source_hashes.txt` as the same value. No
source file has two different recorded hashes.

**Class: VERIFIED.**

---

## 3. Boot header and ramdisk analysis

### 3.1 Finding at review start

`firmware_extracted/01_boot/` was **empty**. The document
`docs/BOOT_IMAGE_FORENSICS.md` §19 describes its contents.

Cause: the directory is a bind mount of `/tmp/opencode/01_boot` on ext4, and the
mount did not survive an environment restart. The ext4 tree was intact.

Action: the mount was re-established. This is a restoration, not a
re-extraction.

```bash
mkdir -p firmware_extracted/01_boot
mount --bind /tmp/opencode/01_boot firmware_extracted/01_boot
```

Re-verification through the workspace path:

| Check | Recorded | Re-measured | Result |
|---|---:|---:|---|
| Symlinks in ramdisk | 205 | 205 | OK |
| Regular files in ramdisk | 213 | 213 | OK |
| Directories in ramdisk | 42 | 42 | OK |
| `system/bin/recovery` mode | 0755 | `-rwxr-xr-x` | OK |
| `init.recovery.mt6768.rc` mode | 0750 | `-rwxr-x---` | OK |
| `kernel/kernel.gz` SHA-256 | `2a9dc963…` | `2a9dc963…` | OK |
| `kernel/Image` SHA-256 | `6828431b…` | `6828431b…` | OK |
| `dtb/dtb` SHA-256 | `6265c98f…` | `6265c98f…` | OK |
| `dtb/entry0.dtb` SHA-256 | `5dbaf472…` | `5dbaf472…` | OK |
| `metadata/ramdisk.cpio` SHA-256 | `30abfb92…` | `30abfb92…` | OK |

### 3.2 Header

| Field | Value |
|---|---|
| Magic | `ANDROID!` |
| Header version | 2 |
| Page size | 2,048 |
| Header size | 1,660 |
| Kernel | 10,855,427 B gzip → 25,264,128 B `ARMd` |
| Ramdisk | 16,201,880 B gzip → 33,738,240 B `newc` |
| DTB | 119,464 B, DTBO table |
| Original image size | 27,183,104 |
| File size | 33,554,432 |

### 3.3 Ramdisk entry accounting

The earlier report listed "459 entries, 42 dirs, 213 files, 205 symlinks",
which sums to 460. The apparent discrepancy is explained:

| Quantity | Value | Explanation |
|---|---:|---|
| `cpio -it` lines | 459 | No `./` root entry in the archive |
| Directories in the archive | 41 | `find` counts 42 because it includes the extraction root |
| Regular files | 213 | — |
| Symlinks | 205 | — |
| 41 + 213 + 205 | **459** | Reconciles exactly |

**Class: VERIFIED.** The earlier "42 dirs" figure was the on-disk count, not the
archive count; both are correct and are now stated separately.

---

## 4. DTBO and DTB extraction

| Artifact | Source | Size | SHA-256 | Class |
|---|---|---:|---|---|
| `boot.img` DTB section | `boot.img` @ 27,062,272 | 119,464 | `6265c98f…` | VERIFIED |
| `boot.img` entry 0 | DTBO table entry 0 | 119,400 | `5dbaf472…` | VERIFIED |
| `dtb/entry0.dts` | `dtc` decompile | 4,990 lines | — | VERIFIED |
| `lk.img` embedded FDT | `lk.img` @ 1,046,000 | 119,400 | `5dbaf472…` | VERIFIED |
| `dtbo.img` entry 0 | `dtbo.img` @ 64 | 45,644 | `3db7006f…` | VERIFIED |

Findings:

| Finding | Class |
|---|---|
| `boot.img` entry 0 and `lk.img` FDT are byte-identical | VERIFIED |
| `dtbo.img` entry 0 contains 57 fragments | VERIFIED |
| The overlay is demonstrably applied on this unit (accdet, clkbuf, touch) | VERIFIED |
| `dtbo.img` is signed with algorithm `NONE`; its integrity comes from the main `vbmeta` hash descriptor | VERIFIED |
| The base DTB `memory` node is a build default patched by LK | INFERRED |
| LK, not the DTBO, decides the panel name | INFERRED |
| `super.img` and `userdata.img` contain no valid DTB | VERIFIED |

`dtc` emitted warnings (8,669 B of `dtc.err`) but produced a complete
decompilation; the warnings are about missing `#address-cells` in overlay
fragments, not about corruption.

**Class: VERIFIED**, with two INFERRED sub-items recorded as such.

---

## 5. Partition mappings

Four independent sources were reconciled: the scatter (`.txt` and `.xml`), the
GPT (`sgdisk`), the kernel (`proc_partitions`), and the bootloader
(`fastboot_bootloader_vars`, `fastbootd_vars`), plus `lpdump` for `super`.

| Result | Count |
|---|---:|
| GPT partitions | 49 |
| Scatter entries | 52 |
| Pseudo-entries (not GPT) | 3 |
| Rows agreeing across all sources | 46 |
| Rows with a documented difference | 3 |

The three differences are recorded, not reconciled:

| Partition | Difference | Authoritative source |
|---|---|---|
| `userdata` | Scatter size 3 GiB vs GPT 49.739 GiB; start agrees | GPT, `proc_partitions`, fastboot, `df` |
| `otp` | Scatter start is a 32-bit sentinel | GPT |
| `flashinfo` | Scatter start is a 32-bit sentinel | GPT |

Additional recorded facts:

| Fact | Class |
|---|---|
| `proc_partitions` reports 1,024-byte blocks, not 512-byte sectors | VERIFIED |
| `bootloader1`/`bootloader2` are dangling symlinks; `lk1`/`lk2` do not exist | VERIFIED |
| `mtk_plpath_utils` exits with status 255 | VERIFIED |
| The stock `recovery.fstab` names partitions that do not exist under the live naming | VERIFIED |
| The preloader is exposed under four names with two different sizes | VERIFIED |

**Class: PASS**, with 5 contradictions carried forward into
`docs/EVIDENCE_LEDGER.md` §5.

---

## 6. Boot partition capacity

| Source | Value | Agrees |
|---|---:|:---:|
| GPT (`sgdisk`) | 33,554,432 | yes |
| Scatter `.txt` | 33,554,432 | yes |
| `proc_partitions` (32,768 KiB) | 33,554,432 | yes |
| `fastboot` `partition-size:boot_a: 0x2000000` | 33,554,432 | yes |
| `fastbootd` `partition-size:boot_a: 0x2000000` | 33,554,432 | yes |

| Quantity | Bytes |
|---|---:|
| Partition | 33,554,432 |
| Stock image | 33,554,432 |
| Stock original image size | 27,183,104 |
| **Headroom** | **6,371,328** |

The stock image is padded to the exact partition size so the AVB footer sits in
the last 64 bytes. A repacked image must be validated against 33,554,432 B.

**Class: VERIFIED.**

---

## 7. `vendor_boot` capacity and block mapping

| Field | Slot A | Slot B |
|---|---:|---:|
| GPT index | 29 | 42 |
| Start byte | 547,356,672 | 908,066,816 |
| End byte (excl.) | 614,465,536 | 975,175,680 |
| Size | 67,108,864 | 67,108,864 |
| Block device | `mmcblk0p29` | `mmcblk0p42` |
| `proc_partitions` (KiB) | 65,536 | 65,536 |
| fastboot size | `0x4000000` | `0x4000000` |
| `is-logical` | no | no |
| Scatter `is_download` | false | false |
| Scatter `is_upgradable` | false | false |
| Scatter operation | `INVISIBLE` | `INVISIBLE` |
| Packaged image | none | none |
| AVB descriptor | none | none |

Both slots are contiguous with the following `dtbo` partition. The kernel
enumerates both and reports 65,536 KiB each, so the block device is available in
recovery.

**Class: VERIFIED for geometry and enumeration. INFERRED for usability** —
the current contents are unknown and the LK `vendorbootimg_decap` branch is
unproven.

---

## 8. AVB and integrity constraints

| Check | Result | Class |
|---|---|---|
| `vbmeta` parses, signature valid under its own key | PASS | VERIFIED |
| Three chain descriptors resolve | PASS | VERIFIED |
| `boot` hash descriptor matches the image | PASS | VERIFIED |
| `dtbo` hash descriptor matches the image | PASS | VERIFIED |
| Four hashtree descriptors present | PASS | VERIFIED |
| Hashtree root digests recompute | PASS, 4 of 4 | VERIFIED |
| Live vbmeta digest matches the packaged set | PASS, 9,408 B | VERIFIED |
| No descriptor names `vendor_boot` | PASS | VERIFIED |
| FEC content verified | not verified | BLOCKED |
| Snapshot/merge state | not observable | BLOCKED |

Rollback indices: main `vbmeta` 0 at location 0, `vbmeta_system` at location 2,
`boot` at location 3, `vbmeta_vendor` at location 4. All rollback index values
are 0, so no rollback protection is currently engaged.

Recorded AVB inconsistencies:

| Item | Value | Class |
|---|---|---|
| `boot` AVB `security_patch` | `2019-06-06` while the header says `2023-09` and the rest of the package says `2023-09-05` | VERIFIED (contradiction C-07) |
| `dtbo` AVB algorithm | `NONE`, 0-byte authentication block | VERIFIED |
| `vendor_boot` coverage | none in any packaged or live vbmeta | VERIFIED |

**Class: PASS**, with the FEC sub-item BLOCKED because no `fec` tool is
installed.

---

## 9. `super` image metadata

| Check | Result | Class |
|---|---|---|
| Sparse header and chunk walk | 7,262 chunks, 0 errors | VERIFIED |
| Raw size vs GPT / fastboot / live | 7,755,374,592 B, all agree | VERIFIED |
| Metadata geometry | version 10.2, 976 B, max 65,536 B | VERIFIED |
| Metadata slots | 3 | VERIFIED |
| Header flags | `virtual_ab_device` | VERIFIED |
| Block-device table | first sector 2,048, alignment 1,048,576 | VERIFIED |
| All 6 metadata copies and checksums | PASS | VERIFIED |
| Partition table and extents | 8 entries, 4 populated | VERIFIED |
| Group accounting | `main_a` 96.80 % used, `main_b` 0 | VERIFIED |
| Live `lpdump` vs parsed metadata | identical | VERIFIED |

**Class: VERIFIED.**

---

## 10. Logical partition extraction

| Partition | Bytes | SHA-256 (first 16) | Byte-identical to extent | ext4 | Verity root |
|---|---:|---|---|:---:|:---:|
| `product_a` | 3,344,900,096 | `e493bdec7a66a43c` | yes | yes | yes |
| `system_a` | 1,081,946,112 | `2f04f3ac260a953a` | yes | yes | yes |
| `system_ext_a` | 2,097,233,920 | `eeb661157273d7da` | yes | yes | yes |
| `vendor_a` | 980,955,136 | `2729728fddc1c1a9` | yes | yes | yes |
| `product_b`, `system_b`, `system_ext_b`, `vendor_b` | 0 | — | declared 0, no extents | — | — |

All four extracted images are **ext4**, not EROFS. Each carries its own AVB tail:
832-byte vbmeta, dm-verity tree, FEC, and footer, and each filesystem size equals
the descriptor `image_size`.

| Sub-item | Result | Class |
|---|---|---|
| Extraction | 4 of 4 PASS | VERIFIED |
| Size vs declared | 4 of 4 PASS | VERIFIED |
| Bytes vs source extent | 4 of 4 PASS | VERIFIED |
| ext4 superblock clean | 4 of 4 PASS | VERIFIED |
| Verity root recompute | 4 of 4 PASS | VERIFIED |
| FEC | not verified | BLOCKED |

**Class: PASS.**

---

## 11. Vendor/ODM resource inventory

| Item | Count | Bytes | Class |
|---|---:|---:|---|
| Total entries in `vendor_a` | 2,507 | — | VERIFIED |
| `mcRegistry` payloads | 44 | 5,451,468 | VERIFIED |
| `vendor/firmware` files | 43 | 2,844,540 | VERIFIED |
| Staged recovery resource set | 101 | 10,421,052 | VERIFIED |
| Separate ODM partition | none | — | VERIFIED |

There is no ODM partition. ODM content lives under `vendor/odm/` inside the
`vendor` logical partition, which is why the ODM VINTF manifests
(`manifest_tsts.xml`, `manifest_dsds.xml`, `manifest_qsqs.xml`,
`manifest_ss.xml`) appear under the `vendor` tree.

Staged-set verification:

| Check | Result |
|---|---|
| Manifest rows | 101 |
| Regular files | 97 |
| Symlinks | 4 |
| Payload bytes | 10,421,052 |
| Files compared byte-for-byte | 97 |
| Problems | **0** |

**Class: VERIFIED.**

---

## 12. Library dependencies

| Metric | Value | Class |
|---|---:|---|
| Graph nodes | 101 | VERIFIED |
| Graph edges | 471 | VERIFIED |
| Internal edges | 54 | VERIFIED |
| TWRP-provided edges | 417 | INFERRED |
| Unresolved edges | 0 | VERIFIED |
| ELF objects examined | 53 | VERIFIED |

Rejected closure: `display_full` (54 entries, 9,465,081 B) depends on
`libandroidicu.so`, which lives in the i18n APEX and is absent from every stock
partition image.

Kernel modules:

| Metric | Value | Class |
|---|---:|---|
| Modules shipped | 19 | VERIFIED |
| Vermagic matches the kernel | 19 of 19 | VERIFIED |
| Modules required by recovery | 0 | INFERRED |
| `f2fs_compress` name mismatch | rc says `f2fs_compress.ko`, file is `f2fs_compress_ko.ko` | VERIFIED (C-12) |

**Class: PASS.** The 417 TWRP-provided edges remain the largest open item; they
must be re-audited against the first built TWRP ramdisk.

---

## 13. MediaTek platform dependencies

| Image | Format | Identifiers | Recovery relevance | Class |
|---|---|---|---|---|
| `preloader*.img` | `EMMC_BOOT` wrapper | raw `MMM` at 0x800 | none | VERIFIED |
| `preloader_raw.img` | `MMM` sections | 5 sections, code at 0xEC | none | VERIFIED |
| `lk.img` | MTK container | `x663_h6915-574f43afd-20230914112109` | none | VERIFIED |
| `gz.img` | MTK container | `gz`, `unmap2` | none | BLOCKED (encrypted) |
| `md1img.img` | MTK container | 15 sub-images, `MOLY.LR12A.R3.MP.V214.4.P21` | none | VERIFIED |
| `scp.img` | MTK container | tinysys CM4, loader 1,080 B | none | VERIFIED |
| `sspm.img` | MTK container | `alps-mp-s0.mp1.rc-V10.17.1_k68v1.64` | none | VERIFIED |
| `spmfw.img` | MTK container | `2MPS`, `pcm_allinone_lp4_term_3200.bin` v1.11 | none | VERIFIED |
| `tee.img` | MTK container | `atf` + `tee`, header closure exact | none | VERIFIED |
| `tranfs.img` | Android sparse | ext4, label `tranfs`, empty | none | VERIFIED |
| `logo.bin` | MTK container | 61 zlib images, 1080×2400×4 | none | VERIFIED |

Container facts:

| Fact | Value | Class |
|---|---|---|
| Container magic | `0x58881688` | VERIFIED |
| Header | 512 B: size, name[32], maddr, mode | VERIFIED |
| Secondary magic | `0x58891689` at +0x30 | VERIFIED |
| Payload offset | +0x200 | VERIFIED |
| Certificates | X.509 DER `cert1` 1,733 B + `cert2` 982 B, 16-byte aligned | VERIFIED |
| Certificate subject | `C=AU, ST=Some-State, O=Mediatek` | VERIFIED |
| Sub-image rows decoded | 67 | VERIFIED |

TEE header closure, as the strongest single proof that the container parse is
correct:

| Component | Header | Payload | Sum | Sub-image size |
|---|---:|---:|---:|---:|
| `atf` | 0x240 | 0x247C0 | 150,016 | 150,016 |
| `tee` | 0x240 | 0xB51C0 | 742,400 | 742,400 |

The `tee` maddr `0x02A00240` equals its internal load address `0x02A00000` plus
the 0x240 header, which independently confirms the header size.

**Class: PASS**, with `gz` BLOCKED.

---

## 14. Extraction toolchain completeness

### 14.1 Present and exercised

| Tool | Version | Used for |
|---|---|---|
| `python3` | system | all parsers |
| `sha256sum` | coreutils | every hash |
| `unpack_bootimg` | android 1:34.0.4 | boot header and components |
| `mkbootimg` (vendored) | android-12.1.0_r27 `b7c1a63d` | repack verification |
| `cpio` | 2.15 | ramdisk archive |
| `gzip`, `lz4`, `zstd`, `xz` | — | decompression |
| `simg2img`, `img2simg` | android 1:34.0.4 | sparse conversion |
| `lpunpack`, `lpdump` | built from pinned AOSP | logical partitions |
| `debugfs`, `dumpe2fs`, `e2fsck`, `resize2fs`, `mkfs.ext4` | e2fsprogs | ext4 |
| `mkfs.erofs`, `dump.erofs`, `fsck.erofs` | 1.7.1 | EROFS capability |
| `dtc`, `fdtdump`, `fdtget` | 1.7.0 | device trees |
| `avbtool` (vendored) | 1.2.0 | AVB |
| `7z`, `unzip` | — | archives |
| `readelf`, `strings`, `od`, `file` | binutils | ELF and magic |

### 14.2 Known defect

`mkbootimg 1:34.0.4-1build3` fails on every invocation with
`ModuleNotFoundError: No module named 'gki'`. The packaged binary is abandoned;
the pinned AOSP `tools/aosp/mkbootimg/mkbootimg.py` is used instead and repacks
a header v2 image with identical fields.

### 14.3 Not present

| Tool | Consequence | Workaround |
|---|---|---|
| `fec` | dm-verity FEC unverified | none; BLOCKED |
| `pyelftools` | ELF parsed with `readelf` text | `readelf -d` |
| `modinfo`, `depmod` | modules parsed from `.modinfo` bytes | custom parser |
| `getfattr`, `setfattr` | xattrs read through `debugfs ea_get`; cannot be set | recorded in CSV |
| `patchelf` | not needed | — |
| `binwalk` | not needed; headers parsed manually | custom parser |
| `bsdtar`, `unsquashfs` | no such payload in this package | NOT APPLICABLE |
| `rsync` | not needed | `cp` |
| `xxd` | not needed | `od` |
| `erofsfuse` | no EROFS image in this package | NOT APPLICABLE |

### 14.4 Environment limits

| Limit | Effect | Status |
|---|---|---|
| No `/dev/loop*` in the container, `losetup` denied | Cannot loop-mount a partition image here | BLOCKED (container only) |
| Device kernel has `CONFIG_BLK_DEV_LOOP=y` with 16 minors and 31 live loop devices | Loop works **on the device** | VERIFIED |
| `chown` is a silent no-op | Ownership must be applied at image build time | BLOCKED |
| `security.selinux` cannot be set | Labels must be applied at image build time | BLOCKED |
| Workspace FUSE mount rejects `symlink()` | The 205-symlink ramdisk tree lives on ext4 and is bind-mounted | VERIFIED (workaround) |
| Memory 3.67 GiB usable, swap 6 GiB | `super` must be streamed, never loaded whole | VERIFIED (constraint) |
| Free space 46 GiB at review time | Enough for the 7.22 GiB raw `super` plus 6.99 GiB of logical partitions | VERIFIED |

**Class: PASS**, with one defect (packaged `mkbootimg`) and four tool gaps that
are either worked around or not applicable.

---

## 15. Overall extraction verdict

| Dimension | Verdict |
|---|---|
| Source integrity | PASS |
| Boot analysis | PASS |
| Device-tree analysis | PASS |
| Partition mapping | PASS with 3 documented differences |
| AVB analysis | PASS with FEC BLOCKED |
| `super` and logical partitions | PASS |
| Resource inventory | PASS |
| Library closure | PASS with 417 inferred edges |
| Platform firmware | PASS with `gz` BLOCKED |
| Toolchain | PASS with 1 defect and 4 gaps |
| Hardware verification | BLOCKED — no device test authorised |

Nothing in the extraction record needed to be redone except the `01_boot` bind
mount, which was restored and re-verified. No stock file changed.
