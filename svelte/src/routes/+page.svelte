<script lang="ts">
	import { onMount } from 'svelte';
	import { ChevronLeft, ChevronRight, ArrowRight } from '@lucide/svelte';
	import { pages } from '#lib/pages';

	// หน้าแรกแบบ Carousel: เลื่อนด้วยนิ้ว (scroll-snap ของเบราว์เซอร์ ไม่มี JS ต่อเฟรม) ไม่มีอนิเมชันที่วนไม่หยุด
	// จึงแทบไม่กิน CPU/GPU ตอนที่ไม่ได้แตะ
	let track: HTMLElement;
	let active = $state(0);
	let raf = 0;

	const step = () => {
		const card = track.querySelector<HTMLElement>('.card')!;
		return card.offsetWidth + parseFloat(getComputedStyle(track).columnGap || '0');
	};

	function onScroll() {
		cancelAnimationFrame(raf);
		raf = requestAnimationFrame(() => (active = Math.max(0, Math.min(pages.length - 1, Math.round(track.scrollLeft / step())))));
	}

	function go(i: number) {
		const n = Math.max(0, Math.min(pages.length - 1, i));
		track.scrollTo({ left: n * step(), behavior: 'smooth' });
	}

	// กลับมาหน้าแรกแล้วเริ่มที่การ์ดที่เพิ่งเปิดไป
	onMount(() => {
		const saved = Number(sessionStorage.getItem('atd5.home') ?? 0) || 0;
		track.scrollLeft = saved * step();
		active = saved;
		return () => cancelAnimationFrame(raf);
	});
</script>

<div class="home">
	<header>
		<h1>ATD5 <span>UNO Q</span></h1>
		<p>เลือกสิ่งที่ต้องการทดสอบ</p>
	</header>

	<div class="stage">
		<button class="arrow" aria-label="ก่อนหน้า" disabled={active === 0} onclick={() => go(active - 1)}>
			<ChevronLeft size={44} />
		</button>

		<div class="vp">
		<div class="track" bind:this={track} onscroll={onScroll}>
			{#each pages as p, i (p.href)}
				<a
					href={p.href}
					class={['card', { on: i === active }]}
					style="--tile-a: {p.a}; --tile-b: {p.b};"
					onclick={() => sessionStorage.setItem('atd5.home', String(i))}
				>
					<span class="num">{String(i + 1).padStart(2, '0')}</span>
					<span class="icon"><p.icon size={92} strokeWidth={1.7} aria-hidden="true" /></span>
					<span class="label">
						<strong>{p.name}</strong>
						<small>{p.desc}</small>
					</span>
					<span class="open">เปิด<ArrowRight size={30} /></span>
				</a>
			{/each}
		</div>
		</div>

		<button class="arrow" aria-label="ถัดไป" disabled={active === pages.length - 1} onclick={() => go(active + 1)}>
			<ChevronRight size={44} />
		</button>
	</div>

	<div class="dots" aria-hidden="true">
		{#each pages as p, i (p.href)}
			<i class={{ on: i === active }} style="--c: {p.a}"></i>
		{/each}
	</div>
</div>

<style>
	.home {
		display: flex;
		flex-direction: column;
		gap: 12px;
		height: 100%;
	}
	header {
		display: flex;
		flex: none;
		align-items: baseline;
		justify-content: space-between;
		gap: 16px;
	}
	h1 {
		margin: 0;
		font-size: 48px;
		font-weight: 700;
		line-height: 1.25;
	}
	h1 span {
		background: linear-gradient(90deg, #f472b6, #a78bfa, #67e8f9);
		-webkit-background-clip: text;
		background-clip: text;
		color: transparent;
	}
	p {
		margin: 0;
		color: var(--muted);
		font-size: 24px;
	}

	.stage {
		display: flex;
		flex: 1;
		align-items: stretch;
		gap: 8px;
		min-height: 0;
	}
	.arrow {
		display: grid;
		flex: none;
		place-items: center;
		width: 72px;
		align-self: center;
		height: 120px;
		padding: 0;
		border: 1px solid var(--line);
		border-radius: 24px;
		background: rgb(255 255 255 / 0.08);
		color: var(--text);
	}
	.arrow:active {
		background: rgb(255 255 255 / 0.18);
	}
	.arrow:disabled {
		opacity: 0.25;
	}

	/* .vp เป็น container: ใช้หน่วย cqw อิงความกว้างของมัน (ถ้าใช้ % จะวนกับ padding ของ track ทำให้การ์ดแคบ) */
	.vp {
		flex: 1;
		min-width: 0;
		container-type: inline-size;
	}
	/* --w = ความกว้างการ์ด: โชว์ ~3 ใบ ใบที่เลือกอยู่กลางจอ (padding ซ้ายขวาให้ใบแรก/ใบสุดท้ายมาอยู่กลางได้) */
	.track {
		--w: calc((100cqw - 2 * 16px) / 3);
		display: flex;
		gap: 16px;
		height: 100%;
		padding: 14px calc((100cqw - var(--w)) / 2);
		overflow-x: auto;
		overscroll-behavior: contain;
		scroll-snap-type: x mandatory;
		scrollbar-width: none;
	}
	.track::-webkit-scrollbar {
		display: none;
	}

	.card {
		position: relative;
		display: flex;
		flex: none;
		flex-direction: column;
		justify-content: space-between;
		width: var(--w);
		padding: 24px;
		border-radius: 32px;
		background: linear-gradient(150deg, var(--tile-a), var(--tile-b));
		color: var(--ink);
		text-decoration: none;
		scroll-snap-align: center;
		scale: 0.9;
		opacity: 0.6;
		transition:
			scale 0.25s ease,
			opacity 0.25s ease;
	}
	.card.on {
		scale: 1;
		opacity: 1;
	}
	.card:active {
		scale: 0.96;
	}
	.num {
		font-size: 26px;
		font-weight: 700;
		opacity: 0.55;
	}
	.icon {
		display: grid;
		place-items: center;
		align-self: center;
		width: 160px;
		height: 160px;
		border-radius: 44px;
		background: rgb(255 255 255 / 0.34);
	}
	.label {
		display: flex;
		flex-direction: column;
	}
	strong {
		font-size: 38px;
		font-weight: 700;
		line-height: 1.3;
	}
	small {
		font-size: 24px;
		font-weight: 500;
		opacity: 0.85;
	}
	.open {
		display: inline-flex;
		align-items: center;
		align-self: flex-start;
		gap: 8px;
		padding: 8px 22px;
		border-radius: 99px;
		background: rgb(20 12 44 / 0.82);
		color: #fff;
		font-size: 26px;
		font-weight: 600;
	}

	.dots {
		display: flex;
		flex: none;
		justify-content: center;
		gap: 12px;
		height: 22px;
	}
	.dots i {
		width: 14px;
		height: 14px;
		border-radius: 99px;
		background: rgb(255 255 255 / 0.22);
		transition:
			width 0.25s ease,
			background-color 0.25s ease;
	}
	.dots i.on {
		width: 44px;
		background: var(--c);
	}
</style>
