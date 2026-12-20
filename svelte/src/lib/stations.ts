/**
 * สถานีวิทยุ  ยังว่างอยู่: URL เดิมหายไปพร้อมบอร์ดเก่า และยังไม่ได้ทดสอบ URL ใหม่
 * เพิ่มได้ที่นี่ แล้ว build ใหม่  ตัวอย่าง:
 *   { name: 'ชื่อสถานี', note: 'FM 00.0', url: 'https://.../stream' }
 * ต้องเป็นสตรีมเสียงที่ Chromium เล่นได้ตรงๆ (mp3 / aac) และเป็น https หรือ http ที่เปิดได้จากบอร์ด
 */
export type Station = { name: string; note: string; url: string };

export const stations: Station[] = [];
