<script lang="ts">
	import { onMount } from 'svelte';
	import { Eraser } from '@lucide/svelte';
	import Header from '#lib/Header.svelte';

	const colors = ['#f472b6', '#fde047', '#22d3ee', '#34d399', '#ffffff', '#a78bfa'];
	const sizes = [6, 14, 28];

	let wrap: HTMLDivElement;
	let canvas: HTMLCanvasElement;
	let ctx: CanvasRenderingContext2D;
	let color = $state(colors[0]);
	let size = $state(sizes[1]);
	let touches = $state(0); // จำนวนนิ้วที่แตะอยู่ ใช้ทดสอบมัลติทัช

	// จำจุดล่าสุดของแต่ละนิ้ว (หลายนิ้ววาดพร้อมกันได้)
	const last = new Map<number, { x: number; y: number }>();

	function fit() {
		const r = wrap.getBoundingClientRect();
		const w = Math.round(r.width);
		const h = Math.round(r.height);
		if (!w || !h || (canvas.width === w && canvas.height === h)) return;
		const old = document.createElement('canvas');
		old.width = canvas.width;
		old.height = canvas.height;
		old.getContext('2d')!.drawImage(canvas, 0, 0);
		canvas.width = w;
		canvas.height = h;
		ctx.drawImage(old, 0, 0);
		ctx.lineCap = ctx.lineJoin = 'round';
	}

	onMount(() => {
		ctx = canvas.getContext('2d')!;
		fit();
		const ro = new ResizeObserver(fit);
		ro.observe(wrap);
		return () => ro.disconnect();
	});

	function pos(e: PointerEvent) {
		const r = canvas.getBoundingClientRect();
		return { x: e.clientX - r.left, y: e.clientY - r.top };
	}

	function down(e: PointerEvent) {
		canvas.setPointerCapture(e.pointerId);
		const p = pos(e);
		last.set(e.pointerId, p);
		touches = last.size;
		// แตะครั้งเดียวให้เป็นจุด
		ctx.fillStyle = color;
		ctx.beginPath();
		ctx.arc(p.x, p.y, size / 2, 0, Math.PI * 2);
		ctx.fill();
	}

	function move(e: PointerEvent) {
		const from = last.get(e.pointerId);
		if (!from) return;
		ctx.strokeStyle = color;
		ctx.lineWidth = size;
		let prev = from;
		for (const ev of e.getCoalescedEvents?.() ?? [e]) {
			const p = pos(ev);
			ctx.beginPath();
			ctx.moveTo(prev.x, prev.y);
			ctx.lineTo(p.x, p.y);
			ctx.stroke();
			prev = p;
		}
		last.set(e.pointerId, prev);
	}

	function up(e: PointerEvent) {
		last.delete(e.pointerId);
		touches = last.size;
	}

	function clear() {
		ctx.clearRect(0, 0, canvas.width, canvas.height);
	}
</script>

<div class="page">
	<Header title="ทดสอบทัชจอ" sub="วาดด้วยนิ้ว หลายนิ้วพร้อมกันได้">
		<span class="touch">นิ้วที่แตะ: {touches}</span>
	</Header>

	<div class="board panel" bind:this={wrap}>
		<canvas
			bind:this={canvas}
			onpointerdown={down}
			onpointermove={move}
			onpointerup={up}
			onpointercancel={up}
		></canvas>
	</div>

	<div class="tools">
		{#each colors as c (c)}
			<button class="btn tool" class:on={c === color} aria-label="สี {c}" onclick={() => (color = c)}>
				<span class="dot" style="background: {c}"></span>
			</button>
		{/each}
		<span class="sep"></span>
		{#each sizes as s (s)}
			<button class="btn tool" class:on={s === size} aria-label="ขนาดเส้น {s}" onclick={() => (size = s)}>
				<span class="dot" style="width: {s + 6}px; height: {s + 6}px; background: var(--text)"></span>
			</button>
		{/each}
		<button class="btn clear" onclick={clear}><Eraser size={32} />ล้าง</button>
	</div>
</div>

<style>
	.page {
		display: flex;
		flex-direction: column;
		height: 100%;
		min-height: 0;
	}
	.touch {
		color: var(--muted);
		font-size: 24px;
	}
	.board {
		flex: 1;
		min-height: 0;
		overflow: hidden;
		position: relative;
	}
	canvas {
		position: absolute;
		inset: 0;
		touch-action: none; /* ไม่ให้เบราว์เซอร์เลื่อนหน้า/ซูมเมื่อวาด */
	}
	.tools {
		display: flex;
		flex: none;
		gap: 8px;
		margin-top: 10px;
	}
	.tool {
		width: 88px;
		padding: 0;
	}
	.tool.on {
		border-color: var(--b);
		background: rgb(255 255 255 / 0.2);
	}
	.dot {
		width: 44px;
		height: 44px;
		border-radius: 50%;
	}
	.sep {
		flex: 1;
	}
	.clear {
		margin-left: 0;
	}
</style>
