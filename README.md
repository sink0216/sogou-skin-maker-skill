# Sogou Skin Maker Skill · AI 定制搜狗输入法皮肤工坊（Mac & Windows）

[![Validate skill](https://github.com/sink0216/sogou-skin-maker-skill/actions/workflows/validate.yml/badge.svg)](https://github.com/sink0216/sogou-skin-maker-skill/actions/workflows/validate.yml)
[![License: MIT](https://img.shields.io/badge/license-MIT-blue.svg)](LICENSE)

> **零代码定制高颜值电脑端搜狗输入法皮肤——不限画风、不限圆角框、不限生物动效，一键生成 Mac `.mssf` & Windows `.ssf` 双端安装包与交互式「实时打字预览台」**

制作这个 Skill 的初衷，是在为我家去世的宠物猫制作桌面陪伴小工具后，突然想试一试：能不能用 AI 做出一款每天打字都能看到它的输入法皮肤？

如今升级为**开放式高上限版本**：不再把审美锁死在几套固定模板里，而是把「4 维美学语法 × 5 大输入法空间骨骼 × 万物 4 通道微动效语法」教给 AI，再由底层 Python 引擎负责深浅底抠图反混合、任意异形框体自动九宫格拉伸带净化、逐帧变速 APNG 组装与双端零警告打包。

![猫咪陪你打字 v4.19 候选窗与动画状态](docs/demo/cat-typing-v4.19.png)

---

## ✨ 核心亮点

- **三档意图自适应（不啰嗦、不设限）**：
  - **没思路 / 只丢照片**：AI 从实体媒介、器物形态、材质与动效维度三向发散，先出 **3 款风格跨度极大的概念视觉 Moodboard** 让你看图选；
  - **想法很明确**：100% 锁定听你的要求，默默做好可读性与防拉伸护栏，直接出图打包；
  - **已有 `.mssf` / `.ssf` 要修包**：秒切专家修包与真机校准模式。
- **彻底打破“只有圆角胶囊框”**：打包引擎支持 `--trunk-art`，AI 可直接画出撕边和纸胶带、复古票根、RPG 像素对话框、咖啡杯套、暗夜终端等任意异形/质感框体，脚本自动保留两端细节并净化中央拉伸带，长句打字零变形。
- **万物皆可动（不止宠物眨眼）**：支持任意 N 帧序列与自定义非均匀节拍（`--subject-frames` + `--delays`），覆盖角色眨眼拍爪、咖啡热气、黑胶卷轴、雨滴花瓣、终端闪烁光标等全部微动效场景，也支持纯净静态与无角色极简布局（`frame-only`）。
- **画廊风交互式「实时打字预览台」**：生成后自动打开本地网页，实时敲字测试短词、非首项高亮、长句拉伸与浅/暗桌面边缘，右上角一键下载 `.mssf` / `.ssf` 双击即装。

---

## 🎨 设计示例

### 奶油柯基 · 顶边扒框候选栏（macOS `.mssf`）
![奶油柯基 macOS 搜狗皮肤设计板](docs/demo/pet-corgi-macos.png)

### 莓果洛丽塔 · 左侧剧场构图（Windows `.ssf`）
![莓果洛丽塔 Windows 搜狗皮肤设计板](docs/demo/lolita-chibi-windows.png)

### 极简轨道 · 纯框体排版信号（Windows `.ssf`）
![极简轨道 Windows 搜狗皮肤设计板](docs/demo/minimal-orbit-windows.png)

---

## 🚀 30 秒安装方法（兼容主流 AI 助手）

### 方法 A：直接发一句话给你的 AI 助手（小白推荐）
在 **Codex / WorkBuddy / 豆包桌面端 / Claude Code / Antigravity** 中直接发送：

```text
帮我安装一下这个做输入法皮肤的 Skill：https://github.com/sink0216/sogou-skin-maker-skill
```

### 方法 B：使用通用 Skills CLI 一键安装
```bash
npx -y skills add sink0216/sogou-skin-maker-skill
```

### 方法 C：手动复制到本地目录
```bash
git clone https://github.com/sink0216/sogou-skin-maker-skill.git
mkdir -p ~/.codex/skills
cp -R sogou-skin-maker-skill/skills/sogou-skin-maker ~/.codex/skills/
```

---

## 💬 装好后怎么说？

- **找灵感（发照片或关键词）**：`帮我用这张猫咪照片设计一套搜狗输入法皮肤` / `想要一套下雨天咖啡馆氛围的皮肤`
- **明确需求直出**：`用这张图做复古电影票根风格的 Mac 皮肤，不要多余贴纸，深墨绿配暖纸色`
- **修复已有皮肤**：`帮我检查这个 .mssf 文件为什么长句会拉伸变形`

---

## 🛠️ 仓库结构与测试

```text
skills/sogou-skin-maker/
├── SKILL.md
├── agents/openai.yaml
├── references/
│   ├── design-grammar.md              # 4维美学语法、5大空间骨骼与万物4通道微动效语法
│   ├── design-approval-playbook.md
│   ├── format-map.md
│   ├── official-gallery-study.md
│   ├── qa-playbook.md
│   └── windows-classic-ssf.md
└── scripts/
    ├── compose_skin_package.py        # 通用切图去白边、异形框拉伸带净化、多布局与双端打包
    ├── build_preview_html.py          # 自适应深浅主题与布局的实时打字预览台
    ├── apng_tool.py                   # 支持任意逐帧变速节拍的标准库 APNG 工具
    ├── pack_mssf.py / inspect_mssf.py # macOS 双层 .mssf 确定性打包与校验
    └── pack_ssf.py / inspect_ssf.py   # Windows UTF-16LE+BOM .ssf 确定性打包与校验
```

运行自动化测试：

```bash
python3 -m unittest discover -s tests -v
```

---

## License

代码与文档采用 [MIT License](LICENSE)。搜狗输入法及相关商标属于相应权利人；本项目与搜狗官方无关联。参见 [NOTICE.md](NOTICE.md)。
