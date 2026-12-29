#!/usr/bin/env python3
import os
import shutil
import sys

MNT = sys.argv[1]
ROOT = sys.argv[2]
SVC_SRC = sys.argv[3] if len(sys.argv) > 3 else os.path.join(ROOT, "out/services.jar")


def detect_nul(sample_path):
    val = os.getxattr(sample_path, "security.selinux")
    print(f"Sample existing xattr: {val!r}")
    return val.endswith(b"\x00")


HAS_NUL = detect_nul(os.path.join(MNT, "system/framework/services.jar"))


def set_selinux(path, ctx):
    raw = ctx.encode("ascii") + (b"\x00" if HAS_NUL else b"")
    os.setxattr(path, "security.selinux", raw)


def ensure_dirs(rel_dir):
    parts = rel_dir.strip("/").split("/")
    cur = MNT
    for p in parts:
        cur = os.path.join(cur, p)
        if not os.path.exists(cur):
            os.mkdir(cur, 0o755)
            os.chown(cur, 0, 0)
            os.chmod(cur, 0o755)
            set_selinux(cur, "u:object_r:system_file:s0")
            print(f"MKDIR: /{os.path.relpath(cur, MNT)}")


def install_file(src, rel_dst, mode, uid, gid, ctx):
    rel_dst = rel_dst.lstrip("/")
    ensure_dirs(os.path.dirname(rel_dst))
    dst = os.path.join(MNT, rel_dst)
    shutil.copyfile(src, dst)
    os.chown(dst, uid, gid)
    os.chmod(dst, mode)
    set_selinux(dst, ctx)


# 1. Install 80 non-overlapping donor files with exact mode/owner/SELinux xattr
meta_path = os.path.join(ROOT, "donor/files82_meta.txt")
meta_entries = []
with open(meta_path, "r", encoding="utf-8") as f:
    for line in f:
        line = line.strip()
        if not line:
            continue
        mode_s, uid_s, gid_s, ctx, abs_path = line.split(None, 4)
        rel_path = abs_path.lstrip("/")
        meta_entries.append((int(mode_s, 8), int(uid_s), int(gid_s), ctx, rel_path))

assert len(meta_entries) == 82, f"Expected 82 meta entries, got {len(meta_entries)}"

patched_scripts = {"system/bin/phh-on-boot.sh", "system/bin/phh-prop-handler.sh"}
copied = 0
for mode, uid, gid, ctx, rel_path in meta_entries:
    if rel_path in patched_scripts:
        continue
    src = os.path.join(ROOT, "donor/rootfs", rel_path)
    assert os.path.isfile(src), f"Missing donor file: {src}"
    install_file(src, rel_path, mode, uid, gid, ctx)
    copied += 1
print(f"OK: Installed {copied} donor files.")

# 2. Patch phh-on-boot.sh in place
p_boot = os.path.join(MNT, "system/bin/phh-on-boot.sh")
with open(p_boot, "r", encoding="utf-8") as f:
    t = f.read()
assert t.startswith("#!/system/bin/sh\n"), "Unexpected phh-on-boot.sh header"
if "devfix-sms-version.sh" not in t:
    t = t.replace(
        "#!/system/bin/sh\n",
        "#!/system/bin/sh\n"
        "# devfix: backup start for the IMS SMS fix (pid-locked, runs in background)\n"
        "( sleep 5; /system/bin/devfix-sms-version.sh phh-on-boot >/dev/null 2>&1 ) &\n",
        1,
    )
    with open(p_boot, "w", encoding="utf-8") as f:
        f.write(t)
os.chown(p_boot, 0, 2000)
os.chmod(p_boot, 0o755)
set_selinux(p_boot, "u:object_r:phhsu_exec:s0")
print("OK: Patched system/bin/phh-on-boot.sh")

# 3. Patch phh-prop-handler.sh in place
p_prop = os.path.join(MNT, "system/bin/phh-prop-handler.sh")
with open(p_prop, "r", encoding="utf-8") as f:
    t = f.read()
old_a2dp = (
    "        resetprop_phh --delete persist.bluetooth.bluetooth_audio_hal.disabled\n"
    "        resetprop_phh --delete persist.bluetooth.a2dp_offload.disabled\n"
    "        resetprop_phh --delete ro.bluetooth.a2dp_offload.supported\n"
)
new_a2dp = (
    "        # devfix: restore the vendor's own values instead of deleting them\n"
    "        for p in persist.bluetooth.bluetooth_audio_hal.disabled persist.bluetooth.a2dp_offload.disabled ro.bluetooth.a2dp_offload.supported; do\n"
    '            v="$(grep -h -m1 "^$p=" /vendor/build.prop /odm/etc/build.prop /vendor/odm/etc/build.prop 2>/dev/null | head -n1 | cut -d= -f2-)"\n'
    '            if [ -n "$v" ]; then resetprop_phh "$p" "$v"; else resetprop_phh --delete "$p"; fi\n'
    "        done\n"
)
assert t.count(old_a2dp) == 1, f"Expected 1 A2DP block in phh-prop-handler.sh, found {t.count(old_a2dp)}"
t = t.replace(old_a2dp, new_a2dp, 1)
with open(p_prop, "w", encoding="utf-8") as f:
    f.write(t)
os.chown(p_prop, 0, 2000)
os.chmod(p_prop, 0o755)
set_selinux(p_prop, "u:object_r:system_file:s0")
print("OK: Patched system/bin/phh-prop-handler.sh")

# 4. Install freshly patched services.jar
assert os.path.isfile(SVC_SRC), f"Missing patched services.jar: {SVC_SRC}"
install_file(SVC_SRC, "system/framework/services.jar", 0o644, 0, 0, "u:object_r:system_file:s0")
print(f"OK: Installed patched system/framework/services.jar (from {SVC_SRC})")

# 5. Install custom Wi-Fi hotspot overlay (WPA3 + 6GHz)
wifi_src = os.path.join(ROOT, "custom/system/product/overlay/AvrWifiHotspotOverlay.apk")
assert os.path.isfile(wifi_src), f"Missing {wifi_src}"
install_file(wifi_src, "system/product/overlay/AvrWifiHotspotOverlay.apk", 0o644, 0, 0, "u:object_r:system_file:s0")
print("OK: Installed custom AvrWifiHotspotOverlay.apk")

# 5b. Install custom IWLAN overlay & Hidden API whitelist for Qualcomm qtidataservices (VoWiFi)
iwlan_src = os.path.join(ROOT, "custom/system/product/overlay/AvrIwlanOverlay.apk")
assert os.path.isfile(iwlan_src), f"Missing {iwlan_src}"
install_file(iwlan_src, "system/product/overlay/AvrIwlanOverlay.apk", 0o644, 0, 0, "u:object_r:system_file:s0")
print("OK: Installed custom AvrIwlanOverlay.apk")

hiddenapi_src = os.path.join(ROOT, "custom/system/product/etc/sysconfig/hiddenapi-whitelist-qtidataservices.xml")
assert os.path.isfile(hiddenapi_src), f"Missing {hiddenapi_src}"
install_file(hiddenapi_src, "system/product/etc/sysconfig/hiddenapi-whitelist-qtidataservices.xml", 0o644, 0, 0, "u:object_r:system_file:s0")
print("OK: Installed hiddenapi-whitelist-qtidataservices.xml")

powersave_src = os.path.join(ROOT, "custom/system/product/etc/sysconfig/powersave-whitelist-qtidataservices.xml")
assert os.path.isfile(powersave_src), f"Missing {powersave_src}"
install_file(powersave_src, "system/product/etc/sysconfig/powersave-whitelist-qtidataservices.xml", 0o644, 0, 0, "u:object_r:system_file:s0")
print("OK: Installed powersave-whitelist-qtidataservices.xml")

# 6. Append # devfix: block to system/product/etc/build.prop
donor_bp = os.path.join(ROOT, "donor/patches/product_build.prop.append")
assert os.path.isfile(donor_bp), f"Missing {donor_bp}"
with open(donor_bp, "r", encoding="utf-8") as f:
    bp_append = f.read().lstrip("\n")
target_bp = os.path.join(MNT, "system/product/etc/build.prop")
with open(target_bp, "r", encoding="utf-8") as f:
    existing_bp = f.read()
assert "# devfix:" not in existing_bp, "Base build.prop already contains # devfix: block"
sep = "" if existing_bp.endswith("\n") else "\n"
with open(target_bp, "a", encoding="utf-8") as f:
    f.write(sep + "\n" + bp_append)
print("OK: Appended donor/patches/product_build.prop.append to system/product/etc/build.prop")

# 6b. Append custom avr properties to system/product/etc/build.prop
custom_bp = os.path.join(ROOT, "custom/product_build.prop.append")
assert os.path.isfile(custom_bp), f"Missing {custom_bp}"
with open(custom_bp, "r", encoding="utf-8") as f:
    custom_bp_text = f.read().lstrip("\n")
with open(target_bp, "r", encoding="utf-8") as f:
    existing_bp = f.read()
assert "persist.sys.devfix_smsreg.disable=" not in existing_bp, (
    "Duplicate persist.sys.devfix_smsreg.disable in build.prop"
)
sep = "" if existing_bp.endswith("\n") else "\n"
with open(target_bp, "a", encoding="utf-8") as f:
    f.write(sep + "\n" + custom_bp_text)
print("OK: Appended custom/product_build.prop.append to system/product/etc/build.prop")

# 7. Append ;; devfix: block to system_ext_sepolicy.cil
donor_cil = os.path.join(ROOT, "donor/patches/system_ext_sepolicy.cil.append")
assert os.path.isfile(donor_cil), f"Missing {donor_cil}"
with open(donor_cil, "r", encoding="utf-8") as f:
    cil_append = f.read().lstrip("\n")
target_cil = os.path.join(MNT, "system/system_ext/etc/selinux/system_ext_sepolicy.cil")
with open(target_cil, "r", encoding="utf-8") as f:
    existing_cil = f.read()
assert ";; devfix:" not in existing_cil, "Base system_ext_sepolicy.cil already contains ;; devfix:"
sep = "" if existing_cil.endswith("\n") else "\n"
with open(target_cil, "a", encoding="utf-8") as f:
    f.write(sep + "\n" + cil_append)
print(f"OK: Appended {len(cil_append.splitlines())} lines to system_ext_sepolicy.cil")

# 8. Append SELinux context files (preserving base ROM entries)
appends = {
    "system/system_ext/etc/selinux/system_ext_property_contexts": """
ro.product.device.canonical u:object_r:build_prop:s0 exact string
ro.camera.cfa.packagelist u:object_r:build_prop:s0 exact string
ro.product.name.canonical u:object_r:build_prop:s0 exact string
""",
    "system/system_ext/etc/selinux/system_ext_seapp_contexts": """
user=_app isPrivApp=true seinfo=common2 domain=moto_camera_app name=com.motorola.camera5 type=app_data_file levelFrom=user
user=_app isPrivApp=true seinfo=common2 domain=moto_camera_app name=com.motorola.camera5:* type=app_data_file levelFrom=user
user=_app isPrivApp=true seinfo=common domain=moto_gamemode_app name=com.motorola.game.service type=app_data_file levelFrom=user
user=_app isPrivApp=true seinfo=common2 domain=moto_gamemode_app name=com.motorola.game.service type=app_data_file levelFrom=user
""",
    "system/system_ext/etc/selinux/system_ext_service_contexts": """
android.media.audio.IHalAdapterVendorExtension/default   u:object_r:audioserver_service:s0
moto_perf                                 u:object_r:mot_system_service:s0
moto_extend_service                       u:object_r:mot_system_service:s0
moto_input_manager_proxy_service          u:object_r:mot_system_service:s0
zuimode                                   u:object_r:mot_system_service:s0
moto_maxe_sensing                         u:object_r:mot_system_service:s0
avr_moto                                  u:object_r:mot_system_service:s0
""",
}

for rel, content in appends.items():
    p = os.path.join(MNT, rel)
    with open(p, "r", encoding="utf-8") as f:
        existing = f.read()
    sep = "" if existing.endswith("\n") else "\n"
    with open(p, "a", encoding="utf-8") as f:
        f.write(sep + content.lstrip("\n"))
    print(f"OK: Appended entries to {rel}")

# 9. Verify every installed file (mode + uid:gid + security.selinux)
checked = 0
for mode, uid, gid, ctx, rel_path in meta_entries + [
    (0o644, 0, 0, "u:object_r:system_file:s0", "system/framework/services.jar"),
    (0o644, 0, 0, "u:object_r:system_file:s0", "system/product/overlay/AvrWifiHotspotOverlay.apk"),
    (0o644, 0, 0, "u:object_r:system_file:s0", "system/product/overlay/AvrIwlanOverlay.apk"),
    (0o644, 0, 0, "u:object_r:system_file:s0", "system/product/etc/sysconfig/hiddenapi-whitelist-qtidataservices.xml"),
    (0o644, 0, 0, "u:object_r:system_file:s0", "system/product/etc/sysconfig/powersave-whitelist-qtidataservices.xml"),
]:
    full = os.path.join(MNT, rel_path)
    st = os.stat(full)
    actual_mode = st.st_mode & 0o7777
    actual_ctx = os.getxattr(full, "security.selinux").rstrip(b"\x00").decode("ascii")
    assert actual_mode == mode, f"Mode mismatch on {rel_path}: {oct(actual_mode)} != {oct(mode)}"
    assert (st.st_uid, st.st_gid) == (uid, gid), f"Owner mismatch on {rel_path}: {st.st_uid}:{st.st_gid}"
    assert actual_ctx == ctx, f"SELinux mismatch on {rel_path}: {actual_ctx} != {ctx}"
    checked += 1

print(f"VERIFIED ALL {checked} FILES (mode + uid:gid + security.selinux) OK!")
