---
name: X663 Boot Architecture
description: Parse, preserve, and validate the X663 stock boot header v2, kernel, ramdisk, and boot-size constraints
---

# X663 Boot Architecture

Use this skill for boot-image parsing, recovery packaging, ramdisk design, and repack validation.

## Mandatory Baseline

- Read the actual stock header before selecting any packing option.
- Preserve boot header version 2.
- Keep recovery inside `boot.img`.
- Enforce the verified boot partition size. Current evidence is 33,554,432 bytes (32 MiB).
- Never infer page size, OS version, load addresses, command line, or ramdisk compression from another device.

## Parse Before Packing

Record these fields from the stock image:

```text
magic and header version
kernel size and offset
ramdisk size and offset
second-stage size
DTB size
page size
OS version and header version fields
board name
command-line length and text
image size and padding
```

Then inspect:

- Kernel format and compression.
- Ramdisk compression and archive layout.
- Recovery init, fstab, and bootstrap dependencies.
- Any appended DTB or second-stage payload.
- AVB footer or vbmeta relationship, if present.

## Ramdisk Design

- Keep essential recovery bootstrap files in the boot ramdisk.
- Do not make early recovery depend on the custom EXT4 resource partition.
- Verify binaries and libraries resolve inside the ramdisk before resource staging.
- Preserve required symlinks and executable modes.
- Test archive reproducibility and ownership assumptions.
- Do not add files merely because they exist in another recovery.

## Repack Rules

- Use only flags confirmed from the stock header or required by the verified kernel.
- Record every repack argument and its source.
- Do not truncate, compress, or strip the kernel without evidence.
- Do not pad beyond the partition limit to hide an oversized image.
- Reject an output larger than 33,554,432 bytes unless new partition evidence is recorded and approved.
- Compare the generated header and component sizes against stock.

## Validation Levels

1. **Structural:** header parses, component sizes and offsets are consistent.
2. **Packaging:** kernel and ramdisk can be extracted back identically.
3. **Recovery:** ramdisk contains required init and dependencies.
4. **Boot:** device reaches recovery; requires physical testing.
5. **Functional:** required mounts, storage, and recovery actions work.

Do not label levels 1-3 as boot verification.

## Evidence Record

```text
Source image:
SHA-256:
Header version:
Page size:
Kernel size:
Ramdisk size:
DTB/second size:
Command line:
Output size:
Partition limit:
Status: PASS | FAIL | BLOCKED | UNVERIFIED
```
