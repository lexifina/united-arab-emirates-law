"""Add the Preamble (الديباجة) of the Constitution of the United Arab Emirates to الدستور/preamble.md.

Run from the repository root, with standard-library Python 3.10 or later:

    python -X utf8 tools/constitution/append.py --src DIR            # fetch, write, check
    python -X utf8 tools/constitution/append.py --src DIR --commit   # ... and commit

The official legislation portal (uaelegislation.gov.ae), whose text الدستور/ holds, and the Ministry of Justice's copy
refuse requests from here, so the Preamble is taken from the Constitute Project's Arabic text (the Constitution of
1971 as amended to 2009; the Preamble has not been amended). Its spelling follows that publisher (for example
"امارات" without hamza), not the portal's.

1. Fetches SOURCE into DIR (unless already there).
2. Takes the paragraphs (`<p class="content">`) under the heading الديباجة, up to the first article heading, leaving
   out the publisher's topic labels, and writes them, one per line, under `# الديباجة`.
3. Checks that every line equals the page's paragraph (whitespace normalised) and prints "N/N match".
4. --commit: one commit authored by the Constitution (signed 18 July 1971, in force 2 December 1971), dated noon
   UAE time on 2 December 1971, committer Lexifina dated now (never earlier than HEAD's); `Kind: constitution`.
"""
import argparse
import datetime as dt
import hashlib
import html
import os
import re
import subprocess
import sys
import urllib.request
from pathlib import Path

SOURCE = 'https://www.constituteproject.org/constitution/United_Arab_Emirates_2009?lang=ar'
OUT = Path('الدستور') / 'preamble.md'


def clean(s):
    return re.sub(r'\s+', ' ', html.unescape(re.sub(r'<[^>]+>', '', s))).strip()


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--src', required=True)
    ap.add_argument('--commit', action='store_true')
    a = ap.parse_args()
    f = Path(a.src) / 'United_Arab_Emirates_2009_ar.html'
    if not f.exists():
        req = urllib.request.Request(SOURCE, headers={'User-Agent': 'Mozilla/5.0'})
        f.write_bytes(urllib.request.urlopen(req, timeout=120).read())
    raw = f.read_bytes()
    sha = hashlib.sha256(raw).hexdigest()
    page = re.sub(r'(?s)<div class="section-topic">.*?</div>', '', raw.decode('utf-8'))
    items = [(m.group(1), clean(m.group(2))) for m in
             re.finditer(r'(?s)<(h[23]|p class="content")[^>]*>(.*?)</(?:h[23]|p)>', page)]
    start = [i for i, (k, t) in enumerate(items) if k.startswith('h') and t == 'الديباجة'][0]
    paras = []
    for k, t in items[start + 1:]:
        if k.startswith('h'):
            break
        paras.append(t)
    if not paras or not paras[0].startswith('نحن حكام'):
        sys.exit('preamble not found')
    OUT.write_text('# الديباجة\n' + '\n'.join(paras) + '\n', encoding='utf-8', newline='\n')
    held = OUT.read_text(encoding='utf-8').splitlines()[1:]
    ok = sum(1 for x, y in zip(held, paras) if x == y)
    print('%d/%d match; sha256 %s' % (ok, len(paras), sha[:16]))
    if ok != len(paras):
        sys.exit('mismatch')
    if not a.commit:
        return
    head_cd = int(subprocess.check_output(['git', 'log', '-1', '--format=%ct'], text=True).strip())
    now = max(int(dt.datetime.now(dt.timezone.utc).timestamp()), head_cd)
    msg = ('الدستور: الديباجة (Preamble)\n\n'
           'The Preamble of the Constitution ("نحن حكام امارات ..."), %d paragraphs, from the Constitute\n'
           'Project\'s Arabic text (1971 as amended to 2009; the Preamble is unamended). The official portal\n'
           'refuses requests from here; the spelling is the publisher\'s. Checked against the page (%d/%d).\n\n'
           'In-force: 1971-12-02\nIn-force-basis: promulgated 2 December 1971 (WIPO Lex record of the Constitution, adopted December 2, 1971)\nSource: %s\nSource-sha256: %s\nKind: constitution\n'
           % (len(paras), ok, len(paras), SOURCE, sha))
    env = dict(os.environ, GIT_AUTHOR_NAME='دستور دولة الإمارات العربية المتحدة (1971)',
               GIT_AUTHOR_EMAIL='constitution-1971@uaelegislation.invalid',
               GIT_AUTHOR_DATE='1971-12-02T12:00:00+04:00', GIT_COMMITTER_NAME='Lexifina',
               GIT_COMMITTER_EMAIL='united-arab-emirates-law@lexifina.com', GIT_COMMITTER_DATE='@%d +0000' % now)
    subprocess.run(['git', 'add', str(OUT).replace(os.sep, '/'), 'tools/constitution/append.py'], check=True)
    subprocess.run(['git', '-c', 'user.name=Lexifina', '-c', 'user.email=united-arab-emirates-law@lexifina.com',
                    '-c', 'core.autocrlf=false', 'commit', '-q', '-F', '-'], input=msg, text=True, env=env, check=True)
    print(subprocess.check_output(['git', 'log', '-1', '--format=%H %ad|%cd'], text=True).strip())


if __name__ == '__main__':
    main()
