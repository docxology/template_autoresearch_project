## `infrastructure/docker/`

Docker assets for running the repository in a container.

This directory is a vendored snapshot of the `research-project-template` 5.3.0
platform assets inside a standalone project. The Compose build context (`../..`
from this directory) is the snapshot root (`_template_resources/`), not this
project checkout. The Dockerfile expects the platform dependency files at that
context root:

- `pyproject.toml`
- `uv.lock`
- `.python-version`
- `README.md` and `LICENSE` (read by the platform package build)

Those platform root files are not shipped in `_template_resources/`; the
snapshot carries only the shared `infrastructure/` package. Building the
vendored Compose file directly from a standalone checkout therefore stops at
the dependency-file `COPY` step.

### Reference-only use

Use these files as a reference for the platform's container definition. To run
Compose from the platform checkout, use `infrastructure/docker/` there.

### Materializing a standalone build

To build from this snapshot, materialize a complete platform context in a
temporary directory before invoking Compose (do not add platform metadata to
the project repository):

```bash
platform="$(mktemp -d)"
cp -R _template_resources/infrastructure "$platform/infrastructure"
cp /path/to/docxology/template/{pyproject.toml,uv.lock,.python-version,README.md,LICENSE} "$platform/"
cd "$platform"
docker compose -f infrastructure/docker/docker-compose.yml --profile dev build
```

Replace `/path/to/docxology/template` with a checkout of the template platform
at 5.3.0 (matching `tool.template.platform_version` in this project's
`pyproject.toml`).

The development image uses Python 3.14 and checksum-verified uv 0.13.12.
The materialized root `.python-version` is copied before dependency
installation so the container uses the repository's declared runtime. Verify an
actual container build and runtime before claiming operational acceptance.

### Start

See `docs/CLOUD_DEPLOY.md` in the template platform for the recommended usage
patterns.
