# Arroyo Church website — project guide

Maintainers + Claude Code: read this before changing anything. The live site is
**arroyochurch.com** (Squarespace 7.1). This repo drives the custom design, the
two on-site forms, and the weekly sermon→blog automation.

## What this is
The home page is a single rich scroll experience implemented as **one injected
file**: `squarespace/footer-injection.html` (HTML + CSS + JS). Its JavaScript
builds every home section at runtime and injects it into the live Squarespace
page via **Footer Code Injection**. Editing that file + re-deploying it (see
below) is how ~all visual/site changes happen.

## Load for this task
Read the row that matches your task — open ONLY those files, skip the rest. Don't load the whole repo.

| Task | Read | Skip | Skills |
|---|---|---|---|
| Make a visual/site change (most changes) | `squarespace/footer-injection.html` + the **► Deploying a site change** section below | `scripts/`, `data/`, `.source_pages/`, `assets/` | — |
| Go live / apply the reskin on the live site | `squarespace/GO-LIVE-RUNBOOK.md` + `squarespace/custom-css.css` | `BUILD_PLAN.md`, `IMPLEMENTATION_GUIDE.md`, `scripts/` | — |
| Fix the Join-a-Group form (→ Planning Center) | `squarespace/arroyo-connect-worker.js` (field map in its header) | `footer-injection.html` build code, `data/` | — |
| Review / publish the weekly sermon blog | `blog-drafts/` (latest `.html`) + the **Weekly blog** integration note below | `scripts/generate_blog.py` internals, `footer-injection.html` | `/log-decision` |
| Write the weekly YouTube description | `thumbnails/COPY-PROMPT.md` (standard blocks, incl. SERMON NOTES) + the week's `blog-drafts/*.json` (`notesUrl`) | `scripts/`, `footer-injection.html` | — |
| Edit a standalone SEO page (/about, /team, etc.) | `.source_pages/arroyo_<page>.html` (reference) + **Do NOT touch / SEO guardrails** below | `footer-injection.html`, `scripts/` | — |
| Sermon notes web page (links.arroyochurch.com/notes/, arroyochurch.com/sermon-notes) | `scripts/sermon_notes_sync.py` (`build_outline`, `publish_web`; publishes `data/sermon-notes/` from its own clone, public Sun 06:45 PT) + `../arroyo-link/notes/index.html` (the page) | `footer-injection.html` build code, `blog-drafts/` | — |
| Edit connect groups (names, times, descriptions, sign-up) | `data/groups.json` (the ONE list: /connect cards + every group picker; push = live in ~10 min, no Squarespace paste). Adding a group also needs a Planning Center form option (form 1206123) + its id in the Worker's `GROUP_OPTIONS` and the footer's `AC_WORKER_GROUPS`, then `npx wrangler deploy` | `scripts/`, `blog-drafts/` | — |
| Events (arroyochurch.com/events + home "Coming up" strip) | `scripts/sync-events.mjs` (+ `test-sync-events.mjs`) and `.github/workflows/sync-events.yml`: every 30 min copies Church Center-public Planning Center events to `data/events.json` (PAT in GitHub secrets `PC_EVENTS_APP_ID` / `PC_EVENTS_SECRET`); UI = `buildEventsPage` / `buildComingUp` in `squarespace/footer-injection.html`. Staff publish in PC Calendar (Visibility = Published/Featured); nothing to edit here for a new event | `scripts/sermon_notes_sync.py`, `blog-drafts/` | — |
| Make a promo image / video / jingle | — (no repo files needed) | the whole repo | `/generate-media` |

## Repo layout
- **`squarespace/footer-injection.html`** — THE master file. Builds (home-only,
  gated by `HOME()`): hero → countdown → "what to expect" → sermons → mission →
  story/river → beliefs → values → team → connect (+ Join-a-Group form) → give →
  plan-your-visit (+ visit form) → CTA → footer.
  It also adds interior-page pieces, e.g. the "Take a next step" block under every
  `/arroyoblog` post (`buildPostNextSteps`: Lifted by Love eBook form, watch live,
  questions/prayer, plan a visit).
- `squarespace/arroyo-connect-worker.js` — Cloudflare Worker: Join-a-Group form → Planning Center. Field map is in its header comment.
- `scripts/generate_blog.py`, `scripts/run-blog.sh`, `scripts/com.arroyo.blog.plist` — weekly sermon→blog generator (runs on the maintainer's Mac via launchd).
- `scripts/sync-youtube.mjs` + `.github/workflows/sync-youtube.yml` — daily Action writing `data/sermons.json` / `data/podcasts.json`.
- `data/` — auto-synced YouTube data the live site fetches at runtime.
- `blog-drafts/` — generated drafts to review + paste into the blog.

## ► Deploying a site change (DO THIS EXACTLY)
1. Edit `squarespace/footer-injection.html`.
2. **Syntax-check the JS** before deploying: extract the `<script>` block and run
   `jsc` (`/System/Library/Frameworks/JavaScriptCore.framework/Versions/A/Helpers/jsc`).
   `SyntaxError` = broken, fix it. `ReferenceError` (e.g. `matchMedia`) = fine — it parsed.
3. `git commit` + `git push` to `main`. GitHub Pages then serves the file at
   `https://dakota-ai-os.github.io/arroyo-church/squarespace/footer-injection.html`
   (~30s–2min lag; cache-bust with `?cb=<timestamp>`).
4. **Push it live in Squarespace:** Pages → Custom Code → Code Injection (direct URL:
   `https://arroyo-church-livermore.squarespace.com/config/pages/code-injection`; Squarespace moved it
   out of Settings → Advanced in 2026). Replace the **FOOTER** field with the new file contents, then **Save**.
   - ⚠️ The Code Injection page has several CodeMirror editors. **idx 0 = HEADER =
     the Church/LocalBusiness JSON-LD schema — NEVER overwrite it.** The FOOTER is
     the editor whose content contains `buildHero`/`ac-hero`. After saving, confirm
     the HEADER still contains `"@type": "Church"`.
   - Squarespace trims ~1 trailing char on save — harmless.
   - Claude's in-browser save (`cm.setValue` + the Save button) was blocked by Claude Code's
     auto mode on 2026-09-12 and again on 2026-09-28; the second time it cleared once Dakota allowed
     browser edits in the Claude app. If it stays blocked, a human pastes the footer — copy it from
     `https://raw.githubusercontent.com/dakota-ai-os/arroyo-church/main/squarespace/footer-injection.html`.
5. Verify on www.arroyochurch.com (hard refresh; CDN lags ~20–40s).

## Gotchas (these will bite you)
- Site sets `html{scroll-behavior:smooth!important}` → programmatic `scrollTo`
  silently no-ops. Fix: `de.style.setProperty('scroll-behavior','auto','important')`
  then an instant `scrollTo` (see `go()` / `wireScrollLinks()`).
- To **reorder home sections**: change the call order in `acInitSections()` AND the
  per-section `anchor` ids (each section inserts itself after a specific id).
- Form fields: always set `box-sizing:border-box` (the site's global form CSS is
  content-box → inputs overflow their column otherwise).
- Section vertical rhythm is tuned per-section; watch dark→light section
  transitions on mobile (big stacked padding looks like dead space).

## Integrations (secrets are NOT in this repo)
- **Every site form** (Plan a Visit, Join a Group, Connect Class, connect tag, questions/prayer,
  events RSVP, and the Lifted by Love eBook on blog posts + links.arroyochurch.com) → Cloudflare
  Worker `arroyo-connect` (`https://arroyo-connect.dakota-fac.workers.dev`), which holds the
  Planning Center token as an encrypted secret. A `source` token picks the PC form (1206123 Next
  Steps, 1216871 Plan Your Visit, or 1320123 Lifted by Love eBook) and labels the submission. Worker code + field map:
  `squarespace/arroyo-connect-worker.js`; deploy with `npx wrangler deploy` from `squarespace/`
  (logged in as dakota@arroyochurch.com). Anti-spam = honeypot + best-effort Turnstile.
  - **Who PC says submitted it (since 2026-11-27):** website entries read "by Arroyo Website", a
    dedicated PC login (av+website@arroyochurch.com, Editor + Manage on the 3 forms). The Worker tries
    its token first (`PC_WEB_APP_ID` / `PC_WEB_SECRET`) and falls back to the original token, made
    under Josh's login (`PC_APP_ID` / `PC_SECRET`, shows "by Josh Smith"), if it is missing or refused.
    PC now calls the Application ID the **Client ID**. Older website entries still say "by Josh Smith";
    the `Submitted via:` line in the message is what tells website entries from hand-typed ones.
- **Google Search Console** → property `https://www.arroyochurch.com/` under av@arroyochurch.com,
  verified through Google Analytics (removing the site's gtag breaks verification).
- **Countdown "Watch Live" button** → `youtube.com/@arroyochurch/live` (auto-resolves to the current stream during the Sun 10:00–11:30am window).
- **Weekly blog** → runs on the maintainer's Mac only (launchd `com.arroyo.blog`,
  daily 9:15am): downloads the latest sermon's audio, transcribes it locally with
  faster-whisper, has Claude write an SEO post into `blog-drafts/`. **Squarespace
  has no blog API**, so a human pastes the draft into the `/arroyoblog` blog and
  publishes. The Anthropic key lives only at `~/.config/arroyo/anthropic.env`.

## Do NOT touch / SEO guardrails
- The **HEADER** code injection (Church schema). Change it only with Dakota's explicit go, and edit the one
  value in place rather than replacing the field. Its Sunday hours (09:30–11:30, set 2026-09-28) must match
  Google, Yelp and Apple Maps — change all four together (log in `google/PLAN.md`).
- The standalone pages (/about, /team, /messages, /connect, /give,
  /plan-your-visit) and the **/arroyoblog** blog (34 published posts + ~190 tag pages as of
  2026-09-16; ~30 thin tag pages show in Search Console as crawled but not indexed) — they're kept
  live + indexed for SEO. Don't delete, redirect, or strip their content.
  - **Exception (approved 2026-09-16):** a junk Post URL may be fixed. Add the 301 in Settings →
    Developer Tools → URL Mappings *first* (Squarespace ignores a mapping while a real page still
    owns the old path), using an absolute `https://www.arroyochurch.com/arroyoblog/<slug>` target (a
    relative target adds an http hop), then change the Post URL and check the old URL returns 301.
    A duplicate copy goes to **Draft** with a parking slug (never deleted) and 301s to the post it copies.
- Never commit or share secrets: the Planning Center token and the Anthropic API key.

## Working solo (for a new collaborator)
You'll need: push access to `dakota-ai-os/arroyo-church`, and a Squarespace
contributor invite (Website Editor or Admin) to do the Code Injection deploy step.
The blog automation + the integration secrets stay with the primary maintainer —
collaborators work on the site code (the master file) and the standalone pages.
