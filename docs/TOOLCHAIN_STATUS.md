# X663 Toolchain Status

Audit date: 2026-11-26
Revision: 2 — after approved Group A installation
Companion document: `docs/EXTRACTION_TOOL_MATRIX.md`

Status vocabulary: PASS, FAIL, BLOCKED, UNVERIFIED.

No firmware image was unpacked. No Android configuration was modified. Group A
packages were installed only after explicit user approval.

## 1. Execution Environment

Values read directly from the running environment.

```text
Kernel:        Linux 4.19.191-gcc12432b279b #1 SMP PREEMPT aarch64
Distribution:  Ubuntu 24.04.5 LTS (Noble Numbat)
Architecture:  aarch64 / dpkg arm64
CPU threads:   8 (nproc)
Memory total:  7,732,700 kB  (7.37 GiB)
MemAvailable:  1.36 GiB at audit time
Swap total:    6,291,452 kB  (6.00 GiB)
Disk free:     74,689,306,624 bytes (69.56 GiB) after installation
```

Status: VERIFIED.

This is an ARM64 phone-hosted container under memory pressure, not an x86_64
build host. Tools must be arm64-native or pure Python.

### Memory Limitation

`MemAvailable` was 1.36 GiB before installation with 2.74 GiB of swap already
in use.

Consequence: extraction must stream. Loading a 7.2 GiB raw `super` image or a
multi-gigabyte logical partition into RAM is not viable.

Status: VERIFIED for measured values; runtime risk INFERRED.

### Filesystem Limitations

The workspace is on Android shared storage exposed through FUSE.

- `chmod` is accepted but the mode is not applied.
- The executable bit is not honored; scripts must be run through an interpreter.
- Git records the executable bit in the index regardless.

Consequence: installed binaries live outside the workspace under `/usr/bin`
and `/usr/sbin`; project scripts must be invoked through an interpreter.

Status: VERIFIED.

## 2. Tools Installed Under Group A

Installed with `apt-get -y --no-install-recommends` from the configured Ubuntu
`noble` arm64 repositories. Every tool was executed with a safe,
non-destructive test.

| Tool | Version | Test performed | Result |
|---|---|---|---|
| `simg2img` | android 1:34.0.4 | sparse to raw on a 4 MiB fixture | PASS |
| `img2simg` | android 1:34.0.4 | raw to sparse, then `simg2img` back | PASS (byte-identical) |
| `unpack_bootimg` | android 1:34.0.4 | parsed a synthetic header v2 image, extracted kernel, ramdisk, second, dtb | PASS (all byte-identical) |
| `mkbootimg` | android 1:34.0.4 | any invocation | **FAIL** — see section 4 |
| `dtc` | 1.7.0 | compiled a DTS to DTB and decompiled it back | PASS |
| `fdtget` | 1.7.0 | read `compatible` from the generated DTB | PASS |
| `fdtdump` | 1.7.0 | present | UNVERIFIED (not exercised) |
| `mkfs.erofs` | 1.7.1 | built an EROFS image from a directory | PASS |
| `dump.erofs` | 1.7.1 | read superblock fields | PASS |
| `fsck.erofs` | 1.7.1 | `--extract` round trip | PASS (byte-identical) |
| `lz4` | 1.9.4 | compress and decompress a payload | PASS (byte-identical) |
| `zstd` | 1.5.5 | compress and decompress a payload | PASS (byte-identical) |
| `xz` | 5.4.5 | compress and decompress a payload | PASS (byte-identical) |
| `cpio` | 2.15 | `newc` archive create and extract | PASS (byte-identical) |
| `7z` | 23.01 | create and extract a `.7z` archive | PASS (byte-identical) |
| `unzip` | 6.00 | `unzip -t` on a generated zip | PASS |
| `file` | 5.45 | identified sparse, ext4, EROFS, and boot images | PASS |
| `fdisk` | 2.39.3 | `-l` on a generated GPT image | PASS |
| `parted` | 3.6 | `-s print` on a generated GPT image | PASS |
| `sgdisk` | 1.0.10 | created a partition, re-read it | PASS with display defect, see section 4 |
| `readelf` | 2.42 | header read on an AArch64 binary | PASS |
| `objdump` | 2.42 | file format read on an AArch64 binary | PASS |

Status: PASS for every tool except `mkbootimg`.

### `simg2img` Round Trip

```text
raw fixture      4,194,304 bytes
sparse output    1,048,632 bytes
simg2img result  byte-identical to the original raw fixture
```

This is the operation that unblocks `super.img`.

### `unpack_bootimg` Header v2 Test

A synthetic header v2 image was built in a scratch directory from the
documented AOSP layout, then parsed.

```text
boot magic:                 ANDROID!
boot image header version:  2
page size:                  2048
kernel size:                65,536      extracted byte-identical
ramdisk size:               4,096       extracted byte-identical
second size:                1,024
dtb size:                   2,048       extracted byte-identical
os version:                 12.0.0
os patch level:             2023-09
```

The `--format mkbootimg` output was also produced:

```text
--header_version 2 --os_version 12.0.0 --os_patch_level 2023-09
--kernel ... --ramdisk ... --second ... --dtb ...
--pagesize 0x00000800 --base 0x00000000 ...
```

This is the intended unpack/repack path: `unpack_bootimg --format mkbootimg`
emits the arguments, and a working `mkbootimg` consumes them.

Status: PASS for `unpack_bootimg` on header v2, verified on a synthetic image.
The stock image has not been unpacked.

### Header Encoding Note

Modern `unpack_bootimg` reads a single `os_version_patch_level` word:

```text
os_version  = word >> 11, decoded as (major << 14) | (minor << 7) | patch
patch_level = word & 0x7ff, decoded as (year - 2000) << 4 | month
```

A fixture encoded with the older two-field layout decoded as `0.0.96`; the
correct encoding decoded as `12.0.0` / `2023-09`. Any hand-built header must
use the combined word.

Status: VERIFIED by two controlled fixtures.

## 3. Pre-Existing Tools

Retained from the first audit; all previously tested.

| Tool | Version | Result |
|---|---|---|
| `git` | 2.43.0 | PASS |
| `python3` | 3.12.3 | PASS (`zlib`, `lzma`, `bz2`, `struct`, `hashlib`) |
| `pip3` | 24.0 | PASS (not used) |
| `debugfs` | 1.47.0 | PASS (ext4 write and dump round trip) |
| `e2fsck` | 1.47.0 | PASS |
| `dumpe2fs` | 1.47.0 | PASS |
| `resize2fs` | 1.47.0 | PASS |
| `mke2fs` | 1.47.0 | PASS |
| `blkid` | 2.39.3 | PASS |
| `gzip` | 1.12 | PASS |
| `tar` | 1.35 | PASS |
| `sha256sum` | coreutils | PASS |
| `openssl` | 3.0.13 | PASS |
| `curl` | present | PASS |

## 4. Defects and Limitations

### 4.1 `mkbootimg` is unusable — BLOCKER

Original error:

```text
$ mkbootimg --help
Traceback (most recent call last):
  File "/usr/bin/mkbootimg", line 31, in <module>
    from gki.generate_gki_certificate import generate_gki_certificate
ModuleNotFoundError: No module named 'gki'
```

Root cause: the Ubuntu package `mkbootimg 1:34.0.4-1build3` ships only two
files, `/usr/bin/mkbootimg` and `/usr/bin/unpack_bootimg`. The AOSP script
imports `gki.generate_gki_certificate` at module scope, but the package does
not install the `gki` package directory. The import therefore fails before
argument parsing, so every invocation fails, including `--help`.

Evidence:

```text
$ dpkg -L mkbootimg
/usr/bin/mkbootimg
/usr/bin/unpack_bootimg
/usr/share/doc/mkbootimg/changelog.Debian.gz
/usr/share/doc/mkbootimg/copyright

$ find / -xdev -type d -name gki        -> no results
$ python3 -c "import gki"               -> ModuleNotFoundError
```

Impact: the boot image cannot be repacked with this package. Unpacking works
because `unpack_bootimg` imports only the standard library.

Status: FAIL for the packaged binary. Repack is resolved by section 4.1.1.

Options, none applied without approval:

1. Vendor the complete AOSP `system/tools/mkbootimg` tree (`mkbootimg.py`,
   `bootimg_utils.py`, `gki/`) into a project-local tools directory, pinned to
   a recorded commit, and run it with the existing `python3`. The `gki` module
   may itself need `avbtool`; that dependency is untested here.
2. Use `unpack_bootimg --format mkbootimg` for the arguments and repack with a
   verified `mkbootimg` obtained by option 1.
3. Report the packaging defect upstream to Ubuntu.

Do not create a stub `gki` module. A stub would hide the missing dependency
and change behaviour only when GKI signing options are used.

### 4.1.1 Resolution — Group B (2026-11-26)

Option 1 was approved and applied. The complete AOSP `system/tools/mkbootimg`
tree is vendored at `tools/aosp/mkbootimg/`, pinned to `android-12.1.0_r27`
commit `b7c1a63d`. That branch has no `gki/` directory and all three scripts
import only the standard library, so the missing-module failure cannot recur.

Validation:

```text
synthetic header v2 image      75,776 bytes
unpack -> repack               75,776 bytes
differences                    19 bytes, all inside the computed id field
components                     kernel, ramdisk, second, dtb byte-identical
header fields                  version 2, page 2048, os 12.0.0, patch 2023-09
reproducibility                two repacks byte-identical
```

The packaged `/usr/bin/mkbootimg` remains broken and is not used. Invoke the
vendored script through `python3`:

```bash
python3 tools/aosp/mkbootimg/mkbootimg.py <args> -o <output>
```

Status: PASS for the vendored toolchain. Repack is UNBLOCKED.

The same pin supplies `avbtool.py` at `tools/aosp/avb/`, reported as
`avbtool 1.2.0`. See `docs/AOSP_TOOLS.md` for provenance and the stock AVB
structure it read.

### 4.2 `sload` is not shipped

`android-sdk-libsparse-utils` installed `simg2img` and `img2simg` but not
`sload`. `sload` writes a sparse image to a block device, which this project
does not do. Not required.

Status: VERIFIED absent, no impact.

### 4.3 `sgdisk` output is degraded

`sgdisk` exits 0 and creates partitions correctly, but prints
`Error 13 when determining sector size! Setting sector size to 512` and
repeats `Disk device is <path>` instead of a table. The same image is read
correctly by `fdisk -l` and `parted -s print`.

Cause: `sgdisk` probes sector size with ioctls that are unavailable for a
regular file in this container. It falls back to 512 bytes and the
human-readable table is not produced.

Consequence: use `fdisk` or `parted` for GPT inspection. `sgdisk` remains
usable for scripted partition edits, verified by the partition it created and
`parted` subsequently reading it.

Status: VERIFIED.

### 4.4 Memory and FUSE constraints

Unchanged from section 1. Streaming is mandatory; scripts must be run through
an interpreter.

## 5. Still Missing

| Tool | Purpose | Official source | Status |
|---|---|---|---|
| `lpdump` | read dynamic partition metadata | AOSP `system/extras/partition_tools` | PRESENT via `scripts/build-aosp-lp-tools.sh` (Group C) |
| `lpunpack` | extract logical partitions | AOSP `system/extras/partition_tools` | PRESENT via `scripts/build-aosp-lp-tools.sh` (Group C) |
| `mkdtimg` | build DTBO image | AOSP `system/libufdt/utils` | PRESENT as `tools/aosp/libufdt/mkdtboimg.py` (Python, Group C) |
| `unpackbootimg` | legacy boot unpack | AOSP / not packaged | ABSENT — `unpack_bootimg` substitutes |
| `avbtool` | AVB metadata and vbmeta | AOSP `external/avb/avbtool.py` | PRESENT via `tools/aosp/avb/avbtool.py` (Group B) |
| `magiskboot` | universal boot unpack/repack | Magisk releases | ABSENT — no verified arm64 channel |
| `sload` | sparse image to block device | android-sdk-libsparse-utils | ABSENT — not required |
| `gcc`, `make`, `clang` | compile AOSP partition tools | Ubuntu | PRESENT (Group C) |
| `cmake` | build system | Ubuntu | ABSENT — not needed, AOSP uses Soong |

`apt-cache search` returns nothing for `lpunpack`, `dtimg`, or `avbtool`.

## 6. Installation Record

Approved by the user: **Group A only**.

```text
Command:
  apt-get -y --no-install-recommends install
    android-sdk-libsparse-utils mkbootimg device-tree-compiler erofs-utils
    lz4 zstd p7zip-full unzip file cpio xz-utils binutils fdisk gdisk parted

Packages newly installed: 36
Packages upgraded:         1  (liblzma5 5.4.5-1ubuntu0.3 -> 1ubuntu0.4, security)
Packages removed:          0
Disk used by the change:   62,857,216 bytes (59.9 MiB)
Free space before:         74,752,163,840 bytes
Free space after:          74,689,306,624 bytes
```

The single upgrade is an Ubuntu security revision of an existing library, not
a removal or a downgrade. No Android configuration, property, partition, or
firmware file was touched.

Group B (AOSP `mkbootimg`, `unpack_bootimg`, `repack_bootimg`, `avbtool.py`)
was approved separately and vendored as project-local Python files under
`tools/aosp/`. It is not a system-level change and no package was installed
for it.

Group C (compiling `lpdump`, `lpunpack`, `mkdtimg`) was approved separately and
applied. Packages installed by Group C:

```text
Command:
  apt-get -y --no-install-recommends install build-essential clang \
    libssl-dev zlib1g-dev protobuf-compiler libprotobuf-dev libfmt-dev

New packages:        60
Installed size:      501.2 MiB
Packages removed:    0
Packages upgraded:   3  (libc6, libc-bin: security revisions; zlib1g: revision)
```

The libc6 and libc-bin upgrades are Ubuntu security revisions and are a hard
dependency of the compiler toolchain. No package was removed.

`lpdump`, `lpunpack`, and `lpmake` are built by
`scripts/build-aosp-lp-tools.sh` from the `android-12.1.0_r27` tag. `mkdtimg`
is replaced by the pure-Python `tools/aosp/libufdt/mkdtboimg.py`. Details,
including the one upstream compatibility patch, are in `docs/LP_TOOLS.md`.

The compiled binaries are build outputs and are not committed. They live in
`/tmp/opencode/aosp-lp-tools/bin`.

## 7. Readiness Verdict

```text
Environment inspection            PASS
Ext4 inspection and validation    PASS
Compression: gzip, xz, lz4, zstd  PASS
Archive: tar, cpio, 7z, unzip     PASS
Hashing                           PASS
Sparse conversion (simg2img)      PASS
Boot image unpack (v2)            PASS
Boot image repack (mkbootimg)     PASS  (vendored AOSP tool, section 4.1.1)
Device-tree compile/decompile     PASS
EROFS inspection and extraction   PASS
GPT inspection                    PASS  (fdisk, parted)
ELF inspection                    PASS  (readelf, objdump)
Dynamic partition tooling         PASS  (lpdump/lpunpack, synthetic round trip)
AVB inspection (avbtool)          PASS  (vendored, reads stock vbmeta)
DTBO creation                     PASS  (mkdtboimg.py)
Disk capacity for extraction      PASS  (67.49 GiB free)
Memory for streaming extraction   CONDITIONAL (1.9 GiB available)
```

Stage 02 of `docs/ENGINEERING_WORKFLOW.md` is now unblocked for both paths:
`boot.img` can be read, its ramdisk extracted, and the image repacked with the
vendored toolchain; `super.img` can be converted to raw, its metadata read,
and its logical partitions extracted; AVB metadata can be inspected.

No firmware image was unpacked. Group B added project-local Python files and
Group C added a documented build script plus the vendored Python DTBO tool;
no firmware or device-tree file was touched.
