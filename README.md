# Railthump · 쿵쿵 광차

`railthump.ipe.rest` — the intro site for the mobile game **Railthump / 쿵쿵 광차**
(ipe Studio). It serves twelve languages (`en ko ja zh-Hant es pt-BR fr de id th vi tr`)
across a home page, a play page, a journal, and short privacy/terms notice pages, all
generated into `public/`. Until the design pass lands, the home art is a font-free SVG
placeholder.

```sh
python3 scripts/kit_lock.py sync --kit ~/Developer/ipe_web_kit   # once: install kit v0.10.0 into vendor/
python3 scripts/build_site.py                                    # regenerate public/
scripts/check.sh                                                 # green gate: lock → tests → build --check → geocheck
python3 -m http.server --bind 127.0.0.1 --directory public 8000  # preview at http://127.0.0.1:8000/
```

The private `ipe_web_kit` is not committed — only `vendor/ipe_web_kit.lock` (tag, commit,
manifest hash) is. `scripts/kit_lock.py check` verifies the vendored copy matches the lock.

`content/journal/` is empty on purpose. A draft is published only when the kit's journal
gate (`ipe_web_kit.journal`) sees all twelve editions plus an Iris copy review and date;
unreviewed drafts never reach the site.

The game is unreleased, so the site shows a **coming soon** state and no store links.
The privacy and terms pages are short notices that link to ipe's company-wide documents
(Korean to `ipe.rest/ko/legal/…`, all other languages to `ipe.rest/en/legal/…`).

## GitHub Pages

`public/` is a committed static artifact. Pages deploys through
`.github/workflows/pages.yml`, which runs **manually** (`workflow_dispatch`) and uploads
the committed `public/`. The custom domain is set by `public/CNAME`; the workflow needs
no secrets and does not touch the private kit.

```sh
gh workflow run pages.yml -R blessu76/railthump-rest --ref main
```

Note: deployment from CI is out of this task's scope — the room lead runs Pages.
