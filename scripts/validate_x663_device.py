#!/usr/bin/env python3

import argparse
import hashlib
import re
import subprocess
import sys
from pathlib import Path

REQUIRED = [
    "AndroidProducts.mk",
    "BoardConfig.mk",
    "device.mk",
    "twrp_X663.mk",
    "system.prop",
    "prebuilt/kernel",
    "prebuilt/dtb/x663.dtb",
    "recovery/root/init.recovery.mt6768.rc",
    "recovery/root/ueventd.mt6768.rc",
    "recovery/root/system/etc/recovery.fstab",
    "recovery/root/system/bin/x663-resource-verify",
    "sepolicy/file_contexts",
    "sepolicy/x663_resource.te",
]

EXPECTED_BOARD = {
    "DEVICE_PATH": "device/infinix/X663",
    "TARGET_ARCH": "arm64",
    "TARGET_ARCH_VARIANT": "armv8-a",
    "TARGET_CPU_ABI": "arm64-v8a",
    "TARGET_CPU_ABI2": "armeabi-v7a",
    "TARGET_CPU_VARIANT": "generic",
    "TARGET_2ND_ARCH": "arm",
    "TARGET_2ND_ARCH_VARIANT": "armv8-2a",
    "TARGET_2ND_CPU_ABI": "armeabi-v7a",
    "TARGET_2ND_CPU_ABI2": "armeabi",
    "TARGET_2ND_CPU_VARIANT": "generic",
    "TARGET_BOARD_PLATFORM": "mt6768",
    "TARGET_BOOTLOADER_BOARD_NAME": "mt6768",
    "TARGET_NO_BOOTLOADER": "true",
    "TARGET_OTA_ASSERT_DEVICE": "Infinix-X663,X663-GL",
    "TARGET_USES_64_BIT_BINDER": "true",
    "TARGET_SUPPORTS_64_BIT_APPS": "true",
    "TARGET_PREBUILT_KERNEL": "$(DEVICE_PATH)/prebuilt/kernel",
    "BOARD_INCLUDE_DTB_IN_BOOTIMG": "true",
    "BOARD_PREBUILT_DTBIMAGE_DIR": "$(DEVICE_PATH)/prebuilt/dtb",
    "BOARD_KERNEL_CMDLINE": "bootopt=64S3,32N2,64N2",
    "BOARD_KERNEL_BASE": "0x00000000",
    "BOARD_KERNEL_PAGESIZE": "2048",
    "BOARD_BOOT_HEADER_VERSION": "2",
    "BOARD_BOOTIMAGE_PARTITION_SIZE": "33554432",
    "BOARD_RECOVERYIMAGE_MAX_RAMDISK_SIZE": "21526528",
    "BOARD_USES_RECOVERY_AS_BOOT": "true",
    "BOARD_BUILD_SYSTEM_ROOT_IMAGE": "false",
    "PLATFORM_SECURITY_PATCH": "2023-09-05",
    "TARGET_RECOVERY_FSTAB": "$(DEVICE_PATH)/recovery/root/system/etc/recovery.fstab",
    "BOARD_USES_METADATA_PARTITION": "true",
    "RECOVERY_SDCARD_ON_DATA": "true",
    "TW_INCLUDE_FASTBOOTD": "true",
    "TW_NO_FLASH_CURRENT_TWRP": "true",
    "TW_NO_FASTBOOT_BOOT": "true",
    "TW_INCLUDE_CRYPTO": "true",
    "TW_INCLUDE_CRYPTO_FBE": "true",
    "TARGET_USERIMAGES_USE_F2FS": "true",
    "TARGET_RECOVERY_PIXEL_FORMAT": '"RGBX_8888"',
    "TARGET_SCREEN_WIDTH": "1080",
    "TARGET_SCREEN_HEIGHT": "2400",
    "TARGET_SCREEN_DENSITY": "480",
    "TW_THEME": "portrait_hdpi",
    "TW_FRAMERATE": "60",
    "TW_BRIGHTNESS_PATH": '"/sys/class/leds/lcd-backlight/brightness"',
    "TW_MAX_BRIGHTNESS": "1023",
    "BOARD_AVB_ENABLE": "true",
    "BOARD_AVB_BOOT_KEY_PATH": "external/avb/test/data/testkey_rsa2048.pem",
    "BOARD_AVB_BOOT_ALGORITHM": "SHA256_RSA2048",
    "BOARD_AVB_BOOT_ROLLBACK_INDEX": "0",
    "BOARD_AVB_BOOT_ROLLBACK_INDEX_LOCATION": "0",
    "BOOT_SECURITY_PATCH": "2019-06-06",
}

FORBIDDEN_BOARD = [
    "TARGET_BOARD_SUFFIX",
    "BOARD_VENDOR_BOOTIMAGE_PARTITION_SIZE",
    "BOARD_MOVE_RECOVERY_RESOURCES_TO_VENDOR_BOOT",
    "TW_LOAD_VENDOR_MODULES",
    "TW_HAS_NO_RECOVERY_PARTITION",
    "TW_INCLUDE_LPTOOLS",
    "TW_INCLUDE_FBE_METADATA_DECRYPT",
    "TW_Y_OFFSET",
    "TW_H_OFFSET",
    "BOARD_AVB_VBMETA_SYSTEM",
    "BOARD_AVB_VBMETA_VENDOR",
]

EXPECTED_ARGS = [
    "--header_version 2",
    "--kernel_offset 0x40080000",
    "--ramdisk_offset 0x47c80000",
    "--second_offset 0x00000000",
    "--tags_offset 0x4bc80000",
    "--dtb_offset 0x000000004bc80000",
    "--board CY-X663-H6915",
]


def fail(message):
    raise ValueError(message)


def text(path):
    return path.read_text(encoding="utf-8")


def assignments(path):
    result = {}
    for line in text(path).splitlines():
        if not line.strip():
            continue
        match = re.match(r"^([A-Z0-9_]+) (:=|\+=) (.+)$", line)
        if not match:
            fail(f"invalid assignment in {path}: {line}")
        key, op, value = match.groups()
        if op == ":=":
            if key in result:
                fail(f"duplicate assignment {key} in {path}")
            result[key] = value
        else:
            result.setdefault(key, []).append(value)
    return result


def clean_file(path):
    data = path.read_bytes()
    if not data:
        fail(f"empty file {path}")
    if b"\x00" in data:
        return
    lines = text(path).splitlines()
    for index, line in enumerate(lines):
        if index == 0 and line.startswith("#!"):
            continue
        if "#" in line:
            fail(f"comment or hash in implementation file {path}: {line}")
        if re.search(r"TODO|FIXME|permissive|androidboot\.selinux|mtk_plpath_utils", line):
            fail(f"prohibited content in {path}: {line}")


def validate_tree(root):
    if root.name != "X663" or root.parent.name != "infinix" or root.parent.parent.name != "device":
        fail(f"unexpected device tree path {root}")
    actual = sorted(str(path.relative_to(root)) for path in root.rglob("*") if path.is_file())
    if actual != sorted(REQUIRED):
        fail(f"file set mismatch: {actual}")
    for rel in REQUIRED:
        clean_file(root / rel)

    products = text(root / "AndroidProducts.mk")
    if "$(LOCAL_DIR)/twrp_X663.mk" not in products:
        fail("missing product makefile registration")
    for variant in ("user", "userdebug", "eng"):
        if f"twrp_X663-{variant}" not in products:
            fail(f"missing lunch variant {variant}")

    product = text(root / "twrp_X663.mk")
    for key, value in {
        "PRODUCT_DEVICE": "X663",
        "PRODUCT_NAME": "twrp_X663",
        "PRODUCT_BRAND": "Infinix",
        "PRODUCT_MODEL": "Infinix X663",
        "PRODUCT_MANUFACTURER": "INFINIX MOBILITY LIMITED",
    }.items():
        if f"{key} := {value}" not in product:
            fail(f"incorrect {key}")
    if product.index("vendor/twrp/config/common.mk") > product.index("PRODUCT_DEVICE := X663"):
        fail("product identity assigned before TWRP common inheritance")

    board = assignments(root / "BoardConfig.mk")
    for key, expected in EXPECTED_BOARD.items():
        if board.get(key) != expected:
            fail(f"BoardConfig {key}: expected {expected!r}, got {board.get(key)!r}")
    for key in FORBIDDEN_BOARD:
        if key in text(root / "BoardConfig.mk"):
            fail(f"forbidden BoardConfig flag {key}")
    for arg in EXPECTED_ARGS:
        if arg not in board.get("BOARD_MKBOOTIMG_ARGS", []):
            fail(f"missing mkbootimg argument {arg}")
    if board.get("TARGET_SYSTEM_PROP") != ["$(DEVICE_PATH)/system.prop"]:
        fail("TARGET_SYSTEM_PROP mismatch")
    if board.get("BOARD_SEPOLICY_DIRS") != ["$(DEVICE_PATH)/sepolicy"]:
        fail("BOARD_SEPOLICY_DIRS mismatch")

    device = text(root / "device.mk")
    for declaration in (
        "AB_OTA_UPDATER := true",
        "PRODUCT_USE_DYNAMIC_PARTITIONS := true",
        "PRODUCT_TARGET_VNDK_VERSION := 31",
        "PRODUCT_SHIPPING_API_LEVEL := 30",
    ):
        if declaration not in device:
            fail(f"missing device declaration {declaration}")
    for prohibited in ("preloader", "lk", "tee", "gz", "logo", "md1img", "scp", "spmfw", "sspm", "vbmeta", "vendor_boot"):
        if re.search(r"^\s*" + re.escape(prohibited) + r"\s*\\?$", device, re.M):
            fail(f"prohibited OTA partition {prohibited}")

    kernel = (root / "prebuilt/kernel").read_bytes()
    if len(kernel) != 10855427 or hashlib.sha256(kernel).hexdigest() != "2a9dc96352c99a9462935f0024b53696a3f087320596a412125a41a997be72c5":
        fail("kernel payload mismatch")
    dtb = (root / "prebuilt/dtb/x663.dtb").read_bytes()
    if len(dtb) != 119464 or hashlib.sha256(dtb).hexdigest() != "6265c98f0439f053e1b27358d937b9e432f2f38fad93fcae8b2846861a750815":
        fail("DTB payload mismatch")

    fstab_path = root / "recovery/root/system/etc/recovery.fstab"
    lines = [line for line in text(fstab_path).splitlines() if line.strip()]
    if len(lines) != 12:
        fail(f"recovery.fstab entry count {len(lines)} != 12")
    names = set(re.findall(r"(\S+) -> /dev/", text(root.parent.parent.parent / "x663_stock_dump/block_by_name.txt")))
    mounts = set()
    for line in lines:
        columns = line.split()
        if len(columns) < 4:
            fail(f"invalid fstab line {line}")
        device, mount = columns[:2]
        if mount in mounts:
            fail(f"duplicate mount point {mount}")
        mounts.add(mount)
        flags = [flag for field in columns[3:] for flag in field.split(",")]
        if device.startswith("/dev/block/by-name/"):
            name = device.rsplit("/", 1)[-1]
            if name not in names and not (name + "_a" in names and name + "_b" in names):
                fail(f"unresolved fstab device {device}")
            if name not in names and "slotselect" not in flags:
                fail(f"missing slotselect for {device}")
        if device in {"system", "vendor", "product", "system_ext"}:
            if "logical" not in flags or "slotselect" not in flags:
                fail(f"invalid logical mapping {line}")
        if "first_stage_mount" in flags or "avb=" in line or "nofail" in line:
            fail(f"unsupported fstab flag in {line}")
    for prohibited in ("/resource", "preloader", "mmcblk0boot", "mapper/pl_", "bootloader1", "bootloader2", "seccfg", "nvram", "/super", "/vendor_boot", "/cache"):
        if prohibited in text(fstab_path):
            fail(f"prohibited fstab path {prohibited}")

    init = text(root / "recovery/root/init.recovery.mt6768.rc")
    for required in (
        'setprop sys.usb.controller "musb-hdrc"',
        "install_keyring",
        "mount ext4 /dev/block/by-name/vendor_boot_a /resource ro",
        "exec u:r:recovery:s0 root root -- /system/bin/x663-resource-verify",
    ):
        if required not in init:
            fail(f"missing recovery init action {required}")
    for prohibited in ("preloader", "mtk_plpath_utils", "import /tee.rc", "servicemanager", "/resource/bin", "/vendor/lib/modules"):
        if prohibited in init:
            fail(f"prohibited recovery init content {prohibited}")

    ueventd = text(root / "recovery/root/ueventd.mt6768.rc").splitlines()
    expected_ueventd = [
        "/dev/mobicore 0600 system system",
        "/dev/mobicore-user 0666 system system",
        "/dev/t-base-tui 0666 system system",
    ]
    if ueventd != expected_ueventd:
        fail("ueventd rules mismatch")

    contexts = text(root / "sepolicy/file_contexts").splitlines()
    if contexts != [
        "/resource/app/mcRegistry(/.*)? u:object_r:mobicore_vendor_file:s0",
        "/resource(/.*)? u:object_r:vendor_file:s0",
    ]:
        fail("resource file_contexts mismatch")

    properties = text(root / "system.prop").splitlines()
    if properties != ["ro.hardware=mt6768", "ro.crypto.volume.filenames_mode=aes-256-cts"]:
        fail("system.prop mismatch")

    verify = root / "recovery/root/system/bin/x663-resource-verify"
    subprocess.run(["sh", "-n", str(verify)], check=True)
    staged = subprocess.run(["git", "ls-files", "--stage", str(verify)], check=True, capture_output=True, text=True).stdout
    if not staged.startswith("100755 "):
        fail("resource verifier is not executable in Git")

    print(f"PASS: X663 device-tree static validation ({len(REQUIRED)} files)")


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--device-tree", default="device/infinix/X663")
    args = parser.parse_args()
    try:
        validate_tree(Path(args.device_tree).resolve())
    except (ValueError, OSError, subprocess.CalledProcessError) as error:
        print(f"FAIL: {error}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
