<script lang="ts">
	import { onDestroy } from 'svelte';
	import { RefreshCw, CameraOff } from '@lucide/svelte';
	import Header from '#lib/Header.svelte';
	import { api } from '#lib/api';

	let src = $state('');
	let error = $state('');
	let loading = $state(true);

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

	start();
	// ปิดการเชื่อมต่อสตรีมเมื่อออกจากหน้า เซิร์ฟเวอร์จะปล่อยกล้องให้โปรแกรมอื่น
	onDestroy(() => (src = ''));
</script>

<div class="page">
	<Header title="ทดสอบกล้อง" sub="ภาพสดจากกล้อง CSI">
		<button class="btn small" onclick={start}><RefreshCw size={28} />เริ่มใหม่</button>
	</Header>

	<div class="view panel">
		{#if src}
			<img {src} alt="ภาพสดจากกล้อง" onload={() => (loading = false)} onerror={failed} />
		{/if}
		{#if loading && !error}
			<p class="msg">กำลังเปิดกล้อง...</p>
		{:else if error}
			<div class="msg"><CameraOff size={72} /><p>{error}</p></div>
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
	.small {
		min-height: 64px;
		font-size: 24px;
	}
	.view {
		position: relative;
		display: grid;
		flex: 1;
		min-height: 0;
		overflow: hidden;
		place-items: center;
	}
	img {
		position: absolute;
		inset: 0;
		width: 100%;
		height: 100%;
		object-fit: contain;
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
