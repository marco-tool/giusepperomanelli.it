"""Controlli sulla build (dist/) prima di pubblicare il sito definitivo su www.giusepperomanelli.it.

Gira su ogni build, anche in modalità anteprima, così un errore si vede prima del passaggio di dominio.
Esce con errore se:
  - una pagina ha noindex o contiene indirizzi dell'anteprima (marco-tool.github.io)
  - robots.txt blocca i motori o non indica la sitemap del dominio
  - un canonical o og:url non è sul dominio definitivo
  - un collegamento interno (href, src, srcset, rimandi) porta a un file che non esiste
  - la build supera 900 MB (il limite di GitHub Pages è 1 GB)
  - le pagine inglesi (/en/) non sono a posto: html lang="en", canonical su sé stesse, description entro 155 caratteri,
    og:locale en_GB, inLanguage "en" nei dati strutturati, Person non duplicato
  - hreflang (it, en, x-default = italiano) non reciproci, o presenti su pagine senza controparte; link a /en/ da pagine
    italiane senza controparte; sitemap senza gli alternate; Pagefind senza indici separati it/en
Uso: python3 scripts/controllo_definitivo.py
"""
import json, pathlib, re, sys
from html import unescape
from urllib.parse import unquote

DIST = pathlib.Path("dist")
SITO = "https://www.giusepperomanelli.it"
errori = []


def esiste(u: str) -> bool:
    u = unquote(u.split("#")[0].split("?")[0])
    if not u.startswith("/") or u.startswith("//"):
        return True
    p = DIST / u.lstrip("/")
    return p.is_file() or (p / "index.html").is_file()


def indirizzo(f: pathlib.Path) -> str:
    """Indirizzo pubblico di un file della build: /biografia/ per biografia/index.html, /404.html per 404.html"""
    u = "/" + f.relative_to(DIST).as_posix()
    return u[: -len("index.html")] if u.endswith("/index.html") or u == "/index.html" else u


def trova(s: str, pattern: str):
    m = re.search(pattern, s)
    return unescape(m.group(1)) if m else None


def persone(nodo, trovate):
    """Tutti gli oggetti schema.org di tipo Person dentro un JSON-LD"""
    if isinstance(nodo, dict):
        if nodo.get("@type") == "Person":
            trovate.append(nodo)
        for v in nodo.values():
            persone(v, trovate)
    elif isinstance(nodo, list):
        for v in nodo:
            persone(v, trovate)


pagine = list(DIST.rglob("*.html"))
rimandi = 0
hreflang = {}  # indirizzo -> {lingua: url}, solo per le pagine che li hanno
en_indicizzate = 0
for f in pagine:
    s = f.read_text(encoding="utf-8")
    rel = indirizzo(f)
    if 'http-equiv="refresh"' in s:
        rimandi += 1
    if re.search(r'name="robots"[^>]*noindex', s) and rel not in ("/cerca/", "/404.html", "/en/404/"):
        errori.append(f"{rel}: noindex")
    if "marco-tool.github.io" in s:
        errori.append(f"{rel}: indirizzo dell'anteprima")
    for m in re.finditer(r'<link rel="canonical" href="([^"]+)"|property="og:url" content="([^"]+)"', s):
        u = m.group(1) or m.group(2)
        if not u.startswith(SITO + "/"):
            errori.append(f"{rel}: canonical/og:url fuori dominio {u}")
    link = re.findall(r'\s(?:href|src)="(/[^"]*)"', s)
    link += [p.strip().split()[0] for v in re.findall(r'srcset="([^"]*)"', s) for p in v.split(",") if p.strip()]
    link += re.findall(r'content="\d+;\s*url=(/[^"]*)"', s)
    for u in link:
        if not esiste(u):
            errori.append(f"{rel}: collegamento interno rotto {u}")

    # --- lingue ---
    lang = trova(s, r'<html lang="([^"]+)"')
    inglese = rel.startswith("/en/")
    if lang != ("en" if inglese else "it"):
        errori.append(f"{rel}: html lang={lang}")
    alternate = dict(re.findall(r'<link rel="alternate" hreflang="([^"]+)" href="([^"]+)"', s))
    if alternate:
        hreflang[rel] = alternate
    if not alternate and not inglese and re.search(r'\shref="/en/', s):
        errori.append(f"{rel}: pagina italiana senza controparte che porta a /en/")
    if inglese:
        canonical = trova(s, r'<link rel="canonical" href="([^"]+)"')
        if canonical != SITO + rel:
            errori.append(f"{rel}: canonical {canonical} non è la pagina stessa")
        if "data-pagefind-body" in s:
            en_indicizzate += 1
        if rel != "/en/404/":
            descr = trova(s, r'<meta name="description" content="([^"]*)"')
            if not descr or len(descr) > 155:
                errori.append(f"{rel}: description assente o oltre 155 caratteri ({len(descr or '')})")
            if trova(s, r'property="og:locale" content="([^"]+)"') != "en_GB":
                errori.append(f"{rel}: og:locale non è en_GB")
            if not alternate:
                errori.append(f"{rel}: pagina inglese senza hreflang")
            ld = re.search(r'<script type="application/ld\+json">(.*?)</script>', s, re.S)
            if not ld or '"inLanguage":"en"' not in ld.group(1):
                errori.append(f"{rel}: nei dati strutturati manca inLanguage en")
            if ld:
                trovate = []
                persone(json.loads(ld.group(1)), trovate)
                if any(set(p) - {"@type", "@id", "name"} for p in trovate):
                    errori.append(f"{rel}: Person duplicato con dati propri (va richiamato solo per @id)")

# hreflang: set completo, x-default = italiano, canonical su sé stesse, reciprocità
for rel, alt in hreflang.items():
    if set(alt) != {"it", "en", "x-default"}:
        errori.append(f"{rel}: hreflang {sorted(alt)}, attesi it, en, x-default")
        continue
    if alt["x-default"] != alt["it"]:
        errori.append(f"{rel}: x-default non coincide con la pagina italiana")
    if SITO + rel not in (alt["it"], alt["en"]):
        errori.append(f"{rel}: hreflang non comprende la pagina stessa")
    if not alt["en"].startswith(SITO + "/en/") or alt["it"].startswith(SITO + "/en/"):
        errori.append(f"{rel}: hreflang it/en scambiati")
    for url in (alt["it"], alt["en"]):
        altro = url[len(SITO):]
        if hreflang.get(altro) != alt:
            errori.append(f"{rel}: hreflang non reciproco con {altro}")
    s = (DIST / rel.lstrip("/") / "index.html").read_text(encoding="utf-8") if rel.endswith("/") else ""
    if trova(s, r'<link rel="canonical" href="([^"]+)"') != SITO + rel:
        errori.append(f"{rel}: canonical non è la pagina stessa")
if not any(r.startswith("/en/") for r in hreflang):
    errori.append("nessuna pagina inglese con hreflang")

robots = (DIST / "robots.txt").read_text() if (DIST / "robots.txt").exists() else ""
if re.search(r"^Disallow:\s*/\s*$", robots, re.M) or f"Sitemap: {SITO}/sitemap-index.xml" not in robots:
    errori.append("robots.txt non adatto al sito definitivo")
if not (DIST / "sitemap-index.xml").exists():
    errori.append("manca la sitemap")
else:
    mappa = "".join(p.read_text(encoding="utf-8") for p in DIST.glob("sitemap-[0-9]*.xml"))
    voci = {m.group(1): m.group(2) for m in re.finditer(r"<url><loc>([^<]+)</loc>(.*?)</url>", mappa, re.S)}
    for rel, alt in hreflang.items():
        if SITO + rel not in voci:
            errori.append(f"sitemap: manca {rel}")
        elif dict((l, u) for l, u in re.findall(r'hreflang="([^"]+)" href="([^"]+)"', voci[SITO + rel])) != alt:
            errori.append(f"sitemap: gli alternate di {rel} non coincidono con gli hreflang della pagina")
    if any("/en/404" in u or "/cerca/" in u for u in voci):
        errori.append("sitemap: contiene una pagina che non va indicizzata")
# Pagefind: un indice per lingua, così la ricerca italiana non pesca nelle pagine inglesi
entry = DIST / "pagefind" / "pagefind-entry.json"
if not entry.exists():
    errori.append("manca l'indice di Pagefind")
else:
    lingue = json.loads(entry.read_text(encoding="utf-8")).get("languages", {})
    if "it" not in lingue or lingue.get("en", {}).get("page_count") != en_indicizzate:
        errori.append(f"Pagefind: indici per lingua {{{', '.join(f'{k}: {v.get('page_count')}' for k, v in lingue.items())}}}, attese {en_indicizzate} pagine inglesi in 'en'")
if not (DIST / "404.html").exists():
    errori.append("manca 404.html")
attesi = len(json.loads(pathlib.Path("src/rimandi.json").read_text(encoding="utf-8")))
if rimandi < attesi * 0.95:
    errori.append(f"pagine di rimando: {rimandi}, attese circa {attesi}")
mb = sum(p.stat().st_size for p in DIST.rglob("*") if p.is_file()) / 1e6
if mb > 900:
    errori.append(f"build di {mb:.0f} MB, troppo vicina al limite di 1 GB")

print(f"controllo: {len(pagine)} pagine HTML ({rimandi} di rimando), {mb:.0f} MB")
if errori:
    print(f"{len(errori)} problemi:")
    for e in errori[:60]:
        print(" -", e)
    sys.exit(1)
print("ok: pronto per www.giusepperomanelli.it")
