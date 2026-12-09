# Contributing

## Adding a Skill

1. Copy `template/SKILL.md` to `skills/<skill-name>/SKILL.md`.
2. Set `name: <skill-name>` and a front-loaded `description` (`<= 300` characters).
3. Put large schemas or lookup tables in `skills/<skill-name>/references/`, scripts in `scripts/` or `tools/`, and starter briefs in `templates/`.
4. Register `./skills/<skill-name>` in `.claude-plugin/plugin.json` (alphabetical order) and add an entry to `README.md`.
5. Follow the standards in [AGENTS.md](AGENTS.md) and verify locally:

```sh
npm run validate
npx skills add . --list
```

## Keeping Local Agents in Sync

If you edit skills directly in this checkout, re-run `./scripts/sync-local.sh` so new skills are symlinked into your local agent directories.
