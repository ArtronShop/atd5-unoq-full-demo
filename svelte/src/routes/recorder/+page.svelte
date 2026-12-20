<script lang="ts">
	import { onDestroy } from 'svelte';
	import { Mic, Pause, Play, Square, Trash2, MicOff } from '@lucide/svelte';
	import Header from '#lib/Header.svelte';

	type Phase = 'idle' | 'recording' | 'paused' | 'done';

	let phase = $state<Phase>('idle');
	let error = $state('');
	let elapsed = $state(0); // วินาทีที่อัดไปแล้ว (ไม่นับช่วงพัก)
	let level = $state(0); // 0..1
	let url = $state('');
	let playing = $state(false);
	let pos = $state(0);

	let stream: MediaStream | null = null;
	let rec: MediaRecorder | null = null;
	let chunks: Blob[] = [];
	let ctx: AudioContext | null = null;
	let analyser: AnalyserNode | null = null;
	let raf = 0;
	let tick = 0;
	let player = $state<HTMLAudioElement>();

	const fmt = (s: number) =>
		`${String(Math.floor(s / 60)).padStart(2, '0')}:${String(Math.floor(s % 60)).padStart(2, '0')}`;

	function meter() {
		if (!analyser) return;
		const buf = new Uint8Array(analyser.fftSize);
		analyser.getByteTimeDomainData(buf);
		let peak = 0;
		for (const v of buf) peak = Math.max(peak, Math.abs(v - 128) / 128);
		level = Math.max(peak, level * 0.85);
		raf = requestAnimationFrame(meter);
	}

	async function start() {
		error = '';
		try {
			// ปิดตัวกรองของเบราว์เซอร์ เพื่อทดสอบสัญญาณจากไมค์จริง
			stream = await navigator.mediaDevices.getUserMedia({
				audio: { echoCancellation: false, noiseSuppression: false, autoGainControl: false }
			});
		} catch {
			error = 'เปิดไมค์ไม่ได้ ตรวจว่าบอร์ดมีการ์ดเสียงและอนุญาตให้ใช้ไมค์แล้ว';
			return;
		}
		ctx = new AudioContext();
		analyser = ctx.createAnalyser();
		analyser.fftSize = 1024;
		ctx.createMediaStreamSource(stream).connect(analyser);
		raf = requestAnimationFrame(meter);

		chunks = [];
		rec = new MediaRecorder(stream);
		rec.ondataavailable = (e) => e.data.size && chunks.push(e.data);
		rec.onstop = () => {
			url = URL.createObjectURL(new Blob(chunks, { type: rec!.mimeType }));
			phase = 'done';
			release();
		};
		rec.start(250);
		elapsed = 0;
		phase = 'recording';
		tick = window.setInterval(() => phase === 'recording' && (elapsed += 0.1), 100);
	}

	function release() {
		clearInterval(tick);
		cancelAnimationFrame(raf);
		stream?.getTracks().forEach((t) => t.stop());
		ctx?.close();
		stream = null;
		ctx = null;
		analyser = null;
		level = 0;
	}

	function pause() {
		if (phase === 'recording') {
			rec?.pause();
			phase = 'paused';
		} else {
			rec?.resume();
			phase = 'recording';
		}
	}

	function stop() {
		rec?.stop();
	}

	function discard() {
		player?.pause();
		if (url) URL.revokeObjectURL(url);
		url = '';
		playing = false;
		pos = 0;
		elapsed = 0;
		phase = 'idle';
	}

	function toggle() {
		if (player!.paused) player!.play();
		else player!.pause();
	}

	function seek(e: Event) {
		pos = +(e.target as HTMLInputElement).value;
		player!.currentTime = pos;
	}

	onDestroy(() => {
		if (rec && rec.state !== 'inactive') rec.onstop = null, rec.stop();
		release();
		if (url) URL.revokeObjectURL(url);
	});
</script>

<div class="page">
	<Header title="บันทึกเสียง" sub="อัด พัก ฟังเสียง" />

	<div class="main panel">
		{#if error}
			<div class="err"><MicOff size={64} /><p>{error}</p></div>
		{/if}

		<div class="time">{fmt(phase === 'done' ? pos : elapsed)}{#if phase === 'done'}<small> / {fmt(elapsed)}</small>{/if}</div>

		{#if phase === 'done'}
			<input
				class="range"
				type="range"
				min="0"
				max={elapsed}
				step="0.05"
				value={pos}
				oninput={seek}
				style="--v: {elapsed ? (pos / elapsed) * 100 : 0}%"
				aria-label="ตำแหน่งเสียง"
			/>
			<audio
				bind:this={player}
				src={url}
				ontimeupdate={() => (pos = Math.min(player!.currentTime, elapsed))}
				onplay={() => (playing = true)}
				onpause={() => (playing = false)}
				onended={() => ((playing = false), (pos = 0))}
			></audio>
		{:else}
			<div class="meter" aria-label="ระดับเสียงไมค์">
				<div class="bar" style="width: {Math.min(100, level * 140)}%"></div>
			</div>
			<div class="hint">{phase === 'idle' ? 'แตะปุ่มอัดเพื่อเริ่ม' : phase === 'paused' ? 'พักอยู่' : 'กำลังอัด...'}</div>
		{/if}
	</div>

	<div class="controls">
		{#if phase === 'idle'}
			<button class="btn btn-primary big" onclick={start}><Mic size={36} />อัดเสียง</button>
		{:else if phase === 'recording' || phase === 'paused'}
			<button class="btn big" onclick={pause}>
				{#if phase === 'recording'}<Pause size={36} />พัก{:else}<Mic size={36} />อัดต่อ{/if}
			</button>
			<button class="btn btn-primary big" onclick={stop}><Square size={32} />หยุด</button>
		{:else}
			<button class="btn btn-primary big" onclick={toggle}>
				{#if playing}<Pause size={36} />หยุดชั่วคราว{:else}<Play size={36} />ฟัง{/if}
			</button>
			<button class="btn big" onclick={discard}><Trash2 size={32} />ลบแล้วอัดใหม่</button>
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
	.main {
		display: flex;
		flex: 1;
		flex-direction: column;
		align-items: center;
		justify-content: center;
		gap: 24px;
		padding: 24px 60px;
	}
	.time {
		font-size: 120px;
		font-weight: 700;
		line-height: 1;
		font-variant-numeric: tabular-nums;
	}
	.time small {
		color: var(--muted);
		font-size: 48px;
		font-weight: 500;
	}
	.meter {
		width: 100%;
		height: 28px;
		overflow: hidden;
		border-radius: 99px;
		background: rgb(255 255 255 / 0.12);
	}
	.bar {
		height: 100%;
		border-radius: 99px;
		background: linear-gradient(90deg, var(--a), var(--b));
		transition: width 0.06s linear;
	}
	.hint {
		color: var(--muted);
		font-size: 26px;
	}
	.err {
		display: flex;
		flex-direction: column;
		align-items: center;
		color: #fda4af;
		font-size: 26px;
		text-align: center;
	}
	.err p {
		margin: 0;
	}
	.controls {
		display: flex;
		flex: none;
		gap: 12px;
		margin-top: 10px;
	}
	.big {
		flex: 1;
		min-height: 100px;
		font-size: 30px;
	}
</style>
