# japan-ir-index
Japan IR Index — Japanese and English corporate disclosure research frontend.

## History rewritten on 12 Dec 2026: clone this repository again

The old site packages were removed from every commit, so all commit hashes changed. A copy cloned before
12 Dec 2026 cannot pull or push: delete it and clone again. Do not push from an old copy (it would bring the
removed history back).

## Publishing the site package (since 11 Dec 2026)

The site package `japan-ir-pages-source.zip` is no longer kept in this repository: it was growing the
history by about 50 MB on every publish. Each version is now a GitHub Release asset, and `site-package.json`
names the one that is live (release tag, asset name, SHA-256, size). A push that changes `site-package.json`
deploys that package.

- **Publish a new package:** `tools/publish_package.sh path/to/japan-ir-pages-source.zip "What changed"`.
  It creates the release, updates `site-package.json` and commits and pushes with the site's neutral author.
- **Change something inside the package:** download the live one first,
  `gh release download "$(python3 -c "import json;print(json.load(open('site-package.json'))['tag'])")" -p japan-ir-pages-source.zip`,
  edit it, then publish it with the script above. Do not commit a zip to this repository.
- **Roll back:** set `site-package.json` back to an earlier release (its tag, sha256 and bytes are in that
  release) and push.
- `editorial/` stories are unchanged: commit them as before.
# Language selection

The packaged frontend selects Japanese or English at the neutral homepage from browser
preferences, remembering explicit choices made through the header language switch.
Direct language links remain in their requested edition. The build and packaging hooks
are maintained on the source repository's `claude/japan-ir-continuation-gj9jmm` branch.

## Publishing a story

Whenever a story is published, add it to the Japanese and English article archives
and feeds with its publication date and edition-specific link. The Pages build uses
each feed to show the four newest stories on the corresponding homepage, including
the featured story. Before uploading the site, it checks that every story under
each edition’s insights directory appears in its archive and feed.

## Article publication times

Set each edition’s `<meta property="article:published_time" content="2026-12-29T12:38:59+09:00">` to its own original publication time, including the UTC offset. Its date in Japan must match the story date. Keep that time unchanged when editing and update `article:modified_time` separately. The build orders both insight feeds by publication time, preserves existing GUIDs and checks the final feeds before deployment. Legacy pages through December 20, 2026 may have only a date.
