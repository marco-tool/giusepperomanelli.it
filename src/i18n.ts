// Testi dell'interfaccia (menu, piè di pagina, ecc.) nelle due lingue. L'italiano è quello di sempre, invariato.
export type Lingua = 'it' | 'en';

type Voce = [href: string, etichetta: string, nota?: string];

export const UI = {
  it: {
    htmlLang: 'it',
    ogLocale: 'it_IT',
    home: '/',
    siteTitle: 'Giuseppe Romanelli, scultore veneziano (1916–1982)',
    defaultDescription:
      'Giuseppe Romanelli (Venezia 1916–1982), scultore veneziano allievo di Arturo Martini: biografia, catalogo di oltre 300 opere, mostre e opere pubbliche.',
    brandSub: 'scultore · Venezia 1916–1982',
    menuButton: 'Menu',
    menu: [
      ['/biografia/', 'Biografia'],
      ['/curriculum/', 'Curriculum'],
      ['/opere/', 'Opere'],
      ['/opere-pubbliche/', 'Opere pubbliche'],
      ['/mostre/', 'Mostre'],
      ['/riferimenti/', 'Riferimenti'],
      ['/contatti/', 'Contatti'],
    ] as Voce[],
    search: { href: '/cerca/', label: 'Cerca', aria: 'Cerca nel sito', nota: '' },
    langLabel: 'Lingua / Language',
    copyright: "© Famiglia Romanelli. Tutto il materiale pubblicato è di proprietà della famiglia dell'artista: per utilizzarlo è richiesto il consenso esplicito.",
    footerLinks: [['/contatti/', 'Contatti'], ['/credits/', 'Credits']] as Voce[],
  },
  en: {
    htmlLang: 'en',
    ogLocale: 'en_GB',
    home: '/en/',
    siteTitle: 'Giuseppe Romanelli, Venetian sculptor (1916–1982)',
    defaultDescription:
      'Giuseppe Romanelli (Venice 1916–1982), Venetian sculptor, pupil of Arturo Martini: biography and curriculum in English; works and exhibitions in Italian.',
    brandSub: 'sculptor · Venice 1916–1982',
    menuButton: 'Menu',
    // le voci senza pagina inglese portano alla sezione italiana e lo dicono
    menu: [
      ['/en/biography/', 'Biography'],
      ['/en/curriculum/', 'Curriculum'],
      ['/opere/', 'Works', '(in Italian)'],
      ['/opere-pubbliche/', 'Public works', '(in Italian)'],
      ['/mostre/', 'Exhibitions', '(in Italian)'],
      ['/riferimenti/', 'References', '(in Italian)'],
      ['/en/contact/', 'Contact'],
    ] as Voce[],
    search: { href: '/cerca/', label: 'Search', aria: 'Search the site (in Italian)', nota: '(in Italian)' },
    langLabel: 'Lingua / Language',
    copyright: "© Romanelli family. All material published on this site is the property of the artist's family: explicit consent is required to use it.",
    footerLinks: [['/en/contact/', 'Contact'], ['/credits/', 'Credits', '(in Italian)']] as Voce[],
  },
} as const;
