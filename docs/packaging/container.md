# SDS frontend packaging candidate

This branch packages the frontend baseline
`cb924d5edd0867c8b3c3ad68d69870819a77d98b` on its bundled Omeka S 4.1.1
runtime. The four core substitutions and SDS theme named in `omeka/README.md`
are applied only in the image, after deterministic source-tree checksum checks.
Application PHP, module integration code, and themes remain unchanged. The
fork-owner-authorized security branch updates only Composer-managed OIDC HTTP
dependencies: Guzzle 7.15.3 and PSR-7 2.13.0 are locked together with the
regenerated vendor tree. Characterization tests require the lock and installed
metadata to agree.

The image runs Apache on port 8080 as UID/GID `10001:10001`. Mount writable
storage at `/var/lib/omeka/files`, a writable runtime directory at `/run/omeka`,
and `/tmp` as an `emptyDir` when using a read-only root filesystem.

Startup renders `database.ini` from `OMEKA_DB_USER`, `OMEKA_DB_PASSWORD`,
`OMEKA_DB_NAME`, `OMEKA_DB_HOST`, and `OMEKA_DB_PORT`. It renders
`local.config.php` from `OMEKA_OIDC_CLIENT_ID` and
`OMEKA_OIDC_CLIENT_SECRET`. Every value also supports a mutually exclusive
`_FILE` form for mounted Secrets. Both files are atomically installed with mode
`0600`, and values are never printed.

Run `make test`, `make image`, and `make test-container`. Override `IMAGE` to
select a local-registry tag. Deployment must use the resulting repository
digest, never the mutable build tag.
