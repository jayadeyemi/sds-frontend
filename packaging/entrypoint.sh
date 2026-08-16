#!/bin/sh
set -eu

runtime_config="${OMEKA_RUNTIME_CONFIG_DIR:-/run/omeka}"
php /opt/sds-packaging/render-config.php "$runtime_config"

if [ "${1:-}" = "render-only" ]; then
  exit 0
fi

if [ "$#" -eq 0 ]; then
  set -- apache2-foreground
fi

exec "$@"

