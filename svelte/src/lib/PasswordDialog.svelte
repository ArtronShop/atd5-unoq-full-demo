<script lang="ts">
	import { Delete, ArrowBigUp, Eye, EyeOff, LoaderCircle } from '@lucide/svelte';

	let {
		ssid,
		error = '',
		busy = false,
		onsubmit,
		oncancel
	}: {
		ssid: string;
		error?: string;
		busy?: boolean;
		onsubmit: (password: string) => void;
		oncancel: () => void;
	} = $props();

	let value = $state('');
	let shift = $state(false);
	let symbols = $state(false);
	let show = $state(false);

	const letters = ['1234567890', 'qwertyuiop', 'asdfghjkl', 'zxcvbnm'];
	const syms = ['1234567890', '!@#$%^&*()', '-_=+[]{};:', `'",.<>/?\\|~\``];

	const rows = $derived(
		(symbols ? syms : letters).map((r) => [...(shift && !symbols ? r.toUpperCase() : r)])
	);

	function press(k: string) {
		value += k;
		shift = false; // Shift ใช้ครั้งเดียว
	}
</script>

<div class="overlay">
	<div class="dialog panel">
		<div class="top">
			<div class="title">เชื่อมต่อ <b>{ssid}</b></div>
			<div class="field" class:bad={error}>
				<span class="text">{show ? value : '•'.repeat(value.length)}<i class="caret"></i></span>
				<button class="eye" aria-label={show ? 'ซ่อนรหัส' : 'แสดงรหัส'} onclick={() => (show = !show)}>
					{#if show}<EyeOff size={36} />{:else}<Eye size={36} />{/if}
				</button>
			</div>
			<div class="err">{error}</div>
		</div>

		<div class="kb">
			{#each rows as row, i (i)}
				<div class="krow">
					{#if i === 3 && !symbols}
						<button class="key wide" class:on={shift} aria-label="ตัวพิมพ์ใหญ่" onclick={() => (shift = !shift)}>
							<ArrowBigUp size={36} />
						</button>
					{/if}
					{#each row as k (k)}
						<button class="key" onclick={() => press(k)}>{k}</button>
					{/each}
					{#if i === 3}
						<button class="key wide" aria-label="ลบ" onclick={() => (value = value.slice(0, -1))}>
							<Delete size={36} />
						</button>
					{/if}
				</div>
			{/each}
			<div class="krow">
				<button class="key act" onclick={() => (symbols = !symbols)}>{symbols ? 'abc' : '123 #+='}</button>
				<button class="key space" aria-label="วรรค" onclick={() => press(' ')}></button>
				<button class="key act" onclick={oncancel}>ยกเลิก</button>
				<button class="key act go" disabled={busy || value.length === 0} onclick={() => onsubmit(value)}>
					{#if busy}<LoaderCircle class="spin" size={32} />{:else}เชื่อมต่อ{/if}
				</button>
			</div>
		</div>
	</div>
</div>

<style>
	.overlay {
		position: fixed;
		inset: 0;
		z-index: 10;
		display: grid;
		place-items: center;
		background: rgb(5 4 20 / 0.82);
	}
	.dialog {
		display: flex;
		flex-direction: column;
		gap: 8px;
		width: 1180px;
		padding: 14px 20px;
		background: #17133a;
	}
	.title {
		font-size: 26px;
		color: var(--muted);
	}
	.title b {
		color: var(--text);
	}
	.field {
		display: flex;
		align-items: center;
		height: 84px;
		margin-top: 4px;
		padding: 0 8px 0 20px;
		border: 2px solid var(--line);
		border-radius: 20px;
		background: rgb(0 0 0 / 0.3);
		font-size: 36px;
		letter-spacing: 2px;
	}
	.field.bad {
		border-color: #fb7185;
	}
	.text {
		flex: 1;
		overflow: hidden;
		white-space: nowrap;
	}
	.caret {
		display: inline-block;
		width: 3px;
		height: 36px;
		margin-left: 2px;
		vertical-align: middle;
		background: var(--b);
		animation: blink 1s steps(1) infinite;
	}
	@keyframes blink {
		50% {
			opacity: 0;
		}
	}
	.eye {
		display: grid;
		place-items: center;
		width: 72px;
		height: 72px;
		border: 0;
		background: transparent;
		color: var(--text);
	}
	.err {
		min-height: 30px;
		color: #fda4af;
		font-size: 24px;
	}
	.kb {
		display: flex;
		flex-direction: column;
		gap: 6px;
	}
	.krow {
		display: flex;
		gap: 6px;
	}
	.key {
		display: grid;
		flex: 1;
		place-items: center;
		height: 84px;
		border: 1px solid var(--line);
		border-radius: 16px;
		background: rgb(255 255 255 / 0.1);
		color: var(--text);
		font-family: inherit;
		font-size: 32px;
		touch-action: manipulation;
	}
	.key:active {
		background: rgb(255 255 255 / 0.28);
	}
	.key.wide {
		flex: 1.5;
	}
	.key.on {
		background: var(--grad);
		color: var(--ink);
	}
	.key.act {
		flex: 2;
		font-size: 26px;
		font-weight: 500;
	}
	.key.space {
		flex: 5;
	}
	.key.go {
		border: 0;
		background: var(--grad);
		color: var(--ink);
		font-weight: 700;
	}
	.key.go:disabled {
		opacity: 0.45;
	}
</style>
