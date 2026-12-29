---
name: readme-cover
title: README 封面
description: "为 GitHub 仓库和个人主页制作双色版画风格的 README 封面 (README cover, banner, hero, social preview)，支持中英双版与批量成套制作。用户要封面、头图、横幅或想让仓库主页更好看时使用。也可给技术文章做 2:1 头图。不用于 logo、产品截图或正文插图。中文名：README 封面。"
license: "MIT (skill code and docs); bundled fonts under SIL OFL 1.1"
compatibility: "Python 3.10+ with pillow and playwright (Chromium). Needs an image generation tool; network access on first use of Chinese text."
metadata:
  version: "1.0.0"
  kit: awesome-blog
---

# README 封面（readme-cover）

每个项目一个实物隐喻，两种油墨，一张米白纸。插画由生图模型画，且不含任何文字；标题由脚本用真实字体排版。两步必须分开，这样文案不会拼错，换语言也不用重新生图。

本技能固定输出 2:1 横幅和一种画风。要飞书、公众号等其他画幅或其他风格，用 [Blog-Color-Skill](https://github.com/MavCui/Blog-Color-Skill)。

## 流程

1. **读懂项目。** 读 README 和核心代码，用一句话写出它最特别的机制。封面上的每个事实（数字、奖项、技术栈）都要能在仓库里找到依据。
2. **找隐喻。** 先读 [references/metaphors.md](references/metaphors.md)，再把那句话变成一个能画出来的物件。成套制作时，物件和配色都不能重复。
3. **写配置。** 复制 `assets/covers.example.json` 为工作目录里的 `covers.json`，每个项目填一项。字段见下表。
4. **取提示词。** 运行 `python3 scripts/cover.py prompts covers.json`。
5. **生图。** 每条提示词配上 `assets/style-reference.jpg` 作为第 1 张参考图，画幅 16:9，存为 `art/<id>.png`。用户没指定模型就用默认模型。超过 5 张时先做 2–3 张，看过效果再做其余的。没有生图工具时，把提示词和参考图交给用户，拿到图片后继续。
6. **检查底图。** 逐张看：左侧约 40% 是空白纸面、没有文字或伪文字、只有两种墨色、物件一眼能认出。不合格就改 `subject` 重做这一张，最多两次。
7. **排版。** 运行 `python3 scripts/cover.py render covers.json --art art --out out`。脚本会自动缩放标题并右移插画，避免图文相撞。需要 GitHub 分享预览图时加 `--social`，另外输出 1280×640 JPG。
8. **验收。** 所有行都是 `OK` 且退出码为 0，然后运行 `python3 scripts/cover.py sheet out sheet.jpg`（深色背景加 `--dark`），看总览，再看至少一张原图。成品水准以 `assets/example-cover.webp` 为准。
9. **放进 README。** 把 WebP 复制到仓库已有的图片目录，插到 README 最上方，替换旧的封面或横幅：

   ```html
   <p align="center">
     <img src="./assets/readme-cover.webp" alt="项目名：画面内容" width="100%">
   </p>
   ```

   每种语言的 README 用对应版本，没有对应版本就用英文版。保留产品截图和正文标题。提交或推送前，先确认用户同意。

## 配置字段

| 字段 | 写法 |
|---|---|
| `id` | 文件名，与 `art/<id>.png` 对应 |
| `ink` / `ink_name` | 主墨，深色，约占画面 85% |
| `accent` / `accent_name` | 辅墨，只用在一个有意义的局部 |
| `subject` | 英文，2–4 句：物件、姿态、哪个局部用辅墨 |
| `versions.<语言>.kicker` | 小字类目，英文不超过 33 个字符 |
| `versions.<语言>.title` | 数组，1–3 行，每行不超过 13 个字符 |
| `versions.<语言>.tagline` | 1–2 行，用 `\n` 换行，每行英文不超过 26 个字符、中文不超过 10 个字 |
| `versions.<语言>.footer` | 2–3 个短词，或一项可查证的荣誉，不超过 34 个字符 |
| `shift`（可选） | 手动指定插画右移像素，默认自动 |
| `fade`（可选） | 如 `[44, 56]`，插画左缘有生硬边界时，按百分比淡出 |

## 出现 CHECK 时

- `title touches the art` 或 `title is only …px`：先把标题拆成更短的行，仍不行再重做留白更多的底图。
- `tagline`、`kicker` 或 `footer touches the art`：缩短文案，或把 `shift` 设为 60–100。
- `text block is too tall`：标题减到两行，或副标题减到一行。

## 文案

标题只写项目名。副标题说出隐喻和项目的关系，例如水闸配 “The model listens. The rules decide.”。不写 “powerful”“next-generation”“赋能”“一站式” 这类空话。中文版重新写，不逐字翻译。

交付时说明插画由 AI 生成、文字由真实字体排版。
