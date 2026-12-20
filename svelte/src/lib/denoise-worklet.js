// @ts-nocheck  (ไฟล์นี้รันในเธรดเสียง AudioWorklet และทดสอบด้วย Node จึงไม่ตรวจชนิดด้วย TypeScript)
/**
 * ตัดเสียงรบกวนคงที่ (เสียงซ่า เสียงฮัม) ด้วย spectral subtraction แบบปรับตัวเอง
 * ทำงานใน AudioWorklet (เธรดเสียง) ไม่ต้องใช้ไลบรารีเสริม
 *
 * วิธีทำงาน (ทุกๆ 128 ตัวอย่าง = 1 รอบของ AudioWorklet):
 *  1. เก็บเสียงล่าสุด 512 ตัวอย่าง คูณหน้าต่าง sqrt-Hann แล้วทำ FFT
 *  2. ประมาณ "สเปกตรัมเสียงรบกวน" รายความถี่ด้วย median tracking:
 *     ค่ากลางของพลังงานที่เรียบแล้วในแต่ละความถี่ ซึ่งขยับขึ้น/ลงช้าๆ ตามเสียงรบกวนที่เปลี่ยนช้า
 *     (เสียงพูดไม่คงที่ จึงไม่ถูกนับเป็นเสียงรบกวน เสียงฮัมที่คงที่จะถูกจับได้เอง)
 *  3. คำนวณเกนรายความถี่ g = max(gmin, 1 - a*N/P) ลดเสียงส่วนที่ใกล้ระดับเสียงรบกวน
 *     ทำให้เรียบทั้งแกนความถี่และเวลา เพื่อไม่ให้มีเสียงกรุ๊งกริ๊ง (musical noise)
 *  4. IFFT แล้ว overlap-add กลับเป็นเสียง
 * หน่วงเสียง 512 ตัวอย่าง (~10 ms) ไม่มีผลกับการอัด
 */
export const N = 512;
export const HOP = 128;
const H = N / 2 + 1;
const WARM = 150;

/** ระดับการตัด: a = ความแรงของการลบ, gmin = เสียงที่เหลืออย่างน้อย (เกนต่ำสุด) */
export const LEVELS = [
	{ a: 1.5, gmin: 0.2 }, // เบา  (ลดได้ ~14 dB)
	{ a: 2.2, gmin: 0.1 }, // กลาง (ลดได้ ~20 dB)
	{ a: 3.0, gmin: 0.04 } // แรง  (ลดได้ ~28 dB)
];

const REV = new Uint16Array(N);
const COS = new Float64Array(N / 2);
const SIN = new Float64Array(N / 2);
for (let i = 0; i < N; i++) {
	let r = 0;
	for (let b = 0; b < Math.log2(N); b++) if (i & (1 << b)) r |= 1 << (Math.log2(N) - 1 - b);
	REV[i] = r;
}
for (let i = 0; i < N / 2; i++) {
	COS[i] = Math.cos((2 * Math.PI * i) / N);
	SIN[i] = -Math.sin((2 * Math.PI * i) / N);
}

/** FFT radix-2 แบบ in-place */
function fft(re, im) {
	for (let i = 0; i < N; i++) {
		const j = REV[i];
		if (j > i) {
			let t = re[i]; re[i] = re[j]; re[j] = t;
			t = im[i]; im[i] = im[j]; im[j] = t;
		}
	}
	for (let size = 2; size <= N; size <<= 1) {
		const half = size >> 1;
		const step = N / size;
		for (let s = 0; s < N; s += size) {
			for (let k = 0; k < half; k++) {
				const c = COS[k * step], sn = SIN[k * step];
				const a = s + k, b = a + half;
				const tr = re[b] * c - im[b] * sn;
				const ti = re[b] * sn + im[b] * c;
				re[b] = re[a] - tr; im[b] = im[a] - ti;
				re[a] += tr; im[a] += ti;
			}
		}
	}
}

export class Denoiser {
	constructor(level = 1) {
		this.setLevel(level);
		this.win = new Float64Array(N);
		for (let i = 0; i < N; i++) this.win[i] = Math.sqrt(0.5 - 0.5 * Math.cos((2 * Math.PI * i) / N));
		this.inBuf = new Float64Array(N);
		this.acc = new Float64Array(N);
		this.re = new Float64Array(N);
		this.im = new Float64Array(N);
		this.ps = new Float64Array(H); // พลังงานเรียบแล้ว
		this.noise = new Float64Array(H);
		this.g = new Float64Array(H).fill(1);
		this.gRaw = new Float64Array(H);
		this.gPrev = new Float64Array(H).fill(1);
		this.frames = 0;
		const fps = sampleRateHz() / HOP;
		this.rise = 1 + 0.0015 * (375 / fps);
		this.fall = 1 - 0.0015 * (375 / fps);
	}

	setLevel(i) {
		const l = LEVELS[Math.max(0, Math.min(LEVELS.length - 1, i | 0))];
		this.a = l.a;
		this.gmin = l.gmin;
	}

	/** ป้อนเสียง HOP ตัวอย่าง คืนเสียงที่กรองแล้ว HOP ตัวอย่าง (หน่วง N-HOP) */
	process(inp, out) {
		const { inBuf, acc, re, im, ps, noise, g, gRaw, gPrev, win } = this;
		inBuf.copyWithin(0, HOP);
		for (let i = 0; i < HOP; i++) inBuf[N - HOP + i] = inp[i];
		for (let i = 0; i < N; i++) {
			re[i] = inBuf[i] * win[i];
			im[i] = 0;
		}
		fft(re, im);

		const first = this.frames++ === 0;
		for (let k = 0; k < H; k++) {
			const p = re[k] * re[k] + im[k] * im[k];
			ps[k] = first ? p : 0.7 * ps[k] + 0.3 * p;
			// ติดตามค่ากลาง (median) ของพลังงาน: ขึ้นช้า ลงช้าเท่ากัน ถ้าต่ำกว่ามากๆ ให้ลงเร็วเพื่อตามทัน
			// ~0.4 วินาทีแรก: เฉลี่ยค่าทั้งหมดเป็นค่าตั้งต้น (สมมติว่าเริ่มอัดตอนยังไม่พูด) แล้วค่อยติดตามต่อ
			if (this.frames <= WARM) noise[k] += (ps[k] - noise[k]) / this.frames;
			else if (ps[k] > noise[k]) noise[k] *= this.rise;
			else if (ps[k] < 0.3 * noise[k]) noise[k] *= 0.97;
			else noise[k] *= this.fall;
		}
		// เกนรายความถี่ (คูณ 1.3 ชดเชยที่ค่า median ต่ำกว่าค่าเฉลี่ยจริง)
		for (let k = 0; k < H; k++) {
			gRaw[k] = Math.max(this.gmin, 1 - (this.a * 1.3 * noise[k]) / (ps[k] + 1e-20));
		}
		for (let k = 0; k < H; k++) {
			const s = 0.25 * gRaw[Math.max(0, k - 1)] + 0.5 * gRaw[k] + 0.25 * gRaw[Math.min(H - 1, k + 1)];
			// เปิดเกนเร็ว (ไม่ตัดต้นคำพูด) ปิดเกนช้าลง
			g[k] = s > gPrev[k] ? s : 0.75 * gPrev[k] + 0.25 * s;
			gPrev[k] = g[k];
		}
		for (let k = 0; k < H; k++) {
			re[k] *= g[k];
			im[k] *= g[k];
			if (k > 0 && k < N / 2) {
				re[N - k] *= g[k];
				im[N - k] *= g[k];
			}
		}
		// IFFT = conj(FFT(conj(X))) / N
		for (let i = 0; i < N; i++) im[i] = -im[i];
		fft(re, im);
		const sc = 0.5 / N; // sqrt-Hann สองครั้ง + overlap 75% รวมได้ 2
		for (let i = 0; i < N; i++) acc[i] += re[i] * sc * win[i];
		for (let i = 0; i < HOP; i++) out[i] = acc[i];
		acc.copyWithin(0, HOP);
		acc.fill(0, N - HOP);
	}
}

function sampleRateHz() {
	return typeof sampleRate !== 'undefined' ? sampleRate : 48000;
}

if (typeof AudioWorkletProcessor !== 'undefined') {
	class DenoiseProcessor extends AudioWorkletProcessor {
		constructor() {
			super();
			this.d = new Denoiser(1);
			this.port.onmessage = (e) => this.d.setLevel(e.data);
		}
		process(inputs, outputs) {
			const i = inputs[0]?.[0];
			const o = outputs[0]?.[0];
			if (!o) return true;
			if (!i || i.length !== HOP) {
				if (i) o.set(i);
				return true;
			}
			this.d.process(i, o);
			return true;
		}
	}
	registerProcessor('atd5-denoise', DenoiseProcessor);
}
