#!/usr/bin/env python3
"""Inspect classic Windows Sogou .ssf packages without extracting them to disk."""

from __future__ import annotations

import argparse
import json
from pathlib import Path
import re
import struct
import zipfile


PNG_SIG = b"\x89PNG\r\n\x1a\n"
UTF16LE_BOM = b"\xff\xfe"
ASSET_TOKEN_RE = re.compile(r"([A-Za-z0-9_.\-]+\.(?:png|bmp))", re.IGNORECASE)


def image_info(name: str, data: bytes) -> dict | None:
    lower = name.lower()
    if lower.endswith(".png") and data.startswith(PNG_SIG) and len(data) >= 33:
        width, height = struct.unpack(">II", data[16:24])
        pos = 8
        frames = None
        plays = None
        fctls = 0
        while pos + 12 <= len(data):
            length = struct.unpack(">I", data[pos : pos + 4])[0]
            kind = data[pos + 4 : pos + 8].decode("ascii", "replace")
            payload = data[pos + 8 : pos + 8 + length]
            if kind == "acTL" and len(payload) == 8:
                frames, plays = struct.unpack(">II", payload)
            elif kind == "fcTL":
                fctls += 1
            pos += length + 12
            if kind == "IEND":
                break
        info = {"format": "PNG", "width": width, "height": height}
        if frames is not None:
            info["apng_frames"] = frames
            info["apng_plays"] = plays
            info["frame_controls"] = fctls
        return info
    if lower.endswith(".bmp") and data.startswith(b"BM") and len(data) >= 26:
        width, height = struct.unpack("<ii", data[18:26])
        bpp = struct.unpack("<H", data[28:30])[0] if len(data) >= 30 else None
        return {"format": "BMP", "width": width, "height": abs(height), "bpp": bpp}
    return None


def parse_ini(raw: bytes) -> tuple[str, dict[str, dict[str, str]], list[str]]:
    warnings: list[str] = []
    if raw.startswith(UTF16LE_BOM):
        encoding = "utf-16le-bom"
        text = raw[2:].decode("utf-16-le", "replace")
    elif raw.startswith(b"\xfe\xff"):
        encoding = "utf-16be-bom"
        text = raw[2:].decode("utf-16-be", "replace")
        warnings.append("skin.ini uses UTF-16BE; classic Windows SSF prefers UTF-16LE+BOM")
    else:
        encoding = "non-utf16"
        warnings.append("skin.ini does not start with UTF-16LE BOM (0xFF 0xFE)")
        try:
            text = raw.decode("utf-8-sig")
        except UnicodeDecodeError:
            text = raw.decode("gb18030", "replace")

    sections: dict[str, dict[str, str]] = {}
    current = ""
    for raw_line in text.splitlines():
        line = raw_line.strip()
        if not line or line.startswith((";", "#")):
            continue
        if line.startswith("[") and line.endswith("]"):
            current = line[1:-1].strip()
            sections.setdefault(current, {})
        elif "=" in line and current:
            key, val = line.split("=", 1)
            sections[current][key.strip()] = val.strip()
    return encoding, sections, warnings


def inspect(path: Path) -> dict:
    warnings: list[str] = []
    with zipfile.ZipFile(path) as archive:
        bad = archive.testzip()
        if bad is not None:
            warnings.append(f"corrupt zip member: {bad}")
        infos = archive.infolist()
        members = [i.filename for i in infos]
        if any("/" in m or "\\" in m for m in members):
            warnings.append("classic Windows SSF should normally be a flat archive without subdirectories")
        ini_names = [m for m in members if m.lower() == "skin.ini"]
        if not ini_names:
            raise SystemExit("missing skin.ini in .ssf archive")
        ini_raw = archive.read(ini_names[0])
        encoding, sections, ini_warnings = parse_ini(ini_raw)
        warnings.extend(ini_warnings)

        images = {}
        for info in infos:
            if info.filename.lower().endswith((".png", ".bmp")):
                images[info.filename] = image_info(info.filename, archive.read(info.filename))

    lower_members = {m.lower() for m in members}
    referenced = set()
    for sec_values in sections.values():
        for val in sec_values.values():
            for token in ASSET_TOKEN_RE.findall(val):
                referenced.add(token)
    missing = sorted(name for name in referenced if name.lower() not in lower_members)
    if missing:
        warnings.append("missing referenced assets: " + ", ".join(missing))

    for req_sec in ("General", "Display", "Scheme_H1", "StatusBar"):
        if req_sec not in sections:
            warnings.append(f"missing expected section [{req_sec}]")

    general = sections.get("General", {})
    h1 = sections.get("Scheme_H1", {})
    return {
        "path": str(path),
        "file_count": len(members),
        "ini_encoding": encoding,
        "skin_name": general.get("skin_name"),
        "skin_version": general.get("skin_version"),
        "sections": list(sections.keys()),
        "h1_pic": h1.get("pic"),
        "h1_layout_horizontal": h1.get("layout_horizontal"),
        "h1_custom0": h1.get("custom0"),
        "images": images,
        "warnings": warnings,
    }


def main() -> None:
    parser = argparse.ArgumentParser(description="Inspect a classic Windows Sogou .ssf package.")
    parser.add_argument("path", type=Path)
    parser.add_argument("--json", action="store_true")
    args = parser.parse_args()
    result = inspect(args.path.resolve())
    if args.json:
        print(json.dumps(result, ensure_ascii=False, indent=2))
        return
    print(f"Skin: {result['skin_name']} (v{result['skin_version']})")
    print(f"Files: {result['file_count']} | Encoding: {result['ini_encoding']}")
    print(f"H1: pic={result['h1_pic']} stretch_h={result['h1_layout_horizontal']} custom0={result['h1_custom0']}")
    if result["warnings"]:
        print("Warnings:")
        for warning in result["warnings"]:
            print(f"  - {warning}")


if __name__ == "__main__":
    main()
