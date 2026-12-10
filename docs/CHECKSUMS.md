# SHA-256 integrity verification

From the repository root, generate the manifest with `python3 tools/checksums.py` after staging new application files. The manifest covers tracked src files (including vendor assets), Docker configuration, packaging, entry point and generator. Runtime data and credentials are excluded.

Verify a trusted manifest with `sha256sum -c SHA256SUMS` on Linux or `shasum -a 256 -c SHA256SUMS` on macOS. In a Git checkout, `python3 tools/checksums.py --check` additionally checks manifest completeness.

CI verifies the committed manifest without regenerating it. Update and commit SHA256SUMS whenever covered files change. Checksums detect changes relative to a trusted manifest; they are not signatures or proof of provenance. CI also builds a candidate source archive and verifies its separate SHA-256 checksum.

## Release archive

After selecting the verified release commit, create a versioned archive:

```bash
git archive --format=tar.gz --prefix=smtp-test-tool/ v2.1.0 > smtp-test-tool-v2.1.0.tar.gz
sha256sum smtp-test-tool-v2.1.0.tar.gz > smtp-test-tool-v2.1.0.tar.gz.sha256
sha256sum -c smtp-test-tool-v2.1.0.tar.gz.sha256
```

On macOS use `shasum -a 256` in place of `sha256sum`. The source manifest excludes documentation and screenshots; the release archive checksum covers the complete archive.
