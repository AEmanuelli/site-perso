"""Garde l'anglais, l'espagnol et l'italien du site alignés sur le français.

Le français est la langue source. Ce script repère les textes français nouveaux ou modifiés
dans index.html, cours.html et data/cv.json, et met à jour leurs traductions.

    python3 tools/i18n.py check     # liste ce qui est à traduire (code de sortie 1 s'il y en a)
    python3 tools/i18n.py update    # traduit avec l'API Claude (variable ANTHROPIC_API_KEY), écrit les fichiers
    python3 tools/i18n.py lock      # enregistre l'état actuel comme traduit (après une relecture à la main)

Ce qui est suivi :
  - dans les pages, chaque objet {fr:'…', en:'…', es:'…', it:'…'} du script, et le dictionnaire T ;
  - dans data/cv.json, chaque champ qui a une valeur "fr" (texte ou liste de textes).
Les mots-clés (words, tags, tx), les libellés (labels) et les compétences (skills) se modifient à la main.
"""
import hashlib, json, os, re, sys, urllib.request

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
PAGES = ['index.html', 'cours.html']
CV = 'data/cv.json'
LOCK = os.path.join(ROOT, 'tools', 'i18n-lock.json')
TARGETS = ['en', 'es', 'it']
MARK = '/* ---------- Textes ---------- */'
STR = r"""'(?:[^'\\\n]|\\.)*'|"(?:[^"\\\n]|\\.)*"|`(?:[^`\\]|\\.)*`"""
OBJ = re.compile(r"\{\s*fr\s*:\s*(" + STR + r")((?:\s*,\s*(?:en|es|it)\s*:\s*(?:" + STR + r"))*)\s*\}")
PAIR = re.compile(r"\s*,\s*(en|es|it)\s*:\s*(" + STR + r")")

STYLE = """Tu traduis le site personnel d'Alexis Emanuelli (chercheur en sciences cognitives, professeur de maths, comédien).
Langue source : français. Langues cibles :
- en : anglais britannique (colour, theatre, modelling), sobre ;
- es : espagnol d'Amérique latine, neutre, tutoiement (tú) ;
- it : italien, tutoiement (tu).
Règles : garde le sens exact et le ton sobre, sans exagération ; ne traduis pas les noms propres, les titres d'œuvres et d'articles,
les noms d'institutions (ENS-PSL, CERCO, IBENS, Conservatoire W. A. Mozart, IPESUP…) ; garde les balises HTML telles quelles ;
écris les nombres à la manière de chaque langue (fr 180 000, en 180,000, es 180 000, it 180.000) ;
« mention Très bien » reste en français (« mención Très bien », « menzione Très bien ») ; les intitulés de diplôme suivent les traductions déjà présentes.
Les traductions actuelles, quand il y en a, correspondent peut-être à une version précédente du français : modifie-les le moins possible."""


def sha(x):
    return hashlib.sha1(json.dumps(x, ensure_ascii=False).encode()).hexdigest()[:16]


def unq(lit):
    q, body = lit[0], lit[1:-1]
    return re.sub(r'\\(.)', lambda m: {'n': '\n'}.get(m.group(1), m.group(1)), body)


def jsq(v):
    if "'" in v and '"' not in v:
        return '"' + v.replace('\\', '\\\\') + '"'
    return "'" + v.replace('\\', '\\\\').replace("'", "\\'") + "'"


# ---------- dictionnaire T des pages ----------
def scan_value(s, i):
    """Renvoie la fin d'une valeur JS qui commence en i (s'arrête à la virgule ou à l'accolade de niveau 0)."""
    depth, n = 0, len(s)
    while i < n:
        c = s[i]
        if c in '\'"`':
            m = re.compile(STR).match(s, i)
            i = m.end() if m else i + 1
            continue
        if c in '([{':
            depth += 1
        elif c in ')]}':
            if depth == 0:
                return i
            depth -= 1
        elif c == ',' and depth == 0:
            return i
        i += 1
    return i


def match_brace(s, i):
    """Indice de l'accolade qui ferme le bloc ouvert juste avant i."""
    depth, n = 0, len(s)
    while i < n:
        c = s[i]
        if c in '\'"`':
            m = re.compile(STR).match(s, i)
            i = m.end() if m else i + 1
            continue
        if c in '([{':
            depth += 1
        elif c in ')]}':
            if depth == 0:
                return i
            depth -= 1
        i += 1
    return i


def t_blocks(js):
    """Positions des blocs fr/en/es/it du dictionnaire T : {lang: (début, fin)}."""
    m = re.search(r"const T = \{", js)
    if not m:
        return None, {}
    out, i = {}, m.end()
    while True:
        mm = re.compile(r"\s*,?\s*(fr|en|es|it)\s*:\s*\{").match(js, i)
        if not mm:
            break
        start = mm.end()
        end = match_brace(js, start)         # l'accolade fermante du bloc
        out[mm.group(1)] = (start, end)
        i = end + 1
    return (m.start(), i), out


def t_entries(js, a, b):
    """Entrées texte d'un bloc : {clé: (début_val, fin_val, texte)} ; les fonctions sont ignorées."""
    out, i = {}, a
    while i < b:
        m = re.compile(r"[\s,]*([A-Za-z_]\w*)\s*:\s*").match(js, i)
        if not m or m.end() > b:
            break
        v0 = m.end()
        v1 = scan_value(js, v0)
        val = js[v0:v1].strip()
        if re.fullmatch(STR, val):
            out[m.group(1)] = (v0, v0 + len(js[v0:v1].rstrip()), unq(val))
        i = v1 + 1
    return out


def page_units(path):
    src = open(path, encoding='utf-8').read()
    s0 = src.index(MARK)
    s1 = src.index('</script>', s0)
    js = src[s0:s1]
    units = []
    tspan, blocks = t_blocks(js)
    if blocks.get('fr'):
        ent = {L: t_entries(js, *blocks[L]) for L in blocks}
        for k, (_, _, fr) in ent['fr'].items():
            units.append({'kind': 'T', 'key': k, 'fr': fr, 'cur': {L: ent.get(L, {}).get(k, (0, 0, None))[2] for L in TARGETS}})
    for m in OBJ.finditer(js):
        if tspan and tspan[0] <= m.start() < tspan[1]:
            continue
        cur = {k: unq(v) for k, v in PAIR.findall(m.group(2))}
        units.append({'kind': 'O', 'span': (s0 + m.start(), s0 + m.end()), 'frlit': m.group(1), 'fr': unq(m.group(1)),
                      'cur': {L: cur.get(L) for L in TARGETS}})
    return src, units


def page_write(path, src, units, tr):
    """Réécrit les objets et les entrées de T traduits (de la fin vers le début pour garder les positions)."""
    s0 = src.index(MARK)
    edits = []
    for u in units:
        if u['id'] not in tr:
            continue
        new = tr[u['id']]
        if u['kind'] == 'O':
            a, b = u['span']
            body = '{fr:' + u['frlit'] + ''.join(f", {L}:{jsq(new[L])}" for L in TARGETS) + '}'
            edits.append((a, b, body))
    js = src[s0:src.index('</script>', s0)]
    tspan, blocks = t_blocks(js)
    for u in units:
        if u['kind'] != 'T' or u['id'] not in tr:
            continue
        for L in TARGETS:
            if L not in blocks:
                continue
            ent = t_entries(js, *blocks[L])
            if u['key'] in ent:
                a, b, _ = ent[u['key']]
                edits.append((s0 + a, s0 + b, jsq(tr[u['id']][L])))
            else:
                end = blocks[L][1]
                edits.append((s0 + end, s0 + end, f",\n {u['key']}:{jsq(tr[u['id']][L])}\n"))
    for a, b, body in sorted(edits, key=lambda e: -e[0]):
        src = src[:a] + body + src[b:]
    open(path, 'w', encoding='utf-8').write(src)


# ---------- data/cv.json ----------
SKIP = {'labels', 'skills', 'words', 'tags', 'tx', 'person', 'order'}


def cv_units(d, path=(), key=()):
    """path sert à écrire (indices), key sert d'identifiant stable (id des éléments plutôt que leur rang)."""
    out = []
    if isinstance(d, dict):
        if 'fr' in d and (isinstance(d['fr'], str) or (isinstance(d['fr'], list) and all(isinstance(x, str) for x in d['fr']))):
            out.append({'kind': 'C', 'path': path, 'key': '/'.join(map(str, key)), 'fr': d['fr'], 'cur': {L: d.get(L) for L in TARGETS}})
        for k, v in d.items():
            if k in SKIP or (k in ('fr', 'en', 'es', 'it') and isinstance(v, (str, list))):
                continue
            out += cv_units(v, path + (k,), key + (k,))
    elif isinstance(d, list):
        for i, v in enumerate(d):
            out += cv_units(v, path + (i,), key + ((v.get('id', i) if isinstance(v, dict) else i),))
    return out


def cv_set(d, path, tr):
    for p in path:
        d = d[p]
    for L in TARGETS:
        d[L] = tr[L]


# ---------- état et traduction ----------
def collect():
    units = []
    for f in PAGES:
        p = os.path.join(ROOT, f)
        if not os.path.exists(p):
            continue
        src, us = page_units(p)
        for u in us:
            u['file'] = f
            u['id'] = f"{f}:{u['kind']}:{u.get('key') or sha(u['fr'])}"
            units.append(u)
    cv = json.load(open(os.path.join(ROOT, CV), encoding='utf-8'))
    for u in cv_units(cv):
        u['file'] = CV
        u['id'] = CV + ':' + u['key']
        units.append(u)
    return units


def load_lock():
    try:
        return json.load(open(LOCK, encoding='utf-8'))
    except FileNotFoundError:
        return {}


def stale(units, lock):
    out = []
    for u in units:
        missing = [L for L in TARGETS if not u['cur'].get(L)]
        if missing or lock.get(u['id']) != sha(u['fr']):
            out.append(u)
    return out


def translate(items):
    key = os.environ.get('ANTHROPIC_API_KEY')
    if not key:
        sys.exit('ANTHROPIC_API_KEY manquant : rien n\'a été traduit.')
    model = os.environ.get('I18N_MODEL', 'claude-sonnet-5-5')
    out = {}
    for i in range(0, len(items), 40):
        batch = [{'id': u['id'], 'fr': u['fr'], 'actuel': {L: u['cur'].get(L) for L in TARGETS}} for u in items[i:i + 40]]
        prompt = ("Traduis chaque élément. Si 'fr' est une liste, renvoie des listes de même longueur. "
                  "Réponds uniquement en JSON : [{\"id\": …, \"en\": …, \"es\": …, \"it\": …}].\n\n" + json.dumps(batch, ensure_ascii=False, indent=1))
        req = urllib.request.Request('https://api.anthropic.com/v1/messages', method='POST',
                                     headers={'x-api-key': key, 'anthropic-version': '2023-06-01', 'content-type': 'application/json'},
                                     data=json.dumps({'model': model, 'max_tokens': 16000, 'system': STYLE,
                                                      'messages': [{'role': 'user', 'content': prompt}]}).encode())
        with urllib.request.urlopen(req, timeout=300) as r:
            res = json.load(r)
        text = ''.join(b.get('text', '') for b in res.get('content', []) if b.get('type') == 'text')
        data = json.loads(text[text.index('['):text.rindex(']') + 1])
        for x in data:
            if all(isinstance(x.get(L), (str, list)) and x.get(L) for L in TARGETS):
                out[x['id']] = {L: x[L] for L in TARGETS}
    return out


def main():
    cmd = sys.argv[1] if len(sys.argv) > 1 else 'check'
    units, lock = collect(), load_lock()
    todo = stale(units, lock)
    if cmd == 'lock':
        json.dump({u['id']: sha(u['fr']) for u in units if all(u['cur'].get(L) for L in TARGETS)},
                  open(LOCK, 'w', encoding='utf-8'), ensure_ascii=False, indent=0, sort_keys=True)
        print(f'{len(units)} textes enregistrés comme traduits.')
        return
    if cmd == 'check':
        for u in todo:
            print(f"- {u['file']} · {u.get('key') or '/'.join(map(str, u.get('path', ()))) or u['fr'][:50]} : {str(u['fr'])[:90]}")
        print(f'{len(todo)} texte(s) à traduire sur {len(units)}.')
        sys.exit(1 if todo else 0)
    if cmd == 'update':
        if not todo:
            print('Rien à traduire.')
            return
        tr = translate(todo)
        by_file = {}
        for u in todo:
            if u['id'] in tr:
                by_file.setdefault(u['file'], []).append(u)
        for f, us in by_file.items():
            p = os.path.join(ROOT, f)
            if f == CV:
                d = json.load(open(p, encoding='utf-8'))
                for u in us:
                    cv_set(d, u['path'], tr[u['id']])
                json.dump(d, open(p, 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
                open(p, 'a', encoding='utf-8').write('\n')
            else:
                src, fresh = page_units(p)
                for u in fresh:
                    u['id'] = f"{f}:{u['kind']}:{u.get('key') or sha(u['fr'])}"
                page_write(p, src, fresh, tr)
        for u in todo:
            if u['id'] in tr:
                lock[u['id']] = sha(u['fr'])
        json.dump(lock, open(LOCK, 'w', encoding='utf-8'), ensure_ascii=False, indent=0, sort_keys=True)
        print(f'{len(tr)} texte(s) traduit(s) sur {len(todo)}.')
        return
    sys.exit(__doc__)


if __name__ == '__main__':
    main()
