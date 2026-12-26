// Ansicht je Gerät: Thema und Schriftstufe, gemerkt im Browser. Farbwelt, Blauart und Flächen (Ziegel) stehen fest in
// index.html. Geschaltet wird mit den drei Tasten oben rechts (teile/Kopf.svelte).

export const THEMEN = ['system', 'dunkel', 'hell'] as const;
export const SCHRIFTEN = ['klein', 'mittel', 'gross', 'groesser', 'riesig'] as const;
export type Thema = (typeof THEMEN)[number];
export type Schrift = (typeof SCHRIFTEN)[number];

function lesen<T extends string>(schluessel: string, erlaubt: readonly T[], vorgabe: T): T {
  try {
    const wert = localStorage.getItem(`stellwerk-${schluessel}`);
    return erlaubt.includes(wert as T) ? (wert as T) : vorgabe;
  } catch {
    return vorgabe;
  }
}

function merken(schluessel: string, wert: string): void {
  try {
    localStorage.setItem(`stellwerk-${schluessel}`, wert);
  } catch {
    /* privater Modus: dann gilt die Wahl nur bis zum Neuladen */
  }
}

class Ansicht {
  thema = $state<Thema>(lesen('thema', THEMEN, 'system'));
  schrift = $state<Schrift>(lesen('schrift', SCHRIFTEN, 'gross'));

  /** Reihum: System, Dunkel, Hell */
  naechstesThema(): void {
    this.thema = THEMEN[(THEMEN.indexOf(this.thema) + 1) % THEMEN.length];
    merken('thema', this.thema);
    ansichtAnwenden();
  }

  /** Gibt es in dieser Richtung noch eine Stufe? */
  kann(schritt: 1 | -1): boolean {
    return SCHRIFTEN[SCHRIFTEN.indexOf(this.schrift) + schritt] !== undefined;
  }

  schriftSchritt(schritt: 1 | -1): void {
    if (!this.kann(schritt)) return;
    this.schrift = SCHRIFTEN[SCHRIFTEN.indexOf(this.schrift) + schritt];
    merken('schrift', this.schrift);
    ansichtAnwenden();
  }
}

export const ansicht = new Ansicht();
const systemHell = matchMedia('(prefers-color-scheme: light)');

export function ansichtAnwenden(): void {
  document.documentElement.dataset.theme = ansicht.thema === 'system' ? (systemHell.matches ? 'hell' : 'dunkel') : ansicht.thema;
  document.documentElement.dataset.schrift = ansicht.schrift;
}
systemHell.addEventListener('change', ansichtAnwenden);
