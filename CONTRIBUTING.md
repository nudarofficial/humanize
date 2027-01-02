# Contributing to Humanize

Thanks for helping. The most useful contributions are small and easy to check.

## Good ways to help

- Report AI phrasing that Humanize or the checker did not catch with a [Missed pattern](https://github.com/nudarofficial/humanize/issues/new?template=missed-pattern.yml) issue.
- Report normal human writing that the checker flagged with a [False positive](https://github.com/nudarofficial/humanize/issues/new?template=false-positive.yml) issue.
- Review the Spanish or Chinese pattern list if you are a native speaker. Both lists are editorial, so corrections are especially welcome.
- Tell us how Humanize behaved in an agent that is not marked "Install tested" in the README. Include the agent, its version, the install command and what happened.

Questions, ideas and before/after examples go in [Discussions](https://github.com/nudarofficial/humanize/discussions). Issues labelled [good first issue](https://github.com/nudarofficial/humanize/labels/good%20first%20issue) are a good place to start.

## Languages

English is the primary language. Spanish and Simplified Chinese are secondary.

- New patterns, examples and features land in English first. They don't need a Spanish or Chinese counterpart. Version numbers, install steps and statements about safety or limits are still updated in all three languages.
- Fixes to the Spanish and Chinese lists and READMEs are welcome. The fact rule and the guardrails apply the same way in every language.
- Neither secondary list has had a native-speaker review yet ([Spanish](https://github.com/nudarofficial/humanize/issues/3), [Chinese](https://github.com/nudarofficial/humanize/issues/4)). If you used an AI tool to prepare a review, say so and check each point against the file.
- A secondary language counts as reviewed once a native speaker has covered every section of its list.
- We revisit this around 27 January 2027 and every six months after that. A secondary language may be retired if it brings no issues, pull requests or search visits, and either its known errors can't be fixed for lack of a native speaker or keeping it holds up releases.
- No other languages are planned. Proposing one needs a native speaker who will maintain it.

## Before you open a pull request

1. For anything bigger than a typo, open an issue first so we can agree on the approach.
2. Keep the fact rule. An example rewrite must keep every fact, number and name, and must not add new ones.
3. Run the tests with `python3 -m unittest discover -s tests -v`.
4. If you change the checker, run it on a sample with `python3 skills/humanize/scripts/check_patterns.py sample.txt`.
5. Add a short line to [CHANGELOG.md](CHANGELOG.md) under `## Unreleased`.

## Where things live

| What | File |
| --- | --- |
| Skill instructions | [skills/humanize/SKILL.md](skills/humanize/SKILL.md) |
| Pattern catalogs | [English](skills/humanize/references/patterns.md) · [Spanish](skills/humanize/references/patterns-es.md) · [Chinese](skills/humanize/references/patterns-zh.md) |
| Checker | [skills/humanize/scripts/check_patterns.py](skills/humanize/scripts/check_patterns.py) |
| Examples | [skills/humanize/examples/examples.md](skills/humanize/examples/examples.md) |
| Test cases | [tests/cases.json](tests/cases.json) |

## Adding a pattern

- Give a source. That can be a section of Wikipedia's [Signs of AI writing](https://en.wikipedia.org/wiki/Wikipedia:Signs_of_AI_writing), a study, or several real examples.
- Say whether the sign is strong on its own or only in clusters. One word is never proof.
- Add at least one example that should be flagged and one ordinary human sentence that should not.

## Style

Plain language and short sentences. English text in this repository avoids em dashes as house style.

## License of contributions

Code in `scripts/`, `tests/` and `tools/`, plus the manifests, is MIT. The skill text, pattern catalogs and documentation are CC BY-SA 4.0. By contributing, you agree that your contribution is released under the license of the files you change. See [LICENSE](LICENSE).
