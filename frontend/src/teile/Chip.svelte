<script lang="ts">
  import { haus } from '../lib/haus.svelte';
  import { weg } from '../lib/weg.svelte';
  import Punkt from './Punkt.svelte';

  let { kennung }: { kennung: string } = $props();
  const a = $derived(haus.apps.get(kennung));
</script>

{#if a}
  <button class="h-chip" data-app={kennung} title="{a.name}, {haus.orte(a).join(', ')}" onclick={() => weg.gehe(weg.seite, kennung)}>
    <Punkt app={a} alle /><span class="h-kurz">{a.name}</span></button>
{/if}
