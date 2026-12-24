"""Hourly GitHub commits over the last 365 calendar days in Beijing."""
from datetime import datetime, time, timedelta, timezone
import json
import subprocess
from time import sleep
from xml.etree import ElementTree as E
from zoneinfo import ZoneInfo

TZ = ZoneInfo('Asia/Shanghai')
N = '{http://www.w3.org/2000/svg}'


def search(start, end, page):
    query = f'author:Mufanc author-date:{start:%Y-%m-%dT%H:%M:%SZ}..{end:%Y-%m-%dT%H:%M:%SZ}'
    command = [
        'gh', 'api', '--method', 'GET', 'search/commits', '-f', f'q={query}',
        '-f', 'sort=author-date', '-F', 'per_page=100', '-F', f'page={page}',
    ]
    result = subprocess.run(command, capture_output=True, timeout=45)
    if result.returncode and b'rate limit' in result.stderr.lower():
        sleep(65)
        result = subprocess.run(command, capture_output=True, timeout=45)
    result.check_returncode()
    return json.loads(result.stdout)


def commits(start, end):
    page = 1
    while True:
        data = search(start, end, page)
        total = data['total_count']
        if total > 1000 or data['incomplete_results']:
            # Split timed-out searches and GitHub's 1,000-result cap at inclusive boundaries.
            if start == end or (data['incomplete_results'] and end - start < timedelta(days=1)):
                raise ValueError('Incomplete commit search')
            middle = start + timedelta(seconds=int((end - start).total_seconds()) // 2)
            yield from commits(start, middle)
            yield from commits(middle + timedelta(seconds=1), end)
            return
        if len(data['items']) != min(100, total - (page - 1) * 100):
            raise ValueError('Unexpected commit search page size')
        for item in data['items']:
            yield item['sha'], item['commit']['author']['date']
        if page * 100 >= total:
            return
        page += 1


def hourly_counts(now):
    first = now.astimezone(TZ).date() - timedelta(days=364)
    start = datetime.combine(first, time.min, TZ).astimezone(timezone.utc)
    end = now.astimezone(timezone.utc).replace(microsecond=0)
    counts = [0] * 24
    seen = set()
    for sha, stamp in commits(start, end):
        authored = datetime.fromisoformat(stamp.replace('Z', '+00:00'))
        if start <= authored <= end and sha not in seen:
            counts[authored.astimezone(TZ).hour] += 1
            seen.add(sha)
    if not seen:
        raise ValueError('No commits found; check GitHub access before publishing')
    return counts


def panel(counts, dark):
    if len(counts) != 24 or any(type(n) is not int or n < 0 for n in counts) or not any(counts):
        raise ValueError('Expected 24 hourly commit counts')
    accent, muted, grid, sky, gold, glow = (
        ('#69b5ff', '#919ba7', '#212a35', '#588dc5', '#ffbd58', '#805025') if dark else
        ('#0969da', '#6b7785', '#edf1f5', '#8ab6f4', '#eaa029', '#ffe9a8')
    )
    root = E.Element(N + 'g', {'id': 'commit-rhythm', 'role': 'img', 'aria-labelledby': 'rhythm-title rhythm-desc'})

    def el(tag, **attrs):
        return E.SubElement(root, N + tag, {k.replace('_', '-'): str(v) for k, v in attrs.items()})

    def text(x, y, value, fill=muted, anchor='middle', size=11):
        el('text', x=x, y=y, fill=fill, text_anchor=anchor, font_size=size,
           font_family='Menlo,Consolas,monospace').text = value

    el('title', id='rhythm-title').text = 'Hourly commits over the last 365 days (UTC+8)'
    el('desc', id='rhythm-desc').text = 'Git author time, deduplicated by SHA. ' + ', '.join(
        f'{h:02}:00 {n}' for h, n in enumerate(counts))
    text(28, 339, '$ git rhythm', accent, 'start')
    text(872, 339, 'HOURLY COMMITS · 365 DAYS · UTC+8', muted, 'end', 10)
    el('style').text = """
      @keyframes rhythm-orbit { to { stroke-dashoffset: -1000 } }
      @keyframes rhythm-glint { from { opacity: .35 } to { opacity: 1 } }
      @media (prefers-reduced-motion: no-preference) {
        #rhythm-orbit { animation: rhythm-orbit 14s linear infinite }
        #commit-rhythm .spark { animation: rhythm-glint 3s ease-in-out infinite alternate }
      }
    """
    peak = max(counts)
    step = max(1, round(peak / 30) * 10 if peak >= 20 else peak // 3)
    # Keep each bar clear of the solar markers even when the peak shifts.
    ordered = counts[12:] + counts[:12]
    scale = 120 / peak
    for i, n in enumerate(ordered):
        distance = min(abs(i + .5 - 6), abs(i + .5 - 18))
        if n and distance < 3:
            scale = min(scale, (64 + 20 * int(distance)) / n)
    for v in range(0, peak + 1, step):
        y = round(514 - v * scale, 2)
        el('path', d=f'M54 {y}H858', stroke=grid)
        text(47, y + 4, str(v), anchor='end')

    for i, n in enumerate(ordered):
        x, h, hour = 59.5 + 33.5 * i, round(n * scale, 2), (12 + i) % 24
        bar = el('rect', x=x, y=round(514 - h, 2), width=22.5, height=h, rx=min(3, h / 2),
                 fill=accent, opacity=round(.28 + .72 * n / peak, 3))
        E.SubElement(bar, N + 'title').text = f'{hour:02}:00–{(hour + 1) % 24:02}:00 · {n} commits'
    for i in range(25):
        x = 54 + 33.5 * i
        el('path', d=f'M{x} 514v{2 if i % 3 else 4}', stroke=accent if i == 12 else sky)
        if i % 3 == 0:
            text(x, 534, f'{(i + 12) % 24:02}', accent if i == 12 else muted)

    for x in (255, 456, 657):
        el('path', d=f'M{x} {383 if x == 456 else 447}V514', stroke=sky, stroke_dasharray='2 4', opacity='.65')
    arc = 'M272 423 Q456 311 640 423'
    el('path', d=arc, stroke=sky, fill='none', stroke_dasharray='2 5', stroke_linecap='round')
    el('path', id='rhythm-orbit', d=arc, pathLength=1000, stroke=accent, fill='none',
       stroke_width='3.4', stroke_dasharray='.25 999.75', stroke_linecap='round')
    for x, arrow in [(255, 'M-3 -20l3 3 3-3'), (657, 'M-3 -20l3-3 3 3')]:
        el('path', transform=f'translate({x} 434)', fill=glow, stroke=gold, stroke_width='1.5',
           stroke_linecap='round', stroke_linejoin='round',
           d='M-8 0a8 8 0 0 1 16 0Z M-17 0h34m-29 4h6m3 0h12m-13 4h7 '
             'M-15 -5l3 1 M-11 -11l2 2 M-6 -14l1 3 M6 -14l-1 3 M11 -11l-2 2 M15 -5l-3 1 M0 -23v6 ' + arrow)
    el('circle', cx=456, cy=367, r=15, fill='#0d1117' if dark else '#fff')
    el('path', d='M455 356a11 11 0 1 0 12 12a8.7 8.7 0 0 1-12-12Z',
       fill='#274d76' if dark else '#c5dffd', stroke=accent, stroke_width=1.6, stroke_linejoin='round')
    for i, (x, y, size) in enumerate([(309,404,2), (345,413,4), (376,386,2), (399,395,4),
                                      (422,377,3), (463,361,3), (481,379,4), (506,367,2),
                                      (559,396,3), (580,413,2), (601,394,3)]):
        star = el('path', d='M0 -1Q.1 -.1 1 0Q.1 .1 0 1Q-.1 .1 -1 0Q-.1 -.1 0 -1Z',
                  transform=f'translate({x} {y}) scale({size})', fill=accent, opacity='.7')
        star.set('class', 'spark')
        star.set('style', f'animation-delay:-{i * 0.75}s')
    return root
