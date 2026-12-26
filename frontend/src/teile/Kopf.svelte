<script lang="ts">
  // Kopf: Name, je Gerät Teile und Arbeitsspeicher (Klick schränkt alle Ansichten darauf ein), rechts die drei Tasten
  // für die Darstellung.
  import { ansicht, type Thema } from '../lib/ansicht.svelte';
  import { komma, speicher } from '../lib/format';
  import { haus } from '../lib/haus.svelte';
  import type { GeraetAnsicht } from '../lib/typen.gen';

  const SYMBOL: Record<Thema, string> = { system: 'fa-desktop', dunkel: 'fa-moon', hell: 'fa-sun' };
  const NAME: Record<Thema, string> = { system: 'System', dunkel: 'Dunkel', hell: 'Hell' };
  const laufen = $derived.by(() => {
    const n: Record<string, number> = {};
    for (const a of haus.stand?.apps ?? []) for (const t of a.teile) if (t.an) n[t.geraet] = (n[t.geraet] ?? 0) + 1;
    return n;
  });
  const voll = (g: GeraetAnsicht) => (g.ram_gb && g.ram_belegt_gb ? (g.ram_belegt_gb / g.ram_gb) * 100 : 0);
  const satz = (g: GeraetAnsicht) => (g.erreichbar === null ? 'wird gefragt' : !g.erreichbar ? g.meldung || 'aus'
    : `${laufen[g.kennung] ?? 0} Teile laufen, RAM ${speicher((g.ram_belegt_gb ?? 0) * 1024)} von ${komma(g.ram_gb ?? 0, 0)} GB, CPU ${g.cpu == null ? '-' : `${Math.round(g.cpu)} %`}`);
</script>

<header>
  <h1>Stellwerk</h1>
  <div class="geraete">
    {#each haus.stand?.geraete ?? [] as g (g.kennung)}
      <button class:an={haus.geraet === g.kennung} class:aus={!g.erreichbar} title="{g.name}: {satz(g)}" aria-pressed={haus.geraet === g.kennung}
              onclick={() => (haus.geraet = haus.geraet === g.kennung ? '' : g.kennung)}>
        <span class="k"><b class="h-kurz">{g.name}</b><span class="h-zahl h-leise">{g.erreichbar === null ? '...' : g.erreichbar ? (laufen[g.kennung] ?? 0) : 'aus'}</span></span>
        <span class="h-balken"><i class:voll={voll(g) > 80} style="width: {voll(g)}%"></i></span></button>
    {/each}
  </div>
  <div class="darstellung">
    <button title="Schrift kleiner" aria-label="Schrift kleiner" disabled={!ansicht.kann(-1)} onclick={() => ansicht.schriftSchritt(-1)}>A-</button>
    <button title="Schrift größer" aria-label="Schrift größer" disabled={!ansicht.kann(1)} onclick={() => ansicht.schriftSchritt(1)}>A+</button>
    <button title="Darstellung: {NAME[ansicht.thema]}" aria-label="Darstellung: {NAME[ansicht.thema]}" onclick={() => ansicht.naechstesThema()}><i class="fa-solid {SYMBOL[ansicht.thema]}"></i></button>
  </div>
</header>

<style>
  header { grid-column: 1 / -1; background: var(--sw-leiste); display: flex; align-items: center; gap: 24px; padding: 10px 16px; container-type: inline-size; }
  h1 { font-size: 1.25em; font-weight: 600; margin: 0; width: calc(10em - 24px); flex: none; }
  .geraete { display: grid; grid-auto-flow: column; grid-auto-columns: minmax(0, 1fr); gap: 8px; flex: 1; min-width: 0; }
  .geraete button { min-width: 0; background: var(--sw-flaeche); border-radius: 3px; padding: 6px 10px; text-align: left; display: grid; gap: 4px; }
  .geraete button:hover { background: var(--sw-karte); }
  .geraete button.an { background: var(--sw-karte-3); }
  .geraete button.aus { opacity: 0.5; }
  .geraete .h-balken { height: 5px; }
  b { font-weight: 600; }
  .k { display: flex; justify-content: space-between; gap: 6px; white-space: nowrap; min-width: 0; }
  .darstellung { display: flex; gap: 4px; flex: none; }
  .darstellung button { width: 38px; height: 38px; padding: 0; background: var(--sw-karte); border-radius: 3px; font-size: 16px; }
  .darstellung button:hover:not(:disabled) { background: var(--sw-karte-3); }
  /* Zu schmal für alle in einer Reihe: vier je Reihe, damit die Namen ganz zu lesen sind */
  @container (max-width: 80em) { .geraete { grid-auto-flow: row; grid-template-columns: repeat(4, minmax(0, 1fr)); gap: 4px 8px; } }
  @media (max-width: 860px) {
    header { flex-wrap: wrap; gap: 8px; padding: 8px; }
    h1 { flex: 1; width: auto; }
    .darstellung { order: 1; }
    .geraete { order: 2; flex: 1 0 100%; gap: 4px; }
    .geraete button { padding: 4px 6px; font-size: 14px; }
    .k { gap: 2px; letter-spacing: -0.02em; }
  }
</style>
