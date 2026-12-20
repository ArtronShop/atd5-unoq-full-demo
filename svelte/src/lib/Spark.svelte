<script lang="ts">
	// กราฟเส้นแบบพื้นที่ ค่า 0..max  data เรียงจากเก่าไปใหม่  แสดงช่วงเวลา size จุดเต็มความกว้าง
	let { data, max = 100, size = 60 }: { data: number[]; max?: number; size?: number } = $props();

	const pts = $derived(
		data.map((v, i) => {
			const x = ((size - data.length + i) / (size - 1)) * 300;
			const y = 100 - Math.max(0, Math.min(1, v / max)) * 96 - 2;
			return `${x.toFixed(1)},${y.toFixed(1)}`;
		})
	);
	const first = $derived(pts[0]?.split(',')[0] ?? '300');
</script>

<svg viewBox="0 0 300 100" preserveAspectRatio="none" aria-hidden="true">
	{#each [25, 50, 75] as g (g)}<line x1="0" x2="300" y1={g} y2={g} class="grid" />{/each}
	{#if pts.length > 1}
		<polygon points="{first},100 {pts.join(' ')} 300,100" class="area" />
		<polyline points={pts.join(' ')} class="line" />
	{/if}
</svg>

<style>
	svg {
		width: 100%;
		height: 100%;
	}
	.grid {
		stroke: rgb(255 255 255 / 0.1);
		stroke-width: 1;
		vector-effect: non-scaling-stroke;
	}
	.line {
		fill: none;
		stroke: var(--b);
		stroke-width: 3;
		stroke-linejoin: round;
		vector-effect: non-scaling-stroke;
	}
	.area {
		fill: color-mix(in srgb, var(--a) 28%, transparent);
	}
</style>
