# Repository Standards

This repository hosts personal Agent Skills following the [Agent Skills specification](https://agentskills.io/specification).

## Skill Authoring Rules

- **Frontmatter**: Every `skills/<name>/SKILL.md` starts with YAML frontmatter containing `name` (lowercase `[a-z0-9-]`, exact match to `<name>`) and `description` (front-loaded with trigger branches, target `<= 300` chars). Add `compatibility` when external tools or runtimes are required. Quote any YAML string containing `: `.
- **Progressive disclosure**: Keep `SKILL.md` lean. Move long schemas, failover tables, and reusable templates into `references/`, `templates/`, `scripts/`, or `tools/` inside the skill directory and link them with relative paths.
- **Checkable gates**: End multi-step procedures with concrete `Done when:` criteria so agents know exact completion bounds.
- **Positive framing**: State the desired action directly. Pair essential prohibitions with what to do instead.
- **Portability**: Never embed personal paths (`/home/...`, `/Users/...`), machine-specific project names, private repo paths, or credentials inside `skills/` or `scripts/`.

## Verification Before Shipping

Run both checks after any edit:

```sh
npm run validate
npx skills add . --list
```
