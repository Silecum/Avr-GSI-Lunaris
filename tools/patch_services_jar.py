#!/usr/bin/env python3
"""Decompile base services.jar, apply smali patches, append donor extra DEXs, repack & zipalign."""
import os
import re
import shutil
import subprocess
import sys
import zipfile

DEX_TO_API = {
    b"dex\n035\x00": 23,
    b"dex\n037\x00": 25,
    b"dex\n038\x00": 27,
    b"dex\n039\x00": 29,
    b"dex\n040\x00": 34,
    b"dex\n041\x00": 35,
}


def dex_sort_key(name: str) -> int:
    if name == "classes.dex":
        return 1
    m = re.fullmatch(r"classes(\d+)\.dex", name)
    return int(m.group(1)) if m else 9999


def detect_dex_api(dex_path: str) -> tuple[bytes, int]:
    with open(dex_path, "rb") as f:
        hdr = f.read(8)
    if hdr not in DEX_TO_API:
        raise RuntimeError(
            f"Unsupported DEX header {hdr!r} in {os.path.basename(dex_path)}. "
            f"Update DEX_TO_API (and smali/baksmali if needed)."
        )
    return hdr, DEX_TO_API[hdr]


def run(cmd, cwd=None):
    subprocess.run(cmd, cwd=cwd, check=True)


def main():
    if len(sys.argv) != 5:
        print(f"Usage: {sys.argv[0]} <in_services.jar> <out_services.jar> <extra_dex_dir> <work_dir>", file=sys.stderr)
        sys.exit(2)

    in_jar, out_jar, extra_dex_dir, work_dir = [os.path.abspath(p) for p in sys.argv[1:5]]
    tools_dir = os.path.dirname(os.path.abspath(__file__))
    patch_py = os.path.join(tools_dir, "patch_services.py")
    assert os.path.isfile(in_jar), f"Missing input jar: {in_jar}"
    assert os.path.isfile(patch_py), f"Missing {patch_py}"

    extra_dex_files = [
        os.path.join(extra_dex_dir, "avr_bridge.dex"),
        os.path.join(extra_dex_dir, "moto_services.dex"),
    ]
    for p in extra_dex_files:
        assert os.path.isfile(p), f"Missing donor extra DEX: {p}"

    if os.path.exists(work_dir):
        shutil.rmtree(work_dir)
    dex_in = os.path.join(work_dir, "dex_in")
    smali_dir = os.path.join(work_dir, "smali")
    dex_out = os.path.join(work_dir, "dex_out")
    os.makedirs(dex_in)
    os.makedirs(smali_dir)
    os.makedirs(dex_out)

    with zipfile.ZipFile(in_jar, "r") as z:
        dex_names = sorted(
            [n for n in z.namelist() if re.fullmatch(r"classes\d*\.dex", n)],
            key=dex_sort_key,
        )
        assert dex_names, "No classes*.dex found in input services.jar"
        for name in dex_names:
            z.extract(name, dex_in)
    print(f"Extracted {len(dex_names)} base DEX files: {', '.join(dex_names)}")

    dex_meta = {}
    for name in dex_names:
        in_path = os.path.join(dex_in, name)
        hdr, api = detect_dex_api(in_path)
        dex_meta[name] = (hdr, api)
        print(f"  IN    {name:12s} header={hdr!r} -> --api {api}")
        stem = name[:-4]
        run([
            "java", "-jar", "/opt/tools/baksmali.jar", "d",
            "--api", str(api),
            "-o", os.path.join(smali_dir, stem),
            in_path,
        ])

    run([sys.executable, patch_py, smali_dir])

    out_dex_names = []
    for name in dex_names:
        hdr, api = dex_meta[name]
        stem = name[:-4]
        out_path = os.path.join(dex_out, name)
        run([
            "java", "-jar", "/opt/tools/smali.jar", "a",
            "--api", str(api),
            "-o", out_path,
            os.path.join(smali_dir, stem),
        ])
        with open(out_path, "rb") as f:
            out_hdr = f.read(8)
        assert out_hdr == hdr, (
            f"DEX version drift on {name}: input={hdr!r}, output={out_hdr!r} (used --api {api})"
        )
        out_dex_names.append(name)

    next_idx = max(dex_sort_key(n) for n in dex_names) + 1
    for extra_path in extra_dex_files:
        target_name = f"classes{next_idx}.dex"
        shutil.copyfile(extra_path, os.path.join(dex_out, target_name))
        print(f"Added donor DEX: {os.path.basename(extra_path)} -> {target_name}")
        out_dex_names.append(target_name)
        next_idx += 1

    unaligned = os.path.join(work_dir, "services_unaligned.jar")
    shutil.copyfile(in_jar, unaligned)
    run(["zip", "-q", "-d", unaligned, "classes*.dex"])
    run(["zip", "-q", "-0", unaligned, *out_dex_names], cwd=dex_out)

    os.makedirs(os.path.dirname(out_jar), exist_ok=True)
    run(["zipalign", "-f", "-p", "4", unaligned, out_jar])
    run(["zipalign", "-c", "-p", "4", out_jar])

    with zipfile.ZipFile(out_jar, "r") as z:
        final_dex = sorted(
            [n for n in z.namelist() if re.fullmatch(r"classes\d*\.dex", n)],
            key=dex_sort_key,
        )
        for n in final_dex:
            info = z.getinfo(n)
            assert info.compress_type == zipfile.ZIP_STORED, f"{n} must be ZIP_STORED!"
            hdr = z.read(n)[:8]
            print(f"  FINAL {n:12s} size={info.file_size:10d} Stored header={hdr!r}")
    print(f"OK: Built patched services.jar -> {out_jar}")


if __name__ == "__main__":
    main()
