#!/usr/bin/env bash
set -euo pipefail

ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
SUPER_CEILING_MIB=5923
AVB_KEY_PATH="${AVB_KEY:-$ROOT/tools/avb_key.pem}"
DOCKER_IMAGE="${DOCKER_IMAGE:-avr-gsi-tools}"

if [ $# -lt 1 ] || [ $# -gt 2 ]; then
  echo "Usage: $0 <base.img|base.img.xz> [output.img]" >&2
  exit 2
fi

BASE_INPUT="$(readlink -f "$1")"
if [ ! -f "$BASE_INPUT" ]; then
  echo "ERROR: Base image not found: $BASE_INPUT" >&2
  exit 1
fi

if [ $# -eq 2 ]; then
  OUT_IMG="$(readlink -m "$2")"
else
  base_name="$(basename "$BASE_INPUT")"
  base_name="${base_name%.xz}"
  base_name="${base_name%.img}"
  OUT_IMG="$ROOT/out/${base_name}-avr.img"
fi

if [ ! -f "$AVB_KEY_PATH" ]; then
  if [ "${ALLOW_EPHEMERAL_AVB_KEY:-0}" = "1" ]; then
    echo "WARN: Generating ephemeral AVB key at $AVB_KEY_PATH"
    openssl genrsa -out "$AVB_KEY_PATH" 2048 >/dev/null 2>&1
  else
    echo "ERROR: Missing AVB signing key: $AVB_KEY_PATH" >&2
    echo "       Provide AVB_KEY=/path/to/avb_key.pem or set ALLOW_EPHEMERAL_AVB_KEY=1" >&2
    exit 1
  fi
fi

if ! docker image inspect "$DOCKER_IMAGE" >/dev/null 2>&1; then
  echo "=== 0. BUILD DOCKER IMAGE ($DOCKER_IMAGE) ==="
  docker build -t "$DOCKER_IMAGE" "$ROOT/tools"
fi

WORK_DIR="$ROOT/work/build_tmp"
MNT="$WORK_DIR/mnt_rw"
WORK_IMG="$WORK_DIR/system_work.img"

run_e2fsck() {
  set +e
  e2fsck "$@"
  local rc=$?
  set -e
  if [ "$rc" -gt 1 ]; then
    echo "ERROR: e2fsck failed with exit code $rc" >&2
    exit "$rc"
  fi
}

run_docker() {
  docker run --rm -u "$(id -u):$(id -g)" -v "$ROOT:/work" "$DOCKER_IMAGE" "$@"
}

cleanup() {
  if mountpoint -q "$MNT" 2>/dev/null; then
    sudo umount "$MNT" || true
  fi
  rm -rf "$WORK_DIR"
}
trap cleanup EXIT

rm -rf "$WORK_DIR"
mkdir -p "$WORK_DIR" "$(dirname "$OUT_IMG")"
cp "$AVB_KEY_PATH" "$WORK_DIR/avb_key.pem"
chmod 0600 "$WORK_DIR/avb_key.pem"

echo "=== 1. PREPARE BASE IMAGE ==="
echo "Input : $BASE_INPUT"
echo "Output: $OUT_IMG"
case "$BASE_INPUT" in
  *.xz)
    echo "Decompressing .xz image..."
    xz -dc "$BASE_INPUT" > "$WORK_IMG"
    ;;
  *)
    cp --sparse=auto "$BASE_INPUT" "$WORK_IMG"
    ;;
esac
chmod 0644 "$WORK_IMG"

# Convert Android sparse image to raw ext4 if needed
MAGIC="$(od -An -tx1 -N4 "$WORK_IMG" | tr -d ' \n')"
if [ "$MAGIC" = "3aff26ed" ]; then
  echo "Detected Android sparse image, converting with simg2img..."
  run_docker simg2img work/build_tmp/system_work.img work/build_tmp/system_raw.img
  mv "$WORK_DIR/system_raw.img" "$WORK_IMG"
fi

echo "=== 2. EXTRACT AVB METADATA & STRIP OLD FOOTER ==="
AVB_PROPS_FILE="$WORK_DIR/avb_props.txt"
: > "$AVB_PROPS_FILE"
if run_docker avbtool info_image --image work/build_tmp/system_work.img > "$WORK_DIR/avb_info.txt" 2>/dev/null; then
  python3 - "$WORK_DIR/avb_info.txt" "$AVB_PROPS_FILE" <<'PYEOF'
import re, sys
info = open(sys.argv[1], "r", encoding="utf-8", errors="replace").read()
props = re.findall(r"^\s*Prop:\s+([^\s]+)\s+->\s+'(.*)'\s*$", info, re.MULTILINE)
with open(sys.argv[2], "w", encoding="utf-8") as out:
    for k, v in props:
        out.write(f"{k}:{v}\n")
        print(f"  AVB prop: {k} = {v}")
PYEOF
  run_docker avbtool erase_footer --image work/build_tmp/system_work.img
else
  echo "  No AVB footer in base image (will read props from system/build.prop)."
fi

echo "=== 3. EXPAND & UNSHARE BLOCKS ==="
BASE_BYTES="$(stat -c %s "$WORK_IMG")"
BASE_MIB=$(( (BASE_BYTES + 1048575) / 1048576 ))
EXPAND_MIB=$(( BASE_MIB + 1280 ))
echo "Base size: ${BASE_MIB} MiB -> expanding to ${EXPAND_MIB} MiB for patching"
truncate -s "${EXPAND_MIB}M" "$WORK_IMG"
resize2fs -f "$WORK_IMG"
run_e2fsck -f -y -E unshare_blocks "$WORK_IMG"
tune2fs -l "$WORK_IMG" | grep -iE 'Filesystem features|Block count|Free blocks|Free inodes'

echo "=== 4. MOUNT RW & EXTRACT FRESH SERVICES.JAR ==="
mkdir -p "$MNT"
sudo mount -o loop,rw "$WORK_IMG" "$MNT"

# Fallback AVB metadata from system/build.prop if base had no AVB footer
if [ ! -s "$AVB_PROPS_FILE" ]; then
  python3 - "$MNT/system/build.prop" "$AVB_PROPS_FILE" <<'PYEOF'
import sys
kv = {}
with open(sys.argv[1], "r", encoding="utf-8", errors="replace") as f:
    for line in f:
        line = line.strip()
        if "=" in line and not line.startswith("#"):
            k, v = line.split("=", 1)
            kv[k] = v
mapping = [
    ("com.android.build.system.os_version", kv.get("ro.build.version.release", "16")),
    ("com.android.build.system.fingerprint", kv.get("ro.system.build.fingerprint", "")),
    ("com.android.build.system.security_patch", kv.get("ro.build.version.security_patch", "")),
]
with open(sys.argv[2], "w", encoding="utf-8") as out:
    for k, v in mapping:
        if v:
            out.write(f"{k}:{v}\n")
            print(f"  Fallback prop: {k} = {v}")
PYEOF
fi

sudo cp "$MNT/system/framework/services.jar" "$WORK_DIR/services_base.jar"
sudo chown "$(id -u):$(id -g)" "$WORK_DIR/services_base.jar"
chmod 0644 "$WORK_DIR/services_base.jar"

echo "=== 5. PATCH FRESH SERVICES.JAR (14 SMALI HOOKS + 2 DONOR DEX) ==="
run_docker python3 tools/patch_services_jar.py \
  work/build_tmp/services_base.jar \
  work/build_tmp/services_patched.jar \
  donor/extra_dex \
  work/build_tmp/svc_work

echo "=== 6. APPLY ALL AVR PATCHES & VERIFY 86 FILES ==="
sudo python3 "$ROOT/tools/apply_patches.py" "$MNT" "$ROOT" "$WORK_DIR/services_patched.jar"
df -h "$MNT"

echo "=== 7. VALIDATE SELINUX POLICY (SECILC) ==="
SE_DIR="$WORK_DIR/selinux_check"
mkdir -p "$SE_DIR"
PLAT_VERS="$(tr -d '[:space:]' < "$ROOT/donor/selinux/plat_sepolicy_vers.txt")"
CIL_LIST=()

add_cil() {
  local src="$1"
  local dst_name="$2"
  if [ -s "$src" ]; then
    sudo cp "$src" "$SE_DIR/$dst_name"
    sudo chown "$(id -u):$(id -g)" "$SE_DIR/$dst_name"
    chmod 0644 "$SE_DIR/$dst_name"
    CIL_LIST+=("work/build_tmp/selinux_check/$dst_name")
  fi
}

add_cil "$MNT/system/etc/selinux/plat_sepolicy.cil" "plat_sepolicy.cil"
add_cil "$MNT/system/etc/selinux/mapping/${PLAT_VERS}.cil" "plat_mapping.cil"
add_cil "$MNT/system/etc/selinux/mapping/${PLAT_VERS}.compat.cil" "plat_compat.cil"
add_cil "$MNT/system/system_ext/etc/selinux/system_ext_sepolicy.cil" "system_ext_sepolicy.cil"
add_cil "$MNT/system/system_ext/etc/selinux/mapping/${PLAT_VERS}.cil" "system_ext_mapping.cil"
add_cil "$MNT/system/system_ext/etc/selinux/mapping/${PLAT_VERS}.compat.cil" "system_ext_compat.cil"
add_cil "$MNT/system/product/etc/selinux/product_sepolicy.cil" "product_sepolicy.cil"
add_cil "$MNT/system/product/etc/selinux/mapping/${PLAT_VERS}.cil" "product_mapping.cil"
add_cil "$MNT/system/product/etc/selinux/mapping/${PLAT_VERS}.compat.cil" "product_compat.cil"
add_cil "$ROOT/donor/selinux/plat_pub_versioned.cil" "plat_pub_versioned.cil"
add_cil "$ROOT/donor/selinux/vendor_sepolicy.cil" "vendor_sepolicy.cil"
add_cil "$ROOT/donor/selinux/odm_sepolicy.cil" "odm_sepolicy.cil"

# Strip (policycap ...) only from temp copies so secilc 3.9 can validate Android 16+ CIL rules
python3 - "$SE_DIR" <<'CIL_EOF'
import glob, os, re, sys
skipped = []
for p in sorted(glob.glob(os.path.join(sys.argv[1], "*.cil"))):
    with open(p, "r", encoding="utf-8") as f:
        lines = f.readlines()
    out = []
    for line in lines:
        if re.match(r"^\s*\(policycap\s+", line):
            skipped.append(line.strip())
        else:
            out.append(line)
    if len(out) != len(lines):
        with open(p, "w", encoding="utf-8") as f:
            f.writelines(out)
if skipped:
    print("  Skipped policycaps for offline secilc check:", ", ".join(skipped))
CIL_EOF

run_docker secilc -m -M true -G -N -c 30 "${CIL_LIST[@]}" -o /dev/null -f /dev/null
echo "OK: Full SELinux policy (system + system_ext + product + vendor/odm @ ${PLAT_VERS}) compiled cleanly!"

sync
sudo umount "$MNT"
rmdir "$MNT"

echo "=== 8. SHRINK EXT4 (+64 MiB HEADROOM) ==="
run_e2fsck -f -y "$WORK_IMG"
resize2fs -M "$WORK_IMG"
BLOCKS="$(tune2fs -l "$WORK_IMG" | awk -F: '/^Block count:/ {gsub(/ /, "", $2); print $2}')"
NEW_BLOCKS=$((BLOCKS + 16384))
NEW_BYTES=$((NEW_BLOCKS * 4096))
echo "Min blocks: $BLOCKS -> Target blocks (+64 MiB): $NEW_BLOCKS ($NEW_BYTES bytes)"
truncate -s "$NEW_BYTES" "$WORK_IMG"
resize2fs "$WORK_IMG"
run_e2fsck -f -y "$WORK_IMG"

ACTUAL_SIZE="$(stat -c %s "$WORK_IMG")"
if [ "$ACTUAL_SIZE" -ne "$NEW_BYTES" ]; then
  echo "ERROR: size mismatch $ACTUAL_SIZE != $NEW_BYTES" >&2
  exit 1
fi

echo "=== 9. ADD AVB 1.0 HASHTREE FOOTER ==="
PART_SIZE="$(python3 - "$ACTUAL_SIZE" <<'PYEOF'
import sys
img = int(sys.argv[1])
blocks = (img + 4095) // 4096
tree = 0
lvl = blocks
while lvl > 1:
    lvl = (lvl + 127) // 128
    tree += lvl
total = (blocks + tree) * 4096 + 2 * 1024 * 1024
print(((total + 1048575) // 1048576) * 1048576)
PYEOF
)"
echo "FS size: $ACTUAL_SIZE bytes -> AVB partition_size: $PART_SIZE bytes ($((PART_SIZE / 1048576)) MiB)"

AVB_PROP_ARGS=()
while IFS= read -r line; do
  [ -n "$line" ] && AVB_PROP_ARGS+=(--prop "$line")
done < "$AVB_PROPS_FILE"

run_docker avbtool add_hashtree_footer \
  --do_not_generate_fec \
  --hash_algorithm sha256 \
  --image work/build_tmp/system_work.img \
  --partition_name system \
  --partition_size "$PART_SIZE" \
  --algorithm SHA256_RSA2048 \
  --key work/build_tmp/avb_key.pem \
  "${AVB_PROP_ARGS[@]}"

run_docker avbtool info_image --image work/build_tmp/system_work.img

mv "$WORK_IMG" "$OUT_IMG"
FINAL_BYTES="$(stat -c %s "$OUT_IMG")"
FINAL_MIB=$((FINAL_BYTES / 1048576))
echo "=== DONE ==="
ls -lh "$OUT_IMG"
echo "Final size: ${FINAL_MIB} MiB (super system ceiling: ${SUPER_CEILING_MIB} MiB)"
if [ "$FINAL_MIB" -gt "$SUPER_CEILING_MIB" ]; then
  echo "ERROR: Image exceeds super partition ceiling (${SUPER_CEILING_MIB} MiB)!" >&2
  exit 1
fi
