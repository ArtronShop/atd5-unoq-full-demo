/**
 * สถานีวิทยุไทย (ที่มา: ฐานข้อมูลสาธารณะ radio-browser.info)
 * ทดสอบวันที่ 20 ธ.ค. 2026: ดึงสตรีมจาก PC ได้เสียงต่อเนื่องทุกสถานี (ยังไม่ได้ทดสอบเล่นบนบอร์ด)
 * Chromium เล่น HLS (.m3u8) ตรงๆ ไม่ได้ จึงเลือกเฉพาะ MP3/AAC
 * เพิ่มสถานีได้ที่นี่ แล้ว build ใหม่  สถานีออนไลน์เปลี่ยน URL ได้โดยไม่แจ้ง
 */
export type Station = { name: string; note: string; url: string };

export const stations: Station[] = [
	{ name: 'Cool Fahrenheit', note: 'เพลงสากล · MP3 128', url: 'https://coolism-web3rd.cdn.byteark.com/stream/1/' },
	{ name: 'Great 93 FM', note: 'AAC+ 128', url: 'https://radio.vpsthai.net/proxy/chydhnxz/stream/1/' },
	{ name: 'Smooth 105.5', note: 'MCOT · MP3 185', url: 'http://rstream.mcot.net:8000/fm1055' },
	{ name: '106 Family News Radio', note: 'ข่าว · MP3 320', url: 'https://radio11.plathong.net/7138/;stream.mp3' },
	{ name: '93.5 Top Radio FM', note: 'MP3 96', url: 'https://a10.asurahosting.com:8250/radio.mp3' },
	{ name: 'BKK.FM', note: 'กรุงเทพ · AAC 64', url: 'https://rsas.bkk.fm/radio' },
	{ name: 'Chili Radio Classics', note: 'MP3 256', url: 'https://stream.chiliradio.app/chiliclassics' },
	{ name: 'Radio Red Phuket', note: 'ภูเก็ต · MP3 256', url: 'https://stream.chiliradio.app/radiored' }
];
