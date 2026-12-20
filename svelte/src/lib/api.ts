/** เรียก API ของเซิร์ฟเวอร์บนบอร์ด (พาธสัมพันธ์ ใช้ที่เดียวกับที่เสิร์ฟเว็บ) */
export async function api<T = any>(path: string, body?: unknown): Promise<T> {
	const init: RequestInit =
		body === undefined
			? {}
			: { method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify(body) };
	try {
		const r = await fetch(path, init);
		return (await r.json()) as T;
	} catch {
		return { ok: false, error: 'ติดต่อเซิร์ฟเวอร์ไม่ได้' } as T;
	}
}
