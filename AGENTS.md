# OpenStack Hub packaging candidate instructions

This branch is a packaging-only candidate rooted at the locked upstream SDS
frontend baseline. Preserve upstream Omeka/SDS behavior and history.

- Never modify files below `omeka/`.
- Packaging changes are limited to `AGENTS.md`, `.dockerignore`, `Dockerfile`,
  `Makefile`, `docs/packaging/`, `packaging/`, and `tests/`.
- Keep database, OIDC, and other credentials out of Git and container layers.
- Apply only the substitutions documented by `omeka/README.md`, validate their
  source and destination checksums, and perform them in the image build.
- Render `database.ini` and `local.config.php` into runtime writable storage;
  do not mutate the source checkout or bake rendered configuration into images.
- Run `make test` before every commit. Container handover additionally requires
  `make test-container` and the OpenStack Hub candidate validator.
- Commits on `packaging/openstack-hub-v1` are unpublished candidate evidence.
  Do not push, rewrite history, or describe them as approved fork commits.

