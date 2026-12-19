from __future__ import annotations

import importlib.util
from pathlib import Path
import plistlib
import struct
import sys
import tempfile
import unittest
import zlib

from PIL import Image, ImageDraw


ROOT = Path(__file__).resolve().parents[1]
SKILL = ROOT / "skills" / "sogou-skin-maker"
SCRIPTS = SKILL / "scripts"
if str(SCRIPTS) not in sys.path:
    sys.path.insert(0, str(SCRIPTS))


def load_module(name: str, path: Path):
    spec = importlib.util.spec_from_file_location(name, path)
    if spec is None or spec.loader is None:
        raise RuntimeError(f"cannot load {path}")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def png_rgba(red: int, green: int, blue: int, alpha: int = 255) -> bytes:
    signature = b"\x89PNG\r\n\x1a\n"

    def chunk(kind: bytes, payload: bytes) -> bytes:
        crc = zlib.crc32(kind + payload) & 0xFFFFFFFF
        return struct.pack(">I", len(payload)) + kind + payload + struct.pack(">I", crc)

    ihdr = struct.pack(">IIBBBBB", 1, 1, 8, 6, 0, 0, 0)
    raw = bytes((0, red, green, blue, alpha))
    return signature + chunk(b"IHDR", ihdr) + chunk(b"IDAT", zlib.compress(raw)) + chunk(b"IEND", b"")


class SkillPackageTests(unittest.TestCase):
    def test_metadata_consistency_and_public_safety(self) -> None:
        skill_md = (SKILL / "SKILL.md").read_text(encoding="utf-8")
        yaml_text = (SKILL / "agents" / "openai.yaml").read_text(encoding="utf-8")
        self.assertTrue(skill_md.startswith("---\n"))
        self.assertIn("\nname: sogou-skin-maker\n", skill_md)
        self.assertIn("$sogou-skin-maker", yaml_text)
        # Pure desktop scope: no contradictory mobile promises left in metadata
        self.assertNotIn("手机", yaml_text)

        forbidden_suffixes = {".ssf", ".mssf"}
        forbidden_text = ("/" + "Users/", "/" + "var/folders/", "/" + "private/tmp/", "BEGIN PRIVATE KEY")
        text_suffixes = {".md", ".py", ".yaml", ".yml"}
        for path in SKILL.rglob("*"):
            if not path.is_file():
                continue
            self.assertNotIn(path.suffix.lower(), forbidden_suffixes, path)
            if path.suffix.lower() not in text_suffixes:
                continue
            text = path.read_text(encoding="utf-8")
            for marker in forbidden_text:
                self.assertNotIn(marker, text, path)

    def test_tools_compile(self) -> None:
        for path in SCRIPTS.glob("*.py"):
            compile(path.read_text(encoding="utf-8"), str(path), "exec")

    def test_mssf_pack_and_inspect_round_trip(self) -> None:
        packer = load_module("pack_mssf", SCRIPTS / "pack_mssf.py")
        inspector = load_module("inspect_mssf", SCRIPTS / "inspect_mssf.py")
        with tempfile.TemporaryDirectory() as tmp:
            temp = Path(tmp)
            inner = temp / "skin"
            inner.mkdir()
            plist = {
                "AdditionalInfo": {"SkinName": "Test Skin"},
                "SkinInfo": {
                    "TrunkImageInfo": {
                        "ImgNode": {"ImgName": "skin.png", "StretchCenter": "0,0,1,1"},
                        "CurOffset": "0,0",
                    },
                    "FontSetting": {"Padding": "0,0,0,0"},
                },
            }
            (inner / "skin.plist").write_bytes(plistlib.dumps(plist))
            (inner / "skin.png").write_bytes(png_rgba(255, 128, 128))
            package = temp / "test.mssf"
            packer.pack(inner, package)
            result = inspector.inspect(package)
            self.assertEqual(result["outer_members"], ["Skin"])
            self.assertEqual(result["skin_name"], "Test Skin")
            self.assertEqual(result["images"]["skin.png"]["width"], 1)

    def test_ssf_pack_and_inspect_round_trip(self) -> None:
        packer = load_module("pack_ssf", SCRIPTS / "pack_ssf.py")
        inspector = load_module("inspect_ssf", SCRIPTS / "inspect_ssf.py")
        with tempfile.TemporaryDirectory() as tmp:
            temp = Path(tmp)
            src = temp / "win"
            src.mkdir()
            (src / "skin1.png").write_bytes(png_rgba(240, 220, 200))
            (src / "bar.png").write_bytes(png_rgba(240, 220, 200))
            (src / "skin.ini").write_text(
                "[General]\nskin_name=WinTest\nskin_version=2.0\n"
                "[Display]\nfont_size=16\n"
                "[Scheme_H1]\npic=skin1.png\nlayout_horizontal=0,10,20\n"
                "[StatusBar]\npic=bar.png\n",
                encoding="utf-8",
            )
            out_ssf = temp / "test.ssf"
            packer.pack(src, out_ssf)
            report = inspector.inspect(out_ssf)
            self.assertEqual(report["ini_encoding"], "utf-16le-bom")
            self.assertEqual(report["skin_name"], "WinTest")
            self.assertEqual(report["warnings"], [])

    def test_apng_variable_delays(self) -> None:
        apng = load_module("apng_tool", SCRIPTS / "apng_tool.py")
        with tempfile.TemporaryDirectory() as tmp:
            temp = Path(tmp)
            frames = [temp / f"f{i}.png" for i in range(4)]
            for idx, fp in enumerate(frames):
                fp.write_bytes(png_rgba(40 * idx, 100, 200))
            output = temp / "motion.png"
            apng.assemble(frames, output, plays=0, per_frame_delays_cs=[160, 18, 22, 95])
            result = apng.inspect(output)
            self.assertEqual(result["frames"], 4)
            self.assertEqual([fc["delay_num"] for fc in result["frame_controls"]], [160, 18, 22, 95])

    def test_custom_trunk_art_frame_only_and_dark_mode(self) -> None:
        """Verify frame-only (no mascot) uses calibrated CurOffset and custom --trunk-art purifies stretch band."""
        composer = load_module("compose_skin_package", SCRIPTS / "compose_skin_package.py")
        with tempfile.TemporaryDirectory() as tmp:
            temp = Path(tmp)
            # Dark neon custom object frame on black background
            trunk_p = temp / "dark_terminal_bar.png"
            im = Image.new("RGB", (620, 220), (0, 0, 0))
            d = ImageDraw.Draw(im)
            d.rounded_rectangle((18, 20, 602, 200), radius=34, fill=(24, 28, 36), outline=(72, 240, 178), width=6)
            im.save(trunk_p, "PNG")

            cut_dark = composer.extract_cutout(im, bg_mode="dark")
            self.assertEqual(cut_dark.getpixel((2, 2))[3], 0)
            self.assertEqual(cut_dark.getpixel((310, 110))[3], 255)

            res = composer.compose_bundle(
                output_dir=temp / "out_terminal",
                skin_name="暗夜终端·极客绿",
                tokens={
                    "capsule_hex": "#181C24",
                    "frame_hex": "#222834",
                    "border_hex": "#48F0B2",
                    "pill_hex": "#1F3B36",
                    "highlight_text_hex": "#56F5BD",
                    "text_hex": "#E6EDF3",
                },
                layout="frame-only",
                trunk_art=trunk_p,
                bg_mode="dark",
                style_title="复古终端界面",
                design_note="纯框体暗黑终端风格，无冗余生物贴纸。",
            )
            self.assertEqual(res["layout"], "frame-only")
            self.assertFalse(res["has_subject"])
            self.assertTrue(res["is_dark_theme"])
            self.assertEqual(res["macos_validation"]["warnings"], [])
            self.assertEqual(res["windows_validation"]["warnings"], [])
            # Must NOT inherit -73,-42 mascot offset when frame-only!
            self.assertEqual(res["macos_validation"]["trunk_offset"], "-16,-10")
            self.assertNotIn("chars_0.png", res["macos_validation"]["images"])
            self.assertIsNone(res["windows_validation"]["h1_custom0"])
            html_content = Path(res["preview_html"]).read_text(encoding="utf-8")
            self.assertIn("复古终端界面", html_content)
            self.assertNotIn("毛线球", html_content)

    def test_universal_n_frame_object_motion_and_left_stage(self) -> None:
        """Verify arbitrary N-frame non-creature animation (e.g. 4-frame coffee steam) in left-stage layout."""
        composer = load_module("compose_skin_package", SCRIPTS / "compose_skin_package.py")
        with tempfile.TemporaryDirectory() as tmp:
            temp = Path(tmp)
            frames = []
            for idx in range(4):
                fp = temp / f"coffee_steam_{idx}.png"
                im = Image.new("RGB", (220, 220), (255, 255, 255))
                d = ImageDraw.Draw(im)
                d.rounded_rectangle((50, 90, 170, 190), radius=18, fill=(255, 252, 245), outline=(92, 64, 44), width=5)
                # Animated rising steam line shifting each frame
                d.line((100, 75 - idx * 8, 110, 45 - idx * 8), fill=(180, 165, 150), width=4)
                im.save(fp, "PNG")
                frames.append(fp)

            res = composer.compose_bundle(
                output_dir=temp / "out_coffee",
                skin_name="拿铁热气·左侧剧场",
                layout="left-stage",
                subject_frames=frames,
                frame_delays_cs=[22, 22, 22, 22],
                author="DemoCreator",
                style_title="手冲咖啡小票风",
            )
            self.assertEqual(res["layout"], "left-stage")
            self.assertEqual(res["frame_count"], 4)
            self.assertEqual(res["delays_cs"], [22, 22, 22, 22])
            self.assertEqual(res["author"], "DemoCreator")
            self.assertEqual(res["macos_validation"]["warnings"], [])
            self.assertEqual(res["windows_validation"]["warnings"], [])
            self.assertEqual(res["macos_validation"]["images"]["chars_0@2x.png"]["apng_frames"], 4)
            self.assertIn("win_slot_metrics", res)
            html_both = Path(res["preview_html"]).read_text(encoding="utf-8")
            self.assertIn("Windows (.ssf)", html_both)
            self.assertIn('id="heroWin"', html_both)
            self.assertNotIn('border-image-source: url("")', html_both)

    def test_single_platform_preview_omits_missing_platform_switch(self) -> None:
        """Ensure Mac-only builds never show a broken empty Windows toggle button in preview HTML."""
        composer = load_module("compose_skin_package", SCRIPTS / "compose_skin_package.py")
        with tempfile.TemporaryDirectory() as tmp:
            temp = Path(tmp)
            res = composer.compose_bundle(
                output_dir=temp / "out_mac_only",
                skin_name="仅Mac纯框测试",
                layout="frame-only",
                platforms="mac",
            )
            html_mac = Path(res["preview_html"]).read_text(encoding="utf-8")
            self.assertIn('id="heroMac"', html_mac)
            self.assertNotIn('id="heroWin"', html_mac)
            self.assertNotIn("switchPlatform('win'", html_mac)

    def test_ivory_bar_cutout_and_upward_motion_headroom(self) -> None:
        """Ensure pale ivory ceramic bars survive white-bg cutout and falling/rising motion frames never clip at y=0."""
        composer = load_module("compose_skin_package", SCRIPTS / "compose_skin_package.py")
        with tempfile.TemporaryDirectory() as tmp:
            temp = Path(tmp)
            # 1. Pale ivory bar (#F0EAE0, distance ~22 from #FFFFFF) on pure white background
            bar = Image.new("RGB", (400, 140), (255, 255, 255))
            d = ImageDraw.Draw(bar)
            d.rounded_rectangle((30, 20, 370, 120), radius=40, fill=(240, 234, 224), outline=(228, 220, 208), width=4)
            cut = composer.extract_cutout(bar, bg_mode="auto")
            self.assertEqual(cut.getpixel((4, 4))[3], 0)
            self.assertGreater(cut.getpixel((200, 70))[3], 240)

            # 2. Subject frame 0 (cup at bottom) + frame 1 (falling ice cube far above cup)
            f0 = temp / "cup_rest.png"
            f1 = temp / "cup_drop.png"
            im0 = Image.new("RGBA", (300, 300), (0, 0, 0, 0))
            ImageDraw.Draw(im0).rounded_rectangle((90, 150, 210, 270), radius=16, fill=(180, 130, 90, 255))
            im0.save(f0, "PNG")

            im1 = im0.copy()
            # Falling ice cube high above the cup (y=40..90)
            ImageDraw.Draw(im1).rounded_rectangle((125, 40, 175, 90), radius=8, fill=(220, 240, 255, 255))
            im1.save(f1, "PNG")

            aligned = composer.align_subject_frames([f0, f1], (200, 160), (150, 124), bottom_y=144, bg_mode="transparent")
            bbox1 = composer.solid_alpha_bbox(aligned[1], threshold=48)
            self.assertIsNotNone(bbox1)
            # Top of falling ice cube must NOT be clipped against y=0
            self.assertGreaterEqual(bbox1[1], 1)

    def test_themed_status_icons_strip_and_sticker_statusbar(self) -> None:
        """Verify 1x3 themed status icon strip cuts out cleanly and builds subject-only sticker status bar."""
        composer = load_module("compose_skin_package", SCRIPTS / "compose_skin_package.py")
        with tempfile.TemporaryDirectory() as tmp:
            temp = Path(tmp)
            strip_p = temp / "icons_1x3.jpg"
            strip = Image.new("RGB", (600, 200), (255, 255, 255))
            d = ImageDraw.Draw(strip)
            d.rounded_rectangle((40, 40, 160, 160), radius=24, fill=(180, 215, 240), outline=(90, 120, 150), width=4)
            d.rounded_rectangle((240, 40, 360, 160), radius=24, fill=(180, 215, 240), outline=(90, 120, 150), width=4)
            d.ellipse((440, 45, 560, 155), fill=(120, 72, 42), outline=(70, 40, 20), width=4)
            strip.save(strip_p, "JPEG")

            subj_p = temp / "cup.png"
            subj = Image.new("RGBA", (180, 180), (0, 0, 0, 0))
            ImageDraw.Draw(subj).rounded_rectangle((40, 40, 140, 160), radius=16, fill=(195, 145, 95, 255))
            subj.save(subj_p, "PNG")

            res = composer.compose_bundle(
                output_dir=temp / "out_themed",
                skin_name="主题图标贴纸测试",
                layout="left-stage",
                subject_frames=[subj_p],
                bg_mode="transparent",
                status_icons_strip=strip_p,
                platforms="win",
            )
            self.assertEqual(res["windows_validation"]["warnings"], [])
            sb = res["win_statusbar_meta"]
            self.assertEqual(sb["style"], "sticker")
            self.assertTrue(sb["themed_icons"])
            self.assertEqual(sb["cn_size"], [34, 34])
            self.assertEqual(sb["menu_size"], [32, 32])

    def test_minimalist_white_bar_never_hollows_out_on_white_or_grey_backdrop(self) -> None:
        """Regression test for WorkBuddy failure: hairline pale-ivory bar on #FFFFFF or pure-white bar on #808080 must stay 100% opaque inside."""
        composer = load_module("compose_skin_package", SCRIPTS / "compose_skin_package.py")
        # Case A: Hairline light-grey border around ivory interior (245,243,233) on pure #FFFFFF (with a 1px corner gap!)
        im_w = Image.new("RGB", (400, 140), (255, 255, 255))
        d = ImageDraw.Draw(im_w)
        d.rectangle((30, 24, 370, 116), fill=(245, 243, 233), outline=(210, 210, 210), width=1)
        d.point((30, 24), fill=(255, 255, 255))  # intentional hairline leak
        cut_w = composer.extract_trunk_cutout_safe(im_w, bg_mode="auto")
        self.assertEqual(cut_w.getpixel((4, 4))[3], 0)
        self.assertEqual(cut_w.getpixel((200, 70))[3], 255)

        # Case B: Pure #FFFFFF minimalist bar isolated on contrasting mid-grey #808080 studio backdrop
        im_g = Image.new("RGB", (400, 140), (128, 128, 128))
        ImageDraw.Draw(im_g).rounded_rectangle((30, 24, 370, 116), radius=12, fill=(255, 255, 255), outline=(60, 72, 64), width=2)
        cut_g = composer.extract_trunk_cutout_safe(im_g, bg_mode="auto")
        self.assertEqual(cut_g.getpixel((4, 4))[3], 0)
        self.assertEqual(cut_g.getpixel((200, 70))[3], 255)

    def test_gradient_dark_bar_stays_vertically_centered(self) -> None:
        """Regression test for Doubao dark-navy gradient scroll: subtle vertical shading must NOT push text down."""
        composer = load_module("compose_skin_package", SCRIPTS / "compose_skin_package.py")
        im = Image.new("RGBA", (316, 120), (0, 0, 0, 0))
        px = im.load()
        # Symmetric dark-navy leather bar y=12..108, x=16..300 with smooth vertical gradient (+24 luminance top->bottom)
        for y in range(12, 108):
            t = (y - 12) / 96.0
            r = int(14 + t * 18)
            g = int(20 + t * 22)
            b = int(38 + t * 24)
            for x in range(16, 300):
                px[x, y] = (r, g, b, 255)
        slot = composer.measure_reading_slot_1x(im)
        # Must stay symmetrical vertically (diff < 4pt -> zero downward drift!)
        self.assertLessEqual(abs(slot["slot_top_1x"] - slot["slot_bottom_inset_1x"]), 3)


if __name__ == "__main__":
    unittest.main()
