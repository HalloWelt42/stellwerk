<script lang="ts">
  // Seitenleiste zur gewählten App: schalten, wer sie braucht und was sie braucht, alle Teile mit Auslastung
  import { last, speicher } from '../lib/format';
  import { TEILART, haus, laeuft, start, summeMb } from '../lib/haus.svelte';
  import { lage } from '../lib/stand.svelte';
  import type { HausAppAnsicht, HausTeil } from '../lib/typen.gen';
  import { weg } from '../lib/weg.svelte';
  import Chip from './Chip.svelte';
  import Halten from './Halten.svelte';
  import Punkt from './Punkt.svelte';

  let { app: a }: { app: HausAppAnsicht } = $props();
  const an = $derived(laeuft(a.teile));
  const was = $derived(haus.laufend[a.kennung]);
  const betrifft = $derived(a.gebraucht_von.map((k) => haus.name(k)));
  const webapp = $derived(a.webapp ? lage.stand?.apps.find((w) => w.kennung === a.webapp) : undefined);
  const grund = $derived(a.schaltbar ? '' : a.teile.some((t) => t.schaltbar) ? 'Nur je Teil schaltbar' : 'Nicht schaltbar');
  const teilSatz = (t: HausTeil) => `${haus.geraete.get(t.geraet)?.name}, ${TEILART[t.art]}, Start: ${start(t)}`;
</script>

<aside class:gewaehlt={weg.rest === a.kennung}>
  <h2><Punkt app={a} alle />{a.name}
    <button class="zu" title="Schließen" aria-label="Schließen" onclick={() => weg.gehe(weg.seite)}><i class="fa-solid fa-xmark"></i></button></h2>
  <div class="h-leise h-zahl">{haus.orte(a).join(', ')} · {speicher(summeMb(a.teile))} RAM</div>
  <div class="tasten">
    <button disabled={an || !a.schaltbar || !!was} title={grund || 'Starten'} onclick={() => haus.schalten(a, 'starten')}><i class="fa-solid {was === 'starten' ? 'fa-circle-notch fa-spin' : 'fa-play'}"></i> Start</button>
    <Halten gesperrt={!an || !a.schaltbar || !!was} titel={grund || (betrifft.length ? `Halten: betrifft ${betrifft.join(', ')}` : 'Halten zum Stoppen')} tun={() => haus.schalten(a, 'anhalten')}><i class="fa-solid {was === 'anhalten' ? 'fa-circle-notch fa-spin' : 'fa-stop'}"></i> Stopp</Halten>
    <Halten gesperrt={!an || !a.schaltbar || !!was} titel={grund || 'Halten zum Neustarten'} tun={() => haus.schalten(a, 'neustarten')}><i class="fa-solid {was === 'neustarten' ? 'fa-circle-notch fa-spin' : 'fa-rotate-right'}"></i> Neustart</Halten>
  </div>
  {#if webapp}
    <div class="h-chips">
      <a class="h-chip" href={weg.pfad('apps', webapp.kennung)} onclick={(e) => weg.klick(e, 'apps', webapp.kennung)}><i class="fa-solid fa-scroll"></i><span class="h-kurz">Protokoll & Details</span></a>
      {#if webapp.oberflaeche && webapp.zustand === 'laeuft'}<a class="h-chip" href={webapp.oberflaeche} target="_blank" rel="noopener"><i class="fa-solid fa-arrow-up-right-from-square"></i><span class="h-kurz">Öffnen</span></a>{/if}
    </div>
  {/if}
  {#if a.gebraucht_von.length}
    <h3>{a.gebraucht_von.length} {a.gebraucht_von.length === 1 ? 'App braucht' : 'Apps brauchen'} {a.name}</h3>
    <div class="h-chips">{#each a.gebraucht_von as k (k)}<Chip kennung={k} />{/each}</div>
    <div class="pfeil"><i class="fa-solid fa-arrow-down"></i></div>
  {/if}
  {#if a.gebraucht_von.length || a.braucht.length}<div class="mitte">{a.name}</div>{/if}
  {#if a.braucht.length}
    <div class="pfeil"><i class="fa-solid fa-arrow-down"></i></div>
    <h3 class="nah">{a.name} braucht</h3>
    <div class="h-chips">{#each a.braucht as k (k)}<Chip kennung={k} />{/each}</div>
  {/if}
  <h3>Teile</h3>
  {#each a.teile as t (t.kennung)}
    {@const tut = haus.laufend[t.kennung]}
    <div class="teil">
      <span class="h-punkt" class:aus={!t.an} class:krank={t.gestoert} title={t.an === null ? 'Gerät antwortet nicht' : t.gestoert ? 'Gestört' : t.an ? 'Läuft' : 'Aus'}></span>
      <div title="{t.voll}: {teilSatz(t)}"><div class="h-kurz">{t.name}</div><small class="h-kurz">{haus.geraete.get(t.geraet)?.name}, {TEILART[t.art]}</small></div>
      <span class="h-zahl h-rechts">{speicher(t.mb)}</span>
      <span class="h-zahl h-rechts h-leise">{last(t.cpu)}</span>
      {#if !t.schaltbar}<span></span>
      {:else if tut || was}<button class="h-taste" disabled aria-label="Wird geschaltet"><i class="fa-solid fa-circle-notch fa-spin"></i></button>
      {:else if t.an}<Halten klasse="h-taste" titel="{t.name}: Stopp (halten)" tun={() => haus.schalten(a, 'anhalten', t)}><i class="fa-solid fa-stop"></i></Halten>
      {:else}<button class="h-taste" title="{t.name}: Start" aria-label="{t.name}: Start" onclick={() => haus.schalten(a, 'starten', t)}><i class="fa-solid fa-play"></i></button>{/if}
    </div>
  {/each}
</aside>

<style>
  aside { background: var(--sw-flaeche); overflow: auto; padding: 16px; min-width: 0; }
  h2 { margin: 0; font-size: 1.4em; font-weight: 600; display: flex; align-items: center; gap: 10px; overflow-wrap: anywhere; }
  h3 { font-size: 1em; font-weight: 600; margin: 16px 0 6px; color: var(--sw-text-2); }
  h3.nah { margin-top: 0; }
  .zu { display: none; }
  .tasten { display: grid; grid-template-columns: repeat(3, minmax(0, 1fr)); gap: 6px; margin: 12px 0; }
  .tasten :global(button) { background: var(--sw-karte-2); border-radius: 3px; height: 40px; padding: 0; white-space: nowrap; }
  .tasten :global(button:hover:not(:disabled)) { background: var(--sw-karte-3); }
  a.h-chip { color: var(--sw-text); text-decoration: none; }
  .pfeil { height: 22px; display: flex; justify-content: center; align-items: center; color: var(--sw-text-3); }
  .mitte { background: var(--sw-akzent); color: var(--sw-akzent-text); font-weight: 600; border-radius: 3px; padding: 8px; text-align: center; margin-top: 16px; }
  .pfeil + .mitte { margin-top: 0; }
  .teil { display: grid; grid-template-columns: 12px minmax(0, 1fr) 4.9em 3.4em 30px; gap: 8px; padding: 5px 0; align-items: center; font-size: 0.94em; }
  .teil > div { min-width: 0; }
  .teil small { display: block; color: var(--sw-text-3); font-size: 0.9em; }
  @media (max-width: 860px) {
    aside { display: none; }
    aside.gewaehlt { display: block; position: absolute; inset: 0; z-index: 2; padding: 12px; }
    .zu { display: block; margin-left: auto; width: 40px; height: 40px; border-radius: 3px; background: var(--sw-karte-2); font-size: 16px; }
  }
</style>
