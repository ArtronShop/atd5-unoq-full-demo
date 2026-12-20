<script lang="ts">
	import { LoaderCircle, ScanSearch } from '@lucide/svelte';
	import { api } from '#lib/api';
	import Select from '#lib/Select.svelte';

	const channels = [
		{ v: 0, name: 'ช่อง 0 · Wire (D20/D21)' },
		{ v: 1, name: 'ช่อง 1 · Wire1 (Qwiic)' },
		{ v: 2, name: 'ช่อง 2 · Wire2 (A4/A5)' }
	];

	// ที่อยู่ที่พบบ่อย ใช้เป็นคำใบ้เท่านั้น (อุปกรณ์หลายชนิดใช้ที่อยู่ซ้ำกัน)
	const hints: Record<number, string> = {
		0x20: 'PCF8574 / MCP23017', 0x23: 'BH1750', 0x29: 'VL53L0X / TCS34725', 0x38: 'AHT10 / FT6x36',
		0x3c: 'จอ OLED SSD1306', 0x3d: 'จอ OLED SSD1306', 0x40: 'INA219 / HTU21 / PCA9685', 0x44: 'SHT3x',
		0x48: 'ADS1115 / PCF8591', 0x50: 'EEPROM AT24Cxx', 0x57: 'EEPROM AT24Cxx', 0x5d: 'ทัช GT911',
		0x68: 'MPU6050 / DS3231', 0x69: 'MPU6050', 0x6a: 'LSM6DS', 0x76: 'BME280 / BMP280', 0x77: 'BME280 / BMP280'
	};

	let channel = $state(0);
	let busy = $state(false);
	let found = $state<number[] | null>(null);
	let err = $state('');
	let scanned = $state(0);

	async function scan() {
		busy = true;
		err = '';
		found = null;
		const ch = channel;
		const r = await api<{ ok: boolean; found: number[]; error?: string }>('/api/mcu/i2c/scan', { channel: ch });
		busy = false;
		if (r.ok) {
			found = r.found;
			scanned = ch;
		} else err = r.error ?? 'สแกนไม่สำเร็จ';
	}
</script>

<div class="page">
	<div class="side">
		<div class="lbl">เลือกช่อง I2C</div>
		<Select bind:value={channel} options={channels} label="เลือกช่อง I2C" disabled={busy} />
		<button class="btn btn-primary scan" disabled={busy} onclick={scan}>
			{#if busy}<LoaderCircle class="spin" size={34} />กำลังสแกน{:else}<ScanSearch size={34} />เริ่มสแกน{/if}
		</button>
		{#if err}<div class="err">{err}</div>{/if}
		<p class="note">สแกนที่อยู่ 0x01–0x7E ของช่องที่เลือก<br />A4/A5 ใช้ร่วมกับ Analog</p>
	</div>

	<div class="result panel scroll">
		{#if found === null}
			<p class="empty">{busy ? 'กำลังสแกนที่อยู่ 0x01–0x7E...' : 'เลือกช่องแล้วกดเริ่มสแกน'}</p>
		{:else if found.length === 0}
			<p class="empty">ไม่พบอุปกรณ์บนช่อง {scanned}</p>
		{:else}
			<div class="sum">พบ {found.length} อุปกรณ์บนช่อง {scanned}</div>
			<div class="list">
				{#each found as a (a)}
					<div class="dev rise">
						<b>0x{a.toString(16).toUpperCase().padStart(2, '0')}</b>
						<span>{hints[a] ?? 'ไม่ทราบชนิด'}</span>
					</div>
				{/each}
			</div>
		{/if}
	</div>
</div>

<style>
	.page {
		display: grid;
		grid-template-columns: 440px 1fr;
		gap: 12px;
		height: 100%;
		min-height: 0;
	}
	.side {
		display: flex;
		flex-direction: column;
		gap: 12px;
	}
	.lbl {
		color: var(--muted);
		font-size: 24px;
	}
	.scan {
		min-height: 100px;
		font-size: 28px;
	}
	.note {
		margin: auto 0 0;
		color: var(--muted);
		font-size: 22px;
	}
	.err {
		color: #fda4af;
		font-size: 24px;
	}
	.result {
		min-width: 0;
		padding: 16px 20px;
	}
	.empty {
		margin: 120px 0;
		color: var(--muted);
		font-size: 28px;
		text-align: center;
	}
	.sum {
		margin-bottom: 12px;
		font-size: 28px;
	}
	.list {
		display: grid;
		grid-template-columns: repeat(2, 1fr);
		gap: 10px;
	}
	.dev {
		display: flex;
		flex-direction: column;
		min-height: 96px;
		justify-content: center;
		padding: 8px 20px;
		border-radius: 20px;
		background: var(--grad);
		color: var(--ink);
	}
	.dev b {
		font-size: 36px;
		line-height: 1.1;
	}
	.dev span {
		font-size: 24px;
	}
</style>
