# X663 Toolchain Status

Audit date: 2026-11-26
Scope: OpenCode Mobile execution environment on the X663 host phone.
Status vocabulary: PASS, FAIL, BLOCKED, UNVERIFIED.

No firmware image was unpacked, no system package was installed, and no Android
configuration was modified during this audit.

## 1. Execution Environment

All values below were read directly from the running environment.

```text
Kernel:        Linux 4.19.191-gcc12432b279b #1 SMP PREEMPT aarch64
Distribution:  Ubuntu 24.04.5 LTS (Noble Numbat)
Architecture:  aarch64 (arm64)
dpkg arch:     arm64
CPU threads:   8 (nproc)
Memory total:  7,732,700 kB  (7.37 GiB)
MemAvailable:  1,423,592 kB  (1.36 GiB at audit time)
Swap total:    6,291,452 kB  (6.00 GiB)
```

Status: VERIFIED.

Consequence: this is an ARM64 phone-hosted container, not an x86_64 desktop
build host. Any tool obtained for firmware work must be available for `arm64`
or must be a script interpreted by the installed `python3`.

### Memory Limitation

`MemAvailable` was 1.36 GiB with 2.74 GiB of swap already in use. The system is
under memory pressure before any extraction begins.

Consequence: extraction must stream. Loading a 7.2 GiB raw `super` image, a
multi-gigabyte logical partition, or a full directory tree into RAM is not
viable. Tools that buffer whole images in memory are unsuitable on this host.

Status: VERIFIED for the measured values; the runtime risk is INFERRED from
those values.

### Storage

```text
Filesystem:  /dev/block/dm-47
Size:        226 G
Used:        156 G
Available:   74,750,357,504 bytes (69.62 GiB)
Use:         70%
Workspace:   /storage/emulated/0/twrp_x663 (same filesystem)
```

Status: VERIFIED.

### Filesystem Limitations

The workspace is on Android shared storage exposed through FUSE.

Observed limitations, carried forward from earlier project work:

- `chmod` is accepted but the mode is not applied; the token file remained
  mode `660` after a `chmod 600` attempt.
- The executable bit is not honored for files on this mount; scripts must be
  invoked through an interpreter, for example `bash scripts/git-auth`.
- Git records the executable bit in the index even though the mount does not
  apply it.

Consequence: installed binaries must live outside the workspace, for example
under `/usr/local/bin` or `/tmp/opencode`, and project scripts must be run
through an interpreter.

Status: VERIFIED.

## 2. Present Tools

Every tool below was executed with a safe, non-destructive command.

| Tool | Version | Tested operation | Result |
|---|---|---|---|
| `git` | 2.43.0 | `git --version` | PASS |
| `python3` | 3.12.3 | stdlib import of `zlib`, `lzma`, `bz2`, `struct`, `hashlib`, `binascii`, `ctypes`, `json`, `argparse` | PASS (all present) |
| `pip3` | 24.0 | `pip3 --version` | PASS (not used to install) |
| `debugfs` | 1.47.0 | created 8 MiB ext4 image, wrote `/probe.txt`, dumped it back | PASS (byte-identical) |
| `e2fsck` | 1.47.0 | `e2fsck -fn` on the test image | PASS (clean) |
| `dumpe2fs` | 1.47.0 | `dumpe2fs -h` read block count, block size, features | PASS |
| `resize2fs` | 1.47.0 | grew 8 MiB to 16 MiB, re-checked with `e2fsck -fn` | PASS |
| `mke2fs` | 1.47.0 | created the ext4 test image | PASS |
| `blkid` | util-linux 2.39.3 | `blkid -p` identified the image as ext4 | PASS |
| `gzip` | 1.12 | compress and decompress a payload | PASS (byte-identical) |
| `tar` | GNU tar 1.35 | create and extract a `.tar.gz` tree | PASS (byte-identical) |
| `sha256sum` | coreutils | empty-input vector `e3b0c44298fc1c14` | PASS (correct) |
| `openssl` | 3.0.13 | `openssl version` | PASS |
| `curl` | present | HTTPS reachability to `github.com` returned HTTP 200 | PASS |
| `apt`, `apt-get`, `dpkg` | present | `apt-cache policy` queries | PASS (queries only) |

`e2fsprogs` package version: `1.47.0-2.4~exp1ubuntu4.1` (arm64).

Status: PASS for every listed tool.

### Relevant `python3` Capability

- `zlib`, `lzma`, and `bz2` are available, so gzip, xz/lzma, and bzip2
  compressed payloads can be decoded without external binaries.
- `struct` allows binary header parsing for boot, sparse, and LP metadata.
- `hashlib` allows SHA-256 verification without external tools.
- Third-party modules `lz4`, `zstandard`, `yaml`, and `cryptography` are
  absent.

Status: VERIFIED.

## 3. Missing Tools

None of the following were found on `PATH`.

| Tool | Purpose | Official source | arm64 availability |
|---|---|---|---|
| `unpackbootimg` | unpack legacy boot image | AOSP `system/tools/mkbootimg` (`unpack_bootimg.py`) | script; needs `python3` only |
| `mkbootimg` | pack boot image | AOSP `system/tools/mkbootimg`; Ubuntu `mkbootimg` 1:34.0.4 | packaged for arm64 |
| `magiskboot` | universal boot unpack/repack | Magisk releases (topjohnwu/Magisk) | prebuilt arm64 binary |
| `avbtool` | AVB metadata and vbmeta | AOSP `external/avb/avbtool.py` | script; needs `python3` only |
| `lpdump` | read dynamic partition metadata | AOSP `system/extras/partition_tools` | build from source, arm64 |
| `lpunpack` | extract logical partitions | AOSP `system/extras/partition_tools` | build from source, arm64 |
| `simg2img` | sparse to raw conversion | AOSP libsparse; Ubuntu `android-sdk-libsparse-utils` 1:34.0.4 | packaged for arm64 |
| `dtc` | device-tree compile/decompile | `dtc` project; Ubuntu `device-tree-compiler` 1.7.0 | packaged for arm64 |
| `mkdtimg` | build DTBO image | AOSP `system/libufdt/utils/src/mkdtimg.c` | build from source, arm64 |
| `fsck.erofs` | EROFS check/extract | `erofs-utils`; Ubuntu `erofs-utils` 1.7.1 | packaged for arm64 |
| `7z` | archive handling | 7-Zip / `p7zip-full` | packaged for arm64 |
| `unzip` | zip extraction | `unzip` 6.0 | packaged for arm64 |
| `lz4` | LZ4 compression | `lz4` 1.9.4 | packaged for arm64 |
| `zstd` | Zstandard compression | `zstd` 1.5.5 | packaged for arm64 |
| `file` | magic-based type identification | `file` 5.45 | packaged for arm64 |
| `cpio` | ramdisk archive handling | `cpio` | packaged for arm64 |
| `xz` | xz compression | `xz-utils` | packaged for arm64 |
| `readelf`, `objdump` | ELF inspection | `binutils` | packaged for arm64 |
| `fdisk`, `sgdisk`, `parted` | GPT inspection | `fdisk`, `gdisk`, `parted` | packaged for arm64 |

Status: VERIFIED as absent from `PATH`. Candidate package versions were read
with `apt-cache policy` against the configured Ubuntu `noble` arm64
repositories; nothing was installed.

### Tools with No Ubuntu Package

`lpdump`, `lpunpack`, `magiskboot`, `mkdtimg`, and `unpackbootimg` are not
provided as Ubuntu packages. `apt-cache search` returned nothing for
`lpunpack`, `dtimg`, or `avbtool`; `mkbootimg` and `abootimg` are packaged but
do not supply the dynamic-partition tools.

Options, in order of preference:

1. `avbtool` and `unpack_bootimg` from AOSP are single Python files. They can
   be vendored into a generated tools directory with a recorded source URL and
   commit, then run with the existing `python3`.
2. `lpdump` and `lpunpack` must be built from AOSP `system/extras` with an
   arm64 toolchain. No compiler is currently installed.
3. `magiskboot` requires a prebuilt release binary or a full Magisk build.
   A prebuilt binary from an unverified mirror is not acceptable.

Status: BLOCKED pending approval and a source decision.

## 4. Impact on the Extraction Plan

The X663 `super.img` is an Android sparse image, not a raw image:

```text
magic          0xed26ff3a
major/minor    1 / 0
file_hdr_sz    28
chunk_hdr_sz   12
blk_sz         4096
total_blks     1,893,402
total_chunks   7,262
raw size       7,755,374,592 bytes (7.22 GiB)
sparse file    7,416,581,384 bytes (6.91 GiB)
```

Status: VERIFIED by reading the header only.

Without `simg2img` or an equivalent sparse decoder, `lpunpack` cannot be fed a
raw image and no logical partition can be extracted. This is the single
blocking gap for Stage 02 of the engineering workflow.

A `python3` sparse decoder is technically possible using the standard library
alone, but it would be a project-authored parser. It must not be presented as
equivalent to the AOSP implementation without a comparison test against a
known image.

Status: BLOCKED for extraction; workaround identified but unapproved.

## 5. Requested Installation

Nothing was installed. The following is proposed for approval.

### Group A - Ubuntu packages (system-level change)

```text
android-sdk-libsparse-utils   simg2img, img2simg, sload
mkbootimg                     mkbootimg, unpack_bootimg
device-tree-compiler          dtc, fdtget, fdtdump
erofs-utils                   fsck.erofs, dump.erofs
lz4                           lz4
zstd                          zstd
p7zip-full                    7z
unzip                         unzip
file                          file
cpio                          cpio
xz-utils                      xz
binutils                      readelf, objdump
fdisk, gdisk, parted          GPT inspection
```

Reason: these are the standard Ubuntu `noble` arm64 packages for the listed
operations. They are required to identify, convert, and inspect the X663
images without inventing parsers.

Risk: a system-level change to the shared Android environment; package
dependencies pull additional libraries. Disk use is small relative to the
69.62 GiB free, but the change affects the container, not only this project.

### Group B - AOSP Python tools (project-local, no system change)

```text
avbtool.py      external/avb
unpack_bootimg.py  system/tools/mkbootimg
```

Reason: single-file Python tools from the official AOSP repository, runnable
with the installed `python3` 3.12.3.

Risk: low; they are scripts, not system binaries. They must be pinned to a
recorded commit and stored outside the device-tree source directory.

### Group C - Build from AOSP source (requires a compiler)

```text
lpdump, lpunpack   system/extras/partition_tools
mkdtimg            system/libufdt/utils
```

Reason: no packaged arm64 build exists.

Risk: requires installing a C/C++ toolchain (`build-essential`, `cmake`) and
adds build time on a memory-constrained phone.

### Not Proposed

- `magiskboot`: no verified arm64 distribution channel is available here. It
  is not required while the boot image can be handled with `unpack_bootimg`
  and `mkbootimg`.
- Any binary from a mirror, forum, or third-party archive.

## 6. Readiness Verdict

```text
Environment inspection            PASS
Present-tool execution tests      PASS
Ext4 inspection and validation    PASS
Compression and hashing           PASS (gzip, tar, sha256 only)
Boot image tooling                BLOCKED (no unpack/repack tool)
Sparse image conversion           BLOCKED (no simg2img)
Dynamic partition tooling         BLOCKED (no lpdump/lpunpack)
Device-tree tooling               BLOCKED (no dtc/mkdtimg)
EROFS tooling                     BLOCKED (no fsck.erofs)
Archive and type utilities        BLOCKED (no 7z/unzip/file)
Storage for super extraction      PASS (69.62 GiB free, see matrix)
Memory for streaming extraction   CONDITIONAL (1.36 GiB available)
```

The environment is a capable but minimal Ubuntu 24.04 arm64 base. It can
validate ext4 images, hash and compress data, and run Python tooling. It
cannot yet open a boot image, convert a sparse super image, or unpack logical
partitions.

Stage 02 of `docs/ENGINEERING_WORKFLOW.md` remains BLOCKED until Group A and
Group B are approved and installed, or an approved alternative is recorded.

No image was unpacked and no system change was made.
