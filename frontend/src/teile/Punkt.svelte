<script lang="ts">
  // Zustand einer App als Punkt: alles läuft, teilweise, aus, gestört
  import { dauerhaft, haus } from '../lib/haus.svelte';
  import type { HausAppAnsicht } from '../lib/typen.gen';

  let { app: a, alle = false }: { app: HausAppAnsicht; alle?: boolean } = $props();
  const teile = $derived(dauerhaft(alle ? a.teile : haus.teile(a)));
  const an = $derived(teile.filter((t) => t.an).length);
  const stumm = $derived(teile.every((t) => t.an === null));
</script>

<span class="h-punkt" class:aus={an === 0} class:halb={an > 0 && an < teile.length} class:krank={teile.some((t) => t.gestoert)}
      title={stumm ? 'Gerät antwortet nicht' : `${an} von ${teile.length} Teilen laufen${teile.some((t) => t.gestoert) ? ', gestört' : ''}`}></span>
