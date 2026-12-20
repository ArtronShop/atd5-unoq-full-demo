<script lang="ts" generics="T extends string | number">
	import { ChevronDown, Check } from '@lucide/svelte';

	type Opt = { v: T; name: string };
	let {
		value = $bindable(),
		options,
		label,
		disabled = false
	}: { value: T; options: Opt[]; label: string; disabled?: boolean } = $props();

	let open = $state(false);
	const current = $derived(options.find((o) => o.v === value)?.name ?? '');

	function pick(o: Opt) {
		value = o.v;
		open = false;
	}
</script>

<!-- Dropdown แบบกำหนดเอง (ไม่ใช้ <select> ของระบบ) ให้ธีมตรงกับหน้าเว็บ แตะนอกรายการเพื่อปิด -->
<div class="sel">
	<button class="btn trigger" aria-label={label} aria-haspopup="listbox" aria-expanded={open} {disabled} onclick={() => (open = !open)}>
		<span class="cur">{current}</span>
		<ChevronDown class={['chev', { up: open }]} size={32} />
	</button>
	{#if open}
		<button class="backdrop" aria-label="ปิดรายการ" onclick={() => (open = false)}></button>
		<ul class="menu panel" role="listbox">
			{#each options as o (o.v)}
				<li role="option" aria-selected={o.v === value}>
					<button class="opt" class:on={o.v === value} onclick={() => pick(o)}>
						<span>{o.name}</span>
						{#if o.v === value}<Check size={30} />{/if}
					</button>
				</li>
			{/each}
		</ul>
	{/if}
</div>

<style>
	.sel {
		position: relative;
	}
	.trigger {
		width: 100%;
		justify-content: space-between;
		text-align: left;
	}
	.cur {
		overflow: hidden;
		text-overflow: ellipsis;
	}
	:global(.chev) {
		flex: none;
		transition: transform 0.2s ease;
	}
	:global(.chev.up) {
		transform: rotate(180deg);
	}
	.backdrop {
		position: fixed;
		inset: 0;
		z-index: 20;
		border: 0;
		background: transparent;
	}
	.menu {
		position: absolute;
		z-index: 21;
		top: calc(100% + 8px);
		right: 0;
		left: 0;
		margin: 0;
		padding: 8px;
		list-style: none;
		background: #17133a;
		box-shadow: 0 16px 40px rgb(0 0 0 / 0.5);
	}
	.opt {
		display: flex;
		align-items: center;
		justify-content: space-between;
		gap: 12px;
		width: 100%;
		min-height: 80px;
		padding: 0 20px;
		border: 0;
		border-radius: 16px;
		background: transparent;
		color: var(--text);
		font-family: inherit;
		font-size: 24px;
		text-align: left;
	}
	.opt:active {
		background: rgb(255 255 255 / 0.14);
	}
	.opt.on {
		background: var(--grad);
		color: var(--ink);
		font-weight: 600;
	}
</style>
