# X663 Super Image and Logical Partition Analysis

**Device:** Infinix X663 (MT6768), project `x663_h6915`
**Task:** TASK 10 — inspect `super.img`, dump the logical partition metadata, extract the populated logical partitions, and verify the extraction.
**Companions:** `docs/PARTITION_LAYOUT_ANALYSIS.md` (TASK 08), `docs/AVB_BOOT_CHAIN_ANALYSIS.md` (TASK 09)
**Date:** 2026-11-28

`super.img` was not repacked or modified. No stock image was written. `userdata` was not extracted. The only large derived file was a temporary raw copy of `super.img`, deleted after verification.

---

## 0. Result summary

| Question | Result | Class |
|---|---|---|
| Is `super.img` sparse or raw? | Android sparse image v1.0 | VERIFIED |
| Sparse expansion size | 7,755,374,592 bytes | VERIFIED |
| Sparse structure | 7,262 chunks, 0 chunk errors | VERIFIED |
| Raw size equals GPT `super` partition | 7,755,374,592 bytes | VERIFIED |
| LP metadata version | 10.2 | VERIFIED |
| Metadata slot count | 3 | VERIFIED |
| Metadata copies | 6 (3 primary + 3 backup), all valid and identical | VERIFIED |
| Header flags | `virtual_ab_device` | VERIFIED |
| Logical partition groups | `default`, `main_a`, `main_b` | VERIFIED |
| Declared logical partitions | 8 (`_a` and `_b` for system, system_ext, product, vendor) | VERIFIED |
| Populated logical partitions | 4: `system_a`, `system_ext_a`, `product_a`, `vendor_a` | VERIFIED |
| Zero-size logical partitions | 4: `system_b`, `system_ext_b`, `product_b`, `vendor_b` | VERIFIED |
| `odm`, `odm_dlkm`, `vendor_dlkm`, `system_dlkm` | absent | VERIFIED |
| Extracted images byte-identical to source extents | 4 of 4 | VERIFIED |
| Filesystem type | ext4, clean, 4,096-byte blocks, no journal | VERIFIED |
| Filesystem size equals AVB hashtree `image_size` | 4 of 4 | VERIFIED |
| dm-verity root digest recomputed from extracted data | matches signed descriptor, 4 of 4 | VERIFIED |
| FEC data content verified | `fec` tool not installed | BLOCKED |
| Snapshot / merge state | not present in super metadata; `md_udc` not in package | BLOCKED |
| Physical mount/boot test | not performed | BLOCKED |

**Extraction verdict:** the four populated logical partitions were extracted successfully and verified at three independent levels: size against the LP metadata, byte identity against the source extents, and cryptographic identity of the filesystem data against the signed dm-verity root digests recorded in TASK 09.

---

## 1. Scope and method

In scope:

- Determine the on-disk format of `stock_firmware/super.img`.
- Dump the LP geometry, metadata header, every metadata copy, the partition table, extents, groups, and block device.
- Identify which logical partitions actually exist and which are zero-size.
- Extract the populated logical partitions to `firmware_extracted/04_super/logical_images/`.
- Verify each image against the metadata, the source extent, the ext4 superblock, and the AVB/dm-verity descriptors.

Not performed:

- No `super.img` repack.
- No modification of any stock image.
- No `userdata` extraction.
- No filesystem content extraction (no `debugfs` dump, no mount).
- No physical flash or boot test.

Tools:

| Tool | Source | Use |
|---|---|---|
| `lpdump` | AOSP `system/extras/partition_tools`, `android-12.1.0_r27` | metadata dump |
| `lpunpack` | same | logical partition extraction |
| `simg2img` | `android-sdk-libsparse-utils 1:34.0.4-1build3` | sparse to raw |
| `avbtool` 1.2.0 | `tools/aosp/avb/avbtool.py` | AVB footer, hashtree, dm-verity root |
| `parse_lp_metadata.py` | `firmware_extracted/04_super/reports/` | independent metadata parser (all 6 copies) |
| `blkid`, `dumpe2fs`, `file` | e2fsprogs 1.47.0 / util-linux | filesystem identification |

The host `lpdump` aborts when asked for metadata slot 2 or `--all`, because its `SlotSuffixForSlotNumber()` helper asserts `slot_number == 0 || slot_number == 1`. The metadata itself is valid for all three slots. `parse_lp_metadata.py` reads the metadata offsets directly from the geometry and does not use that helper, so slot 2 and the three backup copies were parsed independently.

---

## 2. Input format: sparse, not raw

### 2.1 Sparse header

`stock_firmware/super.img` starts with the Android sparse magic `0xED26FF3A`:

| Field | Value |
|---|---|
| Magic | `0xED26FF3A` |
| Major / minor version | 1 / 0 |
| File header size | 28 bytes |
| Chunk header size | 12 bytes |
| Block size | 4,096 bytes |
| Total output blocks | 1,893,402 |
| Total chunks | 7,262 |
| Image checksum | `0x00000000` (not set) |
| File size | 7,416,581,384 bytes |
| Expanded raw size | 7,755,374,592 bytes |
| File SHA-256 | `aa8386dd6b17891a37618d63a82884ba90dcc178dc1b08da7b44e08a6ccf0bb6` |

The file is not a raw super image. The first raw block is a zero FILL chunk, and the LP geometry magic `gDla` appears at raw offset 4,096, not at file offset 4,096.

### 2.2 Chunk map

Every chunk was walked and its declared size checked against its type and block count. Zero errors were found, and the sum of chunk blocks equals `total_blks`.

| Chunk type | Chunks | Blocks | Raw bytes |
|---|---:|---:|---:|
| `RAW` (`0xCAC1`) | 3,640 | 1,810,664 | 7,416,479,744 |
| `FILL` (`0xCAC2`) | 3,617 | 21,719 | 88,961,024 |
| `DONT_CARE` (`0xCAC3`) | 5 | 61,019 | 249,933,824 |
| `CRC32` (`0xCAC4`) | 0 | 0 | 0 |
| **Total** | **7,262** | **1,893,402** | **7,755,374,592** |

The five `DONT_CARE` ranges are exactly the unallocated regions of the super partition:

| Raw range | Size | Meaning |
|---|---:|---|
| 405,504 .. 1,048,575 | 643,072 | metadata/alignment padding before the first logical sector |
| 3,345,948,672 .. 3,346,006,015 | 57,344 | gap after `product_a` |
| 4,427,952,128 .. 4,428,136,447 | 184,320 | gap after `system_a` |
| 6,525,370,368 .. 6,526,337,023 | 966,656 | gap after `system_ext_a` |
| 7,507,292,160 .. 7,755,374,591 | 248,082,432 | free space after `vendor_a` |

Raw bytes in this table are `blocks × 4,096`. The `sparse_layout.txt` report also prints each chunk's container size (`total_sz`), which is smaller than the expanded size for `FILL` and `DONT_CARE` chunks.

No `DONT_CARE` range overlaps a populated partition extent. The `FILL` chunks that do fall inside partition extents are ordinary repeated-byte patterns (including `0x00000000`, `0xFFFFFFFF`, and small repeated words); the dm-verity root check in section 12.3 proves that the reconstruction is correct.

### 2.3 Why `simg2img` was necessary

`lpdump` and `lpunpack` use `pread()` on a raw LP image and do not decode the Android sparse container. Running `lpdump` directly on `super.img` fails with:

```text
reader.cpp:81 [liblp]Logical partition metadata has invalid geometry magic signature.
Failed to read metadata.
```

The sparse image was therefore expanded once to a temporary raw file:

```text
simg2img stock_firmware/super.img /tmp/opencode/super_work/super_raw.img
```

Result: 7,755,374,592 bytes, SHA-256 `62cb7f9d4f36c4c62d84cb6e2e5dc73ffcf2e97667e1a66370c56e544ebddba7`.

The raw file was used for metadata dump, extraction, and verification, then deleted. It is not part of the deliverable.

---

## 3. Super partition geometry and cross-checks

| Source | Value | Class |
|---|---|---|
| GPT partition 45, name `super` | sectors 1,933,312 .. 17,080,527 | VERIFIED |
| GPT size | 7,755,374,592 bytes | VERIFIED |
| GPT start byte on disk | 989,855,744 | VERIFIED |
| GPT end byte on disk | 8,745,230,336 | VERIFIED |
| Scatter `super` size | 7,755,374,592 bytes | VERIFIED |
| fastboot `partition-size:super` | `0x1CE41A000` = 7,755,374,592 bytes | VERIFIED |
| fastboot `has-slot:super` | `no` | VERIFIED |
| LP block device size | 7,755,374,592 bytes | VERIFIED |
| Sparse expansion size | 7,755,374,592 bytes | VERIFIED |
| Live `lpdump_super.txt` vs packaged slot 0 | identical after CRLF normalization | VERIFIED |

The packaged `super.img` describes the same super partition as the live device. The metadata dump from the packaged image and the live dump are byte-for-byte identical in content, so the packaged super metadata is the live super metadata.

The `super` partition has no slot suffix. A/B is implemented inside it as logical partitions with `_a`/`_b` names.

---

## 4. LP metadata

### 4.1 Geometry

The primary geometry is at offset 4,096 and the backup at offset 8,192. Both are identical and their SHA-256 checksums verify.

| Field | Value |
|---|---|
| Magic | `0x616C4467` (`gDla`) |
| Struct size | 52 bytes |
| Checksum | `12ff55f0aba7b506f25cb5da5dca09344234e8df1d9c93ae82a499d98019467e` (valid) |
| `metadata_max_size` | 65,536 bytes |
| `metadata_slot_count` | 3 |
| `logical_block_size` | 4,096 bytes |

### 4.2 Metadata header (slot 0)

| Field | Value |
|---|---|
| Magic | `0x414C5030` |
| Version | 10.2 |
| Header size | 256 bytes |
| Tables size | 720 bytes |
| Metadata size | 976 bytes |
| Header checksum | valid |
| Tables checksum | valid |
| Flags | `0x1` = `virtual_ab_device` |
| Partitions | 8 |
| Extents | 4 |
| Groups | 3 |
| Block devices | 1 |

### 4.3 Metadata copies

The geometry declares three slots, and liblp keeps a primary and a backup copy of each.

| Copy | Offset | Header checksum | Tables checksum | Content |
|---|---:|---|---|---|
| primary slot 0 | 12,288 | valid | valid | identical |
| primary slot 1 | 77,824 | valid | valid | identical |
| primary slot 2 | 143,360 | valid | valid | identical |
| backup slot 0 | 208,896 | valid | valid | identical |
| backup slot 1 | 274,432 | valid | valid | identical |
| backup slot 2 | 339,968 | valid | valid | identical |

All six copies carry the same partition table, extents, groups, and block device. There is no stale or divergent copy. The SHA-256 of the header plus tables is `fe4f13bd31e8395905468d2e5d3d9600971eb8fd6a77dc033e5d3ff1b76510af` for all six copies.

### 4.4 Metadata size accounting

| Item | Bytes |
|---|---:|
| Reserved prefix (`LP_PARTITION_RESERVED_BYTES`) | 4,096 |
| Primary and backup geometry | 8,192 |
| 6 metadata copies × 65,536 | 393,216 |
| **Metadata structures** | **405,504** |
| Padding to the first logical sector | 643,072 |
| **First logical sector offset** | **1,048,576** (sector 2,048) |

`lpdump -d` prints 1,048,576, because it reports the offset of the first logical sector, not the size of the metadata structures. The structures themselves occupy 405,504 bytes.

### 4.5 Three metadata slots

The geometry declares three metadata slots. Standard A/B devices normally declare two. The host `lpdump` cannot enumerate slot 2 because its slot-suffix helper only accepts 0 and 1, but the metadata copy at slot 2 is present, valid, and identical to slots 0 and 1. The partition names use only `_a` and `_b`, so slot 2 is not mapped to a partition suffix. The reason the vendor chose three slots is UNKNOWN; it does not affect extraction.

---

## 5. Partition table

The metadata declares eight partitions. Only the four `_a` partitions have extents.

| Name | Group | Attributes | Sectors | Bytes | Extent start (super sector) | Extent start (byte) |
|---|---|---|---:|---:|---:|---:|
| `product_a` | `main_a` | `readonly` | 6,533,008 | 3,344,900,096 | 2,048 | 1,048,576 |
| `product_b` | `main_b` | `readonly` | 0 | 0 | — | — |
| `system_a` | `main_a` | `readonly` | 2,113,176 | 1,081,946,112 | 6,535,168 | 3,346,006,016 |
| `system_b` | `main_b` | `readonly` | 0 | 0 | — | — |
| `system_ext_a` | `main_a` | `readonly` | 4,096,160 | 2,097,233,920 | 8,648,704 | 4,428,136,448 |
| `system_ext_b` | `main_b` | `readonly` | 0 | 0 | — | — |
| `vendor_a` | `main_a` | `readonly` | 1,915,928 | 980,955,136 | 12,746,752 | 6,526,337,024 |
| `vendor_b` | `main_b` | `readonly` | 0 | 0 | — | — |

Every partition has a single linear extent. There are no zero-target extents, no multiple extents, and no overlapping extents.

The `super_empty.img` shipped in the same package declares the same eight names, the same three groups, the same group maximum sizes, and the same block device, but zero extents. It is the empty metadata template, not a second data image.

---

## 6. Groups and available space

| Group | Maximum size | Used | Free | Utilization |
|---|---:|---:|---:|---:|
| `default` | 0 (unlimited) | 0 | unlimited | — |
| `main_a` | 7,753,277,440 | 7,505,035,264 | 248,242,176 | 96.7982% |
| `main_b` | 7,753,277,440 | 0 | 7,753,277,440 | 0% |

Notes:

- The group maximum is 1 MiB below the space after the first logical sector: `super` is 7,755,374,592 bytes, the first logical sector is at 1,048,576, and the group ceiling is 7,753,277,440.
- The group `free` value is a bookkeeping ceiling, not a contiguous free range. The physically contiguous free tail is 248,082,432 bytes (236.59 MiB), because 1,208,320 bytes are lost to alignment gaps between partitions.
- `main_b` is completely empty. No inactive-slot data is present in this image.

---

## 7. Physical extent layout and gaps

In super-relative sectors and bytes:

```text
sector 0                       reserved / geometry / metadata
sector 2,048      product_a    6,533,008 sectors  -> 3,344,900,096 bytes
sector 6,535,056  gap            112 sectors       ->     57,344 bytes
sector 6,535,168  system_a     2,113,176 sectors  -> 1,081,946,112 bytes
sector 8,648,344  gap            360 sectors       ->    184,320 bytes
sector 8,648,704  system_ext_a 4,096,160 sectors  -> 2,097,233,920 bytes
sector 12,744,864 gap          1,888 sectors       ->    966,656 bytes
sector 12,746,752 vendor_a     1,915,928 sectors  ->   980,955,136 bytes
sector 14,662,680 free       484,536 sectors       ->   248,082,432 bytes
sector 15,147,216 end of super
```

The gaps are 56 KiB, 180 KiB, and 944 KiB. They are not allocated to any partition and are encoded as `DONT_CARE` in the sparse image.

---

## 8. Partition attributes

All eight partitions carry `LP_PARTITION_ATTR_READONLY` (`0x1`). No partition carries `slot_suffixed` (`0x2`), `updated` (`0x4`), or `disabled` (`0x8`).

The block device `super` has no flags. The groups have no flags.

`readonly` is a metadata hint used by `fs_mgr` when creating device-mapper tables. It does not replace dm-verity: the partitions are also covered by the AVB hashtree descriptors in `vbmeta_system` and `vbmeta_vendor`.

---

## 9. Virtual A/B and snapshot information

| Evidence | Value | Class |
|---|---|---|
| LP header flag | `virtual_ab_device` (`0x1`) | VERIFIED |
| Inactive-slot partitions | `system_b`, `system_ext_b`, `product_b`, `vendor_b` present with zero extents | VERIFIED |
| Active slot | `_a` populated; device property `ro.boot.slot` = `a` | VERIFIED |
| `super` partition slot suffix | none (`has-slot:super: no`) | VERIFIED |
| Snapshot/COW state in LP metadata | none; LP metadata has no snapshot fields | VERIFIED |
| `metadata` partition (GPT 14) | 33,554,432 bytes (32 MiB), `INVISIBLE`, not in package | VERIFIED |
| `md_udc` partition (GPT 13) | 23,699,456 bytes (22.6 MiB), `INVISIBLE`, not in package | VERIFIED |
| Live `/metadata` mount | `/dev/block/by-name/md_udc` on `/metadata`, ext4 | VERIFIED |
| init `/metadata` directories | `/metadata/ota/snapshots`, `/metadata/apex/sessions`, `/metadata/vold`, `/metadata/bootstat` | VERIFIED |
| Current snapshot/merge state | no `md_udc` or `metadata` image in the package | BLOCKED |

The super metadata itself contains no snapshot, COW, or merge state. On Android 12 virtual A/B devices that state lives in the `/metadata` filesystem (here `md_udc`), not in the LP metadata. The package contains neither `md_udc` nor `metadata` contents, so the current snapshot state cannot be determined from the stock package.

The zero-size `_b` partitions mean there is no prepared inactive slot in this image. That is consistent with a factory image that has never taken an A/B OTA.

---

## 10. Logical partition existence check

| Candidate | Present? | Evidence |
|---|---|---|
| `system` | yes, as `system_a` | metadata partition entry with extent |
| `system_ext` | yes, as `system_ext_a` | metadata partition entry with extent |
| `product` | yes, as `product_a` | metadata partition entry with extent |
| `vendor` | yes, as `vendor_a` | metadata partition entry with extent |
| `odm` | **no** | not in the partition table, no `odm` ext4 image, no `odm` mount in fstab |
| `odm_dlkm` | **no** | not in the partition table |
| `vendor_dlkm` | **no** | not in the partition table |
| `system_dlkm` | **no** | not in the partition table |

The device places vendor modules inside the `vendor` partition rather than in a separate `vendor_dlkm`. The stock fstab mounts only `system`, `vendor`, `product`, and `system_ext` as logical partitions.

---

## 11. Extraction

### 11.1 Pre-flight checks

| Check | Result |
|---|---|
| Free space before extraction (`df -B1`) | 59,244,687,360 bytes |
| Space needed (temporary raw + four images) | 15,260,409,856 bytes |
| Free space after extraction | 43,285,577,728 bytes |
| Filesystem tools | `blkid`, `dumpe2fs`, `fsck.ext4`, `debugfs` present |
| `lpdump` options | `-s/--slot`, `-j/--json`, `-d/--dump-metadata-size`, `-a/--all` |
| `lpunpack` options | `-p/--partition`, `-S/--slot` |
| Existing extracted images | none in `firmware_extracted/04_super/logical_images/` |
| Existing artifacts | none overwritten; `firmware_extracted/03_avb/` left intact |

### 11.2 Commands

```bash
# 1. Expand sparse to raw (temporary)
simg2img stock_firmware/super.img /tmp/opencode/super_work/super_raw.img

# 2. Dump metadata
lpdump -s 0 <raw> > super_metadata/lpdump_slot0.txt
lpdump -s 1 <raw> > super_metadata/lpdump_slot1.txt
lpdump --json -s 0 <raw> > super_metadata/lpdump_slot0.json
lpdump -d <raw> > super_metadata/lpdump_metadata_size.txt
python3 reports/parse_lp_metadata.py <raw> > super_metadata/lp_metadata_all_slots.json
python3 reports/parse_lp_metadata.py <raw> --text > super_metadata/lp_metadata_all_slots.txt

# 3. Extract the four populated partitions
lpunpack \
  --partition=product_a \
  --partition=system_a \
  --partition=system_ext_a \
  --partition=vendor_a \
  <raw> firmware_extracted/04_super/logical_images

# 4. Verify
python3 reports/verify_extraction.py <raw> <metadata.json> <images> reports/extraction_verification.json
python3 reports/verify_verity.py
python3 reports/build_inventory.py
```

### 11.3 Results

| Partition | Declared size | Extracted size | Result | Time |
|---|---:|---:|---|---:|
| `system_a` | 1,081,946,112 | 1,081,946,112 | PASS | — |
| `system_ext_a` | 2,097,233,920 | 2,097,233,920 | PASS | — |
| `product_a` | 3,344,900,096 | 3,344,900,096 | PASS | — |
| `vendor_a` | 980,955,136 | 980,955,136 | PASS | — |
| `system_b`, `system_ext_b`, `product_b`, `vendor_b` | 0 | not extracted | SKIPPED (zero extents) | — |

`lpunpack` returned 0 in 41 seconds. The four `_b` partitions were not extracted because they have no extents and no content.

---

## 12. Verification

### 12.1 Byte identity against the source extents

Each extracted image was compared with the byte range it came from in the raw super image:

| Partition | Source extent (super sector) | Source SHA-256 | Image SHA-256 | Match |
|---|---|---|---|---|
| `system_a` | 6,535,168 (+2,113,176) | `2f04f3ac260a953a071cad60cdf523206b25519a16c0cf01795951c14f0d2088` | same | PASS |
| `system_ext_a` | 8,648,704 (+4,096,160) | `eeb661157273d7dac29c582eb1fc28660b9249cb7cc0b9b0c0d331b75591db0a` | same | PASS |
| `product_a` | 2,048 (+6,533,008) | `e493bdec7a66a43c2146d0cc3fe8ef3b8a18f6e9a12359cdfebff8b8d6c24adf` | same | PASS |
| `vendor_a` | 12,746,752 (+1,915,928) | `2729728fddc1c1a971b46bcc440005e0fff9aff4e79c38246cd7de91d914946e` | same | PASS |

### 12.2 ext4 superblocks

All four images contain a valid ext4 filesystem with magic `0xEF53`, 4,096-byte blocks, inode size 256, and state `clean`.

| Partition | Label | UUID | Blocks | FS size | Inodes | Free blocks |
|---|---|---|---:|---:|---:|---:|
| `system_a` | `/` | `96ac4016-d84d-59f2-a9f8-ff8f9bec404b` | 259,957 | 1,064,783,872 | 3,840 | 786 |
| `system_ext_a` | `system_ext` | `5a929421-6676-527e-8437-2392708fe883` | 503,920 | 2,064,056,320 | 768 | 1,508 |
| `product_a` | `product` | `86678baa-0a4d-56e8-b438-b655983eecf3` | 803,721 | 3,292,041,216 | 800 | 2,404 |
| `vendor_a` | `vendor` | `b85e9c38-73ca-5298-a0b3-9916ed8ab38b` | 235,691 | 965,390,336 | 2,560 | 714 |

Common features: `ext_attr dir_index filetype extent sparse_super large_file huge_file uninit_bg dir_nlink extra_isize`. There is no `has_journal` feature, which is normal for read-only Android system partitions. `file` therefore describes the data as "ext2" with extents; `blkid` and `dumpe2fs` identify it as ext4.

Every filesystem size equals the AVB hashtree `image_size` recorded in TASK 09 exactly:

| Partition | ext4 size | AVB `image_size` |
|---|---:|---:|
| `system` | 1,064,783,872 | 1,064,783,872 |
| `system_ext` | 2,064,056,320 | 2,064,056,320 |
| `product` | 3,292,041,216 | 3,292,041,216 |
| `vendor` | 965,390,336 | 965,390,336 |

### 12.3 dm-verity root digest

The vendored `avbtool` code was used to rebuild the Merkle tree from the filesystem data and compare it with the descriptor:

| Partition | Recomputed root | Root matches | Tree matches on disk | Matches signed descriptor |
|---|---|---|---|---|
| `system` | `ad4bea36d81a8438011247a4019c22dad3e96389ba6299a31d3df8ab9b3ffa7d` | PASS | PASS | PASS |
| `system_ext` | `9114d0ce022b07b4eec3aeab50216e4f96c990ec6868f0539f08453a82f6e101` | PASS | PASS | PASS |
| `product` | `2514045f980380e6913d48aa2ef22feea5b282be74c6e7aea8c296d6f3f71ff2` | PASS | PASS | PASS |
| `vendor` | `de54cdbc4bdcf50e84f942c5967135aa14153f07afd10a29c23ef3503e047173` | PASS | PASS | PASS |

This is the strongest check in the task. The recomputed root digest is a cryptographic digest of the extracted filesystem data under the descriptor salt. A match proves that the extracted data is exactly the data the signed vbmeta authenticates. The generated tree bytes also match the tree region on disk byte-for-byte.

### 12.4 AVB tail descriptors

Each extracted image ends with a dm-verity tree, FEC data, an unsigned embedded vbmeta, padding, and an AVB footer. `avbtool info_image` reports the same hashtree descriptor that TASK 09 found in `vbmeta_system` and `vbmeta_vendor`.

| Partition | Footer version | Original image size | VBMeta offset | VBMeta size | Embedded algorithm |
|---|---|---|---:|---:|---|
| `system_a` | 1.0 | 1,064,783,872 | 1,081,659,392 | 832 | `NONE` |
| `system_ext_a` | 1.0 | 2,064,056,320 | 2,096,762,880 | 832 | `NONE` |
| `product_a` | 1.0 | 3,292,041,216 | 3,344,203,776 | 832 | `NONE` |
| `vendor_a` | 1.0 | 965,390,336 | 980,692,992 | 832 | `NONE` |

The embedded vbmeta is unsigned. It is not a trust root; the authoritative descriptor is the signed one in the chained vbmeta. The embedded copy is useful because it makes each partition self-describing.

### 12.5 Cross-checks with TASK 09 and the live device

| Check | Result | Class |
|---|---|---|
| Embedded hashtree root vs TASK 09 signed descriptor | identical, 4 of 4 | VERIFIED |
| Embedded salt vs TASK 09 signed descriptor | identical, 4 of 4 | VERIFIED |
| Embedded tree/FEC offsets and sizes vs TASK 09 | identical, 4 of 4 | VERIFIED |
| Live `lpdump_super.txt` vs packaged metadata | identical after CRLF normalization | VERIFIED |
| Packaged super size vs GPT/fastboot/live | identical | VERIFIED |
| Live dm-verity tables from TASK 09 vs descriptors | identical | VERIFIED |

### 12.6 FEC

The FEC region is present and its offset and size match the descriptor for all four partitions. The FEC content was not verified because the AOSP `fec` tool is not installed. This is BLOCKED, not FAILED. FEC is error-correction data; it is not needed to prove the filesystem payload, which the dm-verity root already covers.

---

## 13. Per-partition image layout

All offsets are relative to the start of the extracted image. Every image is raw, not sparse.

### `system_a` — 1,081,946,112 bytes

| Region | Offset | Size |
|---|---:|---:|
| ext4 filesystem | 0 | 1,064,783,872 |
| dm-verity tree | 1,064,783,872 | 8,388,608 |
| FEC | 1,073,172,480 | 8,486,912 |
| unsigned vbmeta | 1,081,659,392 | 832 |
| padding | 1,081,660,224 | 285,824 |
| AVB footer | 1,081,946,048 | 64 |

### `system_ext_a` — 2,097,233,920 bytes

| Region | Offset | Size |
|---|---:|---:|
| ext4 filesystem | 0 | 2,064,056,320 |
| dm-verity tree | 2,064,056,320 | 16,257,024 |
| FEC | 2,080,313,344 | 16,449,536 |
| unsigned vbmeta | 2,096,762,880 | 832 |
| padding | 2,096,763,712 | 470,144 |
| AVB footer | 2,097,233,856 | 64 |

### `product_a` — 3,344,900,096 bytes

| Region | Offset | Size |
|---|---:|---:|
| ext4 filesystem | 0 | 3,292,041,216 |
| dm-verity tree | 3,292,041,216 | 25,931,776 |
| FEC | 3,317,972,992 | 26,230,784 |
| unsigned vbmeta | 3,344,203,776 | 832 |
| padding | 3,344,204,608 | 695,424 |
| AVB footer | 3,344,900,032 | 64 |

### `vendor_a` — 980,955,136 bytes

| Region | Offset | Size |
|---|---:|---:|
| ext4 filesystem | 0 | 965,390,336 |
| dm-verity tree | 965,390,336 | 7,610,368 |
| FEC | 973,000,704 | 7,692,288 |
| unsigned vbmeta | 980,692,992 | 832 |
| padding | 980,693,824 | 261,248 |
| AVB footer | 980,955,072 | 64 |

The ext4 filesystem starts at offset 0. A tool that mounts the whole image will see the filesystem limited by its own block count and ignore the tail; a tool that extracts files from the data area should use the first `image_size` bytes.

---

## 14. Classification

### VERIFIED

- `super.img` is an Android sparse image v1.0, not raw.
- The sparse structure is valid: 7,262 chunks, 0 errors, raw size 7,755,374,592 bytes.
- The raw size equals the GPT `super` partition, the scatter size, the fastboot size, and the live block device size.
- LP metadata version is 10.2; the header flag is `virtual_ab_device`.
- The geometry declares 3 metadata slots with 65,536-byte maximum size and 4,096-byte logical blocks.
- All 6 metadata copies are valid and identical.
- The partition table declares 8 partitions, all `readonly`, each with at most one linear extent.
- Only `system_a`, `system_ext_a`, `product_a`, and `vendor_a` are populated.
- `system_b`, `system_ext_b`, `product_b`, and `vendor_b` are zero-size.
- `odm`, `odm_dlkm`, `vendor_dlkm`, and `system_dlkm` do not exist.
- The four extracted images are byte-identical to their source extents.
- The four filesystems are clean ext4, 4,096-byte blocks, no journal.
- All four ext4 filesystems report mount count 0 and fixed creation, write, and check times of 2009-01-01 00:00:00 UTC.
- Each filesystem size equals the AVB hashtree `image_size` exactly.
- The recomputed dm-verity root and tree match the descriptors and the signed vbmeta descriptors.
- The packaged metadata matches the live metadata.

### INFERRED

- The zero-size `_b` partitions indicate an inactive slot with no prepared A/B payload.
- The three metadata slots are a vendor configuration; slot 2 is unused at runtime because only `_a`/`_b` suffixes exist.
- The fixed 2009-01-01 ext4 timestamps indicate the images were produced by the Android reproducible build system, which normalizes filesystem timestamps.

### UNKNOWN

- The reason the vendor declared three metadata slots instead of two.
- The exact factory flashing order that produced the empty `_b` slot.
- Whether the live `super` metadata will change after an OTA.

### BLOCKED

- FEC content verification: the AOSP `fec` tool is not installed.
- Snapshot/merge state: the package contains no `md_udc` or `metadata` image.
- Physical mount/boot test: not performed; extraction success is not boot verification.

---

## 15. Open items

1. Build the AOSP `fec` tool and verify the FEC region for all four partitions.
2. If snapshot state is needed, dump `md_udc` and `metadata` from the device read-only.
3. Use the extracted images as the input to the vendor blob audit (`vendor_a`) and the system file inventory (`system_a`, `system_ext_a`, `product_a`).
4. Confirm the three-slot metadata behavior against the device bootloader before any `lpmake`/`fastbootd` operation.

---

## 16. Artifacts and reproduction

Gitignored artifacts under `firmware_extracted/04_super/`:

| Path | Content |
|---|---|
| `logical_images/system_a.img` | 1,081,946,112 bytes |
| `logical_images/system_ext_a.img` | 2,097,233,920 bytes |
| `logical_images/product_a.img` | 3,344,900,096 bytes |
| `logical_images/vendor_a.img` | 980,955,136 bytes |
| `super_metadata/lpdump_slot0.txt`, `lpdump_slot1.txt` | `lpdump` output |
| `super_metadata/lpdump_slot0.json` | JSON metadata |
| `super_metadata/lp_metadata_all_slots.json`, `.txt` | independent parse of all 6 copies |
| `super_metadata/lpdump_metadata_size.txt` | first logical sector offset (1,048,576) |
| `super_metadata/lpdump_slot2.txt`, `lpdump_all_slots.stderr.txt` | host-tool slot-2 limitation |
| `reports/sparse_layout.txt` | sparse chunk statistics |
| `reports/extraction_verification.json` | extent and filesystem verification |
| `reports/verity_verification.json` | dm-verity root and tree verification |
| `reports/partition_inventory.json`, `.csv` | complete inventory |
| `reports/layout_summary.txt` | human-readable summary |
| `reports/filesystem_probe.txt` | `file`, `blkid`, `dumpe2fs` output |
| `reports/avbtool_info_logical_images.txt` | `avbtool info_image` output |
| `reports/extraction_commands.txt` | exact commands and environment |
| `reports/source_hashes.txt` | input and artifact hashes |
| `reports/*.py` | reproducible parsers and verifiers |

Reproduction:

```bash
cd /storage/emulated/0/twrp_x663

python3 firmware_extracted/04_super/reports/inspect_sparse.py stock_firmware/super.img
simg2img stock_firmware/super.img /tmp/opencode/super_work/super_raw.img

python3 firmware_extracted/04_super/reports/parse_lp_metadata.py \
  /tmp/opencode/super_work/super_raw.img --text

lpunpack --partition=system_a --partition=system_ext_a \
  --partition=product_a --partition=vendor_a \
  /tmp/opencode/super_work/super_raw.img \
  firmware_extracted/04_super/logical_images

python3 firmware_extracted/04_super/reports/verify_extraction.py \
  /tmp/opencode/super_work/super_raw.img \
  firmware_extracted/04_super/super_metadata/lp_metadata_all_slots.json \
  firmware_extracted/04_super/logical_images \
  firmware_extracted/04_super/reports/extraction_verification.json

python3 firmware_extracted/04_super/reports/verify_verity.py
python3 firmware_extracted/04_super/reports/build_inventory.py
```

Source hashes:

| File | SHA-256 |
|---|---|
| `stock_firmware/super.img` | `aa8386dd6b17891a37618d63a82884ba90dcc178dc1b08da7b44e08a6ccf0bb6` |
| `stock_firmware/super_empty.img` | `452c2f725fccc8d01c805df3707e47e19f52c655d2053ffff071dc34634695c7` |
| temporary raw super | `62cb7f9d4f36c4c62d84cb6e2e5dc73ffcf2e97667e1a66370c56e544ebddba7` |

---

## 17. Validation summary

| Check | Result | Class |
|---|---|---|
| Sparse header and chunk walk | PASS, 0 errors | VERIFIED |
| Sparse raw size vs GPT/fastboot/live | PASS | VERIFIED |
| Metadata geometry and both geometry copies | PASS | VERIFIED |
| All 6 metadata copies, checksums | PASS | VERIFIED |
| Partition table and extents | PASS | VERIFIED |
| Group accounting | PASS | VERIFIED |
| `lpunpack` extraction, 4 partitions | PASS | VERIFIED |
| Extracted size vs declared size | PASS, 4 of 4 | VERIFIED |
| Extracted bytes vs source extent | PASS, 4 of 4 | VERIFIED |
| ext4 superblock and clean state | PASS, 4 of 4 | VERIFIED |
| FS size vs AVB `image_size` | PASS, 4 of 4 | VERIFIED |
| dm-verity root recomputation | PASS, 4 of 4 | VERIFIED |
| Embedded descriptor vs signed descriptor | PASS, 4 of 4 | VERIFIED |
| FEC content | not verified | BLOCKED |
| Snapshot/merge state | not available | BLOCKED |
| Physical mount/boot | not performed | BLOCKED |

No stock image was modified. No super image was repacked. `userdata` was not extracted.
