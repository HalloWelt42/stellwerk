<script lang="ts">
  // Je Gerät Auslastung und die Apps nach Arbeitsspeicher; beim eigenen Rechner dazu die Container-Laufzeit
  import { komma, speicher } from '../lib/format';
  import { haus, summeMb } from '../lib/haus.svelte';
  import { lage } from '../lib/stand.svelte';
  import type { GeraetAnsicht, HausStand } from '../lib/typen.gen';
  import { weg } from '../lib/weg.svelte';
  import DockerKarte from '../teile/DockerKarte.svelte';
  import Punkt from '../teile/Punkt.svelte';

  let { stand: s, wahl }: { stand: HausStand; wahl: string } = $props();
  const anteil = (x: number | null, von: number | null) => (x != null && von ? `${Math.round((x / von) * 100)} %` : '-');
  const spalten = $derived(s.geraete.filter((g) => g.erreichbar && (!haus.geraet || g.kennung === haus.geraet)).map((g) => {
    const apps = s.apps.map((a) => ({ a, t: a.teile.filter((t) => t.geraet === g.kennung) })).filter((x) => x.t.some((t) => t.an))
      .map((x) => ({ a: x.a, mb: summeMb(x.t) })).sort((x, y) => y.mb - x.mb);
    return { g, apps, groesste: apps[0]?.mb || 1 };
  }));
  const werte = (g: GeraetAnsicht): [string, string, string][] => [
    ['CPU', g.cpu == null ? '-' : `${Math.round(g.cpu)} %`, `Last ${komma(g.last ?? 0, 1)} auf ${g.kerne} Kernen`],
    ['RAM', anteil(g.ram_belegt_gb, g.ram_gb), `${speicher((g.ram_belegt_gb ?? 0) * 1024)} von ${komma(g.ram_gb ?? 0, 0)} GB`],
    ['Platte', anteil(g.platte_belegt_gb, g.platte_gb), `${speicher((g.platte_belegt_gb ?? 0) * 1024)} von ${speicher((g.platte_gb ?? 0) * 1024)}`],
  ];
</script>

<div class="h-roll">
  <div class="saeulen">
    {#each spalten as { g, apps, groesste }, i (g.kennung)}
      <section class="h-bereich">
        <h2><i class="fa-solid fa-server"></i>{g.name}<span class="n h-zahl h-leise">{apps.length} Apps</span></h2>
        <div class="werte">{#each werte(g) as [name, wert, satz] (name)}<span title={satz}><span class="h-leise">{name}</span> <b class="h-zahl">{wert}</b></span>{/each}</div>
        {#each apps as x (x.a.kennung)}
          <button class="eintrag" class:an={wahl === x.a.kennung} onclick={() => weg.gehe('geraete', x.a.kennung)}>
            <Punkt app={x.a} /><span class="h-kurz">{x.a.name}</span><span class="h-balken"><i style="width: {(x.mb / groesste) * 100}%"></i></span><span class="h-zahl h-rechts">{speicher(x.mb)}</span></button>
        {/each}
        {#if g.kennung === s.geraete.find((x) => x.eigen)?.kennung && lage.stand?.docker}<DockerKarte docker={lage.stand.docker} />{/if}
      </section>
    {:else}<p class="h-leer">Kein Gerät antwortet</p>{/each}
  </div>
</div>

<style>
  .saeulen { display: grid; grid-template-columns: repeat(auto-fit, minmax(min(24em, 100%), 1fr)); gap: 12px; align-items: start; }
  .werte { display: grid; grid-template-columns: repeat(3, minmax(0, 1fr)); gap: 4px; margin: 0 6px 8px; }
  .werte b { font-weight: 600; }
  .eintrag { display: grid; grid-template-columns: 12px minmax(0, 1fr) 4.4em 4.9em; gap: 8px; padding: 5px 8px; align-items: center; width: 100%; text-align: left; border-radius: 3px; }
  .eintrag:hover { background: var(--sw-karte); }
  .eintrag.an { background: var(--sw-karte-3); }
  .h-bereich :global(.docker) { margin-top: 8px; }
</style>
