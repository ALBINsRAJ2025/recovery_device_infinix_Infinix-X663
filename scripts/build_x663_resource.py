#!/usr/bin/env python3

import argparse
import csv
import hashlib
import json
import os
import re
import subprocess
import sys
from pathlib import Path

FEATURES = "sparse_super,large_file,filetype,dir_index,ext_attr,extent,huge_file,flex_bg,metadata_csum,64bit,dir_nlink,extra_isize,^has_journal,^resize_inode,^bigalloc,^inline_data,^ea_inode,^casefold,^encrypt,^verity,^project"
FORBIDDEN = {"has_journal", "orphan_file", "resize_inode", "bigalloc", "inline_data", "ea_inode", "casefold", "encrypt", "verity", "project"}
ALLOWED = {"sparse_super", "large_file", "filetype", "dir_index", "ext_attr", "extent", "huge_file", "flex_bg", "metadata_csum", "64bit", "dir_nlink", "extra_isize", "metadata_csum_seed"}
BOOT_SHA256 = "a4d6e3b7393304c7886ff12c29db63bf76e6198827c8c9933876454d973dc150"
KERNEL_RELEASE = "4.19.191-g20c2dd72f5fd-dirty"
IMAGE_UUID = "a4d6e3b7-3933-404c-9886-ff12c29db63b"
FAKE_TIME = "1230768000"


def fail(message):
    raise ValueError(message)


def run(args, **kwargs):
    result = subprocess.run(args, capture_output=True, **kwargs)
    if result.returncode != 0:
        stderr = result.stderr.decode("utf-8", errors="replace") if isinstance(result.stderr, bytes) else result.stderr
        fail(f"command failed {args}: {stderr}")
    return result


def sha256_file(path):
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        for chunk in iter(lambda: stream.read(1048576), b""):
            digest.update(chunk)
    return digest.hexdigest()


def load_rows(manifest_path, xattrs_path):
    with manifest_path.open(newline="") as stream:
        manifest = { (row["partition"], row["original_path"]): row for row in csv.DictReader(stream) }
    with xattrs_path.open(newline="") as stream:
        xattrs = { (row["partition"], row["path"]): row for row in csv.DictReader(stream) }
    if set(manifest) != set(xattrs):
        fail("resource manifest and SELinux manifest keys differ")
    return manifest, xattrs


def mode_octal(row):
    value = row["mode"]
    if value == "-rw-r--r--":
        return "0644"
    if value == "-rwxr-xr-x":
        return "0755"
    if value == "lrw-r--r--":
        return "0777"
    fail(f"unsupported source mode {value}")


def manifest_text(profile, entries, payload_bytes, policy_hash):
    lines = [
        "{",
        '"schema_version": 1,',
        f'"profile": "{profile}",',
        '"device_assert": ["Infinix-X663", "X663-GL"],',
        '"platform": "mt6768",',
        '"android_sdk": 31,',
        '"payload_abi": "arm64-v8a",',
        f'"kernel_release": "{KERNEL_RELEASE}",',
        f'"source_boot_sha256": "{BOOT_SHA256}",',
        '"linker_schema": "none",',
        f'"payload_entry_count": {len(entries)},',
        f'"payload_bytes": {payload_bytes},',
        f'"selinux_policy_sha256": "{policy_hash}",',
        '"entries": [',
    ]
    for index, entry in enumerate(entries):
        suffix = "," if index + 1 < len(entries) else ""
        lines.append(json.dumps(entry, separators=(",", ":")) + suffix)
    lines.extend(["]", "}"])
    return "\n".join(lines) + "\n"


def validate_image(image, entries, manifest_bytes):
    header = run(["dumpe2fs", "-h", str(image)], text=True).stdout
    match = re.search(r"^Filesystem features:\s*(.+)$", header, re.M)
    if not match:
        fail("cannot read ext4 feature set")
    features = set(match.group(1).split())
    if features - ALLOWED:
        fail(f"forbidden ext4 features {sorted(features - ALLOWED)}")
    if features & FORBIDDEN:
        fail(f"forbidden ext4 features {sorted(features & FORBIDDEN)}")
    run(["e2fsck", "-fn", str(image)], text=True)
    returned = run(["debugfs", "-R", "cat /manifest.json", str(image)]).stdout
    if returned != manifest_bytes:
        fail("manifest readback mismatch")
    for entry in entries:
        path = entry["path"]
        stat = run(["debugfs", "-R", f"stat /{path}", str(image)], text=True).stdout
        if f"Mode:  {entry['mode']}" not in stat:
            fail(f"mode readback mismatch for {path}")
        if f"User: {entry['uid']:5d}   Group: {entry['gid']:5d}" not in stat:
            fail(f"owner readback mismatch for {path}")
        label = run(["debugfs", "-R", f"ea_get /{path} security.selinux", str(image)], text=True).stdout
        if entry["selinux"] not in label:
            fail(f"SELinux readback mismatch for {path}")
        if entry["type"] == "file":
            content = run(["debugfs", "-R", f"cat /{path}", str(image)]).stdout
            if hashlib.sha256(content).hexdigest() != entry["sha256"]:
                fail(f"payload readback hash mismatch for {path}")
        elif f'Fast link dest: "{entry["symlink_target"]}"' not in stat:
            fail(f"symlink readback mismatch for {path}")
    return header


def build(args):
    if args.profile != "data-only":
        fail("vendor-elf is not enabled for this implementation stage")
    manifest_path = Path(args.manifest).resolve()
    xattrs_path = Path(args.xattrs).resolve()
    verification_path = Path(args.verification).resolve()
    source_root = Path(args.source_root).resolve()
    policy = Path(args.policy).resolve()
    out_dir = Path(args.out_dir).resolve()
    if not source_root.is_dir():
        fail(f"missing source root {source_root}")
    if not policy.is_file():
        fail(f"missing policy {policy}")
    if out_dir.exists():
        fail(f"refusing to overwrite existing output directory {out_dir}")
    verification = verification_path.read_text()
    if "problems             : 0" not in verification:
        fail("source extraction verification did not pass")
    manifest, xattrs = load_rows(manifest_path, xattrs_path)
    selected = []
    for key, row in sorted(manifest.items(), key=lambda item: item[0][1]):
        partition, path = key
        if partition == "vendor" and path.startswith("app/mcRegistry/"):
            selected.append(key)
    if len(selected) != 44:
        fail(f"baseline registry entry count {len(selected)} != 44")
    entries = []
    payload_bytes = 0
    commands = []
    for partition, original_path in selected:
        row = manifest[(partition, original_path)]
        attrs = xattrs[(partition, original_path)]
        source = source_root / partition / original_path
        destination = original_path
        entry = {
            "path": destination,
            "type": row["type"],
            "size": int(row["size"]),
            "sha256": "",
            "mode": mode_octal(attrs),
            "uid": int(attrs["uid"]),
            "gid": int(attrs["gid"]),
            "selinux": attrs["selinux"],
            "symlink_target": row["symlink_target"],
        }
        if row["type"] == "file":
            if not source.is_file():
                fail(f"missing source file {source}")
            entry["sha256"] = sha256_file(source)
        elif row["type"] == "symlink":
            if not row["symlink_target"]:
                fail(f"missing symlink target for {source}")
        else:
            fail(f"unsupported source type {row['type']}")
        entries.append(entry)
        payload_bytes += entry["size"]
    if payload_bytes != 5451468:
        fail(f"baseline payload size {payload_bytes} != 5451468")
    policy_hash = sha256_file(policy)
    rendered = manifest_text(args.profile, entries, payload_bytes, policy_hash)
    manifest_bytes = rendered.encode()
    out_dir.mkdir(parents=True)
    manifest_path_out = out_dir / "manifest.json"
    manifest_path_out.write_bytes(manifest_bytes)
    manifest_digest = hashlib.sha256(manifest_bytes).hexdigest()
    (out_dir / "x663-resource.expected").write_text(manifest_digest + "\n")
    image = out_dir / "resource.img"
    with image.open("xb") as stream:
        stream.truncate(67108864)
    env = os.environ.copy()
    env["E2FSPROGS_FAKE_TIME"] = FAKE_TIME
    feature_options = FEATURES
    version_text = run(["mke2fs", "-V"], text=True).stdout
    version_match = re.search(r"mke2fs (\d+)\.(\d+)\.(\d+)", version_text)
    if version_match and tuple(map(int, version_match.groups())) >= (1, 47, 0):
        feature_options += ",^orphan_file"
    run(["mke2fs", "-q", "-t", "ext4", "-b", "4096", "-I", "256", "-N", "2048", "-m", "0", "-L", "X663RES", "-U", IMAGE_UUID, "-E", f"hash_seed={IMAGE_UUID}", "-O", feature_options, str(image)], env=env, text=True)
    commands.extend([
        "sif / mode 040755",
        "sif / uid 0",
        "sif / gid 0",
        "ea_set / security.selinux u:object_r:vendor_file:s0",
    ])
    directories = {"/app", "/app/mcRegistry"}
    for entry in entries:
        parent = str(Path(entry["path"]).parent)
        parts = parent.split("/")
        current = ""
        for part in parts:
            current += "/" + part
            directories.add(current)
    for directory in sorted(directories, key=lambda value: (value.count("/"), value)):
        commands.extend([
            f"mkdir {directory}",
            f"sif {directory} mode 040755",
            f"sif {directory} uid 0",
            f"sif {directory} gid 0",
            f"ea_set {directory} security.selinux u:object_r:vendor_file:s0",
        ])
    commands.extend([
        f"write {manifest_path_out} /manifest.json",
        "sif /manifest.json mode 0100644",
        "sif /manifest.json uid 0",
        "sif /manifest.json gid 0",
        "ea_set /manifest.json security.selinux u:object_r:vendor_file:s0",
    ])
    for entry in entries:
        destination = "/" + entry["path"]
        if entry["type"] == "file":
            source = source_root / "vendor" / entry["path"]
            commands.append(f"write {source} {destination}")
            commands.append(f"sif {destination} mode {0o100000 | int(entry['mode'], 8):07o}")
        else:
            commands.append(f"symlink {destination} {entry['symlink_target']}")
        commands.extend([
            f"sif {destination} uid {entry['uid']}",
            f"sif {destination} gid {entry['gid']}",
            f"ea_set {destination} security.selinux {entry['selinux']}",
        ])
    command_file = out_dir / "debugfs.commands"
    command_file.write_text("\n".join(commands) + "\n")
    run(["debugfs", "-w", "-f", str(command_file), str(image)], env=env, text=True)
    header = validate_image(image, entries, manifest_bytes)
    report = {
        "profile": args.profile,
        "image": str(image),
        "image_size": image.stat().st_size,
        "image_sha256": sha256_file(image),
        "manifest_sha256": manifest_digest,
        "payload_entry_count": len(entries),
        "payload_bytes": payload_bytes,
        "selinux_policy_sha256": policy_hash,
        "features": sorted(set(re.search(r"^Filesystem features:\s*(.+)$", header, re.M).group(1).split())),
        "mke2fs_version": run(["mke2fs", "-V"], text=True).stdout.strip(),
    }
    (out_dir / "build-report.json").write_text(json.dumps(report, indent=2) + "\n")
    print(f"PASS: data-only resource image built and verified: {image}")


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--profile", default="data-only")
    parser.add_argument("--source-root", default="firmware_extracted/07_resources/resource_partition")
    parser.add_argument("--manifest", default="firmware_extracted/07_resources/reports/resource_manifest.csv")
    parser.add_argument("--xattrs", default="firmware_extracted/07_resources/reports/selinux_xattrs.csv")
    parser.add_argument("--verification", default="firmware_extracted/07_resources/reports/verification.txt")
    parser.add_argument("--policy", required=True)
    parser.add_argument("--out-dir", required=True)
    args = parser.parse_args()
    try:
        build(args)
    except (ValueError, OSError, subprocess.CalledProcessError) as error:
        print(f"FAIL: {error}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
