# lakelevelsinformation.com

A static site with the water level of lakes in all 50 states. No server and no database: Python (standard library only) turns the files in `data/` into the pages in `public/`.

## How it stays up to date

`.github/workflows/lake-levels.yml` runs several times a day, because GitHub often starts scheduled jobs hours late. It runs `build/update.py`, which reads the agencies' feeds, and commits `data/recent.json` and `data/extra.json`. Cloudflare rebuilds the site after every push to `main`.

If a gauge stops reporting, its page keeps the last good reading with its date, and says so when it is old.

## Cloudflare settings

Workers & Pages, create an application, import this repository.

- Build command: `python3 build/build.py`
- Deploy command: `npx wrangler deploy`
- Production branch: `main`

Then add `lakelevelsinformation.com` (and `www`) under the Worker's Domains. Pages on `*.workers.dev` carry a noindex header, so only the real domain reaches search engines.

## Work on it

    python3 build/update.py     # newest readings (about 5 minutes)
    python3 build/build.py      # writes public/
    python3 build/check.py      # titles, descriptions, links, headings, structured data
    python3 build/qa_data.py    # readings outside a lake's normal range

## Add a blog post

Save one file as `data/blog/<slug>.html` and push. The top of `build/blog.py` shows the format. A post with a future date stays hidden until the daily rebuild on that day. The Blog menu item and section appear with the first published post. `check.py` rejects a post without a table of contents, three questions, three internal links and two sources, or with a year in its title.

## Files

- `data/lakes.json`: one line per lake: name, states, place, gauge, official full level
- `data/facts.json`: dam and size facts (National Inventory of Dams, checked against Wikidata) and search demand
- `data/hist/`: daily levels up to December 14, 2026, in hundredths of a foot, stored as day-to-day changes
- `data/recent.json`: daily levels since then
- `data/recreation.json`: campgrounds, ramps and fish from Recreation.gov
- `build/lakepage.py`, `build.py`, `systems.py`, `guides.py`, `states.py`: the pages
- `build/facts.py`, `pools.py`, `process.py`, `rec.py`, `registry.py`: used once to collect the data. They need working files that are not in the repository.

## Previewing scheduled posts

Posts in `data/blog/` go live by themselves on their date. To see every scheduled post now: `ALL_POSTS=1 python3 build/build.py`, then `python3 build/check.py`. Build again without it before deploying by hand.

Depths are in `data/depths.json` (feet, kind, source, link).
