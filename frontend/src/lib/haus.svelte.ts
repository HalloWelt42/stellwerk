// Stand des Hauses (alle Geräte), alle drei Sekunden neu, solange das Fenster sichtbar ist, dazu Filter nach Gerät und
// Schalten von Apps und Teilen. Das Stellwerk fragt die Geräte nur so lange im kurzen Takt, wie hier jemand zusieht.
import { api, type Schaltung } from './api';
import { meldungen } from './meldung.svelte';
import type { HausAppAnsicht, HausStand, HausTeil, TeilArt } from './typen.gen';

const TAKT_MS = 3000;

class Hausstand {
  stand = $state.raw<HausStand | null>(null);
  /** Kennung des Geräts, auf das alle Ansichten eingeschränkt sind; leer: alle */
  geraet = $state('');
  /** Was gerade geschaltet wird, je App oder Teil */
  laufend = $state<Record<string, Schaltung>>({});

  apps = $derived(new Map((this.stand?.apps ?? []).map((a) => [a.kennung, a])));
  geraete = $derived(new Map((this.stand?.geraete ?? []).map((g) => [g.kennung, g])));

  async jetzt(): Promise<void> {
    try {
      this.stand = await api.haus();
    } catch {
      /* ohne Verbindung meldet es die Schale (lib/stand.svelte.ts) */
    }
  }

  starten(): void {
    const runde = async (erste = false) => {
      if (erste || document.visibilityState === 'visible') await this.jetzt();
      setTimeout(runde, TAKT_MS);
    };
    document.addEventListener('visibilitychange', () => document.visibilityState === 'visible' && this.jetzt());
    void runde(true);
  }

  /** Teile einer App auf dem gewählten Gerät */
  teile(a: HausAppAnsicht): HausTeil[] {
    return this.geraet ? a.teile.filter((t) => t.geraet === this.geraet) : a.teile;
  }

  /** Namen der Geräte, auf denen eine App liegt */
  orte(a: HausAppAnsicht): string[] {
    return [...new Set(a.teile.map((t) => this.geraete.get(t.geraet)?.name ?? t.geraet))];
  }

  name(kennung: string): string {
    return this.apps.get(kennung)?.name ?? kennung;
  }

  async schalten(a: HausAppAnsicht, art: Schaltung, teil?: HausTeil): Promise<void> {
    const k = teil?.kennung ?? a.kennung;
    if (this.laufend[k]) return;
    this.laufend = { ...this.laufend, [k]: art };
    try {
      const e = await (teil ? api.hausTeil(a.kennung, teil.kennung, art) : api.hausApp(a.kennung, art));
      meldungen.zeigen(`${teil ? `${a.name}, ${teil.name}` : a.name}: ${e.meldung}`, e.erfolg ? 'erfolg' : 'fehler');
    } catch (f) {
      meldungen.fehler(f);
    } finally {
      const { [k]: _, ...rest } = this.laufend;
      this.laufend = rest;
      await this.jetzt();
    }
  }
}

export const haus = new Hausstand();

/** Teile, die dauerhaft laufen sollen. Zeitpläne und einmalige Starter zählen nur, wenn die App sonst nichts hat; was
    aus ist und auch nicht von selbst startet, zählt nur, wenn alles aus ist. */
export function dauerhaft(teile: HausTeil[]): HausTeil[] {
  const d = teile.filter((t) => t.art !== 'zeitplan' && t.art !== 'starter');
  const soll = d.filter((t) => t.an || t.gestoert || (t.autostart && t.art !== 'programm'));
  return soll.some((t) => t.an) ? soll : d.length ? d : teile;
}

export const laeuft = (teile: HausTeil[]): boolean => dauerhaft(teile).some((t) => t.an);
export const vorbei = (t: HausTeil): boolean => !!t.an && t.art !== 'stellwerk';
export const summeMb = (teile: HausTeil[]): number => teile.reduce((x, t) => x + (t.mb ?? 0), 0);

export const TEILART: Record<TeilArt, string> = {
  stellwerk: 'Webapp', container: 'Container', systemd: 'systemd', launchd: 'launchd', zeitplan: 'Zeitplan', starter: 'Starter', programm: 'Programm',
};

/** Wodurch ein Teil startet */
export function start(t: HausTeil): string {
  if (t.art === 'stellwerk') return 'Stellwerk';
  if (t.art === 'zeitplan') return 'Zeitplan';
  return t.autostart ? 'von selbst' : 'von Hand';
}
