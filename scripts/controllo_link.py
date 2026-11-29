#!/usr/bin/env python3
"""Controllo dei collegamenti della pagina /riferimenti/.

Legge tutti gli indirizzi di src/content/riferimenti.yaml (campo url e collegamenti in "altri"),
li apre uno per uno e li divide in tre gruppi:
  ok             risposta 2xx o 3xx
  rotto          404 o 410, dominio inesistente: la pagina non c'è più
  da verificare  403, 429, 5xx, tempo scaduto, errori di rete: forse il sito blocca i robot
                 o è giù solo in quel momento. Va aperto a mano da un browser.

Per i link rotti cerca una copia su Internet Archive da usare al posto dell'originale.
Scrive il resoconto in Markdown su stdout (e in $GITHUB_STEP_SUMMARY se c'è).
Codice di uscita: 0 tutto ok, 1 almeno un rotto o da verificare.

Uso: python3 scripts/controllo_link.py [--aggiorna-data]
  --aggiorna-data  se tutti i link sono ok, scrive la data di oggi nella costante CONTROLLO
                   di src/pages/riferimenti.astro
"""
import datetime
import json
import os
import re
import sys
import time
import urllib.error
import urllib.parse
import urllib.request
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

RADICE = Path(__file__).resolve().parent.parent
DATI = RADICE / 'src/content/riferimenti.yaml'
PAGINA = RADICE / 'src/pages/riferimenti.astro'
UA = ('Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 (KHTML, like Gecko) '
      'Chrome/124.0 Safari/537.36 (controllo link giusepperomanelli.it)')
TIMEOUT = 40
TENTATIVI = 3
# Siti che rifiutano le richieste dai server di GitHub (provato il 29/11/2026) ma funzionano da un browser.
# Per loro 400/401/403 o tempo scaduto vuol dire "bloccato ai robot", non "rotto": non apre la issue. Un 404 resta un errore.
BLOCCANO_ROBOT = {
    'www.beweb.chiesacattolica.it', 'catalogo.cultura.gov.it', 'polovea.sebina.it',
    'phaidra.cab.unipd.it', 'www.facebook.com',
}


def leggi_link():
    """Restituisce [(id della voce, url)] nell'ordine del file."""
    voci, corrente = [], None
    for riga in DATI.read_text(encoding='utf-8').splitlines():
        if riga.lstrip().startswith('#'):
            continue
        m = re.match(r'^- id:\s*(\S+)', riga)
        if m:
            corrente = m.group(1)
        for url in re.findall(r'https?://[^\s"\'}]+', riga):
            voci.append((corrente, url.rstrip(',')))
    return voci


def apri(url):
    """Restituisce (stato, codice o errore, indirizzo finale)."""
    ultimo = None
    for tentativo in range(TENTATIVI):
        for metodo in ('HEAD', 'GET'):
            req = urllib.request.Request(url, method=metodo, headers={
                'User-Agent': UA, 'Accept': 'text/html,application/xhtml+xml,application/pdf,*/*',
                'Accept-Language': 'it-IT,it;q=0.9,en;q=0.8'})
            try:
                with urllib.request.urlopen(req, timeout=TIMEOUT) as r:
                    return 'ok', r.status, r.geturl()
            except urllib.error.HTTPError as e:
                ultimo = e.code
                if e.code in (404, 410) and metodo == 'GET':
                    return 'rotto', e.code, url
                # molti server rifiutano HEAD: si riprova con GET
            except urllib.error.URLError as e:
                ultimo = str(e.reason)
                if 'Name or service not known' in ultimo or 'nodename nor servname' in ultimo:
                    if tentativo == TENTATIVI - 1:
                        return 'rotto', 'dominio inesistente', url
            except Exception as e:  # timeout, SSL, connessione chiusa
                ultimo = type(e).__name__
        time.sleep(5 * (tentativo + 1))
    if urllib.parse.urlsplit(url).hostname in BLOCCANO_ROBOT and ultimo not in (404, 410):
        return 'bloccato ai robot', ultimo, url
    return 'da verificare', ultimo, url


def copia_archivio(url):
    """Ultima copia di Internet Archive, se esiste."""
    if 'web.archive.org' in url:
        return None
    api = 'https://archive.org/wayback/available?url=' + urllib.parse.quote(url, safe='')
    try:
        with urllib.request.urlopen(urllib.request.Request(api, headers={'User-Agent': UA}), timeout=TIMEOUT) as r:
            snap = json.load(r).get('archived_snapshots', {}).get('closest')
            if snap and snap.get('available'):
                return snap['url']
    except Exception:
        pass
    return None


def main():
    aggiorna = '--aggiorna-data' in sys.argv
    voci = leggi_link()
    with ThreadPoolExecutor(max_workers=6) as ex:
        esiti = list(ex.map(lambda v: (v, apri(v[1])), voci))

    oggi = datetime.date.today().isoformat()
    problemi = [(v, e) for v, e in esiti if e[0] in ('rotto', 'da verificare')]
    bloccati = [(v, e) for v, e in esiti if e[0] == 'bloccato ai robot']
    righe = [f'## Controllo dei collegamenti di /riferimenti/ ({oggi})', '',
             f'{len(voci)} collegamenti controllati: {len(voci) - len(problemi) - len(bloccati)} ok, '
             f'{len(bloccati)} bloccati ai robot (siti noti, non contano come errore), '
             f'{sum(e[0] == "rotto" for _, e in problemi)} rotti, '
             f'{sum(e[0] == "da verificare" for _, e in problemi)} da verificare.', '']
    if problemi:
        righe += ['| Voce | Stato | Risposta | Indirizzo | Copia su Internet Archive |', '|---|---|---|---|---|']
        for (voce, url), (stato, codice, _) in problemi:
            copia = copia_archivio(url) if stato == 'rotto' else None
            righe.append(f'| `{voce}` | {stato} | {codice} | {url} | {copia or "—"} |')
        righe += ['', 'Cosa fare: aprire a mano i link "da verificare" (spesso il sito blocca solo i robot). '
                  'Per i rotti, sostituire l\'url in `src/content/riferimenti.yaml` con la pagina nuova o con la '
                  'copia di Internet Archive; se la fonte non esiste più, togliere la voce. '
                  'Poi aggiornare `CONTROLLO` in `src/pages/riferimenti.astro`.']
    else:
        righe.append('Nessun collegamento rotto.')
    if bloccati:
        righe += ['', 'Bloccati ai robot (da aprire a mano ogni tanto): '
                  + ', '.join(f'`{voce}`' for (voce, _), _ in bloccati) + '.']
    testo = '\n'.join(righe) + '\n'
    print(testo)
    if os.environ.get('GITHUB_STEP_SUMMARY'):
        with open(os.environ['GITHUB_STEP_SUMMARY'], 'a', encoding='utf-8') as f:
            f.write(testo)
    (RADICE / 'controllo-link.md').write_text(testo, encoding='utf-8')

    if not problemi and aggiorna:
        sorgente = PAGINA.read_text(encoding='utf-8')
        nuovo = re.sub(r"const CONTROLLO = '\d{4}-\d{2}-\d{2}';", f"const CONTROLLO = '{oggi}';", sorgente)
        PAGINA.write_text(nuovo, encoding='utf-8')
    return 1 if problemi else 0


if __name__ == '__main__':
    sys.exit(main())
