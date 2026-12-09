# skills

Skills for coding agents. Type one, your agent follows it.

```
> /moonify build a chess bot
Goal: beat Stockfish at UCI_Elo 3190, from scratch, in one file, on one core.
```

## Install

```sh
npx skills@latest add fmk0/skills
```

This copies the skills from this repo into your agent's skills folder. It works with Claude Code, Codex, OpenCode, Gemini CLI and Copilot.

<details>
<summary>Other ways</summary>

```sh
# Claude Code
claude plugin marketplace add fmk0/skills
claude plugin install fumi-skills@fumi

# Codex
codex plugin marketplace add fmk0/skills
codex plugin add fumi-skills@fumi

# GitHub Copilot
copilot plugin marketplace add fmk0/skills
copilot plugin install fumi-skills@fumi

# Gemini CLI
gemini skills install https://github.com/fmk0/skills.git --path skills
```

</details>

## Skills

| Skill | What it does |
| --- | --- |
| [`moonify`](skills/moonify/SKILL.md) | Turns an idea into a huge goal, with numbers to check it. |
| [`moonshot`](skills/moonshot/SKILL.md) | Makes code much faster or smaller, same behavior. |
| [`commit`](skills/commit/SKILL.md) | Cleans comments, commits under your name. |
| [`ship`](skills/ship/SKILL.md) | Tests, cleans, commits, pushes. |
| [`issue`](skills/issue/SKILL.md) | Turns a GitHub issue into a pull request. |
| [`no-slop`](skills/no-slop/SKILL.md) | Removes AI-sounding phrases from text. |
| [`premise`](skills/premise/SKILL.md) | After two failed fixes, tests the shared assumption. |
| [`handoff`](skills/handoff/SKILL.md) | Saves where you are so a new session can continue. |
| [`orchestrate`](skills/orchestrate/SKILL.md) | Splits big jobs across models. |
| [`polish`](skills/polish/SKILL.md) | Tests a website with simulated users and fixes what breaks. |

Each one is tested against no skill: [results](evals/README.md#results).

MIT license.
