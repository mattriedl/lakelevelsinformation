"""Blog. Each post is one file, data/blog/<slug>.html: a JSON block in an HTML comment, then the article.

<!--{"title": "under 70 characters, no year", "h1": "...", "desc": "150 to 160 characters", "date": "2027-01-12", "card": "one line for lists", "lakes": ["lake-mead"], "photo": {"src": "/photos/x.jpg", "alt": "...", "credit": "Name", "license": "CC BY 4.0", "url": "https://commons.wikimedia.org/..."}}-->
<p class="lead">...</p><h2>...</h2>...<details><summary>Question</summary><p>Answer</p></details>

A post with a date in the future stays out of the site. The daily rebuild puts it live on its day.
Numbers that change are written as tokens, so an article never goes stale:
  {{level:lake-mead}} 1,042.61 feet    {{gap:lake-mead}} 186.4 feet below full    {{avg:lake-mead}} 75.9 feet below average for the date
  {{day:lake-mead}} December 30, 2026  {{low:lake-mead}} / {{high:lake-mead}} record level and its date    {{table:lake-mead,lake-powell}} live table
"""
import glob, html, json, os, re
from datetime import date, datetime
from zoneinfo import ZoneInfo
from model import nice
DIR = os.path.dirname(os.path.abspath(__file__)) + '/../data/blog'
MAIN = ('title', 'h1', 'desc', 'date', 'card')


def load(today=None):
    if os.environ.get('ALL_POSTS'): today = date(2099, 1, 1)      # preview every scheduled post
    today = today or datetime.now(ZoneInfo('America/Los_Angeles')).date(); out = []
    for f in glob.glob(DIR + '/*.html'):
        s = open(f, encoding='utf-8').read(); m = re.match(r'\s*<!--(\{.*?\})-->', s, re.S)
        if not m: raise SystemExit(f'{f}: no JSON block at the top')
        p = json.loads(m[1]); miss = [k for k in MAIN if not p.get(k)]
        if miss: raise SystemExit(f'{f}: missing {miss}')
        p.update(slug=os.path.basename(f)[:-5], body=s[m.end():].strip(), day=date.fromisoformat(p['date']))
        if p['day'] <= today: out.append(p)
    return sorted(out, key=lambda p: (p['date'], p['slug']), reverse=True)


def fill(body, by, lake_table, feet, n2):
    def one(m):
        k, a = m[1], m[2].split(',')
        if any(s not in by for s in a): raise SystemExit(f'blog: unknown lake in {m[0]}')
        l = by[a[0]]; side = lambda x, w: f'{feet(x)} {"above" if x > 0 else "below"} {w}' if abs(x) >= .1 else f'level with {w}'
        if k == 'table': return lake_table([by[s] for s in a], True, False)
        if k == 'level': return f'{n2(l.now)} feet'
        if k == 'day': return nice(l.day)
        if k == 'gap' and l.gap is not None: return side(l.gap, 'full')
        if k == 'avg' and l.vs is not None: return side(l.vs, 'average for the date')
        if k in ('low', 'high'): v, d = (l.rec_lo if k == 'low' else l.rec_hi)[:2]; d = d if isinstance(d, date) else date.fromisoformat(str(d)); return f'{n2(v)} feet on {nice(d)}'
        raise SystemExit(f'blog: no value for {m[0]}')
    return re.sub(r'\{\{(\w+):([\w,-]+)\}\}', one, body)


def cards(posts, tag='h2'):
    return ''.join(f'<{tag}><a href="/blog/{p["slug"]}/">{html.escape(p["h1"])}</a></{tag}><p>{html.escape(p["card"])} <small>{nice(p["day"])}</small></p>' for p in posts)


def build(shell, posts, by, lake_table, feet, n2):
    e = html.escape; org = {'@type': 'Organization', 'name': 'Lake Levels Information', 'url': shell.url('/')}
    if not posts: return
    for p in posts:
        ids = set()
        def anchor(m):
            i = re.sub(r'[^a-z0-9]+', '-', html.unescape(re.sub('<[^>]+>', '', m[1])).lower()).strip('-')[:50]; ids.add(i); return f'<h2 id="{i}">{m[1]}</h2>'
        body = re.sub(r'<h2>(.*?)</h2>', anchor, fill(p['body'], by, lake_table, feet, n2)); u = f'/blog/{p["slug"]}/'; ph = p.get('photo')
        toc = ''.join(f'<li><a href="#{i}">{t}</a></li>' for i, t in re.findall(r'<h2 id="([^"]+)">(.*?)</h2>', body))
        fig = f'<figure class="photo"><img src="{e(ph["src"])}" alt="{e(ph["alt"])}" width="{ph["w"]}" height="{ph["h"]}"><figcaption>{e(ph["cap"]) + " " if ph.get("cap") else ""}Photo: <a href="{e(ph["url"])}">{e(ph["credit"])}</a>, {e(ph["license"])}</figcaption></figure>' if ph else ''
        qa = [(html.unescape(q), html.unescape(re.sub('<[^>]+>', '', a)).strip()) for q, a in re.findall(r'<details[^>]*><summary>(.*?)</summary>(.*?)</details>', body, re.S)]
        near = [by[s] for s in p.get('lakes', []) if s in by]; mod = max([p['date']] + ([max(l.day for l in near).isoformat()] if '{{' in p['body'] and near else []))
        rel = sorted((o for o in posts if o is not p), key=lambda o: -len(set(o.get('lakes', [])) & set(p.get('lakes', []))))[:4]
        ld = [{'@context': 'https://schema.org', '@type': 'BlogPosting', 'headline': p['h1'], 'description': p['desc'], 'url': shell.url(u), 'datePublished': p['date'], 'dateModified': mod, 'author': org, 'publisher': org, 'image': shell.url(ph['src'] if ph else '/share.png')}]
        if qa: ld.append({'@context': 'https://schema.org', '@type': 'FAQPage', 'mainEntity': [{'@type': 'Question', 'name': q, 'acceptedAnswer': {'@type': 'Answer', 'text': a}} for q, a in qa]})
        shell(u, p['title'], p['desc'], f'<div class="w"><nav class="crumb"><a href="/">Lake levels</a> &rsaquo; <a href="/blog/">Blog</a> &rsaquo; {e(p["h1"])}</nav><section style="padding-top:14px"><h1>{e(p["h1"])}</h1><p class="note">Published {nice(p["day"])}{". Lake levels on this page update every day" if "{{" in p["body"] else ""}.</p>{fig}<nav class="toc" style="margin:1em 0;padding:12px 16px" aria-label="On this page"><ul>{toc}</ul></nav><article class="prose post">{body}</article></section>'
              + (f'<section><h2>Lakes in this article</h2>{lake_table(near, True, False)}</section>' if near and '{{table' not in p['body'] else '') + (f'<section><h2>More from the blog</h2><ul>{"".join(f"<li><a href={chr(34)}/blog/{o["slug"]}/{chr(34)}>{e(o["h1"])}</a></li>" for o in rel)}</ul></section>' if rel else '') + '</div>',
              crumbs=[('Blog', '/blog/'), (p['h1'], u)], ld=ld, day=mod)
    shell('/blog/', 'Lake Levels Blog: Droughts, Drawdowns, Records & Fishing', 'Articles about lakes and reservoirs across the country: why levels rise and fall, records set by drought and flood, drowned towns, and fishing and boating.', f'<div class="w"><nav class="crumb"><a href="/">Lake levels</a> &rsaquo; Blog</nav><section class="prose" style="padding-top:14px"><h1>Lake levels blog</h1><p class="lead">Why lakes rise and fall, told with the daily readings.</p>{cards(posts)}</section></div>', crumbs=[('Blog', '/blog/')], day=posts[0]['date'])
