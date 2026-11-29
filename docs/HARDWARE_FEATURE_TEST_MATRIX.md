# X663 Hardware Feature Test Matrix

**Task:** TASK 16 — implementation blueprint
**Device:** Infinix Note 11 X663, MT6768 family, Android 12 / SDK 31
**Date:** 2026-11-29
**Status:** prerequisites identified from stock evidence; no TWRP feature is
claimed working before its physical test

## 1. Test order and status rules

Order: display/touch → ADB/logging → read-only storage/dynamic partitions →
resource baseline → backup/restore proof → optional USB/MTP/SD → FBE last.
Every feature remains **BLOCKED** until its stated physical test passes.
"Driver present" is a prerequisite, not a passing result.

## 2. Matrix

| Feature | Stock evidence and implementation prerequisites | Physical test and pass criterion | Negative test / failure handling | Current status |
|---|---|---|---|---|
| Display | `CONFIG_MTK_FB=y`; panel `ili7835a_fhdp_dsi_cmd_edo_edo_x663`; 1080×2400, 60 Hz, `RGBx_8888`; `TW_THEME=portrait_hdpi`, density 480 | TWRP main, mount, backup and reboot screens render at native geometry with no tearing, colour inversion or clipped controls; capture screenshot with `fb2png` if available | black/wrong-colour/garbled screen stops optional work; inspect framebuffer format and LK panel selection, do not switch to DRM | BLOCKED |
| Backlight | `/sys/class/leds/lcd-backlight/brightness`; stock PWM range 0–1023 | Set low/medium/high levels and restore the original; screen remains readable and path never becomes unwritable | if write is denied, fix measured sysfs/SELinux access rather than changing to a 255-scale assumption | BLOCKED |
| Touch | FocalTech FT3519, `mtk-tpd` input2; `CONFIG_TOUCHSCREEN_MTK_FOCALTECH_TS=y`; probe PASS in stock `dmesg` | Exercise every screen edge and each required button; coordinates and orientation match, no phantom release or multi-touch requirement | incorrect orientation is corrected only with a measured input mapping; no Goodix firmware is added | BLOCKED |
| Physical keys / vibration | `mtk-kpd` input1 and MTK vibrator built in; DTBO records key mapping | Verify power/volume navigation and one deliberate vibration if TWRP exposes it | missing haptics is recorded as unsupported; no effect on touch fallback | UNVERIFIED |
| Internal eMMC and by-name map | `CONFIG_MMC_MTK=y`, `CONFIG_MMC_BLOCK=y`, CQHCI; 58-name by-name capture; exact GPT | Enumerate block devices and compare selected names/indices/sizes with GPT; read-only mount `/metadata` and a permitted logical partition | any preloader/raw-preloader alias in a backup/write list is a hard FAIL; stop rather than probe-write | BLOCKED |
| Dynamic partitions | `PRODUCT_USE_DYNAMIC_PARTITIONS=true`; `liblp`/`lptools`; metadata 10.2, `main_a` populated, `main_b` zero-size | `lpdump` matches stock; `system_a`, `vendor_a`, `product_a`, `system_ext_a` resolve and mount read-only through `slotselect,logical` | no metadata rewrite, no raw-super backup and no attempt to boot slot B as Android | BLOCKED |
| `/data` and `/metadata` mapping | `/dev/block/by-name/userdata` is f2fs/FBE; `/dev/block/by-name/md_udc` is ext4 metadata | Without decrypting, verify raw device identity, filesystem detection and safe read-only metadata mount; no resize or format | wrong FS, checksum or encryption error is logged and leaves data untouched | BLOCKED |
| External microSD | `mtk-msdc externdevice` at `11240000.mmc`; stock fstab wildcard; captured card initialisation ends in `error -110` | Insert a known-good card, verify hotplug detection, VFAT/exFAT read-only mount, file hash and safe unmount | current stock log does not prove card presence or successful mount; no adoptable-storage/encryption test | UNVERIFIED |
| USB OTG host | MUSB dual-role and `CONFIG_USB_MTK_OTG=y`; `/devices/platform/mt_usb*` mapping; stock OTG control exists | Attach a known VFAT USB drive, verify role switch, read-only mount and file hash, then safe removal | no OTG drive is claimed from controller presence alone; do not enable adoptable storage | UNVERIFIED |
| USB configfs / FunctionFS | MUSB HDRC, `CONFIG_USB_CONFIGFS=y`, `CONFIG_USB_F_FS=y`, `CONFIG_USB_CONFIGFS_F_FS=y`; stock controller name `musb-hdrc` | Verify gadget creation, UDC bind/unbind and clean transitions among none/ADB/fastboot; no hung cable state | controller error is diagnosed before adding MTP; do not replace with another device's controller path | BLOCKED |
| ADB | stock recovery contains `minadbd`; selected TWRP supplies `adbd` and FunctionFS; `twrp_X663-user` does not imply root access | Host detects recovery, `adb shell` runs, `adb pull` retrieves a log and a small known file, `adb push` transfers only to an approved temporary directory | if user-mode restrictions apply, record them; do not alter cmdline or SELinux to force root | BLOCKED |
| fastbootd | stock `fastbootd` present; `TW_INCLUDE_FASTBOOTD=true`; live fastbootd variables exist | Host lists fastbootd, reads `current-slot` and partition sizes, then performs a read-only backup/getvar operation | no flash command is used in the feature probe; slot B is not selected | BLOCKED |
| MTP | TWRP builds MTP when not excluded; MUSB/FFS present; device-specific configfs MTP function must be proven | After ADB/fastboot is stable, enable conditional `init.recovery.usb.rc`, enumerate MTP on host and copy a small file in both directions | if configfs function or host enumeration fails, MTP stays unsupported while ADB remains available | BLOCKED |
| ADB sideload | requires working ADB and TWRP sideload service; no vendor `update_engine_sideload` dependency assumed | Start sideload and transfer a harmless test package, cancelling before any apply/write step; hash the transferred file | failed transfer leaves partitions unchanged; a real OTA is not used as a first test | BLOCKED |
| Backup | partition map and hard exclusions defined; `dump_image`/TWRP backup path available | Back up a permitted partition to an approved location and compare the backup hash/size with a direct read | any `preloader*`, `pl_a/b`, `mmcblk0boot*`, `lk*`, `seccfg`, `nvram`, `otp` or raw-super inclusion is a hard FAIL | BLOCKED |
| Restore | verified current `boot_a` backup, stock `boot.img`, fastboot access and explicit user approval | Restore the approved stock image to `boot_a`, confirm normal Android boot, then confirm the backup can be restored again if authorised | do not test restore on preloader, slot B, super or userdata; stock restore removes TWRP and Magisk | BLOCKED |
| FBE decryption | stock FBE v2, `aes-256-xts:aes-256-cts`, metadata keys, Trustonic gatekeeper; crypto/FBE modules, keymaster/TEE path and SELinux/linker gates | Only after restore proof: with user present, attempt the correct credential, mount `/data`, read one known file hash, then unmount cleanly | wrong credential, TEE/HAL/binder/AVC error or missing resource is reported as unsupported; never retry destructively or format `/data` | UNVERIFIED |
| Trustonic transport | kernel `/dev/mobicore`; exact ueventd modes `0600/0666 system system`; optional registry and `mcDriverDaemon` | Verify node modes, start `mcDriverDaemon` first, inspect process, socket/IPC and AVC log before keymaster tests | missing node/library/service is a contained optional-feature failure; no permissive policy or infinite restart | BLOCKED |
| Reboot: recovery/bootloader | TWRP reboot actions and LK/fastboot paths | Reboot to recovery and to bootloader separately; confirm expected mode and host visibility each time | `fastboot boot` is not assumed or used as the test mechanism | BLOCKED |
| Reboot: system / slot behaviour | recovery replaces Android boot on slot A; slot-B logical images are zero-size | After stock `boot_a` restoration, reboot to Android and verify normal boot; do not select slot B | a "reboot system" into TWRP before restoration is documented behaviour, not a bootloop | BLOCKED |
| Logs and diagnostics | TWRP recovery log, `dmesg`, optional logd/logcat modules, `/tmp` tmpfs; SELinux enforcing | Capture `/tmp/recovery.log`, kernel log and properties over ADB; identify first error and preserve logs off-device | no automatic retry or permissive mode hides an error; metadata log persistence is tested only after metadata mounts safely | BLOCKED |
| Battery and charging report | stock battery registration and `/sys/class/power_supply`; `CONFIG_MTK_CHARGER=y`; selected TWRP health modules | Compare capacity/status/current with Android readings, then connect/disconnect charger and observe a state change | implausible or absent values are recorded; do not invent a battery path or claim fuel-gauge accuracy | BLOCKED |
| Thermal / RAM pressure | stock thermal zones are kernel-managed; `MemTotal=3,853,760 kB`; no resource tmpfs staging | During UI, storage and resource tests, record memory and temperature; no payload-sized tmpfs growth or OOM occurs | high pressure stops optional payload work; it is not solved by moving bootstrap files to `/resource` | BLOCKED |
| AVB / verified state reporting | unlocked orange device; new boot descriptor signed only with the public AOSP test key | `avbtool verify_image` passes against that test public key; device reports orange and documentation states the key identity | never claim OEM AVB verification or green state; stale stock digest is not reported as valid | BLOCKED (build required) |

## 3. Features deliberately not claimed

| Feature | Reason |
|---|---|
| Wi-Fi, Bluetooth, FM, GNSS, modem/telephony | no recovery use case or validated recovery HAL; their firmware is not staged |
| Audio, sensors, fingerprint, camera | not recovery dependencies; stock probes do not establish a recovery interface |
| DRM/KMS display | stock kernel uses legacy MediaTek framebuffer, not DRM |
| `fastboot boot` temporary recovery | no successful evidence on this device |
| Slot-B Android fallback | `main_b` logical partitions are zero-size and slot B is not marked successful |
| Standard Android `vendor_boot` boot flow | header v2 stock architecture; custom EXT4 is not a boot ramdisk |
| Kernel-module loading from `/resource` | all required drivers are built in; no module is staged |
| Decryption without Trustonic runtime proof | FBE depends on the complete vendor/SELinux/linker path, not only kernel fscrypt |

## 4. Evidence captured for every physical row

For each attempted row, record:

1. Image SHA-256 and `original_image_size`.
2. Source revision and build variant.
3. Exact test action, slot and whether it was read-only.
4. `dmesg`, `getprop`, relevant `recovery.log` and host tool output.
5. First failure line and owning subsystem, if any.
6. PASS, FAIL, BLOCKED or UNVERIFIED and the restore action taken.

No feature row may be upgraded without that evidence.
