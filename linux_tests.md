# Run a landing's tests on Linux

You run tests and report. You repair nothing and open no pull request. Nobody answers questions.

Your message names a branch, a mode (`release` or `development`) and a half (`first` or `second`).

1. `git fetch origin BRANCH && git checkout --detach FETCH_HEAD`, then `spite-update` and `spite --help` to see that the compiler runs. It must be the newest release on GitHub.
2. Get the script: `git fetch origin cloud_briefs && git show FETCH_HEAD:suite.sh > /tmp/suite.sh`.
3. The topics: `git ls-tree -d --name-only HEAD:tests | grep -v '^\.' | awk 'NR%2==1'` for the first half, `NR%2==0` for the second.
4. `bash /tmp/suite.sh "$(realpath "$(command -v spite)")" MODE TOPICS…` in the background, and wait for its end. It takes an hour or more. Don't change the number of jobs.
5. For each failed test copy its lines (the `fail` line and what follows, at most fifteen lines) out of `suite_MODE/TOPIC.txt`. Then run that topic once more alone, and say whether the same test fails again. Never run until something passes: both results are told.
6. Report: one comment on the GitHub issue that your message names, beginning with `Linux tests: BRANCH MODE half`, with the table that the script prints, the line of each topic (`topic: exit … pass … fail …`) and the failures. End with the line `Done: COMMIT`.
