# X663 Stock Boot Image Forensics

Read-only analysis of the Infinix Note 11 X663 (MT6768) stock `boot.img`.
No image was repacked, replaced, or modified.

```text
Source:        stock_firmware/boot.img
SHA-256:       a4d6e3b7393304c7886ff12c29db63bf76e6198827c8c9933876454d973dc150
File size:     33,554,432 bytes (32 MiB, exactly the boot partition)
Payload size: 27,183,104 bytes (AVB original_image_size)
Analysis date: 2026-11-27
```

Tooling: vendored AOSP `unpack_bootimg` (`android-12.1.0_r27`,
`tools/aosp/mkbootimg/`), vendored `avbtool` 1.2.0, `mkdtboimg.py`,
`gzip`, `cpio`, `dtc`, `readelf`, `file(1)`, `python3`.

## 1. Source Verification

| Check | Value | Method |
|---|---|---|
| Path exists | `stock_firmware/boot.img` | `ls -l` |
| Size | 33,554,432 bytes | `stat` |
| SHA-256 before | `a4d6e3b7...973dc150` | `sha256sum` |
| SHA-256 after | `a4d6e3b7...973dc150` | `sha256sum` |
| Modification | none | hash unchanged |

The source file was opened read-only by every tool. All extraction output was
written outside `stock_firmware/`.

## 2. Pre-Extraction Inspection

```text
$ file stock_firmware/boot.img
Android bootimg, kernel (gzip), ramdisk (gzip), page size: 2048, ...
```

```text
Offset 0:   41 4e 44 52 4f 49 44 21   "ANDROID!" magic
Offset 40:  02 00 00 00               header_version = 2
Last 64:    41 56 42 66               "AVBf" footer
```

The image was parsed before any extraction: header fields, component sizes,
page alignment, and the AVB footer were read first. Extraction then copied
exactly the byte ranges the header declares.

## 3. Boot Header

Source: `unpack_bootimg --format=info` and a direct `struct.unpack` of the
1,660-byte header.

| Field | Value | Header offset |
|---|---|---|
| Magic | `ANDROID!` | 0 |
| Kernel size | 10,855,427 | 8 |
| Kernel load address | `0x40080000` | 12 |
| Ramdisk size | 16,201,880 | 16 |
| Ramdisk load address | `0x47c80000` | 20 |
| Second stage size | 0 | 24 |
| Second stage address | `0x00000000` | 28 |
| Tags address | `0x4bc80000` | 32 |
| Page size | 2,048 | 36 |
| **Header version** | **2** | 40 |
| OS version word | `0x18000179` | 44 |
| OS version | 12.0.0 | word >> 11 |
| OS patch level | 2023-09 | word & 0x7FF |
| Product name | `CY-X663-H6915` | 48 |
| Command line | `bootopt=64S3,32N2,64N2 buildvariant=user` | 64 |
| ID (hash) | 32 bytes, not validated here | 576 |
| Extra command line | empty | 608 |
| Header size | 1,660 | 1644 |
| DTB size | 119,464 | 1648 |
| DTB address | `0x4bc80000` | 1652 |

Verification: every field was printed twice, once by the AOSP tool and once by
a direct little-endian unpack, and the values agree.

The header is version 2. This is confirmed by the version field and by the
presence of the v2-only `dtb_size`/`dtb_addr` fields at offsets 1648/1652.

## 4. Components

| Component | Stored size | Compression | SHA-256 (stored bytes) |
|---|---:|---|---|
| Kernel | 10,855,427 | gzip (`1f 8b`) | `2a9dc963...7be72c5` |
| Ramdisk | 16,201,880 | gzip (`1f 8b`) | `b95016cc...7c9088b` |
| DTB section | 119,464 | none (DTBO table) | `6265c98f...a750815` |
| Second stage | 0 | — | — |

Kernel decompresses to 25,264,128 bytes; the ramdisk decompresses to
33,738,240 bytes. Both gzip streams pass `gzip -t`.

## 5. Offsets and Image Size

Computed from the header and page size, then confirmed by reading the magic at
each computed offset.

| Region | Start | End (exclusive) | Size |
|---|---:|---:|---:|
| Header | 0 | 2,048 | 1,660 used, 388 pad |
| Kernel | 2,048 | 10,857,475 | 10,855,427 |
| Kernel padding | 10,857,475 | 10,858,496 | 1,021 |
| Ramdisk | 10,858,496 | 27,060,376 | 16,201,880 |
| Ramdisk padding | 27,060,376 | 27,062,272 | 1,896 |
| DTB (DTBO table) | 27,062,272 | 27,181,736 | 119,464 |
| DTB padding | 27,181,736 | 27,183,104 | 1,368 |
| Gap before vbmeta | 27,183,104 | 27,185,152 | 2,048 |
| AVB vbmeta blob | 27,185,152 | 27,186,752 | 1,600 |
| Tail padding | 27,186,752 | 33,554,368 | 6,367,616 |
| AVB footer | 33,554,368 | 33,554,432 | 64 |

Signature check at each computed offset:

```text
2048      1f 8b          gzip kernel
10858496  1f 8b          gzip ramdisk
27062272  d7 b7 ab 1e    DTBO table magic
27185152  41 56 42 30    "AVB0" embedded vbmeta
33554368  41 56 42 66    "AVBf" footer
```

Note: the 2,048-byte gap between the aligned image end (27,183,104) and the
vbmeta blob (27,185,152) is part of the AVB layout, not payload.

## 6. Kernel

```text
Stored:            gzip, 10,855,427 bytes
Decompressed:      25,264,128 bytes
Format:            Linux kernel ARM64 boot executable Image, little-endian, 4K pages
Magic at 0x38:     41 52 4d 64  ("ARMd", 0x644d5241)
text_offset:       0x80000
image_size:        32,182,272 bytes (includes BSS beyond the file)
flags:             0x0000000a
Load address:      0x40080000 (header kernel_addr)
```

Version string (from `strings kernel/Image`):

```text
Linux version 4.19.191-g20c2dd72f5fd-dirty (nobody@android-build)
(Android (6443078 based on r383902) clang version 11.0.1, LLD 11.0.1)
#1 SMP PREEMPT Sat Sep 16 00:43:32 CST 2023
```

The device `dmesg.txt` in `x663_stock_dump/` reports the same
`4.19.191-g20c2dd72f5fd-dirty` string.

## 7. Ramdisk

```text
Stored:            gzip, 16,201,880 bytes
Uncompressed:      33,738,240 bytes
Archive format:    cpio "newc" (magic 070701)
Entries:           459
  directory entries: 41
  regular files:     213
  symlinks:          205
```

The ramdisk root is the recovery root filesystem. Top-level entries include:

```text
init -> /system/bin/init        system/     first_stage_ramdisk/
bin  -> /system/bin             etc -> /system/etc
default.prop -> prop.default    d -> /sys/kernel/debug
init.recovery.mt6768.rc         prop.default     sepolicy
plat_file_contexts              plat_property_contexts
vendor_file_contexts            vendor_property_contexts
system_ext_file_contexts        system_ext_property_contexts
res/                            lib/             debug_ramdisk/
```

`/init` is a symlink to `/system/bin/init` (2,000,288 bytes, mode 755).
`/bin` and `/etc` are symlinks into `/system`. This is the Android 12
recovery-ramdisk layout, not a plain first-stage initramfs.

The ramdisk also contains `first_stage_ramdisk/`, which is the normal-boot
first stage:

```text
first_stage_ramdisk/fstab.mt6768              3,897 bytes
first_stage_ramdisk/system/bin/e2fsck         841,768 bytes
first_stage_ramdisk/system/bin/snapuserd      856,584 bytes
```

## 8. DTB Section

The DTB section is a DTBO table, not a bare FDT:

```text
magic             d7b7ab1e
total_size        119,464
header_size       32
dt_entry_size     32
dt_entry_count    1
page_size         2,048
version           0
entry[0]          dt_size 119,400, dt_offset 64, id 0, rev 0
```

Entry 0 is an FDT (`d00dfeed`, 119,400 bytes) and decompiles with `dtc` to
4,990 lines of DTS.

```text
model       = "MT6768"
compatible  = "mediatek,MT6768"
CPUs        = 8 nodes: 2 x arm,cortex-a75 + 6 x arm,cortex-a55
memory      = <0x00 0x40000000 0x00 0x3e605000>
```

The `/chosen` node carries a second command line used by the kernel:

```text
console=tty0 console=ttyS0,921600n1 root=/dev/ram vmalloc=400M
slub_debug=OFZPU swiotlb=noforce cgroup.memory=nosocket,nokmem
firmware_class.path=/vendor/firmware page_owner=on loop.max_part=7
```

So there are two command lines to preserve: the boot header `cmdline`
(`bootopt=64S3,32N2,64N2 buildvariant=user`) and the DTB `/chosen/bootargs`.
They are different strings with different consumers.

## 9. Recovery Inside boot.img — VERIFIED

The scatter file declares no `recovery` partition:

```text
$ grep -oP 'partition_name:\s*\K\S+' stock_firmware/MT6768_Android_scatter.txt
... boot_a boot_b vendor_boot_a vendor_boot_b dtbo_a dtbo_b ...
```

Recovery is in the boot ramdisk. Evidence, each checked directly:

| Evidence | Value | Method |
|---|---|---|
| Recovery binary | `system/bin/recovery`, 1,854,904 B, mode 755 | `find`, `stat` |
| Recovery init | `system/etc/init/hw/init.rc` defines `service recovery` | file read |
| Recovery fstab | `system/etc/recovery.fstab`, 3,897 B, 42 entries | file read |
| Recovery UI | `system/lib64/librecovery_ui.so` (330,016 B) | `ls` |
| Recovery UI ext | `system/lib64/librecovery_ui_ext.so` (11,288 B) | `ls` |
| Recovery images | `res/images/`, 93 PNG files | `ls` |
| Sideload | `system/bin/minadbd`, `update_engine_sideload` | `ls` |
| Fastbootd | `system/bin/fastbootd` | `ls` |
| MTK recovery rc | `init.recovery.mt6768.rc` | file read |
| No recovery partition | scatter list above | `grep` |

The recovery init.rc is the AOSP `bootable/recovery/etc/init.rc` shape:

```text
import /init.recovery.${ro.hardware}.rc

service ueventd  /system/bin/ueventd
service charger  /system/bin/charger
service recovery /system/bin/recovery
    socket recovery stream 422 system system
    seclabel u:r:recovery:s0
service adbd /system/bin/adbd --root_seclabel=u:r:su:s0 --device_banner=recovery
service fastbootd /system/bin/fastbootd
```

`ro.hardware` is `mt6768` on the device (`x663_stock_dump/getprop.txt`), so
`import /init.recovery.${ro.hardware}.rc` resolves to the file present in the
ramdisk.

How normal boot still works: the same ramdisk also carries
`first_stage_ramdisk/`, and the bootloader sets `ro.boot.force_normal_boot=1`
on a normal boot (observed in `getprop.txt`). First-stage init then mounts the
logical partitions, switches root to `/system`, and the system init.rc
(61,310 bytes, 1,427 lines, no recovery service) runs instead. Recovery boot
does not set that flag, so the ramdisk recovery init.rc is used.

Status: VERIFIED by file presence, init.rc contents, and device properties.

## 10. Init and rc Files

| File | Bytes | Role |
|---|---:|---|
| `system/etc/init/hw/init.rc` | 6,003 | Recovery init: ueventd, charger, recovery, adbd, fastbootd |
| `init.recovery.mt6768.rc` | 846 | MTK recovery setup: USB mode, adbd, preloader symlinks |
| `system/etc/init/mtk-plpath-utils.rc` | 1,398 | Preloader/bootloader symlinks, oneshot helper |
| `system/etc/init/snapuserd.rc` | 178 | Virtual A/B snapshot merge service |
| `system/etc/ueventd.rc` | 3,264 | Device node rules, imports vendor/odm ueventd |
| `system/etc/init.emmctest.rc` | 6,810 | MTK eMMC test mode |
| `system/etc/init.memtester.rc` | 6,806 | MTK memory test mode |

`init.recovery.mt6768.rc` command set (comments removed):

```text
on init
    setprop sys.usb.configfs 1
    setprop sys.usb.ffs.aio_compat 0

on fs && property:ro.debuggable=0
    write /sys/class/udc/musb-hdrc/device/cmode 2
    start adbd

on post-fs
    symlink /dev/block/sda /dev/block/mmcblk0boot0
    symlink /dev/block/sdb /dev/block/mmcblk0boot1
    symlink /dev/block/mmcblk0boot0 /dev/block/platform/bootdevice/by-name/preloader_a
    symlink /dev/block/mmcblk0boot1 /dev/block/platform/bootdevice/by-name/preloader_b
    symlink /dev/block/mmcblk0boot0 /dev/block/by-name/preloader_a
    symlink /dev/block/mmcblk0boot1 /dev/block/by-name/preloader_b

    exec u:r:update_engine:s0 root root -- /system/bin/mtk_plpath_utils
```

The recovery init.rc actions:

```text
on early-init   restorecon /postinstall; copy ld.config.txt; start ueventd
on init         export ANDROID_ROOT/DATA; symlinks for stdin/stdout/stderr,
                /bin, /etc; mkdir /sdcard /system /data /cache /sideload
                /mnt/system; mount tmpfs /tmp
on boot         ifup lo; class_start default
on late-init    trigger early-fs, fs, post-fs, post-fs-data,
                firmware_mounts_complete, early-boot, boot
```

## 11. fstab References

Two fstab paths exist in the ramdisk:

```text
first_stage_ramdisk/fstab.mt6768   3,897 B   normal-boot first stage
system/etc/recovery.fstab          3,897 B   recovery
```

Finding: the two files are byte-identical.

```text
sha256 5b41970d82f8acc5331e2a79334d7ae0b82c09f53edf5fac590bb1a5667a7fe9
```

The device dump contains the same file (`x663_stock_dump/fstabs/fstab.mt6768`),
also with SHA-256 `5b41970d...`.

Content, 42 entries:

```text
system     /system     ext4  ro  wait,slotselect,avb=vbmeta_system,logical,
                                first_stage_mount,avb_keys=/avb/*-gsi.avbpubkey
vendor     /vendor     ext4  ro  wait,slotselect,avb,logical,first_stage_mount
product    /product    ext4  ro  wait,slotselect,avb,logical,first_stage_mount
system_ext /system_ext ext4  ro  wait,slotselect,avb,logical,first_stage_mount
md_udc     /metadata   ext4      wait,check,formattable,first_stage_mount
userdata   /data       f2fs      fileencryption=aes-256-xts:aes-256-cts:v2,
                                keydirectory=/metadata/vold/metadata_encryption
tranfs     /tranfs     ext4      wait,check,formattable,nofail,first_stage_mount
protect1/2, nvdata, nvcfg, persist    ext4  formattable
frp, nvram, proinfo, lk, lk2, misc, para, boot, vbmeta*,
logo, expdb, seccfg, tee1/2, scp1/2, sspm_1/2, md1img,
md1dsp, gz1/2, spmfw, boot_para, dtbo, otp, vbmeta          emmc
```

Implication: recovery sees the same partition table and the same
`by-name` paths as first-stage init. There is no separate recovery-only mount
policy on this device.

## 12. SELinux Configuration

| File | Bytes |
|---|---:|
| `sepolicy` | 1,134,993 |
| `plat_file_contexts` | 40,309 |
| `plat_property_contexts` | 75,578 |
| `vendor_file_contexts` | 93,362 |
| `vendor_property_contexts` | 46,216 |
| `system_ext_file_contexts` | 3,796 |
| `system_ext_property_contexts` | 13,754 |
| `odm_file_contexts` | 0 |
| `odm_property_contexts` | 0 |
| `product_file_contexts` | 0 |
| `product_property_contexts` | 0 |

`sepolicy` is a precompiled binary policy. It contains the `recovery` and
`snapuserd` type names (`strings sepolicy`). `plat_file_contexts` has no
explicit entry for `/system/bin/recovery`; the process domain is set by the
`seclabel u:r:recovery:s0` line in init.rc, and `/dev/socket/recovery` is
labeled `recovery_socket`.

The ramdisk `plat_file_contexts` and `plat_property_contexts` are identical to
the device copies in `x663_stock_dump/etc_selinux/` (same SHA-256).

## 13. Kernel Modules

```text
lib/modules/      exists, empty
*.ko in ramdisk   0
```

The boot ramdisk ships no kernel modules. Modules are loaded from the vendor
side (`vendor_dlkm` / `vendor`) by vendor init scripts, which are present in
the device dump (`etc_init/vendor/...` referencing `.ko` files). For recovery
work this means the boot image alone is not a module source; modules must come
from the vendor partitions.

Status: VERIFIED (empty directory and zero `.ko` files).

## 14. Hardware Initialization Requirements

From the rc files and the ramdisk layout:

- `ueventd` runs first and imports `/vendor/etc/ueventd.rc` and
  `/odm/etc/ueventd.rc`; firmware search paths are `/etc/firmware/`,
  `/odm/firmware/`, `/vendor/firmware/`, `/firmware/image/`.
- `mtk_plpath_utils` creates the preloader and bootloader aliases:
  `preloader_a/b`, `preloader_raw_a/b`, `bootloader1/2`.
- `snapuserd` is required for virtual A/B snapshot merge
  (`ro.virtual_ab.enabled=true`).
- `first_stage_ramdisk/system/bin/e2fsck` and `snapuserd` are staged for the
  normal-boot first stage.
- `charger` and `adbd` are started by the recovery init.rc; USB configfs is
  enabled in `init.recovery.mt6768.rc`.
- `res/images/` provides the stock recovery UI assets (93 PNGs).

The recovery init.rc uses `ifup lo`, tmpfs on `/tmp`, and the standard
`/dev/socket/recovery` socket.

## 15. Libraries and Executables Present

`system/bin` has 210 entries: 23 regular executables and 187 symlinks
(174 to `toybox`, 6 to `toolbox`, 3 `mkfs.ext*` to `mke2fs`, 2 to `ziptool`,
`linker_asan64` to `linker64`, and `ueventd` to `init`).

Regular executables:

```text
adbd 2,104,192          charger 74,688           e2fsdroid 28,800
emmc_test 110,976       fastbootd 1,240,096      init 2,000,288
linker64 1,784,360      make_f2fs 119,616        memtester 98,280
minadbd 202,792         mke2fs 70,584            mtk_plpath_utils 54,920
reboot 11,064           recovery 1,854,904       sh 307,688
sload_f2fs 249,064      snapuserd 856,584        toolbox 122,864
toybox 494,736          tran_ehr 28,464          update_engine_sideload 2,223,160
watchdogd 15,776        ziptool 28,640
```

`system/lib64` has 64 shared libraries plus `hw/` with four MTK HAL
implementations:

```text
android.hardware.boot@1.0-impl-1.2-mtkimpl.so
android.hardware.fastboot@1.0-impl-mtk.so
android.hardware.health@2.0-impl-2.1.so
android.hardware.health@2.0-impl-default.so
```

Dependency check on the recovery binary: all 26 `NEEDED` libraries resolve
inside `system/lib64` (`readelf -d` cross-checked with `test -e`). No missing
library.

## 16. Boot Image Signature and Footer

AVB footer (`AVBf`, version 1.0) at 33,554,368:

```text
original_image_size  27,183,104
vbmeta_offset        27,185,152
vbmeta_size          1,600
```

Embedded vbmeta (`AVB0`) at 27,185,152:

```text
Algorithm            SHA256_RSA2048
Flags                0  (verification enabled)
Rollback Index       0
Rollback Index Loc.  0
Release String       'avbtool 1.2.0'
Public key SHA-1     9d808b0995768d0677fccb1efcddb7cf9e153d99
Descriptor           hash, partition "boot", image 27,183,104
Salt                 768a0ac9afda0b4dd89908a0087239c34fce85bc3fcacea459abd288a4853152
Digest               efdc34d554d5ee814706c28aeade57d8864d642e326db3608b254fc5fd80e54e
```

Digest recomputed independently:

```text
sha256(salt || boot.img[0:27183104]) = efdc34d554d5ee81...fd80e54e  MATCH
```

The signing key SHA-1 is the same key that `vbmeta.img` lists for the `boot`
chain partition (location 3), so the image is the one the stock AVB chain
signed.

Observed inconsistency, recorded without interpretation: the vbmeta property
`com.android.build.boot.security_patch` is `2019-06-06`, while the boot header
`os_patch_level` is `2023-09` and the build fingerprint is `230916V454`.

## 17. Comparison With x663_stock_dump

| Item | boot.img | Device dump | Result |
|---|---|---|---|
| Kernel version | 4.19.191-g20c2dd72f5fd-dirty | same | MATCH |
| fstab.mt6768 | `5b41970d...` | `5b41970d...` | IDENTICAL |
| plat_file_contexts | `b23fc3fd...` | `b23fc3fd...` | IDENTICAL |
| plat_property_contexts | `e46086d6...` | `e46086d6...` | IDENTICAL |
| init.rc | 6,003 B recovery init | 61,310 B system init | DIFFERENT BY DESIGN |
| ro.boot.hardware | `mt6768` (rc filename) | `mt6768` | MATCH |
| ro.boot.force_normal_boot | — | `1` | normal boot path |
| ro.boot.mode | — | `normal` | normal boot path |
| ro.boot.slot_suffix | — | `_a` | slot A |
| ro.bootimage fingerprint | `230916V454` | `230916V454` | MATCH |
| vendor fingerprint | `230916V454` | `230916V454` | MATCH |
| system fingerprint | — | `230916V428` | newer OTA |
| build fingerprint | — | `230918V670` | newer OTA |
| ro.build.product | `x663_h6915` | `tssi_64_infinix` | build target vs product name |
| / mount | — | `/dev/block/dm-4 ext4 ro` | logical system |
| /data mount | f2fs in fstab | `/dev/block/dm-8 f2fs` | MATCH |
| recovery.fstab | present in ramdisk | not captured | recovery-only file |

The device dump was taken from a newer system build (`V670`) but the boot and
vendor images match the stock package (`V454`). The kernel string and
`ro.bootimage.build.fingerprint` both confirm that the analyzed `boot.img`
corresponds to the device's boot partition.

`stock_firmware/installed-files-ramdisk.txt` lists `/ramdisk/init` as
2,557,232 bytes; the actual ramdisk `/init` is a symlink to
`/system/bin/init` (2,000,288 bytes). The listed `build.prop` size
(971 bytes) does match. The install list is a build intermediate, not the
final cpio.

## 18. Original Image Size

```text
Header page                 2,048
Kernel                 10,855,427
Kernel padding              1,021
Ramdisk                16,201,880
Ramdisk padding             1,896
DTB                       119,464
DTB padding                 1,368
------------------------------
AVB original_image_size 27,183,104

Partition / file size   33,554,432
Padding to partition     6,371,328
AVB footer offset       33,554,368
```

The actual original image size is **27,183,104 bytes**. The file is
33,554,432 bytes because the boot partition is exactly 32 MiB and the AVB
footer must sit at the end of the partition.

## 19. Extraction Output

```text
firmware_extracted/01_boot/
  kernel/kernel.gz      10,855,427 B  sha256 2a9dc963...7be72c5
  kernel/Image          25,264,128 B  sha256 6828431b...5918d1
  ramdisk/              213 files, 205 symlinks, 42 dirs
  dtb/dtb                  119,464 B  sha256 6265c98f...a750815
  dtb/entry0.dtb           119,400 B  sha256 5dbaf472...7d2d2c
  dtb/entry0.dts             4,990 lines
  metadata/             header, offsets, AVB, manifests, comparison
```

The ramdisk was extracted with `cpio -idm --no-absolute-filenames`, which
preserves modes and symlinks. Verified counts through the workspace path:
205 symlinks, 213 files, 42 directories, `system/bin/recovery` mode 755.

Filesystem note: the workspace (`/storage/emulated/0/twrp_x663`) is an Android
FUSE mount that refuses symlink creation, refuses hard links, and ignores
`chmod`. The authoritative tree therefore lives on ext4 at
`/tmp/opencode/01_boot`, and `firmware_extracted/01_boot` is a bind mount of
it. `metadata/extraction_notes.txt` records the mount command and the
verification counts. The extraction area is excluded from Git.

## 20. Non-Actions

```text
No repack.                No replacement boot.img generated.
No kernel modification.   No ramdisk modification.
No source file changed.   No partition flashed, mounted, or booted.
```

Only `stock_firmware/boot.img` was read. Its SHA-256 is unchanged.

## 21. Verification Status

```text
Header version 2                      VERIFIED (field + v2-only fields)
Page size 2048                        VERIFIED
Header size 1660                      VERIFIED
Kernel size / compression             VERIFIED (gzip, decompressed, ARMd magic)
Ramdisk size / compression            VERIFIED (gzip, cpio newc, 459 entries)
Kernel / ramdisk load addresses       VERIFIED (header fields)
Tags address                          VERIFIED (header field)
DTB placement (DTBO table in boot)    VERIFIED (magic + entry parse + dtc)
Kernel command line                   VERIFIED (header and DTB /chosen)
Boot image offsets                    VERIFIED (signature at each offset)
Recovery inside boot.img              VERIFIED (10 independent artifacts)
Existing ramdisk initialization       VERIFIED (rc files read)
Boot image signature and footer       VERIFIED (footer, vbmeta, digest match)
Original image size 27,183,104        VERIFIED (header arithmetic + footer)
Device comparison                     VERIFIED for the listed items
Kernel modules in boot ramdisk        VERIFIED ABSENT
SELinux recovery domain               VERIFIED PRESENT (strings in sepolicy)
```

No part of this analysis required or performed an image rebuild.
