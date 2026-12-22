<script lang="ts">
	import { onDestroy } from 'svelte';
	import { Mic, Pause, Play, Square, Trash2, MicOff, X } from '@lucide/svelte';
	import Header from '#lib/Header.svelte';
	import Switch from '#lib/Switch.svelte';
	import workletUrl from '../../lib/denoise-worklet.js?url';

	type Phase = 'idle' | 'recording' | 'paused';
	/** เสียงที่อัดเก็บเป็น ArrayBuffer ใน RAM ของเบราว์เซอร์เท่านั้น (ไม่เขียนไฟล์ลงเครื่อง) */
	type Clip = { id: number; name: string; data: ArrayBuffer; mime: string; dur: number; gain: number };

	const BARS = 44;
	let phase = $state<Phase>('idle');
	let error = $state('');
	let elapsed = $state(0); // วินาทีที่อัด (ไม่นับช่วงพัก)
	let wave = $state<number[]>(Array(BARS).fill(0));
	let clips = $state<Clip[]>([]);
	let playingId = $state(0);
	let pos = $state(0);
	// ตัดเสียงรบกวนคงที่ด้วยซอฟต์แวร์ (denoise-worklet.js)  จำค่าที่ตั้งไว้ในเบราว์เซอร์
	const LEVEL_NAMES = ['เบา', 'กลาง', 'แรง'];
	let nrOn = $state(localStorage.getItem('atd5.nr') !== '0');
	let nrLevel = $state(Number(localStorage.getItem('atd5.nrlevel') ?? 1) || 1);
	$effect(() => {
		localStorage.setItem('atd5.nr', nrOn ? '1' : '0');
		localStorage.setItem('atd5.nrlevel', String(nrLevel));
	});

	let stream: MediaStream | null = null;
	let rec: MediaRecorder | null = null;
	let chunks: Blob[] = [];
	let ctx: AudioContext | null = null;
	let analyser: AnalyserNode | null = null;
	let raf = 0;
	let tick = 0;
	let last = 0;
	let saving = true; // false = ทิ้งเสียงที่อัด
	let seq = 0;
	let player: HTMLAudioElement | null = null;
	let pCtx: AudioContext | null = null; // วงจรเล่นกลับ (มีตัวเร่งเสียง)

	// เร่งเสียงตอนเล่นกลับ: ไมค์บนบอร์ดเบา จึงวัดความดังของคลิปแล้วขยายให้ดังใกล้เคียงวิทยุ
	let boostOn = $state(localStorage.getItem('atd5.boost') !== '0');
	$effect(() => localStorage.setItem('atd5.boost', boostOn ? '1' : '0'));
	const TARGET = 0.6; // ระดับยอดเสียงเป้าหมาย (0..1) ใช้เปอร์เซนไทล์ 99 กันไม่ให้เสียงสะดุ้งหรือคลิกครั้งเดียวมากำหนดเกน
	const MAX_GAIN = 12; // เกนสูงสุด ~ +21.6 dB กันขยายเสียงรบกวนจนล้น

	/** ถอดรหัสคลิปแล้วคำนวณเกนที่ทำให้เสียงดังถึงระดับเป้าหมาย (ไม่ลดเสียงที่ดังอยู่แล้ว) */
	async function gainFor(data: ArrayBuffer): Promise<number> {
		try {
			const dc = new OfflineAudioContext(1, 1, 48000);
			const buf = await dc.decodeAudioData(data.slice(0));
			const bins = new Uint32Array(1001);
			let n = 0;
			for (let ch = 0; ch < buf.numberOfChannels; ch++) {
				for (const v of buf.getChannelData(ch)) {
					bins[Math.min(1000, Math.floor(Math.abs(v) * 1000))]++;
					n++;
				}
			}
			let acc = 0;
			let p99 = 1;
			for (let i = 0; i <= 1000; i++) {
				acc += bins[i];
				if (acc >= n * 0.99) {
					p99 = Math.max(i, 1) / 1000;
					break;
				}
			}
			return Math.max(1, Math.min(MAX_GAIN, TARGET / p99));
		} catch {
			return 1;
		}
	}
	let playUrl = '';

	const total = $derived(clips.reduce((n, c) => n + c.data.byteLength, 0));
	const fmt = (s: number) =>
		`${String(Math.floor(s / 60)).padStart(2, '0')}:${String(Math.floor(s % 60)).padStart(2, '0')}`;
	const kb = (b: number) => (b >= 1048576 ? (b / 1048576).toFixed(1) + ' MB' : Math.max(1, Math.round(b / 1024)) + ' KB');

	function meter(t: number) {
		if (!analyser) return;
		if (t - last > 80) {
			last = t;
			const buf = new Uint8Array(analyser.fftSize);
			analyser.getByteTimeDomainData(buf);
			let peak = 0;
			for (const v of buf) peak = Math.max(peak, Math.abs(v - 128) / 128);
			wave = [...wave.slice(1), phase === 'recording' ? Math.min(1, peak * 1.6) : 0];
		}
		raf = requestAnimationFrame(meter);
	}

	async function start() {
		error = '';
		stopPlay();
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
		// สายเสียง: ไมค์ -> (กรองความถี่ต่ำ -> ตัดเสียงรบกวน) -> ตัวอัด และ -> กราฟระดับเสียง
		let tail: AudioNode = ctx.createMediaStreamSource(stream);
		if (nrOn) {
			try {
				await ctx.audioWorklet.addModule(workletUrl);
				const hp = ctx.createBiquadFilter(); // ตัดเสียงทุ้มต่ำกว่า 70 Hz (ลมกระแทก เสียงสั่นสะเทือน)
				hp.type = 'highpass';
				hp.frequency.value = 70;
				hp.Q.value = 0.7;
				const dn = new AudioWorkletNode(ctx, 'atd5-denoise', {
					outputChannelCount: [1],
					channelCount: 1,
					channelCountMode: 'explicit'
				});
				dn.port.postMessage(nrLevel);
				tail.connect(hp).connect(dn);
				tail = dn;
			} catch {
				error = 'ตัดเสียงรบกวนไม่ได้ จึงอัดแบบไม่กรอง';
			}
		}
		const dest = ctx.createMediaStreamDestination();
		tail.connect(dest);
		tail.connect(analyser);

		chunks = [];
		saving = true;
		rec = new MediaRecorder(dest.stream);
		rec.ondataavailable = (e) => e.data.size && chunks.push(e.data);
		const mine = rec;
		rec.onstop = async () => {
			const dur = elapsed;
			const mime = mine.mimeType;
			const parts = chunks;
			chunks = [];
			release();
			phase = 'idle';
			if (saving && parts.length) {
				const data = await new Blob(parts, { type: mime }).arrayBuffer();
				seq += 1;
				const gain = await gainFor(data);
				clips = [{ id: seq, name: `บันทึก ${seq}`, data, mime, dur, gain }, ...clips];
			}
		};
		rec.start(250);
		elapsed = 0;
		phase = 'recording';
		raf = requestAnimationFrame(meter);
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
		wave = Array(BARS).fill(0);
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

	function finish(save: boolean) {
		saving = save;
		rec?.stop();
	}

	function stopPlay() {
		player?.pause();
		player = null;
		pCtx?.close();
		pCtx = null;
		if (playUrl) URL.revokeObjectURL(playUrl);
		playUrl = '';
		playingId = 0;
		pos = 0;
	}

	function playClip(c: Clip) {
		if (playingId === c.id) return stopPlay();
		stopPlay();
		playUrl = URL.createObjectURL(new Blob([c.data], { type: c.mime }));
		const a = new Audio(playUrl);
		if (boostOn && c.gain > 1.05) {
			// เสียง -> เกน -> ลิมิตเตอร์ (กันเสียงแตกเมื่อขยาย) -> ลำโพง
			pCtx = new AudioContext();
			const g = pCtx.createGain();
			g.gain.value = c.gain;
			const lim = pCtx.createDynamicsCompressor();
			lim.threshold.value = -3;
			lim.knee.value = 0;
			lim.ratio.value = 20;
			lim.attack.value = 0.003;
			lim.release.value = 0.1;
			pCtx.createMediaElementSource(a).connect(g).connect(lim).connect(pCtx.destination);
			pCtx.resume();
		}
		a.ontimeupdate = () => (pos = Math.min(a.currentTime, c.dur));
		a.onended = stopPlay;
		a.onerror = stopPlay;
		player = a;
		playingId = c.id;
		a.play().catch(stopPlay);
	}

	function remove(c: Clip) {
		if (playingId === c.id) stopPlay();
		clips = clips.filter((x) => x.id !== c.id);
	}

	onDestroy(() => {
		if (rec && rec.state !== 'inactive') (rec.onstop = null), rec.stop();
		release();
		stopPlay();
	});
</script>

<div class="page">
	<Header title="บันทึกเสียง" sub="เก็บใน RAM เท่านั้น" />

	<div class="cols">
		<section class="rec panel">
			<div class="time" class:live={phase === 'recording'}>{fmt(elapsed)}</div>
			<div class="state">
				{#if phase === 'recording'}<i class="dot"></i>กำลังอัด
				{:else if phase === 'paused'}พักอยู่
				{:else}พร้อมอัด{/if}
			</div>

			<div class="wave" aria-label="ระดับเสียงไมค์">
				{#each wave as w, i (i)}
					<i style="height: {6 + w * 94}%"></i>
				{/each}
			</div>

			{#if error}<div class="err"><MicOff size={32} />{error}</div>{/if}

			<div class="nr">
				<Switch checked={nrOn} label="ตัดเสียงรบกวน" onchange={(v) => (nrOn = v)} />
				<div class="seg" class:off={!nrOn || phase !== 'idle'}>
					{#each LEVEL_NAMES as n, i (i)}
						<button class="btn" class:on={nrLevel === i} disabled={!nrOn || phase !== 'idle'} onclick={() => (nrLevel = i)}>{n}</button>
					{/each}
				</div>
			</div>

			<div class="ctrl">
				{#if phase === 'idle'}
					<button class="recbtn" aria-label="เริ่มอัด" onclick={start}><Mic size={64} /></button>
				{:else}
					<button class="btn round" aria-label="ทิ้งเสียงนี้" onclick={() => finish(false)}><Trash2 size={36} /></button>
					<button class="recbtn stop" aria-label="หยุดและบันทึก" onclick={() => finish(true)}><Square size={52} /></button>
					<button class="btn round" aria-label={phase === 'recording' ? 'พัก' : 'อัดต่อ'} onclick={pause}>
						{#if phase === 'recording'}<Pause size={40} />{:else}<Mic size={40} />{/if}
					</button>
				{/if}
			</div>
		</section>

		<section class="clips">
			<div class="head">
				<div class="ttl">
					<span>รายการที่อัด ({clips.length})</span>
					<small>{kb(total)} ใน RAM · หายเมื่อปิดหน้านี้</small>
				</div>
				<Switch checked={boostOn} label="เร่งเสียงเล่นกลับ" onchange={(v) => (boostOn = v)} />
			</div>
			<div class="list scroll">
				{#each clips as c (c.id)}
					{@const on = playingId === c.id}
					<div class="row panel rise" class:active={on}>
						<button class="ico" aria-label={on ? 'หยุดเล่น' : 'เล่น'} onclick={() => playClip(c)}>
							{#if on}<Pause size={32} />{:else}<Play size={32} />{/if}
						</button>
						<div class="info">
							<b>{c.name}</b>
							<small>{on ? `${fmt(pos)} / ${fmt(c.dur)}` : fmt(c.dur)} · {kb(c.data.byteLength)}{boostOn && c.gain > 1.05 ? ` · เร่ง +${(20 * Math.log10(c.gain)).toFixed(0)} dB` : ''}</small>
							{#if on}<div class="prog"><i style="width: {c.dur ? (pos / c.dur) * 100 : 0}%"></i></div>{/if}
						</div>
						<button class="x" aria-label="ลบ" onclick={() => remove(c)}><X size={30} /></button>
					</div>
				{:else}
					<div class="empty"><Mic size={64} /><p>ยังไม่มีเสียงที่อัด</p></div>
				{/each}
			</div>
		</section>
	</div>
</div>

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
		grid-template-columns: 560px 1fr;
		gap: 14px;
		min-height: 0;
	}
	.rec {
		display: flex;
		flex-direction: column;
		align-items: center;
		gap: 8px;
		padding: 18px 24px;
	}
	.time {
		font-size: 110px;
		font-weight: 700;
		line-height: 1.1;
		font-variant-numeric: tabular-nums;
	}
	.time.live {
		color: #fda4af;
	}
	.state {
		display: flex;
		align-items: center;
		gap: 10px;
		color: var(--muted);
		font-size: 26px;
	}
	.dot {
		width: 16px;
		height: 16px;
		border-radius: 50%;
		background: #fb7185;
		animation: blink 1s ease-in-out infinite;
	}
	@keyframes blink {
		50% {
			opacity: 0.2;
		}
	}
	.wave {
		display: flex;
		flex: 1;
		align-items: center;
		gap: 5px;
		width: 100%;
		min-height: 0;
	}
	.wave i {
		flex: 1;
		min-height: 6px;
		border-radius: 99px;
		background: linear-gradient(var(--a), var(--b));
		transition: height 0.08s linear;
	}
	.err {
		display: flex;
		align-items: center;
		gap: 10px;
		color: #fda4af;
		font-size: 22px;
	}
	.nr {
		display: flex;
		align-items: center;
		gap: 10px;
		width: 100%;
	}
	.seg {
		display: flex;
		flex: 1;
		gap: 6px;
	}
	.seg .btn {
		flex: 1;
		min-height: 88px;
		padding: 0;
	}
	.seg .btn.on {
		border-color: transparent;
		background: var(--grad);
		color: var(--ink);
		font-weight: 600;
	}
	.ctrl {
		display: flex;
		align-items: center;
		justify-content: center;
		gap: 28px;
		min-height: 110px;
	}
	.recbtn {
		display: grid;
		place-items: center;
		width: 124px;
		height: 124px;
		border: 6px solid rgb(255 255 255 / 0.85);
		border-radius: 50%;
		background: #e11d48;
		color: #fff;
		box-shadow: 0 8px 30px rgb(225 29 72 / 0.45);
		transition: transform 0.14s ease;
	}
	.recbtn:active {
		transform: scale(0.93);
	}
	.round {
		width: 96px;
		min-height: 96px;
		padding: 0;
		border-radius: 50%;
	}
	.clips {
		display: flex;
		flex-direction: column;
		min-width: 0;
		min-height: 0;
	}
	.head {
		display: flex;
		flex: none;
		align-items: center;
		justify-content: space-between;
		gap: 12px;
		margin-bottom: 8px;
		font-size: 28px;
	}
	.ttl {
		display: flex;
		flex-direction: column;
		min-width: 0;
	}
	.head small {
		color: var(--muted);
		font-size: 22px;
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
		gap: 16px;
		min-height: 96px;
		padding: 0 12px 0 16px;
	}
	.row.active {
		border-color: var(--b);
	}
	.ico {
		display: grid;
		flex: none;
		place-items: center;
		width: 72px;
		height: 72px;
		border: 0;
		border-radius: 50%;
		background: var(--grad);
		color: var(--ink);
	}
	.info {
		display: flex;
		flex: 1;
		flex-direction: column;
		gap: 2px;
		min-width: 0;
	}
	.info b {
		font-size: 28px;
		font-weight: 500;
	}
	.info small {
		color: var(--muted);
		font-size: 22px;
	}
	.prog {
		height: 8px;
		overflow: hidden;
		border-radius: 99px;
		background: rgb(255 255 255 / 0.14);
	}
	.prog i {
		display: block;
		height: 100%;
		background: var(--grad);
	}
	.x {
		display: grid;
		flex: none;
		place-items: center;
		width: 72px;
		height: 72px;
		border: 0;
		border-radius: 50%;
		background: transparent;
		color: var(--muted);
	}
	.x:active {
		background: rgb(255 255 255 / 0.14);
	}
	.empty {
		display: flex;
		flex: 1;
		flex-direction: column;
		align-items: center;
		justify-content: center;
		color: var(--muted);
	}
	.empty p {
		margin: 0;
		font-size: 26px;
	}
</style>
