---
name: sogou-skin-maker
description: 零代码用 AI 定制高颜值电脑端搜狗输入法皮肤（纯享 Mac .mssf + Windows .ssf 双端打包及交互式实时打字预览网页）。支持按用户意图自适应分流：没思路时基于开放式 4 维美学与万物微动效语法出 3 款风格跨度极大的视觉概念 Moodboard 看图选；需求明确时直接按要求锁定执行。支持 AI 直画任意异形/器物框体与任意 N 帧微动效（生物/器物/自然光影/UI 信号），自动九宫格防拉伸净化、深浅底抠图去白边与双端零警告打包。也支持已有 .mssf/.ssf 解包检查与真机校准。
---

# Sogou Skin Maker（AI 定制搜狗输入法皮肤工坊 · Mac & Windows 纯享版）

> **核心分工铁律（绝对红线，禁止任何变通）**：
> 1. **AI 生图（或用户自带美术素材）负责全部视觉审美**——角色、静物、异形器物框体、主题状态图标与多帧微动效；**严禁用任何代码（Python `Pillow`/`ImageDraw`、`matplotlib`、`Cairo`、`SVG`、`HTML/Canvas`）手绘图标、符号、角色、几何简笔画或框体美术！** 哪怕用户要“现代极简细线风”，也必须调用 AI 生图出专业平面设计稿，**绝对禁止写 `make_xxx.py` 用圆弧直线拼简笔画，也禁止故意跳过 `--trunk-art` 退回粗糙的内置双层圆角框！**
> 2. **Python 脚本只负责底层工程护栏**——任意纯色底抠图反混合、自定义框体九宫格拉伸带净化与中空保护、任意 N 帧锚点对齐与变速 APNG 组装、双平台 `.mssf` / `.ssf` 无损校验打包及交互式实时打字预览台。
> 3. **零工程黑话**：面向普通用户绝不抛出 `1x/2x`、`StretchCenter`、`CurOffset`、`UTF-16LE+BOM`、`plist` 等底层术语。

---

## 第一步：按用户明确度「三档意图自适应分流」

先读取 [references/design-grammar.md](references/design-grammar.md) 掌握 4 维美学语法、5 大空间骨骼与万物 4 通道微动效语法，然后按用户输入立刻分流：

### 分流 A · 意图开放 / 找灵感（用户只发了照片、宽泛词如“小猫/夏日/复古/坩埚魔药”，或主动让 AI 帮想）
1. **三向发散构思**（严禁“同一圆角框换三种颜色”，也严禁 3 个方向全都堆成厚重泥泞的 2010 页游贴图！）：
   - 方向 1（本味放大）：顺着用户原图/主题本身的原生材质与氛围做到当代高审美极致；
   - 方向 2（器物破格）：把输入框本体变成该主题宇宙里的实体器物或界面（如和纸胶带、复古票根、Win98 弹窗、P5R 杂志剪报、杯套、磁带窗）；
   - 方向 3（反差惊喜）：大胆切换一种意想不到的艺术媒介、轻量/极简或暗黑高反差视角，让 3 款在视觉体量与调性上真正拉开跨度。
2. **优先出 1 张「3 款概念视觉 Moodboard 对比图」**（用生图工具在一张干净画廊图内纵向并排画出 3 条**真实输入法细长比例 `~4:1` 且带清晰可读中文示例候选词**的候选栏概念——绝不画成肥厚页游横幅或一整幅没有输入法结构的场景原画！），配一句精简说明 + 问系统（`Mac / Windows / 双端都打包`），让用户**看图直选 1 / 2 / 3**。

### 分流 B · 需求已明确（用户说清了想要的画风、元素、配色/动效，或直接给了风格参考图）
- **绝不硬塞发散选择题！** 用户明确指定的画风、主体、配色、动静与布局 **100% 锁定照做**；
- 仅将 `design-grammar.md` 用作**后台缺项补全与品质护栏**（默默补齐选中态材质一致性、护眼阅读底对比度与防拉伸边界），直接进入第二步出图与打包。

### 分流 C · 修包 / 专家精调（Pro Mode）
- 当用户上传现成 `.mssf` / `.ssf` 要求排障、修复拉伸/错位或做 Gate A–D 逐像素真机校准时，直接按文末专家参考手册执行。

---

## 第二步：分件美术生成（支持任意框体、万物动效与无生图工具兜底）

### 情况 1 · 当前 Agent 具备内置生图/改图能力（如 Codex `image_gen`、Antigravity `image-generator`、豆包生图）
根据定好的构图骨骼（`--layout top-left | left-stage | frame-only`）按需生成以下干净分件：

1. **自定义框体底图（`trunk_art.png`，强制推荐！禁止跳过退回默认双层胶囊框）**：
   - **世界观反同质化铁律**：严禁把“奶油微凸胶囊框 + 右端宝石圆珠”当万能框复用给所有题材！先按主角气质锁定原生容器（例：猫 meme/抽象表情包 → 复古 Win98 直角弹窗带 `[×]` 键或漫画粗描边硬阴影贴纸；咖啡/潮玩 → 磨砂陶瓷或牛皮杯套；电影/音乐 → 车票/磁带窗；游戏/动漫 → P5R 剪报框/像素框；极简设计 → 高级特种纸卡片/金属标尺）。
   - 生成横向宽条（约 `3:1` 比例）的候选框实体美术，要求**中央留出干净均匀的阅读底、不画文字、不画投影**。
   - **隔离底色防抠穿红线**：
     - 普通彩框/深边框 → 孤立于纯白 `#FFFFFF` 底；
     - **纯白/象牙白极简细线框**（外框本身接近白色、边线极细）→ **严禁白底画白框！** 一律要求生成在 **纯中灰 `#808080` 或纯深岩灰 `#2B2E34` 实色底** 上，传 `--bg-mode auto`，脚本会自动按四角实色底精准抠出并 100% 保护纯白内底不中空！
     - 深色发光/霓虹素材 → 孤立于纯黑 `#000000` 底并传 `--bg-mode dark`。
   - **拉伸带红线**：顶边与底边正中拉伸区严禁放虚线缝线、串珠、锯齿或周期点阵（搜狗九宫格会横向拉变形）；所有铆钉、装饰、锯齿集中在左右固定端盖。
2. **可选主体 / 挂件静态或 N 帧微动效序列（`frame_0.png ... frame_N.png`）**：
   - 适用于**任意题材**（生物眨眼/拍爪、掉冰块溅水花、咖啡热气、黑胶缓转、玻璃雨滴、终端光标闪烁、RPG 小三角跳动等）；纯框体极简皮肤（`frame-only`）可直接省略！
   - **1× 肉眼可见原则**：绝不做 2–3px 的隐形小星芒/微弱反光；微动效必须是有明确轮廓变化或物理位移的小事件（如冰块空降入杯溅起水花、闭眼、热气升起、指针摆动）。
   - 若做动画：先生成锁定构图与底边锚点的 `frame_0.png`，其余各帧一律以 `frame_0.png` 为参考做**局部改图（Edit）**，保持 85–95% 静态区域完全不动，仅改动 1–2 处局部焦点。
3. **Windows 主题化状态栏图标条（`status_icons.png`，打 Windows 或双端时强烈推荐！）**：
   - 用 1 次生图画出 `1×3` 横向三格（`3:1` 比例，纯白/纯黑隔离底、格间留足空白）的主题小物件图标：`[左：中语言图标, 中：EN语言图标, 右：更多/设置图标]`，传给 `--status-icons` 自动切分并合成 Normal/Hover/Pressed 三态！
   - 例：咖啡主题 → **3D 冰块「中」/ 冰块「EN」+ 3D 烘焙咖啡豆**；Win98 主题 → **复古像素蓝电脑/徽章「中」「EN」+ Win98 经典黄文件夹**；宠物主题 → **猫爪/小鱼干图标**——彻底告别素颜白圆块和三个黑点！
4. **生成后必做读图自检**：确认背景干净无杂框、中央拉伸带无缝线/杂物、多帧锚点无明显跳动、动效在 1× 尺寸下肉眼清晰可见。

### 情况 2 · 当前 Agent 没有内置生图工具（如纯文本 IDE / 无生图权限环境）
- **严禁退化为 AI 写任何代码（Python `Pillow`/`ImageDraw`、`SVG`、`HTML/Canvas`、`matplotlib`）硬画丑陋几何简笔画或图标！**
- 若用户已提供现成清晰贴纸/插画/透明素材：直接进入第三步打包；
- 若需要新美术分件：直接输出 **1–2 段可直接复制的精调生图提示词**（明确隔离底色与比例），引导用户去即梦、豆包、GPT 或 Nano Banana 生成后把图片拖回对话框，拖回来立刻无缝进第三步打包。

---

## 第三步：通用切图打包、打开实时打字预览台并交付

静默确认 Python `Pillow` 可用（`python3 -c "import PIL" || python3 -m pip install --quiet pillow`），运行通用打包器：

```bash
python3 "<SKILL_DIR>/scripts/compose_skin_package.py" \
  --name "<皮肤名称>" \
  --style-title "<简短风格名，如：复古票根手账 / 暗夜咖啡终端>" \
  --design-note "<一句话设计说明>" \
  --layout <top-left|left-stage|frame-only> \
  --trunk-art "<trunk_art.png>" \
  --subject-frames "<frame_0.png>" "<frame_1.png>" ... \
  --status-icons "<status_icons_1x3.png>" \
  --delays "350,14,20,32,120" --plays 1 \
  --bg-mode <auto|light|dark|transparent> \
  --capsule-hex "#FFFDF8" --frame-hex "#DCE9B2" --border-hex "#829B50" \
  --pill-hex "#FFF0D4" --highlight-hex "#E3562B" --text-hex "#2F4127" \
  --platforms <all|mac|win> \
  -o "<输出目录>/专属皮肤-<皮肤名称>" \
  --open-preview
```

> **参数灵活组合说明**：
> - **纯框体无角色皮肤**：传 `--layout frame-only` 并省略 `--subject-frames`（自动归正 Mac 光标偏移，绝不偏位）；
> - **深色发光/霓虹素材**：传 `--bg-mode dark`，自动做黑底反混合去黑边；
> - **经典三帧眨眼冒心快捷别名**：也可直接传 `--mascot-open / --mascot-blink / --mascot-heart`（自动组装静默前摇 + 单次轻动节拍）；
> - **每次微调重打包**：务必递增 `--version`（如 `2.1`）并更新 `--name`，防止搜狗客户端缓存旧版。

### 交付前 5 项硬验收（自动化脚本已内置大部分，交付前逐项核对）
1. **双端实看零缺漏**：若打包了 `--platforms all`，必须在预览台同时核对 `macOS (.mssf)` 与 `Windows (.ssf)` 两端画面（单平台打包则预览台会自动隐藏未打包平台按钮，严禁出现空白黑框）；
2. **左右内槽对称 + 零接缝**：文字不撞左右曲面/铆钉、无多余空白带、中央九宫格拉伸带无竖直色差缝、右侧端盖圆饰保持正圆不纵向拉扁；
3. **打字纹丝不动**：在预览台连续输入长短词时，框体绝不随每次按键晃动或回弹；
4. **微动效克制且肉眼可见**：停顿 `2.4–3.5s` 后轻动 1 次即停（`--plays 1`），且 1× 实机尺寸下轮廓变化清晰可见（绝不用看不见的 2px 小闪点）；
5. **双包零警告**：`inspect_mssf.py` / `inspect_ssf.py` 校验 `warnings == []`，暗底卡片边缘无白边黑边。

**交付给用户时保持清爽 2 句话**：
1. 已在浏览器打开 **`实时打字预览台.html`**，可以直接输入长短句测试九宫格无损拉伸、切换浅/暗底壁纸与 `macOS / Windows` 双端效果，想微调任何细节直接聊；
2. 点击页面右上角（或输出文件夹）**双击 `.mssf`（Mac）/ `.ssf`（Windows）** 即可一秒安装生效！

---

## 内置脚本清单（`scripts/`）

- `compose_skin_package.py`：深浅底去背反混合、`--trunk-art` 异形框自动九宫格拉伸带净化、`top-left / left-stage / frame-only` 多布局、任意 N 帧万物 APNG 组装与 Mac/Win 双端打包总控。
- `build_preview_html.py`：自适应深浅主题与多布局的画廊风交互式 `实时打字预览台.html` 生成器。
- `apng_tool.py`：纯标准库全画布 APNG 组装与检查器（支持 `--delays` 任意逐帧节拍）。
- `pack_mssf.py` / `inspect_mssf.py`：macOS 双层嵌套 `.mssf` 确定性打包与零警告校验。
- `pack_ssf.py` / `inspect_ssf.py`：Windows 经典 `.ssf`（`UTF-16LE+BOM` + `ZIP_STORED`）确定性打包与校验。

---

## 专家修包与底线参考（`references/`）

- [references/design-grammar.md](references/design-grammar.md) — 开放式 4 维美学语法、5 大空间骨骼与万物 4 通道微动效语法
- [references/format-map.md](references/format-map.md) — macOS `.mssf` 结构与 `skin.plist` 完整字段说明
- [references/windows-classic-ssf.md](references/windows-classic-ssf.md) — Windows 经典 `.ssf` 结构与 `skin.ini` 规范
- [references/design-approval-playbook.md](references/design-approval-playbook.md) — Pro Mode Gate A–C 严谨设计板与动画审批清单
- [references/qa-playbook.md](references/qa-playbook.md) — 常见真机错位/白边/拉伸/缓存排障手册
- [references/official-gallery-study.md](references/official-gallery-study.md) — 输入法官方案例结构学习准则（严禁照搬第三方 IP）
