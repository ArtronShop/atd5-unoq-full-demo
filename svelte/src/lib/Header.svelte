<script lang="ts">
	import type { Snippet } from 'svelte';
	let { title, sub, children }: { title: string; sub?: string; children?: Snippet } = $props();
</script>

<header>
	<h1 class="grad-text">{title}</h1>
	{#if sub}<p>{sub}</p>{/if}
	<div class="extra">{@render children?.()}</div>
</header>

<style>
	header {
		display: flex;
		flex: none;
		align-items: baseline;
		gap: 16px;
		margin-bottom: 10px;
	}
	h1 {
		margin: 0;
		font-size: 40px;
		font-weight: 700;
		line-height: 1.3;
	}
	p {
		margin: 0;
		color: var(--muted);
		font-size: 24px;
	}
	.extra {
		margin-left: auto;
	}
</style>
