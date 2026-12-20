<script lang="ts">
	import { onDestroy } from 'svelte';
	import { Play, Square, Volume2, LoaderCircle, RadioTower } from '@lucide/svelte';
	import Header from '#lib/Header.svelte';
	import { stations, type Station } from '#lib/stations';

	let audio: HTMLAudioElement;
	let current = $state<Station | null>(null);
	let phase = $state<'idle' | 'loading' | 'playing' | 'error'>('idle');
	let volume = $state(0.8);

	function play(s: Station) {
		current = s;
		phase = 'loading';
		audio.src = s.url;
		audio.volume = volume;
		audio.play().catch(() => (phase = 'error'));
	}

	function stop() {
		audio.pause();
		audio.removeAttribute('src');
		audio.load(); // ตัดการเชื่อมต่อสตรีมจริงๆ
		phase = 'idle';
	}

	$effect(() => {
		if (audio) audio.volume = volume;
	});
	onDestroy(() => audio && stop());
</script>

<audio
	bind:this={audio}
	onplaying={() => (phase = 'playing')}
	onwaiting={() => current && (phase = 'loading')}
	onerror={() => current && (phase = 'error')}
></audio>

<div class="page">
	<Header title="วิทยุออนไลน์" sub="ฟังวิทยุไทย" />

	<div class="list scroll">
		{#each stations as s (s.url)}
			{@const on = current === s && phase !== 'idle'}
			<button class="row panel" class:active={on} onclick={() => (on ? stop() : play(s))}>
				<span class="ico">
					{#if on && phase === 'loading'}<LoaderCircle class="spin" size={40} />
					{:else if on}<Square size={36} />
					{:else}<Play size={40} />{/if}
				</span>
				<span class="name">{s.name}<small>{s.note}</small></span>
				{#if on && phase === 'playing'}<span class="tag">กำลังเล่น</span>{/if}
				{#if on && phase === 'error'}<span class="tag bad">เล่นไม่ได้</span>{/if}
			</button>
		{:else}
			<div class="empty panel">
				<RadioTower size={72} />
				<p>ยังไม่ได้ตั้งสถานีวิทยุ</p>
				<small>เพิ่ม URL สถานีในไฟล์ src/lib/stations.ts</small>
			</div>
		{/each}
	</div>

	<div class="vol panel">
		<Volume2 size={40} />
		<input
			class="range"
			type="range"
			min="0"
			max="1"
			step="0.01"
			bind:value={volume}
			style="--v: {volume * 100}%"
			aria-label="ระดับเสียง"
		/>
		<span class="pct">{Math.round(volume * 100)}</span>
	</div>
</div>

<style>
	.page {
		display: flex;
		flex-direction: column;
		height: 100%;
		min-height: 0;
	}
	.list {
		display: flex;
		flex: 1;
		flex-direction: column;
		gap: 8px;
	}
	.row {
		display: flex;
		flex: none;
		align-items: center;
		gap: 20px;
		min-height: 96px;
		padding: 0 24px;
		color: var(--text);
		font-family: inherit;
		font-size: 30px;
		text-align: left;
	}
	.row.active {
		border-color: var(--b);
	}
	.ico {
		display: grid;
		flex: none;
		place-items: center;
		width: 64px;
		height: 64px;
		border-radius: 18px;
		background: var(--grad);
		color: var(--ink);
	}
	.name {
		display: flex;
		flex: 1;
		flex-direction: column;
	}
	small {
		color: var(--muted);
		font-size: 24px;
	}
	.tag {
		color: var(--b);
		font-size: 24px;
	}
	.tag.bad {
		color: #fda4af;
	}
	.empty {
		display: flex;
		flex: 1;
		flex-direction: column;
		align-items: center;
		justify-content: center;
		gap: 8px;
		color: var(--muted);
	}
	.empty p {
		margin: 0;
		font-size: 28px;
	}
	.vol {
		display: flex;
		flex: none;
		align-items: center;
		gap: 16px;
		margin-top: 10px;
		padding: 0 24px;
	}
	.pct {
		width: 56px;
		font-size: 28px;
		text-align: right;
	}
</style>
