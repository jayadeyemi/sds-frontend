#!/bin/sh
set -eu

: "${IMAGE:?IMAGE must identify the built candidate image}"

docker run --rm --read-only \
  --tmpfs /tmp:rw,uid=10001,gid=10001,mode=0700 \
  --tmpfs /run/omeka:rw,uid=10001,gid=10001,mode=0700 \
  --tmpfs /var/lib/omeka/files:rw,uid=10001,gid=10001,mode=0750 \
  -e OMEKA_DB_USER=synthetic-user \
  -e OMEKA_DB_PASSWORD=synthetic-password \
  -e OMEKA_DB_NAME=synthetic-database \
  -e OMEKA_DB_HOST=mysql \
  -e OMEKA_DB_PORT=3306 \
  -e OMEKA_OIDC_CLIENT_ID=synthetic-client \
  -e OMEKA_OIDC_CLIENT_SECRET="synthetic'client-secret" \
  --entrypoint /bin/sh \
  "$IMAGE" -eu -c '
    /opt/sds-packaging/entrypoint.sh render-only
    test "$(stat -c %a /run/omeka/database.ini)" = 600
    test "$(stat -c %a /run/omeka/local.config.php)" = 600
    grep -Fq synthetic-password /run/omeka/database.ini
    grep -Fq client-secret /run/omeka/local.config.php
    php -l /run/omeka/local.config.php >/dev/null
    apache2-foreground -t
    test -L /var/www/html/config/database.ini
    test -L /var/www/html/config/local.config.php
    test -L /var/www/html/files
    actual="$(sha256sum /var/www/html/application/config/module.config.php)"
    case "$actual" in
      8660221891f6049ff772feab9a4ed2ab93076b78f0eba80614dca8ae9e4e622b*) ;;
      *) exit 1 ;;
    esac
  '

IMAGE="$IMAGE" sh "$(dirname "$0")/test_media_policy.sh"
IMAGE="$IMAGE" DEBUG_IMAGE="$DEBUG_IMAGE" sh "$(dirname "$0")/test_runtime_tooling.sh"
IMAGE="$IMAGE" sh "$(dirname "$0")/test_xml_security.sh"
IMAGE="$IMAGE" python3 "$(dirname "$0")/test_oidc_https.py"
sh "$(dirname "$0")/test_composer_audit.sh"
