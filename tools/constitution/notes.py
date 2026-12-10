"""Write laki/1999/731/notes.json: Finlex's amendment notes for Suomen perustuslaki (731/1999).

    python -X utf8 tools/constitution/notes.py <download dir> <out notes.json>

From the Finnish consolidation in the Finlex open data (statute-consolidated/1999/731/fin@20180817): every heading,
section or subsection that carries Finlex's amendment label (finlex:originalVersionLabel, printed in the text as
e.g. "(5.10.2018/817)"), with the label word for word, and the list of amending acts with Finlex's editorial note
("muutt. 9 ja 38 §:ää") and entry-into-force day. The consolidation marks no section or subsection as repealed, so
the status list is empty. Stdlib only.
"""
import hashlib, json, os, re, sys, urllib.request
import xml.etree.ElementTree as ET

URL = 'https://opendata.finlex.fi/finlex/avoindata/v1/akn/fi/act/statute-consolidated/1999/731/fin@20180817'
AKN = '{http://docs.oasis-open.org/legaldocml/ns/akn/3.0}'
FIN = '{http://data.finlex.fi/schema/finlex}'


def where(eid):
    m = re.match(r'chp_(\d+)__sec_(\d+)(?:__(heading|subsec_(\d+)))?', eid)
    ch, sec, part, sub = m.groups()
    s = '%s §' % sec
    if part == 'heading':
        s += ', otsikko'
    elif sub:
        s += ', %s momentti' % sub
    return s + ' (%s luku)' % ch


def main():
    d, out = sys.argv[1], sys.argv[2]
    f = os.path.join(d, 'perustuslaki-731-1999-fin.xml')
    if not os.path.exists(f):
        urllib.request.urlretrieve(URL, f)
    raw = open(f, 'rb').read()
    root = ET.fromstring(raw)
    notes = []
    for el in root.iter():
        lab = el.get(FIN + 'originalVersionLabel')
        if lab and el.get('eId'):
            notes.append({'provision': where(el.get('eId')), 'note': '(%s)' % lab, 'source': URL})
    amended = root.find('.//' + FIN + 'amendedBy')
    for ref in (amended.iter(FIN + 'statuteReference') if amended is not None else []):
        r = ref.find(FIN + 'ref')
        day = ref.find('.//' + FIN + 'dateEntryIntoForce')
        ed = ref.find(FIN + 'noteEditorial')
        if r is None:
            continue
        txt = 'Muutettu lailla %s, voimaan %s' % (r.text, day.text if day is not None else '?')
        if ed is not None:
            txt += '; %s' % ed.text
        notes.append({'provision': 'laki (muutossäädökset)', 'note': txt, 'source': URL,
                      'in_force': day.get('date') if day is not None else None})
    json.dump({'status': [], 'notes': notes}, open(out, 'w', encoding='utf-8', newline='\n'), ensure_ascii=False,
              indent=2)
    print(hashlib.sha256(raw).hexdigest(), len(notes), 'notes')


if __name__ == '__main__':
    main()
