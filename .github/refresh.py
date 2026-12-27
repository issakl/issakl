"""Render the two dynamic sections of the profile using public GitHub data."""
from alien_snake import snake_chart

import hashlib
import html
import json
import os
import re
import subprocess
import textwrap
import xml.etree.ElementTree as ET
from datetime import datetime, timedelta, timezone
from pathlib import Path

# Five-bit rows in the banner's original pixel font.
GLYPHS = {
    "A": [14, 17, 17, 31, 17, 17, 17],
    "B": [30, 17, 17, 30, 17, 17, 30],
    "C": [15, 16, 16, 16, 16, 16, 15],
    "D": [30, 17, 17, 17, 17, 17, 30],
    "E": [31, 16, 16, 30, 16, 16, 31],
    "F": [31, 16, 16, 30, 16, 16, 16],
    "G": [15, 16, 16, 23, 17, 17, 15],
    "H": [17, 17, 17, 31, 17, 17, 17],
    "I": [31, 4, 4, 4, 4, 4, 31],
    "J": [7, 2, 2, 2, 2, 18, 12],
    "K": [17, 18, 20, 24, 20, 18, 17],
    "L": [16, 16, 16, 16, 16, 16, 31],
    "M": [17, 27, 21, 21, 17, 17, 17],
    "N": [17, 25, 21, 19, 17, 17, 17],
    "O": [14, 17, 17, 17, 17, 17, 14],
    "P": [30, 17, 17, 30, 16, 16, 16],
    "Q": [14, 17, 17, 17, 21, 18, 13],
    "R": [30, 17, 17, 30, 20, 18, 17],
    "S": [15, 16, 16, 14, 1, 1, 30],
    "T": [31, 4, 4, 4, 4, 4, 4],
    "U": [17, 17, 17, 17, 17, 17, 14],
    "V": [17, 17, 17, 17, 17, 10, 4],
    "W": [17, 17, 17, 21, 21, 21, 10],
    "X": [17, 17, 10, 4, 10, 17, 17],
    "Y": [17, 17, 10, 4, 4, 4, 4],
    "Z": [31, 1, 2, 4, 8, 16, 31],
}

FONT = 'font-family="Menlo,Consolas,DejaVu Sans Mono,monospace"'
QUERY = """
query($login:String!, $start:DateTime!, $end:DateTime!) {
  user(login:$login) {
    contributionsCollection(from:$start, to:$end) {
      contributionCalendar {
        weeks { contributionDays { date contributionCount } }
      }
    }
  }
}
"""


def api(*args):
    return json.loads(subprocess.check_output(['gh', 'api', *args]))


def daily_counts(owner, start, end):
    result = api('graphql', '-f', 'query=' + QUERY, '-f', 'login=' + owner,
                 '-f', f'start={start}T00:00:00Z', '-f', f'end={end}T23:59:59Z')
    calendar = result['data']['user']['contributionsCollection']['contributionCalendar']
    counts = {day['date']: day['contributionCount']
              for week in calendar['weeks'] for day in week['contributionDays']}
    # A missing date raises before any files are committed.
    return [counts[str(start + timedelta(days=i))] for i in range(364)]


def text(x, y, value, size, color, anchor='middle'):
    return (f'<text x="{x}" y="{y}" {FONT} font-size="{size}" fill="{color}" '
            f'text-anchor="{anchor}">{html.escape(value)}</text>')


def name_art(name):
    uppercase = name.upper()
    if not re.fullmatch('[A-Z ]+', uppercase):
        return text(500, 151, name, min(77, 1320 // len(name)), '#eff5ff')
    width = sum(32 if ch == ' ' else 56 for ch in uppercase) - 11
    x = 0
    commands = []
    for ch in uppercase:
        if ch == ' ':
            x += 32
            continue
        for y, row in enumerate(GLYPHS[ch]):
            for run in re.finditer('1+', format(row, '05b')):
                length = len(run[0]) * 9
                commands.append(f'M{x + run.start()*9} {y*9}h{length}v9h-{length}z')
        x += 56
    scale = min(1, 820 / width)
    layers = [(4, 5, '#bc398a'), (-3, 2, '#208db3'), (0, 0, '#eff5ff')]
    paths = ''.join(f'<path transform="translate({dx} {dy})" fill="{color}" d="{"".join(commands)}"/>'
                    for dx, dy, color in layers)
    return f'<g transform="translate({500-width*scale/2} {126-32*scale}) scale({scale})">{paths}</g>'


def identity(profile):
    name = ' '.join((profile['name'] or '').split()) or profile['login']
    bio = ' '.join((profile['bio'] or '').split()) or 'AI & Software Engineer'
    lines = textwrap.wrap(bio, width=46, max_lines=2, placeholder='…')
    art = name_art(name)
    for i, line in enumerate(lines):
        size = min(29 if len(lines) == 1 else 21, 1070 // len(line))
        y = 204 if len(lines) == 1 else 188 + 24*i
        art += text(500, y, line, size, '#55f6ed')
    cursor = round(510 + len(line)*size*.30)
    art += (f'<g class="cursor"><rect x="{cursor}" y="{y-size+5}" width="12" '
            f'height="{size-4}" fill="#55f6ed"/></g>')
    return art, f'{name} · {bio} · Explore my portfolio in 3D'


def chart(weeks, start):
    peak = max(1, max(weeks))
    points = [(40+18*i, 257-round(count/peak*111)) for i, count in enumerate(weeks)]
    line = ' L'.join(f'{x} {y}' for x, y in points)
    parts = [f'<path d="M{line}" fill="none" stroke="#7371c8" stroke-width="2"/>']
    for i, ((x, y), count) in enumerate(zip(points, weeks)):
        if not count:
            parts.append(f'<rect x="{x-2}" y="{y-2}" width="4" height="4" fill="#b0bddf"/>')
            continue
        color = '#55f6ed' if count < 20 else '#ff78be' if count < 35 else '#ffc879'
        r = 6 if count < 20 else 10
        animation = 'spark' if i % 2 else 'lit'
        parts.append(f'<path class="{animation}" d="M{x-r} {y}h{2*r}M{x} {y-r}v{2*r}" '
                     f'stroke="{color}" stroke-width="2"/><circle cx="{x}" cy="{y}" r="2" fill="white"/>')
    parts.append('<path d="M30 271H970" stroke="#b0bddf"/>'
                 '<path class="scan" d="M500 271h39" stroke="#55f6ed" stroke-width="2"/>')
    for i in (0, 13, 26, 39, 51):
        month = (start + timedelta(weeks=i)).strftime('%b').upper()
        parts.append(text(40 + 18*i, 302, month, 18, '#b0bddf'))
    return ''.join(parts)


def update(readme, filename, section, art, title, dates=None):
    file = Path('space') / filename
    svg = file.read_text()
    before, rest = svg.split(f'<!-- {section} -->')
    _, after = rest.split(f'<!-- /{section} -->')
    svg = before + f'<!-- {section} -->' + art + f'<!-- /{section} -->' + after
    alt = html.escape(title)
    svg = re.sub('<title>.*?</title>', lambda _: f'<title>{alt}</title>', svg, count=1)
    if dates:
        start, end = dates
        caption = f'{start:%d %b %Y} – {end:%d %b %Y}'.upper()
        svg = re.sub('(<text x="970" y="48"[^>]*>)[^<]+', lambda m: m[1]+caption, svg)
        readme = re.sub(r'from=\d{4}-\d\d-\d\d&to=\d{4}-\d\d-\d\d',
                        f'from={start}&to={end}', readme, count=1)
    ET.fromstring(svg)
    version = hashlib.sha256(svg.encode()).hexdigest()[:12]
    pattern = rf'<img src="(?P<base>(?:https://raw\.githubusercontent\.com/[^/]+/[^/]+/main/)?{re.escape(str(file))})(?:\?v=[a-f0-9]+)?"([^>]*alt=")[^"]*"'
    def replace_image(match):
        return f'<img src="{match[1]}?v={version}"{match[2]}{alt}"'
    readme, matches = re.subn(pattern, replace_image, readme)
    if matches != 1:
        raise ValueError(f'Expected one README image for {file}')
    file.write_text(svg)
    return readme


def main():
    owner = os.environ['OWNER']
    profile = api('users/' + owner)
    file = Path('README.md')
    readme = update(file.read_text(), 'ai-orbit.svg', 'identity', *identity(profile))
    if os.environ['MODE'] == 'all':
        today = datetime.now(timezone.utc).date()
        end = today - timedelta(days=today.weekday()+1)
        start = end - timedelta(days=363)
        days = daily_counts(owner, start, end)
        weeks = [sum(days[i:i+7]) for i in range(0, len(days), 7)]
        readme = update(readme, 'alien-snake.svg', 'snake', snake_chart(days, start),
                        f'Alien snake visiting daily GitHub contributions, {start} through {end}.')
        title = f'Weekly GitHub contributions, {start} through {end}. Open the activity calendar.'
        readme = update(readme, 'constellation.svg', 'activity', chart(weeks, start), title, (start, end))
    file.write_text(readme)


if __name__ == '__main__':
    main()
