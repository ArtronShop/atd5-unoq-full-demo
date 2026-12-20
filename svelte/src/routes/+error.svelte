<script lang="ts">
	import { page } from '$app/state';
</script>

<!-- ชั่วคราว: หน้าที่ยังไม่ได้ทำจะขึ้นแบบนี้ (รวมถึงกรณีเข้าเส้นทางที่ไม่มี) -->
<div class="soon panel">
	<h2>ยังไม่ได้ทำหน้านี้</h2>
	<p>{page.url.pathname}</p>
	<a class="btn btn-primary" href="/">กลับหน้าแรก</a>
</div>

<style>
	.soon {
		display: flex;
		flex: 1;
		flex-direction: column;
		align-items: center;
		justify-content: center;
		gap: 20px;
	}
	h2 {
		margin: 0;
		font-size: 40px;
	}
	p {
		margin: 0;
		color: var(--muted);
		font-size: 24px;
	}
	a {
		text-decoration: none;
	}
</style>
