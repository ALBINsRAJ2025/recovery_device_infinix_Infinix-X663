# `vendor_boot` as a Custom EXT4 Resource Partition — Feasibility

**Device:** Infinix X663 (MT6768), project `x663_h6915`
**Task:** TASK 08 — decide whether the unused `vendor_boot` partition can hold a custom raw EXT4 recovery-resource filesystem.
**Layout evidence:** `docs/PARTITION_LAYOUT_ANALYSIS.md`
**Date:** 2026-11-27

No partition was written, formatted, or flashed. No filesystem image was generated.

---

## 0. Verdict

**FEASIBLE — INFERRED, with conditions.**

The X663 `vendor_boot_a` partition is a real, kernel-enumerated, 67,108,864-byte (64 MiB) raw partition that no packaged stock component mounts or updates, and that no packaged or live vbmeta image describes. The stock boot image uses header version 2, so the bootloader does not need a standard Android `vendor_boot` image. The stock firmware package contains no `vendor_boot.img`, and the scatter marks both slots `is_download: false`, `is_upgradable: false`.

The verdict is INFERRED rather than VERIFIED because:

- the current raw contents of the partition are not in the dump;
- no write, format, mount, or boot test was performed on hardware.

The earlier live-vbmeta unknown is resolved: TASK 09 reconstructed the live set and proved it byte-identical to the packaged set (`docs/AVB_BOOT_CHAIN_ANALYSIS.md`).

The conditions that make the design safe are listed in section 9. The physical test is BLOCKED until the user authorises flashing and provides a recovery path.

---

## 1. Question

Can the `vendor_boot` partition be repurposed as a custom raw EXT4 filesystem that carries recovery resources, without breaking the boot chain, AVB, or the stock system?

Sub-questions:

1. Does the partition exist with a known, stable geometry?
2. Does the kernel enumerate it and expose a block device in recovery?
3. Does the kernel support EXT4 on a raw partition?
4. Does the bootloader require a standard Android `vendor_boot` image?
5. Is the partition covered by AVB or another integrity mechanism?
6. Does any stock component mount, read, or update it?
7. What happens on OTA, factory flash, or slot switch?

---

## 2. Standard Android `vendor_boot` semantics vs the X663

### 2.1 Standard semantics

`vendor_boot` was introduced with Android 11 boot header version 3 (and extended in version 4). On a standard GKI device:

- `boot.img` (header v3/v4) carries the generic kernel and the generic ramdisk.
- `vendor_boot.img` carries the vendor ramdisk, the vendor DTB, and the vendor bootconfig.
- The bootloader loads both images and passes their ramdisk sections to the kernel.
- `vendor_boot` normally has an AVB hash or hashtree descriptor and is updated by OTA.

### 2.2 What the X663 actually has

| Evidence | Value | Class |
|---|---|---|
| Stock boot header version | 2 (`docs/BOOT_IMAGE_FORENSICS.md`) | VERIFIED |
| Kernel location | inside `boot.img` | VERIFIED |
| Combined normal/recovery ramdisk | inside `boot.img` (16,201,880 bytes) | VERIFIED |
| DTB | inside `boot.img` (`dtb_size` 119,464) | VERIFIED |
| `vendor_boot.img` in stock package | absent | VERIFIED |
| Scatter `vendor_boot_a` / `_b` `file_name` | `NONE` | VERIFIED |
| Scatter `is_download` | `false` | VERIFIED |
| Scatter `is_upgradable` | `false` | VERIFIED |
| Stock fstab entry | none | VERIFIED |
| Stock recovery init entry | none (only a SELinux label) | VERIFIED |

The X663 is a header-v2 device. Its entire boot payload is in `boot.img`. The `vendor_boot` partition is a layout artifact inherited from the MT6768 reference layout; it is not part of the boot flow.

The LK bootloader does contain `vendor_boot` decode code:

```text
vendor_boot image is NULL
invalid vendor_boot image version (vendorbootimg_decap)
invalid vendorboot image header v4
invalid vendorboot image header v3
```

Those strings are evidence that LK *can* decode a header-v3/v4 `vendor_boot`. They are not evidence that it does so for a header-v2 `boot.img`. The device boots today with no `vendor_boot` payload in the firmware package, which is practical evidence that the partition is not required in this configuration.

---

## 3. Partition geometry

### 3.1 Exact geometry

| Field | `vendor_boot_a` | `vendor_boot_b` |
|---|---:|---:|
| GPT index | 29 | 42 |
| Start sector | 1,069,056 | 1,773,568 |
| End sector | 1,200,127 | 1,904,639 |
| Start byte | 547,356,672 | 908,066,816 |
| End byte (exclusive) | 614,465,536 | 975,175,680 |
| Size (bytes) | 67,108,864 | 67,108,864 |
| Size (MiB) | 64.0 | 64.0 |
| Size (hex) | `0x4000000` | `0x4000000` |
| Block device | `/dev/block/mmcblk0p29` | `/dev/block/mmcblk0p42` |
| By-name path | `/dev/block/by-name/vendor_boot_a` | `/dev/block/by-name/vendor_boot_b` |
| GPT code | `0700` | `0700` |
| Fastboot type | `raw data` | `raw data` |
| Fastboot size | `0x4000000` | `0x4000000` |

The 67,108,864-byte figure is confirmed independently by:

- scatter `.txt` and `.xml`: `partition_size: 0x4000000`;
- `sgdisk_mmcblk0.txt`: 64.0 MiB at sectors 1,069,056–1,200,127 and 1,773,568–1,904,639;
- `proc_partitions.txt`: `mmcblk0p29` and `mmcblk0p42` at 65,536 KiB each;
- `fastboot_bootloader_vars.txt` and `fastbootd_vars.txt`: `0x4000000`;
- `block_by_name.txt` and `bootdevice_by_name.txt`: the two block-device symlinks.

No source contradicts 67,108,864 bytes. This is the hard image limit.

### 3.2 Alignment

Both partitions are 4 KiB aligned:

```text
547,356,672 / 4096 = 133,632
908,066,816 / 4096 = 221,696
67,108,864 / 4096 = 16,384 blocks
```

A 4 KiB-block EXT4 filesystem maps directly onto the partition with no offset or alignment workaround.

### 3.3 Contiguity

```text
boot_a          513,802,240 .. 547,356,672
vendor_boot_a   547,356,672 .. 614,465,536
dtbo_a          614,465,536 .. 622,854,144
```

`vendor_boot_a` is physically between `boot_a` and `dtbo_a`. A write to `vendor_boot_a` cannot spill into either neighbour as long as the write is bounded by 67,108,864 bytes.

---

## 4. Kernel enumeration and block device

### 4.1 Enumeration

`dmesg.txt` records the MMC user-area scan:

```text
mmcblk0: p1 p2 p3 ... p48 p49
```

`proc_partitions.txt` lists:

```text
179 29 65536 mmcblk0p29
259 10 65536 mmcblk0p42
```

`block_by_name.txt` and `bootdevice_by_name.txt` resolve:

```text
vendor_boot_a -> /dev/block/mmcblk0p29
vendor_boot_b -> /dev/block/mmcblk0p42
```

The partition is enumerated by the kernel, not by a userspace daemon. The GPT is parsed at boot by the built-in EFI partition parser (`CONFIG_EFI_PARTITION=y`).

### 4.2 Availability in recovery

Recovery uses the same kernel, DTB, and GPT as the normal system. The MMC block driver (`CONFIG_MMC_BLOCK=y`, `CONFIG_MMC_MTK=y`) and the GPT parser are built in, so `mmcblk0p29`/`mmcblk0p42` exist before recovery's init runs.

Two access paths are available:

1. **Raw path** — `/dev/block/mmcblk0p29` (slot A) or `/dev/block/mmcblk0p42` (slot B). This path does not depend on `ueventd` symlink creation and is the recommended fallback.
2. **By-name path** — `/dev/block/by-name/vendor_boot_a`. The stock dump shows this symlink in normal boot. TWRP's `ueventd` is expected to create the same symlinks, but this was not tested in recovery.

Recommendation: resolve `/dev/block/by-name/vendor_boot_a` first, then fall back to `/dev/block/mmcblk0p29`. Do not hard-code a single path without a fallback.

**Class:** block-device existence in normal boot is VERIFIED; existence in TWRP recovery is INFERRED (same kernel and GPT, not physically tested).

---

## 5. Filesystem support

The stock kernel configuration, extracted from the `IKCFG_ST` payload inside the stock kernel, contains:

| Config | Value | Relevance |
|---|---|---|
| `CONFIG_EXT4_FS` | `y` | EXT4 read/write |
| `CONFIG_EXT4_USE_FOR_EXT2` | `y` | EXT2/EXT3 compatibility |
| `CONFIG_EXT4_FS_POSIX_ACL` | `y` | ACLs |
| `CONFIG_EXT4_FS_SECURITY` | `y` | SELinux xattrs |
| `CONFIG_JBD2` | `y` | EXT4 journal |
| `CONFIG_FS_MBCACHE` | `y` | Buffer cache |
| `CONFIG_MMC` | `y` | MMC core |
| `CONFIG_MMC_BLOCK` | `y` | Block device |
| `CONFIG_MMC_MTK` | `y` | MT6768 MMC host |
| `CONFIG_EFI_PARTITION` | `y` | GPT parsing |
| `CONFIG_BLK_DEV_LOOP` | `y` | Loop devices |
| `CONFIG_BLK_DEV_DM` | `y` | Device-mapper |
| `CONFIG_DM_VERITY` | `y` | dm-verity |
| `CONFIG_DM_CRYPT` | `y` | dm-crypt |

EXT4 and JBD2 are built in, not modules. No module load is required to mount the resource image.

`CONFIG_MMC_BLOCK_MINORS=32` is a minor-number stride, not a 32-partition cap; the live kernel enumerates 49 partitions.

**Class:** VERIFIED from the embedded kernel configuration and the live enumeration.

---

## 6. Bootloader behaviour

### 6.1 Header-v2 path

The stock `boot.img` has header version 2. In that path the bootloader reads the kernel, ramdisk, and DTB from `boot.img` and does not require a separate vendor ramdisk. The recovery ramdisk is inside `boot.img` (`docs/BOOT_IMAGE_FORENSICS.md`).

### 6.2 LK evidence

`lk.img` contains:

```text
vendor_boot image is NULL
invalid vendor_boot image version (vendorbootimg_decap)
invalid vendorboot image header v4
invalid vendorboot image header v3
vendorboot_work_buf_alloc
vendorboot_work_buf_free
Not enough space to add vendor_boot to request partitions
```

Interpretation:

- LK has a `vendor_boot` decoder for header v3/v4 images.
- The "image is NULL" and "invalid ... header v3/v4" strings are error paths inside that decoder.
- The decoder is relevant only when the boot flow selects a header-v3/v4 image.
- The X663 boot header is v2, so the decoder is not on the normal path.

The device boots today with no `vendor_boot` payload in the stock package. Whatever is currently in `vendor_boot_a`/`_b` (zero, stale, or a valid image) does not prevent boot.

**Class:** LK contains the code — VERIFIED. LK does not require `vendor_boot` for this header-v2 configuration — INFERRED, supported by the absent stock payload and successful boot.

### 6.3 What the bootloader does not do

There is no evidence that LK:

- mounts `vendor_boot` as a filesystem;
- reads a filesystem from it;
- requires its contents to be a valid Android vendor_boot image on a header-v2 device.

Writing an EXT4 filesystem to the partition does not create a valid Android `vendor_boot` header. The design must never present the image as one.

---

## 7. AVB and integrity coverage

### 7.1 Packaged vbmeta descriptors

`avbtool info_image` on the packaged images:

| Image | Descriptors |
|---|---|
| `vbmeta.img` | chain `vbmeta_system`, chain `vbmeta_vendor`, chain `boot`, hash `dtbo`, hashtree `system_ext`, build props |
| `vbmeta_system.img` | hashtree `product`, hashtree `system` |
| `vbmeta_vendor.img` | hashtree `vendor`, build props |
| `boot.img` (appended vbmeta) | hash `boot` only |
| `dtbo.img` (appended vbmeta) | hash `dtbo` only |

No packaged vbmeta image contains a `vendor_boot` descriptor. A byte search for `vendor_boot` in `vbmeta.img`, `vbmeta_system.img`, and `vbmeta_vendor.img` returns no match.

### 7.2 Live vbmeta

| Property | Value |
|---|---|
| `ro.boot.vbmeta.avb_version` | `1.2` |
| `ro.boot.vbmeta.device_state` | `unlocked` |
| `ro.boot.vbmeta.size` | `9408` |
| `ro.boot.vbmeta.hash_alg` | `sha256` |
| `ro.boot.verifiedbootstate` | `orange` |
| `ro.boot.flash.locked` | `0` |
| `ro.boot.veritymode` | `enforcing` |

The live `ro.boot.vbmeta.size` is 9,408 bytes, which is exactly the sum of the four loaded vbmeta structs: `vbmeta` 3,904 + `vbmeta_system` 2,240 + `vbmeta_vendor` 1,664 + `boot` embedded 1,600. The live `ro.boot.vbmeta.digest` is the SHA-256 of those four structs concatenated in that order. The reconstructed digest and size match the live values exactly. The live vbmeta set is therefore byte-identical to the packaged set, and it contains no `vendor_boot` descriptor. See `docs/AVB_BOOT_CHAIN_ANALYSIS.md` section 10.

This does not block the design, because the device is already unlocked (`verifiedbootstate=orange`, `flash.locked=0`, `device_state=unlocked`), so bootloader AVB failures are non-fatal. Separately, userspace AVB verification is already reporting errors while the system still boots:

```text
init: [libfs_avb]: Error verifying vbmeta image: OK_NOT_SIGNED
init: [libfs_avb]Found unknown public key used to sign /system
init: [libfs_avb]Returning avb_handle for '/system' with status: VerificationError
```

The dm-verity mounts still succeed (`ro.boot.veritymode=enforcing`). In this unlocked state an AVB mismatch on `vendor_boot` would not block boot, but a re-lock could.

### 7.3 Re-lock risk

If the bootloader is re-locked with a modified `vendor_boot`, AVB does not cover the partition, so AVB verification would not reject it. However, the LK vendor_boot decoder and the current contents are UNKNOWN, and a re-lock would also reject a custom boot image or custom vbmeta. **Do not re-lock the bootloader while a custom image occupies `vendor_boot`.**

**Class:** no `vendor_boot` descriptor in the packaged or live vbmeta — VERIFIED (TASK 09). Current AVB non-enforcement — VERIFIED from `getprop` and `dmesg`.

---

## 8. Stock consumers

| Consumer | Reference | Effect |
|---|---|---|
| Stock fstab `fstab.mt6768` | no `vendor_boot` line | not mounted |
| `first_stage_ramdisk/fstab.mt6768` | no `vendor_boot` line | not mounted |
| `system/etc/recovery.fstab` | no `vendor_boot` line | not mounted |
| `init.recovery.mt6768.rc` | no `vendor_boot` line | not used |
| `vendor_file_contexts` | `/dev/block/by-name/vendor_boot(_[ab])?  u:object_r:boot_block_device:s0` | SELinux label only |
| `lpdump_super` | no `vendor_boot` logical partition | not part of `super` |
| `block_mapper` | no `vendor_boot` entry | not device-mapped |
| Scatter | `file_name: NONE`, `is_download: false` | not written by factory tool |
| OTA | `is_upgradable: false` | not a normal OTA target |

The only stock reference is the SELinux label. That label classifies the block device as a boot block device; it does not cause a mount.

**Class:** VERIFIED.

---

## 9. Conditions for use

The design is feasible only if all of the following hold.

### 9.1 Geometry and slot

1. Use **slot A**: `vendor_boot_a` → `/dev/block/mmcblk0p29`, because the device is on slot A (`ro.boot.slot=a`). Using `vendor_boot_b` is also technically possible but would be a second, inactive location; do not split the resource across slots.
2. Resolve `/dev/block/by-name/vendor_boot_a` first and fall back to `/dev/block/mmcblk0p29`.
3. Enforce the hard limit **67,108,864 bytes**. Reject any image larger than the partition; do not truncate, pad, or write past the end.
4. Keep the image 4 KiB-block aligned and sized to a whole number of 4 KiB blocks.

### 9.2 Image semantics

5. The image is a **custom raw EXT4 filesystem**. It must never be packed, parsed, or labelled as an Android `vendor_boot` header-v3/v4 image.
6. Do not add a `vendor_boot` header, vendor ramdisk, vendor bootconfig, or AVB footer to the image.
7. Keep the image self-describing enough to detect version and corruption (for example a manifest file inside the filesystem), but do not rely on the partition table or bootloader for validation.

### 9.3 Boot independence

8. Keep all essential recovery bootstrap dependencies inside `boot.img`. Recovery must boot, reach its UI, and mount `boot`/`super`/`data` without the resource partition.
9. Treat the resource partition as optional: if it is missing, corrupt, or the wrong version, recovery must degrade gracefully and report the condition.
10. Mount the resource partition **read-only** by default. Mount writable only for an explicit maintenance action.

### 9.4 Mount model

11. Recommended mount point: `/resource` (not `/vendor_boot`, to avoid semantic confusion).
12. Mount after storage init and after `/dev/block` is populated, but before features that need the resources.
13. Use `ext4` with `ro` and a bounded timeout; do not block the critical boot path on a slow or failing mount.
14. On unmount, drop caches only if needed; do not unmount a filesystem that a running process still uses.

### 9.5 Integrity and boot state

15. Do not re-lock the bootloader while a custom image occupies `vendor_boot`.
16. Do not assume the bootloader, kernel, or AVB layer understands the custom content.
17. The live `vbmeta` set has been confirmed not to cover `vendor_boot` (TASK 09). Re-evaluate only if a future firmware changes the vbmeta set.

### 9.6 Update and recovery behaviour

18. A factory flash with the stock scatter should not overwrite `vendor_boot` (`is_download: false`), but "format all + download" or a full erase can. Use "download only" and verify the partition after any factory flash.
19. A full OTA or `fastboot update` may rewrite `vendor_boot`. After any such update, re-check and re-flash the resource image if needed.
20. A slot switch to B does not move the resource image; the resource design is slot-A-specific unless a second copy is deliberately placed on `vendor_boot_b`.

### 9.7 SELinux

21. The stock label is `u:object_r:boot_block_device:s0`. TWRP typically runs with a relaxed or permissive policy; if the recovery policy is enforcing, add a narrowly scoped rule that allows the recovery domain to mount and read the resource block device. Do not relabel the whole partition to a generic type.

---

## 10. Risks

| Risk | Likelihood | Impact | Mitigation |
|---|---|---|---|
| LK vendor_boot decoder rejects the custom image on a locked boot path | Low | High (no boot) | Do not re-lock; physical test before relying on it |
| OTA or `fastboot update` overwrites the resource image | Medium | Medium (resources missing) | Re-flash after updates; recovery boots without it |
| Wrong slot written (`vendor_boot_b` instead of `_a`) | Medium | Low (resource missing, boot unaffected) | Resolve by-name, verify GPT index 29, log the chosen path |
| Image larger than 67,108,864 bytes | Low | High (overwrites `dtbo_a`) | Hard size check before write; reject |
| Corrupt or incompatible filesystem | Medium | Medium | `fsck.ext4`, version manifest, graceful degradation |
| Recovery cannot mount because of SELinux | Medium | Medium | Permissive recovery or narrow policy; test |
| Recovery expects resources before storage init | Low | High (hang) | Keep bootstrap in `boot.img`; mount late |
| `mke2fs` features unsupported by kernel 4.19 | Low | Medium | Build with conservative features (`^metadata_csum_seed`, `^orphan_file`, 4 KiB blocks) |

---

## 11. Evidence record

```text
Resource image:            not generated (TASK 08 stops before image creation)
SHA-256:                   not applicable
Bytes:                     planned maximum 67,108,864
Partition limit:           67,108,864 bytes (0x4000000)
Partition:                 vendor_boot_a, GPT index 29
Start byte:                547,356,672
End byte (exclusive):      614,465,536
Block device:              /dev/block/mmcblk0p29
By-name path:              /dev/block/by-name/vendor_boot_a
Mount point/options:       proposed /resource, ext4, ro (not implemented)
Staged files:              not defined in this task
Missing dependencies:      not assessed in this task
SELinux requirements:      boot_block_device; recovery policy or permissive mode
RAM peak estimate:         not measured in this task
Status:                    FEASIBLE (INFERRED); physical test BLOCKED
```

---

## 12. Open items required before generating an image

1. Decide the boot-image AVB strategy (rely on the unlocked state, replace vbmeta, or recover the stock key) as described in `docs/AVB_BOOT_CHAIN_ANALYSIS.md` section 12.2.
2. Capture the current raw contents of `vendor_boot_a` (read-only dump) to confirm it is empty or stale, and to preserve a rollback copy.
3. Confirm TWRP's `ueventd` creates `/dev/block/by-name/vendor_boot_a`, or commit to the raw path fallback.
4. Confirm the recovery SELinux policy can mount the block device, or run recovery permissive.
5. Define the resource manifest, versioning, and corruption-detection scheme.
6. Define the mount point, mount timing, and failure behaviour.
7. Measure the RAM staging footprint and the extracted resource size.
8. Build the EXT4 image in a separate task and validate it with `e2fsck`, a read-only mount, and a content manifest.
9. Physically test: boot recovery with the image, without the image, with a corrupt image, and after a slot switch.

Items 1–3 are evidence gaps. Items 4–9 are design and test tasks that belong to later stages.

---

## 13. Findings classification

### VERIFIED

- `vendor_boot_a` and `vendor_boot_b` exist in the GPT at 67,108,864 bytes each.
- The kernel enumerates both partitions and exposes `/dev/block/mmcblk0p29` and `/dev/block/mmcblk0p42`.
- EXT4, JBD2, MMC block, and GPT parsing are built into the stock kernel.
- The stock boot image is header v2 and carries the recovery ramdisk inside `boot.img`.
- The stock package contains no `vendor_boot.img`.
- The scatter marks both slots `is_download: false`, `is_upgradable: false`.
- No stock fstab, recovery fstab, or recovery init mounts `vendor_boot`.
- No packaged vbmeta image contains a `vendor_boot` descriptor.
- The device is unlocked (`verifiedbootstate=orange`, `flash.locked=0`).
- The active slot is A.
- `vendor_boot` is not part of `super` and is not device-mapped.

### INFERRED

- The bootloader does not require a valid `vendor_boot` image for this header-v2 configuration.
- Writing an EXT4 filesystem to `vendor_boot_a` should not break the normal boot chain in the current unlocked state, provided the LK vendor_boot decoder is not called on a header-v2 boot.
- TWRP recovery will enumerate the same partition because it uses the same kernel and GPT.
- The live `userdata` resize and the `otp`/`flashinfo` sentinels are scatter encoding artefacts, not layout errors.

### UNKNOWN

- The current raw contents of `vendor_boot_a` and `vendor_boot_b`.
- Whether the factory wrote a valid `vendor_boot` image through a step outside the scatter.
- Whether LK evaluates `vendor_boot` on a header-v2 boot path (code exists; call path not traced).

### BLOCKED

- Physical write, format, mount, and boot tests.
- A definitive AVB verdict for a re-locked bootloader.

---

## 14. Non-actions

- No partition was written, formatted, erased, or flashed.
- No filesystem image was generated.
- No AVB state was changed.
- No bootloader was re-locked.
- No file in `stock_firmware/` or `x663_stock_dump/` was modified.
- No device-tree or makefile was edited.

---

## 15. Verification status

| Check | Status |
|---|---|
| Partition geometry (scatter, GPT, proc, fastboot) | PASS |
| Kernel enumeration of `vendor_boot` | PASS |
| EXT4/JBD2/MMC/GPT kernel support | PASS |
| Stock consumer search (fstab, init, ramdisk, super, dm) | PASS |
| Packaged AVB descriptor search | PASS (no `vendor_boot`) |
| Live AVB descriptor set | PASS (TASK 09: digest and size match) |
| Current partition contents | BLOCKED (no dump) |
| Recovery enumeration | UNVERIFIED (inferred) |
| Physical write/format/mount test | BLOCKED |

The design may proceed to image construction only after the open items in section 12 are resolved or explicitly accepted.
