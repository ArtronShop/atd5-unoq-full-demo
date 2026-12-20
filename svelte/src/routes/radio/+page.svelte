<script lang="ts">
	import { onDestroy } from 'svelte';
	import { Play, Pause, SkipBack, SkipForward, Volume2, LoaderCircle, RadioTower, Radio } from '@lucide/svelte';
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

	const idx = $derived(current ? stations.indexOf(current) : -1);
	function step(d: number) {
		if (!stations.length) return;
		play(stations[(Math.max(idx, 0) + d + stations.length) % stations.length]);
	}
	function toggle() {
		if (phase === 'idle' || phase === 'error') play(current ?? stations[0]);
		else stop();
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

	<div class="cols">
		<section class="player panel">
			<div class="art" class:live={phase === 'playing'}>
				{#if phase === 'loading'}<LoaderCircle class="spin" size={110} />{:else}<Radio size={110} />{/if}
				<div class="eq" aria-hidden="true">
					{#each [0, 1, 2, 3, 4] as i (i)}<i style="--d: {i * 0.17}s"></i>{/each}
				</div>
			</div>
			<div class="meta">
				<div class="title">{current?.name ?? 'เลือกสถานี'}</div>
				<div class="stat" class:bad={phase === 'error'}>
					{#if phase === 'loading'}กำลังเชื่อมต่อ...
					{:else if phase === 'playing'}กำลังเล่น · {current?.note}
					{:else if phase === 'error'}เล่นไม่ได้ ลองสถานีอื่น
					{:else}{current ? 'หยุดอยู่' : 'แตะสถานีทางขวา หรือกดเล่น'}{/if}
				</div>
			</div>
			<div class="ctrl">
				<button class="btn round" aria-label="ก่อนหน้า" onclick={() => step(-1)}><SkipBack size={40} /></button>
				<button class="btn btn-primary round main" aria-label={phase === 'idle' || phase === 'error' ? 'เล่น' : 'หยุด'} onclick={toggle}>
					{#if phase === 'idle' || phase === 'error'}<Play size={56} />{:else}<Pause size={56} />{/if}
				</button>
				<button class="btn round" aria-label="ถัดไป" onclick={() => step(1)}><SkipForward size={40} /></button>
			</div>
			<div class="vol">
				<Volume2 size={36} />
				<input class="range" type="range" min="0" max="1" step="0.01" bind:value={volume} style="--v: {volume * 100}%" aria-label="ระดับเสียง" />
				<span class="pct">{Math.round(volume * 100)}</span>
			</div>
		</section>

		<div class="list scroll">
			{#each stations as s (s.url)}
				{@const on = current === s && phase !== 'idle'}
				<button class="row panel" class:active={on} onclick={() => (on ? stop() : play(s))}>
					<span class="ico">
						{#if on && phase === 'loading'}<LoaderCircle class="spin" size={30} />
						{:else if on && phase === 'playing'}<Pause size={30} />
						{:else}<Play size={30} />{/if}
					</span>
					<span class="name">{s.name}<small>{s.note}</small></span>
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
	</div>
</div>

<style>
	.page {
		display: flex;
		flex-direction: column;
		height: 100%;
		min-height: 0;
	}
	.cols {
		display: grid;
		flex: 1;
		grid-template-columns: 480px 1fr;
		gap: 14px;
		min-height: 0;
	}
	.player {
		display: flex;
		flex-direction: column;
		align-items: center;
		gap: 14px;
		padding: 18px 24px;
	}
	.art {
		position: relative;
		display: grid;
		flex: 1;
		place-items: center;
		width: 100%;
		min-height: 0;
		overflow: hidden;
		border-radius: 24px;
		background: var(--grad);
		color: var(--ink);
	}
	.eq {
		position: absolute;
		right: 0;
		bottom: 14px;
		left: 0;
		display: flex;
		align-items: flex-end;
		justify-content: center;
		gap: 8px;
		height: 36px;
	}
	.eq i {
		width: 10px;
		height: 8px;
		border-radius: 99px;
		background: var(--ink);
		opacity: 0.55;
	}
	.live .eq i {
		animation: eq 0.9s ease-in-out infinite alternate;
		animation-delay: var(--d);
	}
	@keyframes eq {
		to {
			height: 36px;
		}
	}
	.meta {
		width: 100%;
		text-align: center;
	}
	.title {
		overflow: hidden;
		font-size: 34px;
		font-weight: 600;
		text-overflow: ellipsis;
		white-space: nowrap;
	}
	.stat {
		color: var(--muted);
		font-size: 22px;
	}
	.stat.bad {
		color: #fda4af;
	}
	.ctrl {
		display: flex;
		align-items: center;
		gap: 20px;
	}
	.round {
		width: 96px;
		min-height: 96px;
		padding: 0;
		border-radius: 50%;
	}
	.round.main {
		width: 120px;
		min-height: 120px;
	}
	.vol {
		display: flex;
		align-items: center;
		gap: 10px;
		width: 100%;
	}
	.vol .range {
		height: 64px;
	}
	.pct {
		width: 48px;
		font-size: 24px;
		text-align: right;
	}
	.list {
		display: flex;
		flex-direction: column;
		gap: 8px;
	}
	.row {
		display: flex;
		flex: none;
		align-items: center;
		gap: 18px;
		min-height: 88px;
		padding: 0 20px;
		color: var(--text);
		font-family: inherit;
		font-size: 28px;
		text-align: left;
	}
	.row.active {
		border-color: var(--b);
		background: rgb(255 255 255 / 0.12);
	}
	.ico {
		display: grid;
		flex: none;
		place-items: center;
		width: 56px;
		height: 56px;
		border-radius: 16px;
		background: var(--grad);
		color: var(--ink);
	}
	.name {
		display: flex;
		flex: 1;
		flex-direction: column;
		min-width: 0;
	}
	.name small {
		color: var(--muted);
		font-size: 22px;
	}
	.tag.bad {
		color: #fda4af;
		font-size: 22px;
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
</style>
