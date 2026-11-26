# X663 Extraction Tool Matrix

Audit date: 2026-11-26
Revision: 3 — inventory cross-checked against `firmware_extracted/00_inventory/`
Companion documents: `docs/TOOLCHAIN_STATUS.md`,
`firmware_extracted/00_inventory/image_classification.md`

This matrix maps each X663 artifact to the operation required, the tool that
performs it, the current availability, and the fallback. No artifact was
unpacked during this audit; only headers and magic bytes were read.

Status vocabulary: PASS, FAIL, BLOCKED, UNVERIFIED.

## 1. Artifact Inventory and Format Evidence

Sizes are byte-exact from `stat`. Formats were identified with `file` and with
direct magic reads, not from filenames.

| Artifact | Bytes | Format evidence | Status |
|---|---|---|---|
| `boot.img` | 33,554,432 | `ANDROID!`, header v2, page 2048 | VERIFIED |
| `dtbo.img` | 8,388,608 | magic `d7 b7 ab 1e` at offset 0 | VERIFIED |
| `super.img` | 7,416,581,384 | Android sparse 1.0, 1,893,402 x 4096 blocks, 7,262 chunks | VERIFIED |
| `super_empty.img` | 4,976 | LP metadata only, not a sparse image | VERIFIED |
| `vbmeta.img` | 4,096 | `AVB0` magic, version 1.0 | VERIFIED |
| `vbmeta_system.img` | 4,096 | `AVB0` magic, version 1.0 | VERIFIED |
| `vbmeta_vendor.img` | 4,096 | `AVB0` magic, version 1.0 | VERIFIED |
| `tranfs.img` | 61,588 | Android sparse 1.0, 78,822 x 4096 blocks | VERIFIED |
| `userdata.img` | 114,889,088 | Android sparse 1.0, 786,432 x 4096 blocks | VERIFIED |
| `lk.img` | 1,169,168 | MTK container `0x58881688`, section `lk` | VERIFIED (header) |
| `md1img.img` | 51,047,392 | MTK container `0x58881688`, section `md1rom` | VERIFIED (header) |
| `tee.img` | 900,960 | MTK container `0x58881688`, section `atf` | VERIFIED (header) |
| `scp.img` | 664,080 | MTK container `0x58881688`, section `tinysys-load` | VERIFIED (header) |
| `sspm.img` | 505,200 | MTK container `0x58881688`, section `tinysys-sspm` | VERIFIED (header) |
| `spmfw.img` | 49,360 | MTK container `0x58881688`, section `spmfw` | VERIFIED (header) |
| `gz.img` | 2,823,728 | MTK container `0x58881688`, section `gz` | VERIFIED (header) |
| `logo.bin` | 1,340,576 | MTK container `0x58881688`, section `logo` | VERIFIED (header) |
| `preloader.img` | 331,200 | `EMMC_BOOT` wrapper, 0x800-byte header | VERIFIED (header) |

`APDB_MT6768_S01__W2217` (216,413 B) and `MDDB_...EDB` (14,857,247 B) carry
the `CATD` magic and are calibration databases, not partition images.

Three artifacts are sparse images, not raw images: `super.img`, `tranfs.img`,
and `userdata.img`. Each must pass through `simg2img` before any filesystem
tool can read it. The payload of `tranfs.img` is ext4; the payload of
`userdata.img` is F2FS, despite the scatter `type` field saying `EXT4_IMG`.

Status: VERIFIED for the listed magic bytes and sizes. The complete 36-file
record, with SHA-256 and per-file evidence, is
`firmware_extracted/00_inventory/`.

### `boot.img` Header, Read Only

```text
magic                      ANDROID!
header version             2
page size                  2,048
kernel size                10,855,427 bytes (10.35 MiB)
kernel load address        0x40080000
ramdisk size               16,201,880 bytes (15.45 MiB)
ramdisk load address       0x47c80000
second stage size          0
tags address               0x4BC80000
os version                 12.0.0
os patch level             2023-09
file size                  33,554,432 bytes (exactly 32 MiB)
```

Payload arithmetic:

```text
kernel + ramdisk          = 27,057,307 bytes (25.80 MiB)
plus one header page      = 27,059,355 bytes (25.81 MiB)
file size                 = 33,554,432 bytes (32.00 MiB)
padding to partition size =  6,495,077 bytes ( 6.19 MiB)
```

Consequence: the stock image is padded to the exact 32 MiB partition size. The
real payload is about 25.81 MiB, leaving roughly 6.19 MiB of headroom under the
verified limit. A repacked recovery image must be measured against 33,554,432
bytes, not against the stock file size, and must not be padded past the limit
to hide an oversized payload.

Status: VERIFIED by reading the first 64 header bytes; nothing was extracted.

## 2. Logical Partition Layout

From `x663_stock_dump/lpdump_super.txt`, metadata version 10.2, flags
`virtual_ab_device`, three metadata slots.

| Logical partition | Sectors | Bytes | GiB |
|---|---|---|---|
| `product_a` | 6,533,008 | 3,344,900,096 | 3.115 |
| `system_a` | 2,113,176 | 1,081,946,112 | 1.008 |
| `system_ext_a` | 4,096,160 | 2,097,233,920 | 1.953 |
| `vendor_a` | 1,915,928 | 980,955,136 | 0.914 |
| `product_b`, `system_b`, `system_ext_b`, `vendor_b` | 0 | 0 | 0 |
| **Total allocated** | | **7,505,035,264** | **6.990** |

The `_b` slots carry no extents. This is a virtual A/B device whose inactive
slot is empty in this firmware image.

Status: VERIFIED twice. The values were first read from the captured device
dump, then re-derived from the metadata inside `super.img` itself by
reconstructing its first 1 MiB and running `lpdump` on that probe. Both sources
agree exactly.

## 3. Tool Requirement Matrix

| Operation | Artifact | Required tool | Status | Fallback |
|---|---|---|---|---|
| Identify format by magic | all | `file` | **PASS** | `od` / `python3` |
| Sparse to raw | `super.img`, `tranfs.img`, `userdata.img` | `simg2img` | **PASS** | `python3` decoder |
| Raw to sparse | generated images | `img2simg` | **PASS** | `python3` encoder |
| Read boot header v2 | `boot.img` | `unpack_bootimg` | **PASS** | header parse in `python3` |
| Extract kernel and ramdisk | `boot.img` | `unpack_bootimg` | **PASS** | none needed |
| Repack boot image | `boot.img` | `mkbootimg` (vendored) | **PASS** | packaged binary unusable |
| Decompress ramdisk | `boot.img` | `gzip`, `lz4`, `xz` | **PASS** | `python3` `zlib`/`lzma` |
| Extract ramdisk archive | `boot.img` | `cpio` | **PASS** | none needed |
| Read LP metadata | raw super | `lpdump` (built) | **PASS** | captured `lpdump_super.txt` |
| Extract logical partitions | raw super | `lpunpack` (built) | **PASS** | none |
| Inspect ext4 | `system`, `vendor`, `product` | `debugfs`, `dumpe2fs` | **PASS** | none needed |
| Verify ext4 | any ext4 image | `e2fsck` | **PASS** | none needed |
| Inspect EROFS | any EROFS image | `dump.erofs`, `fsck.erofs` | **PASS** | none needed |
| Build EROFS image | resource image, if EROFS | `mkfs.erofs` | **PASS** | none needed |
| Decompile a DTB | `dtbo.img` | `dtc` | **PASS** | none needed |
| Parse DTBO table | `dtbo.img` | `mkdtboimg.py` (vendored) | **PASS** | `python3` table parse |
| Verify AVB metadata | `vbmeta*.img` | `avbtool` (vendored) | **PASS** | none needed |
| Extract zip payload | any archive | `unzip` | **PASS** | `python3` `zipfile` |
| Extract 7z payload | any archive | `7z` | **PASS** | none needed |
| LZ4 compression | ramdisk, images | `lz4` | **PASS** | none needed |
| Zstd compression | ramdisk, images | `zstd` | **PASS** | none needed |
| XZ compression | ramdisk, images | `xz` | **PASS** | `python3` `lzma` |
| Hash artifacts | all | `sha256sum` | **PASS** | `python3` `hashlib` |
| Inspect GPT | dump, device | `fdisk`, `parted` | **PASS** | `sgdisk` (display degraded) |
| Identify filesystem UUID/type | images | `blkid` | **PASS** | none needed |
| Inspect ELF dependencies | staged binaries | `readelf`, `objdump` | **PASS** | none needed |

## 4. Critical Path

Sparse conversion is unblocked:

```text
super.img (sparse)
  -> simg2img          PASS  -> raw super can be produced
  -> lpdump            PASS  -> metadata read from the raw image
  -> lpunpack          PASS  -> product_a, system_a, ... extractable
  -> e2fsck/debugfs    PASS  -> ready once a raw partition exists
```

Boot analysis is half unblocked:

```text
boot.img (header v2)
  -> unpack_bootimg    PASS  -> header, kernel, ramdisk, dtb readable
  -> cpio / gzip / lz4 PASS  -> ramdisk can be listed and extracted
  -> mkbootimg         PASS  -> repack works with the vendored AOSP tool
```

Status: no tool gap remains. Extraction is gated by approval, not tooling.

## 5. Known Tool Defect

`mkbootimg 1:34.0.4-1build3` fails on every invocation:

```text
ModuleNotFoundError: No module named 'gki'
```

The Ubuntu package installs only `/usr/bin/mkbootimg` and
`/usr/bin/unpack_bootimg`; the AOSP `gki` module imported at line 31 is
missing. Full analysis is in `docs/TOOLCHAIN_STATUS.md` section 4.1.

Resolution: the packaged binary is abandoned. A pinned AOSP toolchain is
vendored at `tools/aosp/mkbootimg/` (android-12.1.0_r27, commit `b7c1a63d`)
and repacks a header v2 image with identical header fields and byte-identical
components. See `docs/AOSP_TOOLS.md`.

## 6. Storage Budget for `super.img` Extraction

Measured free space after installation: 74,689,306,624 bytes (69.56 GiB).

| Stage | Bytes | GiB | Cumulative GiB |
|---|---|---|---|
| Source `super.img` (already present) | 7,416,581,384 | 6.909 | 6.909 |
| Raw super from `simg2img` | 7,755,374,592 | 7.223 | 14.132 |
| Extract 4 logical partitions | 7,505,035,264 | 6.990 | 21.122 |
| Filesystem-level extraction (estimate) | ~7,505,035,264 | ~6.990 | ~28.112 |
| Remaining headroom | | | ~41.4 |

Verdict: storage is sufficient. The worst case leaves roughly 41.4 GiB free,
and each stage can be deleted after the next is validated.

A later re-measurement during the inventory task recorded 72,426,766,336 bytes
(67.45 GiB) free, still well above the 14.21 GiB needed for the raw super plus
the four logical partitions. The figure moves with phone usage, so it is
re-measured before every extraction stage.

Constraints to respect:

- The workspace filesystem is shared with the phone's user data; free space
  can change without notice.
- The raw super image is not needed after `lpunpack` succeeds and should be
  removed first.
- Filesystem-level extraction should be done per partition, not all at once.
- Peak disk use must be measured before each stage, not assumed.

Status: PASS for capacity, with the shared-storage caveat recorded.

## 7. Memory Budget

```text
MemTotal:     7.37 GiB
MemAvailable: 1.36 GiB at audit time
Swap:         6.00 GiB total, 3.40 GiB free
```

Rules derived from this:

- Convert sparse to raw by streaming chunk by chunk; never read the whole file
  into memory. `simg2img` streams by design.
- Use `lpunpack` one partition at a time where the tool allows it.
- Avoid any tool that maps or buffers an entire 7 GiB image.
- Do not run extraction alongside a build or another large process.

Status: CONDITIONAL. The operations are feasible if they stream; a
memory-buffering implementation would fail.

## 8. Remaining Tool Gaps

None. The three former gaps are resolved:

| Tool | How it is provided |
|---|---|
| `lpunpack` | built by `scripts/build-aosp-lp-tools.sh` |
| `lpdump` | built by `scripts/build-aosp-lp-tools.sh` |
| `mkdtimg` | `tools/aosp/libufdt/mkdtboimg.py` (pure Python) |

`mkbootimg`, `unpack_bootimg`, `repack_bootimg`, and `avbtool` were vendored
under Group B at `tools/aosp/`.

Status: no remaining tool gap for Stage 02.

## 9. Explicitly Excluded

- `magiskboot`: no verified arm64 distribution channel is available in this
  environment. Not required while `unpack_bootimg` works and `mkbootimg` can be
  repaired from AOSP source.
- Any prebuilt binary from a mirror, forum post, or unofficial archive.
- A stub `gki` module to silence the `mkbootimg` import error. A stub would
  hide the missing dependency and change behaviour only when GKI signing
  options are used.
- A project-authored sparse or LP parser presented as equivalent to AOSP
  without a comparison test against a known image.

## 10. Summary

```text
Ext4 tooling            READY
Hashing                 READY
Compression             READY (gzip, xz, lz4, zstd)
Archive handling        READY (tar, cpio, 7z, unzip)
Sparse conversion       READY (simg2img, verified round trip)
Boot image unpack       READY (header v2, verified on a synthetic image)
Boot image repack       READY (vendored AOSP mkbootimg, verified round trip)
Device-tree tools       READY (dtc, fdtget)
EROFS tools             READY (mkfs, dump, fsck)
GPT and ELF tools       READY (fdisk, parted, readelf, objdump)
Dynamic partitions      READY (lpdump, lpunpack, synthetic round trip)
AVB tools               READY (vendored avbtool 1.2.0, reads stock vbmeta)
DTBO creation           READY (vendored mkdtboimg.py)
Disk capacity           READY (69.56 GiB free, ~28 GiB worst case)
Memory                  CONDITIONAL (1.36 GiB available, streaming required)
```

No firmware image was unpacked. Groups A-C are recorded in
`docs/TOOLCHAIN_STATUS.md`.
