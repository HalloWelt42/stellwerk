<script lang="ts">
  // Taste, die erst nach einer Sekunde Halten auslöst; die Fläche füllt sich dabei. Maus, Finger, Leertaste und Eingabe.
  import type { Snippet } from 'svelte';

  const HALTEN_MS = 1000;
  let { tun, titel, klasse = '', gesperrt = false, children }: { tun: () => void; titel: string; klasse?: string; gesperrt?: boolean; children: Snippet } = $props();
  let haelt = $state(false);
  let uhr: ReturnType<typeof setTimeout> | undefined;

  function los() {
    if (haelt || gesperrt) return;
    haelt = true;
    uhr = setTimeout(() => { haelt = false; tun(); }, HALTEN_MS);
  }
  function lassen() {
    clearTimeout(uhr);
    haelt = false;
  }
  const taste = (e: KeyboardEvent) => e.key === ' ' || e.key === 'Enter';
  $effect(() => lassen);
</script>

<button class="halten {klasse}" class:haelt style="--dauer: {HALTEN_MS}ms" disabled={gesperrt} title={titel} aria-label={titel}
        onpointerdown={(e) => { if (e.button === 0) los(); }} onpointerup={lassen} onpointerleave={lassen} onpointercancel={lassen}
        onkeydown={(e) => { if (taste(e)) { e.preventDefault(); if (!e.repeat) los(); } }} onkeyup={(e) => { if (taste(e)) lassen(); }} onblur={lassen}
        onclick={(e) => e.stopPropagation()} oncontextmenu={(e) => e.preventDefault()}>
  <span class="fuellung"></span><span class="inhalt">{@render children()}</span></button>

<style>
  .halten { position: relative; overflow: hidden; user-select: none; -webkit-user-select: none; -webkit-touch-callout: none; }
  .fuellung { position: absolute; inset: 0; background: var(--sw-gefahr); opacity: 0.75; transform: scaleX(0); transform-origin: left; }
  .haelt .fuellung { transform: scaleX(1); transition: transform var(--dauer) linear; }
  .inhalt { position: relative; display: inline-flex; align-items: center; justify-content: center; gap: 0.4em; }
</style>
