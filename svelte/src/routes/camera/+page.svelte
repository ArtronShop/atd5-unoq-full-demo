<script lang="ts">
	import { onDestroy } from 'svelte';
	import { RefreshCw, CameraOff, ScanEye } from '@lucide/svelte';
	import Header from '#lib/Header.svelte';
	import Switch from '#lib/Switch.svelte';
	import { api } from '#lib/api';

	type Box = { label: string; conf: number; x: number; y: number; w: number; h: number };

	let src = $state('');
	let error = $state('');
	let loading = $state(true);
	let detecting = $state(false);
	let boxes = $state<Box[]>([]);
	let ms = $state(0);
	let detectError = $state('');
	let es: EventSource | null = null;

	// ใส่ ?t= กันเบราว์เซอร์ใช้ภาพค้างเดิมเมื่อเริ่มใหม่
	function start() {
		error = '';
		loading = true;
		src = '/api/camera/stream?t=' + Date.now();
	}

	async function failed() {
		src = '';
		loading = false;
		const s = await api<{ error: string }>('/api/camera/status');
		error = s.error || 'เปิดกล้องไม่ได้ (กล้องอาจถูกโปรแกรมอื่นใช้อยู่)';
	}

	function setDetect(on: boolean) {
		es?.close();
		es = null;
		boxes = [];
		detectError = '';
		detecting = on;
		if (!on) return;
		es = new EventSource('/api/camera/detect');
		es.onmessage = (e) => {
			const d = JSON.parse(e.data);
			if (d.error) {
				detectError = d.error;
				setDetect(false);
				detectError = d.error;
			} else {
				boxes = d.boxes;
				ms = d.ms;
			}
		};
		// EventSource ไม่บอกข้อความของ HTTP 503 จึงถามสถานะเอง
		es.onerror = async () => {
			if (!es || es.readyState !== EventSource.CLOSED) return;
			const s = await api<{ detect: boolean; error: string }>('/api/camera/status');
			setDetect(false);
			detectError = s.detect ? s.error || 'ตรวจจับหยุดทำงาน' : 'ยังไม่ได้ติดตั้ง python3-opencv บนบอร์ด';
		};
	}

	start();
	// ปิดสตรีมเมื่อออกจากหน้า เซิร์ฟเวอร์จะปล่อยกล้องให้โปรแกรมอื่น
	onDestroy(() => {
		es?.close();
		src = '';
	});
</script>

<div class="page">
	<Header title="ทดสอบกล้อง" sub="ภาพสดและวัตถุที่เห็น">
		<div class="act">
			<Switch checked={detecting} label="ตรวจจับวัตถุ" onchange={setDetect} />
			<button class="btn small" onclick={start} aria-label="เริ่มภาพใหม่"><RefreshCw size={28} /></button>
		</div>
	</Header>

	<div class="view panel">
		<div class="frame">
			{#if src}
				<img {src} alt="ภาพสดจากกล้อง" onload={() => (loading = false)} onerror={failed} />
			{/if}
			{#each boxes as b, i (i)}
				<div class="box" style="left: {b.x * 100}%; top: {b.y * 100}%; width: {b.w * 100}%; height: {b.h * 100}%">
					<span>{b.label} {Math.round(b.conf * 100)}%</span>
				</div>
			{/each}
		</div>

		{#if loading && !error}
			<p class="msg">กำลังเปิดกล้อง...</p>
		{:else if error}
			<div class="msg"><CameraOff size={72} /><p>{error}</p></div>
		{/if}

		{#if detecting}
			<div class="stat"><ScanEye size={28} />พบ {boxes.length} วัตถุ · {ms} ms ต่อภาพ</div>
		{:else if detectError}
			<div class="stat bad">{detectError}</div>
		{/if}
	</div>
</div>

<style>
	.page {
		display: flex;
		flex-direction: column;
		height: 100%;
		min-height: 0;
	}
	.act {
		display: flex;
		gap: 10px;
	}
	.small {
		width: 88px;
		padding: 0;
	}
	.view {
		position: relative;
		display: grid;
		flex: 1;
		min-height: 0;
		overflow: hidden;
		place-items: center;
	}
	/* กรอบภาพคงสัดส่วน 800x480 เพื่อให้พิกัดกรอบวัตถุ (เป็น %) ตรงกับภาพ */
	.frame {
		position: relative;
		max-width: 100%;
		max-height: 100%;
		height: 100%;
		aspect-ratio: 5 / 3;
	}
	img {
		position: absolute;
		inset: 0;
		width: 100%;
		height: 100%;
	}
	.box {
		position: absolute;
		border: 3px solid var(--b);
		border-radius: 6px;
		box-shadow: 0 0 0 1px rgb(0 0 0 / 0.5);
	}
	.box span {
		position: absolute;
		left: -3px;
		bottom: 100%;
		padding: 0 10px;
		border-radius: 8px 8px 8px 0;
		background: var(--b);
		color: var(--ink);
		font-size: 24px;
		font-weight: 600;
		white-space: nowrap;
	}
	.msg {
		position: absolute;
		display: flex;
		flex-direction: column;
		align-items: center;
		gap: 12px;
		max-width: 80%;
		color: var(--muted);
		font-size: 26px;
		text-align: center;
	}
	.msg p {
		margin: 0;
	}
	.stat {
		position: absolute;
		left: 16px;
		bottom: 12px;
		display: flex;
		align-items: center;
		gap: 8px;
		padding: 6px 16px;
		border-radius: 99px;
		background: rgb(10 8 30 / 0.7);
		font-size: 24px;
	}
	.stat.bad {
		color: #fda4af;
	}
</style>
