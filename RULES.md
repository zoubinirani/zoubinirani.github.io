# RULES.md

Working notes for this repo: decisions we've made, gotchas we've hit, and the
reasoning behind them. Kept out of the published site via `exclude` in
`_config.yml` — edit freely, it never ships.

Last updated: 2026-12-09.

---

## 1. Stack and shape

- Jekyll static site published by **GitHub Pages** (`github-pages ~> 232` in the
  `Gemfile`). Only plugins on the GitHub Pages whitelist can be used; there is no
  custom build step.
- Plugins in use: `jekyll-feed`, `jekyll-seo-tag`, `jekyll-sitemap`,
  `jekyll-redirect-from`.
- No CSS framework, no build tooling. Everything is `assets/css/main.scss`, which
  Jekyll compiles to `assets/css/main.css`.
- JavaScript is small, inline, dependency-free, and lives in includes
  (`_includes/toc-script.html` plus the mobile nav toggle in
  `_layouts/default.html`). No npm.
- Layouts: `default` (sidebar + content + footer), `post` (article + TOC rail),
  `home` (hero bio + recent writing), `page` (plain page, emits no title of its
  own).
- Includes: `head.html`, `sidebar.html`, `toc.html`, `toc-script.html`,
  `tag-post-list.html`, `reading-time.html`.
- One helper script: `scripts/build-llms.py` (see the llms.txt section).

## 2. Build and preview

- `make serve` → `bundle exec ruby -S jekyll serve --livereload`
- `make build` → Jekyll build **then `make llms`**, which regenerates `llms.txt`
  from `_site`. A build without that step leaves `llms.txt` stale.
- `make llms` → `python3 scripts/build-llms.py` on its own
- `make clean` → removes `_site` (run before a verification build)

**Why `ruby -S`:** the gem binstubs in `~/gems/bin` once carried a stale
`#!/usr/bin/env ruby3.2` shebang after a system Ruby upgrade, which broke
`bundle exec jekyll` outright. `ruby -S jekyll` runs the binstub through the
current interpreter and ignores the shebang, so it survives Ruby upgrades.

**Livereload flakiness:** `make serve` can die with `no acceptor (port is in use)`
when port 35729 still has TIME_WAIT sockets from a previous run. Fall back to
`bundle exec ruby -S jekyll serve` (no `--livereload`) or use a different
`--port`.

## 3. URLs, hosts, and time

- Canonical host is **www**: `url: "https://www.zoubinirani.com"`. The apex
  `zoubinirani.com` 301s to www at the DNS/CDN layer — a single hop, verified.
  Every `<link rel="canonical">` is generated from `site.url`, so **changing
  `url:` changes every canonical and every feed/og URL**. Don't touch it without
  a redirect plan.
- `timezone: America/Toronto` is pinned. GitHub Pages otherwise builds in UTC,
  which silently shifted three post permalinks by a day (23:30 -0400 rolls over
  to the next day in UTC). Local builds and Pages now agree.
  **Consequence:** posts dated in the evening use their Toronto date in the URL.
- **Post `date:` front matter is written as an explicit UTC instant**, for
  example `date: 2026-07-26 22:00:00 UTC` for a post that reads 18:00 ET. The
  site timezone converts it for display, `<time datetime>`, the sitemap and the
  feed, so DST is applied per date by tzdata rather than by a hand-written
  offset.
  - **Never write a date with no offset** (`2026-07-26 18:00:00`). Jekyll
    resolves naive dates against the *build machine's* clock, not
    `site.timezone`. Verified: it shifted every post 4 hours earlier locally.
    That is the same class of bug as the original UTC/EDT permalink drift.
  - **Never write `-04:00` / `-05:00` by hand.** A fixed offset is only correct
    for one half of the year, and the two that existed drifted from the UTC
    convention once. (They were correct for their dates, but nothing enforced
    that.)
  - **RFC 9557's bracketed zone is not supported**: Ruby's date parsing ignores
    or rejects `2026-07-26T18:00:00-04:00[America/Toronto]`. Don't use it.
  - Converting ET to UTC: subtract 4 hours in summer (EDT), 5 in winter (EST).
    A late-evening ET post can therefore carry the *next* day's UTC date while
    still publishing under the Toronto date; that is expected.
- **`last_modified_at` is manual upkeep.** `jekyll-seo-tag` uses it for the
  JSON-LD `dateModified` (falling back to `date`), so without it every edit looks
  unpublished to crawlers. Update it (in UTC) whenever a post's content actually
  changes. `jekyll-last-modified-at` would automate this but is not on the GitHub
  Pages whitelist.
- If a time ever appears in prose, write **ET** (Eastern Time), never EST or
  EDT. Right now the site prints dates only, with no clock times, so this does
  not arise.
- `baseurl: ""` — the site is served from the domain root.

## 3b. llms.txt

- `/llms.txt` is a plain-Markdown summary for LLM agents: a one-paragraph bio,
  every post with its description, key pages, the five tag pages, feed and
  contact links.
- **It is generated, never hand-edited.** `scripts/build-llms.py` reads `_site`
  and pulls titles, canonical URLs and `description:` values from the built HTML,
  so it cannot drift from what is published. `make build` runs it automatically;
  `make llms` runs it alone.
- **It must be committed.** GitHub Pages builds with Jekyll only, so nothing
  regenerates it server-side. Editing or adding a post and pushing without a
  build-and-commit leaves `llms.txt` describing the old site.
- If `_site` is missing the script exits with an error rather than writing an
  empty file, and it refuses to write zero posts.
- It is intentionally **not** in `sitemap.xml`: jekyll-sitemap only adds HTML and
  PDF. That is correct for a machine-readable file.
- Tag labels come from each tag page's own `<title>` (`tags/ai.html` says
  `title: "AI"`), so there is no separate mapping to maintain in the script.
  Display names live in exactly two places: the tag page front matter and the
  `case` switch in `tags.md` that fixes initialisms on the hub.
- **URLs are normalised to the production origin.** A `jekyll serve` build
  rewrites every canonical to `http://localhost:PORT/...`, so the script strips
  scheme and host and re-prefixes `https://www.zoubinirani.com`. Verified by
  running it against a serve-built `_site`: 0 localhost URLs, 16 production.
- It writes **both** the repo copy and `_site/llms.txt`, because Jekyll copies
  the repo file into the build before the script runs and local previews would
  otherwise serve the previous version.

## 4. Redirects

Use **`jekyll-redirect-from`**, not hand-written redirect pages. Add front matter
to the real destination:

```yaml
redirect_from: /writing/2026/07/27/death-by-process/
```

or a list. The plugin generates a stub at the old path with a JS redirect, a
`<meta http-equiv="refresh">`, a canonical to the new URL, and `noindex`, and
`jekyll-sitemap` leaves those stubs out. It also emits `redirects.json` at the
site root, which is a normal plugin artefact.

Current redirects:

| old path | lands on |
|---|---|
| `/about/` | `/` (index.html, via `redirect_from`) |
| `/writing/2026/07/27/data-space-hiring-difficult/` | `/writing/2026/07/26/...` |
| `/writing/2026/08/07/ai-helps-you-do-more-with-less/` | `/writing/2026/08/06/...` |
| `/writing/2026/08/17/death-by-process/` | `/writing/2026/08/16/...` |

HTML `<meta name="robots" content="noindex">` and meta-refresh are soft
redirects; a true 301 would need a Cloudflare rule. This is fine, not ideal.

## 5. SEO metadata

- **Descriptions are owned by jekyll-seo-tag; the `<title>` is owned by us.**
  - `_includes/head.html` must contain **no** `<meta name="description">`: the
    plugin emits that plus `og:`, `twitter:`, robots and JSON-LD. A hand-written
    copy duplicated it, and being first in source order, it was the one crawlers
    read.
  - The `<title>` *is* written by hand, in **`Name | Content`** order:
    `<title>{{ site.title }} | {{ page.title | default: site.description }}</title>`.
    jekyll-seo-tag hardcodes the opposite (`Page | Site`, via `TITLE_SEPARATOR`
    in the gem) with no option to flip it, so the plugin's title is suppressed
    with **`{% seo title=false %}`** — the tag argument sets `@text`, which makes
    `Drop#title?` false. Everything else the plugin emits is unaffected.
  - Do **not** remove the `title=false` argument or you get two `<title>` tags
    again, with the plugin's order winning.
- Configure the tag through `_config.yml`, not extra markup:
  - `author:` becomes the JSON-LD `Person` author. **Article structured data is
    much weaker without it**; it was missing until late.
  - `social.links:` becomes JSON-LD `sameAs` on the homepage.
  - `image:` goes in front-matter defaults (see below).
- `<meta name="robots" content="max-image-preview:large">` is set by hand in
  `head.html` because seo-tag emits no robots meta; this allows full-size image
  previews in results. Keep it to one per page.
- **When grepping the built HTML for a tag, strip HTML comments first.** Searching
  for `<title>` or `<meta name="description">` matches the wording inside the
  explanatory comments in `head.html` and invents duplicates that are not there.
- **Never put Liquid tags inside HTML comments.** Liquid executes them. Worse,
  the emitted output can contain `-->`, which *closes the comment early* and
  spills the remaining comment text onto the visible page. This has now happened
  twice, once with the bare seo tag and once with `title=false`; each time it also
  duplicated canonical, og, description and JSON-LD. Comments in `head.html` must
  describe liquid, never contain it. Verify with a build: every page should have
  exactly one `<title>`, one canonical and one SEO block, and no comment text in
  the visible body.
- Per-post `description:` front matter is the supported way to control SEO and
  share copy. Target **120–160 characters** (Google truncates past ~160).
- `jekyll-feed` uses `post.description` as the RSS `<summary>`, so descriptions
  also shape what subscribers see.
- Social image: set through **front-matter defaults**, not a site key —
  `jekyll-seo-tag`'s `ImageDrop` reads `page["image"]` and ignores `site.image`:

  ```yaml
  defaults:
    - scope:
        path: ""
      values:
        image: /assets/photo.jpeg
  ```

- `<link rel="alternate" type="application/atom+xml">` comes from
  `{% feed_meta %}`. The feed is **Atom**, so its type is `atom+xml`, not
  `rss+xml`.

## 6. Crawlability

- `robots.txt` is a Jekyll page (has front matter) so it can use
  `{{ site.url }}`; it allows everything and points at the sitemap.
- `sitemap.xml` currently lists **15 URLs**: 5 posts, 5 tag landing pages, `/`,
  `/writing/`, `/tags/`, `/resume/`, and the resume PDF. Redirect stubs are
  excluded automatically. `llms.txt` is not a page, so it is absent by design.
- The resume PDF's `lastmod` is the *build* time, not the file's modification
  time, so it looks refreshed on every deploy. Harmless but noisy.
- `/sitemap.xml` and `/robots.txt` both return 200 with correct content types,
  including to `curl`, `python-requests`, generic crawler UAs and Googlebot.
  Cloudflare is **not** challenging non-browser fetches. If an external audit
  reports these as unreachable, suspect the audit's UA or that it didn't follow
  the apex 301 — verify with `curl -I` before changing anything.
- Some repo files are intentionally published (`LICENSE` is linked from the
  footer, `Makefile`, `README.md`). Jekyll's default `exclude` list is restated
  in `_config.yml` so that adding `RULES.md` did not start publishing `Gemfile`,
  `node_modules` or `vendor`.

## 7. Writing style

- **No em dashes or en dashes.** Use commas, colons, or a new sentence. This is
  the one rule that must never be broken in visible copy.
- First person, contractions ("I'm", "don't"), short declarative sentences.
- Title case for post titles, sentence case for headings.
- Tagline (`site.description`): `Systems, engineering, data` — no trailing
  period. Sized `1.15rem` in the rail, `0.95rem` in the mobile header.
- Code blocks and snippets are MIT; prose is CC BY-NC 4.0 (stated in the footer).

## 8. Tags

A closed vocabulary. Keep it to a handful of reusable buckets; one tag per idea,
never near-duplicates (`ai` + `llm`, `data` + `data-engineering`).

Current set (5): `ai` (2 posts), `data-platforms` (2),
`engineering-leadership` (3), `finops` (1), `hiring` (1).
Display names: the hub capitalises the slug, then a `case` switch fixes
initialisms (`ai` to **AI**, `finops` to **FinOps**). Tag page `title:` front
matter is the other place a display name lives, so change both when renaming.

- The tag string **is** the URL fragment: `/tags/#<slugified tag>`. Renaming a
  tag orphans any shared links to the old fragment (fragments cannot redirect).
  `data-platform` → `data-platforms` already did this once.
- `/tags/` is an index of links; **each tag has its own page** at
  `/tags/<slug>/` (for example `/tags/finops/`). Those pages exist as one thin
  file per tag in `tags/*.html`, each three lines of front matter plus
  `{% include tag-post-list.html %}`. The include filters `site.tags[page.tag]`.
  - **Adding a new tag requires adding `tags/<slug>.html` too.** Otherwise the
    hub links somewhere that does not exist. Jekyll has no dynamic routes and
    GitHub Pages allows no generator plugin, so this is manual.
  - `.tag-index li` keeps `id="<slug>"`, so old `/tags/#<slug>` fragment links
    still land on the right row.
  - Post badges and `/writing/` badges link to the tag pages, not to fragments.
- There is no lint for this. A typo silently creates a sixth tag page that does
  not exist.

## 8b. Cross-linking between posts

Use Jekyll's `post_url` tag, never a hardcoded path:

```markdown
[process slowing teams down without solving the root problem]({% post_url 2026-08-16-death-by-process %})
```

- The tag takes the post's **filename without `.md`** and resolves to whatever
  the permalink actually is, so it survives slug, date and timezone changes.
- It **fails the build** if that post is renamed or deleted, which is the point:
  a broken cross-reference is caught before deploy, unlike a hardcoded URL that
  silently 404s.
- A hardcoded `/writing/2026/08/16/death-by-process/` renders identically today,
  which is why this matters only later. Use the tag anyway.
- Link on the phrase that carries the meaning ("process slowing teams down"),
  not on "click here" or a bare post title. One link per idea is enough; don't
  link every mention.
- Cross-links work in both directions. When post A references post B, it is
  usually worth adding the returning link in B.

## 9. Images

- **Change the file, not just the CSS**, when you want a different crop or zoom:
  the browser shouldn't download pixels it never shows.
- Keep **originals in `_source/`** (gitignored). Jekyll ignores `_`-prefixed
  directories, so nothing there is ever published.
- Export at roughly **2× the largest display width** (retina). JPEG q78–82,
  progressive and optimized, or WebP when bytes matter. The profile photo went
  from 2.37 MB to 68 KB this way.
- **`width`/`height` attributes must match the file's real aspect ratio.**
  Mismatched attributes reserve the wrong box and cause a visible layout shift
  when the image lands (target CLS = 0).
- Decorative images use `alt=""`. If an image contains words, put them in `alt`.
- **Never crop blind.** A 51% top crop once removed the subject's head. Check the
  composition first (luminance/texture analysis, or ask) and note that vertical
  cropping does not make a subject *larger* — that needs a horizontal crop or a
  wider display.

## 10. Article navigation (table of contents)

- `_includes/toc.html` builds the outline server-side by splitting the rendered
  post HTML on `<h2 id="` and `<h3 id="`. kramdown supplies stable heading ids,
  so no plugin is needed. Posts with fewer than 3 h2 sections get no TOC.
- Presentation: a **sticky rail** at `> 1200px` and a **pinned collapsible bar**
  at `<= 1200px` that names the current section. The rail width is
  `--rail-width: clamp(240px, 20vw, 300px)` declared on `:root` (so `.post-nav`,
  a sibling of `.post-layout`, can match it). **The 240px floor matters:**
  zooming in shrinks the CSS viewport, and a purely `vw` width shrinks with it
  exactly when the type is largest. With the floor the rail holds ~30% of the
  column at every width instead of collapsing to a cramped strip.
- **`position: sticky` only travels inside its parent's box.** Putting it on the
  bar (inside a bar-height parent) or on a grid item (its grid area is
  item-height) silently does nothing. The bar works because `<= 1200px` switches
  `.post-layout` to `flex-direction: column`, so the containing block is the
  whole layout.
- **In that column-flex mode the bar needs `align-self: stretch`.** `.post-layout`
  carries `align-items: start`, which in a column flex container stops children
  stretching across the cross axis. Without the override the bar sized itself to
  its own label text, so it was 94px wide at the top of the page and widened as
  the "current section" name changed while scrolling, and the dropdown panel
  inherited that width.
- Jump offsets: `scroll-margin-top: 1.5rem` (rail) and `4.5rem` (bar). The
  script reads the computed value rather than hardcoding it.
- Current section is tracked by a rAF-throttled scroll calculation (last heading
  whose top passed the bar), not an IntersectionObserver band — the band left the
  label blank whenever no heading fell inside it. State is `aria-current="location"`.
- With JS disabled the desktop rail still works (markup ships `open`); mobile
  shows the outline expanded, which is accepted.
- The bar's summary is a **non-interactive label on desktop** (`pointer-events:
  none`, `tabindex="-1"`) but must be `pointer-events: auto` in the bar
  breakpoint — forgetting that made the whole mobile bar untappable while still
  passing JS-state tests. **Test taps with real click events, not
  `element.open = true`.**

## 11. 404 page

- `404.html` is `.html`, so **Jekyll never runs Markdown on it**. An earlier
  `[Head back home](/)` shipped as literal text. Use real `<a>` tags.
- Content, in order: `404` label, "Tofu not found (sort of 🐶)", the subtext
  "The link may be broken, or the page may have moved. Tofu couldn't find it
  either.", the dog photo (`assets/404.jpeg`, 1216×544, displayed at 520px), a
  primary button home, and "or browse all writing →" (only "browse all writing"
  is the link; "or" stays muted).
- The photo's `width`/`height` attributes must match the file's real aspect or the
  page shifts when the image lands.
- Decorative emoji go in `aria-hidden="true"` spans so screen readers don't read
  them mid-heading.

## 12. Accessibility and typography

- **Layout tokens live on `:root`** so they cannot drift: `--sidebar-width: 240px`
  (used by both the fixed `.sidebar` and `.content`'s `margin-left`; they were
  two independent `260px` literals before) and `--rail-width` for the TOC.
- Sidebar type: `.sidebar-title` (`Zoubin Irani`) is `1.8rem`, the tagline is
  `1.15rem`, mobile header `1.2rem` / `0.95rem`.
- Sidebar palette (dark grey, not black): background `#1c1c1c`, name `#fff`,
  base text `#dbdbdb`, tagline `#cdcdcd`, nav links `#c4c4c4`, social icon
  `#b5b5b5`. Hover and active states are `#fff`. Lightening the background costs
  contrast on the muted greys, so re-check with the ratios in section 12 rather
  than eyeballing: at `#1c1c1c` the dimmest (social) is 8.3:1. At 240px the sidebar has 192px
  of inner width and the name measures ~154px, so there is roughly one more
  notch of headroom before it wraps.
- Touch targets: **at least 44×44px**, with ~16–20px between adjacent controls.
  The mobile header hamburger and GitHub icon were 38×37 and 20×28 with an 8px
  gap; both are now 44×44 with a 20px gap.
- Links: `text-underline-offset: 0.25em`, `text-decoration-skip-ink` left at the
  browser default. No `text-decoration: none` on body links, no fake
  `border-bottom` underlines.
  **Why 0.25em:** Roboto's `y`/`g`/`p`/`q` descend 0.21em and `j` 0.22em. At
  0.2em the rule sits *inside* the descender, so skip-ink breaks it around those
  letters. 0.25em (4px at 16px) clears them by ~0.6px, which is enough to keep
  the rule continuous without the gap looking detached. Any future "the
  underline is broken" or "the gap is too big" report is this same arithmetic.
- Never remove focus outlines.
- `prefers-reduced-motion` is honoured for smooth scrolling and the TOC chevron.

## 13. Verification workflow

- Always `make clean && make build` and confirm the pages you touched exist in
  `_site` before reporting success.
- **A running `make serve` owns `_site`.** It watches files and rebuilds
  continuously, and a serve build rewrites canonicals to `http://localhost:4000`,
  so verification builds get clobbered mid-flight and greps can see files appear
  and vanish between commands. Either stop the dev server before verifying, or
  read results in the same command that builds. This has already caused two false
  negatives and one false "canonical is wrong" scare.
- For anything interactive or responsive, drive a real browser. Headless Chrome
  over the DevTools protocol works well here:
  `google-chrome --headless=new --remote-debugging-port=9222`, then evaluate
  expressions over a WebSocket. It caught the sticky-parent bug, the untappable
  mobile bar, and CLS regressions that source reading missed.
- Measure rather than assume: tap-target sizes, computed colours, `scrollY`
  before/after, `performance.getEntriesByType('layout-shift')` for CLS.
- **Sandbox gotchas that have bitten repeatedly:**
  - `/tmp` is ephemeral per command — write scratch files and read them in the
    same command, or pipe instead.
  - `pkill -f <pattern>` / `grep <pattern> | kill` can match the shell's *own*
    command line and kill the wrapper before it finishes. Kill by PID from a
    file, or use a bracket-escaped pattern that can't match itself.
  - Background servers do not survive between commands; start one in the same
    command that uses it.

## 14. Git hygiene

- Preview screenshots and scratch artefacts (`tmp-preview-*.png`) are never
  committed; delete them after review.
- `_source/` is gitignored (unpublished image originals).
- **`llms.txt` is a build artefact that lives in git.** Run `make build` and
  commit the regenerated file whenever posts or tag pages change, otherwise the
  committed copy describes an older site.
- Commits go through the site owner — never commit or push without being asked.
- After deploying, **purge the Cloudflare cache** when CSS or images changed:
  assets carry `cache-control: max-age=14400` (4 hours) while HTML is 600s, so a
  stale stylesheet can be served against fresh markup. That mix once showed the
  cut-off photo with the new layout.

## 15. Open items

Done already, for reference: tag landing pages at `/tags/<tag>/`, `author` and
`social.links` for JSON-LD, `max-image-preview:large`, per-post
`last_modified_at`, UTC `date:` values, internal cross-links between posts,
`llms.txt`, generation-wide `Name | Content` titles, and the RSS link in the
footer.

Known accepted trade-off: **`/resume/` is thin again** (about 30 visible words,
one line plus the download button). It is an HTML page, in the sitemap, with no
`noindex`, so it is eligible, but likely to be judged thin. The PDF is indexed
separately. Revisit only if the page itself needs to rank.

Still open:

- **Real 301s at Cloudflare** for `/about/` and the three old UTC-dated post URLs.
  What ships today are jekyll-redirect-from soft redirects: HTTP **200** with a
  meta refresh, canonical and `noindex`. GitHub Pages cannot emit an HTTP 301, so
  this is a Cloudflare Single Redirect / Redirect Rules job.
- **Search Console**: submit `sitemap.xml` and request indexing for the older
  posts. The sitemap itself verifies clean (10 URLs, all 200, self-canonical, no
  `noindex`), so this is purely an account action.
- "Cloud data platforms are expensive" description is 174 characters (target
  ≤160 for SERP display).
- `finops` was dropped from "Creating this blog cost $0.10" during a retag,
  leaving that post tagged only `ai`.
- Optional: a proper 1200×630 OG card instead of the profile photo.
- Optional: exclude `assets/ZoubinIrani_Resume.pdf` from the sitemap, whose
  `lastmod` is the build time rather than the file's real modification date, so
  it looks freshly updated on every deploy.
