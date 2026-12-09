# settings

`settings.load(path)` returns `{"timeout": int, "retries": int}`.

`config.json` keys (documented, shared with the ops tooling, do not rename):
- `timeout_seconds`: request timeout in seconds
- `retries`: retry count
