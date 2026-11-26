# Logical-Partition Tools

`lpdump`, `lpunpack`, and `lpmake` are built from pinned AOSP sources by
`scripts/build-aosp-lp-tools.sh`. They are the only tools that can read and
extract the X663 `super.img` logical partitions.

The binaries are build outputs and are therefore **not** committed. The
script reproduces them at any time.

## 1. Pin

```text
system/core     dcd1f1aae4eee33c8556018558c82f69e2e0a5f2
system/extras   8c7010895d36deda2c745de330298724dba39dd4
system/libbase  4a9ed2dba8b438d9754d0569d868ba8df3ebacb6
system/logging  c6b780896ad97ad924782e5f66d85d485f3cec81
```

All four are the `android-12.1.0_r27` tag, matching the TWRP 12.1 target.
`system/extras` also supplies `partition_tools/` and `libjsonpb/`.

`mkdtimg` is replaced by `tools/aosp/libufdt/mkdtboimg.py`, a pure-Python
tool from `system/libufdt` at the same tag (commit
`7a4087ae1bae3baab4031fcf6a40593fdf0fa463`). No compilation is needed for
DTBO work.

## 2. Build

```bash
bash scripts/build-aosp-lp-tools.sh
```

```text
SRC=/tmp/opencode/aosp-lp-src    source checkouts (shallow, pinned)
OUT=/tmp/opencode/aosp-lp-tools  objects and binaries
OUT/bin/lpdump                   built
OUT/bin/lpunpack                 built
OUT/bin/lpmake                   built
```

Both variables can be overridden. The script is idempotent: a second run
reuses the pinned checkouts and skips an already-applied patch.

The output directory must be outside the repository. The workspace is on a
FUSE mount that does not honour the executable bit, so compiled binaries
cannot be run from `/storage/emulated/0`.

Status: PASS. A clean build and an immediate rerun both completed.

## 3. Dependencies Installed

Approved as Group C. All packages are Ubuntu 24.04 arm64.

```text
Command:
  apt-get -y --no-install-recommends install build-essential clang \
    libssl-dev zlib1g-dev protobuf-compiler libprotobuf-dev libfmt-dev

New packages:        60
Installed size:      501.2 MiB
Removed:             0
Upgraded:            3
  libc6      2.39-0ubuntu8.8 -> 2.39-0ubuntu8.12   (security)
  libc-bin   2.39-0ubuntu8.8 -> 2.39-0ubuntu8.12   (security)
  zlib1g     1:1.3.dfsg-3.1ubuntu2.2 -> 1:1.3.dfsg-3.1ubuntu2.3
```

Note: the three upgrades are revision updates of already-installed packages,
not removals or downgrades. The libc6 and libc-bin updates are Ubuntu
security revisions and are a hard dependency of the compiler toolchain.

Why each group is needed:

| Package | Needed for |
|---|---|
| `build-essential`, `clang` | AOSP host code uses `__builtin_available`, which GCC does not support; AOSP builds with Clang |
| `libssl-dev` | liblp hashes metadata with OpenSSL SHA-256 |
| `zlib1g-dev` | `libsparse/output_file.cpp` compresses with zlib |
| `protobuf-compiler`, `libprotobuf-dev` | `lpdump --json` and the device-info protobuf |
| `libfmt-dev` | `lpmake` formatting through `android-base/format.h` |

`cmake` is **not** installed and is not needed: AOSP `partition_tools` use
Soong `Android.bp`, not CMake.

`liblog` comes from the pre-existing `android-liblog` package
(`/usr/lib/aarch64-linux-gnu/android/liblog.so.0`).

## 4. Compatibility Patch

One upstream file is patched during the build, in the temporary source
checkout only. The patch is not vendored and does not touch the repository.

```text
File:    system/extras/libjsonpb/parse/jsonpb.cpp
Change:  status.error_message().as_string()
      -> std::string(status.message())
Sites:   2
```

Original error:

```text
jsonpb.cpp:51:42: error: no member named 'error_message' in
'google::protobuf::util::status_internal::Status'
```

Root cause: Android 12 was written against an older protobuf that exposed
`Status::error_message()`. Ubuntu 24.04 ships protobuf 3.21.12, where the
accessor is `Status::message()` returning `absl::string_view`.

Fix: convert the status message with `std::string(status.message())` at both
call sites. The script asserts exactly two call sites and refuses to patch
anything else, so a future source change cannot be silently mangled.

Scope: the patched function formats errors for the `lpdump --json` path.
`lpdump` without `--json`, `lpunpack`, and `lpmake` do not call it.

Validation: the patched code compiles; `lpdump` reads a synthetic super
image in both text and JSON mode; the text-mode output is compared below.

Status: PASS.

## 5. Validation

A synthetic super image was created with the freshly built `lpmake`, then
read and unpacked with the other two tools. This exercises the same liblp
code paths that the stock image will use, without touching stock firmware.

```text
lpmake    device size 16,777,216  metadata 65,536  slots 2
          alpha 4,194,304 bytes  beta 2,097,152 bytes
lpdump    metadata version 10.0, 2 partitions, linear extents
lpunpack  both partitions extracted at the declared sizes
compare   alpha byte-identical PASS
          beta  byte-identical PASS
```

`lpunpack --partition=beta` also extracted a single named partition and
matched byte for byte.

Status: PASS for metadata parsing and extraction on a synthetic image.

The stock `super.img` has **not** been unpacked. That requires explicit
approval and is a separate step.

## 6. Usage

```bash
T=/tmp/opencode/aosp-lp-tools/bin

# metadata, read-only
$T/lpdump raw_super.img

# metadata for one slot
$T/lpdump --slot=0 raw_super.img

# extract every partition; the output directory must already exist
mkdir -p out
$T/lpunpack raw_super.img out

# extract one partition
$T/lpunpack --partition=product_a raw_super.img out
```

Important behaviour, verified against the tools:

- `lpdump` and `lpunpack` require an **unsparsed** image. Feeding the Android
  sparse `super.img` directly fails with
  `Logical partition metadata has invalid geometry magic signature`.
  Convert first with `simg2img`.
- `lpunpack` does not create the output directory. It fails with
  `open failed: <dir>/<name>.img: No such file or directory` if the directory
  is missing.
- `lpunpack` has no `--help` option; it prints usage on a missing argument and
  exits 64. That is upstream behaviour.
- `lpmake` sizes are plain byte counts; suffixes such as `16M` are rejected.

## 7. Limitations

- Binaries live in `/tmp` and disappear if the environment is reset. Rerun
  the script to rebuild; the source checkouts are pinned and verified.
- The build links against Ubuntu's `liblog.so.0` and `libprotobuf.so.32`.
  This is a host analysis tool, not a recovery binary; it never ships to the
  device.
- `lpmake` is built for completeness and to create test images. The project
  does not create a super image; TWRP runs on the stock partition layout.
- `lpdump` reads the current metadata. It does not validate AVB; use the
  vendored `avbtool` for that.
