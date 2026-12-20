<script lang="ts">
	import { onMount } from 'svelte';
	import Header from '#lib/Header.svelte';
	import Spark from '#lib/Spark.svelte';
	import Switch from '#lib/Switch.svelte';
	import { api } from '#lib/api';
	import { Power } from '@lucide/svelte';

	type Disk = { path: string; total: number; used: number; free: number };
	type Stats = {
		cpu: number;
		cores: number[];
		mem: { total: number; used: number };
		disks: Disk[];
		temp: number | null;
		uptime: number;
		load: number[];
		info: { host: string; kernel: string; os: string; arch: string; cpus: number; ip: string };
	};

	const N = 60; // เก็บย้อนหลัง 60 วินาที
	let s = $state<Stats | null>(null);
	let cpuHist = $state<number[]>([]);
	let memHist = $state<number[]>([]);
	let auto = $state(false);
	let err = $state('');
	let confirmExit = $state(false);

	const gb = (b: number) => (b / 1024 ** 3).toFixed(1);
	const memPct = $derived(s ? (s.mem.used / s.mem.total) * 100 : 0);
	const push = (a: number[], v: number) => [...a, v].slice(-N);

	function uptime(sec: number) {
		const d = Math.floor(sec / 86400);
		const h = Math.floor((sec % 86400) / 3600);
		const m = Math.floor((sec % 3600) / 60);
		return (d ? `${d} วัน ` : '') + `${h} ชม. ${m} นาที`;
	}

	async function poll() {
		const r = await api<Stats & { ok?: boolean }>('/api/system/stats');
		if (r.ok === false) {
			err = 'ติดต่อเซิร์ฟเวอร์ไม่ได้';
			return;
		}
		err = '';
		s = r;
		cpuHist = push(cpuHist, r.cpu);
		memHist = push(memHist, (r.mem.used / r.mem.total) * 100);
	}

	async function setAuto(v: boolean) {
		const r = await api<{ on: boolean }>('/api/system/autostart', { on: v });
		auto = r.on;
	}

	async function exitKiosk() {
		confirmExit = false;
		await api('/api/system/exit-kiosk', {});
	}

	onMount(() => {
		api<{ on: boolean }>('/api/system/autostart').then((r) => (auto = !!r.on));
		poll();
		const t = setInterval(poll, 1000);
		return () => clearInterval(t);
	});
</script>

<div class="page">
	<Header title="เกี่ยวกับ" sub="สถานะของบอร์ด">
		<div class="actions">
			<Switch checked={auto} label="เริ่มอัตโนมัติเมื่อบูต" onchange={setAuto} />
			<button class="btn exit" onclick={() => (confirmExit = true)}><Power size={30} />ออกจากโปรแกรม</button>
		</div>
	</Header>

	{#if err}<div class="err">{err}</div>{/if}

	{#if s}
		<div class="grid">
			<div class="panel chart">
				<div class="head"><span>CPU</span><b>{s.cpu.toFixed(0)}%</b></div>
				<div class="plot"><Spark data={cpuHist} size={N} /></div>
				<div class="cores">
					{#each s.cores as c, i (i)}
						<div class="core"><i style="height: {c}%"></i><small>{i}</small></div>
					{/each}
				</div>
			</div>

			<div class="panel chart">
				<div class="head"><span>RAM</span><b>{gb(s.mem.used)} / {gb(s.mem.total)} GB</b></div>
				<div class="plot"><Spark data={memHist} size={N} /></div>
				<div class="sub">ใช้ {memPct.toFixed(0)}% · ว่าง {gb(s.mem.total - s.mem.used)} GB</div>
			</div>

			{#each s.disks as d (d.path)}
				<div class="panel card">
					<div class="head"><span>พื้นที่ {d.path}</span><b>{((d.used / d.total) * 100).toFixed(0)}%</b></div>
					<div class="bar"><i style="width: {(d.used / d.total) * 100}%"></i></div>
					<div class="big">เหลือ {gb(d.free)} GB</div>
					<div class="sub">ใช้ {gb(d.used)} จาก {gb(d.total)} GB</div>
				</div>
			{/each}

			<div class="panel card info">
				<div class="kv"><span>ชื่อเครื่อง</span><b>{s.info.host}</b></div>
				<div class="kv"><span>ระบบ</span><b>{s.info.os}</b></div>
				<div class="kv"><span>Kernel</span><b>{s.info.kernel}</b></div>
				<div class="kv"><span>IP</span><b>{s.info.ip || '—'}</b></div>
				<div class="kv"><span>CPU</span><b>{s.info.cpus} คอร์ {s.info.arch}</b></div>
				<div class="kv"><span>เปิดมาแล้ว</span><b>{uptime(s.uptime)}</b></div>
				<div class="kv"><span>อุณหภูมิ</span><b>{s.temp === null ? '—' : s.temp + ' °C'}</b></div>
			</div>
		</div>
	{:else}
		<p class="wait">กำลังโหลด...</p>
	{/if}
</div>

{#if confirmExit}
	<div class="overlay">
		<div class="sheet panel">
			<h2>ออกจากโปรแกรม?</h2>
			<p>หน้าจอจะกลับไปที่เดสก์ท็อป เปิดกลับได้ด้วยการรีบูตบอร์ด</p>
			<button class="btn btn-primary" onclick={exitKiosk}>ออกจากโปรแกรม</button>
			<button class="btn" onclick={() => (confirmExit = false)}>ยกเลิก</button>
		</div>
	</div>
{/if}

<style>
	.actions {
		display: flex;
		gap: 10px;
	}
	.exit {
		color: #fda4af;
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
		margin: 0;
		font-size: 32px;
		text-align: center;
	}
	.sheet p {
		margin: 0 0 8px;
		color: var(--muted);
		font-size: 24px;
		text-align: center;
	}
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
	.wait {
		color: var(--muted);
		font-size: 28px;
	}
	.grid {
		display: grid;
		flex: 1;
		grid-template-columns: repeat(12, 1fr);
		grid-template-rows: 1.25fr 1fr;
		gap: 12px;
		min-height: 0;
	}
	.chart {
		display: flex;
		flex-direction: column;
		grid-column: span 6;
		gap: 8px;
		min-height: 0;
		padding: 16px 20px;
	}
	.card {
		grid-column: span 3;
		display: flex;
		flex-direction: column;
		gap: 8px;
		min-height: 0;
		padding: 16px 20px;
	}
	.head {
		display: flex;
		align-items: baseline;
		justify-content: space-between;
		font-size: 24px;
		color: var(--muted);
	}
	.head b {
		color: var(--text);
		font-size: 32px;
	}
	.plot {
		flex: 1;
		min-height: 0;
	}
	.cores {
		display: flex;
		flex: none;
		gap: 10px;
		height: 44px;
	}
	.core {
		position: relative;
		display: flex;
		flex: 1;
		align-items: flex-end;
		overflow: hidden;
		border-radius: 8px;
		background: rgb(255 255 255 / 0.1);
	}
	.core i {
		width: 100%;
		background: var(--grad);
	}
	.core small {
		position: absolute;
		inset: 0;
		display: grid;
		place-items: center;
		font-size: 24px;
		mix-blend-mode: difference;
	}
	.sub {
		color: var(--muted);
		font-size: 24px;
	}
	.bar {
		height: 22px;
		overflow: hidden;
		border-radius: 99px;
		background: rgb(255 255 255 / 0.12);
	}
	.bar i {
		display: block;
		height: 100%;
		border-radius: 99px;
		background: var(--grad);
	}
	.big {
		margin-top: auto;
		font-size: 36px;
		font-weight: 700;
	}
	.info {
		grid-column: span 6;
		gap: 4px;
		overflow: hidden;
	}
	.kv {
		display: flex;
		align-items: baseline;
		justify-content: space-between;
		gap: 10px;
		line-height: 1.2;
	}
	.kv span {
		flex: none;
		color: var(--muted);
		font-size: 24px;
	}
	.kv b {
		overflow: hidden;
		font-size: 24px;
		font-weight: 500;
		text-overflow: ellipsis;
		white-space: nowrap;
	}
</style>
