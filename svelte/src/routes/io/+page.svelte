<script lang="ts">
	import { onMount } from 'svelte';
	import Header from '#lib/Header.svelte';
	import { api } from '#lib/api';

	const N = 14; // D0..D13
	const MODES = ['INPUT', 'PULLUP', 'OUTPUT'] as const; // ตรงกับ mode 0,1,2 ของสเก็ตช์
	let modes = $state<number[]>(Array(N).fill(0));
	let level = $state<boolean[]>(Array(N).fill(false)); // ค่าที่อ่านได้จากขา
	let err = $state('');
	let alive = true;

	async function setMode(p: number) {
		const m = (modes[p] + 1) % 3;
		const r = await api('/api/mcu/io/mode', { pin: p, mode: m });
		if (!r.ok) return (err = r.error);
		modes[p] = m;
		if (m === 2) await write(p, false);
	}

	async function write(p: number, v: boolean) {
		const r = await api('/api/mcu/io/write', { pin: p, value: v });
		if (!r.ok) return (err = r.error);
		level[p] = v;
	}

	async function loop() {
		while (alive) {
			const r = await api<{ ok: boolean; values: boolean[]; error?: string }>('/api/mcu/io');
			if (r.ok) {
				err = '';
				// ขา OUTPUT ใช้ค่าที่เราสั่งไว้ (ไม่เขียนทับด้วยค่าที่อ่านกลับ)
				level = r.values.map((v, i) => (modes[i] === 2 ? level[i] : v));
			} else err = r.error ?? '';
			await new Promise((res) => setTimeout(res, r.ok ? 250 : 2000));
		}
	}

	onMount(() => {
		(async () => {
			// เริ่มต้นให้ทุกขาเป็น INPUT เพื่อให้รู้สถานะแน่นอน
			for (let p = 0; p < N; p++) {
				const r = await api('/api/mcu/io/mode', { pin: p, mode: 0 });
				if (!r.ok) {
					err = r.error;
					break;
				}
			}
			loop();
		})();
		return () => (alive = false);
	});
</script>

<div class="page">
	<Header title="ทดสอบ IO" sub="ขาดิจิทัล D0–D13 ของ STM32U5" />
	{#if err}<div class="err">{err}</div>{/if}

	<div class="grid">
		{#each modes as m, p (p)}
			<div class="pin panel" class:hi={level[p]}>
				<div class="name">D{p}</div>
				<button class="btn mode" onclick={() => setMode(p)}>{MODES[m]}</button>
				{#if m === 2}
					<button class="btn state" class:on={level[p]} onclick={() => write(p, !level[p])}>
						{level[p] ? 'HIGH' : 'LOW'}
					</button>
				{:else}
					<div class="state read" class:on={level[p]}>{level[p] ? 'HIGH' : 'LOW'}</div>
				{/if}
			</div>
		{/each}
	</div>
</div>

<style>
	.page {
		display: flex;
		flex-direction: column;
		height: 100%;
		min-height: 0;
	}
	.err {
		margin-bottom: 6px;
		color: #fda4af;
		font-size: 24px;
	}
	.grid {
		display: grid;
		flex: 1;
		grid-template-columns: repeat(7, 1fr);
		grid-template-rows: repeat(2, 1fr);
		gap: 10px;
		min-height: 0;
	}
	.pin {
		display: flex;
		flex-direction: column;
		gap: 8px;
		min-height: 0;
		padding: 12px;
	}
	.pin.hi {
		border-color: var(--b);
	}
	.name {
		font-size: 32px;
		font-weight: 700;
		line-height: 1;
	}
	.mode {
		min-height: 88px;
		padding: 0;
		font-size: 24px;
	}
	.state {
		display: grid;
		flex: 1;
		min-height: 88px;
		place-items: center;
		padding: 0;
		border-radius: 24px;
		font-size: 28px;
		font-weight: 700;
	}
	.read {
		background: rgb(255 255 255 / 0.06);
		color: var(--muted);
	}
	.state.on {
		background: var(--grad);
		color: var(--ink);
	}
</style>
