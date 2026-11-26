# X663 Workspace Map

**Audit date:** 2026-11-26  
**Actual workspace:** `/storage/emulated/0/twrp_x663`  
**Scope:** Read-only discovery. No firmware was unpacked or modified, and no device tree was created.

## 1. Workspace Root

| Item | Finding | Status |
|---|---|---|
| Actual path | `/storage/emulated/0/twrp_x663` | VERIFIED |
| Mount | `/storage/emulated/0/twrp_x663`, `fuseblk` | VERIFIED |
| Original regular files | 401 | VERIFIED |
| Original directories | 24, including the workspace root | VERIFIED |
| Original symlinks | 0 | VERIFIED |
| Firmware source folders | `stock_firmware/` and `x663_stock_dump/` | VERIFIED |
| Device tree | None found | VERIFIED |
| Scripts | None found | VERIFIED |
| Documents | None found before this audit | VERIFIED |
| OpenCode project config | None found | VERIFIED |
| `AGENTS.md` | None found | VERIFIED |
| `.gitignore` | None found | VERIFIED |
| Git repository at audit start | None found | VERIFIED |

`git_token.txt` is 40 bytes; its contents were deliberately not read or reproduced. `stock_firmware/installed-files-ramdisk.txt` is a separate non-empty 81-byte text file.

## 2. Directory Tree

```text
/storage/emulated/0/twrp_x663/
├── .git/                         # Created during this audit; unborn master, no commits
├── docs/                         # Created for audit reports
│   ├── WORKSPACE_MAP.md
│   ├── PROJECT_OVERVIEW.md
│   └── INITIAL_AUDIT.md
├── git_token.txt                 # 40 bytes; sensitive file, content not inspected
├── stock_firmware/               # 36 files, 0 subdirectories
└── x663_stock_dump/              # 364 files, 21 subdirectories
    ├── audio_media/
    │   └── audio/
    ├── etc_init/
    │   ├── system/
    │   │   └── hw/
    │   └── vendor/
    │       └── hw/
    ├── etc_selinux/
    │   ├── odm/                  # Empty
    │   ├── system/
    │   │   └── mapping/
    │   └── vendor/
    │       └── selinux/
    ├── etc_vintf/
    │   ├── odm/
    │   ├── system/
    │   │   └── manifest/
    │   └── vendor/
    │       └── manifest/
    ├── fstabs/
    └── pstore/                   # Empty
```

The tree contains no `firmware_folder/`, `firmware/`, `images/`, `stock/`, or `rom/` directory. The actual stock firmware location is `stock_firmware/`; it was identified from its MediaTek scatter files, payload images, and checksum manifest rather than by name alone.

## 3. Stock Firmware: `stock_firmware/`

- **Files:** 36
- **Logical bytes:** 7,649,306,972
- **Allocated bytes:** 7,656,906,240
- **Subdirectories:** 0
- **Format evidence:** MediaTek scatter text/XML, MT6768 payload images, APDB/MDDB database files, and checksum metadata
- **Status:** VERIFIED

### 3.1 Firmware image and payload files

| File | Bytes | Evidence type |
|---|---:|---|
| `boot.img` | 33,554,432 | Boot image payload |
| `dtbo.img` | 8,388,608 | DTBO payload |
| `gz.img` | 2,823,728 | MTK firmware payload |
| `lk.img` | 1,169,168 | Little Kernel bootloader payload |
| `logo.bin` | 1,340,576 | Logo payload |
| `md1img.img` | 51,047,392 | Modem image payload |
| `preloader.img` | 331,200 | Preloader payload |
| `preloader_emmc.img` | 331,200 | Preloader payload |
| `preloader_raw.img` | 329,152 | Preloader payload |
| `preloader_ufs.img` | 331,200 | Preloader payload |
| `preloader_x663_h6915.bin` | 329,152 | Preloader payload referenced by scatter |
| `scp.img` | 664,080 | SCP firmware payload |
| `spmfw.img` | 49,360 | SPM firmware payload |
| `sspm.img` | 505,200 | SSPM firmware payload |
| `super.img` | 7,416,581,384 | Dynamic-partition super image |
| `super_empty.img` | 4,976 | Empty super metadata image |
| `tee.img` | 900,960 | TEE payload |
| `tranfs.img` | 61,588 | Transsion filesystem image |
| `userdata.img` | 114,889,088 | Userdata image |
| `vbmeta.img` | 4,096 | AVB metadata |
| `vbmeta_system.img` | 4,096 | AVB metadata |
| `vbmeta_vendor.img` | 4,096 | AVB metadata |

These byte sizes come from filesystem `stat` data. No image header, filesystem, sparse format, or archive was unpacked.

### 3.2 Scatter, database, and metadata files

| File | Bytes |
|---|---:|
| `APDB_MT6768_S01__W2217` | 216,413 |
| `APDB_MT6768_S01__W2217_ENUM` | 21,235 |
| `Checksum.ini` | 389 |
| `MDDB_InfoCustomAppSrcP_MT6768_S00_MOLY_LR12A_R3_MP_V214_4_P21_1_ulwtg_n.EDB` | 14,857,247 |
| `MT6768_Android_scatter.txt` | 20,828 |
| `MT6768_Android_scatter.xml` | 35,020 |
| `efuse_MT6768.xml` | 2,458 |
| `installed-files-ramdisk.txt` | 81 |
| `installed-files-vendor.txt` | 131,490 |
| `product.map` | 37,955 |
| `system.map` | 162,058 |
| `system_ext.map` | 36,074 |
| `tool_custom.ini` | 78 |
| `vendor.map` | 140,914 |

### 3.3 Scatter cross-check

The scatter file declares 52 partition entries (`SYS0` through `SYS51`). Every non-`NONE` payload named by the scatter is present locally:

`preloader_x663_h6915.bin`, `vbmeta.img`, `vbmeta_system.img`, `vbmeta_vendor.img`, `md1img.img`, `spmfw.img`, `scp.img`, `sspm.img`, `gz.img`, `lk.img`, `logo.bin`, `boot.img`, `dtbo.img`, `tee.img`, `super.img`, `tranfs.img`, and `userdata.img`.

Important observations:

- `vendor_boot_a` and `vendor_boot_b` are declared partitions, but no `vendor_boot.img` file exists in `stock_firmware/`.
- No `recovery.img` file exists.
- No recovery partition is listed in the scatter file, GPT evidence, or `/dev/block/by-name` evidence.
- `preloader.img`, `preloader_emmc.img`, `preloader_raw.img`, `preloader_ufs.img`, and `super_empty.img` are present but are not named as download payloads by the scatter file.
- `super.img` is 7,416,581,384 bytes, while the physical `super` partition is 7,755,374,592 bytes according to `lpdump_super.txt`. Its on-disk sparse/raw representation was not inspected.

## 4. Device Evidence: `x663_stock_dump/`

- **Files:** 364
- **Logical bytes:** 20,947,389
- **Allocated bytes:** 22,173,696
- **Subdirectories:** 21
- **Status:** VERIFIED

### 4.1 Root-level evidence files

| File | Bytes |
|---|---:|
| `block_by_name.txt` | 4,729 |
| `block_mapper.txt` | 2,561 |
| `bootdevice_by_name.txt` | 4,313 |
| `df.txt` | 2,653 |
| `dmesg.txt` | 1,957,528 |
| `dmsetup_table.txt` | 0 |
| `dumpsys_SurfaceFlinger.txt` | 143,870 |
| `dumpsys_audio.txt` | 18,083 |
| `dumpsys_display.txt` | 17,790 |
| `dumpsys_media_codec.txt` | 0 |
| `dumpsys_power.txt` | 221,115 |
| `fastboot_bootloader_vars.txt` | 7,346 |
| `fastbootd_vars.txt` | 3,985 |
| `getprop.txt` | 59,207 |
| `hwservices.txt` | 0 |
| `logcat.txt` | 2,041,091 |
| `logcat_all.txt` | 4,524,074 |
| `logcat_events.txt` | 567,873 |
| `lpdump_super.txt` | 1,900 |
| `lshal.txt` | 51,610 |
| `lshal_debug.txt` | 396,672 |
| `proc_bootprof.txt` | 12,646 |
| `proc_cmdline.txt` | 0 |
| `proc_cpuinfo.txt` | 2,008 |
| `proc_meminfo.txt` | 1,103 |
| `proc_mounts.txt` | 15,808 |
| `proc_partitions.txt` | 4,269 |
| `ps_all.txt` | 56,156 |
| `ps_threads_selinux.txt` | 387,303 |
| `selinux_enforce.txt` | 11 |
| `services.txt` | 14,181 |
| `sgdisk_mmcblk0.txt` | 3,720 |
| `vndservices.txt` | 60 |

### 4.2 Nested evidence

| Directory | Recursive files | Contents |
|---|---:|---|
| `audio_media/` | 14 | Audio policy/configuration and media codec/profile XML |
| `etc_init/` | 227 | Init RC files copied from system and vendor |
| `etc_selinux/` | 47 | Platform/vendor SELinux policy, contexts, mappings, and precompiled policy |
| `etc_vintf/` | 42 | ODM, system, and vendor VINTF manifests and compatibility matrices |
| `fstabs/` | 1 | `fstab.mt6768` |
| `pstore/` | 0 | Empty; no ramoops/pstore crash evidence |

### 4.3 Empty and incomplete evidence

Empty directories:

- `x663_stock_dump/etc_selinux/odm/`
- `x663_stock_dump/pstore/`

Empty files:

- `x663_stock_dump/dmsetup_table.txt`
- `x663_stock_dump/dumpsys_media_codec.txt`
- `x663_stock_dump/etc_init/vendor/init.fpsgo.rc`
- `x663_stock_dump/hwservices.txt`
- `x663_stock_dump/proc_cmdline.txt`

The empty files are retained as evidence gaps. Their cause is UNKNOWN. `fastboot_bootloader_vars.txt` ends with an `unknown command` failure after a successful variable dump, so that capture is partially complete.

### 4.4 Exact duplicate groups

SHA-256 comparison found 18 exact duplicate groups within `x663_stock_dump/`:

- Four audio files duplicated between `audio_media/` and `audio_media/audio/`: `audio_device.xml`, `audio_policy_configuration.xml`, `audio_policy_volumes.xml`, and `aurisys_config.xml`.
- Thirteen vendor SELinux files duplicated between `etc_selinux/vendor/` and `etc_selinux/vendor/selinux/`: `plat_pub_versioned.cil`, `plat_sepolicy_vers.txt`, `precompiled_sepolicy`, both precompiled-policy SHA-256 files, `selinux_denial_metadata`, `vendor_file_contexts`, `vendor_hwservice_contexts`, `vendor_mac_permissions.xml`, `vendor_property_contexts`, `vendor_seapp_contexts`, `vendor_sepolicy.cil`, and `vndservice_contexts`.
- Three identical compatibility mappings: `etc_selinux/system/mapping/{26.0,27.0,28.0}.compat.cil`.

The duplicate paths may represent distinct capture locations. No duplicate was deleted.

## 5. Extracted Partition Data

No complete extracted filesystem tree or extracted partition image was found.

The dump contains copied configuration and policy files from system/vendor/ODM, plus text/log evidence. It does not contain:

- Extracted `system`, `system_ext`, `vendor`, `product`, or `odm` filesystem trees
- Extracted `boot` ramdisk or kernel
- Extracted `vendor_boot` ramdisk
- Extracted `super` logical partitions
- A full raw `super`, `boot`, or `vendor_boot` device image

Status: VERIFIED absence in this workspace; completeness of the source dump is UNKNOWN.

## 6. Important or Potentially Important Paths

| Path | Why it matters | Status |
|---|---|---|
| `stock_firmware/MT6768_Android_scatter.txt` | Authoritative local partition/payload manifest | VERIFIED |
| `stock_firmware/Checksum.ini` | MTK checksum values; not yet validated | VERIFIED present, integrity UNVERIFIED |
| `stock_firmware/super.img` | Contains dynamic logical partitions | VERIFIED present, contents UNKNOWN |
| `stock_firmware/boot.img` | Primary boot/recovery research target | VERIFIED present, contents UNKNOWN |
| `stock_firmware/dtbo.img` | Hardware/device-tree overlay research target | VERIFIED present, contents UNKNOWN |
| `x663_stock_dump/lpdump_super.txt` | Logical partition layout and sizes | VERIFIED |
| `x663_stock_dump/fstabs/fstab.mt6768` | Stock mount, slot, AVB, and encryption flags | VERIFIED |
| `x663_stock_dump/getprop.txt` | Build, device, boot state, and platform properties | VERIFIED |
| `x663_stock_dump/etc_selinux/` | Stock policy baseline | VERIFIED |
| `x663_stock_dump/etc_vintf/` | Stock HAL/VINTF baseline | VERIFIED |
| `x663_stock_dump/pstore/` | Expected crash evidence location, currently empty | VERIFIED empty |
| `git_token.txt` | Potential credential; content not inspected | VERIFIED present, handling BLOCKED |

## 7. Audit-Created Paths

- `.git/`: initialized as an empty repository because none existed, solely to apply the requested local identity.
- `docs/`: created for these reports.

No original file, firmware image, dump file, or directory was changed or removed.
