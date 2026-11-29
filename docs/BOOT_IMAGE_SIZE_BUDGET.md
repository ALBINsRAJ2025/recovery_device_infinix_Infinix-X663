# X663 Boot Image Size Budget

**Task:** TASK 16 — implementation blueprint
**Device:** Infinix Note 11 X663, MT6768 family, Android 12 / SDK 31
**Date:** 2026-11-29
**Status:** arithmetic VERIFIED from stock evidence; no image built

This budget distinguishes the physical partition, the unpadded `mkbootimg` output
(`original_image_size`), and the final AVB-padded file. Those are not the same
measurement.

## 1. Verified inputs

| Input | Exact value | Evidence |
|---|---:|---|
| `boot_a` GPT range | sectors 1,003,520–1,069,055 inclusive | `x663_stock_dump/sgdisk_mmcblk0.txt` row 28 |
| `boot_a` capacity | **33,554,432 B** | `(1,069,055 − 1,003,520 + 1) × 512` |
| LK fastboot `partition-size:boot_a` | `0x2000000` = 33,554,432 B | `x663_stock_dump/fastboot_bootloader_vars.txt` |
| fastbootd `partition-size:boot_a` | `0x2000000` | `x663_stock_dump/fastbootd_vars.txt` |
| Stock `boot.img` file size | **33,554,432 B** | `stat -c %s stock_firmware/boot.img` |
| Stock `original_image_size` | **27,183,104 B** | `firmware_extracted/01_boot/metadata/{offsets_and_signatures.txt,avb_info.txt}` |
| Header version / header size / page | 2 / 1,660 B / 2,048 B | `firmware_extracted/01_boot/metadata/header_fields.txt` |
| Kernel payload | 10,855,427 B | stock header; `out/kernel` |
| Stock compressed ramdisk | 16,201,880 B | stock header; `out/ramdisk` |
| Second bootloader | 0 B | stock header |
| Boot DTB-field payload | 119,464 B | stock header; `out/dtb` |
| vbmeta blob / offset | 1,600 B / 27,185,152 | `firmware_extracted/01_boot/metadata/avb_info.txt` |
| AVB footer magic offset | 33,554,368 = partition − 64 | `firmware_extracted/01_boot/metadata/offsets_and_signatures.txt` |

The DTB field contains a 119,464-byte DTBO container with one 119,400-byte entry;
it is not a newly compiled flat DTB. See
`firmware_extracted/02_dtbo/metadata/boot_dtb_layout.json`.

## 2. Packaging rules

Let `A(x,p)` round `x` up to a multiple of `p`. For a compressed recovery ramdisk
of `R` bytes:

```text
header_page = A(1660, 2048) = 2048
kernel_off  = 2048
ramdisk_off = A(kernel_off + 10855427, 2048) = 10858496
dtb_off(R)  = A(ramdisk_off + A(R, 2048), 2048)
original(R) = A(dtb_off(R) + 119464, 2048)
vbmeta_off  = A(original(R), 4096)
vbmeta_pad  = A(actual_vbmeta_blob_size, 4096)
required_content_end = vbmeta_off + vbmeta_pad + 4096
```

`vbmeta_pad` is the padded vbmeta block, and the last 4096 bytes are the padded
AVB footer block. The 64-byte `AVBf` structure sits at the end of that footer
block. The current stock vbmeta blob is 1,600 B, so its padded block is 4096 B.
If signing options change the blob size, `vbmeta_pad` must be recomputed.

`required_content_end` is the minimum capacity needed by the content. With a
fixed `--partition_size 33554432`, every successful non-sparse `add_hash_footer`
output is padded to **exactly 33,554,432 B**, not merely to an arbitrary size
below that ceiling.

These rules come from the vendored `tools/aosp/avb/avbtool.py` `add_hash_footer`
implementation (padding at lines 3477–3513), not from an estimated overhead.

## 3. Stock layout reproduced exactly

| Region | Offset | Payload | Aligned end / note |
|---|---:|---:|---|
| Header v2 | 0 | 1,660 B in a 2,048 B page | 2,048 |
| Kernel | 2,048 | 10,855,427 B | 10,858,496 after 1,021 B padding |
| Ramdisk | 10,858,496 | 16,201,880 B | 27,062,272 after 1,896 B padding |
| Second | 27,062,272 | 0 B | no additional page |
| DTB-field payload | 27,062,272 | 119,464 B | 27,183,104 after 1,368 B padding |
| `original_image_size` | — | — | **27,183,104** |
| vbmeta | 27,185,152 | 1,600 B | 2,048 B alignment gap after original |
| Padded vbmeta block | 27,185,152 | 4,096 B reserved | ends 27,189,248 |
| Padded footer block | 33,550,336 | 4,096 B reserved | ends 33,554,432 |
| `AVBf` magic | 33,554,368 | 64 B | final 64 B |

The final file is exactly the partition size because `avbtool` inserts a
`DONT_CARE` region before the footer block.

## 4. Maximum sizes

### 4.1 Exact aligned physical-layout ceiling for the current vbmeta shape

The largest ramdisk satisfying the physical layout formula above with a 1,600 B
vbmeta blob is:

| Quantity | Exact value |
|---|---:|
| Compressed ramdisk `R` | **22,566,912 B** |
| `dtb_off` | 33,425,408 |
| `original_image_size` | 33,546,240 |
| vbmeta offset | 33,546,240 |
| Padded vbmeta + padded footer | 8,192 B |
| Final file | 33,554,432 B |
| Remaining slack after footer block | **0 B** |

The next byte of ramdisk changes page alignment and exceeds the partition. This
zero-slack physical ceiling is **not** an implementation target.

It is also **not** an `add_hash_footer` acceptance ceiling. Vendored `avbtool`
reserves a generic `MAX_VBMETA_SIZE + MAX_FOOTER_SIZE = 65,536 + 4,096 =
69,632 B` before it considers the actual vbmeta shape. It therefore rejects
`original_image_size > 33,484,800 B` (`avbtool.py` lines 2180–2181 and
3380–3388, rejection at 3422–3426). The physical row exceeds that generic gate
by 61,440 B. Under the same component layout:

```text
largest ramdisk accepted by the generic gate = 22,505,472 B
```

A generated-copy boundary test must show 22,505,472 B accepted and 22,505,473 B
rejected before AVB packaging. The selected build applies the same generic
69,632 B allowance through `get-hash-image-max-size`.

### 4.2 Conservative engineering ceiling

The implementation shall reserve 1 MiB between `original_image_size` and the
physical partition end:

| Quantity | Limit |
|---|---:|
| Maximum allowed `original_image_size` | **32,505,856 B (31 MiB)** |
| Maximum allowed compressed recovery ramdisk | **21,526,528 B** |
| Final AVB-padded file | **exactly 33,554,432 B on success** |
| Slack after padded vbmeta and footer at those limits | **1,040,384 B** |

`BOARD_RECOVERYIMAGE_MAX_RAMDISK_SIZE := 21526528` is the early gate. A second
post-packaging gate must reject `original_image_size > 32505856` and any final
file larger than 33,554,432 B. It must never truncate, drop a component, or pad
past the partition to make a build pass.

### 4.3 Correction to the earlier budget

The Task 14 figure `22,575,829 B` is not safe. At that ramdisk size:

```text
dtb_off                    33,435,648
original_image_size        33,556,480
vbmeta offset              33,558,528
padded vbmeta + footer     8,192
required final end         33,566,720
partition capacity         33,554,432
overflow                   12,288 B
```

The earlier figure omitted component/AVB alignment and treated the 1,600-byte
vbmeta blob and 64-byte footer structure as the complete reserved regions.

## 5. Headroom relative to stock

| Comparison | Bytes |
|---|---:|
| Partition minus stock `original_image_size` | 6,371,328 |
| Stock slack after padded vbmeta and footer | 6,361,088 |
| Conservative cap minus stock `original_image_size` | 5,322,752 |
| Conservative ramdisk cap minus stock ramdisk | 5,324,648 |

The small difference between the last two rows is alignment. A larger TWRP
ramdisk may consume the conservative growth allowance, but its actual compressed
size must be measured; uncompressed staging size is not the flash size.

## 6. What must remain in `boot.img`

| Component | Why it must remain |
|---|---|
| Stock compressed kernel, byte-identical, SHA-256 `2a9dc96352c99a9462935f0024b53696a3f087320596a412125a41a997be72c5` | supplies built-in eMMC, ext4/f2fs, display, touch, USB, dm and TEE drivers; no kernel source exists |
| Stock 119,464 B DTB-field payload, SHA-256 `6265c98f0439f053e1b27358d937b9e432f2f38fad93fcae8b2846861a750815` | preserves the boot DTB arrangement; LK still applies the separate `dtbo_a` overlay |
| Complete TWRP bootstrap ramdisk | `init`, `ueventd`, linker configuration, SELinux policy/contexts, recovery fstab, TWRP and all of its shared-library closure, USB/ADB/fastboot support, UI assets, storage tools and non-fatal resource-mount logic must work with no resource partition |
| Header v2 fields and stock addresses | LK compatibility: kernel `0x40080000`, ramdisk `0x47c80000`, tags/DTB `0x4bc80000`, page 2048, board `CY-X663-H6915` |
| AVB metadata chosen explicitly in the implementation blueprint | a repacked image cannot retain the stock boot digest; the new descriptor must be deliberate and accurately reported |

The separate `dtbo_a` partition remains unchanged. No kernel module, fstab, init
rc, ueventd rule, linker configuration, SELinux policy, TWRP shared library, or
TWRP UI asset may be moved to `/resource` to satisfy the budget.

## 7. Static validation commands for a future build

```text
stat -c %s out/target/product/X663/boot.img
mkdir -p work/boot-image-validation
python3 tools/aosp/mkbootimg/unpack_bootimg.py \
  --boot_img out/target/product/X663/boot.img \
  --out work/boot-image-validation
python3 tools/aosp/avb/avbtool.py info_image --image out/target/product/X663/boot.img
python3 tools/aosp/avb/avbtool.py verify_image --image out/target/product/X663/boot.img --key <selected-test-public-key>
sha256sum out/target/product/X663/kernel out/target/product/X663/dtb.img
```

The explicit `--out` prevents the unpacker's default `out/` directory from
overwriting the existing generated stock comparison payloads. Boundary tests
must also prove that 22,505,472 B passes the generic AVB gate and 22,505,473 B
fails before packaging.

Acceptance requires:

1. Compressed recovery ramdisk ≤ 21,526,528 B.
2. `original_image_size` ≤ 32,505,856 B.
3. Final image is exactly 33,554,432 B when fixed-partition AVB packaging is
   selected, and is never larger.
4. Header v2, page 2048, stock addresses, board and command line.
5. Kernel and DTB payload hashes equal the values above.
6. `AVBf` is at `image_size − 64`; the descriptor and key choice are recorded.

Current status: **PASS** for source arithmetic and stock-layout reproduction;
**BLOCKED** for a future TWRP build because no image has been generated.
