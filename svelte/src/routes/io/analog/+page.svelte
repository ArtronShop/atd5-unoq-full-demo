<script lang="ts">
	import { onMount } from 'svelte';
	import { api } from '#lib/api';

	const N = 6; // A0..A5
	const HIST = 150; // จุดที่เก็บย้อนหลัง
	const MAX = 4095; // ADC 12 บิต
	const PAD = 22; // ระยะขอบบน/ล่างของกราฟ (กันป้ายตัวเลขโดนตัด)
	const colors = ['#f472b6', '#fde047', '#22d3ee', '#34d399', '#a78bfa', '#fb923c'];

	let on = $state<boolean[]>(Array(N).fill(false)); // ปิดทุกช่องเป็นค่าเริ่มต้น  กดเปิดทีละช่อง
	let now = $state<number[]>(Array(N).fill(0));
	let err = $state('');
	let canvas: HTMLCanvasElement;
	let wrap: HTMLDivElement;
	let alive = true;
	const hist: number[][] = Array.from({ length: N }, () => []);

	const volt = (v: number) => ((v / MAX) * 3.3).toFixed(2);

	function draw() {
		const ctx = canvas.getContext('2d')!;
		const w = canvas.width;
		const h = canvas.height;
		ctx.clearRect(0, 0, w, h);
		ctx.font = '22px Prompt, sans-serif';
		ctx.fillStyle = 'rgb(255 255 255 / 0.55)';
		ctx.strokeStyle = 'rgb(255 255 255 / 0.12)';
		ctx.lineWidth = 1;
		for (let i = 0; i <= 4; i++) {
			const y = PAD + ((h - 2 * PAD) * i) / 4;
			ctx.beginPath();
			ctx.moveTo(70, y);
			ctx.lineTo(w, y);
			ctx.stroke();
			ctx.fillText(`${((3.3 * (4 - i)) / 4).toFixed(1)}V`, 6, y + 7);
		}
		ctx.lineWidth = 3;
		ctx.lineJoin = 'round';
		for (let c = 0; c < N; c++) {
			if (!on[c] || hist[c].length < 2) continue;
			ctx.strokeStyle = colors[c];
			ctx.beginPath();
			hist[c].forEach((v, i) => {
				const x = 70 + ((w - 76) * (HIST - hist[c].length + i)) / (HIST - 1);
				const y = PAD + (h - 2 * PAD) * (1 - v / MAX);
				i ? ctx.lineTo(x, y) : ctx.moveTo(x, y);
			});
			ctx.stroke();
		}
	}

	async function loop() {
		while (alive) {
			// ไม่มีช่องไหนเปิดอยู่ ก็ไม่ต้องอ่านค่าจากบอร์ด
			if (!on.some(Boolean)) {
				await new Promise((res) => setTimeout(res, 250));
				continue;
			}
			const r = await api<{ ok: boolean; values: number[]; error?: string }>('/api/mcu/analog');
			if (r.ok) {
				err = '';
				now = r.values;
				r.values.forEach((v, i) => {
					hist[i].push(v);
					if (hist[i].length > HIST) hist[i].shift();
				});
				draw();
			} else err = r.error ?? '';
			await new Promise((res) => setTimeout(res, r.ok ? 80 : 2000));
		}
	}

	onMount(() => {
		const fit = () => {
			canvas.width = Math.round(wrap.clientWidth);
			canvas.height = Math.round(wrap.clientHeight);
			draw();
		};
		fit();
		const ro = new ResizeObserver(fit);
		ro.observe(wrap);
		loop();
		return () => {
			alive = false;
			ro.disconnect();
		};
	});
</script>

<div class="page">
	{#if err}<div class="err">{err}</div>{/if}

	<div class="plot panel" bind:this={wrap}><canvas bind:this={canvas}></canvas></div>

	<div class="chips">
		{#each on as o, c (c)}
			<button
				class="btn chip"
				class:off={!o}
				style="--c: {colors[c]}"
				aria-pressed={o}
				onclick={() => {
					on[c] = !on[c];
					if (on[c]) hist[c].length = 0; // เริ่มกราฟใหม่ ไม่เอาค่าเก่าตอนปิดอยู่มาต่อ
					draw();
				}}
			>
				<span class="dot"></span>
				<span class="lbl">A{c}<small>{o ? volt(now[c]) + ' V' : 'ปิด'}</small></span>
			</button>
		{/each}
	</div>
	<div class="note">A4 และ A5 ใช้ขาเดียวกับ I2C ช่อง 2 (Wire2)</div>
</div>

<style>
	.page {
		display: flex;
		flex-direction: column;
		height: 100%;
		min-height: 0;
	}
	.err {
		color: #fda4af;
		font-size: 24px;
	}
	.plot {
		position: relative;
		flex: 1;
		min-height: 0;
		overflow: hidden;
	}
	canvas {
		position: absolute;
		inset: 0;
	}
	.chips {
		display: flex;
		flex: none;
		gap: 8px;
		margin-top: 10px;
	}
	.chip {
		flex: 1;
		justify-content: flex-start;
		gap: 10px;
		padding: 0 14px;
		font-size: 26px;
	}
	.chip.off {
		opacity: 0.5;
	}
	.dot {
		flex: none;
		width: 22px;
		height: 22px;
		border-radius: 50%;
		background: var(--c);
	}
	.lbl {
		display: flex;
		flex-direction: column;
		align-items: flex-start;
		line-height: 1.1;
	}
	.lbl small {
		color: var(--muted);
		font-size: 24px;
		font-weight: 400;
	}
	.note {
		flex: none;
		margin-top: 4px;
		color: var(--muted);
		font-size: 24px;
	}
</style>
