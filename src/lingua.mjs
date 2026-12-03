// Coppie di pagine italiano/inglese.
// L'unica fonte è il campo "pagina_it" nei file di src/content/pages-en/: il nome del file è l'indirizzo inglese
// (biography.md -> /en/biography/; home.md -> /en/). Lo usano l'intestazione delle pagine (hreflang, selettore IT | EN)
// e la sitemap (astro.config.mjs): così i tre elenchi non possono andare fuori passo.
import { readdirSync, readFileSync, existsSync } from 'node:fs';
import { join } from 'node:path';

export const SITO = 'https://www.giusepperomanelli.it';
const EN = join(process.cwd(), 'src/content/pages-en');
const IT = join(process.cwd(), 'src/content/pagine');

/** [{ it: '/biografia/', en: '/en/biography/' }, ...] */
export function coppie() {
  return readdirSync(EN)
    .filter((f) => f.endsWith('.md'))
    .sort()
    .map((f) => {
      const id = f.slice(0, -3);
      const m = readFileSync(join(EN, f), 'utf8').match(/^pagina_it:\s*["']?([a-z0-9-]+)["']?\s*$/m);
      if (!m) throw new Error(`src/content/pages-en/${f}: manca "pagina_it" (la pagina italiana corrispondente)`);
      if (!existsSync(join(IT, `${m[1]}.md`))) throw new Error(`src/content/pages-en/${f}: pagina_it "${m[1]}" non esiste in src/content/pagine`);
      return { it: m[1] === 'home' ? '/' : `/${m[1]}/`, en: id === 'home' ? '/en/' : `/en/${id}/` };
    });
}

/** Controparte di un indirizzo (italiano o inglese), o undefined se la pagina esiste in una sola lingua */
export function controparte(path) {
  return coppie().find((c) => c.it === path || c.en === path);
}

/** Per la sitemap: url assoluto -> elenco di alternate (it, en, x-default = italiano) */
export function alternateSitemap() {
  const m = new Map();
  for (const { it, en } of coppie()) {
    const links = [
      { url: SITO + it, lang: 'it' },
      { url: SITO + en, lang: 'en' },
      { url: SITO + it, lang: 'x-default' },
    ];
    m.set(SITO + it, links);
    m.set(SITO + en, links);
  }
  return m;
}
