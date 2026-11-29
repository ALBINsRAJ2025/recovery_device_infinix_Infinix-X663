# X663 TWRP 12.1 Device-Tree Implementation Blueprint

**Task:** TASK 16 — implementation blueprint
**Device:** Infinix Note 11 X663, MT6768 family, Android 12 / SDK 31
**Target:** TWRP `android-12.1`, manifest `twrp-12.1`
**Date:** 2026-11-29
**Status:** blueprint only; no implementation file, source sync, or image created

## 1. Evidence corrections applied

1. Stock `boot.img` is a 33,554,432 B AVB-padded file; its
   `original_image_size` is 27,183,104 B. Use the aligned budget in
   `docs/BOOT_IMAGE_SIZE_BUDGET.md`, not the earlier 22,575,829 B ramdisk figure.
2. The selected recovery source is TeamWin `android_bootable_recovery` at
   `5c3d206a5eeb3d446bcda8248a405a4b278bab5c` (`android-12.1`). Its
   `etc/init.rc` copies `/system/etc/ld.config.txt` to `/linkerconfig/` and exports
   `/system/lib64:/vendor/lib64/hw`. The older Android-9 `/sbin` findings are not
   used as branch requirements.
3. The public X663 tree is a convention reference only. Its preloader symlinks,
   `mtk_plpath_utils`, permissive policy, comments, non-stock offsets, density and
   speculative properties are not inherited.
4. All four resource symlink targets are verified in
   `firmware_extracted/07_resources/reports/{resource_manifest.csv,symlinks.csv,verification.txt}`.
5. Stock vendor ueventd values are `/dev/mobicore 0600 system system`,
   `/dev/mobicore-user 0666 system system`, and
   `/dev/t-base-tui 0666 system system`, read directly from `vendor_a.img`.
6. `BOARD_KERNEL_BASE` is not a substitute for explicit offsets. This blueprint
   uses the canonical base-zero reconstruction emitted by `unpack_bootimg.py`
   and the absolute stock offsets in
   `firmware_extracted/01_boot/metadata/mkbootimg_args.txt`; the OEM's original
   base/offset decomposition is unknown.

## 2. Naming and product identity

| Item | Selected value | Evidence and reason |
|---|---|---|
| Device-tree path | **`device/infinix/X663`** | `ro.product.brand=Infinix`; matches the existing upstream destination and `DEVICE_PATH` convention. Case is preserved. |
| `PRODUCT_DEVICE` / `TARGET_DEVICE` | **`X663`** | Existing upstream convention; build maps `TARGET_DEVICE := $(PRODUCT_DEVICE)` |
| `PRODUCT_NAME` | **`twrp_X663`** | Required `twrp` prefix; gives `lunch twrp_X663-user` |
| Product makefile | **`twrp_X663.mk`** | Same name as `PRODUCT_NAME` |
| `PRODUCT_BRAND` | `Infinix` | `getprop.txt` |
| `PRODUCT_MANUFACTURER` | `INFINIX MOBILITY LIMITED` | `getprop.txt` |
| `PRODUCT_MODEL` | `Infinix X663` | `getprop.txt` |
| OTA assert | `Infinix-X663,X663-GL` | `ro.product.device` and `ro.product.name` |
| Platform / hardware | `mt6768` | `ro.board.platform`, `ro.hardware`, `ro.boot.hardware` |
| Build variant for stock-header reproduction | **`user`** | upstream appends `buildvariant=$(TARGET_BUILD_VARIANT)` |

`device/transsion/x663` is rejected: `ro.build.product=tssi_64_infinix` records
the build organisation, not the public device namespace. Lowercase
`device/infinix/x663` is not selected because it would diverge from the verified
upstream `device/infinix/X663` destination without new evidence.

`BOARD_KERNEL_CMDLINE` contains only `bootopt=64S3,32N2,64N2`; the `user` lunch
target adds `buildvariant=user`, producing the exact stock command line.
`userdebug` and `eng` outputs are development artifacts and must not be labelled
stock-header-identical.

## 3. Proposed source layout

```text
device/infinix/X663/
├── AndroidProducts.mk
├── BoardConfig.mk
├── device.mk
├── twrp_X663.mk
├── system.prop
├── prebuilt/
│   ├── kernel
│   └── dtb/x663.dtb
├── recovery/root/
│   ├── init.recovery.mt6768.rc
│   ├── ueventd.mt6768.rc
│   └── system/
│       ├── bin/x663-resource-verify
│       └── etc/recovery.fstab
└── sepolicy/                  conditional, resource consumers only
    ├── file_contexts
    └── x663_resource.te

Conditional expansion only:
  recovery/root/system/etc/ld.config.txt
  recovery/root/init.recovery.usb.rc
```

`Android.mk` is not required for this set because no nested makefile module is
proposed. It is added only if a later approved module needs one. No
`vendorsetup.sh`, `bootctrl/`, `mtk_plpath_utils/`, `first_stage_ramdisk/`,
`tee.rc`, `prebuilt/dtbo.img`, or recovery-key directory is required.

## 4. File-by-file contract

The columns collectively provide path, purpose, reason, value source, upstream
reference, dependencies, validation and ownership for every proposed file.

### 4.1 Core product and board files

| Path / owner | Purpose and why required | Exact value source | Upstream reference | Dependencies | Validation |
|---|---|---|---|---|---|
| `device/infinix/X663/AndroidProducts.mk` — device tree | Registers `twrp_X663.mk` and the user/userdebug/eng lunch choices; required for product discovery | `PRODUCT_NAME=twrp_X663`; TeamWin README lunch convention | `android_build/core/product_config.mk`; `envsetup.sh` `COMMON_LUNCH_CHOICES` | `twrp_X663.mk` | `lunch twrp_X663-user` lists and selects the product |
| `device/infinix/X663/twrp_X663.mk` — device tree | Defines the product and inherits base, 64-bit, device and TWRP common configuration; required by `AndroidProducts.mk` | identity in §2; VNDK 31 / API 30 from `getprop.txt` | `vendor/twrp/config/common.mk`; `base.mk`; `core_64_bit_only.mk` | `device.mk`; official manifest | build shows `PRODUCT_NAME=twrp_X663`, `PRODUCT_DEVICE=X663` |
| `device/infinix/X663/BoardConfig.mk` — device tree | Supplies architecture, boot packaging, recovery, UI, fstab and AVB inputs; required by the build | §5 and stock header/GPT/live properties | `android_build/core/Makefile`, `board_config.mk`; `vendor/twrp` kernel/Soong files | prebuilts, fstab, test key | `get_build_var` plus built-header diff; no comments |
| `device/infinix/X663/device.mk` — device tree | Holds product-level A/B, dynamic-partition, VNDK and conditional recovery-module declarations; required to keep those out of the generic product definition | live A/B and super metadata; VNDK 31 / first API 30 | `android_bootable_recovery/Android.mk` lines 153–168 and 554–570 | official `hardware/interfaces`, `system/vold` | `get_build_var AB_OTA_UPDATER PRODUCT_USE_DYNAMIC_PARTITIONS` and module resolution |
| `device/infinix/X663/system.prop` — device tree | Supplies only evidenced properties needed by recovery init, crypto and USB | `ro.hardware=mt6768`, gatekeeper/kmsetkey Trustonic, FBE filename mode and metadata flags from stock `prop.default` and `getprop.txt` | `android_build` recovery build-prop generation | BoardConfig `TARGET_SYSTEM_PROP` | inspect built `/prop.default`; no unsupported property names |

### 4.2 Prebuilt boot payloads

| Path / owner | Purpose and why required | Exact value source | Upstream reference | Dependencies | Validation |
|---|---|---|---|---|---|
| `device/infinix/X663/prebuilt/kernel` — device tree | Stock compressed kernel; required for every built-in hardware driver | `out/kernel`, 10,855,427 B, SHA-256 `2a9dc96352c99a9462935f0024b53696a3f087320596a412125a41a997be72c5` | `vendor/twrp/build/tasks/kernel.mk` prebuilt install path | `TARGET_PREBUILT_KERNEL` | hash and byte compare against the stock boot region at offset 2048 |
| `device/infinix/X663/prebuilt/dtb/x663.dtb` — device tree | Opaque stock DTB-field payload; required to preserve header-v2 boot flow | `out/dtb`, 119,464 B, SHA-256 `6265c98f0439f053e1b27358d937b9e432f2f38fad93fcae8b2846861a750815` | `android_build/core/Makefile` `BOARD_PREBUILT_DTBIMAGE_DIR` | `BOARD_INCLUDE_DTB_IN_BOOTIMG=true` | hash/byte compare; DTBO header reports total 119,464 and one 119,400 B entry |

No separate DTBO payload is generated. `dtbo_a` remains unchanged; the stock
`dtbo.img` has one 45,644 B entry inside a 45,708 B DTBO container in an
8,388,608 B padded partition. No `BOARD_INCLUDE_RECOVERY_DTBO` is set because the
stock boot header's recovery-DTBO size is zero.

### 4.3 Recovery files

| Path / owner | Purpose and why required | Exact value source | Upstream reference | Dependencies | Validation |
|---|---|---|---|---|---|
| `recovery/root/init.recovery.mt6768.rc` — device tree | Selects `musb-hdrc`, enables configfs/keyring, mounts `/resource` in `post-fs`, and holds optional disabled service declarations; required by the hardware-named recovery import | `ro.hardware=mt6768`; stock init USB lines; `/dev/block/by-name/vendor_boot_a` | `android_bootable_recovery/etc/init.rc` import and trigger order | init, ueventd, verifier | inspect rc; erase/corrupt-resource boot still reaches UI; no preloader/mtk_plpath actions |
| `recovery/root/ueventd.mt6768.rc` — device tree | Adds only the three Trustonic device permissions before `/resource` can exist | exact stock vendor rules quoted in §1 | `android_system_core/init/ueventd.cpp` reads `/ueventd.${ro.hardware}.rc` last | base `system/etc/ueventd.rc`, `ro.hardware=mt6768` | `ls -l /dev/mobicore*` and `/dev/t-base-tui` in recovery |
| `recovery/root/system/etc/recovery.fstab` — device tree | TWRP-owned minimal mount/backup map; replaces the broken stock template | mappings in §6; live by-name and super metadata | `android_bootable_recovery/partition.cpp` fstab v2 flags | dynamic partition tools, kernel drivers | static path/exclusion check; mount and backup tests |
| `recovery/root/system/bin/x663-resource-verify` — device tree | Verifies manifest compatibility and payload before optional consumers; required to make resource failure explicit | `docs/RESOURCE_FILESYSTEM_BLUEPRINT.md`; generated manifest | Task 14 non-fatal dependency rule | toybox/sha256 tools, mounted `/resource` | host fixtures plus on-device missing/corrupt/mismatch cases; never blocks UI |
| `sepolicy/file_contexts` — conditional device tree | Maps `/resource` labels without runtime relabelling | source labels in `selinux_xattrs.csv` | stock recovery policy types; `BOARD_SEPOLICY_DIRS` | `x663_resource.te`, image builder | `restorecon -Rn /resource`; all labels defined in built policy |
| `sepolicy/x663_resource.te` — conditional device tree | Grants only measured recovery/resource permissions needed by optional consumers | Task 14 R-07; live enforcing AVC evidence | `android_system_security` and selected recovery policy | built policy, service definitions | `sesearch`/`checkpolicy` plus zero relevant AVC denials |
| `recovery/root/system/etc/ld.config.txt` — conditional `vendor-elf` only | Creates isolated-by-executable-directory recovery and resource search orders | stock 6-line file and six SONAME conflicts in `dependency_graph.json` | bionic linker configuration; Task 14 dependency map | mounted `/resource`, policy, verified namespace | `linker64 --list` and `LD_DEBUG=linker`; TWRP never resolves from `/resource` |
| `recovery/root/init.recovery.usb.rc` — conditional MTP only | Adds MTP configfs functions only after ADB/fastboot works; not in the first boot set | stock MUSB evidence; selected branch `init.recovery.usb.rc` | `TW_EXCLUDE_DEFAULT_USB_INIT` in `recovery/Android.mk` | default ADB validation, configfs/FunctionFS | host enumerates MTP and transfers a file; failure never blocks ADB |

The selected build automatically copies `$(TARGET_DEVICE_DIR)/recovery/root`
(`android_build/core/Makefile` lines 2073–2080 and 2258–2263). No redundant
`PRODUCT_COPY_FILES` rule is added for that directory.

### 4.4 Build-workspace and generated files

| Path / owner | Purpose and why required | Exact value source | Upstream reference | Dependencies | Validation |
|---|---|---|---|---|---|
| `.repo/local_manifests/x663.xml` — build workspace | Pins the device source into the official manifest; required for reproducible source acquisition | Task 15 device reference `3b778d5daefef99f016311b5ab278e0b1f97bda6`; implementation revision recorded after approval | `minimal-manifest-twrp/platform_manifest_twrp_aosp` `twrp-12.1` @ `6dc117d9…` | official manifest and `repo` | `repo manifest -r` records exact revisions; no secrets |
| `scripts/validate_x663_device.py` — build workspace | Runs source-cleanliness, identity, hash, size, fstab and exclusion gates; required to prevent unsupported configurations | this blueprint and stock evidence | `docs/DEVICE_TREE_VALIDATION_PLAN.md` | Python 3, unpack/avb tools | intentional bad fixtures fail; valid tree passes |
| `scripts/build_x663_resource.py` — build workspace | Reproducibly creates the selected raw EXT4 profile and expected manifest digest; required only for resource generation | `resource_manifest.csv`, `selinux_xattrs.csv`, `verification.txt` | `docs/RESOURCE_FILESYSTEM_BLUEPRINT.md` | e2fsprogs/debugfs | exact size/features/hash/xattr/symlink checks |
| `work/x663-resource/manifest.json` — generated workspace | Resource manifest placed at filesystem root | profile fields and sorted payload entries | resource blueprint §5 | builder | digest equals ramdisk expectation |
| `recovery/root/system/etc/x663-resource.expected` — generated into build output | Ramdisk trust anchor for the resource manifest | SHA-256 of generated `manifest.json` | resource blueprint §5 | same build as resource image | mismatch disables optional consumers |
| `out/target/product/X663/` — generated build workspace | Boot image, ramdisk and reports; never committed | selected `mka bootimage` output | `android_build/core/Makefile` | full source tree | all static gates; no flashing |
| `docs/*.md` — documentation | Evidence and rationale that must stay outside implementation files | Tasks 14–16 | `AGENTS.md` source discipline | none | documentation review |

## 5. `BoardConfig.mk` variable contract

Only variables consumed by the selected sources or required for an evidenced
output are listed. No commented-out alternative is allowed.

### 5.1 Architecture and identity

| Variable | Value | Source |
|---|---|---|
| `TARGET_ARCH`, `TARGET_ARCH_VARIANT` | `arm64`, `armv8-a` | live ABI and CPU |
| `TARGET_CPU_ABI`, `TARGET_CPU_ABI2` | `arm64-v8a`, `armeabi-v7a` | Task 13 verified properties |
| `TARGET_CPU_VARIANT` | `generic` | avoids inventing a core-specific optimisation |
| `TARGET_2ND_ARCH`, `TARGET_2ND_ARCH_VARIANT` | `arm`, `armv8-2a` | live secondary ABI |
| `TARGET_2ND_CPU_ABI`, `TARGET_2ND_CPU_ABI2` | `armeabi-v7a`, `armeabi` | live ABI lists |
| `TARGET_2ND_CPU_VARIANT` | `generic` | conservative |
| `TARGET_BOARD_PLATFORM` | `mt6768` | live properties |
| `TARGET_BOOTLOADER_BOARD_NAME` | `mt6768` | `ro.hardware`; not the public tree's `Infinix-X663` |
| `TARGET_NO_BOOTLOADER` | `true` | recovery-only product |
| `TARGET_OTA_ASSERT_DEVICE` | `Infinix-X663,X663-GL` | live product identity |
| `TARGET_USES_64_BIT_BINDER` | `true` | arm64 Treble vendor ABI |
| `TARGET_BOARD_SUFFIX` | `_64` | 64-bit product convention |
| `TARGET_SUPPORTS_64_BIT_APPS` | `true` | live 64-bit ABI |
| `TARGET_SYSTEM_PROP` | `$(DEVICE_PATH)/system.prop` | §4.1 |

### 5.2 Kernel, DTB and boot image

| Variable | Value | Source |
|---|---|---|
| `TARGET_PREBUILT_KERNEL` | `$(DEVICE_PATH)/prebuilt/kernel` | stock kernel payload |
| `BOARD_INCLUDE_DTB_IN_BOOTIMG` | `true` | stock header has a DTB field |
| `BOARD_PREBUILT_DTBIMAGE_DIR` | `$(DEVICE_PATH)/prebuilt/dtb` | selected build concatenates `*.dtb`; one file preserves bytes |
| `BOARD_KERNEL_CMDLINE` | `bootopt=64S3,32N2,64N2` | stock cmdline minus the build-added variant |
| `BOARD_KERNEL_BASE` | `0x00000000` | canonical base-zero reconstruction emitted by `unpack_bootimg.py`; the OEM's original base/offset decomposition is unknown |
| `BOARD_KERNEL_PAGESIZE` | `2048` | stock header |
| `BOARD_BOOT_HEADER_VERSION` | `2` | consumed by `android_bootable_recovery/Android.mk` |
| `BOARD_BOOTIMAGE_PARTITION_SIZE` | `33554432` | GPT/fastboot exact capacity |
| `BOARD_RECOVERYIMAGE_MAX_RAMDISK_SIZE` | `21526528` | conservative aligned budget |
| `BOARD_USES_RECOVERY_AS_BOOT` | `true` | stock recovery is in `boot.img`; selected build path |
| `BOARD_BUILD_SYSTEM_ROOT_IMAGE` | `false` | preserves the stock ramdisk arrangement |
| `PLATFORM_SECURITY_PATCH` | `2023-09-05` | live properties; header stores 2023-09 |

`BOARD_MKBOOTIMG_ARGS` adds exactly these stock-controlled arguments:

```text
--header_version 2
--kernel_offset 0x40080000
--ramdisk_offset 0x47c80000
--second_offset 0x00000000
--tags_offset 0x4bc80000
--dtb_offset 0x000000004bc80000
--board CY-X663-H6915
```

`--base 0x00000000` comes from `BOARD_KERNEL_BASE`; `--pagesize 2048` from
`BOARD_KERNEL_PAGESIZE`; OS version comes from the selected branch's stable
version `12`; patch level comes from `PLATFORM_SECURITY_PATCH`. The public tree's
`0x40078000`, `0x07c08000` and `0x0bc08000` values are not used.

### 5.3 Recovery, dynamic partitions and display

| Variable | Value | Source |
|---|---|---|
| `TARGET_RECOVERY_FSTAB` | `$(DEVICE_PATH)/recovery/root/system/etc/recovery.fstab` | selected build copies it to `/system/etc/recovery.fstab` |
| `BOARD_USES_METADATA_PARTITION` | `true` | live `md_udc` mounted at `/metadata` |
| `RECOVERY_SDCARD_ON_DATA` | `true` | emulated internal storage on userdata |
| `TW_INCLUDE_FASTBOOTD` | `true` | stock fastbootd exists and fastbootd capture is available |
| `TW_NO_FLASH_CURRENT_TWRP` | `true` | restore is through documented fastboot path, not self-flash |
| `TW_INCLUDE_CRYPTO` | `true` | selected recovery crypto path; stock device uses FBE |
| `TW_INCLUDE_CRYPTO_FBE` | `true` | selects FBE service-manager modules in selected source |
| `TARGET_RECOVERY_PIXEL_FORMAT` | `"RGBX_8888"` | `dumpsys_SurfaceFlinger.txt` active buffer |
| `TARGET_SCREEN_WIDTH`, `TARGET_SCREEN_HEIGHT` | `1080`, `2400` | `dumpsys_display.txt` |
| `TARGET_SCREEN_DENSITY` | `480` | `dumpsys_display.txt`; not the public tree's 420 |
| `TW_THEME` | `portrait_hdpi` | available in selected `gui/theme/`; portrait FHDP panel |
| `TW_FRAMERATE` | `60` | stock display reports 60 Hz; exported by `BoardConfigSoong.mk` |
| `TW_BRIGHTNESS_PATH` | `"/sys/class/leds/lcd-backlight/brightness"` | stock `dmesg.txt` |
| `TW_MAX_BRIGHTNESS` | `1023` | stock PWM range in `dmesg.txt` |
| `TW_INCLUDE_FBE_METADATA_DECRYPT` | not assigned separately | `TW_INCLUDE_CRYPTO=true` already emits this define in selected `Android.mk` |
| `TW_HAS_NO_RECOVERY_PARTITION`, `TW_INCLUDE_LPTOOLS` | not assigned | not required by the selected source; dynamic partitions use `PRODUCT_USE_DYNAMIC_PARTITIONS` and `TW_EXCLUDE_LPTOOLS` is left unset |
| `BOARD_VENDOR_BOOTIMAGE_PARTITION_SIZE`, `BOARD_MOVE_RECOVERY_RESOURCES_TO_VENDOR_BOOT`, `TW_LOAD_VENDOR_MODULES` | not assigned | custom raw EXT4 is not a boot image; no modules are staged |
| `TW_Y_OFFSET`, `TW_H_OFFSET`, `TW_STATUS_ICONS_ALIGN`, `TW_DEFAULT_BRIGHTNESS` | not assigned | no stock evidence justifies custom cosmetic values |

### 5.4 AVB decision

The implementation signs the **boot** descriptor with the public AOSP test key,
never with the VM key and never with a fabricated OEM key. The device remains
orange; this does not create an OEM-trusted chain.

| Variable | Value | Source |
|---|---|---|
| `BOARD_AVB_ENABLE` | `true` | stock AVB layout and selected build |
| `BOARD_AVB_BOOT_KEY_PATH` | `external/avb/test/data/testkey_rsa2048.pem` | public AOSP test key |
| `BOARD_AVB_BOOT_ALGORITHM` | `SHA256_RSA2048` | stock `avb_info.txt` |
| `BOARD_AVB_BOOT_ROLLBACK_INDEX` | `0` | stock `avb_info.txt` |
| `BOARD_AVB_BOOT_ROLLBACK_INDEX_LOCATION` | `0` | stock `avb_info.txt` |
| `BOOT_SECURITY_PATCH` | `2019-06-06` | stock `avb_info.txt` AVB property only; distinct from `PLATFORM_SECURITY_PATCH=2023-09-05` |

The selected build automatically appends
`com.android.build.boot.fingerprint:$(BUILD_FINGERPRINT_FROM_FILE)` and
`com.android.build.boot.os_version:$(PLATFORM_VERSION_LAST_STABLE)` to
`BOARD_AVB_BOOT_ADD_HASH_FOOTER_ARGS`
(`android_build/core/Makefile` lines 3614–3616). Do not add either property
again. `BOOT_SECURITY_PATCH` adds the third property at lines 3649–3652.

The generated fingerprint must describe the new TWRP build accurately; it is not
assumed to equal the stock `230916V454` fingerprint. The AVB-only security patch
`2019-06-06` is preserved as stock evidence and is not "corrected" to the header
or live `2023-09-05` value. No vbmeta_system/vendor generation is requested.

Inspect the effective footer arguments and require every intended property key
exactly once in `avbtool info_image`, with its expected value and the actual
vbmeta blob size recorded. If exactly the three stock properties are mandatory,
that requires a separately reviewed custom `avbtool` invocation rather than
duplicating properties through BoardConfig. The post-packaging size gate remains
mandatory because property changes can change the vbmeta size.

`avbtool verify_image` validates the new descriptor against the selected test
public key only. It is never reported as verification against the OEM key.

## 6. Recovery fstab mapping

The following is the allowed mapping set, not a copy of the stock template.
`first_stage_mount`, `avb=` and `nofail` are not copied into TWRP's file because
TWRP owns its mount flow and they are not needed by its fstab-v2 parser.

| Source | Mount point | FS / class | Required flags or design rule |
|---|---|---|---|
| `system`, `vendor`, `product`, `system_ext` logical names | same names | ext4 logical | `ro wait,slotselect,logical`; no AVB or first-stage flags |
| `/dev/block/by-name/userdata` | `/data` | f2fs | stock mount/encryption options, including `fileencryption=aes-256-xts:aes-256-cts:v2`, `keydirectory=/metadata/vold/metadata_encryption`, `fscompress`; no first-stage flag |
| `/dev/block/by-name/md_udc` | `/metadata` | ext4 | stock `wait,check,formattable` semantics; no first-stage flag |
| `/dev/block/by-name/persist` | `/mnt/vendor/persist` | ext4 | stock mount options; optional Trustonic state |
| `/dev/block/by-name/misc` | `/misc` | emmc | bootloader messages only |
| `/dev/block/by-name/boot` | `/boot` | emmc | `slotselect`; no first-stage/nofail |
| `/dev/block/by-name/dtbo` | `/dtbo` | emmc | `slotselect`; stock file omits it, TWRP requires it to resolve `dtbo_a` |
| `/devices/platform/externdevice*` | `/external_sd` | auto | stock `voldmanaged=sdcard1:auto,encryptable=userdata`; mount-only testing |
| `/devices/platform/mt_usb*` | `/usb_otg` | vfat | stock `voldmanaged=usbotg:auto,encryptable=userdata`; no adoptable-storage test |

`/resource` is deliberately absent. `/cache` is absent because no such partition
exists; TWRP's selected init links `/cache` to `/data/cache` and mounts `/tmp` as
tmpfs. Raw `/super`, `/vendor_boot`, preloader, `lk`, `seccfg`, `nvram`, `otp`,
`frp`, `proinfo`, `para`, `expdb`, `bootloader1/2`, and all `preloader_raw*`
entries are excluded.

The hard-exclusion validator also rejects every alias of:

```text
/dev/block/mmcblk0boot0  /dev/block/mmcblk0boot1
/dev/block/mapper/pl_a   /dev/block/mapper/pl_b
preloader_a/b            preloader_raw_a/b
bootloader1              bootloader2
lk_a/b                   seccfg
```

## 7. Kernel and module strategy

The stock compressed kernel and boot DTB-field payload are reused byte-for-byte.
`dtbo_a` and LK are not modified. The verified built-in set includes
`CONFIG_MMC=y`, `CONFIG_MMC_BLOCK=y`, `CONFIG_MMC_MTK=y`, `CONFIG_MMC_CQHCI=y`,
`CONFIG_EXT4_FS=y`, `CONFIG_F2FS_FS=y`, `CONFIG_F2FS_FS_ENCRYPTION=y`,
`CONFIG_BLK_DEV_DM=y`, `CONFIG_DM_CRYPT=y`, `CONFIG_DM_VERITY=y`,
`CONFIG_BLK_DEV_LOOP=y`, `CONFIG_MTK_FB=y`, FocalTech touch, MUSB/configfs/
FunctionFS/mass-storage, Trustonic TEE, charger/power supply, SELinux, ext4,
exFAT and VFAT.

No `.ko` is staged. In particular, no storage, MMC, ext4, USB or display driver is
loaded from `/resource`. The stock vendor's 19 modules and the
`f2fs_compress.ko`/`f2fs_compress_ko.ko` mismatch are not part of recovery.

## 8. Source-cleanliness gate

Every implementation file under `device/infinix/X663` must satisfy:

1. No comment, documentation block, TODO, FIXME, or commented-out configuration.
2. No speculative flag, property, address, partition path or hardware value.
3. No `permissive` domain statement and no `androidboot.selinux` override.
4. No preloader/raw-preloader creation, symlink, mount, backup, wipe or write path.
5. No `mtk_plpath_utils` action and no retry around its stock exit 255.
6. No copied third-party `permissive.te`, broad `types.te`, stock fstab, or
   Android-9 linker setup.
7. Explanations live only in commit messages and `docs/`.

## 9. Implementation order and approval gates

1. Create only the core files and prebuilts; run identity, cleanliness, hash and
   variable checks.
2. Build `twrp_X663-user` with `mka bootimage`; do not flash.
3. Enforce the 21,526,528 B ramdisk and 32,505,856 B original-image gates.
4. Validate ADB, display, touch, read-only storage, dynamic partitions and logs on
   an authorised device with a known restore path.
5. Generate the baseline `data-only` resource image; validate mount and every
   failure path without enabling resource ELF execution.
6. Add SEPolicy/linker/service expansion only after baseline proof.
7. Test MTP, OTG/SD and FBE separately; none is claimed by compilation.
8. Prove stock boot restoration before any decryption or destructive test.

Current status: **PASS** for evidence-backed naming, file set, values and source
references; **BLOCKED** for build and every hardware validation. Implementation
requires explicit approval after this blueprint review.
