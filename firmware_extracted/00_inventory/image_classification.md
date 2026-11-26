# Stock Firmware Image Classification

Read-only inventory of `stock_firmware/` for the Infinix Note 11 X663
(MT6768, `x663_h6915`).

```text
Root:        stock_firmware/
Files:       36
Total bytes: 7,649,306,972  (7.124 GiB)
Unknown:     0
Extraction:  none performed
```

Every format below was decided from file content, not from the file name or
extension. The machine-readable records are:

```text
firmware_manifest.csv      one row per file, all recorded fields
firmware_manifest.json     same records plus parsed structure details
sha256_checksums.txt       sha256sum -c compatible
```

## 1. Method

```text
1. Enumerate every regular file under stock_firmware/ recursively.
2. Read size and stream SHA-256 for each file.
3. Probe signatures: sparse, boot, DTBO, AVB, LP geometry, ext4, EROFS,
   MTK container, preloader wrappers, CATD, ELF, gzip/xz/lz4/zstd, GPT.
4. Reconstruct only the first bytes of each sparse image in memory to
   identify its payload filesystem. No image was written out.
5. Parse MT6768_Android_scatter.txt for partition associations.
6. Parse boot header v2, DTBO headers, AVB footers, and super metadata.
```

Tools used: `python3`, `file(1)`, vendored `unpack_bootimg`, vendored
`avbtool` 1.2.0, and the built `lpdump`. No source file was opened for
writing.

### 1.1 Scope: Which Directories Are Firmware

The workspace was re-scanned for firmware locations before enumerating:

```text
stock_firmware/       36 files, 7,649,306,972 B   firmware - in scope
x663_stock_dump/     364 files, 20,947,389 B      device evidence - not firmware
other directories    0 files with .img/.bin/.mbn/.elf outside stock_firmware/
```

`x663_stock_dump/` was checked with `file(1)` on every file: all 364 are text
(ASCII, XML, SELinux policy, empty). It contains no image payload, so it is
evidence for the device tree, not a second firmware set. No other directory in
the workspace holds a firmware image. Therefore `stock_firmware/` is the
complete firmware input, and this manifest covers every file in it.

## 2. Storage and Memory Check

Measured before any future extraction:

```text
Filesystem free:  72,426,766,336 bytes  (67.45 GiB)
MemAvailable:     3.89 GiB at check time (varies, has been ~1.4 GiB)
```

Worst-case extraction budget for the recovery-relevant payload:

```text
super.img raw output              7,755,374,592 B   7.22 GiB
product_a + system_a +
system_ext_a + vendor_a           7,505,035,264 B   6.99 GiB
-------------------------------------------------------------
total                            15,260,409,856 B  14.21 GiB
```

`userdata` (3.00 GiB raw) and `tranfs` (0.30 GiB raw) are excluded from the
budget: `userdata` must never be extracted, and `tranfs` is not needed.

Status: PASS. 14.21 GiB fits in 67.45 GiB with room for build outputs.
Streaming is still required because available memory is far below the image
sizes.

## 3. Summary by Category

| Category | Files | Bytes |
|---|---:|---:|
| Android boot image | 1 | 33,554,432 |
| Sparse image | 3 | 7,531,532,060 |
| AVB image (standalone) | 3 | 12,288 |
| Raw image (DTBO table) | 1 | 8,388,608 |
| Dynamic partition image (raw metadata) | 1 | 4,976 |
| Proprietary MediaTek binary | 15 | 75,226,028 |
| Text metadata | 12 | 588,580 |
| Unknown | 0 | 0 |

Requested classes, including overlaps:

| Class | Count | Notes |
|---|---:|---|
| Raw images | 21 | boot, dtbo, 3 vbmeta, super_empty, 8 MTK containers, 5 preloaders, 2 CATD databases |
| Sparse images | 3 | `super.img`, `tranfs.img`, `userdata.img` |
| Android boot images | 1 | `boot.img`, header v2, with AVB footer |
| AVB images | 5 | 3 standalone vbmeta + AVB footers inside `boot.img` and `dtbo.img` |
| EXT4 filesystems | 1 | payload of `tranfs.img` only |
| EROFS filesystems | 0 | none at this level |
| Dynamic partition images | 2 | `super.img` (sparse) and `super_empty.img` (raw metadata) |
| Proprietary MediaTek binaries | 15 | containers, preloaders, CATD databases |
| Unknown formats | 0 | every file matched a known signature or is text |

## 4. Complete File Table

SHA-256 is truncated to 16 hex characters here; full values are in
`sha256_checksums.txt`.

| File | Bytes | Category | Partition | SHA-256 (first 16) |
|---|---:|---|---|---|
| `APDB_MT6768_S01__W2217` | 216,413 | Proprietary MediaTek binary | — | `5f374cacad0d7209` |
| `APDB_MT6768_S01__W2217_ENUM` | 21,235 | Text metadata | — | `77ecb7ccb6c69afe` |
| `Checksum.ini` | 389 | Text metadata | — | `6f1510ea0f2fa43c` |
| `MDDB_InfoCustomAppSrcP_MT6768_S00_MOLY_LR12A_R3_MP_V214_4_P21_1_ulwtg_n.EDB` | 14,857,247 | Proprietary MediaTek binary | — | `35df026ed316bbcb` |
| `MT6768_Android_scatter.txt` | 20,828 | Text metadata | — | `6437a119bae7c935` |
| `MT6768_Android_scatter.xml` | 35,020 | Text metadata | — | `7f9f607d0b1c5d7d` |
| `boot.img` | 33,554,432 | Android boot image | `boot_a` | `a4d6e3b7393304c7` |
| `dtbo.img` | 8,388,608 | Raw image (DTBO table) | `dtbo_a` | `e43cf1596a94446d` |
| `efuse_MT6768.xml` | 2,458 | Text metadata | — | `32c6bba1a302b86b` |
| `gz.img` | 2,823,728 | Proprietary MediaTek binary | `gz_a` | `b52c21731144f7ff` |
| `installed-files-ramdisk.txt` | 81 | Text metadata | — | `6037a2b48f894e48` |
| `installed-files-vendor.txt` | 131,490 | Text metadata | — | `9fa47ef4652e4c3c` |
| `lk.img` | 1,169,168 | Proprietary MediaTek binary | `lk_a` | `847d9a60d6925300` |
| `logo.bin` | 1,340,576 | Proprietary MediaTek binary | `logo_a` | `55624c668b936af1` |
| `md1img.img` | 51,047,392 | Proprietary MediaTek binary | `md1img_a` | `1a88f488c8df3ae7` |
| `preloader.img` | 331,200 | Proprietary MediaTek binary | — | `7d2ca35c6536fbc3` |
| `preloader_emmc.img` | 331,200 | Proprietary MediaTek binary | — | `7d2ca35c6536fbc3` |
| `preloader_raw.img` | 329,152 | Proprietary MediaTek binary | — | `c4db3ff35cc511e7` |
| `preloader_ufs.img` | 331,200 | Proprietary MediaTek binary | — | `7d2ca35c6536fbc3` |
| `preloader_x663_h6915.bin` | 329,152 | Proprietary MediaTek binary | `preloader` | `c4db3ff35cc511e7` |
| `product.map` | 37,955 | Text metadata | — | `01e97c1232d5bd58` |
| `scp.img` | 664,080 | Proprietary MediaTek binary | `scp_a` | `a5fa682ca75ff567` |
| `spmfw.img` | 49,360 | Proprietary MediaTek binary | `spmfw_a` | `8908c34cd6a206b0` |
| `sspm.img` | 505,200 | Proprietary MediaTek binary | `sspm_a` | `6d26588ed7f63ab1` |
| `super.img` | 7,416,581,384 | Sparse image | `super` | `aa8386dd6b17891a` |
| `super_empty.img` | 4,976 | Dynamic partition image (raw metadata) | — | `452c2f725fccc8d0` |
| `system.map` | 162,058 | Text metadata | — | `9fbb2911878ac533` |
| `system_ext.map` | 36,074 | Text metadata | — | `2d4c40c44fe1aebe` |
| `tee.img` | 900,960 | Proprietary MediaTek binary | `tee_a` | `2be3d83344fcd4c5` |
| `tool_custom.ini` | 78 | Text metadata | — | `6a6bff8600f955e2` |
| `tranfs.img` | 61,588 | Sparse image | `tranfs` | `a08aff9987ba8949` |
| `userdata.img` | 114,889,088 | Sparse image | `userdata` | `156188ae6113d4eb` |
| `vbmeta.img` | 4,096 | AVB image | `vbmeta_a` | `0fd3b5a07cd7ac9d` |
| `vbmeta_system.img` | 4,096 | AVB image | `vbmeta_system_a` | `dc6eb810bdec2a21` |
| `vbmeta_vendor.img` | 4,096 | AVB image | `vbmeta_vendor_a` | `acd65fbed99ff030` |
| `vendor.map` | 140,914 | Text metadata | — | `4e767ad0a80d042d` |

## 5. Android Boot Image — `boot.img`

```text
Magic:            ANDROID!
Header version:   2
Header size:      1660
Page size:        2048
Product name:     CY-X663-H6915
Command line:     bootopt=64S3,32N2,64N2 buildvariant=user
OS version:       12.0.0
OS patch level:   2023-09
Kernel:           10,855,427 B at 0x40080000
Ramdisk:          16,201,880 B at 0x47c80000, gzip (1f 8b)
Second stage:     0
DTB section:      119,464 B at 0x4bc80000
File size:        33,554,432 B = partition size 0x2000000
```

The DTB section is itself a DTBO table, not a bare FDT:

```text
magic d7b7ab1e, total 119,464, header 32, entry 32,
1 entry, FDT magic d00dfeed, FDT size 119,400
```

Section offsets, verified by signature at each offset. Each section starts on a
2,048-byte boundary; the end shown is the aligned start of the next section, so
a span includes that section's own alignment padding.

```text
header   0          .. 2,048
kernel   2,048      .. 10,858,496
ramdisk  10,858,496 .. 27,062,272
dtb      27,062,272 .. 27,183,104
padding  27,183,104 .. 33,554,432  (6,371,328 B)
```

The image ends with an AVB footer (`AVBf`, v1.0) at 33,554,368:

```text
original_image_size  27,183,104
vbmeta_offset        27,185,152
vbmeta_size          1,600
```

The embedded vbmeta is `AVB0`, `SHA256_RSA2048`, flags 0, key SHA-1
`9d808b0995768d0677fccb1efcddb7cf9e153d99` — the same key that
`vbmeta.img` lists as the `boot` chain partition. Its hash descriptor covers
27,183,104 bytes and the digest verifies against the file:

```text
sha256(salt || boot.img[0:27183104]) = efdc34d554d5ee81...  MATCH
```

Status: VERIFIED. `boot.img` is exactly the image the stock AVB chain signed.

## 6. Sparse Images

All three use Android sparse v1.0, 4096-byte blocks, 12-byte chunk headers.

| File | File bytes | Blocks | Raw bytes | Payload |
|---|---:|---:|---:|---|
| `super.img` | 7,416,581,384 | 1,893,402 | 7,755,374,592 | LP metadata |
| `tranfs.img` | 61,588 | 78,822 | 322,854,912 | ext4 (`0xEF53` at 0x438) |
| `userdata.img` | 114,889,088 | 786,432 | 3,221,225,472 | F2FS (`0xF2F52010` at 1024) |

Each raw size equals the scatter partition size exactly:

```text
super     0x1ce41a000 = 7,755,374,592
tranfs    0x133e6000  =   322,854,912
userdata  0xc0000000  = 3,221,225,472
```

So each sparse file is a complete partition dump, not a partial image.

### 6.1 Finding: `userdata.img` is F2FS, not ext4

The scatter file labels the `userdata` partition as `EXT4_IMG`, but the image
payload signature at offset 1024 is F2FS (`0xF2F52010`). This is a concrete
example of why the scatter `type` field is not trusted for format decisions.

Consequence: `userdata` must never be extracted, and any future tooling must
not assume ext4 for it. This inventory reads only the superblock signature,
not the contents.

Status: VERIFIED from the sparse payload signature.

### 6.2 `super.img` metadata

Reconstructing the first 1 MiB of the sparse image (in memory, then a
temporary 1 MiB probe) and running `lpdump` produced metadata identical to
the on-device capture `x663_stock_dump/lpdump_super.txt`:

```text
Metadata version 10.2, 3 slots, header flags virtual_ab_device
product_a      extents 0 .. 6533007   at sector 2048
system_a       extents 0 .. 2113175   at sector 6535168
system_ext_a   extents 0 .. 4096159   at sector 8648704
vendor_a       extents 0 .. 1915927   at sector 12746752
```

Logical partition sizes (sectors x 512):

```text
product_a      3,344,900,096 B
system_a       1,081,946,112 B
system_ext_a   2,097,233,920 B
vendor_a         980,955,136 B
total          7,505,035,264 B
```

Status: VERIFIED. The metadata in the shipped `super.img` matches the live
device, so the image is a faithful dump of the `super` partition.

## 7. AVB Images

### 7.1 Standalone vbmeta

All three are 4,096 bytes, `AVB0`, `SHA256_RSA2048`, flags 0 (verification
enabled).

| File | Key SHA-1 | Contents |
|---|---|---|
| `vbmeta.img` | `cdbb7717...` | chains: `vbmeta_system` (loc 2), `vbmeta_vendor` (loc 4), `boot` (loc 3); hash: `dtbo`; hashtree: `system_ext` |
| `vbmeta_system.img` | `fa41159a...` | hashtrees: `product`, `system` |
| `vbmeta_vendor.img` | `9577bc6c...` | hashtree: `vendor` |

Descriptors, as read by `avbtool 1.2.0`:

```text
vbmeta.img
  hash     dtbo        image 49,472 B, salt e0fe61ff...
  hashtree system_ext  image 2,064,056,320 B, dm-verity v1, FEC
vbmeta_system.img
  hashtree product     image 3,292,041,216 B
  hashtree system      image 1,064,783,872 B
vbmeta_vendor.img
  hashtree vendor      image 965,390,336 B
```

All hashtree descriptors are dm-verity v1, 4096-byte data and hash blocks,
SHA-256, FEC enabled.

### 7.2 Embedded vbmeta in boot and dtbo

| Image | Footer original size | vbmeta offset | vbmeta size | Algorithm | Key |
|---|---:|---:|---:|---|---|
| `boot.img` | 27,183,104 | 27,185,152 | 1,600 | SHA256_RSA2048 | `9d808b09...` |
| `dtbo.img` | 49,472 | 53,248 | 640 | NONE | — |

`dtbo`'s own vbmeta is unsigned (algorithm NONE), but `vbmeta.img` carries a
hash descriptor for `dtbo` with the same digest, so the chain still covers
it.

Both hash descriptors verify against the shipped files:

```text
sha256(salt || boot.img[0:27183104]) = efdc34d554d5ee81...  MATCH
sha256(salt || dtbo.img[0:49472])    = b69206ecc97ad3b0...  MATCH
```

Status: VERIFIED. AVB is enforced on all three chains, and the boot and dtbo
payloads are exactly what the stock signatures cover.

## 8. DTBO — `dtbo.img`

```text
Magic:        d7b7ab1e (big-endian DTBO header)
Total size:   45,708 B
Header:       32 B, entry 32 B, 1 entry at offset 32
Page size:    2,048
Version:      0
Entry 0:      FDT, 45,644 B at offset 64, magic d00dfeed
File size:    8,388,608 B = partition size 0x800000
```

The AVB footer's `original_image_size` is 49,472, so the signed region
extends 3,764 bytes past the DTBO table into padding. The digest match in
section 7.2 confirms this is intentional, not a mismatch.

The FDT inside `dtbo.img` is different from the DTBO table embedded in
`boot.img`; they are separate overlays.

## 9. Dynamic Partition Metadata — `super_empty.img`

```text
Size:             4,976 B (raw, not sparse)
Magic:            0x616c4467 at offset 0
Metadata version: 10.2
Metadata max:     65,536 B
Slots:            3
Header flags:     virtual_ab_device
Groups:           default, main_a, main_b
Partitions:       product_a/b, system_a/b, system_ext_a/b, vendor_a/b
Block device:     super, first sector 2048, size 7,755,374,592 B
```

This is the authoritative partition layout for the device, and its block
device size matches both the sparse raw size and the scatter partition size.
It contains no payload.

Status: VERIFIED with `lpdump`.

## 10. Proprietary MediaTek Binaries

### 10.1 MTK firmware containers (magic `0x58881688`)

The first 12 bytes after the magic carry a section name:

| File | Section name | Declared size | File size | Partition |
|---|---|---:|---:|---|
| `gz.img` | `gz` | 2,672,112 | 2,823,728 | `gz_a` |
| `lk.img` | `lk` | 1,041,216 | 1,169,168 | `lk_a` |
| `logo.bin` | `logo` | 1,336,300 | 1,340,576 | `logo_a` |
| `md1img.img` | `md1rom` | 19,524,516 | 51,047,392 | `md1img_a` |
| `scp.img` | `tinysys-load` | 1,080 | 664,080 | `scp_a` |
| `spmfw.img` | `spmfw` | 45,079 | 49,360 | `spmfw_a` |
| `sspm.img` | `tinysys-sspm` | 500,918 | 505,200 | `sspm_a` |
| `tee.img` | `atf` | 150,016 | 900,960 | `tee_a` |

The declared size is the first section's size, not the file size; `md1img`
and `scp` clearly contain more than one section. No AOSP tool parses these,
and none is needed for recovery. `lk.img` begins with ARM branch
instructions at offset 0x200; it is not an ELF at offset 0.

### 10.2 Preloaders

```text
preloader.img           331,200 B  "EMMC_BOOT" wrapper
preloader_emmc.img      331,200 B  "EMMC_BOOT" wrapper, identical to preloader.img
preloader_ufs.img       331,200 B  "EMMC_BOOT" wrapper, identical to preloader.img
preloader_raw.img       329,152 B  "MMM" + FILE_INFO raw preloader
preloader_x663_h6915.bin 329,152 B "MMM" + FILE_INFO raw preloader, identical to preloader_raw.img
```

Verified structure: each wrapped file is a 0x800-byte `EMMC_BOOT` header
followed by a payload that is byte-identical to `preloader_raw.img`
(331,200 - 329,152 = 2,048 = 0x800).

Finding: the "emmc" and "ufs" variants are the same file, and all three
wrapped copies hash identically. Do not treat `preloader_ufs.img` as a
UFS-specific binary without further evidence. The scatter file names
`preloader_x663_h6915.bin` for the `preloader` partition.

### 10.3 Calibration databases

```text
APDB_MT6768_S01__W2217      216,413 B  magic "CATD"
MDDB_...V214_4_P21_1_...EDB 14,857,247 B  magic "CATD"
```

These are modem/AP calibration databases. They are not flashed by recovery
and are not needed for TWRP.

## 11. Text Metadata

Twelve text files, 588,580 bytes total:

```text
MT6768_Android_scatter.txt / .xml   partition layout, sizes, file names
Checksum.ini, tool_custom.ini       flash-tool settings
efuse_MT6768.xml                    efuse layout
installed-files-ramdisk.txt         ramdisk file list
installed-files-vendor.txt          vendor file list
product.map, system.map,
system_ext.map, vendor.map          symbol maps
APDB_..._ENUM                       APDB enum listing
```

These are reference material for the device tree and for blob selection. They
are not firmware images.

## 12. Files Without a Scatter Association

Nineteen of the 36 files are not named by the scatter file. Twelve are text
metadata:

```text
APDB_MT6768_S01__W2217_ENUM
Checksum.ini
MT6768_Android_scatter.txt, MT6768_Android_scatter.xml
efuse_MT6768.xml
installed-files-ramdisk.txt, installed-files-vendor.txt
product.map, system.map, system_ext.map, vendor.map
tool_custom.ini
```

The other seven are binary or metadata images:

```text
APDB_MT6768_S01__W2217
MDDB_...EDB
preloader.img, preloader_emmc.img, preloader_ufs.img, preloader_raw.img
super_empty.img
```

`preloader_raw.img` is byte-identical to the scatter's
`preloader_x663_h6915.bin`, so it belongs to the `preloader` partition by
content. The other preloader copies contain the same payload inside a
0x800-byte wrapper. `super_empty.img` is a metadata-only reference for the
`super` partition. The two CATD databases are calibration data that the flash
tool consumes directly and are not partition images.

## 13. Duplicates

```text
preloader.img == preloader_emmc.img == preloader_ufs.img
    sha256 7d2ca35c6536fbc3...

preloader_raw.img == preloader_x663_h6915.bin
    sha256 c4db3ff35cc511e7...
```

No other duplicate hashes exist among the 36 files.

## 14. Extraction Requirements

| Artifact | Requirement | Tool status | Approval |
|---|---|---|---|
| `boot.img` | unpack header, kernel, gzip ramdisk, embedded DTBO | READY | not yet requested |
| `dtbo.img` | DTBO table parse, `dtc` per entry | READY | not yet requested |
| `vbmeta*.img` | `avbtool info_image` | READY | read-only, already done |
| `super.img` | `simg2img` to raw, then `lpdump`/`lpunpack` | READY | not yet requested |
| `super_empty.img` | `lpdump` directly | READY | read-only, already done |
| `tranfs.img` | `simg2img`, then ext4 tools | READY | not needed |
| `userdata.img` | **do not extract** | — | prohibited |
| MTK containers | MediaTek tooling only | BLOCKED by design | not needed |
| Preloaders | MediaTek tooling only | BLOCKED by design | never flash |
| Text metadata | none | READY | — |

## 15. Relevance to Recovery Development

Critical:

```text
boot.img      recovery is booted from boot.img; header v2 and AVB must be preserved
dtbo.img      device tree overlay selected by the bootloader
vbmeta*.img   AVB chain covers boot, dtbo, system_ext, product, system, vendor
super.img     source of vendor/system blobs for TWRP
```

Reference:

```text
super_empty.img   authoritative dynamic partition layout
scatter files     partition names, sizes, and slot layout
maps              symbol/file lists used when selecting blobs
```

Informational and never flashed by recovery:

```text
preloader*, lk, gz, md1img, scp, sspm, spmfw, tee, logo, APDB, MDDB
```

Prohibited:

```text
userdata.img   may contain personal data; inventory only
```

## 16. Explicit Non-Actions

```text
No stock file was modified.
No partition was extracted.
No userdata content was read beyond the filesystem signature.
No firmware was copied into the repository.
No partition was flashed, mounted, or booted.
```

The only temporary artifacts are a 1 MiB metadata probe of `super.img` and
two small embedded-vbmeta probes, all under `/tmp/opencode`, outside the
repository. They are analysis scratch, not inventory content.

## 17. Verification Status

```text
File enumeration and SHA-256        VERIFIED
Format identification               VERIFIED (signature-based, 0 unknown)
Partition association               VERIFIED (scatter) / INFERRED for
                                    preloader_raw by hash equality
boot header and sections            VERIFIED
boot and dtbo AVB digests           VERIFIED (digest recomputed and matched)
Standalone vbmeta descriptors       VERIFIED (avbtool 1.2.0)
super metadata vs device dump       VERIFIED (identical)
Sparse raw sizes vs partition sizes VERIFIED (exact)
userdata payload is F2FS            VERIFIED (signature), contradicts scatter type
MTK container internals             PARTIAL (header and section name only)
Storage budget                      VERIFIED (67.45 GiB free, 14.21 GiB needed)
```

No firmware image was unpacked and no source file was altered.
