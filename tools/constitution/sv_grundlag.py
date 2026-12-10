"""Write the Swedish text of Finlands grundlag (731/1999) from the Finlex open data into laki/1999/731/sv/.

    python -X utf8 tools/constitution/sv_grundlag.py <download dir> <out dir>

Fetches the Swedish consolidation (statute-consolidated/1999/731/swe@20180817, the same version as the Finnish text
in laki/1999/731/), renders it with this repository's own parser and layout (tools/replay.py parse_act,
tools/build.py files_of; Finlex's amendment labels such as "(5.10.2018/817)" left out, as in the Finnish files), and
checks that the words of the consolidation (letters and digits, casefolded, labels left out) are the words of the
files, in the same order. Run from the repository root (it imports tools/).
"""
import hashlib, os, re, sys, urllib.request
import xml.etree.ElementTree as ET
sys.path.insert(0, 'tools')
import build as B, replay as R

URL = 'https://opendata.finlex.fi/finlex/avoindata/v1/akn/fi/act/statute-consolidated/1999/731/swe@20180817'


def words(s):
    return re.findall(r'[^\W_]+', s.casefold())


def main():
    d, out = sys.argv[1], sys.argv[2]
    f = os.path.join(d, 'grundlag-731-1999-swe.xml')
    if not os.path.exists(f):
        urllib.request.urlretrieve(URL, f)
    raw = open(f, 'rb').read()
    print('sha256', hashlib.sha256(raw).hexdigest())
    root = ET.fromstring(raw)
    act = R.parse_act(root, notes_ok=True)
    files = B.files_of(act, B.intro_of(root))
    files = {n: B.INLINE_LABEL.sub('', t) for n, t in files.items()}
    os.makedirs(out, exist_ok=True)
    for n, t in files.items():
        open(os.path.join(out, n), 'w', encoding='utf-8', newline='\n').write(t)
    # check: body words of the XML (docTitle, preamble, chapters) == words of the files minus layout words
    src = []
    secs = [root.find('.//' + B.N + 'docTitle'), root.find('.//' + B.N + 'preamble')]
    secs += list(root.iter(B.N + 'section'))
    for el in secs:
        if el is not None:
            src += words(re.sub(r'\(\d{1,2}\.\d{1,2}\.\d{4}/\d+\)', ' ', ' '.join(el.itertext())))
    mine = []
    for n in sorted(files, key=lambda n: (n != 'johdanto.md', n)):
        t = re.sub(r'(?m)^Luku: .*$', '', files[n])
        mine += words(t)
    print('words', len(src), len(mine), 'match' if src == mine else 'DIFFER')
    if src != mine:
        k = next(i for i in range(min(len(src), len(mine))) if src[i] != mine[i])
        print(src[k - 5:k + 5], mine[k - 5:k + 5])
    print('%d files' % len(files))


if __name__ == '__main__':
    main()
