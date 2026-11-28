# X663 Recovery Hardware Dependencies

**Device:** Infinix X663 (MT6768), project `x663_h6915`
**Task:** TASK 12 — state exactly what a TWRP 12.1 recovery environment depends on for each hardware function, with the source of every dependency.
**Companions:** `docs/MEDIATEK_HARDWARE_ANALYSIS.md` (TASK 12), `docs/RECOVERY_RESOURCE_INVENTORY.md` (TASK 11), `docs/LIBRARY_DEPENDENCY_ANALYSIS.md` (TASK 11), `docs/BOOT_IMAGE_FORENSICS.md` (TASK 09)
**Date:** 2026-11-28

This document proposes dependencies; it does not implement them. Nothing was built, flashed, or booted. Every source path is taken from the stock images or the live device dump, and every row carries an evidence class.

---

## 0. Verdict

| Question | Answer | Class |
|---|---|---|
| Does recovery need to write any MediaTek platform partition? | No | VERIFIED (content), INFERRED (TWRP behaviour) |
| Does recovery need `preloader` or `lk` at runtime? | No; both have already executed | VERIFIED |
| Does recovery need `gz` or `logo`? | No | VERIFIED |
| Does recovery need `md1img`, `scp`, `sspm`, `spmfw`? | No | VERIFIED |
| Does recovery need `tee.img` as a file? | No | VERIFIED |
| Does recovery need the TEE at runtime? | Yes, for FBE decryption, through `/dev/mobicore` | INFERRED |
| Does recovery need `tranfs`? | No | VERIFIED |
| Are display, touch, USB, storage, charger, thermal driven in-kernel? | Yes | VERIFIED (config + dmesg) |
| Is any vendor userspace required for those six? | No | VERIFIED (drivers built in), INFERRED (TWRP uses them directly) |
| Which hardware function needs vendor userspace? | FBE / keymaster / gatekeeper only | INFERRED |
| How large is that userspace set? | 101 entries, 9.94 MiB (TASK 11 selection) | VERIFIED |
| Is it validated in recovery? | No | UNVERIFIED |

The recovery dependency surface is much smaller than the platform firmware suggests. Nine of the ten platform images have no recovery role at all, and the six hardware blocks TWRP uses are all kernel-resident. The only real userspace dependency is the Trustonic keymaster/gatekeeper path needed to unlock an FBE-encrypted `/data`.

---

## 1. Dependency model

A recovery environment on this device has three layers:

| Layer | Provider | Recovery dependency |
|---|---|---|
| Boot chain | Boot ROM, preloader, LK, ATF/TEE, GZ | none; already complete before recovery runs |
| Kernel | `Image` inside `boot.img` | all hardware drivers; TWRP cannot replace them |
| Userspace | TWRP ramdisk plus `/resource` | TWRP binaries, plus the FBE set from TASK 11 |

The boundary is the kernel. Anything the kernel drives is available to recovery without a vendor file. Anything that requires a trusted application must cross `/dev/mobicore` and therefore needs the vendor daemon, the client library, and the registry payloads.

---

## 2. State when recovery starts

By the time the recovery ramdisk runs, the following are already true (VERIFIED from the boot chain and `dmesg`):

| Component | State | Evidence |
|---|---|---|
| eMMC | initialised, GPT readable | `mmcblk0: ... 58.2 GiB` |
| DRAM | trained | preloader |
| Display | panel powered, framebuffer allocated | `disphal_allocate_fb`, `disp_probe` |
| Touch | probe PASS | `[TPD] Touch Panel Device Probe PASS!` |
| USB | MUSB host/peripheral registered | `musb_probe`, `MUSB HDRC host driver` |
| Charger / gauge | battery registered | `[BAT_probe] power_supply_register Battery Success` |
| Thermal | zones registered | `tscpu_bind binding OK`, `mtktspmic_register_thermal` |
| TEE | `/dev/mobicore` live | `mobicore_probe`, `nq_start` |
| SCP / SSPM | coprocessors up | `[SCP] loader image mem`, `SSPM platform service is ready` |
| Modem | ccci registered | `[ccci1/md]register modem` |

Recovery therefore inherits a fully initialised platform. It does not re-run any boot stage.

---

## 3. Platform partitions recovery must preserve

These partitions are not recovery dependencies, but they are prerequisites for the device to boot at all. Recovery must never write them.

| Partition | Block device | Size | Why it must be preserved | Class |
|---|---|---:|---|---|
| `preloader` | `/dev/block/mmcblk0boot0` (alias `preloader_a`), `/dev/block/mmcblk0boot1` (alias `preloader_b`) | 512 KiB | Boot ROM entry point; a bad write bricks the device | VERIFIED |
| `lk_a` / `lk_b` | `mmcblk0p26` / `mmcblk0p39` | 2 MiB | second boot stage; loads TEE, GZ, kernel | VERIFIED |
| `gz_a` / `gz_b` | `mmcblk0p25` / `mmcblk0p38` | 16 MiB | secure monitor; required for the secure world | VERIFIED |
| `tee_a` / `tee_b` | `mmcblk0p31` / `mmcblk0p44` | 6 MiB | ATF + TEE; required for FBE and keymaster | VERIFIED |
| `md1img_a` / `md1img_b` | `mmcblk0p21` / `mmcblk0p34` | 128 MiB | modem; required for telephony after boot | VERIFIED |
| `scp_a` / `scp_b` | `mmcblk0p23` / `mmcblk0p36` | 6 MiB | sensor hub firmware | VERIFIED |
| `sspm_a` / `sspm_b` | `mmcblk0p24` / `mmcblk0p37` | 1 MiB | low-power firmware | VERIFIED |
| `spmfw_a` / `spmfw_b` | `mmcblk0p22` / `mmcblk0p35` | 1 MiB | suspend/resume firmware | VERIFIED |
| `logo_a` / `logo_b` | `mmcblk0p27` / `mmcblk0p40` | 8 MiB | boot splash shown before recovery | VERIFIED |
| `tranfs` | `mmcblk0p46` | 307.9 MiB | Transsion scratch ext4; may hold vendor state | VERIFIED |

`preloader` is the highest-risk item because it is outside the GPT and outside every normal flashing path. TWRP has no reason to touch it and must not offer to.

There is one extra hazard. The unit exposes the preloader twice more through device-mapper (VERIFIED: `x663_stock_dump/block_by_name.txt`):

| Alias | Target | Hazard |
|---|---|---|
| `preloader_raw_a` | `/dev/block/mapper/pl_a` | writable handle to the raw preloader |
| `preloader_raw_b` | `/dev/block/mapper/pl_b` | writable handle to the raw preloader |

`pl_a`/`pl_b` are the only mapper devices on the unit. Any recovery code that enumerates `/dev/block/mapper/*` or backs up "all partitions" will find them. They must be excluded from backup, restore, wipe, and image-install paths.

`tranfs` is not required by recovery, but it is not recovery's property either. It is left untouched.

---

## 4. Hardware dependencies of the recovery environment

### 4.1 Kernel-resident dependencies

These functions need no file. The driver is compiled into the stock kernel and is therefore present in the recovery kernel as long as recovery reuses the stock kernel `Image` inside `boot.img`.

| Function | Dependency | Exact source | Reason | Class |
|---|---|---|---|---|
| Display | `mtkfb` + LCM driver | `CONFIG_MTK_FB=y`, `CONFIG_CUSTOM_KERNEL_LCM="rm692c9… ili7835a…"` in the stock kernel `Image` | TWRP draws through the framebuffer | VERIFIED |
| Backlight | PWM driver | same kernel | panel must be lit | VERIFIED |
| Touch | `mtk-tpd` + FocalTech FT3519 | `CONFIG_TOUCHSCREEN_MTK=y`, `CONFIG_TOUCHSCREEN_MTK_FOCALTECH_TS=y` | TWRP input | VERIFIED |
| USB device | MUSB HDRC + configfs | `CONFIG_USB_MTK_HDRC=y`, `CONFIG_USB_GADGET=y`, `CONFIG_USB_CONFIGFS=y` | adb / fastboot / mtp | VERIFIED |
| USB host (OTG) | MUSB dual role | `CONFIG_MTK_MUSB_DUAL_ROLE=y`, `CONFIG_USB_MTK_OTG=y` | USB-OTG drives | VERIFIED |
| Storage | `mtk-msdc` + CQHCI | `CONFIG_MMC_MTK=y`, `CONFIG_MMC_CQHCI=y` | partition access | VERIFIED |
| Filesystems | ext4, f2fs, loop, dm | `CONFIG_EXT4_FS=y`, `CONFIG_F2FS_FS=y`, `CONFIG_BLK_DEV_LOOP=y`, `CONFIG_BLK_DEV_DM=y` | mount `/data`, `/metadata`, images | VERIFIED |
| Battery / charger | `fgauge`, `MTK_CHARGER`, `RT9470D`, `HL7138` | `CONFIG_MTK_CHARGER=y`, `CONFIG_CHARGER_RT9470D=y`, `CONFIG_CHARGER_HL7138=y` | battery state and charging | VERIFIED |
| Thermal | MTK thermal | `CONFIG_MTK_LEGACY_THERMAL=y`, `CONFIG_MTK_THERMAL=y` | autonomous throttling | VERIFIED |
| TEE transport | `mobicore` | `CONFIG_TRUSTONIC_TEE_SUPPORT=y` | `/dev/mobicore` | VERIFIED |
| Vibrator / keys | MTK keypad, MTK vibrator | `CONFIG_KEYBOARD_MTK=y`, `CONFIG_MTK_VIBRATOR=y` | hardware keys, haptics | VERIFIED |

No vendor `.ko` is required for any of these. TASK 11 confirmed 19 modules with matching vermagic but none needed by TWRP.

### 4.2 Userspace dependency: FBE / keymaster / gatekeeper

This is the only hardware function where recovery needs vendor userspace. It is required to unlock an FBE-encrypted `/data`; it is not required to boot recovery or to use any other function.

| Dependency | Exact source path | Reason | Class |
|---|---|---|---|
| Keymaster 4.1 service | `/vendor/bin/hw/android.hardware.keymaster@4.1-service.trustonic` | derives and unwraps the FBE key | VERIFIED |
| Keymaster HIDL 4.1 | `/vendor/lib64/android.hardware.keymaster@4.1.so` | HIDL stub | VERIFIED |
| Keymaster 4.0 | `/vendor/lib64/android.hardware.keymaster@4.0.so` | version fallback | VERIFIED |
| Keymaster 3.0 | `/vendor/lib64/android.hardware.keymaster@3.0.so` | version fallback | VERIFIED |
| Keymaster support | `/vendor/lib64/libkeymaster4_1support.so` | implementation support | VERIFIED |
| Keymaster support | `/vendor/lib64/libkeymaster4support.so` | implementation support | VERIFIED |
| Keymaster messages | `/vendor/lib64/libkeymaster_messages.so` | request/response encoding | VERIFIED |
| Keymaster portable | `/vendor/lib64/libkeymaster_portable.so` | software fallback path | VERIFIED |
| Keymaster 4.1 core | `/vendor/lib64/libkeymaster41.so` | core | VERIFIED |
| Keymaster 4.0 core | `/vendor/lib64/libkeymaster4.so` | core | VERIFIED |
| Trustonic client | `/vendor/lib64/libMcClient.so` | talks to the daemon | VERIFIED |
| TEE common | `/vendor/lib64/libTEECommon.so` | shared TEE helpers | VERIFIED |
| TEE daemon | `/vendor/bin/mcDriverDaemon` | owns `/dev/mobicore` | VERIFIED |
| TEE registry | `/vendor/app/mcRegistry/*.drbin`, `*.tlbin`, `*.tabin` (44 payloads, 5.20 MiB) | trusted applications | VERIFIED |
| Trustonic TEE service | `/vendor/bin/hw/vendor.trustonic.tee@1.1-service` | HIDL TEE service | VERIFIED |
| Trustonic TEE HIDL | `/vendor/lib64/vendor.trustonic.tee@1.1.so` | HIDL stub | VERIFIED |
| Trustonic TEE HIDL | `/vendor/lib64/vendor.trustonic.tee@1.0.so` | HIDL stub | VERIFIED |
| Trustonic TUI | `/vendor/lib64/vendor.trustonic.tee.tui@1.0.so` | secure UI channel | VERIFIED |
| Gatekeeper service | `/vendor/bin/hw/android.hardware.gatekeeper@1.0-service` | credential verification | VERIFIED |
| Gatekeeper impl | `/vendor/lib64/hw/gatekeeper.trustonic.so` → `/vendor/lib64/hw/libMcGatekeeper.so` | Trustonic gatekeeper backend | VERIFIED |
| Gatekeeper soft | `/vendor/lib64/hw/libSoftGatekeeper.so` | fallback | VERIFIED |
| Gatekeeper HIDL | `/vendor/lib64/android.hardware.gatekeeper@1.0.so` | HIDL stub | VERIFIED |
| Gatekeeper impl stub | `/vendor/lib64/hw/android.hardware.gatekeeper@1.0-impl.so` | implementation glue | VERIFIED |
| Keymaster attestation | `/vendor/bin/hw/vendor.mediatek.hardware.keymaster_attestation@1.1-service` | attestation | VERIFIED |
| Attestation HIDL | `/vendor/lib64/vendor.mediatek.hardware.keymaster_attestation@1.1.so` | HIDL stub | VERIFIED |
| Keybox tool | `/vendor/bin/kmsetkey_ca.trustonic` | keybox provisioning | VERIFIED |
| kmsetkey impl | `/vendor/lib64/hw/kmsetkey.trustonic.so` | keybox backend | VERIFIED |
| HIDL memory | `/system/lib64/android.hidl.memory@1.0.so` | HIDL transport | VERIFIED |
| HIDL memory token | `/system/lib64/android.hidl.memory.token@1.0.so` | HIDL transport | VERIFIED |
| HIDL memory helper | `/system/lib64/libhidlmemory.so` | HIDL transport | VERIFIED |
| HIDL allocator | `/vendor/lib64/android.hidl.allocator@1.0.so` | HIDL transport | VERIFIED |
| Unwind / backtrace | `/system/lib64/libunwindstack.so`, `libbacktrace.so`, `libutilscallstack.so` | crash reporting path | VERIFIED |

The full closure is the TASK 11 selection: **101 entries (97 files + 4 symlinks), 10,421,052 B (9.94 MiB), 91 vendor + 10 system**. Per-closure sizes:

| Closure | Entries | Size | Role |
|---|---:|---:|---|
| `keymaster_client` | 21 | 1.96 MiB | client-side keymaster |
| `keymaster_service` | 12 | 0.93 MiB | keymaster service |
| `tee` | 9 | 0.46 MiB | TEE base libraries |
| `tee_daemon` | 45 | 5.90 MiB | daemon + registry |
| `tee_service` | 8 | 0.76 MiB | Trustonic HIDL service |
| `display_min` | 17 | 1.07 MiB | gralloc/mapper minimum |

`display_min` is included because the keymaster service and TWRP share the graphics mapper; it is not a display requirement in itself.

### 4.3 Display userspace

Recovery does not need the MediaTek HWC or PQ stack. The panel is driven by the kernel, and TWRP renders through the framebuffer.

| Candidate | Decision | Reason | Class |
|---|---|---|---|
| `display_min` (gralloc/mapper minimum) | keep | shared with keymaster service | INFERRED |
| `display_full` (HWC, PQ, `libdpframework`) | reject | adds ~8 MiB and requires `libandroidicu.so` from the i18n APEX, which is absent | VERIFIED |

---

## 5. Explicit non-dependencies

| Item | Why it is not a dependency | Class |
|---|---|---|
| `preloader.img` | executed by Boot ROM before recovery exists | VERIFIED |
| `lk.img` | executed before the kernel | VERIFIED |
| `gz.img` | secure world only | VERIFIED |
| `md1img.img` | telephony only | VERIFIED |
| `scp.img` | sensors only | VERIFIED |
| `sspm.img` | low-power only | VERIFIED |
| `spmfw.img` | suspend/resume only | VERIFIED |
| `logo.bin` | splash only | VERIFIED |
| `tranfs.img` | empty scratch ext4 | VERIFIED |
| `vendor/firmware/remoteproc_scp` | 32 zero bytes; not firmware | VERIFIED |
| Goodix `gt9886` / `gt1151` firmware | unit probes FocalTech FT3519 only | VERIFIED |
| Audio HAL and `audio_policy_configuration.xml` | recovery has no audio path | VERIFIED |
| Sensors HAL and sub-HAL | recovery uses no sensors | VERIFIED |
| Thermal HAL | kernel throttles autonomously | VERIFIED |
| `mtkpower` HIDL | performance hints only | VERIFIED |
| USB HAL `usb@1.2-service-mediatekv2` | recovery uses configfs directly | INFERRED |
| Composer / allocator HIDL services | recovery renders through the framebuffer | INFERRED |
| All 19 kernel modules | none required; vermagic matches but TWRP does not need them | VERIFIED |

---

## 6. Deployment model for the FBE set

The FBE set is too large for the boot ramdisk and is not needed for every recovery operation. TASK 11 established the intended model:

| Aspect | Decision | Class |
|---|---|---|
| Storage | custom ext4 image on the repurposed `vendor_boot` partition (64 MiB) | VERIFIED (partition size), INFERRED (design) |
| Mount point | `/resource` | INFERRED |
| Bootstrap | TWRP-critical files stay in the boot ramdisk | INFERRED |
| Linker | `/resource` needs an explicit namespace entry; no RPATH/RUNPATH exists in any selected ELF | VERIFIED |
| SELinux | labels must be applied at image build time; they cannot be set in this environment | VERIFIED |
| Ownership | must be applied at image build time; `chown` is a no-op here | VERIFIED |

This model keeps the boot ramdisk self-contained and makes the vendor userspace optional at runtime.

---

## 7. Risk

| Risk | Impact | Mitigation | Class |
|---|---|---|---|
| TEE registry payload subset wrong | FBE unlock fails at the TEE, not the linker | stage all 44 payloads; test unlock | UNVERIFIED |
| `mcDriverDaemon` transport mismatch | client cannot reach the daemon | verify `/dev/mobicore` and socket path at runtime | UNVERIFIED |
| Bionic revision drift | vendor objects fail to load | build and test against the actual TWRP 12.1 ramdisk | UNVERIFIED |
| SELinux enforcing in recovery | `/resource` access denied | add explicit policy for the resource types | UNVERIFIED |
| Linker namespace missing `/resource` | libraries not found | add namespace entry at build time | UNVERIFIED |
| Accidental write to `preloader` | hard brick | exclude the boot region from every recovery path | VERIFIED (design) |
| Backup/restore of `pl_a` or `pl_b` | hard brick, because the mapper handle reaches the preloader | exclude `/dev/block/mapper/pl_*` explicitly | VERIFIED (alias exists) |
| `tranfs` treated as disposable | possible vendor state loss | leave `tranfs` untouched | INFERRED |

---

## 8. Validation status

| Check | Status |
|---|---|
| Platform images identified and hashed | PASS |
| Kernel drivers for display, touch, USB, storage, charger, thermal | PASS (config + dmesg) |
| Vendor userspace set dependency-closed | PASS (TASK 11, 0 unresolved) |
| Userspace set fits the 64 MiB resource partition | PASS (9.94 MiB) |
| Userspace set loads in recovery | UNVERIFIED |
| FBE unlock in recovery | UNVERIFIED |
| `/resource` linker namespace | UNVERIFIED |
| SELinux policy for `/resource` | UNVERIFIED |
| Physical boot of a built recovery | BLOCKED (requires explicit authorisation) |

Nothing in this document has been tested on hardware. Compilation and static analysis are not hardware verification.
