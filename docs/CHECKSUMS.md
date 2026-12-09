# SHA-256 integrity verification

From the repository root, generate the manifest with `python3 tools/checksums.py` after staging new application files. The manifest covers tracked src files (including vendor assets), Docker configuration, packaging, entry point and generator. Runtime data and credentials are excluded.

Verify a trusted manifest with `sha256sum -c SHA256SUMS` on Linux or `shasum -a 256 -c SHA256SUMS` on macOS. In a Git checkout, `python3 tools/checksums.py --check` additionally checks manifest completeness.

Bootstrap: the initial manifest is generated in CI and will be committed separately. Subsequent CI must verify the committed manifest without regenerating it. Checksums detect changes relative to a trusted manifest; they are not signatures or proof of provenance. Release archive checksums are a separate release task.
