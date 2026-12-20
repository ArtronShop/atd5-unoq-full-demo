<script lang="ts">
	import { onMount } from 'svelte';
	import { Usb, Unplug } from '@lucide/svelte';
	import Header from '#lib/Header.svelte';

	type Dev = { port: string; vid: string; pid: string; name: string; vendor: string; speed: number; kind: string };

	let devices = $state<Dev[]>([]);
	let online = $state(false);

	function speedText(s: number) {
		if (s >= 5000) return `USB 3 · ${s / 1000} Gbps`;
		if (s >= 480) return `USB 2 · ${s} Mbps`;
		if (s >= 12) return `USB 1.1 · ${s} Mbps`;
		return s ? `${s} Mbps` : '';
	}

	// เซิร์ฟเวอร์ส่งรายการใหม่เองเมื่อเสียบ/ถอด (Server-Sent Events)
	onMount(() => {
		const es = new EventSource('/api/usb/stream');
		es.onmessage = (e) => {
			online = true;
			devices = JSON.parse(e.data).devices;
		};
		es.onerror = () => (online = false);
		return () => es.close();
	});
</script>

<div class="page">
	<Header title="อุปกรณ์ USB" sub="ดูอุปกรณ์ที่เสียบอยู่">
		<span class="count">{devices.length} อุปกรณ์</span>
	</Header>

	<div class="list scroll">
		{#each devices as d (d.port)}
			<div class="row panel rise">
				<span class="ico"><Usb size={44} aria-hidden="true" /></span>
				<div class="info">
					<strong>{d.name}</strong>
					<small>{[d.vendor, d.kind].filter(Boolean).join(' · ') || '—'}</small>
				</div>
				<div class="meta">
					<span>{speedText(d.speed)}</span>
					<small>{d.vid}:{d.pid} · พอร์ต {d.port}</small>
				</div>
			</div>
		{:else}
			<div class="empty panel">
				<Unplug size={72} aria-hidden="true" />
				<p>{online ? 'ยังไม่มีอุปกรณ์ USB ที่เสียบอยู่' : 'กำลังเชื่อมต่อเซิร์ฟเวอร์...'}</p>
				{#if online}<small>เสียบอุปกรณ์แล้วรายการจะขึ้นเอง</small>{/if}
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
	.count {
		color: var(--muted);
		font-size: 24px;
	}
	.list {
		display: flex;
		flex: 1;
		flex-direction: column;
		gap: 10px;
	}
	.row {
		display: flex;
		flex: none;
		align-items: center;
		gap: 20px;
		min-height: 96px;
		padding: 10px 24px;
	}
	.ico {
		display: grid;
		flex: none;
		place-items: center;
		width: 72px;
		height: 72px;
		border-radius: 20px;
		background: var(--grad);
		color: var(--ink);
	}
	.info {
		display: flex;
		flex: 1;
		flex-direction: column;
		min-width: 0;
	}
	strong {
		overflow: hidden;
		font-size: 28px;
		text-overflow: ellipsis;
		white-space: nowrap;
	}
	small {
		color: var(--muted);
		font-size: 24px;
	}
	.meta {
		display: flex;
		flex-direction: column;
		align-items: flex-end;
		font-size: 24px;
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
