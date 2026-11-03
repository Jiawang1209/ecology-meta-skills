# V3.0 Supplements Implementation Plan

**Goal:** Discover public supplements, fetch/register verifiable files and include their provenance/status in portable reviews for five existing papers.

**Architecture:** Standard-library discovery parsers, bounded HTTP/file verification, a separate attachment ledger/CLI, optional review_bundle integration. No extraction of supplement statistics.

- [x] Independently inventory actual primary-source attachment links for all five papers; preserve page snapshots/access failures separately from implementation trials.
- [x] Add failing local-server tests for discovery, ledger identity/evidence, file download success/failure, no overwrite and bundle binding/portability.
- [x] Implement supplement_discovery.py, supplement_registry.py and supplements.py with immutable output directories and offline validation.
- [x] Extend review_bundle add-supplements/build; copy registered evidence/files with relative references, show failures/unparsed state and preserve original fields.
- [x] Update skill/router and focused supplement reference, keeping V3.1 parsing explicitly outside scope.
- [x] Run real discover/fetch/validate on five papers and compare to independently observed links; retain all failed access and dataset landing links.
- [x] Build five new review packages, verify original facts/estimates/audits unchanged, internal file hashes and moved rebuild.
- [x] Run full/backward/no-site tests, independent review, local link/skill/whitespace checks and commit locally without pushing.
