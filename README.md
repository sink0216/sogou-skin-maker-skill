<div align="center">

# Sogou Skin Maker

**5 分钟，零代码和 AI 聊出一套属于自己的电脑端搜狗输入法皮肤**

支持 **macOS (`.mssf`)** 与 **Windows (`.ssf`)** 双端双击安装 · 自带网页实时打字试手感

<p>
  <a href="https://github.com/sink0216/sogou-skin-maker-skill/actions/workflows/validate.yml"><img src="https://github.com/sink0216/sogou-skin-maker-skill/actions/workflows/validate.yml/badge.svg" alt="Validate skill" /></a>
  <img src="https://img.shields.io/badge/macOS-.mssf-22201D?style=flat" alt="macOS .mssf" />
  <img src="https://img.shields.io/badge/Windows-.ssf-22201D?style=flat" alt="Windows .ssf" />
  <a href="LICENSE"><img src="https://img.shields.io/badge/license-MIT-8C6E52?style=flat" alt="MIT License" /></a>
</p>

<p>
  <a href="#效果画廊">效果画廊</a> ·
  <a href="#30-秒装进你的-ai-助手">30 秒安装</a> ·
  <a href="#装好后直接这样说">怎么跟 AI 说</a> ·
  <a href="#常见问题">常见问题</a> ·
  <a href="#背后的小故事">初心故事</a>
</p>

<br />

<img src="docs/demo/iced-latte-macos.png" alt="冰拿铁·奶油白瓷微拟物 实时打字预览台" width="92%" />

<sub>👆 实测成品示例：奶油白瓷微凸框 × 3D 磨砂冰拿铁（平时打字纯静止，停顿想词时“扑通”掉进一颗冰块溅起水花）</sub>

</div>

<br />

## 三步做出你的专属皮肤

| ① 装进 AI 助手 | ② 像聊天一样提想法 | ③ 网页试打 · 双击安装 |
| :--- | :--- | :--- |
| 把本仓库链接发给你的 AI 助手，30 秒自动装好 Skill | 发一张宠物/爱物照片找灵感，或直接说出你想要的画风与细节 | 自动打开「实时打字预览台」试敲长短句，满意后双击 `.mssf` / `.ssf` 1 秒生效 |

---

## 为什么做出来的皮肤不土、不翻车？

- **没思路不尴尬，有想法不啰嗦**
  - 只丢一张照片或一个主题词？AI 会先出 **3 款风格跨度极大的视觉概念 Moodboard** 让你看图直选，告别“一个圆角框换三种颜色”。
  - 已经想好画风、配色和动静？100% 照你的要求直接出图打包，不硬塞选择题。
- **不限画风，也不限“小猫 + 圆角框”**
  - 奶油白瓷、复古票根、撕边和纸胶带、像素游戏框、暗夜极客终端、手绘水彩、极简线条……只要你能形容出来，AI 就能把候选栏本体直接做成那个世界里的器物。
- **平时打字安静不扰眼，微动效只做克制彩蛋**
  - 候选框本体永远纹丝不动，只有旁边的局部小元素（掉冰块溅水花、宠物眨眼、咖啡热气、指针轻摆、光标闪烁）在停顿想词时轻动一次就安静，也可以选择纯净静态版。
- **长短句不拉变形，浅底暗底都没白边**
  - 底层脚本自动保护左右端盖圆润比例、自动拉平中间拉伸带接缝、自动测量内槽边距对齐文字，并自动做好深浅桌面边缘去白边——你只管挑审美，脏活累活全交给 Skill。

---

## 效果画廊

一套 Skill 覆盖从 3D 拟物、手绘宠物、二次元角色到极简线条的完整跨度，Mac 与 Windows 双端同步适配：

<table>
  <tr>
    <td width="50%" align="center">
      <img src="docs/demo/iced-latte-windows.png" alt="冰拿铁·奶油白瓷微拟物 Windows .ssf 实测" /><br />
      <b>奶油白瓷 × 3D 冰拿铁（Windows <code>.ssf</code>）</b><br />
      <sub>微拟物材质 · 掉冰块微动效 · 拼音与候选双行自适应</sub>
    </td>
    <td width="50%" align="center">
      <img src="docs/demo/pet-corgi-macos.png" alt="奶油柯基 macOS .mssf" /><br />
      <b>奶油柯基 · 顶边扒框（macOS <code>.mssf</code>）</b><br />
      <sub>手绘温暖质感 · 宠物扒框构图 · 角落平衡小物</sub>
    </td>
  </tr>
  <tr>
    <td width="50%" align="center">
      <img src="docs/demo/lolita-chibi-windows.png" alt="莓果洛丽塔 Windows .ssf" /><br />
      <b>莓果洛丽塔 · 左侧剧场（Windows <code>.ssf</code>）</b><br />
      <sub>二次元角色独立锚定 · 配套桌面状态栏与三态按钮</sub>
    </td>
    <td width="50%" align="center">
      <img src="docs/demo/minimal-orbit-windows.png" alt="极简轨道线条 Windows .ssf" /><br />
      <b>轨道信号 · 极简线条（Windows <code>.ssf</code>）</b><br />
      <sub>无冗余角色 · 极简克制排版 · 深浅桌面高对比度</sub>
    </td>
  </tr>
</table>

---

## 30 秒装进你的 AI 助手

兼容 **Antigravity、Codex、Claude Code、豆包桌面端、WorkBuddy** 等支持 Agent Skills 的桌面 AI 工具。

### 方式一：发一句话给 AI 自动装（最推荐）

直接复制下面这句话发给你的 AI 助手：

```text
帮我安装一下这个做输入法皮肤的 Skill：https://github.com/sink0216/sogou-skin-maker-skill
```

### 方式二：终端一行命令安装

```bash
npx -y skills add sink0216/sogou-skin-maker-skill
```

<details>
<summary>方式三：手动克隆到本地 Skills 目录</summary>

```bash
git clone https://github.com/sink0216/sogou-skin-maker-skill.git
mkdir -p ~/.codex/skills
cp -R sogou-skin-maker-skill/skills/sogou-skin-maker ~/.codex/skills/
```

</details>

---

## 装好后直接这样说

装完后不用记任何命令，像跟设计师朋友聊天一样开口就行：

| 你的场景 | 可以直接这样说 |
| :--- | :--- |
| **有照片，想让 AI 给灵感** | `帮我用这张小猫照片设计一套 Mac 搜狗输入法皮肤，先出几个风格方向给我挑` |
| **有明确的审美偏好** | `帮我做一套奶油白瓷微拟物风皮肤，左边放一杯 3D 冰拿铁，停顿后掉一颗冰块溅起水花，Mac 和 Windows 都要` |
| **偏爱极简 / 器物风** | `想要一套复古电影票根风格的深墨绿皮肤，不要多余角色，静态耐看就行` |
| **修旧皮肤的拉伸或错位** | `帮我检查一下这个 .mssf / .ssf 文件，为什么打长句子的时候框体会拉变形` |

生成完成后，AI 会自动在浏览器打开 **`实时打字预览台.html`**：
- 在输入框里随便打字，实时测试短词、长句拉伸、点击切换选中态、切换浅色/深色壁纸与 Mac/Win 效果；
- 满意后直接点右上角下载（或在本地输出目录里）**双击 `.mssf`（Mac）或 `.ssf`（Windows）** 即可安装。

---

## 常见问题

<details>
<summary><b>支持手机端搜狗输入法吗？</b></summary>
<br />
目前专注<b>电脑端纯享体验（macOS <code>.mssf</code> + Windows <code>.ssf</code>）</b>，把桌面候选窗的审美、材质与微动效做到极致，不含手机皮肤。
</details>

<details>
<summary><b>我的 AI 助手没有内置生图功能怎么办？</b></summary>
<br />
Skill 不会用代码硬画粗糙的几何图形敷衍你。如果当前工具不支持直接生图，AI 会帮你写好可直接复制的精调生图提示词；你去即梦、豆包、GPT 或 Nano Banana 生成图片后拖回对话框，AI 就会无缝接手完成抠图、防拉伸净化与双端打包。
</details>

<details>
<summary><b>微调之后重新双击安装，搜狗还是显示旧版怎么办？</b></summary>
<br />
搜狗客户端会按皮肤名和版本号缓存旧资源。直接告诉 AI「帮我改一下细节并递增版本号重打包」，它会生成新版本安装包，双击即可干净覆盖生效。
</details>

---

## 背后的小故事

做这个 Skill 最初的念头其实很简单：在为我家去世的小猫做完一个桌面陪伴小工具之后，我突然很想试一试——能不能用 AI 做出一套**每天打字时都能看到它**的输入法皮肤？

<div align="center">
  <img src="docs/demo/cat-typing-v4.19.png" alt="最初为小猫制作的搜狗输入法皮肤" width="68%" />
  <br />
  <sub>第一版起点：每天在候选栏上方陪我打字的小猫</sub>
</div>

<br />

后来一路把踩过的九宫格拉伸变形、白边锯齿、Windows 编码、微动效晃眼这些坑全都填平，做成了今天这套**任何人 5 分钟都能上手、画风不设上限**的开源 Skill。希望它也能帮你把喜欢的小猫、咖啡、唱片或任何心头好，悄悄放进每天敲字的角落里。

---

<details>
<summary><b>🛠️ 开发者与工程细节（目录结构 · 自动化测试）</b></summary>

```text
skills/sogou-skin-maker/
├── SKILL.md                           # 意图自适应工作流与交付前 5 项硬验收清单
├── agents/openai.yaml                 # Agent 元数据声明
├── references/
│   ├── design-grammar.md              # 开放式 4 维美学、5 大空间骨骼与万物 4 通道微动效语法
│   ├── format-map.md                  # macOS .mssf / skin.plist 格式参考
│   ├── windows-classic-ssf.md         # Windows 经典 .ssf / skin.ini 格式参考
│   ├── design-approval-playbook.md    # Pro Mode 专家设计审批清单
│   ├── qa-playbook.md                 # 真机排障与缓存校准手册
│   └── official-gallery-study.md      # 官方案例结构学习准则
└── scripts/
    ├── compose_skin_package.py        # 浅/深底自适应抠图、异形框端盖保比例与拉伸带净化、自动槽位测距、多帧防裁顶对齐
    ├── build_preview_html.py          # 零抖动交互式「实时打字预览台」生成器
    ├── apng_tool.py                   # 纯标准库任意逐帧变速 APNG 组装与检查器
    ├── pack_mssf.py / inspect_mssf.py # macOS 双层嵌套 .mssf 确定性打包与零警告校验
    └── pack_ssf.py / inspect_ssf.py   # Windows UTF-16LE+BOM / ZIP_STORED .ssf 打包与校验
```

运行全量单元测试（需 Python 3.10+ 与 `Pillow`）：

```bash
python3 -m unittest discover -s tests -v
```

</details>

---

<div align="center">
  <sub>MIT License · 详见 <a href="LICENSE">LICENSE</a> 与 <a href="NOTICE.md">NOTICE.md</a> · 搜狗输入法及相关商标归相应权利人所有，本项目与搜狗官方无关联</sub>
</div>
