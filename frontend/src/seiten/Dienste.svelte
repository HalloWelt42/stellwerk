<script lang="ts">
  // Alle Apps aller Geräte, nach Bereichen geordnet
  import { speicher } from '../lib/format';
  import { dauerhaft, haus, laeuft, summeMb } from '../lib/haus.svelte';
  import type { HausAppAnsicht, HausStand } from '../lib/typen.gen';
  import { weg } from '../lib/weg.svelte';
  import Halten from '../teile/Halten.svelte';
  import Punkt from '../teile/Punkt.svelte';

  let { stand: s, wahl }: { stand: HausStand; wahl: string } = $props();
  type Filter = 'alle' | 'an' | 'aus' | 'fremd';
  const FILTER: [Filter, string][] = [['alle', 'Alle'], ['an', 'Läuft'], ['aus', 'Aus'], ['fremd', 'Startet von selbst']];
  let filter = $state<Filter>('alle');
  let suche = $state('');

  function passt(a: HausAppAnsicht): boolean {
    const t = haus.teile(a);
    const text = suche.trim().toLowerCase();
    if (!t.length || (text && !a.name.toLowerCase().includes(text) && !t.some((x) => x.voll.toLowerCase().includes(text)))) return false;
    if (filter === 'an') return laeuft(t);
    if (filter === 'aus') return !laeuft(t);
    return filter === 'alle' || dauerhaft(t).some((x) => x.an && x.art !== 'stellwerk' && x.autostart);
  }
  const bereiche = $derived(s.bereiche.map((b) => ({ ...b, apps: s.apps.filter((a) => a.bereich === b.kennung && passt(a)) })).filter((b) => b.apps.length));
</script>

<div class="h-roll">
  <div class="auswahl">
    {#each FILTER as [k, name] (k)}<button class:an={filter === k} aria-pressed={filter === k} onclick={() => (filter = k)}>{name}</button>{/each}
    <input placeholder="Suchen" aria-label="Suchen" bind:value={suche} />
  </div>
  <div class="masse">
    {#each bereiche as b (b.kennung)}
      <section class="h-bereich">
        <h2><i class="fa-solid {b.symbol}"></i>{b.name}<span class="n h-zahl h-leise">{speicher(b.apps.reduce((x, a) => x + summeMb(haus.teile(a)), 0))}</span></h2>
        {#each b.apps as a (a.kennung)}
          {@const an = laeuft(a.teile)}
          {@const orte = haus.orte(a)}
          <div class="app" class:an={wahl === a.kennung}>
            <button class="ziel" onclick={() => weg.gehe('dienste', a.kennung)}>
              <Punkt app={a} /><span class="h-kurz" title={a.name}>{a.name}</span>
              <span class="ort h-kurz" title={orte.join(', ')}>{orte.length > 1 ? `${orte.length} Geräte` : orte[0]}</span>
              <span class="h-zahl h-rechts">{speicher(summeMb(haus.teile(a)))}</span></button>
            {#if !a.schaltbar}<span></span>
            {:else if haus.laufend[a.kennung]}<button class="h-taste" disabled aria-label="Wird geschaltet"><i class="fa-solid fa-circle-notch fa-spin"></i></button>
            {:else if an}<Halten klasse="h-taste" titel="{a.name}: Stopp (halten){a.gebraucht_von.length ? `, betrifft ${a.gebraucht_von.length} ${a.gebraucht_von.length === 1 ? 'App' : 'Apps'}` : ''}" tun={() => haus.schalten(a, 'anhalten')}><i class="fa-solid fa-stop"></i></Halten>
            {:else}<button class="h-taste" title="{a.name}: Start" aria-label="{a.name}: Start" onclick={() => haus.schalten(a, 'starten')}><i class="fa-solid fa-play"></i></button>{/if}
          </div>
        {/each}
      </section>
    {:else}<p class="h-leer">Nichts gefunden</p>{/each}
  </div>
</div>

<style>
  .auswahl { display: flex; gap: 4px; margin-bottom: 12px; flex-wrap: wrap; align-items: center; }
  .auswahl button { background: var(--sw-karte); padding: 6px 12px; border-radius: 3px; color: var(--sw-text-2); }
  .auswahl button.an { background: var(--sw-karte-3); color: var(--sw-text); font-weight: 600; }
  .auswahl input { font: inherit; color: inherit; border: 0; background: var(--sw-mulde); border-radius: 3px; padding: 6px 12px; width: 190px; margin-left: auto; }
  .masse { columns: 3 21em; column-gap: 12px; }
  .h-bereich { break-inside: avoid; margin-bottom: 12px; }
  .app { display: grid; grid-template-columns: minmax(0, 1fr) 30px; gap: 8px; align-items: center; padding: 3px 4px 3px 0; border-radius: 3px; min-height: 36px; }
  .app:hover { background: var(--sw-karte); }
  .app.an { background: var(--sw-karte-3); }
  .ziel { display: grid; grid-template-columns: 12px minmax(0, 1fr) 5.2em 4.9em; gap: 8px; align-items: center; text-align: left; padding: 4px 0 4px 8px; min-width: 0; }
  .ort { color: var(--sw-text-3); font-size: 0.88em; }
  @media (max-width: 860px) {
    .masse { columns: auto 21em; column-gap: 8px; }
    .h-bereich { margin-bottom: 8px; }
    .ziel { grid-template-columns: 12px minmax(0, 1fr) 4.9em; }
    .ort { display: none; }
    .auswahl { margin-bottom: 8px; }
    .auswahl button { padding: 6px 8px; }
    .auswahl input { flex: 1 1 100%; width: auto; font-size: max(17px, 1em); }
  }
</style>
