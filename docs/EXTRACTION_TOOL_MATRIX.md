# X663 Extraction Tool Matrix

Audit date: 2026-11-26
Companion document: `docs/TOOLCHAIN_STATUS.md`

This matrix maps each X663 artifact to the operation required, the tool that
performs it, the current availability, and the fallback. No artifact was
unpacked during this audit.

Status vocabulary: PASS, FAIL, BLOCKED, UNVERIFIED.

## 1. Artifact Inventory

Sizes are byte-exact from `stat` on `stock_firmware/`.

| Artifact | Bytes | Format evidence |
|---|---|---|
| `boot.img` | 33,554,432 | exactly 32 MiB, equals the partition size |
| `dtbo.img` | 8,388,608 | DTBO container |
| `super.img` | 7,416,581,384 | Android sparse, magic `0xed26ff3a` |
| `super_empty.img` | 4,976 | LP metadata only |
| `vbmeta.img` | 4,096 | AVB vbmeta |
| `vbmeta_system.img` | 4,096 | AVB vbmeta |
| `vbmeta_vendor.img` | 4,096 | AVB vbmeta |
| `lk.img` | 1,169,168 | bootloader stage |
| `md1img.img` | 51,047,392 | modem image |
| `tee.img` | 900,960 | TEE |
| `scp.img` | 664,080 | SCP |
| `sspm.img` | 505,200 | SSPM |
| `spmfw.img` | 49,360 | SPM firmware |
| `gz.img` | 2,823,728 | GZ |
| `tranfs.img` | 61,588 | tranfs |
| `logo.bin` | 1,340,576 | logo |
| `preloader.img` | 331,200 | preloader |
| `userdata.img` | 114,889,088 | filesystem image |

The `boot.img` size being exactly 33,554,432 bytes matches the 32 MiB boot
partition. It may be padded to the partition size. The real payload size must
be read from the header before any size conclusion is drawn.

Status: VERIFIED for sizes and for the `super.img` sparse magic. Format labels
for the remaining images are INFERRED from filename and scatter role until the
header is parsed.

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

Status: VERIFIED from the captured `lpdump` output.

## 3. Tool Requirement Matrix

| Operation | Artifact | Required tool | Present | Fallback |
|---|---|---|---|---|
| Identify format by magic | all | `file` | no | `od` / `python3` `struct` |
| Read boot header v2 | `boot.img` | `unpackbootimg` or `unpack_bootimg` | no | `python3` header parse |
| Extract kernel and ramdisk | `boot.img` | `unpackbootimg` | no | `python3` header parse |
| Decompress ramdisk | `boot.img` | `gzip`, `lz4`, `xz` | gzip only | `python3` `zlib`/`lzma` |
| Extract ramdisk archive | `boot.img` | `cpio` | no | `python3` cpio parser (not approved) |
| Repack boot image | `boot.img` | `mkbootimg` | no | none |
| Verify AVB metadata | `vbmeta*.img` | `avbtool` | no | `python3` `avbtool.py` |
| Parse DTBO table | `dtbo.img` | `mkdtimg` or `dtc` | no | `python3` table parse |
| Decompile a DTB | `dtbo.img` | `dtc` | no | none |
| Read LP metadata | `super.img` | `lpdump` | no | captured `lpdump_super.txt` |
| Sparse to raw | `super.img` | `simg2img` | no | `python3` sparse decoder (not approved) |
| Extract logical partitions | raw super | `lpunpack` | no | none |
| Inspect ext4 | `system`, `vendor`, `product` | `debugfs`, `dumpe2fs` | **yes** | none needed |
| Verify ext4 | any ext4 image | `e2fsck` | **yes** | none needed |
| Inspect EROFS | any EROFS image | `fsck.erofs` | no | none |
| Extract zip payload | any archive | `unzip` | no | `python3` `zipfile` |
| Extract 7z payload | any archive | `7z` | no | none |
| Compress or decompress LZ4 | ramdisk, images | `lz4` | no | none |
| Compress or decompress Zstd | ramdisk, images | `zstd` | no | none |
| Hash artifacts | all | `sha256sum` | **yes** | `python3` `hashlib` |
| Inspect GPT | dump, device | `fdisk` / `sgdisk` / `parted` | no | captured `block_by_name.txt` |
| Identify filesystem UUID/type | images | `blkid` | **yes** | none needed |
| Inspect ELF dependencies | staged binaries | `readelf` / `objdump` | no | `python3` ELF parse (not approved) |

## 4. Critical Path

The shortest blocking chain for Stage 02 is:

```text
super.img (sparse)
  -> simg2img          MISSING  -> cannot produce raw super
  -> lpdump            MISSING  -> cannot read metadata from the image itself
  -> lpunpack          MISSING  -> cannot extract product_a, system_a, ...
  -> e2fsck/debugfs    PRESENT  -> can inspect once a raw partition exists
```

Everything after the sparse conversion is already supported by the installed
`e2fsprogs` toolchain, which passed execution tests.

Second blocking chain:

```text
boot.img (header v2)
  -> unpackbootimg     MISSING  -> cannot read kernel/ramdisk sizes from the image
  -> gzip / lz4 / xz   partial  -> gzip present, lz4 and xz absent
  -> cpio              MISSING  -> cannot list or extract the ramdisk
  -> mkbootimg         MISSING  -> cannot repack within the 32 MiB limit
```

Status: BLOCKED on both chains.

## 5. Storage Budget for `super.img` Extraction

Measured free space: 74,750,357,504 bytes (69.62 GiB) on the workspace
filesystem.

| Stage | Bytes | GiB | Cumulative GiB |
|---|---|---|---|
| Source `super.img` (already present) | 7,416,581,384 | 6.909 | 6.909 |
| Raw super from `simg2img` | 7,755,374,592 | 7.223 | 14.132 |
| Extract 4 logical partitions | 7,505,035,264 | 6.990 | 21.122 |
| Filesystem-level extraction of the partitions | ~7,505,035,264 (estimate) | ~6.990 | ~28.112 |
| Remaining headroom | | | ~41.5 |

Verdict: storage is sufficient. The worst case above leaves roughly 41.5 GiB
free, and each stage can be deleted after the next is validated.

Constraints to respect:

- The workspace filesystem is shared with the phone's user data. Free space
  can change without notice.
- The raw super image is not needed after `lpunpack` succeeds and can be
  removed first.
- Filesystem-level extraction should be done per partition, not all at once.
- Peak disk use should be measured before each stage, not assumed.

Status: PASS for capacity, with the shared-storage caveat recorded.

## 6. Memory Budget

```text
MemTotal:     7.37 GiB
MemAvailable: 1.36 GiB at audit time
Swap:         6.00 GiB total, 3.40 GiB free
```

Rules derived from this:

- Convert sparse to raw by streaming chunk by chunk; never read the whole file
  into memory.
- Use `lpunpack` one partition at a time where the tool allows it.
- Avoid any tool that maps or buffers an entire 7 GiB image.
- Do not run extraction alongside a build or another large process.

Status: CONDITIONAL. The operations are feasible if they stream; a
memory-buffering implementation would fail.

## 7. Recommended Tool Set

Minimum set to unblock Stage 02, in dependency order:

| Priority | Tool | Source | Reason |
|---|---|---|---|
| 1 | `simg2img` | Ubuntu `android-sdk-libsparse-utils` | unblocks sparse conversion |
| 2 | `lpdump`, `lpunpack` | AOSP `system/extras/partition_tools` | unblocks logical extraction |
| 3 | `unpack_bootimg`, `mkbootimg` | Ubuntu `mkbootimg` | unblocks boot header analysis |
| 4 | `cpio`, `lz4`, `xz-utils` | Ubuntu | unblocks ramdisk handling |
| 5 | `dtc` | Ubuntu `device-tree-compiler` | unblocks DTBO inspection |
| 6 | `avbtool.py` | AOSP `external/avb` | unblocks AVB verification |
| 7 | `file`, `7z`, `unzip` | Ubuntu | format identification and archive handling |
| 8 | `fsck.erofs` | Ubuntu `erofs-utils` | needed only if a partition is EROFS |

Status: proposed, not installed. Approval is required for items 1-5 and 7-8
because they are system-level package installations; item 6 is a project-local
script.

## 8. Explicitly Excluded

- `magiskboot`: no verified arm64 distribution channel is available in this
  environment. Not required for the current plan.
- Any prebuilt binary from a mirror, forum post, or unofficial archive.
- A project-authored sparse or LP parser presented as equivalent to AOSP
  without a comparison test against a known image.

## 9. Summary

```text
Ext4 tooling            READY
Hashing and gzip        READY
Sparse conversion       BLOCKED
Logical partition tools BLOCKED
Boot image tools        BLOCKED
Ramdisk archive tools   BLOCKED
Device-tree tools       BLOCKED
AVB tools               BLOCKED
EROFS tools             BLOCKED
Disk capacity           READY (69.62 GiB free, ~28 GiB worst case)
Memory                  CONDITIONAL (1.36 GiB available, streaming required)
```

No firmware image was unpacked and no tool was installed.
