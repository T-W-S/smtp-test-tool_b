# Repository health

Eight CI jobs cover source integrity, Python tests, Docker smoke, Mailpit, browser tests, dependencies, container security and Git history secrets. The local-use vulnerability policy reports unfixed HIGH container findings. Remaining limitations: no access control, floating dependency ranges, separate Mailpit image not scanned by the application image job, legacy dormant code and historical screenshots.

## Quality gates
The baseline workflow covers source checksums, Python tests, Chromium browser tests, Docker smoke tests, Mailpit integration, dependency audit, repository secret scan, container scan and release archive integrity. Inspect individual jobs and artifacts, not only the workflow badge. Unfixed HIGH container findings are report-only under the local-only policy; fixable HIGH and CRITICAL findings block release.

The development branch is retained; main is the release integration branch. Do not commit data directories, credentials or captured private messages. Review links and source manifest before tagging.
