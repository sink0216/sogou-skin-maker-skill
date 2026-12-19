#!/usr/bin/env python3
"""Pack a Sogou classic Windows skin folder into a deterministic .ssf archive."""

from __future__ import annotations

import argparse
from pathlib import Path
import re
import zipfile


SKIP_NAMES = {".DS_Store", "Thumbs.db"}
FIXED_TIME = (2020, 1, 1, 0, 0, 0)
UTF16LE_BOM = b"\xff\xfe"
ASSET_TOKEN_RE = re.compile(r"([A-Za-z0-9_.\-]+\.(?:png|bmp))", re.IGNORECASE)


def zip_info(name: str, compress_type: int = zipfile.ZIP_STORED) -> zipfile.ZipInfo:
    info = zipfile.ZipInfo(name, FIXED_TIME)
    info.compress_type = compress_type
    info.external_attr = 0o100644 << 16
    return info


def decode_skin_ini(raw: bytes) -> str:
    if raw.startswith(UTF16LE_BOM):
        return raw[2:].decode("utf-16-le")
    if raw.startswith(b"\xfe\xff"):
        return raw[2:].decode("utf-16-be")
    try:
        return raw.decode("utf-8-sig")
    except UnicodeDecodeError:
        return raw.decode("gb18030")


def encode_skin_ini_utf16le(text: str) -> bytes:
    normalized = text.replace("\r\n", "\n").replace("\r", "\n").replace("\n", "\r\n")
    if not normalized.endswith("\r\n"):
        normalized += "\r\n"
    return UTF16LE_BOM + normalized.encode("utf-16-le")


def extract_referenced_assets(ini_text: str) -> set[str]:
    referenced: set[str] = set()
    for raw_line in ini_text.splitlines():
        line = raw_line.strip()
        if not line or line.startswith((";", "#", "[")) or "=" not in line:
            continue
        _, value = line.split("=", 1)
        for match in ASSET_TOKEN_RE.findall(value):
            referenced.add(match)
    return referenced


def collect_files(root: Path) -> list[Path]:
    files = []
    for path in root.iterdir():
        if not path.is_file() or path.name in SKIP_NAMES or path.name.startswith("."):
            continue
        files.append(path)
    return sorted(files, key=lambda p: p.name.lower())


def pack(source_dir: Path, output: Path, deflated: bool = False) -> None:
    ini_candidates = [p for p in source_dir.iterdir() if p.is_file() and p.name.lower() == "skin.ini"]
    if not ini_candidates:
        raise SystemExit(f"missing skin.ini in {source_dir}")
    ini_path = ini_candidates[0]
    ini_text = decode_skin_ini(ini_path.read_bytes())
    ini_bytes = encode_skin_ini_utf16le(ini_text)

    files = collect_files(source_dir)
    member_map = {p.name.lower(): p for p in files}
    referenced = extract_referenced_assets(ini_text)
    missing = sorted(name for name in referenced if name.lower() not in member_map)
    if missing:
        raise SystemExit("missing assets referenced in skin.ini: " + ", ".join(missing))

    compress_type = zipfile.ZIP_DEFLATED if deflated else zipfile.ZIP_STORED
    output.parent.mkdir(parents=True, exist_ok=True)
    with zipfile.ZipFile(output, "w") as archive:
        for path in files:
            if path == ini_path:
                archive.writestr(zip_info("skin.ini", compress_type), ini_bytes)
            else:
                archive.writestr(zip_info(path.name, compress_type), path.read_bytes())


def main() -> None:
    parser = argparse.ArgumentParser(description="Pack a classic Windows Sogou .ssf skin package.")
    parser.add_argument("source_dir", type=Path)
    parser.add_argument("output", type=Path)
    parser.add_argument("--deflated", action="store_true", help="Use DEFLATE instead of default STORED.")
    args = parser.parse_args()
    pack(args.source_dir.resolve(), args.output.resolve(), deflated=args.deflated)
    print(args.output.resolve())


if __name__ == "__main__":
    main()
