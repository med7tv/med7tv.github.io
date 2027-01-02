# Build tooling for mawja7.com

Nothing in this folder is published: GitHub Pages skips files and folders whose
names begin with a dot or an underscore. Verified by fetching
https://mawja7.com/.build/clips.json after the first commit.

The repository is the only place that matters. A workspace can be wiped between
runs; anything not committed here is temporary.

## A block that also exists at runtime comes from one source

Three times in two days a block written into the page drifted from the runtime list built
from the same data, and no guard saw it, because every guard looked at one side of the pair
and never at the two against each other.

- 24 Dec, the «الأخبار باختصار» drawer: the page carried a story-fed list, and related.js
  emptied `#briefp` and refilled it from the clip list, so a reader with JS saw a 23 دجنبر
  strip under a 24 دجنبر site while the HTML looked right. Fixed by deletion: the block and
  its IIFE are out of related.js and the page's own drawer is the only one.
- 24 Dec, the drawer's order again from the other side: two records of one fact, the page's
  list and the clip registry. Fixed by giving it one writer, gen_drawer.py, and pointing
  check_brief.py at that writer instead of at a page.
- 25 Dec, the card images: the static «قد يهمك» block kept the 1200px file the page was
  built with, while related.js and the registries carried the 400px variant. 698 cards on
  275 pages, 130.5 MB of pictures where the thumbnails are 12.1 MB. Fixed by
  `card_thumbs.py --blocks`, and check_variants.py now counts the debt.

The rule that comes out of it: any block that also exists at runtime is generated from the
same source as that runtime list, and the build refuses to write a static block whose
contents disagree with the list it duplicates. Where the two cannot share a source, the
block does not belong in the page at all: an empty container and one writer is the better
answer, and that is what the drawer now does. check_brief.py, check_variants.py and the
app.js test inside gen_related.py are the guards that hold the rule.

## Known registry lag (25 Dec 2026)

`check_content.py` fails one item today, and it is not a reader-visible fault: `index.html`
leads with the pensions story (`hero c-society`, 25 دجنبر) and `.build/home.json` still says
`hero c-tangier`. The page is right. The registry is behind on the hero and on the homepage's
طنجة card, and ahead on the tech frame, so reconciling it means editing the publisher's file in
both directions, and running `gen_home.py` on it as it stands would take yesterday's picture
back onto the hero. The publisher owns the reconciliation and has been asked to make
`gen_home.py` idempotent against what `index.html` actually shows. Until he does, the failure
stays, and this paragraph is its reason: report it as a note, not as a broken homepage.

## A story is listed on the front or on the archive (29 Dec 2026)

The section fronts are capped now - 28 to 50 stories each - and everything older moved to a
`<section>-archive.html`. So `check_registry.py` counts a published story as listed when it is
in that section's order in `.build/rows.json` **or** linked from an archive page, and it prints
how many stories live only on an archive rather than treating them as drift. On 29 December that
was 81 stories, all of them on the right archive, and the check had been calling every one of
them adrift because it only knew about the fronts.

The archive itself is checked too: each one must be linked from its own section page and listed
in `sitemap.xml`. An archive nobody can walk to is the same fault as a story in no list at all,
just one page further away.

The «دقيقة مع موجة 7» bulletin (29 Dec 2026) is the same idea for a page that is not a section
story: `bulletin-<date>-<hour>.html` carries a «نُشر» line but renews from `bulletin.html`, not
from a section order, so it is counted separately. It must still be reachable - in `sitemap.xml`
and linked from `index.html` or `bulletin.html` - and the check names it when it is not.

## A page may carry its filing date (26 Dec 2026)

The «نُشر» line is the day the story became readable on the site, and the desk writes an item
the day it files it. The morning batch publishes it, so the commit that first carries the file
can be a day or two after the date on the page. That is not a wrong date: the commit is the
publish, not the story. A held item keeps its filing date on purpose, so that yesterday's brief
stays yesterday's brief and an item held overnight does not silently become today's news.

So `check_content.py`'s pubdate class reports the case as a note (`filed before the batch and
held: the commit is the publish, not the story`) when the stated date is up to `HELD_DAYS` (7)
days before the page's first commit, and still fails when the gap is wider than an overnight
hold can explain. What stays a hard failure is a relative time word in the date line: the line
must read as an absolute Arabic date (day, month name, year), which `check_hygiene` enforces,
so «أمس» or «اليوم» cannot stand in for it. The three pages filed on 25 December 2026 and
published in the next morning's batch — the customs museum, the spoiled meat, the RNI congress —
are the case this rule was written for.

## Finding a stale registry (designed 25 Dec 2026, not built yet)

`check_origin.py` compares the served site to the registries on origin, so it catches a site that
disagrees with its own registry. It cannot catch a registry that is itself behind, which is what
happened on 25 Dec: the 10:00 story landed in `rows.json` and the section pages were never
renewed, so origin was internally consistent and a renewal behind at the same time.

The truth has three layers, and each needs its own comparison because each catches a different
fault:

1. data file -> page. `check_page_vs_data.py` is this layer: a page that disagrees with its own
   data file. Nothing below it can see a stale data file, which is why this layer needs a human
   or a feed, not a check.
2. page -> registry. Every generator already derives its output from the pages and can say what
   it would write: `gen_rows.py`, `gen_home.py`, `gen_picks.py`, `gen_brief.py`, `gen_drawer.py`
   and `publish_list.py` all take `--check`, and `gen_related.py` is the exception that must be
   run in write mode and diffed because it only writes `related.js`. Twelve such checks took
   0.7 s at origin on 25 Dec.
3. registry -> reality. Not detectable from inside the repository.

So the detector is a cached clone plus that chain, and the cost is the fetch, not the checks: a
cold full clone is about 17 s, a fetch into a cached clone 2-3 s, the checks under a second.
It fits in a minute with room to spare and can run on every publish.

Two rules for whoever builds it.

Compare registries to pages, never to a build's output. A detector that runs the build and diffs
its output is checking that the build is deterministic; it will agree with itself while both the
page and the registry are behind the data. Run the comparisons in the order data -> page ->
registry: a page is built from a data file and a registry is derived from the pages, so the
first stage that disagrees names the stale record.

Assert the stamps before comparing any order, because a default that always resolves is a
default that hides the fault. `.build/published_at.json` decides the drawer's and the brief
page's order. When a page has no stamp, `gen_drawer.py` and `gen_brief.py` fall back to the
file's mtime, and mtime always exists, so nothing ever complained — but a clone does not
preserve it, and every file in a fresh clone carries the checkout time. On 25 Dec two article
pages had no stamp (`soc-pensions-minimum-1700-retirees-demands-2026`,
`health-hospitals-47-measures-circular-82-2026`), and in a clone the canonical drawer order was
not stale but undefined: five pages led their drawer with the health story while the canonical
led with the pensions one, and `check_brief.py` reported 16 pages "neither the current one nor
an older one". So the first assertion is set equality — every article page has a stamp, and no
stamp names a page that no longer exists. One dict against one glob, and without it every order
comparison downstream is noise. The build fix is the same shape: a missing stamp fails
`build_article.py` instead of falling back to mtime.

## What is here

- `clips.json` — one row per audio clip: number, article, title, date,
  thumbnail, hidden flag. The audio files on disk decide what exists; this file
  says what we know about each one.
- `gen_clips.py` — writes the clip manifest into index.html, audio.html and
  radio.html, the audio page rows, and the radio list, all from `clips.json`.
  It stops the build if a clip file has no row or a row has no file, and if the
  three manifest copies disagree. `check` reports, `write` applies.
- `gen_fresh.py` — renews every lead and list from the newest story: each section page's
  row order and lead, the homepage blocks, hero, ticker, headline strip and brief cards,
  and the «اختيارات التحرير» box. It writes the registries and then runs the generators,
  so one command leaves every page consistent. `--check` reports what is stale without
  touching anything; the daily check runs it.
- `localise_images.py` — serves every photograph from our own host. It downloads each
  off-site image once, stores `images/<sha1-10>.jpg` (1200 wide) and `<sha1-10>t.jpg`
  (400x207 thumbnail), rewrites every reference in the pages and registries, and records the
  source in `.build/images.json`. `--scan` lists what is still off-site. After it runs,
  `check_content.py` refuses any page that points at another host.
- `check_content.py` — the preflight over every page in the checkout: two stories must not share
  a summary or a key point, rows run newest first, no photograph appears on two stories, no
  picture slot is empty, the attribution rides on the picture, every item dated 14 Dec 2026 or
  later carries its `imagereview` record, and no page is dated before the day it first existed.
  That last class asks git when the page was added, so it is skipped in a shallow clone with a
  printed line saying so: on a shallow clone its failures are the truncated history, not the
  site, and `git fetch --unshallow` gives the real answer. `--page NEWFILE` makes the shape rules
  fatal for the page under test. A root-level frame that carries a photographer and a licence
  in credits.json is attributed, and does not need an images.json entry — that record is
  what a copied library frame still needs (main, 26 Dec 2026). A Pexels licence whose source
  is our own copy prints a note rather than failing: the credit is there, the photo page was
  never recorded, so nobody can check the licence later. A credits row that carries a
  `provenance` field (`pexels:260689`) has that gap closed and prints nothing — the note fires
  only when there is no provenance and the source is our own host. A page whose «نُشر» date
  comes before the commit that first carried it prints a note when the gap is a held item (see
  "A page may carry its filing date" below), and fails only when the gap is too wide for that.
  This file carries two changes made on 26 Dec 2026 that a rebuild from an older copy has
  already dropped once: the first-seen dates come from a single `git log` over the whole
  history rather than one call per page (400 calls took over 100 s, so the check stopped
  finishing and stopped running), and the held-item rule above. Diff this file before
  overwriting it.
- `check_assets.py` — asks the live host for every photograph the pages name and every audio
  part the clip manifest says exists, and checks that clips.json and MED7_PARTS agree. A blank
  picture or a silent player is the failure this catches; both daily checks run it.
- `check_missing_assets.py` — every picture a page names must exist on the host, the
  derived variants included. It resolves `<img src>`, the `data-img` a topic circle swaps
  in, and any `url(...)` in an inline style against mawja7.com and names each file that is
  not there with the pages that point at it; a 5xx is retried once before it is called
  unstable. Written 26 Dec 2026, when the homepage's «سياسة» circle drew its background
  from a `-c` variant that was never generated: 867 references, one missing, 3.4 s.
  `check_assets.py` reads the `<img>` pictures only, which is why it never saw a CSS one.
  It also carries the credits rule (27 Dec 2026, main 26 Dec 21:12), both halves printed every
  run so a green first half cannot be read as the whole rule: every credits row must resolve at
  the root or under `images/`, and a row that names a photographer must name a licence. A row
  that passes the first and fails the second is the licence debt, not a pass. The `images/` half
  is the trap — a library frame is keyed by its bare name (`414b1b559c.jpg`) while the page
  serves `images/414b1b559c.jpg`, so a check at the root alone calls 49 live rows dead. A row
  naming a variant that was never generated is a real failure: the credit exists for a picture
  that is not there. Severity is split (main, 27 Dec 2026 06:52): a dead row that a page names
  fails the run, because that reader meets a picture that is not there; a dead row nothing
  names is printed every run and does not fail it, because a check that blocks publishing over
  an invisible row gets switched off within a week. Both are printed until they are cleared.
  Before a row is called dead at all it is put to the host (main, 28 Dec 2026 21:21): a checkout
  taken before the publisher's push holds the row and not the file, which looks exactly like a
  dead row. A 200 means the checkout was behind origin and the line says the size served; a 404
  means the row is dead.
- `check_deploy.py` — compares every page on mawja7.com with the checkout, byte for byte, and
  prints both build stamps (`style.css?v=`, `app.js?v=`) so a page the host is still serving
  from the previous build is named as older rather than just "different". A clean repository
  proves nothing about the host: Fastly can hand out an older build for a while after a
  commit. `--main` checks the main pages only.
- `check_render.py` — reads the pages' visible text and reports what a reader should never see:
  percent-encoded strings, raw addresses printed as text outside the sources line, links with no
  text, a headline that swallowed two fields, images with a broken src, and template leftovers
  ({{ }}, ${ }, %s, undefined, NaN, [[ ]]). `--live` checks what mawja7.com actually serves
  instead of the checkout. A picture slot with no photo, and an image with no alt text, are
  printed as notes: the fix there is a photo or a caption, not markup. 404.html is checked with
  the rest (26 Dec 2026): it is the page a reader meets on a dead link and it carries the drawer,
  so it was hiding a fault the sweep had already fixed elsewhere. Its 404 status is the page
  answering as it should, so `--live` reads the body rather than calling it unreadable. A drawer
  entry that wraps the whole brief in one anchor is the "link swallowed a block" class: the
  link name should be the date and headline only, with the brief text outside it.
- `check_links.py` — every internal page link resolves to a file. The daily check runs it
  first, because a dead link reaches a reader before it reaches us.
- `check_clips_agree.py` — proves the clip registry and every surface built from it agree, both
  ways: clip files on disk against registry rows, one clip per story, no blank date, the audio
  rows, the radio list, the brief page's lead, the parts manifest, and every clip date against
  the «نُشر» line on its own page. The footer drawer is no longer clip-fed, so it is not this
  check's business: `check_brief.py` owns it. Reads only.
- `check_brief.py` — the «الأخبار باختصار» drawer, and the dates on the «بالمختصر» page. The
  drawer is written by `gen_drawer.py`, so the check asks that generator for the canonical
  list and holds every page to it: the current list, or an older one the last renewal has
  not reached yet. Older is a note with a count, because the drawer renews on the daily run
  and not on every publish (main, 24 Dec 2026); a list that is neither, a story twice, a dead
  link, or a date that is not the date its own page prints is a failure. It also checks the
  date printed on each `brief.html` card against the story it links to. Grading every page
  against `index.html` was how this check first worked, and it stopped meaning anything the
  moment `index.html` became one of the renewed pages: a check that fails on the correct
  state teaches everyone to ignore it.
- `check_leads.py` — every section page leads with the newest story in its own section,
  judged by the story the lead links to (`a.sfeat`) against the first entry of that section's
  order in `.build/rows.json`, which is the record `gen_fresh.py` reads. `gen_fresh --check`
  says "lead is not the newest story" whenever the markup differs, and on 24 Dec 2026 four
  of those were false: the story was right and the publisher's `object-fit:contain`
  treatment was what differed. This check separates the two - a right story with different
  markup is a note naming the story, a wrong story is a failure naming both.
- `check_variants.py` — every card asks for the variant its slot takes. card_thumbs.py's
  rule is cards -> `<name>t.jpg`, homepage big cards -> `<name>b.jpg`, and only the
  article figure and the hero full size; this check counts the cards in the static
  «قد يهمك» blocks that still ask for the full-size file where the variant exists, and
  fails on any of them. It was written on 25 Dec 2026 with the 698-card archive debt
  allowed, and the debt is 0 now that the sweep has landed.
- `gen_brief.py` — builds `brief.html`, the «بالمختصر» page, from the newest stories on the site,
  read from the article pages rather than from `clips.json`: a story with no audio is still a
  brief, and a page tied to the clip registry could not move until an MP3 arrived. `--check`
  reports whether it is on the newest stories, `--from-clips` restores the old behaviour, and a
  run that must leave the page alone skips the step with `--no-brief`.
- `build_article.py` — builds an article page and its placements (homepage card,
  ticker, section row, audio row, search index, sitemap) from the newest article
  page as a template.
- `chunk_upload.py` — cuts files into chunks the browser can carry to the
  GitHub upload page.
- `pieces.py` — how many browser pieces a file needs, computed from its size, never chosen by
  hand. On 23 Dec 2026 `idx.js` reached origin truncated twice in one afternoon because the
  piece count was picked by hand and picked short. The rule now: run `pieces.py` on every file
  you are about to carry, and use the number it prints.
- `verify_upload.py` — compares each uploaded file byte for byte with `origin/main` and exits
  non-zero if anything is missing or short. **This is a gate, not a report: it runs after the
  upload and before the build.** A short `idx.js` that nobody noticed is a search box that
  returns half the site.
- `version_sweep.py` — keeps `style.css?v=` and `app.js?v=` the same on every
  page, and fails loudly when pages disagree.

## Rules that have cost us something

1. One source per list. Two copies of the same data drift, and the drift shows
   up as a user-visible symptom, not as an error.
2. Never trust a local checkout over the deployed site. Uploads go through the
   web interface, so the repository can be behind what readers see.
3. Commons images: take the thumbnail path from Special:FilePath, never a
   guessed hash path.
4. Verify on the live site at 360 before saying anything is done: the page
   renders, the audio plays, the counts match.
5. Publication date is the day the item goes live, in the article, the
   listings, the ticker, the search index and the sitemap.

## The photograph block

A picture carries no label on it and nothing of ours beyond the section badge, but the reader
must be able to see whose photograph it is: the name rides on the picture as a small overlay
at the corner opposite the badge, built from `credit_line()` and never typed by hand. Three
things earn one: a photograph from a large outlet, which prints the outlet's own name; a
licensed picture with a known source, which prints the photographer's name; and a licence that
requires attribution, which prints the photographer and the licence («تصوير: <name>، رخصة
CC BY-SA 4.0»). A local paper or a local site is never named, so `credit_line()` drops them.
Use Pexels, public domain or our own pictures where they exist; where a licence is the only
way to show the event, the credit is what makes the picture lawful, so it is printed and never
dropped.
This is Drissi's 19 Dec 2026 instruction, restated by main on 22 Dec 2026: an outlet's
photograph is allowed provided the reader can see whose it is. It supersedes the earlier
reading of his 15 Dec note, which had taken "no signature on the picture" to rule out every
credit and with it every licence that requires attribution. `check_rules.py` fails a licence
line printed under a picture, so a licence is never used without anyone noticing, and it
counts the ordinary «(صورة: …)» notes without blocking them.
The «صورة توضيحية» line stays retired: `kind` still records event or illustrative for the
build, but nothing prints that label to the reader.

The picture is the event itself. `image.kind` says which it is: `event` when the photograph
shows what the story reports, `illustrative` when it is an archive or stock fallback, which is
allowed only when no event picture exists. An illustrative picture says so under the picture, in
the words «الصورة من أرشيف، وليست من الحدث»; an event picture carries no such line, and
`check_rules.py` refuses the retired label «صورة توضيحية».
The build cannot judge a photograph, so the field makes the decision explicit on every item
instead of letting it be skipped.

No credit line under a picture, and none above it. The attribution rides on the picture itself,
in a small overlay at the corner opposite the section badge, and three things earn one: a
photograph from a large outlet (Reuters, AP, AFP, Al Jazeera, CNN, the BBC, Getty and the like,
listed in `article_schema.MAJOR_OUTLETS`), which prints the outlet's own name; a licensed
picture with a known source, which prints the photographer's name; and a licence that requires
attribution (CC BY, CC BY-SA), which prints the photographer and the licence. Local papers and
local sites get no mention at all, so `credit_line()` drops them: the data file may still carry
the name, and the build prints a warning when it does. The overlay reads «تصوير: Reuters» or
«تصوير: Ollie Craig» or «تصوير: <photographer>، رخصة CC BY-SA 4.0», and is emitted by
`figure_html()`, never typed by hand. Its style is inline as well as in `style.css`, so a
returning reader holding an older stylesheet still sees the credit on the picture.
A line carries either a major outlet's name or a photographer with a licence, never both: a
wire or major outlet's copy is not CC-licensed, so the validator refuses a file that claims it
and the preflight refuses a page that prints it.
`check_content.py` fails any page that puts a credit back under the picture
(`.build/legacy_credit.json` lists the pages that predate the rule) and any overlay that names
a local outlet. `credit_above.py` retires the old captions on those legacy pages when the day
comes to do it.
`check_rules.py` fails a licence line under a picture (`CC BY`, `CC BY-SA`, `رخصة`, `Wikimedia`),
because a licence that requires attribution cannot be used at all under the 15 Dec rule; a plain
«(صورة: …)» credit is counted and printed, not blocked, because that line is the publisher's
convention on 30-odd pages and the rule itself is with Drissi (22 Dec 2026).
Every picture is looked at, pixel by pixel, before it goes up. The item records it:
`"imagereview": "clean · <who looked> · <YYYY-MM-DD>"`. `article_schema.imagereview_problems`
refuses a file dated 14 Dec 2026 or later whose review is missing, unreadable, undated or in the
future, and `check_content.py` runs the same check over every item file, so a build cannot pass
without it. Items dated before that day are not backfilled: nobody reviewed their pictures, and
a record written for them now would be a fiction. The review is what the reader gets, not a
formality: the auditor looks at the whole picture and at its corners, at full size, and says so.

The alt attribute carries the description of the picture and is never repeated as visible text.
Anything a reader needs explaining (that the photograph shows the species and not the animal in
the story, for instance) goes under the image in a fignote paragraph, not into the credit line.

Platform and licence names stay in Latin, exactly as written: «Pexels»، «Pexels License»،
«CC BY-SA 4.0»، «Wikimedia Commons»، «Flickr». Only the Arabic words around them are Arabic
(«تصوير:»، «رخصة»). A reader may want to look the licence up, and a transliterated name cannot be
searched for, so the validator refuses a credit or licence with no Latin letters in it.

A licence that asks for nothing (Pexels License) leaves the photographer's name alone on the
picture: «تصوير: Ollie Craig». A licence that requires attribution keeps its own name after the
photographer: «تصوير: Jane Doe، رخصة CC BY-SA 4.0».

`image.crop` says which part of a Pexels photograph the card keeps: `top` (the default),
`center` or `bottom`. A subject low in the frame needs `center`, or the card shows the sky
above a flag or the ceiling above a classroom.
7. Leads and lists are derived, never typed. A section's lead and its homepage block follow
   the newest story in `.build/rows.json`; the picks box and the brief page follow the newest
   stories site-wide. `gen_fresh.py --check` is the test that they still do.

## Rebuilding a page that already exists (24 Dec 2026)

`build_article.py` builds a new story. It cannot rebuild one: `article_schema.py` refuses a slug
whose `.html` is already there ("already exists; a new item needs its own name"), and if you
delete the page first to get past that, the build then trips

    assert page not in sec['order'], 'that article is already in the section order'

at the very end — after it has already written the page. So on a rebuild the script exits 1
having done its job, and its generators never run. The exit code means nothing there.

To rebuild a page on purpose: delete the `.html`, run `build_article.py`, then run
`gen_fresh.py` and `gen_related.py` by hand, and check the diff against the old page (the only
difference should be the change you meant). Do not read the exit code as a verdict.

## Correcting a headline (25 Dec 2026)

A headline lives in the story's data file, and a rebuild carries it to the page's `h1`, the
section row, the home card, `brief.html` and `related.js`. It does not carry it to the
«الأخبار باختصار» drawer, which is the page's own HTML on every page and has had no runtime
refill since `MED7_BRIEF` was deleted on 24 Dec 2026. `gen_fresh.py` renews the drawer only when
it is passed `--drawer`, and no ordinary publish does.

So a correction rebuild passes it:

    python3 .build/gen_fresh.py --drawer

The cost is the full-site push, about 400 page files, and that is why it is for corrections and
never for ordinary publishes. A story published at 09:00 leaves the drawer one renewal behind
by design (main, 25 Dec 2026); a corrected or retracted headline must not sit in the footer
strip of 400 pages until the next daily pass. Without `--drawer` the new wording shows on the
page, the section rows, the home card and «قد يهمك», and the old wording stays in the strip for
every reader, because nothing refills it.

## An upload batch that keeps returning HTTP 400 (24 Dec 2026)

Suspect the tab before the payload. A tab that has staged a batch and then errored keeps
erroring on every later commit, with the same file list that worked a minute earlier. Open a
fresh tab (`create-tab`), navigate to the upload page again, and run the same batch: it goes
through first time. Three consecutive 400s on a 16-file batch became one clean commit that way.

## The folder you are standing in is the folder the file lands in (24 Dec 2026)

The uploader attaches a bare filename to the folder in the page URL. Upload from
`/upload/main/.build` and the file lands at `.build/<name>`; upload from
`/upload/main/.build/articles` and it lands there. A file aimed one level wrong is written
somewhere harmless, the real file is left stale, and the commit still comes back "clicked,
committed" — the same empty-looking success either way. So: check the folder in the URL
before you stage, and after the commit read the file back from origin. A commit click is not
a write.

## Known junk in this folder (24 Dec 2026)

These files are article data that was uploaded while the browser was standing in `.build` instead of
`.build/articles`. Nothing reads them, nothing serves them (`.build` is not published), and they are
harmless — but they are the fingerprint of the folder mistake, so they stay listed here until the
delete route works or someone deletes them by hand:

- `.build/cul-caftan-zellige-santiago-arabic-day-2026.json`
- `.build/cul-chef-mohamed-ouach-michelin-tarragona-2026.json`
- `.build/eco-housing-direct-support-137709-beneficiaries-2026.json`
- `.build/eco-olive-oil-eu-petition-2026.json`
- `.build/eco-pm-questioning-purchasing-power-2026.json`
- `.build/pol-hamouchi-kuwait-state-security-cooperation-2026.json`
- `.build/pol-israel-embassy-rabat-dakhla-consulate-2027.json`
- `.build/sport-irt-tanger-spokesperson-hachoumi-2026.json`
- `.build/sport-raja-wydad-derby-2026.json`
- `.build/tan-fnideq-ceuta-border-security-new-year-2026.json`
- `.build/tan-grand-stade-tanger-security-tender-2026.json`
- `.build/world-beirut-roads-closure-hezbollah-2026-12-23.json`

## Uploading through the web uploader

- The uploader writes a bare filename into the folder in the URL, and the commit button says
  clicked whether it wrote anything or not. One batch, one target folder, then read the file
  back from origin and compare bytes.
- **The served page lags the commit by three to five minutes, measured on 30 Dec 2026.** Three
  pages (ancfcc, cndp and the diesel story) read STALE seconds after the commit and SAME three
  minutes later, with origin equal to the checkout both times. So a correct origin proves
  nothing about what the site serves: origin is the repo, and the site is a deploy of it. A
  check made straight after a commit shows the old file, which looks exactly like a failed
  upload. Re-fetch and diff the served bytes against the checkout, give the wait at least five
  minutes before treating a mismatch as a fault, and treat the second answer as the real one.
- **The push itself can lie, and did twice on 30 Dec 2026.** A commit reported success while
  origin kept the previous bytes: the uploader had staged an older copy of the file and the
  commit landed that one. A commit line, a success message and a `name (2).html` are symptoms of
  the same failure, not three different ones, and the only proof that a file reached origin is
  to fetch it back and diff it against what you meant to send. So the two lies are separate and
  the lesson is one: the repository and the site each have to be read back, never believed -
  origin for "did it land", the served file for "is it live". (Re-landed 31 Dec after commit
  8b81b8fa, "30 Dec 19:25 - registries and head guard", dropped it; and the `(2)` filename it
  names turned up at origin the same night as
  `eco-marrakech-public-transport-court-of-accounts (2).html`.)
- **After every push: `python3 .build/verify_push.py` - it proves the served bytes, not the
  commit.** It reads the list of files the last push committed and compares each one, fetched
  from the served site with a cache-buster, against the built file - and against the repo copy
  for anything under `.build`, since Pages never serves a dot-directory. It exists because on
  30 Dec a push reported success while the site still served the previous bytes: the upload page
  held a staged file from an earlier session, the new file arrived as `name (2).html`, the
  rename was refused, and the commit landed the old bytes. Nothing in the build was wrong. The
  proof is the served file, never the commit line.
- A fresh tab per batch stops working after about thirty tabs in one lease; when `create-tab`
  fails, reuse the current tab with a navigate instead.
- `--script-file` refuses anything over 262,145 bytes, so a batch has to be chunked.
- `seq -w 1 7` does not zero-pad when the maximum is a single digit, so a loop written that way
  silently points at filenames that do not exist. Use `printf %02d`.
- 12-file commits crash the tab more often than not; 4 to 6 files land.
- Finish a shared-block push with `.build/sweep_drawer.py`, not with a count: it fetches every
  page and lists the ones still carrying an older drawer.

## The commit's file list cannot be read on a large batch — prove by blob (27 Dec 2026)

`push_verified.sh` proves a small batch against the newest commit's own file list, fetched from
`api.github.com/repos/.../commits/<sha>`. The fetch tool returns at most 50,000 characters, and a
commit of more than ~15 page files produces a body longer than that, so the JSON is cut off and
cannot parse. 27 Dec 2026, commit `1dec411`, 80 files: the body came back at exactly 50,000
characters, `rc=0`, empty stderr, and `json.loads` died at column 46870. The trees API is no
escape — the repo root alone holds 444 files and truncates at the same 50,000. Eight batches in a
row printed "cannot read the file list" that way, and nothing was wrong with any of them.

The runner now says `PROOF PENDING` and exits 3 for a batch over 15 files instead of calling it a
failure, and the proof moves to `.build/prove_git.py`, which runs where the clone is:

    tools workspace put --path /tmp/batch_files.txt
    python3 .build/prove_git.py --batch /tmp/batch_files.txt

It fetches origin and compares each file with the blob that commit holds, printing every file it
compared and then `prove: N of N page(s) identical at origin (blob match against <sha>, committed
<time>)`. It is a gate, not a report: an empty list, a fetch that fails, a fetch older than the
batch, a file missing locally, a differing blob, or a count short of the list each end in a
`FAILED` line with the number. The exit 3 is what stops the next batch, because the two boxes
share no shell — the tools box pushes, the clone lives in the workspace box, and a file list can
only travel one way (`tools workspace put`).

`git checkout -- <path>` is not a repair in this clone: the index is stale, so it restores an old
blob. Restore from origin instead (`git show FETCH_HEAD:<path> > <path>`), and use
`git hash-object <path>` against `git rev-parse FETCH_HEAD:<path>` to compare, never the index.

## The push batch is built from what the build wrote, not from a hand-kept list (27 Dec 2026)

Twice in one week a picture variant was cut for a card on a page that was rebuilt in the same
run, the page started asking for it, and the variant was not in the push: three eye-macro frames
(tech.html and credits.html served 404s for hours) and then the adult-child-hands `-t`/`-b` pair
on the homepage. `prepush_check.py` caught the second one, which is the guard working, but a
guard that has to fire every time means the cause was never removed.

So `publish_batch.py` assembles the batch from the build's own output. Pages, registries, data
files and scripts go in whenever they differ from origin; a picture or an audio part goes in only
when a page in this clone references it, so an unused leftover is never pushed and a variant
cannot exist in a page without travelling with it. It then runs `prepush_check.py` over the whole
batch (pages *and* assets — passing only the pages makes prepush reject a batch that is actually
complete), and fails loudly if any referenced asset exists neither locally nor at origin.

    python3 .build/publish_batch.py            # report the batch
    python3 .build/publish_batch.py --write    # write /tmp/batch_*.txt for push_verified.sh

The three answers it must give: a list with a count per folder, `prepush: OK — N asset
reference(s) across M page(s)`, and `batch: N file(s) in K folder(s)`. A `FAILED` line, or no
count at all, means nothing is ready to push.

### The topic circles are background images, so the scanner must read url() (27 Dec 2026)

`gen_topics.py` writes each section circle as `<i style="background-image:url(https://mawja7.com/…-c.jpg)">`,
not as an `<img src>`. Both scanners matched only `src=`/`href=`, so the طنجة circle for the buses
story was cut, `index.html` pointed at it, and it was left out of the batch that carried
`index.html`: a live 404 on the homepage for one push, fixed by a one-file batch two minutes later.
`prepush_check.py` and `publish_batch.py` now match `url(…)` as well, tested in both directions —
an asset inside the batch reads OK, the same asset absent reads `… exists locally but is NOT in
this batch and NOT at origin`. Any new way of writing an asset reference has to go into both
patterns on the same day, or it is invisible to the guard.

## After the last batch: ask the served page what it loads (27 Dec 2026)

`check_served_assets.py` is the guard that cannot go blind, because it starts from the document
the host actually returns instead of from the patterns we remembered to match. It parses the
served HTML, takes every reference a browser would try to load — `src`, `href`, `srcset`, `poster`,
`data-src`, `data-href`, and every `url(...)` in the markup or in a style attribute — keeps the
ones on mawja7.com, and asks each for a status.

    python3 .build/check_served_assets.py <page> [page ...]
    python3 .build/check_served_assets.py --batch /tmp/batch_root.txt

Three pages, 272 references, 203 unique, about three seconds, so it runs after the last batch of a
slot rather than after every batch. It prints `served assets: OK — N reference(s), U unique, all
200, across M page(s)`, and on failure names each reference with its status and the page that asked
for it. Two deliberate refusals to pass: a page that returns no references at all reads FAILED
(a blank or half-parsed page is not a clean page), and a page it cannot read at all exits 2. The
27 Dec `url()` circle would have been caught by this on the first push, before anyone curled a URL
on a hunch.

## The push runner is pinned (28 Dec 2026)

`.build/push.sh` is the uploader. It stages each file on the GitHub upload page, refuses a renamed
file, checks every basename is visible on the page before it commits, fills the commit summary so a
commit says why it happened, and prints `PUSH SENT — this is not a proof`. Only the blob proof after
a push counts: `prove_git.py --batch <list>`.

Its sha256 is `baa0185a97d16a6a30b78a048930d81f518666f8c4a2e119d4eab56a113a04ba`. The copy that runs
lives in the tools box at `~/med7-push/push.sh`, with the same value in `~/med7-push/push.sha256`,
and it refuses to run when its own hash does not match (and refuses with no pin at all unless
`RUNNER_UNPINNED=1`). After an environment rebuild the tools box and the clone can both vanish: this
file and this hash are the durable record, so restore from here and compare before the first push.

## A refused batch poisons the upload draft for that browser session (28 Dec 2026)

The GitHub upload page keeps the files you added in a draft that belongs to the browser session,
not to the tab. When a batch is refused — the staged check finds files that are not on the page, or
the runner stops on a name that came back renamed — retrying the same batch in the same session does
not start over. The page treats the files already added as taken and renames the new uploads:
`audio (2).html`, then `audio (3).html`, then `audio (4).html`. Removing the staged entry does not
clear it, and neither does opening another tab in the same browser; the count keeps climbing.

What happened on 28 Dec: a 28-file batch staged only 13, the runner printed the 15 it could not see
and refused. Three retries in that session came back renamed every time, and nothing was committed,
because the runner refuses a changed name before it commits. A new browser session (release the
lease, acquire again on the same config) took the same 28 files first try, and the tree at origin
carried no file with a space or an `(N)` suffix afterwards.

So: a refused batch means a new session, never a retry in the one that refused it. The NAME CHANGED
refusal is the thing that keeps a renamed file out of the repository — a rebuilt runner must keep it
exactly as it is, and must not "fix" a refusal by accepting the name the page offers.

## The runner refuses an unread page (28 Dec 2026, 21:15 UTC)

On 28 Dec at 21:10 the runner printed `PUSH SENT — this is not a proof` and nothing had landed: the
browser had navigated to a chrome-error page (HTTP ERROR 400 from github.com) and the commit step
clicked on that error page. The blob proof caught it at once ("origin has no commit newer than the
batch — FAILED") and a retry on a fresh session landed the file, but a success line that is trusted
downstream must never be printed on a page nobody read.

Two checks now sit in the runner, both with their own line and their own exit code:

- after the navigate, `page_problem "$landing" landing` — an error page (chrome-error, "HTTP ERROR",
  "This page isn't working") or a page that is not `.../upload` exits 5;
- after the commit, `page_problem "$after" committed` — still on the upload page (the commit did not
  happen) or not on the repository page exits 6. `PUSH SENT` is printed only past both.

Proved against the failure, not only against a success: a copy pointed at an unreachable host and a
copy pointed at a repository path that is not the upload page both printed
`NOT THE UPLOAD PAGE (landing): — refusing to go on` and exited 5, and the helper refuses the exact
chrome-error text from the incident with `PAGE ERROR (committed): the browser is on an error page —
refusing to go on`. A good landing page passes.

The pinned value changes with this patch. It was `baa0185a97d16a6a30b78a048930d81f518666f8c4a2e119d4eab56a113a04ba`
(the version that printed the false line); it is now
`a6f72ca8dd281b335932965796c377bef8bd7ce1f08d17cb53a704ad65c6ed36`. Restore from this file after a
rebuild, put the value in `~/med7-push/push.sha256`, and the runner will refuse to run if its own
hash does not match.

## NAME CHANGED: the draft collision outlives a fresh lease (29 Dec 2026)

The runner refuses a batch when the upload page takes a file under a different name — the file
arrives as `page (2).html`, then `(3)`, then `(4)`. On 29 Dec 2026 this survived three recoveries in
a row: releasing and re-acquiring the browser lease, opening a new tab at the repo page, and
emptying the page's `<input type=file>` from the console. The draft collision is not in the tab and
not in the input; it travels with the browser session's staging area.

What actually cleared it: release the lease, acquire a new one, and push **that one file alone** as
the first batch of the new session. A multi-file batch immediately after a collision tends to
reproduce it, because the first upload in the batch re-stages a name the draft already holds.

So the recovery order for NAME CHANGED is:
1. Release the lease, acquire a fresh one (`--save-cookies`), rewrite `/tmp/lease.txt` and `/tmp/tab.txt`.
2. Push the colliding file by itself, as the first batch, and prove it by blob.
3. Only then push the rest of the batch.

Never accept the renamed file. `page (2).html` in the repository is a page nobody links to and a
page the sitemap does not know; it has to be deleted by hand afterwards.

## A page may inherit what is identical on every page, and must write everything that names the page itself

Main, 30 Dec 2026 19:16, in those words, after three faults in one day with one shape: an
article that inherited the template's JSON-LD, a bulletin edition that inherited the shell's
og:image, and four archive pages that inherited the section front's structured-data url.

The test is not how the page was built, it is whether what the page says about itself is true
of itself. A page may inherit og:type, the site name, the feed links, the PWA tags, the
styles, the drawer and the footer, because those are the same everywhere. It must write its
own title, description, canonical, og:url, og:image, twitter:image, dates and structured
data. `check_head_own.py` enforces it: it reads every head element that names a page and
fails when one of them belongs to another. `build_article.py` runs it on the page it is
about to publish and refuses to upload a page that fails.

## The push rule: batches of ten, each one proved before the next starts

Main, 30 Dec 2026 22:37, after two nights of the same lesson. A batch is ten files or fewer.
After every batch, fetch the origin tree and diff each pushed file against the one that was
built:

    git fetch -q --depth 1 origin main
    for f in <the files you just pushed>; do
      git show FETCH_HEAD:$f | cmp -s - $f || echo "DID NOT LAND: $f"
    done

Nothing is "up" because the runner said so. On 30 December thirty batches of eighteen reported
their files uploaded and left 502 of 526 pages unchanged at origin; the same night, four batches
of ten, five and seven, each proved before the next, landed 29 of 29. A file that did not land
is re-pushed before the next batch starts, and a batch that fails twice is reported to main
rather than pushed harder.

## A file over the editor cap: rename it, never re-upload it (2 Jan 2027)

The upload page renames any file whose name it has already seen, and it does so silently: the
commit lands, the tree gains `name (2).js`, and the name the site asks for is absent. That has
cost three files now, and this morning it left the site with no idx.js at all for four minutes
between deleting the old one and failing to upload the new one.

The route that works for a file larger than the 262,145-byte editor value cap:

1. open the misnamed copy in the editor (`/edit/main/idx%20(2).js`);
2. set the **File name** field to the exact name wanted, leaving the contents alone - a rename
   does not need the content to be rewritten;
3. commit, then commit in the dialog;
4. delete the other misnamed copies, and prove the name by the blob and by a cache-busted fetch
   of the served file.

Delete-then-upload is the wrong shape for a name the uploader has seen: it leaves a window with
no file and may still rename. A rename is a tree operation and cannot fail that way.

### It renames any file, not just the big ones (2 Jan 2027, 13:46)

The cap is what forces the editor route, but the rename is not about size. The uploader renames a
name it has seen **whatever the file is**: a page, a script, an index — and an audio part.

That night `audio459c.js` went up as `audio459c (2).js`. The clip's first two parts played and the
third 404'd, so the player would have stopped two thirds of the way through the narration. Nothing
in the build was wrong, the page was 200, and the guard that counts a page's parts was happy
because the manifest counts the files the build wrote, not the names the host answers.

So after any upload of a clip, fetch **every** part by the name the player asks for:

    for u in audio459.js audio459b.js audio459c.js; do
      curl -s -o /dev/null -w "$u %{http_code}\n" https://mawja7.com/$u
    done

A 404 on one part is the fault this note exists for. Fix it with the rename route above — the file
is a text file, so the editor's **File name** field takes it — and then check the served name again.

The general rule, since this has now cost a page, a script and an audio part: never trust the
uploader's "OK". Prove the name the site asks for, at the host, with a cache-busted fetch.

## A guard that reads the host must say whether it saw origin or the cache

Main, 2 Jan 2027 (10:00). The host sits behind a ten-minute edge cache
(`cache-control: max-age=600`). Every check that reads the site within ten minutes of a
push is measuring the CDN, not the site, and this morning's three 404 pictures, the
audio files and a credits audit that read zero were all chased before anyone knew which
copy had been read.

The rule: a guard that reads the host either cache-busts the fetch or states the age of
the copy it read. A check that cannot say which copy it saw is not evidence, and a guard
should print «cached, 13 minutes old» rather than a pass or a fail we then argue about.

`.build/hostget.py` is the one way to read the host from a guard:

    import hostget
    r = hostget.get('https://mawja7.com/audio.html')   # cache-busted fetch
    print(r['status'], hostget.note(r))               # 200 origin (edge HIT, 4 seconds old)
    r['body']                                         # bytes as served

`note()` returns "origin (edge …, N seconds old)" or "cached, N minutes old" or
"unknown copy (host said nothing about its age)". The `age` header settles it when
present; `last-modified` is the fallback. An edge HIT on its own is not staleness — a
HIT at age 0 is the current copy.

Guards still to move onto it (they fetch the host directly today): check_assets,
check_deploy, check_links, check_missing_assets, check_origin, check_page_images,
check_render, check_served_assets, check_sitemap, check_structured, prove_origin,
verify_live, verify_push.

## An empty commit is a lie about work done

Main, 2 Jan 2027 (09:59). The editor route commits whatever file it is handed, even when the
file at origin is already correct, and it commits with a message the UI suggests rather than
the one we meant. 24 of 509 commits today changed no file; that is also part of why the repo
was throttled this morning.

Two things stop it, and both are in the path now:

1. **Before the push** — `.build/stage_push.py <listfile>` drops every file whose bytes
   already match origin (the editor adds one trailing newline, so `origin == local` and
   `origin == local + 1` both count as already there) and names each one it dropped:
   `SKIP  <path>: already at origin, nothing to commit`. It exits 3 when nothing is left.
2. **After the push** — `push_fast.sh` reads the tree back from GitHub's own comparison of
   the head it started at with the head it finished at, and refuses the run when the commits
   it made do not each carry a file:
   `1 file(s) pushed, but the tree shows 1 commit(s) changing 0 file(s) — an empty or extra
   commit was made` (exit 1). A comparison it cannot read is also a failure, never a pass.

Files over about 100 KB wedge the editor (the page never goes idle and the fill times out with
"tab 1 is busy running the page's own JavaScript"). Those go by the upload route, `up.sh`,
which also takes an explicit commit message. clips.json and idx.js both went that way.

## When a picture needs a note under it

Main, 2 Jan 2027 (12:07). A note goes under a picture only when a reader could take that
picture for the event itself: a stock corridor standing in for a named prison, an ochre
building standing in for a ministry, bare earth standing in for a specific field. A picture
that illustrates a subject without claiming a place — a roll of fabric, a pile of mandarins, a
tunnel — needs no note, because there is nothing for the reader to get wrong.

That is why the count in check_fignote is not a backlog to burn down. It reports pages whose
figure carries no note; most of them do not owe one. The pages that owe one are the frames that
impersonate something, and they are found by looking at the frame, not by counting pages.

Two rules the note itself follows when it is owed: it describes what is in the frame and denies
the story subject ("صورة توضيحية وليست…"), it never asserts a place the frame does not show, and
it never prints a dimension, a byte count, a hash or an outlet's name.

And read the URL the page names before calling a frame broken: most frames sit at the site root
(`https://mawja7.com/<name>.jpg`) and only the older Commons files sit under `/images/`.
Prefixing every frame with `/images/` reports false 404s.
