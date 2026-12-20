<script lang="ts">
	let { checked, label, onchange }: { checked: boolean; label: string; onchange: (v: boolean) => void } = $props();
</script>

<!-- สวิตช์เปิด/ปิด: พื้นที่แตะสูง 88px -->
<button class="sw" role="switch" aria-checked={checked} onclick={() => onchange(!checked)}>
	<span class="txt">{label}</span>
	<span class={['track', { on: checked }]}><i class="knob"></i></span>
</button>

<style>
	.sw {
		display: inline-flex;
		align-items: center;
		gap: 18px;
		min-height: 88px;
		padding: 0 8px 0 24px;
		border: 1px solid var(--line);
		border-radius: 24px;
		background: rgb(255 255 255 / 0.08);
		color: var(--text);
		font-family: inherit;
		font-size: 24px;
	}
	.track {
		position: relative;
		width: 96px;
		height: 56px;
		border-radius: 99px;
		background: rgb(255 255 255 / 0.2);
		transition: background 0.2s;
	}
	.track.on {
		background: var(--grad);
	}
	.knob {
		position: absolute;
		top: 6px;
		left: 6px;
		width: 44px;
		height: 44px;
		border-radius: 50%;
		background: #fff;
		box-shadow: 0 2px 8px rgb(0 0 0 / 0.4);
		transition: transform 0.2s;
	}
	.on .knob {
		transform: translateX(40px);
	}
</style>
