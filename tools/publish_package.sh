#!/usr/bin/env bash
# Publish a site package: upload it as a GitHub Release asset, point site-package.json at it, commit and push.
# Usage: tools/publish_package.sh path/to/japan-ir-pages-source.zip "What changed"
set -euo pipefail
ZIP=$1; MSG=$2
REPO=joechangaloha-sys/japan-ir-index
ASSET=japan-ir-pages-source.zip
cd "$(git rev-parse --show-toplevel)"
git pull -q --ff-only
TAG="site-$(date -u +%Y%m%d-%H%M%S)"
SHA=$(shasum -a 256 "$ZIP" | cut -d' ' -f1)
BYTES=$(wc -c < "$ZIP" | tr -d ' ')
TMP=$(mktemp -d); cp "$ZIP" "$TMP/$ASSET"
gh release create "$TAG" "$TMP/$ASSET" -R "$REPO" --title "$TAG" --notes "$MSG" --latest=false
rm -rf "$TMP"
printf '{\n  "tag": "%s",\n  "asset": "%s",\n  "sha256": "%s",\n  "bytes": %s\n}\n' "$TAG" "$ASSET" "$SHA" "$BYTES" > site-package.json
git add site-package.json
git -c user.name="Japan IR Index" -c user.email="307204934+joechangaloha-sys@users.noreply.github.com" commit -q -m "$MSG" -m "Site package: release $TAG (sha256 $SHA)"
git push -q origin HEAD
echo "published $TAG ($BYTES bytes); the Pages workflow deploys it"
