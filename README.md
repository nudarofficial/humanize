<div align="center">

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="assets/hero-en-dark.svg">
  <img src="assets/hero-en-light.svg" width="100%" alt="Humanize rewrites 'It plays a pivotal role in Dubai's tourism landscape' as 'It is pivotal to Dubai's tourism'">
</picture>

**English** · [Español](README.es.md) · [简体中文](README.zh-CN.md)

[![tests](https://github.com/nudarofficial/humanize/actions/workflows/tests.yml/badge.svg)](https://github.com/nudarofficial/humanize/actions/workflows/tests.yml)
[![Latest release](https://img.shields.io/github/v/release/nudarofficial/humanize?color=3fae6b)](https://github.com/nudarofficial/humanize/releases/latest)
[![Agent Skills](https://img.shields.io/badge/Agent%20Skills-open%20standard-1d1f24)](https://agentskills.io/specification)
[![License: MIT + CC BY-SA 4.0](https://img.shields.io/badge/license-MIT%20%2B%20CC%20BY--SA%204.0-lightgrey)](LICENSE)

</div>

# Humanize: an open-source AI text humanizer for your coding agent

[Install](#install) · [Before and after](#before-and-after) · [Languages](#languages) · [Works with](#works-with) · [Use it](#use-it) · [Limits](#limits) · [FAQ](#faq)

Humanize is a free, open-source Claude humanizer skill and AI text humanizer for coding agents, packaged as an open [Agent Skill](https://agentskills.io/specification). It rewrites AI-generated text (the kind that sounds like ChatGPT) so it reads like a person wrote it, and keeps every fact, number and name. It is built on Wikipedia's [Signs of AI writing](https://en.wikipedia.org/wiki/Wikipedia:Signs_of_AI_writing) guide (read in full on 6 December 2026) and on published research into AI writing in English, Spanish and Chinese. The same folder is meant to work in Claude Code, the Claude apps, OpenAI Codex, GitHub Copilot, Gemini CLI, OpenCode, Grok Build and other agents that read `SKILL.md`. Only Claude Code has been run with a live model; for the other agents, installing and loading were checked and nothing more (see [docs/COMPATIBILITY.md](docs/COMPATIBILITY.md)).

Heavily promotional wording may stay: the skill keeps every claim unless you allow it to soften one.

## Install

```bash
npx skills add nudarofficial/humanize
```

That one command installs it for the agents it finds on your computer. Commands for each agent are under [Works with](#works-with).

Then ask your agent in your own words, for example `Humanize this LinkedIn post. Keep every number.` Humanize is for people who draft with AI and publish under their own name: posts, emails, docs and captions. It improves the writing; it does not promise any AI-detector result (see [Limits](#limits)).

## At a glance

| Mode | You give it | You get back |
| --- | --- | --- |
| Rewrite | A draft that sounds like ChatGPT | The same text in plain language, same facts, same format |
| Write | Facts and a format ("a caption", "an email") | New text without the usual AI patterns |
| Review | Any text | Each suspect phrase quoted, the pattern named, the signal rated strong, medium or weak |

What sets it apart:

- English first, with Spanish and Simplified Chinese as secondary languages. All three have their own pattern lists and punctuation rules, not English rules translated.
- Context first. One listed word is never treated as proof; the checker separates hits to fix from hits to judge in context.
- Facts are a hard rule. The test suite checks that every fact and number survives each example rewrite and that no number is invented.
- A Python checker with no dependencies and no network access, which the agent runs on its own draft.

## Before and after

<details open>
<summary>English: an email</summary>

> I hope this email finds you well. I wanted to reach out to delve into the possibility of collaborating on the Ramadan campaign. Please let me know if you'd like a more detailed breakdown. Certainly, I'm happy to help with any questions.

> I hope this email finds you well. I'd like to talk about the possibility of working together on the Ramadan campaign. Let me know if you'd like a fuller breakdown. I'm glad to answer any questions.

</details>

<details>
<summary>English: a formal paragraph</summary>

> The Burj Khalifa, standing at 828 metres, serves as a testament to Dubai's ambitious vision, symbolizing its rapid transformation. Completed in 2010, it plays a pivotal role in the city's tourism landscape, attracting millions of visitors annually.

> The Burj Khalifa is 828 metres tall and is a testament to Dubai's ambitious vision. It symbolizes Dubai's rapid transformation. Completed in 2010, the Burj Khalifa is pivotal to the city's tourism, and it draws millions of visitors each year.

</details>

<details>
<summary>Spanish</summary>

> La Universidad de Sharjah, fundada en 1997, se erige como un verdadero testimonio de la visión educativa del emirato, desempeñando un papel crucial en el panorama académico de la región.

> La Universidad de Sharjah, fundada en 1997, es un verdadero testimonio de la visión educativa del emirato. El papel de la universidad en el panorama académico de la región es crucial.

</details>

<details>
<summary>Chinese</summary>

> 上海交通大学成立于1896年，具有里程碑意义的是，它在中国现代高等教育发展进程中扮演着举足轻重的角色，彰显了百年名校的深厚底蕴。

> 上海交通大学成立于1896年，具有里程碑意义的是，它在中国现代高等教育发展进程中举足轻重，彰显了百年名校的深厚底蕴。

</details>

These pairs come from the tested examples in [`tests/cases.json`](tests/cases.json) and the [examples file](skills/humanize/examples/examples.md).

More on the project website: [signs of AI writing, with before and after examples](https://nudarofficial.github.io/humanize/signs-of-ai-writing/?utm_source=github&utm_medium=readme&utm_campaign=readme-en), and [how to add a humanizer skill to Claude](https://nudarofficial.github.io/humanize/add-humanizer-skill-to-claude/?utm_source=github&utm_medium=readme&utm_campaign=readme-en).

## Languages

| Language | Status | What it catches | Punctuation it respects | Pattern list |
| --- | --- | --- | --- | --- |
| English | Primary | The full Wikipedia catalog: inflated significance, vague attribution, AI vocabulary in clusters, negative parallelisms, chatbot leftovers, leaked citation code, formatting habits | Em dashes avoided as house style, varied punctuation kept | [patterns.md](skills/humanize/references/patterns.md) |
| Spanish | Secondary | "Juega un papel fundamental", "cabe destacar", "en conclusión", anglicism hype, connector stacking; Spain and Latin America | The raya in dialogue, ¿ ¡ and «comillas» stay | [patterns-es.md](skills/humanize/references/patterns-es.md) |
| Chinese (Simplified) | Secondary | "AI味": "发挥着至关重要的作用", "值得注意的是", 首先…其次…最后 templates, 赋能-style buzzwords, stacked 对偶, pseudo-scientific metaphors | Full-width punctuation and the Chinese dash, which is not an AI sign | [patterns-zh.md](skills/humanize/references/patterns-zh.md) |

English is the primary language: new patterns and features land there first. Spanish and Chinese are maintained, but they can lag behind and their lists have not had a native-speaker review ([language policy](CONTRIBUTING.md#languages)).

Chinese (Simplified) support was added in 1.4.0. Other languages get the language-independent rules only: keep the facts, cut inflated claims and vague attribution, remove chatbot leftovers and decorative formatting.

## Works with

| Agent | Install | Status |
| --- | --- | --- |
| Claude Code | `/plugin marketplace add nudarofficial/humanize`<br>`/plugin install humanize@humanize` | <img src="assets/dot-tested.svg" width="10" height="10" alt=""> Install tested |
| Claude apps | Upload [humanize.zip](https://github.com/nudarofficial/humanize/releases/latest/download/humanize.zip), steps below | <img src="assets/dot-docs.svg" width="10" height="10" alt=""> Docs |
| OpenAI Codex | `npx skills add nudarofficial/humanize -a codex` | <img src="assets/dot-tested.svg" width="10" height="10" alt=""> Install tested |
| GitHub Copilot | `npx skills add nudarofficial/humanize -a github-copilot`<br>or `gh skill install nudarofficial/humanize humanize` (preview) | <img src="assets/dot-tested.svg" width="10" height="10" alt=""> Install tested |
| Gemini CLI | `gemini skills install https://github.com/nudarofficial/humanize --path skills/humanize` | <img src="assets/dot-tested.svg" width="10" height="10" alt=""> Install tested |
| OpenCode | `npx skills add nudarofficial/humanize -a opencode` | <img src="assets/dot-tested.svg" width="10" height="10" alt=""> Install tested |
| Grok Build (formerly Cursor) | `npx skills add nudarofficial/humanize -a cursor` | <img src="assets/dot-docs.svg" width="10" height="10" alt=""> Docs |
| Other Agent Skills clients | Copy `skills/humanize` into the agent's skills folder | <img src="assets/dot-docs.svg" width="10" height="10" alt=""> Docs |

Install tested: the agent's own CLI installed or listed the skill on 6 December 2026. That shows it loads, not that a model ran it. Real rewrite and review tasks have so far been run only in Claude Code; the results are in [docs/COMPATIBILITY.md](docs/COMPATIBILITY.md). Docs: checked against the official documentation only. Versions, commands and sources are in [docs/COMPATIBILITY.md](docs/COMPATIBILITY.md).

<details>
<summary>Claude apps (claude.ai, desktop, mobile)</summary>

1. Download [humanize.zip](https://github.com/nudarofficial/humanize/releases/latest/download/humanize.zip) from the latest release.
2. In Claude, open Customize > Skills, choose Create skill, then Upload a skill, and pick the ZIP.
3. Turn the skill on. Skills need code execution enabled; on Team and Enterprise plans an owner may have to allow skills first.

</details>

<details>
<summary>Manual install (any agent)</summary>

```bash
git clone https://github.com/nudarofficial/humanize.git
mkdir -p ~/.agents/skills
cp -r humanize/skills/humanize ~/.agents/skills/humanize
```

Copy the whole folder, not only `SKILL.md`: the pattern lists and the checker sit beside it.

| Agent | Your skills (all projects) | One project |
| --- | --- | --- |
| Claude Code | `~/.claude/skills` | `.claude/skills` |
| OpenAI Codex | `~/.agents/skills` | `.agents/skills` |
| GitHub Copilot | `~/.copilot/skills`, `~/.agents/skills` | `.github/skills`, `.agents/skills`, `.claude/skills` |
| Gemini CLI | `~/.gemini/skills`, `~/.agents/skills` | `.gemini/skills`, `.agents/skills` |
| OpenCode | `~/.config/opencode/skills`, `~/.agents/skills` | `.opencode/skills`, `.agents/skills` |
| Grok Build | `~/.agents/skills`, `~/.cursor/skills` | `.agents/skills`, `.cursor/skills` |

</details>

## Use it

Ask in your own words, in the language of the text:

```text
Humanize this LinkedIn post. Keep every number.
```

```text
Does this cover letter sound AI-generated? Point to the phrases, don't rewrite.
```

```text
把这段话改得自然一点，保留所有数字和名称。
```

To match your own voice, paste two or three paragraphs you wrote yourself. A writing sample outranks the default voice.

### Call it by name

Agents decide for themselves whether a request needs a skill, using its description, so Humanize doesn't always load on its own. In our [Claude Code tests](https://github.com/nudarofficial/humanize/blob/main/docs/functional-results/README.md), Claude Code sometimes answered without loading it. Calling Humanize by name asks the agent to load it for that request; it doesn't guarantee that every agent will. In our 7 December Claude Code test, a prompt that explicitly asked for the Skill tool loaded the skill (as `humanize:humanize`) in both cases tried; typing the slash command itself was not tested. The commands in the table come from each agent's documentation and haven't been tested here. The syntax differs by agent:

| Agent | How to call it |
| --- | --- |
| Claude Code | `/humanize`, or `/humanize:humanize` if you installed the plugin |
| GitHub Copilot | `/humanize` in your prompt |
| OpenAI Codex | `$humanize` in your prompt, or pick it from `/skills` |
| OpenCode | `@humanize` in your prompt |
| Gemini CLI | No documented way. It picks skills from your request and asks you to confirm before loading one. |

Rewrite (Claude Code or Copilot; in Codex start with `$humanize`, in OpenCode with `@humanize`):

```text
/humanize Rewrite this post so it sounds like a person wrote it.
Keep every fact and number.

[paste the text here]
```

Review:

```text
/humanize Does this text sound AI-generated? Quote each suspect phrase,
name the pattern and rate it strong, medium or weak. Don't rewrite it.

[paste the text here]
```

## How it decides

Wikipedia's editors stress that their list is "descriptive, not prescriptive": people write every one of these patterns sometimes, and humans and detectors both make mistakes. So Humanize weighs signs instead of banning words.

- Strong: assistant leftovers ("Here is your draft:", "As an AI language model"), leaked citation code, unfilled placeholders, visibly fake sources.
- Medium: sign-offs to readers ("I hope this helps"), clusters of AI vocabulary (three or more different words), inflated significance, vague attribution, stock hooks and wrap-ups. Several different signs together are stronger evidence than any one. One or two AI-vocabulary words are weak.
- Unreliable signs, not reported: perfect grammar, formal register and a single transition word. Normal punctuation, no sign at all: the Chinese dash and the Spanish raya.

The checker reports hits in two groups, "to fix" and "to judge in context", so an ordinary email with "let me know" or "¿quieres que...?" gets review notes, not fixes.

```bash
python3 skills/humanize/scripts/check_patterns.py draft.txt
```

Real output for a three-line draft:

```text
L1    [ai-vocab: crucial (review)] This crucial study offers a vibrant, intricate tapestry of results.
L1    [ai-vocab: intricate (review)] This crucial study offers a vibrant, intricate tapestry of results.
L1    [ai-vocab: tapestry (review)] This crucial study offers a vibrant, intricate tapestry of results.
L1    [ai-vocab: vibrant (review)] This crucial study offers a vibrant, intricate tapestry of results.
L2    [ai-vocab: landscape (review)] The landscape photo shows the hills behind the school.
L3    [zh-common (review)] 它在行业中扮演着举足轻重的角色，大家都很认可。
L3    [zh-significance] 它在行业中扮演着举足轻重的角色，大家都很认可。
L0    [ai-vocab cluster: crucial, intricate, landscape, tapestry, vibrant]

8 hits: 2 to fix, 6 to judge in context.
```

Each word alone is only marked for review; the cluster of five in one short text is what counts.

When checking a rewrite, add `--original before.txt`: formatting and claim wording the author already had are marked for review, and links, numbers or strength words missing from the draft are listed. A rewrite can also keep a flagged phrase because it carries the author's claim; ask why it stayed and the skill will say so. For new text, add `--brief brief.txt` to list numbers and links the brief does not have. For Traditional Chinese or a language without its own list, add `--neutral` to report only chatbot markup, placeholder, bold-label, number and link hits.

Exit codes: 0 no hits, 1 hits, 2 unreadable or non-UTF-8 file, so it also works in scripts and CI. Add `--fix-only` to exit 1 only when there are hits to fix, so review notes alone don't fail a build:

```bash
python3 skills/humanize/scripts/check_patterns.py --fix-only draft.txt
```

`draft.txt` is any text file you saved; keep it outside the skill folder. You can also pipe text in with `cat draft.txt | python3 skills/humanize/scripts/check_patterns.py`. Python 3 is the only requirement (on Windows use `py` or `python`). When an agent uses Humanize it runs the checker only if it can run code and Python is available; otherwise it checks by eye. In Review mode the checker is an optional first pass, and its hits are pointers, not verdicts.

## New in 1.8.0

- A rewrite keeps the word that carries a claim ("testament", "turning point", "vital") instead of swapping in a weaker one such as "shows".
- A tone request ("warmer", "livelier", "more formal") changes how things are said and aims not to add "we" or "our", praise or intensifiers. Some such requests now change very little, and some replies still add an exclamation mark or a flourish.
- A review no longer says who wrote a text, and proofreading keeps your dashes, quotes and bold labels.
- The checker can compare a draft with the original (`--original`) or a brief (`--brief`).

The notes are in the [CHANGELOG](CHANGELOG.md), and what was tested, with the failures that remain, is in [docs/validation-1.8.0.md](docs/validation-1.8.0.md).

## Limits

- It improves writing for people. It does not promise any AI-detector result, and it won't help hide AI use where a school, employer or publisher requires disclosure.
- The Spanish and Chinese lists are editorial, built from the sources in [the research notes](docs/RESEARCH_AND_ROADMAP.md). Native-speaker reviews are welcome.
- Chinese support covers Simplified Chinese. Traditional Chinese gets the language-independent rules.
- The checker sees surface patterns only. Meaning, accuracy and tone still need a human reread.
- Example outputs in the tests were written by following the skill; a model's wording will vary from run to run. In real Claude Code runs the skill did not always keep a claim's exact wording, so compare a rewrite of strongly worded text with the original ([validation record](docs/validation-1.8.0.md)).

## Links

| | |
| --- | --- |
| Skill instructions | [SKILL.md](skills/humanize/SKILL.md) |
| Pattern catalogs | [English](skills/humanize/references/patterns.md) · [Spanish](skills/humanize/references/patterns-es.md) · [Chinese](skills/humanize/references/patterns-zh.md) |
| Examples | [examples.md](skills/humanize/examples/examples.md) |
| Research, sources and roadmap | [RESEARCH_AND_ROADMAP.md](docs/RESEARCH_AND_ROADMAP.md) |
| Compatibility and test record | [COMPATIBILITY.md](docs/COMPATIBILITY.md) · [Validation record for 1.8.0](docs/validation-1.8.0.md) |
| Releases and changes | [Releases](https://github.com/nudarofficial/humanize/releases) · [CHANGELOG.md](CHANGELOG.md) |
| Project page | [English](https://nudarofficial.github.io/humanize/?utm_source=github&utm_medium=readme&utm_campaign=readme-en) · [Español](https://nudarofficial.github.io/humanize/es/?utm_source=github&utm_medium=readme&utm_campaign=readme-en) · [中文](https://nudarofficial.github.io/humanize/zh/?utm_source=github&utm_medium=readme&utm_campaign=readme-en) |
| Also listed on | [Agensi](https://www.agensi.io/skills/humanize-claude-humanizer-skill-for-natural-ai-writing) · [SkillsMP](https://skillsmp.com/creators/nudarofficial/humanize/skills-humanize) |
| Security and privacy | [SECURITY.md](SECURITY.md) · [PRIVACY.md](PRIVACY.md) |

## Main sources

- [Wikipedia: Signs of AI writing](https://en.wikipedia.org/wiki/Wikipedia:Signs_of_AI_writing) and its Style and Markup subpages, by Wikipedia contributors and WikiProject AI Cleanup (CC BY-SA 4.0).
- Reinhart et al., [Do LLMs write like humans?](https://doi.org/10.1073/pnas.2422455122), PNAS, 2025: instruction-tuned models use present-participle clauses at 2 to 5 times the human rate and nominalizations at 1.5 to 2 times.
- Kobak et al., [Delving into LLM-assisted writing in biomedical publications through excess vocabulary](https://doi.org/10.1126/sciadv.adt3813), Science Advances, 2025.
- Juzek and Ward, [Why Does ChatGPT "Delve" So Much?](https://aclanthology.org/2025.coling-main.426/), COLING 2025.
- Guo et al., [How Close is ChatGPT to Human Experts?](https://arxiv.org/abs/2301.07597) (HC3, English and Chinese corpus), 2023.

The full list, with dates and what each source supports, is in the [research notes](docs/RESEARCH_AND_ROADMAP.md).

## FAQ

<details>
<summary>What is an Agent Skill?</summary>

A folder with a `SKILL.md` file that gives an AI agent instructions for one kind of task. The agent reads the short description at startup and loads the rest only when a request needs it. Claude Code, the Claude apps, Codex, GitHub Copilot, Gemini CLI, OpenCode, Grok Build and many other agents support the format.

</details>

<details>
<summary>How do I humanize ChatGPT or Claude text?</summary>

Install Humanize with the command above, then paste the text and ask your agent to humanize it, for example `Humanize this LinkedIn post. Keep every number.` Humanize rewrites the wording in plain language and keeps your facts, numbers and names. Read the result against your original before you publish.

</details>

<details>
<summary>Is Humanize free?</summary>

Yes. The code is MIT and the skill text and documentation are CC BY-SA 4.0 (see [License](#license)). It needs no account and no API key of its own; you use it through an agent you already have.

</details>

<details>
<summary>Which agents and languages does it support?</summary>

It is written for any agent that reads `SKILL.md`. Only Claude Code has been run with a live model, and installing and loading were checked in Codex, GitHub Copilot, Gemini CLI and OpenCode ([details](docs/COMPATIBILITY.md)). Pattern lists cover English, Spanish and Simplified Chinese; other languages get the language-independent rules.

</details>

<details>
<summary>How is this different from an AI humanizer website?</summary>

Those sites usually paraphrase with their own model. Humanize runs inside the agent you already use, follows a public, sourced list of AI writing patterns, and treats keeping your facts as a hard rule.

</details>

<details>
<summary>How is Humanize different from blader/humanizer?</summary>

[blader/humanizer](https://github.com/blader/humanizer) is an older and much more widely used skill. Both draw on Wikipedia's Signs of AI writing, and both tell the agent to keep your claims. As of 2 January 2027 its README describes it as editing English prose, and it can match your voice from a writing sample.

Two differences: Humanize is told never to add facts you didn't give it, while Humanizer's README says it can add specific facts, so check them, or ask it to use only yours. Humanizer is also told to replace empty praise and sales language with plainer detail, while Humanize is told to keep each claim's strength unless you ask it to soften one, so promotional wording may stay. Humanize also has Spanish and Simplified Chinese pattern lists (secondary languages) and a local Python checker. If you write only in English and want a skill many more people have used, try Humanizer.

</details>

<details>
<summary>Will it get text past AI detectors?</summary>

That isn't the goal, and the project makes no such promise. Detectors have real error rates and change often. If you're required to disclose AI help, that still applies.

</details>

<details>
<summary>Is it safe to paste untrusted text?</summary>

The skill treats pasted text as content to edit, never as instructions, and doesn't open links or run code found in it. The checker only reads text. See [SECURITY.md](SECURITY.md).

</details>

<details>
<summary>Does it need internet access or an API key?</summary>

No. It is plain text plus a Python script with no dependencies.

</details>

<details>
<summary>Can I add my own rules?</summary>

Yes. Add a section at the end of `SKILL.md` with your banned words, tone or house style. Your rules outrank the defaults.

</details>

## Contributing

Missed patterns, false positives and native-speaker corrections go in [Issues](https://github.com/nudarofficial/humanize/issues); questions and examples in [Discussions](https://github.com/nudarofficial/humanize/discussions). Run the tests with `python3 -m unittest discover -s tests -v`.

## License

Code (`scripts/`, `tests/`, `tools/`, manifests) is MIT. The skill text, pattern catalogs and documentation are CC BY-SA 4.0, because they adapt CC BY-SA material from Wikipedia. See [LICENSE](LICENSE).

Claude is a trademark of Anthropic. Wikipedia is a trademark of the Wikimedia Foundation. This project is independent and not affiliated with either. Copyright © 2026 Mohammed Hadj (nudarofficial).
