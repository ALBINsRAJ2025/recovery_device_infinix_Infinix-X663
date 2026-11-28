# X663 Recovery Resource Inventory

**Device:** Infinix X663 (MT6768), project `x663_h6915`
**Task:** TASK 11 — identify recovery-relevant files in the verified logical images, validate ELF and kernel-module compatibility, and record placement.
**Source images:** `firmware_extracted/04_super/logical_images/{vendor_a,system_a,system_ext_a,product_a}.img` (TASK 10, hashes in `firmware_extracted/04_super/reports/source_hashes.txt`).
**Date:** 2026-11-28

No partition was written, formatted, or flashed. No EXT4 resource image was generated. The source images were opened read-only.

---

## 0. Verdict

**Resource identification and compatibility analysis: PASS. Runtime use: UNVERIFIED. Physical test: BLOCKED.**

| Item | Result | Class |
|---|---|---|
| Selected resources | 101 entries: 97 regular files + 4 symlinks | VERIFIED |
| Payload size | 10,421,052 B (9.94 MiB) | VERIFIED |
| Partitions used | `vendor` 91 entries, `system` 10 entries; none from `system_ext` or `product` | VERIFIED |
| ELF objects | 53, all AArch64 / ELF64 / API 31 | VERIFIED |
| Extraction fidelity | 97 of 97 regular files byte-identical to the source image (SHA-256) | VERIFIED |
| Dependencies inside the set | 54 edges, 0 unresolved, 0 pointing outside the set | VERIFIED |
| Dependencies on TWRP | 417 edges to 27 Bionic/recovery library names | INFERRED |
| Kernel modules | 19, all vermagic-match the stock kernel; none required for TWRP core functions | VERIFIED |
| SONAME duplicates with TWRP-provided libraries | 6 | VERIFIED |
| Placement | All 101 entries may live on the EXT4 resource partition; none must be in `boot.img` | INFERRED |

The set is small, self-contained, and inside the 64 MiB `vendor_boot_a` budget with 54.06 MiB of headroom. It is not proven to work: every vendor object is an Android 12 API-31 object that expects the stock `vendor` namespace, and the recovery image must supply a matching Bionic and a linker search path for `/resource`.

---

## 1. Scope and method

### 1.1 Source images

All four logical images from TASK 10 were identified before extraction:

```text
vendor_a.img       ext4   root is /vendor
system_a.img       ext4   root is / (system-as-root), /system subtree
system_ext_a.img   ext4   root is /system_ext
product_a.img      ext4   root is /product
```

`file` and `blkid` report ext4 for all four; no EROFS image exists in this firmware. `fsck.erofs` and `dump.erofs` were available but not applicable.

### 1.2 Extraction and verification

Loop mounting is unavailable in this environment (no `/dev/loop*`, `losetup` permission denied), so extraction uses `debugfs`:

- `7z l -slt` produced the full tree inventory (path, size, mode, uid, gid, inode, symlink target) used for selection.
- `debugfs -R "dump <path> <out>"` extracted regular files.
- `debugfs -R "ea_get <path> security.selinux"` captured the SELinux label.
- Modes and mtimes were restored from the inventory; symlinks were recreated from the recorded target.

Verification (`firmware_extracted/07_resources/reports/verify_extraction.py`, result in `verification.txt`):

```text
manifest rows        : 101
regular files        : 97
symlinks             : 4
total payload bytes  : 10421052 (9.94 MiB)
size/mode/sha checks : 97 files
problems             : 0
```

Every regular file was compared byte-for-byte with the same path read from the source image with `debugfs cat`. Per-file hashes are in `reports/sha256.csv`.

### 1.3 Environment limits

Three limits affect the artefacts, not the analysis:

1. **`chown` is a no-op.** The environment runs without `CAP_CHOWN`; `chown` returns 0 but ownership stays `0:0`. Original uid/gid are recorded in `resource_manifest.csv` and `selinux_xattrs.csv` and must be applied when the image is built.
2. **SELinux labels cannot be applied.** The staging tree sits in an Android app-data domain whose filesystem forces `u:object_r:app_data_file:s0:c...`; `setxattr(security.selinux)` is silently overridden. Labels are recorded from the images and must be applied at image build time.
3. **The repository is on a FUSE mount that rejects `symlink()`.** The authoritative tree is `/root/x663_task11/`; the repository mirror contains regular files only, and the four symlinks are listed in `reports/symlinks.csv`.

---

## 2. Filesystem and layout identification

| Image | Filesystem | Root | Entries | Uncompressed bytes | Role in this task |
|---|---|---|---:|---:|---|
| `vendor_a.img` | ext4 | `/vendor` | 2,507 | 1,001,411,035 | primary source |
| `system_a.img` | ext4 | `/` | — | — | Bionic-adjacent system libraries |
| `system_ext_a.img` | ext4 | `/system_ext` | — | — | inspected, nothing selected |
| `product_a.img` | ext4 | `/product` | — | — | inspected, nothing selected |

`vendor` has 2,507 entries. Its filesystem is 920.7 MiB; the logical file sizes total ≈955 MiB, the difference being consistent with sparse camera and resource payloads (used blocks are 917.9 MiB). The selected set is 1.0 % of the logical total.

ODM content lives inside the vendor image at `vendor/odm/`; there is no separate ODM partition. It contains `etc/build.prop`, `etc/group`, `etc/passwd`, and four per-SIM VINTF manifests. None is staged.

---

## 3. Selection summary

Selection is the union of six dependency closures computed from the vendor ELF scan. Each closure starts from a seed set and follows `DT_NEEDED` through the four partition inventories, stopping at library names that TWRP 12.1 is expected to provide.

| Category | Entries | Bytes | MiB | Purpose |
|---|---:|---:|---:|---|
| `display_min` | 17 | 1,121,341 | 1.07 | gralloc/ion/mapper minimum for a framebuffer path |
| `keymaster_client` | 21 | 2,057,477 | 1.96 | keymaster/gatekeeper client libraries for FBE decryption |
| `keymaster_service` | 12 | 975,168 | 0.93 | keymaster 4.1, gatekeeper 1.0, attestation, kmsetkey services |
| `tee` | 9 | 485,494 | 0.46 | Trustonic TEE client and gatekeeper implementations |
| `tee_service` | 8 | 796,576 | 0.76 | Trustonic TEE 1.1 HIDL service and its HIDL memory deps |
| `tee_daemon` | 45 | 6,183,844 | 5.90 | `mcDriverDaemon` and the trusted-app registry it loads |
| **Union** | **101** | **10,421,052** | **9.94** | |

Categories overlap; the union is not the sum. `display_full` (54 entries, 9.03 MiB) was computed and rejected: it pulls `hwcomposer.mt6768.so`, the PQ stack, and `libxml2.so`, which needs `libandroidicu.so` from the i18n APEX — a dependency that does not exist in the system image.

Per-category and per-entry detail is in `reports/closure_summary.txt`, `reports/closure.json`, and `reports/resource_manifest.csv`.

---

## 4. Placement model

### 4.1 `boot.img` versus `/resource`

TWRP's own recovery binary, `libminui`, Bionic, and the recovery filesystem tools are built into `boot.img` by the TWRP build. **No entry in this inventory must be in `boot.img`.** All 101 may live on the EXT4 resource partition at `/resource`, mounted read-only after storage init and before decryption, per `docs/VENDOR_BOOT_RESOURCE_PARTITION_FEASIBILITY.md` §9.

The consequence is a hard ordering rule: the resource partition must mount before any process that needs these libraries starts. Recovery must still boot to its UI and mount `boot`/`super`/`data` without `/resource`; if the partition is missing or corrupt, the affected features degrade and report, they do not block boot.

### 4.2 Linker search path

All 53 ELF objects have **no `DT_RPATH` and no `DT_RUNPATH`**; the six executables use the interpreter `/system/bin/linker64`. The stock Android 12 linker finds vendor libraries through a generated namespace configuration (`/linkerconfig/ld.config.txt`), not through a file in the system image — `system/etc/ld.config.txt` does not exist in `system_a.img`.

Therefore placing the libraries at `/resource/lib64` is not sufficient by itself. The recovery image must do one of:

1. add `/resource/lib64` (and `/resource/lib64/hw` for the HAL implementations) to the namespace used to launch these services, in the recovery linker configuration; or
2. bind-mount or symlink the resource tree into the vendor search path before starting the services.

Option 1 is the design that matches the read-only, optional-partition model. It is **INFERRED** and must be validated on the built recovery image.

### 4.3 SELinux

Labels were read from the images and are recorded per file in `reports/selinux_xattrs.csv`. They must be applied when the EXT4 image is created; this environment cannot set them. The distribution is:

| Label | Files |
|---|---:|
| `u:object_r:mobicore_vendor_file:s0` | 44 |
| `u:object_r:vendor_file:s0` | 33 |
| `u:object_r:system_lib_file:s0` | 10 |
| `u:object_r:same_process_hal_file:s0` | 8 |
| `u:object_r:hal_gatekeeper_default_exec:s0` | 1 |
| `u:object_r:hal_keymaster_default_exec:s0` | 1 |
| `u:object_r:hal_keymaster_attestation_exec:s0` | 1 |
| `u:object_r:hal_tee_default_exec:s0` | 1 |
| `u:object_r:trustonic_kmsetkey_ca_exec:s0` | 1 |
| `u:object_r:mobicore_exec:s0` | 1 |

TWRP normally runs permissive. If the recovery policy is enforcing, the recovery domain needs a narrow rule to read `/resource` and execute the six `*_exec` types; the whole partition must not be relabelled.

---

## 5. Full resource inventory

Legend for **TWRP use**:

- **yes** — loadable as-is: AArch64, API 31, every dependency resolves inside the set or to a TWRP-provided library.
- **optional** — only for a diagnosed display defect. TWRP's `libminui` draws through fbdev/DRM; it does not use MTK gralloc in the normal path.
- **conditional** — the vendor copy has the same SONAME as a library TWRP builds. Use the vendor copy only if the recovery build's own copy is absent or proven incompatible.

All rows: **placement = `resource_partition`**.

| # | Partition | Path | Type | Size (B) | ABI | Mode | SELinux | Categories | TWRP use |
|---:|---|---|---|---:|---|---|---|---|---|
| 1 | system | `system/lib64/android.hardware.graphics.common@1.0.so` | file | 10472 | 64-bit AArch64 | `-rw-r--r--` | `system_lib_file` | display min | yes |
| 2 | system | `system/lib64/android.hardware.graphics.common@1.1.so` | file | 10488 | 64-bit AArch64 | `-rw-r--r--` | `system_lib_file` | display min | yes |
| 3 | system | `system/lib64/android.hardware.graphics.common@1.2.so` | file | 10520 | 64-bit AArch64 | `-rw-r--r--` | `system_lib_file` | display min | yes |
| 4 | system | `system/lib64/android.hardware.graphics.mapper@4.0.so` | file | 124976 | 64-bit AArch64 | `-rw-r--r--` | `system_lib_file` | display min | yes |
| 5 | system | `system/lib64/android.hidl.memory.token@1.0.so` | file | 75264 | 64-bit AArch64 | `-rw-r--r--` | `system_lib_file` | tee service | yes |
| 6 | system | `system/lib64/android.hidl.memory@1.0.so` | file | 120944 | 64-bit AArch64 | `-rw-r--r--` | `system_lib_file` | tee service | yes |
| 7 | system | `system/lib64/libbacktrace.so` | file | 159656 | 64-bit AArch64 | `-rw-r--r--` | `system_lib_file` | display min | yes |
| 8 | system | `system/lib64/libhidlmemory.so` | file | 25008 | 64-bit AArch64 | `-rw-r--r--` | `system_lib_file` | tee service | yes |
| 9 | system | `system/lib64/libunwindstack.so` | file | 569064 | 64-bit AArch64 | `-rw-r--r--` | `system_lib_file` | display min | yes |
| 10 | system | `system/lib64/libutilscallstack.so` | file | 23552 | 64-bit AArch64 | `-rw-r--r--` | `system_lib_file` | display min | yes |
| 11 | vendor | `app/mcRegistry/020b0000000000000000000000000000.drbin` | file | 33139 | data | `-rw-r--r--` | `mobicore_vendor_file` | tee daemon | yes |
| 12 | vendor | `app/mcRegistry/020b0000000000000000000000000000.tlbin` | file | 33139 | data | `-rw-r--r--` | `mobicore_vendor_file` | tee daemon | yes |
| 13 | vendor | `app/mcRegistry/020f0000000000000000000000000000.drbin` | file | 35115 | data | `-rw-r--r--` | `mobicore_vendor_file` | tee daemon | yes |
| 14 | vendor | `app/mcRegistry/020f0000000000000000000000000000.tlbin` | file | 35115 | data | `-rw-r--r--` | `mobicore_vendor_file` | tee daemon | yes |
| 15 | vendor | `app/mcRegistry/030b0000000000000000000000000000.drbin` | file | 14211 | data | `-rw-r--r--` | `mobicore_vendor_file` | tee daemon | yes |
| 16 | vendor | `app/mcRegistry/030b0000000000000000000000000000.tlbin` | file | 14211 | data | `-rw-r--r--` | `mobicore_vendor_file` | tee daemon | yes |
| 17 | vendor | `app/mcRegistry/05120000000000000000000000000000.drbin` | file | 14211 | data | `-rw-r--r--` | `mobicore_vendor_file` | tee daemon | yes |
| 18 | vendor | `app/mcRegistry/05120000000000000000000000000000.tlbin` | file | 14211 | data | `-rw-r--r--` | `mobicore_vendor_file` | tee daemon | yes |
| 19 | vendor | `app/mcRegistry/05120000000000000000000000000001.drbin` | file | 15763 | data | `-rw-r--r--` | `mobicore_vendor_file` | tee daemon | yes |
| 20 | vendor | `app/mcRegistry/05120000000000000000000000000001.tlbin` | file | 15763 | data | `-rw-r--r--` | `mobicore_vendor_file` | tee daemon | yes |
| 21 | vendor | `app/mcRegistry/06090000000000000000000000000000.drbin` | file | 14043 | data | `-rw-r--r--` | `mobicore_vendor_file` | tee daemon | yes |
| 22 | vendor | `app/mcRegistry/06090000000000000000000000000000.tlbin` | file | 14043 | data | `-rw-r--r--` | `mobicore_vendor_file` | tee daemon | yes |
| 23 | vendor | `app/mcRegistry/0706000000000000000000000000004d.tlbin` | file | 162947 | data | `-rw-r--r--` | `mobicore_vendor_file` | tee daemon | yes |
| 24 | vendor | `app/mcRegistry/07060000000000000000000000007169.drbin` | file | 61467 | data | `-rw-r--r--` | `mobicore_vendor_file` | tee daemon | yes |
| 25 | vendor | `app/mcRegistry/07060000000000000000000000007169.tlbin` | file | 61467 | data | `-rw-r--r--` | `mobicore_vendor_file` | tee daemon | yes |
| 26 | vendor | `app/mcRegistry/07061000000000000000000000000000.tlbin` | file | 13827 | data | `-rw-r--r--` | `mobicore_vendor_file` | tee daemon | yes |
| 27 | vendor | `app/mcRegistry/07070000000000000000000000000000.drbin` | file | 25795 | data | `-rw-r--r--` | `mobicore_vendor_file` | tee daemon | yes |
| 28 | vendor | `app/mcRegistry/07070000000000000000000000000000.tlbin` | file | 25795 | data | `-rw-r--r--` | `mobicore_vendor_file` | tee daemon | yes |
| 29 | vendor | `app/mcRegistry/07170000000000000000000000000000.drbin` | file | 6979 | data | `-rw-r--r--` | `mobicore_vendor_file` | tee daemon | yes |
| 30 | vendor | `app/mcRegistry/07170000000000000000000000000000.tlbin` | file | 6979 | data | `-rw-r--r--` | `mobicore_vendor_file` | tee daemon | yes |
| 31 | vendor | `app/mcRegistry/08020000000000000000000000007169.tabin` | file | 22219 | data | `-rw-r--r--` | `mobicore_vendor_file` | tee daemon | yes |
| 32 | vendor | `app/mcRegistry/08030000000000000000000000000000.tabin` | file | 15539 | data | `-rw-r--r--` | `mobicore_vendor_file` | tee daemon | yes |
| 33 | vendor | `app/mcRegistry/08040000000000000000000000003419.tabin` | file | 14491 | data | `-rw-r--r--` | `mobicore_vendor_file` | tee daemon | yes |
| 34 | vendor | `app/mcRegistry/08050000000000000000000000003419.drbin` | file | 14611 | data | `-rw-r--r--` | `mobicore_vendor_file` | tee daemon | yes |
| 35 | vendor | `app/mcRegistry/08050000000000000000000000003419.tlbin` | file | 14611 | data | `-rw-r--r--` | `mobicore_vendor_file` | tee daemon | yes |
| 36 | vendor | `app/mcRegistry/08070000000000000000000000008270.drbin` | file | 57387 | data | `-rw-r--r--` | `mobicore_vendor_file` | tee daemon | yes |
| 37 | vendor | `app/mcRegistry/08070000000000000000000000008270.tlbin` | file | 57387 | data | `-rw-r--r--` | `mobicore_vendor_file` | tee daemon | yes |
| 38 | vendor | `app/mcRegistry/08090000000000000000000000000000.tabin` | file | 21651 | data | `-rw-r--r--` | `mobicore_vendor_file` | tee daemon | yes |
| 39 | vendor | `app/mcRegistry/08110000000000000000000000000000.tabin` | file | 56147 | data | `-rw-r--r--` | `mobicore_vendor_file` | tee daemon | yes |
| 40 | vendor | `app/mcRegistry/09010000000000000000000000000000.tabin` | file | 26819 | data | `-rw-r--r--` | `mobicore_vendor_file` | tee daemon | yes |
| 41 | vendor | `app/mcRegistry/09030000000000000000000000008270.tabin` | file | 22291 | data | `-rw-r--r--` | `mobicore_vendor_file` | tee daemon | yes |
| 42 | vendor | `app/mcRegistry/09190000000000000000000000000000.tabin` | file | 8851 | data | `-rw-r--r--` | `mobicore_vendor_file` | tee daemon | yes |
| 43 | vendor | `app/mcRegistry/40188311faf343488db888ad39496f9a.drbin` | file | 14619 | data | `-rw-r--r--` | `mobicore_vendor_file` | tee daemon | yes |
| 44 | vendor | `app/mcRegistry/40188311faf343488db888ad39496f9a.tlbin` | file | 14619 | data | `-rw-r--r--` | `mobicore_vendor_file` | tee daemon | yes |
| 45 | vendor | `app/mcRegistry/5020170115e016302017012521300000.drbin` | file | 16611 | data | `-rw-r--r--` | `mobicore_vendor_file` | tee daemon | yes |
| 46 | vendor | `app/mcRegistry/5020170115e016302017012521300000.tlbin` | file | 16611 | data | `-rw-r--r--` | `mobicore_vendor_file` | tee daemon | yes |
| 47 | vendor | `app/mcRegistry/511ead0a000000000000000000000000.tabin` | file | 2326619 | data | `-rw-r--r--` | `mobicore_vendor_file` | tee daemon | yes |
| 48 | vendor | `app/mcRegistry/85fbf4ccc2fd4a32922a4e90c56179de.tabin` | file | 1663467 | data | `-rw-r--r--` | `mobicore_vendor_file` | tee daemon | yes |
| 49 | vendor | `app/mcRegistry/9073f03a9618383bb1856eb3f990babd.drbin` | file | 25251 | data | `-rw-r--r--` | `mobicore_vendor_file` | tee daemon | yes |
| 50 | vendor | `app/mcRegistry/9073f03a9618383bb1856eb3f990babd.tlbin` | file | 25251 | data | `-rw-r--r--` | `mobicore_vendor_file` | tee daemon | yes |
| 51 | vendor | `app/mcRegistry/98fb95bcb4bf42d26473eae48690d7ea.tabin` | file | 22219 | data | `-rw-r--r--` | `mobicore_vendor_file` | tee daemon | yes |
| 52 | vendor | `app/mcRegistry/ce4550edbcb1662566b006ebcb303050.tabin` | file | 155379 | data | `-rw-r--r--` | `mobicore_vendor_file` | tee daemon | yes |
| 53 | vendor | `app/mcRegistry/df1edda8627911e980ae507b9d9a7e7d.tabin` | file | 42027 | data | `-rw-r--r--` | `mobicore_vendor_file` | tee daemon | yes |
| 54 | vendor | `app/mcRegistry/e97c270ea5c44c58bcd3384a2fa2539e.tabin` | file | 178571 | data | `-rw-r--r--` | `mobicore_vendor_file` | tee daemon | yes |
| 55 | vendor | `bin/hw/android.hardware.gatekeeper@1.0-service` | file | 11160 | 64-bit AArch64 | `-rwxr-xr-x` | `hal_gatekeeper_default_exec` | keymaster service | yes |
| 56 | vendor | `bin/hw/android.hardware.keymaster@4.1-service.trustonic` | file | 97824 | 64-bit AArch64 | `-rwxr-xr-x` | `hal_keymaster_default_exec` | keymaster service | yes |
| 57 | vendor | `bin/hw/vendor.mediatek.hardware.keymaster_attestation@1.1-service` | file | 11128 | 64-bit AArch64 | `-rwxr-xr-x` | `hal_keymaster_attestation_exec` | keymaster service | yes |
| 58 | vendor | `bin/hw/vendor.trustonic.tee@1.1-service` | file | 73544 | 64-bit AArch64 | `-rwxr-xr-x` | `hal_tee_default_exec` | tee service | yes |
| 59 | vendor | `bin/kmsetkey_ca.trustonic` | file | 19440 | 64-bit AArch64 | `-rwxr-xr-x` | `trustonic_kmsetkey_ca_exec` | keymaster service | yes |
| 60 | vendor | `bin/mcDriverDaemon` | file | 732376 | 64-bit AArch64 | `-rwxr-xr-x` | `mobicore_exec` | tee daemon | yes |
| 61 | vendor | `lib64/android.hardware.gatekeeper@1.0.so` | file | 88648 | 64-bit AArch64 | `-rw-r--r--` | `vendor_file` | keymaster client,keymaster service | yes |
| 62 | vendor | `lib64/android.hardware.keymaster@3.0.so` | file | 161664 | 64-bit AArch64 | `-rw-r--r--` | `vendor_file` | keymaster client,keymaster service | yes |
| 63 | vendor | `lib64/android.hardware.keymaster@4.0.so` | file | 193360 | 64-bit AArch64 | `-rw-r--r--` | `vendor_file` | keymaster client,keymaster service | yes |
| 64 | vendor | `lib64/android.hardware.keymaster@4.1.so` | file | 134616 | 64-bit AArch64 | `-rw-r--r--` | `vendor_file` | keymaster client,keymaster service | yes |
| 65 | vendor | `lib64/android.hidl.allocator@1.0.so` | file | 75848 | 64-bit AArch64 | `-rw-r--r--` | `vendor_file` | tee service | yes |
| 66 | vendor | `lib64/hw/android.hardware.gatekeeper@1.0-impl.so` | file | 15960 | 64-bit AArch64 | `-rw-r--r--` | `vendor_file` | keymaster client | yes |
| 67 | vendor | `lib64/hw/gatekeeper.default.so` | link | 20 | link | `lrw-r--r--` | `vendor_file` | tee | yes |
| 68 | vendor | `lib64/hw/gatekeeper.trustonic.so` | link | 18 | link | `lrw-r--r--` | `vendor_file` | tee | yes |
| 69 | vendor | `lib64/hw/gralloc.default.so` | file | 20080 | 64-bit AArch64 | `-rw-r--r--` | `same_process_hal_file` | display min | optional |
| 70 | vendor | `lib64/hw/kmsetkey.default.so` | link | 21 | link | `lrw-r--r--` | `vendor_file` | keymaster client | yes |
| 71 | vendor | `lib64/hw/kmsetkey.trustonic.so` | file | 19600 | 64-bit AArch64 | `-rw-r--r--` | `vendor_file` | keymaster client | yes |
| 72 | vendor | `lib64/hw/libMcGatekeeper.so` | file | 19800 | 64-bit AArch64 | `-rw-r--r--` | `vendor_file` | tee | yes |
| 73 | vendor | `lib64/hw/libSoftGatekeeper.so` | file | 28496 | 64-bit AArch64 | `-rw-r--r--` | `vendor_file` | tee | yes |
| 74 | vendor | `lib64/libMcClient.so` | file | 58688 | 64-bit AArch64 | `-rw-r--r--` | `vendor_file` | keymaster client,keymaster service,tee | yes |
| 75 | vendor | `lib64/libTEECommon.so` | file | 58688 | 64-bit AArch64 | `-rw-r--r--` | `vendor_file` | tee | yes |
| 76 | vendor | `lib64/libcppbor_external.so` | file | 65544 | 64-bit AArch64 | `-rw-r--r--` | `vendor_file` | keymaster client | yes |
| 77 | vendor | `lib64/libcppcose_rkp.so` | file | 58496 | 64-bit AArch64 | `-rw-r--r--` | `vendor_file` | keymaster client | yes |
| 78 | vendor | `lib64/libged.so` | file | 66448 | 64-bit AArch64 | `-rw-r--r--` | `same_process_hal_file` | display min | optional |
| 79 | vendor | `lib64/libgralloc_extra.so` | file | 27840 | 64-bit AArch64 | `-rw-r--r--` | `same_process_hal_file` | display min | optional |
| 80 | vendor | `lib64/libgralloc_metadata.so` | file | 10664 | 64-bit AArch64 | `-rw-r--r--` | `same_process_hal_file` | display min | optional |
| 81 | vendor | `lib64/libgralloctypes_mtk.so` | file | 19272 | 64-bit AArch64 | `-rw-r--r--` | `same_process_hal_file` | display min | optional |
| 82 | vendor | `lib64/libgz_uree.so` | file | 15240 | 64-bit AArch64 | `-rw-r--r--` | `vendor_file` | tee | yes |
| 83 | vendor | `lib64/libion_mtk.so` | file | 14752 | 64-bit AArch64 | `-rw-r--r--` | `same_process_hal_file` | display min | optional |
| 84 | vendor | `lib64/libion_ulit.so` | file | 10456 | 64-bit AArch64 | `-rw-r--r--` | `same_process_hal_file` | display min | yes |
| 85 | vendor | `lib64/libkeymaster4.so` | file | 94672 | 64-bit AArch64 | `-rw-r--r--` | `vendor_file` | keymaster client | conditional |
| 86 | vendor | `lib64/libkeymaster41.so` | file | 48232 | 64-bit AArch64 | `-rw-r--r--` | `vendor_file` | keymaster client,keymaster service | yes |
| 87 | vendor | `lib64/libkeymaster4_1support.so` | file | 139296 | 64-bit AArch64 | `-rw-r--r--` | `vendor_file` | keymaster client | conditional |
| 88 | vendor | `lib64/libkeymaster4support.so` | file | 108328 | 64-bit AArch64 | `-rw-r--r--` | `vendor_file` | keymaster client | conditional |
| 89 | vendor | `lib64/libkeymaster_messages.so` | file | 109520 | 64-bit AArch64 | `-rw-r--r--` | `vendor_file` | keymaster client | conditional |
| 90 | vendor | `lib64/libkeymaster_portable.so` | file | 507344 | 64-bit AArch64 | `-rw-r--r--` | `vendor_file` | keymaster client | conditional |
| 91 | vendor | `lib64/libkmsetkey.so` | file | 10720 | 64-bit AArch64 | `-rw-r--r--` | `vendor_file` | keymaster client | yes |
| 92 | vendor | `lib64/libladder.so` | file | 23792 | 64-bit AArch64 | `-rw-r--r--` | `same_process_hal_file` | display min | yes |
| 93 | vendor | `lib64/libmtk_drvb.so` | link | 21 | link | `lrw-r--r--` | `vendor_file` | display min | optional |
| 94 | vendor | `lib64/libpuresoftkeymasterdevice.so` | file | 73072 | 64-bit AArch64 | `-rw-r--r--` | `vendor_file` | keymaster client | conditional |
| 95 | vendor | `lib64/libsoft_attestation_cert.so` | file | 19288 | 64-bit AArch64 | `-rw-r--r--` | `vendor_file` | keymaster client | yes |
| 96 | vendor | `lib64/mt6768/libmtk_drvb.so` | file | 19288 | 64-bit AArch64 | `-rw-r--r--` | `vendor_file` | display min | optional |
| 97 | vendor | `lib64/vendor.mediatek.hardware.keymaster_attestation@1.0.so` | file | 70792 | 64-bit AArch64 | `-rw-r--r--` | `vendor_file` | keymaster client,keymaster service | yes |
| 98 | vendor | `lib64/vendor.mediatek.hardware.keymaster_attestation@1.1.so` | file | 79616 | 64-bit AArch64 | `-rw-r--r--` | `vendor_file` | keymaster client,keymaster service | yes |
| 99 | vendor | `lib64/vendor.trustonic.tee.tui@1.0.so` | file | 121424 | 64-bit AArch64 | `-rw-r--r--` | `vendor_file` | tee service | yes |
| 100 | vendor | `lib64/vendor.trustonic.tee@1.0.so` | file | 141576 | 64-bit AArch64 | `-rw-r--r--` | `vendor_file` | tee,tee service | yes |
| 101 | vendor | `lib64/vendor.trustonic.tee@1.1.so` | file | 162968 | 64-bit AArch64 | `-rw-r--r--` | `vendor_file` | tee,tee service | yes |

---

## 6. Subsystem notes

### 6.1 Display

Evidence: the kernel registers `mtkfb` (`disp driver(2) mtkfb_probe end`), the LCM is `ili7835a_fhdp_dsi_cmd_edo_edo_x663` at 1080×2400, and the GPU is Mali; `libged.so` is MTK's GPU energy/debug interface. TWRP does not use the Android graphics stack for its UI; it uses `libminui` over the framebuffer. The display set is therefore a fallback for a device that cannot bring the framebuffer up through fbdev.

`libged.so` reads GPU utilization and is not needed to draw. `gralloc.default.so`, `libgralloc_extra.so`, `libgralloc_metadata.so`, `libgralloctypes_mtk.so`, `libion_mtk.so`, `libmtk_drvb.so`, and `libladder.so` are reachable only through the gralloc path. The whole group is `optional`.

The full HWC path (`hwcomposer.mt6768.so`, `libdpframework.so`, `libpq_prot.so`, `vendor.mediatek.hardware.pq@2.*`) is excluded. It adds 8 MiB and an unsatisfiable `libandroidicu.so` dependency, and TWRP has no use for a hardware composer.

### 6.2 Keymaster, gatekeeper, and attestation

The stock decryption path is:

```text
vold -> IKeymasterDevice (android.hardware.keymaster@4.1)
     -> android.hardware.keymaster@4.1-service.trustonic
     -> libkeymaster4.so, libkeymaster41.so, libMcClient.so
     -> TEE
```

Gatekeeper follows the same pattern through `android.hardware.gatekeeper@1.0-service` and `libSoftGatekeeper.so` / `libMcGatekeeper.so`.

The service definition from `vendor/etc/init/android.hardware.keymaster@4.1-service.trustonic.rc`:

```text
service vendor.keymaster-4-1-trustonic /vendor/bin/hw/android.hardware.keymaster@4.1-service.trustonic
    class early_hal
    user system
    group system drmrpc
```

The stock service runs as `class early_hal` with group `drmrpc`; a recovery redeclaration must preserve both, because the service starts early and must reach the TEE device nodes. The TWRP device tree must redeclare this service; the stock `.rc` file is not staged.

Six libraries in this group (`libkeymaster4.so`, `libkeymaster4support.so`, `libkeymaster4_1support.so`, `libkeymaster_messages.so`, `libkeymaster_portable.so`, `libpuresoftkeymasterdevice.so`) are also built by TWRP 12.1. Shipping both is a SONAME collision: whichever directory the linker searches first wins. They are marked `conditional`. The safe build is to let TWRP provide them and stage only `libkeymaster41.so`, the HIDL interfaces, the attestation libraries, `libkmsetkey.so`, and the services. The inventory keeps the vendor copies because the closure proves the dependency, not the resolution.

### 6.3 Trustonic TEE

`vendor.trustonic.tee@1.1-service` exposes `vendor.trustonic.tee@1.0` and `@1.1`, and needs the HIDL memory libraries from the system image (`android.hidl.memory@1.0.so`, `android.hidl.memory.token@1.0.so`, `libhidlmemory.so`) plus `android.hidl.allocator@1.0.so` from vendor. Those three system libraries, plus `android.hidl.allocator@1.0.so` from vendor, are the TEE service dependencies and are included.

`libTEECommon.so` and `libgz_uree.so` are client-side helpers. `libMcClient.so` is the common client used by keymaster, kmsetkey, and gatekeeper; it needs only Bionic.

### 6.4 TEE driver daemon and trusted-app registry

`mcDriverDaemon` is the userspace half of the Trustonic driver. Its strings show the paths it uses:

```text
/dev/mobicore
/dev/mobicore-user
/vendor/app/mcRegistry
/data/vendor/mcRegistry
```

`vendor/etc/ueventd.rc` defines the nodes:

```text
/dev/mobicore             0600   system     system
/dev/mobicore-user        0666   system     system
/dev/t-base-tui           0666   system     system
```

The 44 files under `vendor/app/mcRegistry` are the driver and trusted-application binaries (`*.drbin`, `*.tlbin`, `*.tabin`). They are data, not ELF, and `mcDriverDaemon` loads them by name. Without them the keymaster service can open the driver but cannot run a trusted application, so decryption fails.

This group is the largest single item in the set: 5.20 MiB of registry payload plus the 732 KB daemon. It is included because the keymaster service links `libMcClient.so`, and `libMcClient.so` is only useful with a running driver daemon.

Two of the registry entries are large (`511ead0a…tabin` 2.33 MiB and `85fbf4cc…tabin` 1.66 MiB). If image size ever becomes a constraint, these are the first candidates for a per-feature split; there is no evidence yet which trusted application owns them, so they are kept.

### 6.5 Storage

`/data` is f2fs with `fscompress` and file-based encryption (`fstab.mt6768`). The kernel configuration embedded in `boot.img` has the required support built in:

```text
CONFIG_F2FS_FS=y
CONFIG_F2FS_FS_COMPRESSION=y
CONFIG_F2FS_FS_ENCRYPTION=y
CONFIG_F2FS_TRAN_GC=y
CONFIG_TRAN_F2FS_DEFRAGMENT=y
```

No vendor module is needed to mount or read `/data`. TWRP's own `libf2fs` and `libext2fs` handle the filesystem; the keymaster/TEE set above handles the key.

### 6.6 USB

The kernel has the gadget and configfs stack built in (`CONFIG_USB_GADGET=y`, `CONFIG_USB_CONFIGFS=y`, `CONFIG_USB_CONFIGFS_F_FS=y`, `CONFIG_USB_CONFIGFS_MASS_STORAGE=y`), and `dmesg` shows the MTK MUSB controller probing. `udc_lib.ko` is **not** a USB driver: its symbols are `deflate_*`, `crc32_combine_`, and `udcChecksum`, i.e. a data-compression helper. No USB resource is required from the vendor partition.

### 6.7 Firmware

`vendor/firmware` holds 43 files (2.84 MiB):

- `gt9886_*` and `gt1151_*` — Goodix touch controller firmware and configuration.
- `WIFI_RAM_CODE_*`, `soc1_0_*`, `wifi.cfg`, `WMT_SOC.cfg`, `BT_FW.cfg` — connectivity firmware.
- `mt6631_fm_*`, `fm_cust.cfg` — FM radio.
- `fs1801.fsm`, `lib3a.ccu`, `remoteproc_scp`, `Conf_MultipleTest.ini`.

The X663 touch panel is FocalTech, not Goodix: `dmesg` reports `HEHUI_FT3519_00 x663`, chip id `0x5452`, and the FTS driver binds to `ili7835a_fhdp_dsi_cmd_edo_edo_x663`. The FocalTech firmware lives in the touch driver, not in `vendor/firmware`. The Goodix images are for a different panel variant and must not be loaded.

There is no `firmware_mnt` reference in `vendor/etc`, no `vendor/firmware_mnt` directory, and no firmware file is required by TWRP.

---

## 7. Configuration references (not staged)

These files were inspected and are recorded in `reports/config_references.csv`. None is copied into the resource image: TWRP supplies its own init, ueventd, and recovery fstab, and copying the stock ones would override recovery behaviour.

| Path | Size (B) | Mode | SELinux | Purpose | Staging | TWRP action |
|---|---:|---|---|---|---|---|
| `etc/fstab.mt6768` | 3897 | `-rw-r--r--` | `vendor_configs_file` | stock mount table: logical partitions, /data f2fs with fscompress and FBE | not_staged | reference only; TWRP uses its own recovery.fstab |
| `etc/ueventd.rc` | 6038 | `-rw-r--r--` | `vendor_configs_file` | stock device-node ownership and permissions, including /dev/mobicore | not_staged | carry the /dev/mobicore, /dev/mobicore-user, /dev/t-base-tui rules into the TWRP ueventd |
| `etc/init/hw/init.mt6768.rc` | 40448 | `-rw-r--r--` | `vendor_configs_file` | MTK platform init actions, services, and property triggers | not_staged | reference only; TWRP init.recovery.mt6768.rc must declare only what recovery needs |
| `etc/init/android.hardware.keymaster@4.1-service.trustonic.rc` | 163 | `-rw-r--r--` | `vendor_configs_file` | keymaster 4.1 Trustonic HAL service definition (class early_hal, user system, group system drmrpc) | not_staged | redeclare the service in the TWRP device tree with the same executable, user, and group |
| `etc/init/android.hardware.gatekeeper@1.0-service.rc` | 199 | `-rw-r--r--` | `vendor_configs_file` | gatekeeper 1.0 HAL service definition (class hal, user system) | not_staged | redeclare only if gatekeeper is required for the chosen decryption path |
| `etc/init/vendor.trustonic.tee@1.1-service.rc` | 111 | `-rw-r--r--` | `vendor_configs_file` | Trustonic TEE 1.1 HIDL service definition (class hal, user system) | not_staged | redeclare only if the TEE service must run in recovery |
| `etc/init/trustonic.mc_kmsetkey_ca.rc` | 143 | `-rw-r--r--` | `vendor_configs_file` | kmsetkey Trustonic CA oneshot service (class late_start) | not_staged | reference only; key provisioning is not a recovery operation |
| `etc/init/tee.rc` | 1647 | `-rw-r--r--` | `vendor_configs_file` | TEE init actions: /mnt/vendor/persist, mcRegistry, key_provisioning directories | not_staged | reference for the directories mcDriverDaemon expects |
| `etc/init/trustonic.rc` | 3356 | `-rw-r--r--` | `vendor_configs_file` | Trustonic init actions and property triggers | not_staged | reference only |
| `etc/init/init.f2fs_compress_ko.rc` | 56 | `-rw-r--r--` | `vendor_configs_file` | insmod of /vendor/lib/modules/f2fs_compress.ko on boot | not_staged | reference only; the path in this file does not match the shipped module name f2fs_compress_ko.ko |
| `etc/vintf/manifest.xml` | 21222 | `-rw-r--r--` | `vendor_configs_file` | vendor HAL manifest: keymaster, gatekeeper, TEE, and other vendor interfaces | not_staged | reference for the HAL versions the resource libraries implement |
| `etc/vintf/compatibility_matrix.xml` | 1167 | `-rw-r--r--` | `vendor_configs_file` | vendor compatibility matrix | not_staged | reference only |
| `odm/etc/build.prop` | 1249 | `-rw-------` | `vendor_configs_file` | ODM properties | not_staged | reference only |
| `odm/etc/vintf/manifest_dsds.xml` | 4700 | `-rw-r--r--` | `vendor_configs_file` | ODM manifest, dual-SIM variant | not_staged | reference only |
| `odm/etc/vintf/manifest_qsqs.xml` | 8146 | `-rw-r--r--` | `vendor_configs_file` | ODM manifest, quad-SIM variant | not_staged | reference only |
| `odm/etc/vintf/manifest_ss.xml` | 2971 | `-rw-r--r--` | `vendor_configs_file` | ODM manifest, single-SIM variant | not_staged | reference only |
| `odm/etc/vintf/manifest_tsts.xml` | 6423 | `-rw-r--r--` | `vendor_configs_file` | ODM manifest, triple-SIM variant | not_staged | reference only |

---

## 8. Kernel modules

`vendor/lib/modules` holds 19 `.ko` files (6,763,768 B) plus `modules.alias`, `modules.dep`, `modules.load`, and `modules.softdep`. Every module carries:

```text
vermagic=4.19.191-g20c2dd72f5fd-dirty SMP preempt mod_unload modversions aarch64
```

which matches the stock kernel (`Linux version 4.19.191-g20c2dd72f5fd-dirty`, `docs/BOOT_IMAGE_FORENSICS.md` §"Kernel version"). All 19 are AArch64 and ABI-compatible with the stock kernel; none depends on another module (`depends=` is empty in every `.modinfo`).

| Module | Size (B) | vermagic | Recovery relevance | Reason |
|---|---:|---|---|---|
| `app_defrag.ko` | 27416 | match | not_needed | app memory defrag; not used by TWRP |
| `bt_drv_connac1x.ko` | 91088 | match | not_needed | Bluetooth driver; not used by TWRP |
| `connfem.ko` | 69384 | match | not_needed | connectivity front-end; not used by TWRP |
| `f2fs_compress_ko.ko` | 14144 | match | optional | Transsion cloud compression whitelist; core f2fs compression is built in (CONFIG_F2FS_FS_COMPRESSION=y) |
| `fmradio_drv_mt6631.ko` | 391048 | match | not_needed | FM radio driver; not used by TWRP |
| `fpsgo.ko` | 61536 | match | not_needed | MTK performance governor; not used by TWRP |
| `gps_drv.ko` | 49008 | match | not_needed | GNSS driver; not used by TWRP |
| `memfusion.ko` | 55864 | match | not_needed | memory fusion; not used by TWRP |
| `met.ko` | 4448 | match | not_needed | MTK event tracing; not used by TWRP |
| `mm_defrag_ko.ko` | 10200 | match | not_needed | memory defrag; not used by TWRP |
| `resmonitor.ko` | 44840 | match | not_needed | MTK resource monitor; not used by TWRP |
| `trace_mmstat.ko` | 32944 | match | not_needed | memory tracing; not used by TWRP |
| `tran_fre.ko` | 105904 | match | not_needed | Transsion FRE memory feature; not used by TWRP |
| `tran_gc_ko.ko` | 92816 | match | not_needed | Transsion f2fs GC; CONFIG_F2FS_TRAN_GC=y is built in |
| `trancare.ko` | 66832 | match | not_needed | Transsion care service; not used by TWRP |
| `udc_lib.ko` | 46552 | match | not_needed | data-compression helper (zlib deflate symbols), not a USB controller; USB gadget/configfs is built in |
| `wlan_drv_gen4m.ko` | 3911096 | match | not_needed | WiFi driver; TWRP does not use WiFi |
| `wmt_chrdev_wifi.ko` | 73112 | match | not_needed | WiFi char device; not used by TWRP |
| `wmt_drv.ko` | 1615536 | match | not_needed | connectivity core; only for WiFi/BT/FM/GPS |

**Conclusion: no vendor module is required for TWRP.** The functions that matter to recovery are built into the kernel, not modular:

| Function | Kernel config | Class |
|---|---|---|
| f2fs core and compression | `CONFIG_F2FS_FS=y`, `CONFIG_F2FS_FS_COMPRESSION=y` | VERIFIED |
| f2fs encryption | `CONFIG_F2FS_FS_ENCRYPTION=y` | VERIFIED |
| ext4, JBD2, dm-crypt, dm-verity | `y` | VERIFIED |
| USB gadget/configfs | `CONFIG_USB_GADGET=y`, `CONFIG_USB_CONFIGFS=y` | VERIFIED |
| GPT and MMC block | `CONFIG_EFI_PARTITION=y`, `CONFIG_MMC_BLOCK=y` | VERIFIED |

`f2fs_compress_ko.ko` is marked `optional` rather than `not_needed` because it is the only module whose absence could plausibly change `/data` behaviour: it implements a Transsion cloud-controlled compression whitelist. The core compression codec is built in, so a plain mount and read work without it.

One stock inconsistency is recorded: `vendor/etc/init/init.f2fs_compress_ko.rc` runs `insmod /vendor/lib/modules/f2fs_compress.ko`, but the shipped file is `f2fs_compress_ko.ko`. The path in the `.rc` does not exist. `modules.load` lists the real name, so normal boot loads it through the module loader. A recovery init must use the real filename.

---

## 9. Vendor tree coverage and exclusions

The vendor image was inventoried in full and the priority areas extracted for analysis:

| Area | Entries | Bytes | Review | Staged |
|---|---:|---:|---|---|
| `lib64` | 789 | 690,663,241 | yes | 41 |
| `lib` | 481 | 161,817,462 | yes (32-bit, no recovery need) | 0 |
| `bin` | 321 | 26,532,622 | yes | 6 |
| `etc` | 687 | 25,145,810 | yes | 0 (reference only) |
| `data` | 70 | 76,362,352 | inventory only (camera/NVRAM data) | 0 |
| `res` | 8 | 10,057,123 | inventory only (audio/resource images) | 0 |
| `app` | 58 | 5,502,720 | yes | 44 (`mcRegistry`) |
| `firmware` | 44 | 2,844,540 | yes | 0 |
| `thh` | 7 | 2,346,597 | yes (Trustonic TA payloads) | 0 |
| `overlay`, `odm`, `*_dlkm`, props, `lost+found` | 42 | 138,568 | yes | 0 |

Rejected deliberately:

- **`vendor/lib` (32-bit).** Every recovery-relevant object is 64-bit. The 32-bit `libminijail.so` and the `-ndk_platform` stubs that remain unresolved in the full vendor graph are not on any recovery path.
- **`vendor/thh`.** Trustonic trusted-application payloads, including an ELF32 L4Re object (`interp rom/libld-l4.so`). They are TEE-side, not host-side, and are not loadable by recovery.
- **`vendor/data` and `vendor/res`.** Camera tuning data and audio resource images.
- **`vendor/firmware`.** See §6.7.
- **All 19 kernel modules.** See §8.
- **`display_full`.** See §6.1.
- **`vendor/bin` symlink farm.** Most entries point at `toybox_vendor`; `bin/tee` is the toybox applet, not the Trustonic daemon.

---

## 10. Budget

| Item | Bytes | MiB |
|---|---:|---:|
| `vendor_boot_a` hard limit | 67,108,864 | 64.00 |
| Selected payload | 10,421,052 | 9.94 |
| EXT4 metadata allowance (≈4 %, 1 KiB inodes) | ≈450,000 | ≈0.43 |
| **Projected image** | **≈10,871,052** | **≈10.37** |
| **Headroom** | **≈56,237,812** | **≈53.63** |

The payload is 15.5 % of the partition. The 64 MiB limit is not a constraint for this design; the risk is correctness, not size. If the `tee_daemon` registry is later trimmed, the set drops below 4.1 MiB.

---

## 11. Verification status

| Check | Result | Class |
|---|---|---|
| Images are ext4, not EROFS | confirmed | VERIFIED |
| Source image hashes match TASK 10 | confirmed | VERIFIED |
| Extraction byte-identical, 97/97 | `verification.txt` | VERIFIED |
| Modes restored | 97/97 match manifest | VERIFIED |
| Symlinks restored | 4/4 match manifest | VERIFIED |
| SELinux labels captured | 97/97 read from image | VERIFIED |
| SELinux labels applied to staging tree | not possible here | BLOCKED |
| Ownership applied | not possible here | BLOCKED |
| ELF architecture and API level | 53/53 AArch64, API 31 | VERIFIED |
| Dependency closure complete | 0 unresolved in set | VERIFIED |
| TWRP-provided resolution | 417 edges, 27 names | INFERRED |
| Linker namespace plan | not implemented | UNVERIFIED |
| Kernel module ABI | 19/19 vermagic match | VERIFIED |
| Module required by TWRP | none | VERIFIED (core), INFERRED (optional paths) |
| Libraries load in recovery | not tested | UNVERIFIED |
| Decryption works | not tested | UNVERIFIED |
| Physical boot | not attempted | BLOCKED |

---

## 12. Open items before generating the image

1. Decide the SONAME policy for the six keymaster duplicates (§6.2). Recommendation: drop the vendor copies and let TWRP provide them.
2. Implement the linker search path for `/resource` (§4.2) and verify it on the built recovery ramdisk.
3. Confirm the `mcDriverDaemon` socket path and whether `libMcClient.so` reaches the daemon directly or through a `/dev/socket` endpoint. The binary's strings show the device nodes and registry paths but not the client transport.
4. Apply uid/gid and SELinux labels at image build time, in an environment with `CAP_CHOWN` and a filesystem that accepts `security.selinux`.
5. Decide whether `display_min` is staged at all, or kept as a build-time option.
6. Validate the TWRP-provided library list against the actual recovery ramdisk; 27 names are currently INFERRED.

---

## 13. Non-actions

- No EXT4 filesystem image was created.
- No partition was written, formatted, or flashed.
- No file in `stock_firmware/` or `x663_stock_dump/` was modified.
- No file was copied from another device or firmware.
- `firmware_extracted/` is not committed.
