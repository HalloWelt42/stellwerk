<script lang="ts">
  // Menü: die vier Ansichten, darunter Protokoll und App-Dateien. Die gewählte App bleibt beim Wechsel gewählt.
  import { haus, vorbei } from '../lib/haus.svelte';
  import { lage } from '../lib/stand.svelte';
  import { weg, type Seite } from '../lib/weg.svelte';

  const fremd = $derived((haus.stand?.apps ?? []).reduce((n, a) => n + haus.teile(a).filter(vorbei).length, 0));
  const fehler = $derived(lage.stand?.ladefehler ?? []);
  const MITWAHL: Seite[] = ['dienste', 'abhaengigkeiten', 'geraete', 'hintergrund'];
  const NAVI: [Seite, string, string][] = [
    ['dienste', 'Dienste', 'fa-table-cells'], ['abhaengigkeiten', 'Abhängigkeiten', 'fa-diagram-project'], ['geraete', 'Geräte', 'fa-server'],
    ['hintergrund', 'Hintergrund', 'fa-gear'], ['protokoll', 'Protokoll', 'fa-scroll'], ['ordner', 'Ordner', 'fa-folder-open'],
  ];
  const wahl = $derived(MITWAHL.includes(weg.seite) ? weg.rest : null);
  const ziel = (s: Seite) => (MITWAHL.includes(s) ? wahl : null);
  const aktiv = $derived(weg.seite === 'apps' ? 'dienste' : weg.seite);
</script>

<nav>
  {#each NAVI as [seite, name, symbol] (seite)}
    <a class:an={aktiv === seite} href={weg.pfad(seite, ziel(seite))} onclick={(e) => weg.klick(e, seite, ziel(seite))} title={name}>
      <i class="fa-solid {symbol}"></i><span class="name h-kurz">{name}</span>
      {#if seite === 'hintergrund'}<span class="n h-zahl h-leise" title="{fremd} Teile laufen, ohne dass das Stellwerk sie gestartet hat">{fremd || ''}</span>
      {:else if seite === 'ordner' && fehler.length}<span class="n h-zahl fehler" title="Fehlerhafte Dateien: {fehler.map((f) => f.datei).join(', ')}">{fehler.length}</span>{/if}</a>
  {/each}
  <div class="version h-leise h-zahl" class:fehler={!lage.erreichbar}>{lage.erreichbar ? (lage.stand?.version ?? '') : 'Keine Verbindung'}</div>
</nav>

<style>
  nav { background: var(--sw-leiste); padding: 8px; display: flex; flex-direction: column; gap: 2px; min-width: 0; }
  a { padding: 10px; border-radius: 3px; display: flex; gap: 10px; align-items: center; color: var(--sw-text-2); text-decoration: none; }
  a:hover { background: var(--sw-flaeche); }
  a.an { background: var(--sw-karte-2); color: var(--sw-text); font-weight: 600; }
  a i { width: 1.25em; text-align: center; flex: none; }
  .n { margin-left: auto; font-weight: 400; }
  .fehler { color: var(--sw-gefahr-marke); }
  .version { margin-top: auto; padding: 4px 10px; }
  @media (max-width: 860px) {
    nav { order: 3; flex-direction: row; padding: 4px; }
    a { flex: 1 1 auto; min-width: 0; flex-direction: column; gap: 2px; padding: 6px 1px; font-size: 12px; }
    a i { font-size: 18px; }
    .name { max-width: 100%; }
    .n, .version { display: none; }
  }
</style>
