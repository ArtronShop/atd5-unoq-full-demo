<script lang="ts">
	import { onDestroy, onMount } from 'svelte';
	import { RefreshCw, CameraOff, ScanEye } from '@lucide/svelte';
	import Header from '#lib/Header.svelte';
	import Switch from '#lib/Switch.svelte';
	import { api } from '#lib/api';

	type Box = { label: string; conf: number; x: number; y: number; w: number; h: number };

	let src = $state('');
	let error = $state('');
	let loading = $state(true);
	let detecting = $state(true); // เปิดตรวจจับเป็นค่าเริ่มต้น
	let boxes = $state<Box[]>([]);
	const sorted = $derived([...boxes].sort((a, b) => b.conf - a.conf));
	let ms = $state(0);
	let detectError = $state('');
	let es: EventSource | null = null;
	let imgEl = $state<HTMLImageElement>();

	// ต้องสั่งเลิกโหลดภาพที่ตัว <img> โดยตรง: ถ้าแค่ถอดออกจากหน้า Chromium จะคงการเชื่อมต่อสตรีมไว้จนกว่าจะเก็บขยะ
	function dropImage() {
		if (imgEl) {
			imgEl.removeAttribute('src');
			imgEl.src = '';
		}
		src = '';
	}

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
			const s = await api<{ detect: boolean; error: string; detect_error: string }>('/api/camera/status');
			setDetect(false);
			detectError = s.detect ? s.error || 'ตรวจจับหยุดทำงาน' : s.detect_error || 'ตรวจจับไม่ได้';
		};
	}

	// หน้าจอถูกซ่อน (เบราว์เซอร์ถูกบัง/จอดับ): หยุดรับภาพและตรวจจับ เซิร์ฟเวอร์จะปิดกล้องให้ กลับมาแล้วเริ่มใหม่
	function visibility() {
		if (document.hidden) {
			es?.close();
			es = null;
			boxes = [];
			dropImage();
		} else {
			start();
			if (detecting) setDetect(true);
		}
	}

	start();
	onMount(() => setDetect(true));
	// ปิดสตรีมเมื่อออกจากหน้า เซิร์ฟเวอร์จะปล่อยกล้องให้โปรแกรมอื่น
	onDestroy(() => {
		es?.close();
		dropImage();
	});
</script>

<svelte:document onvisibilitychange={visibility} />

<div class="page">
	<Header title="ทดสอบกล้อง" sub="ภาพสดและวัตถุที่เห็น">
		<div class="act">
			<Switch checked={detecting} label="ตรวจจับวัตถุ" onchange={setDetect} />
			<button class="btn small" onclick={start} aria-label="เริ่มภาพใหม่"><RefreshCw size={28} /></button>
		</div>
	</Header>

	<div class="cols">
		<div class="view panel">
			<div class="frame">
				{#if src}
					<img bind:this={imgEl} {src} alt="ภาพสดจากกล้อง" onload={() => (loading = false)} onerror={failed} />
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
		</div>

		<aside class="side panel">
			<div class="head">
				<span><ScanEye size={30} />วัตถุที่พบ</span>
				{#if detecting}<b>{boxes.length}</b>{/if}
			</div>
			<div class="items scroll">
				{#if !detecting}
					<p class="empty">{detectError || 'ปิดการตรวจจับอยู่'}</p>
				{:else if sorted.length === 0}
					<p class="empty">ไม่พบวัตถุ</p>
				{:else}
					{#each sorted as b, i (i)}
						<div class="item">
							<div class="row"><span>{b.label}</span><b>{Math.round(b.conf * 100)}%</b></div>
							<div class="bar"><i style="width: {b.conf * 100}%"></i></div>
						</div>
					{/each}
				{/if}
			</div>
			{#if detecting && ms}<div class="ms">{ms} ms ต่อภาพ</div>{/if}
		</aside>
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
	.cols {
		display: flex;
		flex: 1;
		gap: 12px;
		min-height: 0;
	}
	.view {
		position: relative;
		display: grid;
		flex: none;
		height: 100%;
		aspect-ratio: 4 / 3;
		overflow: hidden;
		place-items: center;
	}
	/* กรอบภาพคงสัดส่วน 4:3 (ตรงกับภาพ 640x480) เพื่อให้พิกัดกรอบวัตถุ (เป็น %) ตรงกับภาพ */
	.frame {
		position: relative;
		width: 100%;
		height: 100%;
	}
	img {
		position: absolute;
		inset: 0;
		width: 100%;
		height: 100%;
	}
	.side {
		display: flex;
		flex: 1;
		flex-direction: column;
		gap: 10px;
		min-width: 0;
		padding: 16px 18px;
	}
	.head {
		display: flex;
		align-items: center;
		justify-content: space-between;
		font-size: 28px;
	}
	.head span {
		display: flex;
		align-items: center;
		gap: 10px;
	}
	.head b {
		min-width: 48px;
		padding: 0 14px;
		border-radius: 99px;
		background: var(--grad);
		color: var(--ink);
		text-align: center;
	}
	.items {
		display: flex;
		flex: 1;
		flex-direction: column;
		gap: 10px;
	}
	.item {
		flex: none;
		padding: 10px 14px;
		border-radius: 16px;
		background: rgb(255 255 255 / 0.07);
	}
	.row {
		display: flex;
		align-items: baseline;
		justify-content: space-between;
		font-size: 28px;
	}
	.row b {
		color: var(--b);
		font-size: 26px;
	}
	.bar {
		height: 8px;
		margin-top: 6px;
		overflow: hidden;
		border-radius: 99px;
		background: rgb(255 255 255 / 0.12);
	}
	.bar i {
		display: block;
		height: 100%;
		background: var(--grad);
	}
	.empty {
		margin: 60px 0;
		color: var(--muted);
		font-size: 26px;
		text-align: center;
	}
	.ms {
		color: var(--muted);
		font-size: 22px;
		text-align: center;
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
</style>
