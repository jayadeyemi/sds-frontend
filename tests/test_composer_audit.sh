#!/bin/sh
set -eu

COMPOSER_IMAGE='sds-composer-audit:2.8.12'
OIDC_ROOT="$PWD/omeka/SDS_2_0/omekaS_v_4_1_1/modules/OIDC"

docker build \
  --file packaging/composer-audit.Dockerfile \
  --tag "$COMPOSER_IMAGE" \
  packaging

docker run --rm --read-only \
  --tmpfs /tmp:rw,nosuid,nodev,mode=1777 \
  --volume "$OIDC_ROOT:/app:ro" \
  --workdir /app \
  --env COMPOSER_ROOT_VERSION=1.0.0 \
  "$COMPOSER_IMAGE" audit --locked --no-interaction --no-ansi
