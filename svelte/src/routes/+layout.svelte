<script lang="ts">
	import '../app.css';
	import { page } from '$app/state';
	import { House } from '@lucide/svelte';
	import { pages, homeColors } from '#lib/pages';

	let { children } = $props();
	let railList: HTMLElement | undefined = $state();

	// หน้าที่เปิดอยู่ (ถ้าไม่ใช่หน้าในรายการ เช่นหน้าแรก จะได้ -1)
	const index = $derived(pages.findIndex((p) => page.url.pathname.startsWith(p.href)));
	const colors = $derived(index >= 0 ? pages[index] : homeColors);
	// เมนูยาวกว่าจอ: เลื่อนให้เห็นหน้าที่เปิดอยู่เสมอ
	$effect(() => {
		index;
		railList?.querySelector('.item.active')?.scrollIntoView({ block: 'nearest' });
	});
</script>

<div class={["app", { home: page.url.pathname === '/' }]} style="--a: {colors.a}; --b: {colors.b};">
	<div class="aurora" aria-hidden="true"><i></i><i></i><i></i></div>

	{#if page.url.pathname !== '/'}
		<nav class="rail" aria-label="เมนู">
			<div class="group">
				<a class="item" href="/" aria-label="หน้าแรก"><House size={36} aria-hidden="true" /></a>
			</div>
			<div class="group scroll" style="--index: {index}" bind:this={railList}>
				{#if index >= 0}<span class="marker"></span>{/if}
				{#each pages as p, i (p.href)}
					<a class={["item", { active: i === index }]} href={p.href}>
						<p.icon size={36} aria-hidden="true" />
						<span>{p.short}</span>
					</a>
				{/each}
			</div>
		</nav>
	{/if}

	<main>
		<div class="view">{@render children()}</div>
	</main>
</div>

<style>
.app {
	/* Declared here, not on :root, so it picks up each page's --a and --b. */
	--grad: linear-gradient(120deg, var(--a), var(--b));
	position: relative;
	display: flex;
	height: 100dvh;
	overflow: hidden;
	isolation: isolate;
}

/* Radial gradients moved with transform: far cheaper than filter: blur on this GPU. */
.aurora {
	position: absolute;
	inset: 0;
	z-index: -1;
	overflow: hidden;
}

.aurora i {
	position: absolute;
	width: 75vw;
	height: 75vw;
	border-radius: 50%;
	background: radial-gradient(
		closest-side,
		color-mix(in srgb, var(--a) 38%, transparent),
		transparent
	);
	will-change: transform;
	animation: drift 16s ease-in-out infinite alternate;
}

.aurora i:nth-child(1) {
	top: -45vw;
	left: -20vw;
}

.aurora i:nth-child(2) {
	right: -25vw;
	bottom: -50vw;
	background: radial-gradient(
		closest-side,
		color-mix(in srgb, var(--b) 32%, transparent),
		transparent
	);
	animation-duration: 21s;
	animation-direction: alternate-reverse;
}

.aurora i:nth-child(3) {
	top: 10vw;
	left: 35vw;
	width: 50vw;
	height: 50vw;
	background: radial-gradient(closest-side, rgb(99 60 200 / 0.25), transparent);
	animation-duration: 26s;
}

/* หน้าแรก: หยุดพื้นหลังขยับ ลดภาระ GPU (หน้าอื่นยังขยับตามเดิม) */
.home .aurora i {
	animation-play-state: paused;
}

@keyframes drift {
	to {
		transform: translate(9vw, 6vw) scale(1.15);
	}
}

/* Every item is 92 px tall (a 5-inch screen needs 88 px or more to tap). */
.rail {
	display: flex;
	flex: none;
	flex-direction: column;
	gap: 6px;
	width: 120px;
	padding: 10px;
	box-sizing: border-box;
	border-right: 1px solid var(--line);
	background: rgb(10 8 30 / 0.55);
}

.group {
	position: relative;
	display: flex;
	flex-direction: column;
	gap: 4px;
	padding-top: 6px;
	border-top: 1px solid var(--line);
}

.item {
	position: relative;
	display: flex;
	flex: none;
	flex-direction: column;
	align-items: center;
	justify-content: center;
	gap: 0;
	height: 92px;
	border-radius: 20px;
	color: var(--muted);
	font-size: 24px;
	line-height: 1.2;
	text-decoration: none;
	transition:
		color 0.25s ease,
		transform 0.14s ease;
}

.item:active {
	transform: scale(0.93);
}

.item.active {
	color: var(--ink);
	font-weight: 600;
}

/* Slides between the six rows: one row (92) plus one gap (4) per step. */
.marker {
	position: absolute;
	top: 6px;
	right: 0;
	left: 0;
	height: 92px;
	border-radius: 20px;
	background: var(--grad);
	box-shadow: 0 6px 22px color-mix(in srgb, var(--a) 45%, transparent);
	transform: translateY(calc(var(--index) * 96px));
	transition: transform 0.38s cubic-bezier(0.3, 1.3, 0.5, 1);
}

main {
	flex: 1;
	min-width: 0;
	height: 100%;
}

.view {
	display: flex;
	flex-direction: column;
	height: 100%;
	padding: 12px 20px;
	box-sizing: border-box;
}
.group.scroll {
		flex: 1;
	}
</style>
