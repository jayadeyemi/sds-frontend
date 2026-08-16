#!/bin/sh
set -eu

core_source="${1:?core source directory required}"
theme_source="${2:?theme source directory required}"
omeka_root="${3:?Omeka destination required}"

tree_digest() {
  tar -C "$1" --sort=name --mtime=@0 --owner=0 --group=0 --numeric-owner -cf - . \
    | sha256sum \
    | awk '{print $1}'
}

test "$(tree_digest "$core_source")" = "85e05f5afc5d951524d63abdefe9d3003908c44cdcf781aa806af1b5a49dbf66"
test "$(tree_digest "$theme_source")" = "2ec68e89d7d62b5328619119c67a78993a37681f73314d9173a03dcad54e59b2"

for relative in \
  application/config/module.config.php \
  application/src/Service/ViewHelper/MyDatabaseHelperFactory.php \
  application/src/Site/BlockLayout/MyDownloadsBlock.php \
  application/src/View/Helper/MyDatabaseHelper.php
do
  install -D -m 0644 "$core_source/$relative" "$omeka_root/$relative"
done

rm -rf "$omeka_root/themes/SDS_theme"
cp -a "$theme_source" "$omeka_root/themes/SDS_theme"

