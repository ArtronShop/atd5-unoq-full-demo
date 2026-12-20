import { Pencil, Camera, Radio, Mic, Usb, Wifi, ToggleRight, ChartLine, ScanSearch, Info } from '@lucide/svelte';

/** หน้าทดสอบทั้งหมด ใช้ทั้งไทล์หน้าแรกและแถบเมนูซ้าย (ลำดับ = ลำดับในไทล์) */
export const pages = [
	{ href: '/draw', name: 'ทดสอบทัชจอ', short: 'วาด', desc: 'วาดรูป เปลี่ยนสี', icon: Pencil, a: '#f472b6', b: '#fde047' },
	{ href: '/camera', name: 'ทดสอบกล้อง', short: 'กล้อง', desc: 'ภาพสดและวัตถุที่เห็น', icon: Camera, a: '#22d3ee', b: '#60a5fa' },
	{ href: '/radio', name: 'วิทยุออนไลน์', short: 'วิทยุ', desc: 'ฟังวิทยุไทย', icon: Radio, a: '#e879f9', b: '#a78bfa' },
	{ href: '/recorder', name: 'บันทึกเสียง', short: 'เสียง', desc: 'อัด พัก ฟังเสียง', icon: Mic, a: '#fb7185', b: '#fdba74' },
	{ href: '/usb', name: 'อุปกรณ์ USB', short: 'USB', desc: 'ดูอุปกรณ์ที่เสียบอยู่', icon: Usb, a: '#34d399', b: '#bef264' },
	{ href: '/wireless', name: 'ไร้สาย', short: 'ไร้สาย', desc: 'WiFi และบลูทูธ', icon: Wifi, a: '#818cf8', b: '#67e8f9' },
	{ href: '/io', name: 'ทดสอบ IO', short: 'IO', desc: 'INPUT / OUTPUT', icon: ToggleRight, a: '#fbbf24', b: '#fb923c' },
	{ href: '/analog', name: 'Analog', short: 'อนาล็อก', desc: 'กราฟค่าแต่ละขา', icon: ChartLine, a: '#2dd4bf', b: '#38bdf8' },
	{ href: '/i2c', name: 'สแกน I2C', short: 'I2C', desc: 'หาอุปกรณ์ 3 ช่อง', icon: ScanSearch, a: '#c084fc', b: '#f472b6' },
	{ href: '/about', name: 'เกี่ยวกับ', short: 'ระบบ', desc: 'CPU RAM พื้นที่', icon: Info, a: '#94a3b8', b: '#cbd5e1' }
] as const;

/** สีของหน้าแรก */
export const homeColors = { a: '#a78bfa', b: '#67e8f9' };
