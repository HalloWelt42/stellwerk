<script lang="ts">
  // Abhängigkeitsbild einer App: links was sie braucht, in der Mitte ihre Teile, rechts wer sie braucht
  import { tick } from 'svelte';
  import { speicher } from '../lib/format';
  import { dauerhaft, haus, summeMb } from '../lib/haus.svelte';
  import type { HausAppAnsicht, HausStand } from '../lib/typen.gen';
  import { weg } from '../lib/weg.svelte';
  import Chip from '../teile/Chip.svelte';

  let { stand: s, app: a }: { stand: HausStand; app: HausAppAnsicht } = $props();
  const rang = $derived([...s.apps].sort((x, y) => y.gebraucht_von.length - x.gebraucht_von.length).slice(0, 16));
  const laufend = $derived(dauerhaft(a.teile));
  let netz = $state<HTMLElement>();
  let breite = $state(0);
  let pfade = $state<string[]>([]);

  /** Linien von der Mitte zu den Chips der vorderen Spalte, gemessen am fertigen Bild */
  function zeichnen(): void {
    if (!netz) return;
    const o = netz.getBoundingClientRect();
    const k = netz.querySelector('.kern')!.getBoundingClientRect();
    const mitte = k.top + k.height / 2 - o.top;
    pfade = [...netz.querySelectorAll<HTMLElement>('.spalte')].flatMap((sp) => {
      const links = sp.classList.contains('links');
      const c = [...sp.querySelectorAll('.h-chip')].map((e) => e.getBoundingClientRect());
      const rand = links ? Math.max(...c.map((b) => b.right)) : Math.min(...c.map((b) => b.left));
      return c.filter((b) => Math.abs((links ? b.right : b.left) - rand) <= 2).map((b) => {
        const y = b.top + b.height / 2 - o.top;
        const [x1, x2] = links ? [b.right - o.left, k.left - o.left] : [k.right - o.left, b.left - o.left];
        const m = (x1 + x2) / 2;
        const [y1, y2] = links ? [y, mitte] : [mitte, y];
        return `M${x1} ${y1}C${m} ${y1} ${m} ${y2} ${x2} ${y2}`;
      });
    });
  }
  $effect(() => {
    void [a.kennung, a.braucht.join(), a.gebraucht_von.join(), a.teile.length, breite];
    void tick().then(zeichnen);
  });
  $effect(() => {
    if (!netz) return;
    const b = new ResizeObserver(() => zeichnen());
    b.observe(netz);
    b.observe(netz.querySelector('.kern')!);
    return () => b.disconnect();
  });
</script>

{#snippet spalte(liste: string[], links: boolean, titel: string)}
  <div class="spalte" class:links class:zwei={liste.length > 12 && breite > 1000}>
    <div class="titel">{titel}</div>
    {#each liste as k (k)}<Chip kennung={k} />{:else}<span class="h-leise">nichts</span>{/each}
  </div>
{/snippet}

<div class="h-roll" bind:clientWidth={breite}>
  <div class="rang">
    {#each rang as x (x.kennung)}
      <button class:an={x.kennung === a.kennung} title="{x.gebraucht_von.length} Apps brauchen {x.name}" onclick={() => weg.gehe('abhaengigkeiten', x.kennung)}>
        <span class="h-kurz">{x.name}</span><span class="h-zahl h-leise">{x.gebraucht_von.length}</span></button>
    {/each}
  </div>
  <div class="geflecht" class:einseitig={!a.braucht.length} bind:this={netz}>
    <svg aria-hidden="true"><g>{#each pfade as d, i (i)}<path {d} />{/each}</g></svg>
    {#if a.braucht.length}{@render spalte(a.braucht, true, `${a.name} braucht`)}<span></span>{/if}
    <div class="kern">
      <b>{a.name}</b><span class="h-leise">{haus.orte(a).join(', ')}</span>
      <span class="h-zahl">{laufend.filter((t) => t.an).length} von {laufend.length} Teilen · {speicher(summeMb(a.teile))}</span>
      {#each a.teile as t (t.kennung)}<span class="teil" title={t.voll}><span class="h-punkt" class:aus={!t.an} class:krank={t.gestoert}></span><span class="h-kurz">{t.name}</span></span>{/each}
    </div>
    <span></span>{@render spalte(a.gebraucht_von, false, `Brauchen ${a.name}`)}
  </div>
</div>

<style>
  .h-roll { flex: 1; display: flex; flex-direction: column; }
  .rang { flex: none; display: grid; gap: 4px; grid-template-columns: repeat(auto-fill, minmax(10.6em, 1fr)); margin-bottom: 10px; }
  .rang button { background: var(--sw-karte); border-radius: 3px; padding: 8px 10px; text-align: left; display: flex; justify-content: space-between; gap: 6px; min-width: 0; }
  .rang button:hover, .rang button.an { background: var(--sw-karte-3); }
  .rang button.an { font-weight: 600; }
  .geflecht { flex: 1 0 auto; position: relative; display: grid; align-items: center;
          grid-template-columns: minmax(0, 1fr) clamp(50px, 7vw, 150px) clamp(190px, 16vw, 260px) clamp(50px, 7vw, 150px) minmax(0, 1.25fr); }
  .geflecht.einseitig { grid-template-columns: clamp(190px, 16vw, 260px) clamp(50px, 7vw, 150px) minmax(0, 1fr); }
  svg { position: absolute; inset: 0; width: 100%; height: 100%; pointer-events: none; }
  svg g { fill: none; stroke: var(--sw-akzent); stroke-opacity: 0.65; stroke-width: 2; }
  .spalte { display: grid; gap: 5px; z-index: 1; align-content: center; grid-template-columns: minmax(0, 1fr); }
  .spalte.zwei { grid-template-columns: repeat(2, minmax(0, 1fr)); }
  .titel { font-weight: 600; color: var(--sw-text-2); margin-bottom: 4px; grid-column: 1 / -1; }
  .kern { z-index: 1; background: var(--sw-karte-3); border-radius: 3px; padding: 16px; display: grid; gap: 8px; grid-template-columns: minmax(0, 1fr); }
  .kern b { font-size: 1.35em; font-weight: 600; overflow-wrap: anywhere; }
  .teil { display: flex; gap: 8px; align-items: center; min-width: 0; }
  @media (max-width: 860px) {
    .rang { grid-template-columns: repeat(2, minmax(0, 1fr)); }
    .geflecht, .geflecht.einseitig { grid-template-columns: minmax(0, 1fr); align-content: start; gap: 12px; }
    svg, .geflecht > span { display: none; }
  }
</style>
