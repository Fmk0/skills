# test_timeout_from_file keeps failing: timeout is 10, expected 30

## Attempt 1
Thought the default path resolved wrong when the tests run from another directory. Made `default_path()` absolute. Still 10.

## Attempt 2
Thought `_cache` served a stale config from an earlier load in the same process. Cleared `_cache` in the test run and retried. Still 10.
