#!/bin/sh
set -eu

: "${IMAGE:?IMAGE must identify the production candidate image}"

docker run --rm --read-only \
  --tmpfs /tmp:rw,uid=10001,gid=10001,mode=0700 \
  --volume "$PWD/tests/xml_security_fixture.php:/opt/xml-security-fixture.php:ro" \
  --entrypoint /usr/local/bin/php \
  "$IMAGE" /opt/xml-security-fixture.php
