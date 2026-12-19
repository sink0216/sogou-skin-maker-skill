#!/usr/bin/env python3
"""Generate a theme-agnostic, layout-aware interactive live-typing preview studio (实时打字预览台.html).

Supports all layouts (`top-left`, `left-stage`, `frame-only`), light & dark themes,
static or arbitrary N-frame APNG motion, and direct macOS .mssf / Windows .ssf downloads.
"""

from __future__ import annotations

import base64
import html
import io
import json
from pathlib import Path
import webbrowser
import zipfile


def b64_data_uri(data: bytes, mime: str = "image/png") -> str:
    return f"data:{mime};base64," + base64.b64encode(data).decode("ascii")


def extract_mssf_assets(mssf_path: Path) -> dict[str, str]:
    assets: dict[str, str] = {}
    if not mssf_path.is_file():
        return assets
    with zipfile.ZipFile(mssf_path) as outer:
        inner_bytes = outer.read("Skin")
    with zipfile.ZipFile(io.BytesIO(inner_bytes)) as inner:
        names = set(inner.namelist())
        for key, filename in [
            ("mac_trunk_2x", "skin@2x.png"),
            ("mac_char_2x", "chars_0@2x.png"),
            ("mac_humming_2x", "humming_def@2x.png"),
        ]:
            if filename in names:
                assets[key] = b64_data_uri(inner.read(filename))
    return assets


def extract_ssf_assets(ssf_path: Path) -> dict[str, str]:
    assets: dict[str, str] = {}
    if not ssf_path.is_file():
        return assets
    with zipfile.ZipFile(ssf_path) as zf:
        names = {n.lower(): n for n in zf.namelist()}
        for key, filename in [
            ("win_skin1", "skin1.png"),
            ("win_custom0", "h1_custom_subject.png"),
            ("win_bar", "bar.png"),
            ("win_cn_normal", "cn_normal.png"),
            ("win_cn_hover", "cn_hover.png"),
            ("win_cn_pressed", "cn_pressed.png"),
            ("win_menu_normal", "menu_normal.png"),
        ]:
            if filename in names:
                assets[key] = b64_data_uri(zf.read(names[filename]))
    return assets


def generate_preview_html(
    bundle_info: dict,
    out_html: Path,
    open_browser: bool = False,
) -> Path:
    tokens = bundle_info["tokens"]
    chips = bundle_info.get("chips", [])
    skin_name = bundle_info["skin_name"]
    style_title = bundle_info.get("style_title", "定制风格")
    design_note = bundle_info.get(
        "design_note",
        "左右固定端盖承载材质与视觉焦点，正中拉伸带自动净化，长短句打字均保持原比例不变形。",
    )
    layout = bundle_info.get("layout", "top-left")
    has_subject = bool(bundle_info.get("has_subject", False))
    is_animated = bool(bundle_info.get("animated", False))
    frame_count = int(bundle_info.get("frame_count", 0))
    is_dark_theme = bool(bundle_info.get("is_dark_theme", False))

    mac_assets = extract_mssf_assets(Path(bundle_info["macos_mssf"])) if "macos_mssf" in bundle_info else {}
    win_assets = extract_ssf_assets(Path(bundle_info["windows_ssf"])) if "windows_ssf" in bundle_info else {}

    mac_rel = Path(bundle_info["macos_mssf"]).name if "macos_mssf" in bundle_info else ""
    win_rel = Path(bundle_info["windows_ssf"]).name if "windows_ssf" in bundle_info else ""

    chip_html_parts = []
    for ch in chips:
        hx = html.escape(ch["hex"])
        lbl = html.escape(ch.get("label", ""))
        chip_html_parts.append(
            f'<button class="palette-chip" onclick="copyHex(\'{hx}\')" title="点击复制 {hx}">'
            f'<span class="chip-swatch" style="background:{hx}"></span>'
            f'<span class="chip-label">{lbl}</span>'
            f"</button>"
        )

    dl_parts = []
    if mac_rel:
        dl_parts.append(f'<a class="dl-btn dl-primary" href="./{html.escape(mac_rel)}" download>下载 Mac 皮肤 (.mssf)</a>')
    if win_rel:
        dl_parts.append(f'<a class="dl-btn dl-secondary" href="./{html.escape(win_rel)}" download>下载 Win 皮肤 (.ssf)</a>')

    mac_trunk = mac_assets.get("mac_trunk_2x", "")
    mac_char = mac_assets.get("mac_char_2x", "") if has_subject else ""
    win_skin1 = win_assets.get("win_skin1", "")
    win_custom = win_assets.get("win_custom0", "") if has_subject else ""
    win_bar = win_assets.get("win_bar", "")
    win_cn_n = win_assets.get("win_cn_normal", "")
    win_cn_h = win_assets.get("win_cn_hover", "")
    win_cn_p = win_assets.get("win_cn_pressed", "")
    win_menu = win_assets.get("win_menu_normal", "")

    has_mac = bool(mac_trunk)
    has_win = bool(win_skin1)
    if has_mac and has_win:
        platform_meta_label = "Mac &amp; Windows 双击安装"
    elif has_mac:
        platform_meta_label = "macOS 双击安装"
    elif has_win:
        platform_meta_label = "Windows 双击安装"
    else:
        platform_meta_label = "桌面皮肤预览"

    platform_switch_html = ""
    if has_mac and has_win:
        platform_switch_html = (
            '<div class="mode-switch">'
            '<button class="mode-btn active" onclick="switchPlatform(\'mac\', this)">macOS (.mssf)</button>'
            '<button class="mode-btn" onclick="switchPlatform(\'win\', this)">Windows (.ssf)</button>'
            "</div>"
        )

    apng_plays = int(bundle_info.get("apng_plays", 1))
    motion_label = (
        f"克制彩蛋微动效（{frame_count} 帧 · {'停顿轻动1次' if apng_plays == 1 else '舒缓循环'}）"
        if is_animated
        else "纯净静态版"
    )
    layout_labels = {
        "top-left": "顶边探头构图",
        "left-stage": "左侧剧场构图",
        "frame-only": "纯框体构图",
    }
    layout_label = layout_labels.get(layout, layout)

    # Dynamic positioning strictly derived from auto-measured reading slot metrics (zero guessed magic margins!)
    slot = bundle_info.get("slot_metrics") or {}
    safe_left = int(slot.get("safe_left_1x", 32))
    safe_right = int(slot.get("safe_right_inset_1x", 32))
    slot_top = int(slot.get("slot_top_1x", 14))
    slot_bot = int(slot.get("slot_bottom_inset_1x", 14))
    # Auto-center vertically ONLY when there is a genuine top titlebar asymmetry (>=5pt difference, e.g. Win98 dialog)
    diff_tb = slot_top - slot_bot
    cand_dy = max(-4, min(8, diff_tb // 2)) if abs(diff_tb) >= 5 else 0
    cand_mt = -6 + cand_dy
    cand_mb = -6 - cand_dy
    # .mac-bar border-width is 22px 68px 22px 62px -> actual inset = 62 + margin_left, 68 + margin_right
    cand_ml = safe_left - 62
    cand_mr = safe_right - 68

    if layout == "frame-only":
        hero_pad_top = "44px"
        mac_pet_css = "display: none;"
        mac_cands_margin = f"{cand_mt}px {cand_mr}px {cand_mb}px {cand_ml}px"
        dark_margin_top = "8px"
    elif layout == "left-stage":
        hero_pad_top = "66px"
        mac_pet_css = "left: -46px; top: -18px; width: 92px; height: 74px;"
        mac_cands_margin = f"{cand_mt}px {cand_mr}px {cand_mb}px {cand_ml}px"
        dark_margin_top = "24px"
    else:  # top-left
        hero_pad_top = "96px"
        mac_pet_css = "left: 2px; top: -54px; width: 100px; height: 80px;"
        mac_cands_margin = f"{cand_mt}px {cand_mr}px {cand_mb}px {cand_ml}px"
        dark_margin_top = "44px"
    compact_cands_margin = f"{cand_mt}px {cand_mr}px {cand_mb}px {cand_ml}px"

    win_slot = bundle_info.get("win_slot_metrics") or {}
    win_safe_left = max(int(win_slot.get("safe_left", 98 if has_subject else 72)), 98 if has_subject else 72)
    win_safe_right = int(win_slot.get("safe_right_inset", 66))
    win_slot_top = int(win_slot.get("slot_top", 44))
    win_slot_bot = int(win_slot.get("slot_bottom", 104))
    win_dy = max(-4, min(10, ((win_slot_top + win_slot_bot) // 2) - 74))
    # .win-bar border-width is 60px 190px 34px 170px -> keep total height pinned to ~120px (zero vertical stretch on end caps!)
    win_ml = win_safe_left - 170
    win_mr = win_safe_right - 190
    win_inner_margin = f"{-12 + win_dy}px {win_mr}px {-11 - win_dy}px {win_ml}px"
    win_wrap_default_display = "none" if has_mac else "inline-flex"
    mac_wrap_default_display = "inline-flex" if has_mac else "none"
    sb_meta = bundle_info.get("win_statusbar_meta") or {}
    sb_bar_sz = sb_meta.get("bar_size", [172, 112])
    sb_cn_pos = sb_meta.get("cn_pos", [68, 67])
    sb_cn_sz = sb_meta.get("cn_size", [30, 26])
    sb_menu_pos = sb_meta.get("menu_pos", [112, 67])
    sb_menu_sz = sb_meta.get("menu_size", [28, 26])
    hero_default_cls = "hero-card stage-dark-surface" if is_dark_theme else "hero-card"
    state_json = json.dumps({"skinName": skin_name, "styleTitle": style_title, "layout": layout}, ensure_ascii=False)

    page = f"""<!DOCTYPE html>
<html lang="zh-CN">
<head>
<meta charset="UTF-8" />
<meta name="viewport" content="width=device-width, initial-scale=1.0" />
<title>{html.escape(skin_name)} · 实时打字预览台</title>
<style>
  :root {{
    --capsule: {tokens['capsule_hex']};
    --frame: {tokens['frame_hex']};
    --border: {tokens['border_hex']};
    --pill: {tokens['pill_hex']};
    --ink: {tokens['text_hex']};
    --hot: {tokens['highlight_text_hex']};
  }}
  * {{ box-sizing: border-box; margin: 0; padding: 0; }}
  body {{
    font-family: "PingFang SC", "Hiragino Sans GB", "Microsoft YaHei UI", -apple-system, BlinkMacSystemFont, sans-serif;
    background: #F4EFE6;
    color: #2B2926;
    min-height: 100vh;
    padding: 32px 38px 52px;
    -webkit-font-smoothing: antialiased;
  }}
  .board {{ max-width: 1180px; margin: 0 auto; }}

  .header {{
    display: flex;
    align-items: flex-end;
    justify-content: space-between;
    gap: 24px;
    flex-wrap: wrap;
    margin-bottom: 22px;
  }}
  .eyebrow {{
    font-size: 12px;
    font-weight: 700;
    letter-spacing: 0.08em;
    color: var(--hot);
    margin-bottom: 5px;
    text-transform: uppercase;
  }}
  .main-title {{
    font-size: 30px;
    font-weight: 650;
    letter-spacing: -0.02em;
    color: #22201D;
    line-height: 1.2;
  }}
  .sub-meta {{ font-size: 13px; color: #7D776D; margin-top: 6px; }}
  .header-right {{ display: flex; flex-direction: column; align-items: flex-end; gap: 12px; }}
  .top-actions {{ display: flex; align-items: center; gap: 10px; flex-wrap: wrap; }}
  .status-pill {{
    background: #FFFDF9;
    border: 1px solid rgba(43,41,38,0.09);
    border-radius: 999px;
    padding: 6px 14px;
    font-size: 11px;
    font-weight: 650;
    letter-spacing: 0.05em;
    color: #6E685F;
  }}
  .dl-btn {{
    display: inline-flex; align-items: center; padding: 9px 18px;
    border-radius: 999px; font-size: 13px; font-weight: 600;
    text-decoration: none; cursor: pointer; border: 1px solid transparent;
    transition: transform 0.15s ease;
  }}
  .dl-primary {{ background: #24221F; color: #FFFDF9; box-shadow: 0 6px 16px rgba(36,34,31,0.14); }}
  .dl-primary:hover {{ transform: translateY(-1px); background: #383530; }}
  .dl-secondary {{ background: #FFFDF9; color: #2B2926; border-color: rgba(43,41,38,0.15); }}
  .dl-secondary:hover {{ transform: translateY(-1px); background: #FAF6EE; }}

  .palette-bar {{ display: flex; align-items: center; gap: 14px; flex-wrap: wrap; }}
  .palette-chip {{ display: inline-flex; align-items: center; gap: 7px; background: transparent; border: none; cursor: pointer; padding: 2px 4px; }}
  .chip-swatch {{ width: 22px; height: 22px; border-radius: 6px; border: 1px solid rgba(0,0,0,0.12); }}
  .chip-label {{ font-size: 11px; font-weight: 600; letter-spacing: 0.05em; color: #746E65; }}

  .hero-card {{
    background: #FFFDF9;
    border-radius: 26px;
    border: 1px solid rgba(43,41,38,0.07);
    padding: 24px 34px 28px;
    box-shadow: 0 12px 34px rgba(52, 46, 36, 0.04);
    transition: background 0.2s ease, color 0.2s ease;
  }}
  .hero-card.stage-dark-surface {{
    background: #1C1F22;
    color: #E6E8EA;
    border-color: rgba(255,255,255,0.08);
  }}
  .hero-card.stage-dark-surface .section-caption,
  .hero-card.stage-dark-surface .arch-note {{ color: #A6AEB5; }}
  .hero-card.stage-dark-surface .live-input {{ background: #272B30; color: #F2F4F6; border-color: rgba(255,255,255,0.14); }}
  .hero-card.stage-dark-surface .mode-switch {{ background: #272B30; }}
  .hero-card.stage-dark-surface .mode-btn {{ color: #A6AEB5; }}
  .hero-card.stage-dark-surface .mode-btn.active {{ background: #373D44; color: #FFFFFF; }}
  .hero-card.stage-dark-surface .arch-col {{ border-top-color: rgba(255,255,255,0.16); color: #8B939B; }}

  .hero-toolbar {{ display: flex; align-items: center; justify-content: space-between; gap: 16px; flex-wrap: wrap; }}
  .section-caption {{ font-size: 13px; color: #7A746B; font-weight: 500; }}
  .live-controls {{ display: flex; align-items: center; gap: 10px; flex-wrap: wrap; }}
  .live-input {{
    width: 240px; padding: 8px 14px; border-radius: 999px;
    border: 1.5px solid rgba(43,41,38,0.14); background: #FAF7F0;
    font-size: 13px; color: #24221F; outline: none;
  }}
  .live-input:focus {{ border-color: var(--border); }}
  .mode-switch {{ display: inline-flex; background: #F3EFE6; padding: 3px; border-radius: 999px; }}
  .mode-btn {{
    border: none; background: transparent; padding: 5px 12px; border-radius: 999px;
    font-size: 12px; font-weight: 600; color: #6E685F; cursor: pointer;
  }}
  .mode-btn.active {{ background: #FFFDF9; color: #22201D; box-shadow: 0 2px 6px rgba(0,0,0,0.06); }}

  .hero-stage {{
    padding: {hero_pad_top} 24px 26px;
    display: flex; flex-direction: column; align-items: center; justify-content: center;
    overflow: hidden;
  }}
  .hero-scaler-outer {{
    width: 100%;
    display: flex;
    justify-content: center;
    align-items: center;
    min-height: 92px;
  }}
  .hero-scaler {{
    transform-origin: center center;
    margin-bottom: 10px;
  }}

  .mac-wrap {{ position: relative; display: {mac_wrap_default_display}; align-items: center; }}
  .states-card .mac-wrap, .dark-card .mac-wrap {{ display: inline-flex; }}
  .mac-pet {{ position: absolute; {mac_pet_css} pointer-events: none; z-index: 4; }}
  .mac-bar {{
    position: relative; display: inline-flex; align-items: center; min-height: 60px;
    border-style: solid; border-width: 22px 68px 22px 62px;
    border-image-source: url("{mac_trunk}");
    border-image-slice: 44 136 44 124 fill;
    border-image-repeat: stretch;
    filter: drop-shadow(0 6px 14px rgba(0, 0, 0, 0.09));
    z-index: 2;
  }}
  .mac-cands {{
    display: inline-flex; align-items: center; gap: 14px; white-space: nowrap;
    margin: {mac_cands_margin}; font-size: 16px; color: var(--ink);
  }}
  .mac-cands.compact {{ margin: {compact_cands_margin}; }}
  .cand {{ padding: 2px 9px; border-radius: 999px; cursor: pointer; user-select: none; }}
  .cand.hot {{ background: var(--pill); color: var(--hot); font-weight: 600; }}
  .pager-chevrons {{ font-size: 12px; color: var(--border); opacity: 0.72; margin-left: 6px; letter-spacing: 3px; font-weight: 700; }}

  .win-wrap {{ position: relative; display: {win_wrap_default_display}; align-items: flex-end; }}
  .win-pet {{ position: absolute; left: 2px; bottom: 2px; width: 100px; height: 120px; pointer-events: none; z-index: 4; }}
  .win-bar {{
    position: relative; display: inline-flex; flex-direction: column; justify-content: center; min-width: 360px;
    border-style: solid; border-width: 60px 190px 34px 170px;
    border-image-source: url("{win_skin1}");
    border-image-slice: 60 190 34 170 fill;
    border-image-repeat: stretch;
    filter: drop-shadow(0 6px 14px rgba(0, 0, 0, 0.09));
    z-index: 2;
  }}
  .win-inner {{ margin: {win_inner_margin}; display: flex; flex-direction: column; gap: 3px; white-space: nowrap; }}
  .win-py {{ font-size: 12px; font-weight: 600; color: var(--ink); opacity: 0.68; padding-left: 8px; line-height: 1.15; }}
  .win-sep {{ height: 1px; background: var(--border); opacity: 0.28; margin: 1px 0; }}
  .win-cands {{ display: inline-flex; align-items: center; gap: 10px; font-size: 14.5px; color: var(--ink); }}

  .arch-rule {{
    margin-top: 16px; width: 100%; max-width: 760px;
    display: grid; grid-template-columns: 140px 1fr 140px; gap: 18px;
    font-size: 11px; color: #9A9388; letter-spacing: 0.04em;
  }}
  .arch-col {{ border-top: 1px solid rgba(43,41,38,0.14); padding-top: 7px; text-align: center; }}
  .arch-col:first-child {{ text-align: left; color: var(--hot); }}
  .arch-col:last-child {{ text-align: right; color: var(--hot); }}
  .arch-note {{ text-align: center; font-size: 12.5px; color: #746E65; margin-top: 12px; }}

  .section-title {{ font-size: 15px; font-weight: 650; color: #3D3A35; margin: 24px 0 12px 4px; }}
  .bento {{ display: grid; grid-template-columns: 1.56fr 1fr; gap: 20px; }}
  @media (max-width: 960px) {{ .bento {{ grid-template-columns: 1fr; }} }}

  .states-card {{
    background: #FFFDF9; border-radius: 24px; border: 1px solid rgba(43,41,38,0.07);
    padding: 24px 28px; display: flex; flex-direction: column; gap: 20px;
  }}
  .states-top-row {{ display: grid; grid-template-columns: 1fr 1.2fr; gap: 18px; }}
  @media (max-width: 720px) {{ .states-top-row {{ grid-template-columns: 1fr; }} }}
  .state-label {{ font-size: 12px; color: #8D867B; margin-bottom: 10px; }}

  .dark-card {{
    background: #1F2423; color: #E5E8E6; border-radius: 24px;
    padding: 22px 24px; display: flex; flex-direction: column; justify-content: space-between; gap: 18px;
  }}
  .dark-label {{ font-size: 12px; color: #9BA5A2; margin-bottom: 10px; }}
  .status-showcase {{
    display: flex; align-items: center; justify-content: space-between; gap: 12px; flex-wrap: wrap;
    padding-top: 12px; border-top: 1px solid rgba(255,255,255,0.09);
  }}
  .win-status-box {{
    position: relative; width: {sb_bar_sz[0]}px; height: {sb_bar_sz[1]}px;
    background-image: url("{win_bar}"); background-size: {sb_bar_sz[0]}px {sb_bar_sz[1]}px; flex-shrink: 0;
  }}
  .win-status-box img.cn {{ position: absolute; left: {sb_cn_pos[0]}px; top: {sb_cn_pos[1]}px; width: {sb_cn_sz[0]}px; height: {sb_cn_sz[1]}px; }}
  .win-status-box img.menu {{ position: absolute; left: {sb_menu_pos[0]}px; top: {sb_menu_pos[1]}px; width: {sb_menu_sz[0]}px; height: {sb_menu_sz[1]}px; }}
  .tri-states {{ display: flex; align-items: center; gap: 12px; }}
  .tri-col {{ display: flex; flex-direction: column; align-items: center; gap: 6px; font-size: 10px; color: #8F9996; letter-spacing: 0.05em; }}
  .tri-col img {{ width: {sb_cn_sz[0]}px; height: {sb_cn_sz[1]}px; }}

  .toast {{
    position: fixed; bottom: 26px; right: 28px; background: #24221F; color: #FFFDF9;
    padding: 10px 18px; border-radius: 999px; font-size: 13px;
    opacity: 0; transform: translateY(8px); transition: all 0.2s ease; pointer-events: none;
  }}
  .toast.show {{ opacity: 1; transform: translateY(0); }}
</style>
</head>
<body>
<div class="board">
  <header class="header">
    <div>
      <div class="eyebrow">DESKTOP SKIN STUDIO · {html.escape(layout_label)}</div>
      <h1 class="main-title">{html.escape(skin_name)}</h1>
      <p class="sub-meta">{html.escape(style_title)} · {html.escape(motion_label)} · {platform_meta_label}</p>
    </div>
    <div class="header-right">
      <div class="top-actions">
        <span class="status-pill">LIVE PREVIEW · STRETCH SAFE</span>
        {"".join(dl_parts)}
      </div>
      <div class="palette-bar">
        {"".join(chip_html_parts)}
      </div>
    </div>
  </header>

  <section id="heroCard" class="{hero_default_cls}">
    <div class="hero-toolbar">
      <span class="section-caption">实时交互区 / 输入任意词句测试九宫格延展，点击候选词切换高亮态</span>
      <div class="live-controls">
        <input id="heroInput" class="live-input" type="text" value="春风" placeholder="输入任意文字测试拉伸..." />
        {platform_switch_html}
        <div class="mode-switch">
          <button class="mode-btn {"" if is_dark_theme else "active"}" onclick="toggleHeroSurface(false, this)">浅底</button>
          <button class="mode-btn {"active" if is_dark_theme else ""}" onclick="toggleHeroSurface(true, this)">暗底</button>
        </div>
        {('<button class="dl-btn dl-secondary" style="padding:5px 12px;font-size:12px" onclick="replayMotion()">重播一次动效</button>' if is_animated else '')}
      </div>
    </div>

    <div class="hero-stage">
      <div id="heroScalerOuter" class="hero-scaler-outer">
      <div id="heroScaler" class="hero-scaler">
        {f'''<div id="heroMac" class="mac-wrap">
          {f'<img class="mac-pet" src="{mac_char}" alt="主题视觉元素" />' if mac_char else ''}
          <div class="mac-bar">
            <div id="heroMacCands" class="mac-cands"></div>
          </div>
        </div>''' if has_mac else ''}

        {f'''<div id="heroWin" class="win-wrap">
          {f'<img class="win-pet" src="{win_custom}" alt="Windows 主题视觉元素" />' if win_custom else ''}
          <div class="win-bar">
            <div class="win-inner">
              <div id="heroWinPy" class="win-py">chun'feng</div>
              <div class="win-sep"></div>
              <div id="heroWinCands" class="win-cands"></div>
            </div>
          </div>
        </div>''' if has_win else ''}
      </div>
      </div>

      <div class="arch-rule">
        <div class="arch-col">FIXED LEFT</div>
        <div class="arch-col">STRETCH CENTER · 无损延展带</div>
        <div class="arch-col">FIXED RIGHT</div>
      </div>
      <p class="arch-note">{html.escape(design_note)}</p>
    </div>
  </section>

  <h2 class="section-title">运行状态矩阵实测</h2>
  <section class="bento">
    <div class="states-card">
      <div class="states-top-row">
        <div>
          <div class="state-label">短候选（极窄宽度）</div>
          <div class="mac-wrap">
            <div class="mac-bar">
              <div class="mac-cands compact">
                <span class="cand hot">1.好</span>
                <span class="cand">2.号</span>
              </div>
            </div>
          </div>
        </div>
        <div>
          <div class="state-label">非首选高亮（选中第 2 项）</div>
          <div class="mac-wrap">
            <div class="mac-bar">
              <div class="mac-cands compact">
                <span class="cand">1.春风</span>
                <span class="cand hot">2.春日</span>
                <span class="cand">3.春天</span>
              </div>
            </div>
          </div>
        </div>
      </div>

      <div>
        <div class="state-label">长词九宫格延展（左右固定端盖保持原比例）</div>
        <div class="mac-wrap">
          <div class="mac-bar">
            <div class="mac-cands compact">
              <span class="cand hot">1.今天也要开心</span>
              <span class="cand">2.今天天气</span>
              <span class="cand">3.今后</span>
              <span class="cand">4.今年</span>
            </div>
          </div>
        </div>
      </div>
    </div>

    <div class="dark-card">
      <div>
        <div class="dark-label">深色桌面壁纸边缘去白边与对比度检查</div>
        <div class="mac-wrap" style="margin-top: {dark_margin_top};">
          {f'<img class="mac-pet" src="{mac_char}" alt="深色背景边缘检查" />' if mac_char else ''}
          <div class="mac-bar">
            <div class="mac-cands">
              <span class="cand hot">1.晚安</span>
              <span class="cand">2.万安</span>
              <span class="cand">3.玩偶</span>
            </div>
          </div>
        </div>
      </div>

      <div class="status-showcase">
        {f'<div class="win-status-box" title="Windows 桌面状态栏"><img class="cn" src="{win_cn_n}" alt="中" /><img class="menu" src="{win_menu}" alt="菜单" /></div>' if win_bar else ''}
        <div class="tri-states">
          {f'<div class="tri-col"><span>NORMAL</span><img src="{win_cn_n}" alt="Normal" /></div>' if win_cn_n else ''}
          {f'<div class="tri-col"><span>HOVER</span><img src="{win_cn_h}" alt="Hover" /></div>' if win_cn_h else ''}
          {f'<div class="tri-col"><span>PRESSED</span><img src="{win_cn_p}" alt="Pressed" /></div>' if win_cn_p else ''}
        </div>
      </div>
    </div>
  </section>
</div>

<div id="toast" class="toast">已复制</div>

<script>
const META = {state_json};
let heroState = {{
  pinyin: "chun'feng",
  cands: ["春风", "春日", "春天", "纯粉", "春分"],
  selected: 0
}};

function guessPinyin(text) {{
  const t = text.trim();
  if (!t) return "hao";
  if (/^[a-zA-Z'\\s]+$/.test(t)) return t.toLowerCase().replace(/\\s+/g, "'");
  const map = ["chun", "feng", "kai", "xin", "ke", "ai", "tian", "qi"];
  const out = [];
  for (let i = 0; i < Math.min(t.length, 7); i++) out.push(map[i % map.length]);
  return out.join("'");
}}

function renderHero() {{
  const macBox = document.getElementById("heroMacCands");
  const winBox = document.getElementById("heroWinCands");
  const winPy = document.getElementById("heroWinPy");
  if (winPy) winPy.textContent = heroState.pinyin;
  if (macBox) macBox.innerHTML = "";
  if (winBox) winBox.innerHTML = "";

  heroState.cands.forEach((w, idx) => {{
    const txt = `${{idx + 1}}.${{w}}`;
    if (macBox) {{
      const m = document.createElement("span");
      m.className = "cand" + (idx === heroState.selected ? " hot" : "");
      m.textContent = txt;
      m.onclick = () => {{ heroState.selected = idx; renderHero(); }};
      macBox.appendChild(m);
    }}

    if (winBox) {{
      const wn = document.createElement("span");
      wn.className = "cand" + (idx === heroState.selected ? " hot" : "");
      wn.textContent = txt;
      wn.onclick = () => {{ heroState.selected = idx; renderHero(); }};
      winBox.appendChild(wn);
    }}
  }});

  requestAnimationFrame(fitHeroScale);
}}

function fitHeroScale() {{
  const outer = document.getElementById("heroScalerOuter");
  const scaler = document.getElementById("heroScaler");
  if (!outer || !scaler) return;
  // Measure unscaled layout width directly via offsetWidth — NEVER reset transform to scale(1) on keystrokes!
  const avail = Math.max(260, outer.clientWidth - 64);
  const baseW = Math.max(1, scaler.offsetWidth + 56);
  // Hold a rock-steady 1.15x scale during normal typing; only shrink smoothly if the bar genuinely exceeds stage width
  const targetScale = baseW * 1.15 <= avail ? 1.15 : Math.max(0.62, avail / baseW);
  scaler.style.transform = `scale(${{targetScale.toFixed(3)}})`;
}}
window.addEventListener("resize", fitHeroScale);

document.getElementById("heroInput").addEventListener("input", (e) => {{
  const v = e.target.value.trim();
  if (!v) {{
    heroState = {{ pinyin: "chun'feng", cands: ["春风", "春日", "春天", "纯粉", "春分"], selected: 0 }};
  }} else {{
    const short = v.slice(0, Math.max(1, Math.ceil(v.length / 2)));
    heroState = {{
      pinyin: guessPinyin(v),
      cands: [v, short, "春日", "开心", "好耶"].slice(0, 5),
      selected: 0
    }};
  }}
  renderHero();
}});

function switchPlatform(mode, btn) {{
  btn.parentElement.querySelectorAll(".mode-btn").forEach(b => b.classList.remove("active"));
  btn.classList.add("active");
  const hm = document.getElementById("heroMac");
  const hw = document.getElementById("heroWin");
  if (hm) hm.style.display = mode === "mac" ? "inline-flex" : "none";
  if (hw) hw.style.display = mode === "win" ? "inline-flex" : "none";
  requestAnimationFrame(fitHeroScale);
}}

function toggleHeroSurface(dark, btn) {{
  btn.parentElement.querySelectorAll(".mode-btn").forEach(b => b.classList.remove("active"));
  btn.classList.add("active");
  document.getElementById("heroCard").classList.toggle("stage-dark-surface", dark);
}}

function replayMotion() {{
  document.querySelectorAll(".mac-pet, .win-pet").forEach((img) => {{
    const src = img.getAttribute("src");
    if (!src) return;
    img.setAttribute("src", "");
    requestAnimationFrame(() => img.setAttribute("src", src));
  }});
}}

function copyHex(hx) {{
  navigator.clipboard.writeText(hx);
  const t = document.getElementById("toast");
  t.textContent = "已复制色号 " + hx;
  t.classList.add("show");
  setTimeout(() => t.classList.remove("show"), 1800);
}}

renderHero();
(function initFromQuery() {{
  const params = new URLSearchParams(window.location.search);
  const qText = params.get("text");
  if (qText) {{
    const inp = document.getElementById("heroInput");
    if (inp) {{
      inp.value = qText;
      inp.dispatchEvent(new Event("input"));
    }}
  }}
  const qPlat = params.get("platform");
  if (qPlat === "win") {{
    const winBtn = Array.from(document.querySelectorAll(".mode-btn")).find(b => b.textContent.includes("Windows"));
    if (winBtn) switchPlatform("win", winBtn);
  }}
}})();
</script>
</body>
</html>
"""
    out_html.parent.mkdir(parents=True, exist_ok=True)
    out_html.write_text(page, encoding="utf-8")
    if open_browser:
        try:
            webbrowser.open(out_html.resolve().as_uri())
        except Exception:
            pass
    return out_html


def main() -> None:
    import argparse

    parser = argparse.ArgumentParser(description="Rebuild preview.html from an existing bundle manifest.")
    parser.add_argument("bundle_dir", type=Path)
    parser.add_argument("--open", action="store_true")
    args = parser.parse_args()

    bundle_dir = args.bundle_dir.resolve()
    manifest = json.loads((bundle_dir / "_editable_source" / "build_manifest.json").read_text(encoding="utf-8"))
    out = generate_preview_html(manifest, bundle_dir / "实时打字预览台.html", open_browser=args.open)
    print(out)


if __name__ == "__main__":
    main()
