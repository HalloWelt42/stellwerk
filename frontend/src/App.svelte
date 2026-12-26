<script lang="ts">
  // Schale: Kopf mit Geräten, Menü, Ansicht. Die vier Ansichten über alle Geräte teilen sich die gewählte App (sie steht
  // in der Adresse) und die Seitenleiste rechts; das Abhängigkeitsbild nutzt die ganze Breite.
  import { onMount } from 'svelte';
  import { fassungVerfolgen } from './lib/fassung.svelte';
  import { haus } from './lib/haus.svelte';
  import { TITEL } from './lib/marke';
  import { lage } from './lib/stand.svelte';
  import { weg } from './lib/weg.svelte';
  import Abhaengigkeiten from './seiten/Abhaengigkeiten.svelte';
  import AppDetail from './seiten/AppDetail.svelte';
  import Dienste from './seiten/Dienste.svelte';
  import Geraete from './seiten/Geraete.svelte';
  import Hintergrund from './seiten/Hintergrund.svelte';
  import Ordner from './seiten/Ordner.svelte';
  import Protokoll from './seiten/Protokoll.svelte';
  import Appseite from './teile/Appseite.svelte';
  import Kopf from './teile/Kopf.svelte';
  import NeueFassung from './teile/NeueFassung.svelte';
  import Rueckmeldungen from './teile/Rueckmeldungen.svelte';
  import Seitenleiste from './teile/Seitenleiste.svelte';

  lage.starten();
  haus.starten();
  // Neue Fassung des Stellwerks: von selbst neu laden, sobald es nichts unterbricht
  onMount(fassungVerfolgen);
  const s = $derived(lage.stand);
  const h = $derived(haus.stand);
  // Ohne Wahl die App, von der am meisten abhängt
  const app = $derived(haus.apps.get(weg.rest ?? '') ?? [...(h?.apps ?? [])].sort((x, y) => y.gebraucht_von.length - x.gebraucht_von.length)[0]);
  document.title = TITEL;
</script>

<div class="h-schale">
  <Kopf />
  <Seitenleiste />
  <main class="haupt" id="haupt">
    <NeueFassung />
    {#if h?.fehler}<div class="hinweis gefahr klein"><i class="fa-solid fa-file-circle-exclamation"></i><span>{h.fehler}</span></div>{/if}
    {#if !s || !h}
      <div class="verbinden"><div class="leer"><i class="fa-solid fa-traffic-light"></i>
        <h2>{lage.erreichbar ? 'Lädt' : 'Keine Verbindung zum Stellwerk'}</h2></div></div>
    {:else if weg.seite === 'apps' && weg.rest}<AppDetail stand={s} kennung={weg.rest} />
    {:else if weg.seite === 'protokoll'}<Protokoll stand={s} />
    {:else if weg.seite === 'ordner'}<Ordner stand={s} />
    {:else if app && weg.seite === 'abhaengigkeiten'}
      <div class="h-flaeche voll"><Abhaengigkeiten stand={h} {app} /></div>
    {:else if app}
      <div class="h-flaeche">
        {#if weg.seite === 'geraete'}<Geraete stand={h} wahl={app.kennung} />
        {:else if weg.seite === 'hintergrund'}<Hintergrund stand={h} wahl={app.kennung} />
        {:else}<Dienste stand={h} wahl={app.kennung} />{/if}
        <Appseite {app} />
      </div>
    {/if}
  </main>
</div>
<Rueckmeldungen />
