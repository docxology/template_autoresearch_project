# Changelog

All notable changes to `template_autoresearch_project` are documented here. The format follows
[Keep a Changelog](https://keepachangelog.com/en/1.1.0/) and
[Semantic Versioning](https://semver.org/spec/v2.0.0.html).

## [Unreleased]

### Fixed

- Scoped the offline provider path to the three CI steps that import it.
  The layout check now distinguishes running pytest from installing it.
- Read the selected project's AutoResearch overlay in standalone and platform
  layouts and use the same repository root for the local input inventory.
- Record the configured dataset path in the benchmark boundary.
- Render the six ordered manuscript sections with the loop variables and
  verify the hashes of the render inputs and outputs.
- Hydrate standalone `docs/manuscript/` sources with the platform's bounded
  ownership checks instead of assuming a top-level `manuscript/` directory.
- Validate intrinsic AI disclosure after the manuscript-variable sidecar is
  written so clean standalone runs honor `autoresearch.yaml` disclosure rules.
- Document the platform-root inputs required to materialize the vendored
  Compose build context and check those prerequisites in layout tests.
- Align CodeMeta and Zenodo metadata with package version 0.4.0.

## [0.4.0] - 2026-12-26

### Added

- Docxology public-repository standard surfaces: `docs/`, `docs/manuscript/`,
  `docs/api/`, `docs/guides/`, verification notes, citation metadata, tests/CI
  baseline, and version alignment.
