<script lang="ts">
	import { onMount, setContext } from 'svelte';
	import { page } from '$app/state';
	import { LoaderCircle, TriangleAlert } from '@lucide/svelte';
	import Header from '#lib/Header.svelte';
	import { api } from '#lib/api';

	let { children } = $props();

	const tabs = [
		{ href: '/io', name: 'IO' },
		{ href: '/io/analog', name: 'Analog' },
		{ href: '/io/i2c', name: 'I2C' }
	];

	// โหมด/ระดับของขาดิจิทัล D0..D13 อยู่ที่ layout เพื่อให้สลับแท็บแล้วไม่หาย
	const io = $state({ modes: Array<number>(14).fill(0), level: Array<boolean>(14).fill(false) });
	setContext('io', io);

	type Flash = { state: 'idle' | 'flashing' | 'done' | 'failed'; message: string };
	let flash = $state<Flash>({ state: 'idle', message: '' });
	let alive = true;
	let needInit = true; // ต้องตั้งขาเป็น INPUT ใหม่ (เริ่มต้น หรือหลัง MCU รีเซ็ตจากการแฟลช)

	async function initPins() {
		for (let p = 0; p < 14; p++) {
			const r = await api('/api/mcu/io/mode', { pin: p, mode: 0 });
			if (!r.ok) return false;
		}
		io.modes.fill(0);
		io.level.fill(false);
		return true;
	}

	async function watch() {
		let prev = '';
		while (alive) {
			flash = await api<Flash>('/api/mcu/status');
			if (prev === 'flashing' && flash.state !== 'flashing') needInit = true; // MCU เพิ่งถูกรีเซ็ต
			prev = flash.state;
			if (needInit && flash.state !== 'flashing') needInit = !(await initPins());
			await new Promise((r) => setTimeout(r, needInit || flash.state === 'flashing' ? 2000 : 5000));
		}
	}

	async function reflash() {
		flash = await api<Flash>('/api/mcu/flash', {});
	}

	onMount(() => {
		watch();
		return () => (alive = false);
	});
</script>

<div class="page">
	<Header title="ขา IO" sub="STM32U5">
		<nav class="tabs" aria-label="แท็บ">
			{#each tabs as t (t.href)}
				<a class={['btn', 'tab', { on: page.url.pathname === t.href }]} href={t.href}>{t.name}</a>
			{/each}
		</nav>
	</Header>

	{#if flash.state === 'flashing'}
		<div class="banner"><LoaderCircle class="spin" size={30} />กำลังแฟลชสเก็ตช์เข้า STM32 อัตโนมัติ: {flash.message}</div>
	{:else if flash.state === 'failed'}
		<div class="banner bad">
			<TriangleAlert size={30} />แฟลชไม่สำเร็จ: {flash.message}
			<button class="btn retry" onclick={reflash}>ลองแฟลชใหม่</button>
		</div>
	{/if}

	<div class="body">{@render children()}</div>
</div>

<style>
	.page {
		display: flex;
		flex-direction: column;
		height: 100%;
		min-height: 0;
	}
	.tabs {
		display: flex;
		gap: 8px;
	}
	.tab {
		min-width: 150px;
		padding: 0 20px;
		text-decoration: none;
	}
	.tab.on {
		border-color: transparent;
		background: var(--grad);
		color: var(--ink);
		font-weight: 600;
	}
	.banner {
		display: flex;
		flex: none;
		align-items: center;
		gap: 12px;
		margin-bottom: 8px;
		padding: 8px 20px;
		border-radius: 18px;
		background: rgb(255 255 255 / 0.1);
		font-size: 24px;
	}
	.banner.bad {
		color: #fda4af;
	}
	.retry {
		min-height: 64px;
		margin-left: auto;
		font-size: 24px;
	}
	.body {
		flex: 1;
		min-height: 0;
	}
</style>
