# OpenStack Hub packaging candidate instructions

This branch is a security-remediation candidate rooted at the selected upstream
SDS frontend baseline. Preserve Omeka/SDS behavior and history while allowing
reviewed dependency-only security updates requested by the fork owner.

- Never modify application PHP, theme, or module behavior below `omeka/`.
- Dependency remediation may update only the OIDC module's `composer.json`,
  `composer.lock`, and Composer-managed `vendor/` tree. Require Composer audit,
  syntax/characterization tests, and an image scan for every such change.
- Packaging changes are limited to `AGENTS.md`, `.dockerignore`, `Dockerfile`,
  `Makefile`, `docs/packaging/`, `packaging/`, and `tests/`.
- Keep database, OIDC, and other credentials out of Git and container layers.
- Apply only the substitutions documented by `omeka/README.md`, validate their
  source and destination checksums, and perform them in the image build.
- Render `database.ini` and `local.config.php` into runtime writable storage;
  do not mutate the source checkout or bake rendered configuration into images.
- Keep thumbnail decoder policy immutable in `packaging/imagemagick-policy.xml`.
  Any future media addition must pin patched decoder libraries, update the
  policy in Git, require the Omeka administrator to update the site's MIME and
  extension lists, add valid and malformed fixtures, and rebuild, scan, sign,
  verify, and publish a new immutable image digest. Never expose decoder
  activation through an environment variable, ConfigMap, or writable mount.
- Run `make test` before every commit. Container handover additionally requires
  `make test-container` and the OpenStack Hub candidate validator.
- Commits on `agent/security-clean-images` are fork-owner-authorized candidate
  evidence. Push only tested commits to `jayadeyemi/sds-frontend`; do not push
  to either upstream repository or describe the branch as a release.
