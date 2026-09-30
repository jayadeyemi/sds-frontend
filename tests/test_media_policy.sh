#!/bin/sh
set -eu

: "${IMAGE:?IMAGE must identify the built candidate image}"

docker run --rm --read-only \
  --tmpfs /tmp:rw,uid=10001,gid=10001,mode=0700 \
  --volume "$PWD/tests/media_policy_fixture.sh:/opt/test-media-policy.sh:ro" \
  --entrypoint /bin/sh \
  "$IMAGE" /opt/test-media-policy.sh
