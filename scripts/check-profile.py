"""Validate generated SVGs before publishing: python3 scripts/check-profile.py dist."""
import base64
import sys
from pathlib import Path
from xml.etree import ElementTree as E

root = Path(sys.argv[1] if len(sys.argv) > 1 else 'dist')
ns = '{http://www.w3.org/2000/svg}'
for theme in ('light', 'dark'):
    svg = E.parse(root / f'profile-{theme}.svg').getroot()
    images = svg.findall(ns + 'image')
    assert len(images) == 1, 'Expected only the static toolchain as an image'
    for image in images:
        href = image.get('href')
        assert href.startswith('data:image/svg+xml;base64,'), 'External image dependency'
        E.fromstring(base64.b64decode(href.split(',', 1)[1]))
    snake_root = svg.find(f"{ns}svg[@id='contribution-snake']")
    assert snake_root is not None, 'Snake must be inline, not an image resource'
    snake = E.tostring(snake_root)
    assert b'@keyframes' in snake and b'infinite' in snake, 'Snake animation lost'
    rhythm = svg.find(f"{ns}g[@id='commit-rhythm']")
    assert rhythm is not None and len(rhythm.findall(ns + 'rect')) == 24
    assert rhythm.find(f"{ns}path[@id='rhythm-orbit']") is not None
    print(f'{theme}: self-contained, snake and hourly commits verified')

    usage = svg.find(f"{ns}svg[@id='codex-usage']")
    assert usage is not None and len(usage.findall(ns + 'rect')) == 365
    ids = [e.get('id') for e in svg.iter() if e.get('id')]
    assert len(ids) == len(set(ids)), 'Duplicate SVG IDs'
