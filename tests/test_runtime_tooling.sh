#!/bin/sh
set -eu

: "${IMAGE:?IMAGE must identify the production candidate image}"
: "${DEBUG_IMAGE:?DEBUG_IMAGE must identify the developer-only debug image}"

docker run --rm --entrypoint /bin/sh "$IMAGE" -eu -c '
  for tool in cc c++ gcc g++ make autoconf re2c pkg-config phpize php-config; do
    if command -v "$tool" >/dev/null 2>&1; then
      echo "production image contains forbidden build tool: $tool" >&2
      exit 1
    fi
  done
  if dpkg-query -W 2>/dev/null | cut -f1 | grep -Eq -- "(^|:).*-dev(:[^[:space:]]+)?$"; then
    echo "production image contains a development package" >&2
    dpkg-query -W 2>/dev/null | cut -f1 | grep -E -- "(^|:).*-dev(:[^[:space:]]+)?$" >&2
    exit 1
  fi
  test ! -e /usr/local/include/php
  test ! -e /usr/local/lib/php/build
'

test "$(docker image inspect "$DEBUG_IMAGE" --format '{{ index .Config.Labels "io.openstack-hub.sds.deployable" }}')" = false
test "$(docker image inspect "$DEBUG_IMAGE" --format '{{.Config.User}}')" = 10001:10001
docker run --rm --entrypoint /bin/sh "$DEBUG_IMAGE" -eu -c '
  for tool in cc c++ gcc g++ make autoconf re2c pkg-config; do
    command -v "$tool" >/dev/null
  done
'

echo 'production tooling absent and developer-only debug tooling present'
