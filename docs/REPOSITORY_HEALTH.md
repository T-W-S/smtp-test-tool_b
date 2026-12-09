# Repository health

Eight CI jobs cover source integrity, Python tests, Docker smoke, Mailpit, browser tests, dependencies, container security and Git history secrets. The local-use vulnerability policy reports unfixed HIGH container findings. Remaining limitations: no access control, floating dependency ranges, separate Mailpit image not scanned by the application image job, legacy dormant code and historical screenshots.
