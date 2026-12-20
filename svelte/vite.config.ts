import { sveltekit } from '@sveltejs/kit/vite';
import adapter from '@sveltejs/adapter-static';
import tailwindcss from '@tailwindcss/vite';
import { defineConfig } from 'vite';

export default defineConfig({
	plugins: [
		tailwindcss(),
		sveltekit({
			// build เป็นไฟล์นิ่งบน PC แล้วส่งเฉพาะโฟลเดอร์ build ขึ้นบอร์ด
			adapter: adapter({ pages: 'build', assets: 'build', fallback: '200.html' })
		})
	],
	server: { host: '127.0.0.1', port: 5173 }
});
