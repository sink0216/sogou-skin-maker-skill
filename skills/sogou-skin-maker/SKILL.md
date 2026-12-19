---
name: sogou-skin-maker
description: 零代码用 AI 定制高颜值电脑端搜狗输入法皮肤（纯享 Mac .mssf + Windows .ssf 双端打包及交互式实时打字预览网页）。支持按用户意图自适应分流：没思路时基于开放式 4 维美学与万物微动效语法出 3 款风格跨度极大的视觉概念 Moodboard 看图选；需求明确时直接按要求锁定执行。支持 AI 直画任意异形/器物框体、主题化状态栏图标与任意 N 帧微动效，自动九宫格防拉伸净化、深浅底抠图去白边与双端零警告打包。也支持已有 .mssf/.ssf 解包检查与真机校准。
---

# Sogou Skin Maker（AI 定制搜狗输入法皮肤工坊 · Mac & Windows 纯享版）

> **4 条绝对铁律（省 Token + 保高颜值）**：
> 1. **黑盒调用脚本，严禁通读 `scripts/*.py` 源码！** 打包直接按文末 CLI 命令运行（查参数只跑 `--help`），不要把上千行打包脚本读进上下文白烧 Token。
> 2. **美术全靠 AI 生图（或用户原图），严禁任何代码画图！** 严禁写 Python `Pillow/ImageDraw`、`matplotlib`、`SVG`、`HTML/Canvas` 手绘图标、简笔画、符号或框体；哪怕要“现代极简细线风”也必须调 AI 生图，严禁跳过 `--trunk-art` 退回粗糙默认胶囊框。
> 3. **这是输入法，不是游戏 HUD 或插画海报**：高频轻量浮层、去背景、中央保留平直干净高对比阅读带、天生适配 2 字到 12 字横向九宫格伸缩；严禁把“奶油微凸胶囊 + 右端宝石珠”当万能框套所有题材，框体材质/边角/右端符号必须与主体同次元。
> 4. **零工程黑话**：面向普通用户绝不抛出 `1x/2x`、`StretchCenter`、`CurOffset`、`UTF-16LE+BOM`、`plist` 等术语。

---

## 第一步：三档意图自适应分流（拿不准时默认走分流 A，绝不闷头猜错白烧生图积分！）

- **分流 A · 方向未锁死（默认入口！包括：只发了照片、只说了主题或泛形容词如“魔法学院 / 有设计感 / 复古 / 高级 / 极简”，尚未明确敲定「具体艺术媒介 + 主色调 + 核心元素/动静」）**：
  先读 [references/design-grammar.md](references/design-grammar.md)，守住输入法 3 前提后，沿「本味放大 / 器物破格 / 反差惊喜」**横跨 3 种截然不同的画风媒介与配色方向**，出 **1 张 3 行纵向并排的视觉概念 Moodboard**（每行必须是真实细长 `~4:1` 候选栏形态 + 清晰示例中文词与首词高亮态，严禁画成肥厚页游横幅），配极简说明并**停下来等用户确认**：选 `1 / 2 / 3` + 动静偏好（静态/微动效）+ 系统（`Mac / Win / 双端`）。**严禁未经用户拍板方向就直接闷头出成品打包！**
- **分流 B · 需求已完全明确**（用户已同时说清具体画风/参考图 + 核心元素 + 主色调，或主动说“直接帮我做不用问”）：
  **无需读 `design-grammar.md`，不塞发散选择题！** 100% 锁定用户要求，直接进第二步（仅若未提系统，顺手默认双端或补问一句）。
- **分流 C · 修包 / 专家精调（Pro Mode）**：
  用户上传 `.mssf` / `.ssf` 排障或校准时，按文末 `references/` 专家手册处理。

---

## 第二步：按需分件生图（控制张数省积分，无生图工具则给提示词）

### 有内置生图工具（Codex / Antigravity / 豆包 / WorkBuddy 等）
*按需出图不浪费积分：纯静态单端只需 **1–2 张**；仅在需要微动效或 Windows 主题图标时再追加。*

1. **自定义框体底图（`trunk_art.png`，必画，~`3:1` 宽条，无文字无外阴影）**：
   - **隔离底色防抠穿**：普通彩框/深边 → 纯白 `#FFFFFF` 底；**纯白/象牙白极简细线框 → 严禁白底画白框，一律画在纯中灰 `#808080` 或深岩灰 `#2B2E34` 实色底上**（`--bg-mode auto` 精准抠出且不中空）；深色霓虹发光 → 纯黑 `#000000` 底配 `--bg-mode dark`。
   - **拉伸带禁区**：中央 55% 横向顶底边与阅读底保持平直连续均匀，**严禁放虚线缝线、串珠、锯齿或周期点阵**；繁复装饰/铆钉/贴纸集中在左右固定端盖。
2. **可选主体 / 挂件与微动效（`frame_0.png ...`，纯框体 `frame-only` 省略）**：
   - 平时快打纯静止，停顿 `2.4–3.5s` 轻动 1 次即停（`--plays 1`），**动元素不动大框**；
   - **1× 肉眼清晰可见**：拒绝 2–3px 隐形小闪点，必须是有明显轮廓变化或物理位移的小事件（掉冰块溅水花、飙瀑布泪、甩出预告信、眨眼挥爪、热气升起等）；
   - 多帧动画先锁 `frame_0.png`（顶边留 ~25% 余量），后续帧全部以 `frame_0` 为参考做**局部改图（Edit）**，保持 85–95% 静态区和底部锚点纹丝不动。
3. **Windows 主题化状态栏图标（`status_icons.png`，打 Win 或双端时 1 张搞定）**：
   - 画 `1×3` 横向三格（`16:9` 宽画布、三等分留足白边、无格线）：`[左：中, 中：EN, 右：更多/设置]`，做成与主框同次元的主题小物件（如冰块「中/EN」+ 咖啡豆、Win98 蓝像素「中/EN」+ 黄文件夹、复古邮票「中/EN」+ 火漆印章），传 `--status-icons` 自动切分并合成三态；有主体时状态栏默认纯透明主体贴纸无多余外框。

### 无内置生图工具
- **严禁代码画简笔画凑数**；用户有现成图直接打包，否则输出 1–2 段可直接复制的精调生图提示词（写清隔离底色与比例），让用户用即梦/豆包/GPT/Nano Banana 生成后拖回无缝打包。

---

## 第三步：一键黑盒打包、验收并交付

确认 Pillow 可用（`python3 -c "import PIL" || python3 -m pip install --quiet pillow`），直接调用打包器：

```bash
python3 "<SKILL_DIR>/scripts/compose_skin_package.py" \
  --name "<皮肤名称>" --style-title "<简短风格名>" --design-note "<一句话说明>" \
  --layout <top-left|left-stage|frame-only> \
  --trunk-art "<trunk_art.png>" \
  --subject-frames "<frame_0.png>" "<frame_1.png>" ... \
  --status-icons "<status_icons_1x3.png>" \
  --delays "240,16,32,18,100" --plays 1 \
  --bg-mode <auto|light|dark|transparent> \
  --capsule-hex "#FFFDF8" --frame-hex "#EDE7DC" --border-hex "#B8A690" \
  --pill-hex "#F3DFC8" --highlight-hex "#9A4E1C" --text-hex "#2A241E" \
  --platforms <all|mac|win> --version "2.0" \
  -o "<输出目录>/专属皮肤-<皮肤名称>" --open-preview
```

> 快捷提示：纯框体省略 `--subject-frames`；微调重打务必递增 `--version` 防客户端缓存。

**交付前 5 项硬验收**：① 已打包平台（Mac/Win）全部实看无黑框/空槽；② 文字居中对称不压端盖装饰、无竖直拉伸缝、圆饰不拉扁；③ 连续打字框体纹丝不动；④ 微动效 1× 清晰可见且停顿轻动 1 次；⑤ 双包校验 `warnings == []`、暗底无白边。

**清爽交付 2 句话**：告知已在浏览器打开 `实时打字预览台.html` 可试敲长短句/切浅暗底与双端，满意后双击 `.mssf`（Mac）/ `.ssf`（Windows）即可一秒安装。

---

## 专家修包参考（仅分流 C 按需查阅）
- `references/design-grammar.md`（开放美学与万物动效语法，分流 A 用）
- `references/format-map.md` / `references/windows-classic-ssf.md`（Mac `.mssf` / Win `.ssf` 协议）
- `references/design-approval-playbook.md` / `references/qa-playbook.md` / `references/official-gallery-study.md`
