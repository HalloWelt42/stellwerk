<script lang="ts">
  // Was läuft, ohne dass das Stellwerk es gestartet hat: je Teil Gerät, Art, Auslöser und Auslastung
  import { last, speicher } from '../lib/format';
  import { TEILART, haus, start, vorbei } from '../lib/haus.svelte';
  import type { HausStand } from '../lib/typen.gen';
  import { weg } from '../lib/weg.svelte';

  let { stand: s, wahl }: { stand: HausStand; wahl: string } = $props();
  const bereich = $derived(new Map(s.bereiche.map((b) => [b.kennung, b.name])));
  const zeilen = $derived(s.apps.flatMap((a) => haus.teile(a).filter(vorbei).map((t) => ({ a, t }))).sort((x, y) => (y.t.mb ?? 0) - (x.t.mb ?? 0)));
</script>

<div class="h-roll">
  <table>
    <thead><tr><th class="teil">Teil</th><th class="ort">Bereich</th><th class="wo">Gerät</th><th class="art">Art</th><th class="start">Startet</th><th class="h-rechts schmal">RAM</th><th class="h-rechts schmal">CPU</th></tr></thead>
    <tbody>
      {#each zeilen as { a, t } (t.kennung)}
        <tr class:an={wahl === a.kennung} onclick={() => weg.gehe('hintergrund', a.kennung)}>
          <td title={t.voll}><button>{a.name === t.name ? t.name : `${a.name} · ${t.name}`}</button></td><td class="ort">{bereich.get(a.bereich)}</td><td>{haus.geraete.get(t.geraet)?.name}</td>
          <td class="art">{TEILART[t.art]}</td><td class="start">{start(t)}</td><td class="h-rechts h-zahl">{speicher(t.mb)}</td><td class="h-rechts h-zahl">{last(t.cpu)}</td></tr>
      {/each}
    </tbody>
  </table>
</div>

<style>
  .h-roll { padding-top: 0; container-type: inline-size; }
  table { border-collapse: collapse; width: 100%; background: var(--sw-flaeche); table-layout: fixed; }
  td, th { text-align: left; padding: 6px 10px; font-weight: 400; overflow: hidden; text-overflow: ellipsis; white-space: nowrap; }
  .h-rechts { text-align: right; }
  th { color: var(--sw-text-3); position: sticky; top: 0; background: var(--sw-flaeche); padding-top: 14px; }
  th.ort { width: 12.5em; }
  th.wo, th.art, th.start { width: 6.9em; }
  th.schmal { width: 6.2em; }
  td button { padding: 0; max-width: 100%; overflow: hidden; text-overflow: ellipsis; text-align: left; }
  tbody tr { cursor: pointer; }
  tbody tr:hover td { background: var(--sw-karte); }
  tbody tr.an td { background: var(--sw-karte-3); }
  @container (max-width: 60em) { .ort { display: none; } }
  @container (max-width: 44em) { .art { display: none; } }
  @media (max-width: 860px) { .start { display: none; } td, th { padding: 8px 6px; } }
</style>
