#!/usr/bin/env bash
# Build the AOSP logical-partition host tools (lpdump, lpunpack, lpmake)
# from pinned android-12.1.0_r27 sources.
#
# Reproducible, non-destructive: sources and objects live outside the
# repository. Nothing in this script touches stock_firmware/.
#
# Usage:
#   bash scripts/build-aosp-lp-tools.sh
#
# Environment overrides:
#   SRC  source checkout root   (default /tmp/opencode/aosp-lp-src)
#   OUT  build output root      (default /tmp/opencode/aosp-lp-tools)

set -euo pipefail

SRC="${SRC:-/tmp/opencode/aosp-lp-src}"
OUT="${OUT:-/tmp/opencode/aosp-lp-tools}"
TAG="android-12.1.0_r27"

CORE_PIN="dcd1f1aae4eee33c8556018558c82f69e2e0a5f2"
EXTRAS_PIN="8c7010895d36deda2c745de330298724dba39dd4"
BASE_PIN="4a9ed2dba8b438d9754d0569d868ba8df3ebacb6"
LOGGING_PIN="c6b780896ad97ad924782e5f66d85d485f3cec81"

say() { printf '\n== %s\n' "$*"; }
die() { printf 'FAIL: %s\n' "$*" >&2; exit 1; }

need() {
    command -v "$1" >/dev/null 2>&1 || die "missing command: $1"
}

need git
need clang++
need protoc
need python3

say "dependencies"
for h in /usr/include/openssl/sha.h /usr/include/zlib.h \
         /usr/include/google/protobuf/message.h /usr/include/fmt/format.h \
         /usr/lib/aarch64-linux-gnu/android/liblog.so.0; do
    [ -e "$h" ] || die "missing header or library: $h"
done
printf 'ok\n'

say "sources under $SRC"
mkdir -p "$SRC"

clone_pinned() {
    local name="$1" url="$2" pin="$3"
    local dir="$SRC/$name"
    if [ -d "$dir/.git" ]; then
        local have
        have="$(git -C "$dir" rev-parse HEAD)"
        if [ "$have" = "$pin" ]; then
            printf 'reuse  %-10s %s\n' "$name" "$pin"
            return 0
        fi
        printf 'reset  %-10s %s -> %s\n' "$name" "$have" "$pin"
        git -C "$dir" fetch --quiet --depth 1 origin "$pin"
        git -C "$dir" checkout --quiet "$pin"
        return 0
    fi
    printf 'clone  %-10s %s\n' "$name" "$pin"
    git clone --quiet --depth 1 --branch "$TAG" "$url" "$dir"
    local have
    have="$(git -C "$dir" rev-parse HEAD)"
    [ "$have" = "$pin" ] || die "$name: expected $pin, got $have"
}

clone_pinned core    https://android.googlesource.com/platform/system/core    "$CORE_PIN"
clone_pinned extras  https://android.googlesource.com/platform/system/extras  "$EXTRAS_PIN"
clone_pinned libbase https://android.googlesource.com/platform/system/libbase "$BASE_PIN"
clone_pinned logging https://android.googlesource.com/platform/system/logging "$LOGGING_PIN"

C="$SRC/core"
S="$SRC/extras"
LB="$SRC/libbase"
L="$SRC/logging"
EX="$S/ext4_utils"
PT="$S/partition_tools"

say "generate protobuf sources"
GEN="$OUT/gen"
rm -rf "$GEN"
mkdir -p "$GEN"
protoc --proto_path="$PT" --cpp_out="$GEN" "$PT/dynamic_partitions_device_info.proto"
[ -s "$GEN/dynamic_partitions_device_info.pb.cc" ] || die "protoc produced no output"
printf 'ok\n'

say "apply libjsonpb protobuf compatibility patch"
JSONPB="$S/libjsonpb/parse/jsonpb.cpp"
[ -f "$JSONPB" ] || die "missing $JSONPB"
python3 - "$JSONPB" <<'PY'
import sys
path = sys.argv[1]
text = open(path, encoding='utf-8').read()
old = 'status.error_message().as_string()'
new = 'std::string(status.message())'
count = text.count(old)
if count == 0:
    if text.count(new) == 2:
        print('already patched')
        sys.exit(0)
    sys.exit('unexpected libjsonpb content: no known status call')
if count != 2:
    sys.exit(f'unexpected replacement count: {count}')
open(path, 'w', encoding='utf-8').write(text.replace(old, new))
print(f'patched {count} call sites')
PY

say "compile"
OBJ="$OUT/obj"
rm -rf "$OBJ"
mkdir -p "$OBJ"

INC=(
    "-I$C/fs_mgr/liblp"
    "-I$C/fs_mgr/liblp/include"
    "-I$C/libsparse/include"
    "-I$C/libcutils/include"
    "-I$LB/include"
    "-I$EX/include"
    "-I$EX"
    "-I$S/libjsonpb/parse/include"
    "-I$GEN"
    "-I$L/liblog/include"
    "-I$L/liblog/include_vndk"
)
CXXFLAGS=(-std=gnu++17 -O2 -w -fno-exceptions -fno-rtti -D_FILE_OFFSET_BITS=64)

objname() {
    local base
    base="$(basename "$1")"
    base="${base%.cc}"
    base="${base%.cpp}"
    printf '%s' "$base"
}

compile() {
    local src="$1" name
    name="$(objname "$src").o"
    clang++ "${CXXFLAGS[@]}" "${INC[@]}" -c "$src" -o "$OBJ/$name"
    printf '  %s\n' "$name"
}

for src in \
    "$PT/lpunpack.cc" \
    "$PT/lpdump.cc" "$PT/lpdump_host.cc" \
    "$PT/lpmake.cc" \
    "$GEN/dynamic_partitions_device_info.pb.cc" \
    "$S/libjsonpb/parse/jsonpb.cpp" \
    "$C/fs_mgr/liblp/reader.cpp" "$C/fs_mgr/liblp/utility.cpp" \
    "$C/fs_mgr/liblp/builder.cpp" "$C/fs_mgr/liblp/writer.cpp" \
    "$C/fs_mgr/liblp/images.cpp" "$C/fs_mgr/liblp/partition_opener.cpp" \
    "$C/fs_mgr/liblp/property_fetcher.cpp" \
    "$C/libsparse/sparse.cpp" "$C/libsparse/backed_block.cpp" \
    "$C/libsparse/output_file.cpp" "$C/libsparse/sparse_crc32.cpp" \
    "$C/libsparse/sparse_err.cpp" "$C/libsparse/sparse_read.cpp" \
    "$C/libcutils/android_get_control_file.cpp" \
    "$EX/ext4_utils.cpp" "$EX/ext4_sb.cpp" \
    "$LB/file.cpp" "$LB/logging.cpp" "$LB/strings.cpp" "$LB/parsebool.cpp" \
    "$LB/stringprintf.cpp" "$LB/errors_unix.cpp" "$LB/chrono_utils.cpp" \
    "$LB/threads.cpp" "$LB/mapped_file.cpp" "$LB/properties.cpp"; do
    compile "$src"
done

say "link"
LINK=(
    -Wl,-rpath,/usr/lib/aarch64-linux-gnu/android
    -L/usr/lib/aarch64-linux-gnu/android -l:liblog.so.0
    -lcrypto -lz
)

common_objs=(
    "$OBJ/reader.o" "$OBJ/utility.o" "$OBJ/partition_opener.o"
    "$OBJ/sparse.o" "$OBJ/backed_block.o" "$OBJ/output_file.o"
    "$OBJ/sparse_crc32.o" "$OBJ/sparse_err.o" "$OBJ/sparse_read.o"
    "$OBJ/ext4_utils.o" "$OBJ/ext4_sb.o"
    "$OBJ/file.o" "$OBJ/logging.o" "$OBJ/strings.o" "$OBJ/parsebool.o"
    "$OBJ/stringprintf.o" "$OBJ/errors_unix.o" "$OBJ/chrono_utils.o"
    "$OBJ/threads.o" "$OBJ/mapped_file.o" "$OBJ/properties.o"
    "$OBJ/android_get_control_file.o"
)

mkdir -p "$OUT/bin"

clang++ -o "$OUT/bin/lpunpack" \
    "$OBJ/lpunpack.o" "${common_objs[@]}" "${LINK[@]}"
printf '  lpunpack\n'

clang++ -o "$OUT/bin/lpdump" \
    "$OBJ/lpdump.o" "$OBJ/lpdump_host.o" "$OBJ/jsonpb.o" \
    "$OBJ/dynamic_partitions_device_info.pb.o" \
    "$OBJ/builder.o" "$OBJ/writer.o" "$OBJ/images.o" "$OBJ/property_fetcher.o" \
    "${common_objs[@]}" "${LINK[@]}" -lprotobuf
printf '  lpdump\n'

clang++ -o "$OUT/bin/lpmake" \
    "$OBJ/lpmake.o" \
    "$OBJ/builder.o" "$OBJ/writer.o" "$OBJ/images.o" "$OBJ/property_fetcher.o" \
    "${common_objs[@]}" "${LINK[@]}"
printf '  lpmake\n'

say "smoke test"
"$OUT/bin/lpdump" --help >/dev/null || die "lpdump does not run"
lpunpack_usage="$("$OUT/bin/lpunpack" 2>&1 || true)"
grep -q "extracting partition images" <<<"$lpunpack_usage" || die "lpunpack does not run"
lpmake_usage="$("$OUT/bin/lpmake" 2>&1 || true)"
grep -q "creating Android Logical Partition images" <<<"$lpmake_usage" || die "lpmake does not run"
printf 'ok\n'

say "result"
ls -l "$OUT/bin"
