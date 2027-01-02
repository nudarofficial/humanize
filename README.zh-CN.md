<div align="center">

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="assets/hero-zh-dark.svg">
  <img src="assets/hero-zh-light.svg" width="100%" alt="Humanize 把“它在高等教育发展进程中扮演着举足轻重的角色。”改写成“它在高等教育的发展中举足轻重。”">
</picture>

[English](README.md) · [Español](README.es.md) · **简体中文**

[![tests](https://github.com/nudarofficial/humanize/actions/workflows/tests.yml/badge.svg)](https://github.com/nudarofficial/humanize/actions/workflows/tests.yml)
[![最新版本](https://img.shields.io/github/v/release/nudarofficial/humanize?color=3fae6b)](https://github.com/nudarofficial/humanize/releases/latest)
[![Agent Skills](https://img.shields.io/badge/Agent%20Skills-open%20standard-1d1f24)](https://agentskills.io/specification)
[![License: MIT + CC BY-SA 4.0](https://img.shields.io/badge/license-MIT%20%2B%20CC%20BY--SA%204.0-lightgrey)](LICENSE)

</div>

# Humanize：给编程智能体用的开源 AI 文本人性化工具

[安装](#安装) · [改写前后](#改写前后) · [支持的语言](#支持的语言) · [兼容的智能体](#兼容的智能体) · [怎么用](#怎么用) · [局限](#局限) · [常见问题](#常见问题)

Humanize 是一个免费、开源的 AI 文本人性化工具，以开放的 [Agent Skill](https://agentskills.io/specification) 形式提供：它把 AI 写出来的文字（读起来像 ChatGPT 的那种）改得像人写的，所有事实、数字和名称一个不改。规则来自维基百科的 [Signs of AI writing](https://en.wikipedia.org/wiki/Wikipedia:Signs_of_AI_writing) 指南（2026 年 12 月 6 日完整阅读），以及关于英语、西班牙语和中文 AI 写作的已发表研究。同一个文件夹按设计可以在 Claude Code、Claude 应用、OpenAI Codex、GitHub Copilot、Gemini CLI、OpenCode、Grok Build 以及其他能读取 `SKILL.md` 的智能体里使用。目前只有 Claude Code 用真实模型运行过；其他智能体只检查了安装和加载（见 [docs/COMPATIBILITY.md](docs/COMPATIBILITY.md)，英文）。

宣传腔很重的文字可能会保留：除非你允许弱化，本技能会保留每一处说法。

## 安装

```bash
npx skills add nudarofficial/humanize
```

这一条命令会为你电脑上找到的智能体安装它。各个智能体的命令见[兼容的智能体](#兼容的智能体)。

装好后，直接用自己的话告诉智能体，比如 `把这篇领英帖子改得自然一点，保留所有数字。` Humanize 适合用 AI 起草、再以自己名义发布内容的人：帖子、邮件、文档和配图文字。它改进的是写作本身，不承诺任何 AI 检测结果（见[局限](#局限)）。

## 一览

| 模式 | 你提供 | 你得到 |
| --- | --- | --- |
| 改写 | 一段“AI味”很重的草稿 | 同样的内容，换成平实的说法，事实和格式不变 |
| 撰写 | 事实和体裁（“一条配文”“一封邮件”） | 一段没有常见 AI 套路的新文字 |
| 检查 | 任何文本 | 逐条引出可疑的句子，说明属于哪种模式，并标出信号强、中、弱 |

它的不同之处：

- 以英语为主，西班牙语和简体中文为次要语言。三种语言各有自己的模式清单和标点规则，而不是把英语规则翻译过来。
- 先看语境。清单里的单个词从来不算证据；检查脚本会把“需要改的”和“需要结合语境判断的”分开。
- 事实不能动。测试会检查每个示例改写后事实和数字都还在，也没有凭空多出数字。
- 一个不依赖任何第三方库、也不联网的 Python 检查脚本，智能体会先用它检查自己的草稿。

## 改写前后

<details open>
<summary>中文</summary>

> 上海交通大学成立于1896年，具有里程碑意义的是，它在中国现代高等教育发展进程中扮演着举足轻重的角色，彰显了百年名校的深厚底蕴。

> 上海交通大学成立于1896年，具有里程碑意义的是，它在中国现代高等教育发展进程中举足轻重，彰显了百年名校的深厚底蕴。

</details>

<details>
<summary>英语</summary>

> The Burj Khalifa, standing at 828 metres, serves as a testament to Dubai's ambitious vision, symbolizing its rapid transformation. Completed in 2010, it plays a pivotal role in the city's tourism landscape, attracting millions of visitors annually.

> The Burj Khalifa is 828 metres tall and is a testament to Dubai's ambitious vision. It symbolizes Dubai's rapid transformation. Completed in 2010, the Burj Khalifa is pivotal to the city's tourism, and it draws millions of visitors each year.

</details>

<details>
<summary>西班牙语</summary>

> La Universidad de Sharjah, fundada en 1997, se erige como un verdadero testimonio de la visión educativa del emirato, desempeñando un papel crucial en el panorama académico de la región.

> La Universidad de Sharjah, fundada en 1997, es un verdadero testimonio de la visión educativa del emirato. El papel de la universidad en el panorama académico de la región es crucial.

</details>

这些例子都来自测试用例 [`tests/cases.json`](tests/cases.json) 和[示例文件](skills/humanize/examples/examples.md)。

## 支持的语言

| 语言 | 定位 | 能识别什么 | 尊重哪些标点习惯 | 模式清单 |
| --- | --- | --- | --- | --- |
| 英语 | 主要 | 维基百科的完整清单：夸大意义、含糊归因、成堆出现的 AI 词汇、“不是……而是”式对比、聊天机器人残留、泄露的引用代码、格式习惯 | 按本项目风格不用英文长破折号，同时保留多样的标点 | [patterns.md](skills/humanize/references/patterns.md) |
| 西班牙语 | 次要 | "juega un papel fundamental"、"cabe destacar"、"en conclusión"、时髦的英语外来词、成串的连接词；兼顾西班牙和拉丁美洲 | 对话中的长破折号、¿ ¡ 和 «» 引号保持不变 | [patterns-es.md](skills/humanize/references/patterns-es.md) |
| 简体中文 | 次要 | “AI味”：“发挥着至关重要的作用”“值得注意的是”、首先……其次……最后的模板、“赋能”一类的流行词、连串的对偶、伪科学比喻 | 全角标点和中文破折号——中文破折号不算 AI 信号 | [patterns-zh.md](skills/humanize/references/patterns-zh.md) |

英语是主要语言：新的模式和功能先在英语中推出。西班牙语和中文会继续维护，但进度可能滞后，而且这两份清单还没有经过母语者审阅（[语言政策](CONTRIBUTING.md#languages)，英文）。

中文支持是 1.4.0 版加入的。其他语言只适用通用规则：保留事实，删掉夸大的意义和含糊的归因，去掉聊天机器人残留和装饰性格式。

## 兼容的智能体

| 智能体 | 安装 | 状态 |
| --- | --- | --- |
| Claude Code | `/plugin marketplace add nudarofficial/humanize`<br>`/plugin install humanize@humanize` | <img src="assets/dot-tested.svg" width="10" height="10" alt=""> 已测试安装 |
| Claude 应用 | 上传 [humanize.zip](https://github.com/nudarofficial/humanize/releases/latest/download/humanize.zip)，步骤见下方 | <img src="assets/dot-docs.svg" width="10" height="10" alt=""> 仅查阅文档 |
| OpenAI Codex | `npx skills add nudarofficial/humanize -a codex` | <img src="assets/dot-tested.svg" width="10" height="10" alt=""> 已测试安装 |
| GitHub Copilot | `npx skills add nudarofficial/humanize -a github-copilot`<br>或 `gh skill install nudarofficial/humanize humanize`（预览） | <img src="assets/dot-tested.svg" width="10" height="10" alt=""> 已测试安装 |
| Gemini CLI | `gemini skills install https://github.com/nudarofficial/humanize --path skills/humanize` | <img src="assets/dot-tested.svg" width="10" height="10" alt=""> 已测试安装 |
| OpenCode | `npx skills add nudarofficial/humanize -a opencode` | <img src="assets/dot-tested.svg" width="10" height="10" alt=""> 已测试安装 |
| Grok Build（原 Cursor） | `npx skills add nudarofficial/humanize -a cursor` | <img src="assets/dot-docs.svg" width="10" height="10" alt=""> 仅查阅文档 |
| 其他支持 Agent Skills 的客户端 | 把 `skills/humanize` 复制到该智能体的 skills 文件夹 | <img src="assets/dot-docs.svg" width="10" height="10" alt=""> 仅查阅文档 |

已测试安装：2026 年 12 月 6 日用该智能体自己的命令行工具安装或列出了这个技能。这只说明它能加载，不代表模型已经实际用它完成任务。真实的改写和审阅任务目前只在 Claude Code 里跑过，结果见 [docs/COMPATIBILITY.md](docs/COMPATIBILITY.md)。仅查阅文档：只对照了官方文档。版本、命令和来源见 [docs/COMPATIBILITY.md](docs/COMPATIBILITY.md)（英文）。

<details>
<summary>Claude 应用（claude.ai、桌面版、手机版）</summary>

1. 从最新版本下载 [humanize.zip](https://github.com/nudarofficial/humanize/releases/latest/download/humanize.zip)。
2. 在 Claude 中打开“自定义 > 技能”，选择创建技能，再选择上传技能，然后选中这个 ZIP。
3. 打开这个技能。技能需要开启代码执行；在 Team 和 Enterprise 方案里，可能要管理员先允许使用技能。

</details>

<details>
<summary>手动安装（任何智能体）</summary>

```bash
git clone https://github.com/nudarofficial/humanize.git
mkdir -p ~/.agents/skills
cp -r humanize/skills/humanize ~/.agents/skills/humanize
```

请复制整个文件夹，而不只是 `SKILL.md`：模式清单和检查脚本都在它旁边。

| 智能体 | 个人技能（所有项目） | 单个项目 |
| --- | --- | --- |
| Claude Code | `~/.claude/skills` | `.claude/skills` |
| OpenAI Codex | `~/.agents/skills` | `.agents/skills` |
| GitHub Copilot | `~/.copilot/skills`, `~/.agents/skills` | `.github/skills`, `.agents/skills`, `.claude/skills` |
| Gemini CLI | `~/.gemini/skills`, `~/.agents/skills` | `.gemini/skills`, `.agents/skills` |
| OpenCode | `~/.config/opencode/skills`, `~/.agents/skills` | `.opencode/skills`, `.agents/skills` |
| Grok Build | `~/.agents/skills`, `~/.cursor/skills` | `.agents/skills`, `.cursor/skills` |

</details>

## 怎么用

用你自己的话提要求，用文本本身的语言就行：

```text
把这段话改得自然一点，保留所有数字和名称。
```

```text
这封求职信读起来像 AI 写的吗？把可疑的句子指出来，不用改写。
```

想让它贴近你自己的文风，就贴两三段你亲手写的文字。你的样本优先于默认文风。

### 直接点名调用

要不要用某个技能，是智能体根据技能描述自己决定的，所以 Humanize 不一定每次都会自动启用。在我们的 [Claude Code 测试](https://github.com/nudarofficial/humanize/blob/main/docs/functional-results/README.md)里，Claude Code 有时没有加载它就直接作答。点名调用是请智能体在这次请求中加载 Humanize，但不能保证每个智能体都会照做。在 12 月 7 日的 Claude Code 测试里，明确要求调用 Skill 工具的提示在两个测试用例中都成功加载了该技能（名称为 `humanize:humanize`）；直接输入斜杠命令没有测试过。表中的命令来自各智能体的文档，这里没有实测。各个智能体的写法不同：

| 智能体 | 调用方式 |
| --- | --- |
| Claude Code | `/humanize`；如果是以插件方式安装，用 `/humanize:humanize` |
| GitHub Copilot | 在请求里写 `/humanize` |
| OpenAI Codex | 在请求里写 `$humanize`，或在 `/skills` 里选择 |
| OpenCode | 在请求里写 `@humanize` |
| Gemini CLI | 没有文档说明的点名方式。它会根据请求自己选择技能，并在加载前请你确认。 |

改写（Claude Code 或 Copilot；在 Codex 里以 `$humanize` 开头，在 OpenCode 里以 `@humanize` 开头）：

```text
/humanize 把这段文字改得像人写的，保留所有事实和数字。

[在这里粘贴文本]
```

审阅：

```text
/humanize 这段文字读起来像 AI 写的吗？逐句引用可疑的地方，说明属于哪种模式，信号是强、中还是弱。不要改写。

[在这里粘贴文本]
```

## 它怎么判断

维基百科的编辑们反复强调，这份清单是“描述性的，不是规定性的”：每种模式人都会偶尔写到，人和检测工具也都会看错。所以 Humanize 是在掂量信号的轻重，而不是禁用词语。

- 强信号：AI 助手的残留语句（“以下是你的草稿：”“作为一个 AI 语言模型”）、泄露的引用代码、没填的占位符、明显伪造的来源。
- 中等信号：写给读者的结束语（“希望对您有所帮助”）、成堆的 AI 词汇（三个或更多不同的词）、夸大意义、含糊归因、套路化的钩子和结尾。几种不同的信号同时出现，比任何单独一个更有说服力。只出现一两个 AI 词汇是弱信号。
- 不可靠、不会报告的信号：语法完美、正式文体、单个连接词。中文破折号是正常标点，不算信号。公文本来就该正式，问题在于空话和套话。

检查脚本把结果分成“需要改”和“结合语境判断”两类，所以一段普通的“以下是需要带的材料”不会被当成 AI 文本。

```bash
python3 skills/humanize/scripts/check_patterns.py draft.txt
```

检查改写稿时可以加上 `--original before.txt`：作者原文就有的格式和观点措辞只标为“结合语境判断”，草稿中缺失的链接、数字或程度词也会列出。改写稿也可能保留被标记的说法，因为它承载着作者的观点；问它为什么保留，技能会说明。检查新写的文本时可以加上 `--brief brief.txt`，列出写作要求里没有的数字和链接。繁体中文或没有专门词表的语言可加上 `--neutral`，只报告聊天机器人标记、占位符、列表开头的加粗标签、数字和链接问题。

退出码：0 表示没有问题，1 表示有提示，2 表示文件无法读取，因此也能用在脚本和 CI 里。加上 `--fix-only` 后，只有出现“需要改”的问题才返回 1，只有“结合语境判断”的提示不会让构建失败：

```bash
python3 skills/humanize/scripts/check_patterns.py --fix-only draft.txt
```

`draft.txt` 指你保存的任意文本文件，请放在技能文件夹之外。也可以通过标准输入传入文本：`cat draft.txt | python3 skills/humanize/scripts/check_patterns.py`。只需要 Python 3（Windows 上用 `py` 或 `python`）。智能体使用 Humanize 时，只有能运行代码且装有 Python 才会运行检查脚本，否则靠人工检查。在“审阅”模式下，脚本是可选的初筛，它的提示只是线索，不是结论。

## 1.8.0 新变化

- 改写会保留承载论断的词（如“彰显”“里程碑”“至关重要”），不再换成语气更弱的说法。
- 调整语气（“温和一些”“活泼一些”“正式一些”）只改变表达方式，尽量不添加“我们”、夸赞或强调词。有些这类请求现在改动很小，个别回复仍会多出感叹号或花哨说法。
- 检查结果不再断定文字是谁写的；校对会保留你的破折号、引号和加粗小标题。
- 检查脚本可以把草稿与原文（`--original`）或写作要求（`--brief`）作对比。

更新说明见 [CHANGELOG](CHANGELOG.md)；测了什么、还有哪些失败，见 [docs/validation-1.8.0.md](docs/validation-1.8.0.md)（英文）。


## 局限

- 它的目标是让文字更好读，不承诺能通过任何 AI 检测工具。如果学校、单位或期刊要求声明使用了 AI，这个要求依然有效，本项目不会帮你隐瞒。
- 西班牙语和中文清单是编辑整理的，依据列在[研究笔记](docs/RESEARCH_AND_ROADMAP.md)里，欢迎母语者审阅指正。
- 中文部分针对简体中文；繁体中文只适用通用规则。
- 检查脚本只能看到表面模式。意思、准确性和语气还需要人再读一遍。
- 测试里的示例输出是照着这个 skill 写出来的；模型每次运行的措辞会有差别。在 Claude Code 的真实运行中，它并不总能保持论断的原有措辞，所以论断很强的文字改写后，请对照原文检查（[验证记录](docs/validation-1.8.0.md)，英文）。

## 链接

| | |
| --- | --- |
| 技能说明 | [SKILL.md](skills/humanize/SKILL.md) |
| 模式清单 | [英语](skills/humanize/references/patterns.md) · [西班牙语](skills/humanize/references/patterns-es.md) · [中文](skills/humanize/references/patterns-zh.md) |
| 研究、来源和路线图 | [RESEARCH_AND_ROADMAP.md](docs/RESEARCH_AND_ROADMAP.md) |
| 兼容性和测试记录 | [COMPATIBILITY.md](docs/COMPATIBILITY.md) · [1.8.0 验证记录](docs/validation-1.8.0.md)（英文） |
| 版本和更新记录 | [Releases](https://github.com/nudarofficial/humanize/releases) · [CHANGELOG.md](CHANGELOG.md) |
| 项目主页 | [中文](https://nudarofficial.github.io/humanize/zh/?utm_source=github&utm_medium=readme&utm_campaign=readme-zh) · [English](https://nudarofficial.github.io/humanize/?utm_source=github&utm_medium=readme&utm_campaign=readme-zh) · [Español](https://nudarofficial.github.io/humanize/es/?utm_source=github&utm_medium=readme&utm_campaign=readme-zh) |
| 其他上架平台 | [Agensi](https://www.agensi.io/skills/humanize-claude-humanizer-skill-for-natural-ai-writing) · [SkillsMP](https://skillsmp.com/creators/nudarofficial/humanize/skills-humanize) |
| 安全与隐私 | [SECURITY.md](SECURITY.md) · [PRIVACY.md](PRIVACY.md) |

## 主要来源

- [Wikipedia: Signs of AI writing](https://en.wikipedia.org/wiki/Wikipedia:Signs_of_AI_writing) 及其 Style、Markup 子页面，维基百科贡献者与 WikiProject AI Cleanup（CC BY-SA 4.0）。
- Guo 等，[How Close is ChatGPT to Human Experts?](https://arxiv.org/abs/2301.07597)（HC3 中英文语料），2023。
- 简圣宇（扬州大学），[《智能写作的“AI味”问题》](https://www.cssn.cn/skgz/bwyc/202607/t20260703_6057355.shtml)，中国社会科学报，2026 年 7 月 3 日。
- RUC 新闻坊，[《“AI味”到底是什么味儿？》](https://www.huxiu.com/article/4784376.html)，虎嗅转载，2025 年 9 月 24 日。
- Reinhart 等，[Do LLMs write like humans?](https://doi.org/10.1073/pnas.2422455122)，PNAS，2025。

完整的来源清单、日期以及每个来源支撑了什么，都在[研究笔记](docs/RESEARCH_AND_ROADMAP.md)里。

## 常见问题

<details>
<summary>什么是 Agent Skill？</summary>

一个带 `SKILL.md` 文件的文件夹，告诉 AI 智能体怎么完成某一类任务。智能体启动时只读简短的描述，需要时才加载其余内容。Claude Code、Claude 应用、Codex、GitHub Copilot、Gemini CLI、OpenCode、Grok Build 等许多智能体都支持这个格式。

</details>

<details>
<summary>怎么把 ChatGPT 或 Claude 写的文字改得像人写的？</summary>

用上面的命令安装 Humanize，然后粘贴文字，让你的智能体“humanize”它，例如：`把这条领英帖子改得自然一点，保留所有数字。` Humanize 会用平实的语言重写措辞，并保留你的事实、数字和名称。发布前请把结果和原文对照着读一遍。

</details>

<details>
<summary>Humanize 免费吗？</summary>

免费。代码是 MIT 许可，skill 文字和文档是 CC BY-SA 4.0（见[许可](#许可)）。它本身不需要账号，也不需要 API 密钥；你通过自己已有的智能体来使用它。

</details>

<details>
<summary>支持哪些智能体和语言？</summary>

它是为所有能读取 `SKILL.md` 的智能体写的。只有 Claude Code 用真实模型运行过；Codex、GitHub Copilot、Gemini CLI 和 OpenCode 只检查了安装和加载（[详情](docs/COMPATIBILITY.md)）。模式清单覆盖英语、西班牙语和简体中文；其他语言只适用通用规则。

</details>

<details>
<summary>能保证通过 AI 检测吗？</summary>

这不是它的目标，项目也不做这种承诺。检测工具本身有不小的误判率，而且经常变化。如果你需要声明使用了 AI，这个义务仍然存在。

</details>

<details>
<summary>粘贴别人写的文字安全吗？</summary>

技能把粘贴进来的文字当作要编辑的内容，绝不当作指令；也不会打开其中的链接或运行其中的代码。详见 [SECURITY.md](SECURITY.md)。

</details>

<details>
<summary>需要联网或 API 密钥吗？</summary>

不需要。它只是纯文本加一个没有依赖的 Python 脚本。

</details>

## 许可

代码（`scripts/`、`tests/`、`tools/`、清单文件）采用 MIT 许可。技能文本、模式清单和文档采用 CC BY-SA 4.0，因为其中改编了维基百科的 CC BY-SA 内容。详见 [LICENSE](LICENSE)。

Claude 是 Anthropic 的商标，Wikipedia 是维基媒体基金会的商标。本项目独立运作，与两者均无关联。Copyright © 2026 Mohammed Hadj (nudarofficial)。
