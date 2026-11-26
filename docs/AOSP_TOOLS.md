# AOSP Tool Provenance

Two pinned AOSP tool sets are vendored under `tools/aosp/`. They replace the
broken Ubuntu `mkbootimg` package and provide AVB inspection that the
environment otherwise lacks.

No file was modified after download. Each directory carries a `SOURCE.txt`
with the upstream URL, tag, commit, per-file size, and SHA-256.

## 1. Pin

```text
Component:   AOSP system/tools/mkbootimg
Tag:         android-12.1.0_r27
Commit:      b7c1a63df33e6763d2482bc9d33007f67706d131
Files:       mkbootimg.py, unpack_bootimg.py, repack_bootimg.py
License:     Apache-2.0 (declared in Android.bp)

Component:   AOSP external/avb
Tag:         android-12.1.0_r27
Commit:      5ace2cf8e07d0807f6e92f649b400f1bd473e1ed
Files:       avbtool.py, LICENSE
License:     Apache-2.0
```

### Why `android-12.1.0_r27`

The project targets TWRP 12.1 on an Android 12 device. Vendoring an Android 14
`mkbootimg` would mix an unrelated tool generation into the project, which the
root policy forbids without compatibility evidence. The 12.1 pin keeps the
boot toolchain inside the target release family.

The stock device reports `os_version 12.0.0`. Both the 12.0.0 and 12.1.0
branches emit header v2, so this pin does not change the output format. This is
recorded as INFERRED for branch equivalence and VERIFIED for the produced
header.

### Why This Branch Fixes the Ubuntu Defect

The Ubuntu package fails because its `mkbootimg.py` imports
`gki.generate_gki_certificate` at module scope and the package omits the
module. The `android-12.1.0_r27` tree has no `gki/` directory at all:

```text
$ tree at b7c1a63d
blob mkbootimg.py
blob unpack_bootimg.py
blob repack_bootimg.py
blob Android.bp
...
```

All three scripts import only the Python standard library:

```text
mkbootimg.py      argparse, hashlib, os, struct, array, collections, re,
                  subprocess, tempfile
unpack_bootimg.py argparse, struct, os, shlex
repack_bootimg.py standard library only
avbtool.py        argparse, binascii, bisect, hashlib, json, math, os,
                  struct, subprocess, sys, tempfile, time
```

Consequence: no signing module, no key material, and no extra dependency is
required to repack a header v2 image.

Status: VERIFIED by reading the imports and by `py_compile` on every file.

## 2. Validation

### 2.1 Boot image round trip

A synthetic header v2 image was built from the documented AOSP layout, then
unpacked and repacked with the vendored tools.

```text
Reference image           75,776 bytes
unpack_bootimg            produced kernel, ramdisk, second, dtb and an
                          argument line
mkbootimg (repacked)      75,776 bytes
Byte differences          19 bytes, all inside the id field (offsets 577-595)
Components                kernel, ramdisk, second, dtb all byte-identical
Header fields             identical: version 2, page 2048, os 12.0.0,
                          patch 2023-09, board X663PROBE, cmdline preserved
Reproducibility           two consecutive repacks were byte-identical
```

The only difference from the hand-built fixture is the `id` field. The fixture
left it zero; `mkbootimg` computes the SHA-1 of the concatenated components and
writes it. That is correct behaviour, not a mismatch.

Status: PASS. Header fields and payloads round-trip exactly; output is
deterministic.

### 2.2 Argument compatibility

The vendored `unpack_bootimg --format mkbootimg` emitted:

```text
--header_version 2 --os_version 12.0.0 --os_patch_level 2023-09
--kernel ... --ramdisk ... --second ... --dtb ...
--pagesize 0x00000800 --base 0x00000000
--kernel_offset 0x00008000 --ramdisk_offset 0x01000000
--second_offset 0x00f00000 --tags_offset 0x00000100
--dtb_offset 0x0000000001f00000 --board X663PROBE
--cmdline 'probe cmdline from fixture'
```

The vendored `mkbootimg` accepted that argument line unchanged. Unpack and
repack therefore form a closed loop within one pinned version.

Status: PASS.

### 2.3 avbtool

```text
$ python3 tools/aosp/avb/avbtool.py version
avbtool 1.2.0

$ avbtool make_vbmeta_image --output probe_vbmeta.img \
    --algorithm NONE --flags 2 --padding_size 4096
-> 4096 bytes

$ avbtool info_image --image probe_vbmeta.img
Minimum libavb version: 1.0
Header Block: 256 bytes
Algorithm: NONE
Flags: 2
Release String: 'avbtool 1.2.0'
```

Status: PASS for creation and inspection.

## 3. Stock AVB Evidence

`avbtool info_image` was run read-only against the three stock vbmeta images.
Nothing was written and no key material is present in this repository.

### 3.1 `vbmeta.img`

```text
Algorithm:            SHA256_RSA2048
Flags:                0
Rollback Index:       0
Release String:       'avbtool 1.2.0'
Public key (sha1):    cdbb77177f731920bbe0a0f94f84d9038ae0617d
```

Descriptors:

| Type | Target | Detail |
|---|---|---|
| Chain Partition | `vbmeta_system` | rollback index location 2, key `fa41159a...` |
| Chain Partition | `vbmeta_vendor` | rollback index location 4, key `9577bc6c...` |
| Chain Partition | `boot` | rollback index location 3, key `9d808b09...` |
| Hash | `dtbo` | image size 49,472 bytes, sha256 digest |
| Hashtree | `system_ext` | image size 2,064,056,320 bytes, dm-verity v1 |

### 3.2 `vbmeta_system.img`

```text
Algorithm:            SHA256_RSA2048
Flags:                0
Public key (sha1):    fa41159a5d696abdef93176a07d0b0d001263f01
Release String:       'avbtool 1.2.0'
```

Hashtree descriptors include `product` at 3,292,041,216 bytes and `system` at
1,064,783,872 bytes, both dm-verity v1 with FEC.

### 3.3 `vbmeta_vendor.img`

```text
Algorithm:            SHA256_RSA2048
Flags:                0
Public key (sha1):    9577bc6c0772975ecce93c4d8a178662c728dadf
Release String:       'avbtool 1.2.0'
```

Hashtree descriptor: `vendor` at 965,390,336 bytes.

### 3.4 Findings

1. **AVB is enabled.** All three images carry `Flags: 0`, which means
   verification is not disabled. A modified `boot` image will not pass
   verification on a locked bootloader.
2. **`boot` is a separate chain partition** with its own key and rollback
   index location 3. Recovery-in-boot changes affect that chain.
3. **The release string matches.** The stock firmware was signed with
   `avbtool 1.2.0`, the same version vendored here.
4. **`dtbo` is padded.** Its hash descriptor records 49,472 bytes of payload,
   while the file is 8,388,608 bytes. Like `boot.img`, it is padded to the
   partition size.
5. **Security patch level is 2023-09-05** with build
   `SP1A.210812.016/230916V428` for system_ext and
   `230916V454` for dtbo and vendor.

Status: VERIFIED by direct parsing of the stock images.

Implication for the project: the AVB model must be handled explicitly in Stage
04. Options are disabling verification, re-signing with a project key, or
preserving the stock signing chain. This document records the evidence only;
no decision is made here.

## 4. Usage

The workspace is on a FUSE mount that does not honour the executable bit, so
every script is invoked through `python3`.

```bash
python3 tools/aosp/mkbootimg/unpack_bootimg.py \
  --boot_img <image> --out <dir> --format mkbootimg > args.txt

python3 tools/aosp/mkbootimg/mkbootimg.py $(cat args.txt) -o <output>

python3 tools/aosp/avb/avbtool.py info_image --image <vbmeta>
```

`repack_bootimg.py` imports selected ramdisk files from a source image into a
destination image. It has not been exercised and is UNVERIFIED.

## 5. Integrity

```bash
cd tools/aosp/mkbootimg && sha256sum -c \
  <(awk 'NF==3 && $1 ~ /^[0-9]+$/ {print $2"  "$3}' SOURCE.txt)
cd tools/aosp/avb && sha256sum -c \
  <(awk 'NF==3 && $1 ~ /^[0-9]+$/ {print $2"  "$3}' SOURCE.txt)
```

Both checks passed at commit time.

## 6. Limitations

- The vendored tools were validated on a synthetic image, not on the stock
  `boot.img`. Repacking the stock image is a separate, authorized step.
- `repack_bootimg.py` is unverified.
- The pin is a release tag, not a build-time manifest entry. TWRP's own build
  tree will still use its internal `mkbootimg`; these tools are for analysis
  and offline repack validation.
- No signing key is present. AVB signing is not possible with the vendored
  files alone.
