# Interpreting results

| Exit | Status | Action |
| --- | --- | --- |
| 0 | PASS | Report exactly which profile, episode and version checks ran. |
| 1 | REVIEW | Select one root for duplicates. For drift, compare the working copy to the pinned revision, including line endings. Preserve local edits. |
| 2 | BLOCKED | Supply the named input, missing skill or tool. Incorrect CLI usage also returns 2 with help on stderr. |
| 3 | UNKNOWN | Verify access, symlink destinations and packaged reference files. Avoid blind retries. |

A missing package blocks its profile. Missing or changed files under an otherwise recognized skill report drift. An absent editor script blocks editing. A changed file may be a newer release. The lock describes a reference version, not an automatic upgrade policy.

Only executable discovery is performed. This tool never runs ffmpeg or third-party code. False negatives are possible with a custom executable location or globally installed Remotion. Direct the user to the appropriate environment settings.
