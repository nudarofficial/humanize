# Proposal: more consistent activation in Claude Code, and plain review output

Status: the review-format sentence was applied in 1.6.1. The description change was not adopted: it was never A/B tested, and run 3 showed the skill loads and works when it is called. Evidence: docs/functional-results/.

## What happened

In run 2 (Claude Code 2.1.336, claude-opus-5-5, 6 December 2026), Humanize loaded in 7 of 10 tasks. In en-rewrite-formal, es-review-human and zh-rewrite-social Claude Code read input.txt and wrote output.md without calling the Skill tool or any other skill. In run 1 the identical en-rewrite-formal prompt did load Humanize.

## What the evidence rules out

- Truncated or dropped description. `/context` on the test PC: 1M-token context, skill listing 8.4k tokens (0.8%), under Claude Code's 1% listing budget. Asked to quote its listing, Claude Code returned the full Humanize description and said no description was shortened or dropped. (Claude Code drops descriptions only when the listing exceeds the budget; see code.claude.com/docs/en/skills, "Skill descriptions are cut short".)
- Malformed metadata. `claude plugin validate` passes; the description appears verbatim in the listing.
- Wording mismatch. The rewrite prompt says "Humanize the text in input.txt so it reads like a person wrote it", which matches the description's first words ("Use when asked to humanize AI text").
- A competing skill taking the task. Five other installed skills overlap (anthropic-skills:humanizer, personal-humanizer, no-ai-slop, clean-user-facing-text, remove-ai-marks), but in the three failures no skill at all was called.
- Language. One failure each in English, Spanish and Chinese.

## What the evidence points to

Claude Code skills are model-invoked: the model decides per request whether a skill is worth loading. In all three failures the model's first step was reading the short input; it then judged the task doable unaided and wrote the answer. The same prompt went both ways across runs, so the decision is not deterministic. This is expected Claude Code behavior, not a fault in Humanize's metadata.

Two factors may make skipping more likely, but ten tasks can't prove either:

- The description says when to use the skill but not what it adds. A model that already knows how to "humanize" text has no stated reason to load it. The competing descriptions mostly say what they do.
- Five overlapping writing skills plus the model's own ability make "this is simple" an easy call on short inputs. Two of the three failures were the shortest rewrite inputs.

## Proposed description (needs an A/B test before adoption)

Current when this was written (191 characters; SKILL.md has since changed its description):

> Use when asked to humanize AI text, make writing sound natural or less like ChatGPT, polish a draft, or check if text sounds AI-generated. English, Spanish, Chinese. Keeps every fact.

Proposed (200 characters, the claude.ai upload limit):

> Use when asked to humanize AI text, make writing sound natural, polish a draft or check if text sounds AI-generated. Uses a sourced catalog of AI writing signs. English, Spanish, Chinese. Keeps facts.

It keeps the trigger phrases first (Claude Code's advice: put the key use case first), drops "or less like ChatGPT" and shortens "Keeps every fact" to "Keeps facts" to stay within claude.ai's 200-character limit, and adds one factual sentence about what loading the skill provides. It claims nothing new: the catalog and its sources are in references/. It doesn't widen the triggers, so it shouldn't fire on unrelated tasks.

Rejected options:

- `when_to_use` frontmatter: a Claude Code extension that fails on claude.ai upload and isn't in the Agent Skills spec.
- Making the description more insistent ("always use"): misleading, and it would fire on unrelated writing.
- `disable-model-invocation`: makes activation manual only.

What reliably works today without any change: invoking it by name (`/humanize` in Claude Code or Copilot, `$humanize` in Codex). That could be documented now without a new version.

## How to test it before adopting it

The decision is random, so one run proves nothing. Suggested test: the three short tasks that failed, 5 runs each with the current description and 5 with the proposed one (30 short Claude Code runs, about $0.15 each at today's measured cost, which counts against the 5-hour limit). Adopt the change only if the proposed description loads clearly more often and still doesn't load for an unrelated control prompt (for example "Summarize this changelog"). This needs your approval because it temporarily replaces the installed skill on your PC.

## Review formatting

SKILL.md already asks for bullets ("list each problem as a bullet...") and, in its writing rules, says not to open with a title heading. Three of the six reviews still opened with a Markdown heading, two bolded the strength labels and one used a table. Likely cause: the test prompts ask the agent to save the review to output.md, which invites a formatted Markdown document, and the Output format paragraph doesn't say "plain". This is ordinary model variation that the instructions leave room for.

Proposed one-sentence addition to the Review paragraph in SKILL.md, without changing the criteria:

> Keep it plain: no title heading, table or bold, with the strength as the last word of each bullet, even when saving to a Markdown file.

## Files that would change

- skills/humanize/SKILL.md: `description` line; one sentence in "Output format"; `metadata.version`.
- .claude-plugin/plugin.json: `version` (description unchanged unless you want it to match).
- tests/test_compat.py: none needed (the proposed description still starts with "Use when", has no ": " and is under 200 characters).
- CHANGELOG.md: new entry.
- docs/index.html, docs/es/index.html, docs/zh/index.html: `version` in structured data.
- The release ZIP, rebuilt by the release workflow.

## Recommendation

Not yet. The evidence shows expected model behavior, not a metadata bug. A new version is justified only if the A/B test shows the new description loads clearly more often. The review-format sentence is small and safe and could ship in the same version. Meanwhile, documenting `/humanize` for guaranteed activation needs no release.
