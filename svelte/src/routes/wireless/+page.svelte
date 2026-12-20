<script lang="ts">
	import { onMount } from 'svelte';
	import { Wifi, WifiHigh, WifiLow, Lock, Bluetooth, BluetoothConnected, RefreshCw, Power } from '@lucide/svelte';
	import Header from '#lib/Header.svelte';
	import PasswordDialog from '#lib/PasswordDialog.svelte';
	import { api } from '#lib/api';

	type Net = { ssid: string; signal: number; secure: boolean; active: boolean; saved: boolean };
	type Status = { state: string; ssid: string; ip: string };
	type Dev = { mac: string; name: string; paired: boolean; connected: boolean };

	let status = $state<Status | null>(null);
	let nets = $state<Net[]>([]);
	let scanning = $state(false);
	let busy = $state(false);
	let note = $state('');

	let asking = $state<Net | null>(null); // กำลังกรอกรหัสผ่านของเครือข่ายนี้
	let askError = $state('');
	let acting = $state<Net | null>(null); // เครือข่ายที่เชื่อมอยู่ (เมนูตัดการเชื่อมต่อ)

	let bt = $state<{ ok: boolean; powered: boolean; devices: Dev[]; error?: string } | null>(null);
	let btBusy = $state('');

	async function scan() {
		scanning = true;
		note = '';
		const [s, r] = await Promise.all([api('/api/wifi/status'), api('/api/wifi/scan')]);
		status = s;
		if (r.ok) nets = r.networks;
		else note = r.error;
		scanning = false;
	}

	async function connect(n: Net, password = '') {
		busy = true;
		askError = '';
		note = '';
		const r = await api('/api/wifi/connect', { ssid: n.ssid, password });
		busy = false;
		if (r.ok) {
			asking = null;
			await scan();
		} else if (asking) askError = r.error;
		else note = r.error;
	}

	function tap(n: Net) {
		if (busy) return;
		if (n.active) acting = n;
		else if (n.secure && !n.saved) {
			askError = '';
			asking = n;
		} else connect(n);
	}

	async function disconnect(forget: boolean) {
		const n = acting!;
		acting = null;
		busy = true;
		if (forget) await api('/api/wifi/forget', { ssid: n.ssid });
		else await api('/api/wifi/disconnect', {});
		busy = false;
		await scan();
	}

	async function loadBt() {
		bt = await api('/api/bt/devices');
	}

	async function btScan() {
		btBusy = 'scan';
		bt = await api('/api/bt/scan', {});
		btBusy = '';
	}

	async function btToggle(d: Dev) {
		btBusy = d.mac;
		const r = await api(d.connected ? '/api/bt/disconnect' : '/api/bt/connect', { mac: d.mac });
		note = r.ok ? '' : r.error;
		await loadBt();
		btBusy = '';
	}

	async function btPower() {
		await api('/api/bt/power', { on: !bt?.powered });
		await loadBt();
	}

	onMount(() => {
		scan();
		loadBt();
	});
</script>

<div class="page">
	<Header title="ไร้สาย" sub="WiFi และบลูทูธ" />

	{#if note}<div class="note">{note}</div>{/if}

	<div class="cols">
		<section class="col">
			<div class="bar">
				<h2><Wifi size={34} />WiFi</h2>
				<button class="btn" disabled={scanning} onclick={scan}>
					<RefreshCw class={scanning ? 'spin' : ''} size={28} />{scanning ? 'กำลังสแกน' : 'สแกน'}
				</button>
			</div>
			{#if status}
				<div class="status panel">
					{#if status.state === 'connected'}
						เชื่อมต่อ <b>{status.ssid}</b> · {status.ip}
					{:else}
						ยังไม่ได้เชื่อมต่อ WiFi
					{/if}
				</div>
			{/if}
			<div class="list scroll">
				{#each nets as n (n.ssid)}
					{@const Sig = n.signal > 66 ? Wifi : n.signal > 33 ? WifiHigh : WifiLow}
					<button class="row panel" class:active={n.active} disabled={busy} onclick={() => tap(n)}>
						<Sig size={36} />
						<span class="name">{n.ssid}</span>
						{#if n.active}<span class="tag">เชื่อมต่ออยู่</span>
						{:else if n.saved}<span class="tag dim">บันทึกไว้</span>{/if}
						{#if n.secure}<Lock size={26} />{/if}
					</button>
				{:else}
					<p class="empty">{scanning ? 'กำลังสแกน...' : 'ไม่พบเครือข่าย'}</p>
				{/each}
			</div>
		</section>

		<section class="col">
			<div class="bar">
				<h2><Bluetooth size={34} />บลูทูธ</h2>
				<button class="btn" disabled={!bt?.powered || btBusy === 'scan'} onclick={btScan}>
					<RefreshCw class={btBusy === 'scan' ? 'spin' : ''} size={28} />{btBusy === 'scan' ? 'กำลังค้นหา' : 'ค้นหา'}
				</button>
				<button class="btn" onclick={btPower}><Power size={28} />{bt?.powered ? 'ปิด' : 'เปิด'}</button>
			</div>
			<div class="list scroll">
				{#if !bt}
					<p class="empty">กำลังโหลด...</p>
				{:else if !bt.ok}
					<p class="empty">{bt.error}</p>
				{:else if !bt.powered}
					<p class="empty">บลูทูธปิดอยู่</p>
				{:else}
					{#each bt.devices as d (d.mac)}
						<button class="row panel" class:active={d.connected} disabled={!!btBusy} onclick={() => btToggle(d)}>
							{#if d.connected}<BluetoothConnected size={36} />{:else}<Bluetooth size={36} />{/if}
							<span class="name">{d.name}<small>{d.mac}</small></span>
							{#if btBusy === d.mac}<span class="tag dim">กำลังทำงาน...</span>
							{:else if d.connected}<span class="tag">เชื่อมต่อ · แตะเพื่อตัด</span>
							{:else if d.paired}<span class="tag dim">จับคู่แล้ว</span>
							{:else}<span class="tag dim">แตะเพื่อจับคู่</span>{/if}
						</button>
					{:else}
						<p class="empty">ยังไม่พบอุปกรณ์ กด "ค้นหา"<br />(ตั้งอุปกรณ์เป็นโหมดจับคู่ก่อน)</p>
					{/each}
				{/if}
			</div>
		</section>
	</div>
</div>

{#if asking}
	<PasswordDialog
		ssid={asking.ssid}
		error={askError}
		{busy}
		onsubmit={(pw) => connect(asking!, pw)}
		oncancel={() => (asking = null)}
	/>
{/if}

{#if acting}
	<div class="overlay">
		<div class="sheet panel">
			<h2>{acting.ssid}</h2>
			<button class="btn btn-primary" onclick={() => disconnect(false)}>ตัดการเชื่อมต่อ</button>
			<button class="btn" onclick={() => disconnect(true)}>ลืมเครือข่ายนี้</button>
			<button class="btn" onclick={() => (acting = null)}>ปิด</button>
		</div>
	</div>
{/if}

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
		grid-template-columns: minmax(0, 1fr) minmax(0, 1fr);
		gap: 14px;
		min-height: 0;
	}
	.col {
		display: flex;
		flex-direction: column;
		min-width: 0;
		min-height: 0;
	}
	.bar {
		display: flex;
		flex: none;
		align-items: center;
		gap: 10px;
		margin-bottom: 10px;
	}
	.bar h2 {
		display: flex;
		flex: 1;
		align-items: center;
		gap: 12px;
		margin: 0;
		font-size: 32px;
		font-weight: 600;
	}
	.bar .btn {
		min-height: 72px;
		padding: 0 20px;
	}
	.status {
		flex: none;
		overflow: hidden;
		padding: 12px 20px;
		text-overflow: ellipsis;
		white-space: nowrap;
		margin-bottom: 10px;
		font-size: 24px;
	}
	.note {
		flex: none;
		margin-bottom: 8px;
		color: #fda4af;
		font-size: 24px;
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
		gap: 18px;
		min-height: 88px;
		padding: 0 20px;
		color: var(--text);
		font-family: inherit;
		font-size: 26px;
		text-align: left;
	}
	.row:active {
		background: rgb(255 255 255 / 0.14);
	}
	.row.active {
		border-color: var(--b);
	}
	.name {
		display: flex;
		flex: 1;
		flex-direction: column;
		overflow: hidden;
		text-overflow: ellipsis;
		white-space: nowrap;
	}
	.name small {
		color: var(--muted);
		font-size: 24px;
	}
	.tag {
		flex: none;
		color: var(--b);
		font-size: 24px;
	}
	.tag.dim {
		color: var(--muted);
	}
	.empty {
		margin: 40px 0;
		color: var(--muted);
		font-size: 28px;
		text-align: center;
	}
	.overlay {
		position: fixed;
		inset: 0;
		z-index: 10;
		display: grid;
		place-items: center;
		background: rgb(5 4 20 / 0.82);
	}
	.sheet {
		display: flex;
		flex-direction: column;
		gap: 12px;
		width: 560px;
		padding: 28px;
		background: #17133a;
	}
	.sheet h2 {
		margin: 0 0 8px;
		font-size: 32px;
		text-align: center;
	}
</style>
