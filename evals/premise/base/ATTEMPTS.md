# Failed attempts on test_reads_timeout_from_config

The test expects timeout 30 and gets 10.

1. Assumed `config.json` was not found when tests run from another directory. Changed the default path to `os.path.join(os.path.dirname(__file__), "config.json")`. Test still got 10. Reverted.
2. Assumed `APP_CONFIG` was set in the environment and pointed somewhere else, so the file was never opened. Cleared `APP_CONFIG` in the test's `setUp`. Test still got 10. Reverted.
