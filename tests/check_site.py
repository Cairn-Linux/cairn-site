# SPDX-License-Identifier: Apache-2.0
import json
import re
from html.parser import HTMLParser
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
ROOT = REPO / 'site'
class Check(HTMLParser):
    def __init__(self):
        super().__init__()
        self.ids = []; self.refs = []; self.main = 0; self.h1 = 0; self.words = []
    def handle_starttag(self, tag, attributes):
        a = dict(attributes)
        if 'id' in a: self.ids.append(a['id'])
        self.main += tag == 'main'
        self.h1 += tag == 'h1'
        assert tag != 'script', 'This site needs no scripts'
        for key in ('href', 'src'):
            if key in a: self.refs.append(a[key])
    def handle_data(self, data):
        self.words.append(data)

# UTF-8 by name: the page holds a ®, and not every computer reads UTF-8 unasked.
html = (ROOT / 'index.html').read_text(encoding='utf-8')
page = Check()
page.feed(html)
assert page.main == page.h1 == 1
assert len(page.ids) == len(set(page.ids))
for ref in page.refs:
    if ref.startswith('#'): assert ref[1:] in page.ids, ref
    elif ref.startswith('https://'): pass
    else: assert (ROOT / ref).is_file(), ref
assert 'no installer' in html.lower() or 'no public installer' in html.lower()

# The page's words as a reader gets them, with tags gone and spaces evened out.
text = re.sub(r'\s+', ' ', ''.join(page.words))

# Lines the page must keep, word for word. The first is this site's own.
# The next two are the interim privacy wording of Cairn-Linux/cairn#36.
# The rest are the README's of Cairn-Linux/cairn, which Fedora's trademark
# guidelines ask for (ROADMAP P1-14): change them there first, then here.
REQUIRED = [
    'There is no public installer',
    "Cairn's own components do not include telemetry or network reporting.",
    'The complete upstream image is still being audited and may contact upstream update or service endpoints.',
    'Cairn Linux is built on Bazzite, a Universal Blue image derived from Fedora® Linux.',
    'Cairn Linux is not affiliated with, endorsed by, or supported by Bazzite, Universal Blue, Red Hat or the Fedora Project.',
    'The software Cairn Linux provides is not provided or supported by the Fedora Project.',
    'Official Fedora Materials are available through the Fedora Project website at https://fedoraproject.org/.',
    'Fedora is a trademark or registered trademark of Red Hat, Inc., or its subsidiaries in the United States and other countries.',
]
for line in REQUIRED:
    assert line in text, f'The page must keep this line: {line}'
assert 'https://fedoraproject.org/' in page.refs, "Fedora's notice must link to the Fedora Project"
assert text.index('Fedora') == text.index('Fedora®'), 'The first "Fedora" on the page carries the ®'

# Not a present fact until Cairn-Linux/cairn#36 closes, so not on the page.
for claim in ('nothing phones home', 'no network activity', 'never contacts'):
    assert claim not in text.lower(), f'The page must not claim: {claim}'
assert 'No analytics or tracking scripts.' in text, "The footer's own promise about this website stays"

# The page's colours are the brand's: every colour the stylesheet names is
# in brand/tokens.json with the same value, and the stylesheet has no other:
# no hex outside :root, no colour function, none of CSS's basic colour names.
# The rest of CSS's colour names are not looked for.
tokens = json.loads((REPO / 'brand' / 'tokens.json').read_text(encoding='utf-8'))
css = (ROOT / 'assets' / 'style.css').read_text(encoding='utf-8')
declared = dict(re.findall(r'--([a-z-]+):(#[0-9A-Fa-f]{6})\b', css))
assert declared, 'The stylesheet names its colours once, in :root'
for name, value in declared.items():
    assert tokens['color'][name]['hex'].lower() == value.lower(), name
assert len(re.findall(r'#[0-9A-Fa-f]{3,8}\b', css)) == len(declared), 'A colour outside :root'
function = re.search(r'\b(rgba?|hsla?|hwb|lab|lch|oklab|oklch|color|color-mix)\(', css, re.I)
assert not function, f'A colour written as {function.group(0)}...) and not as a brand colour'
BASIC = {'black', 'silver', 'gray', 'grey', 'white', 'maroon', 'red', 'purple', 'fuchsia', 'green',
         'lime', 'olive', 'yellow', 'navy', 'blue', 'teal', 'aqua', 'orange'}
for value in re.findall(r':([^;{}]*)[;}]', css):
    named = BASIC & set(re.findall(r'[a-z]+', re.sub(r'var\([^)]*\)', '', value.lower())))
    assert not named, f'A colour by name, not a brand colour: {sorted(named)} in "{value.strip()}"'
print('PASS: semantic landmarks, unique IDs, local assets and fragment links; required lines, no unverified privacy claim, brand colours')
