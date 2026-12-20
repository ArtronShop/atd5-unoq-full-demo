<script lang="ts">
	import { pages } from '#lib/pages';
</script>

<div class="home">
	<header class="rise">
		<h1>ATD5 <span>UNO Q</span></h1>
		<p>เลือกสิ่งที่ต้องการทดสอบ</p>
	</header>

	<div class="grid">
		{#each pages as p, i (p.href)}
			<a
				href={p.href}
				class="tile rise"
				style="--i: {i + 1}; --tile-a: {p.a}; --tile-b: {p.b};"
			>
				<span class="shine" aria-hidden="true"></span>
				<span class="icon" style="--d: {-0.6 * i}s;"><p.icon size={46} strokeWidth={1.8} aria-hidden="true" /></span>
				<span class="label">
					<strong>{p.name}</strong>
					<small>{p.desc}</small>
				</span>
			</a>
		{/each}
	</div>
</div>

<style>
.home {
	display: flex;
	flex-direction: column;
	gap: 12px;
	height: 100%;
}

header {
	display: flex;
	align-items: baseline;
	justify-content: space-between;
	gap: 16px;
}

h1 {
	margin: 0;
	font-size: 48px;
	font-weight: 700;
	line-height: 1.25;
}

h1 span {
	background: linear-gradient(90deg, #f472b6, #a78bfa, #67e8f9, #a78bfa, #f472b6);
	background-size: 200% 100%;
	-webkit-background-clip: text;
	background-clip: text;
	color: transparent;
	animation: flow 7s linear infinite;
}

@keyframes flow {
	to {
		background-position: -200% 0;
	}
}

p {
	margin: 0;
	color: var(--muted);
	font-size: 24px;
}

.grid {
	display: grid;
	flex: 1;
	grid-template-columns: repeat(5, 1fr);
	grid-template-rows: repeat(2, 1fr);
	gap: 16px;
	min-height: 0;
}

.tile {
	position: relative;
	display: flex;
	flex-direction: column;
	justify-content: space-between;
	min-height: 0;
	padding: 18px;
	overflow: hidden;
	border-radius: 28px;
	background: linear-gradient(135deg, var(--tile-a), var(--tile-b));
	color: var(--ink);
	text-decoration: none;
	box-shadow: 0 14px 36px color-mix(in srgb, var(--tile-a) 28%, transparent);
	transition: scale 0.14s ease;
}

.tile:active {
	scale: 0.97;
}

.shine {
	position: absolute;
	inset: 0 auto 0 0;
	width: 45%;
	background: linear-gradient(100deg, transparent, rgb(255 255 255 / 0.32), transparent);
	transform: translateX(-120%) skewX(-14deg);
	animation: shine 6s ease-in-out infinite;
	animation-delay: calc(var(--i) * 0.7s);
}

@keyframes shine {
	35%,
	100% {
		transform: translateX(340%) skewX(-14deg);
	}
}

.icon {
	display: grid;
	place-items: center;
	width: 96px;
	height: 96px;
	border-radius: 26px;
	background: rgb(255 255 255 / 0.34);
	animation: bob 4s ease-in-out infinite alternate;
	animation-delay: var(--d);
}

@keyframes bob {
	to {
		transform: translateY(-7px);
	}
}

.label {
	position: relative;
	display: flex;
	flex-direction: column;
}

strong {
	font-size: 28px;
	font-weight: 700;
	line-height: 1.3;
}

small {
	font-size: 24px;
	font-weight: 500;
	opacity: 0.85;
}
</style>
