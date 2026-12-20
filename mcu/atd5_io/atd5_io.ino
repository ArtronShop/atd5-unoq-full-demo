// ATD5 UNO Q demo: สเก็ตช์ STM32U585 ให้ฝั่ง Linux สั่ง IO / อ่าน analog / สแกน I2C ผ่าน arduino-router
// ทุกเมธอดคืนค่าเป็น int หรือ String (ข้อความคั่นด้วย ',') เพื่อให้ฝั่ง Python แกะง่าย
#include <Arduino_RouterBridge.h>
#include <Wire.h>

// ขาดิจิทัล D0..D13 ตามที่พิมพ์บนบอร์ด
static const int NUM_D = 14;
// ขา analog A0..A5 (A4 และ A5 ใช้ขาเดียวกับ I2C ช่อง Wire2)
static const int NUM_A = 6;
static const int APINS[NUM_A] = {A0, A1, A2, A3, A4, A5};

// io_mode(pin, mode): mode 0 = INPUT, 1 = INPUT_PULLUP, 2 = OUTPUT, คืน 1 ถ้าสำเร็จ
int io_mode(int pin, int mode) {
    if (pin < 0 || pin >= NUM_D) return 0;
    pinMode(pin, mode == 2 ? OUTPUT : (mode == 1 ? INPUT_PULLUP : INPUT));
    return 1;
}

// io_write(pin, value): สั่งขา OUTPUT เป็น 0/1
int io_write(int pin, int value) {
    if (pin < 0 || pin >= NUM_D) return 0;
    digitalWrite(pin, value ? HIGH : LOW);
    return 1;
}

// io_read(): อ่านทุกขาดิจิทัลพร้อมกัน คืนสตริง '0'/'1' ยาว 14 ตัว (ตัวแรก = D0)
String io_read() {
    String s;
    for (int i = 0; i < NUM_D; i++) s += (digitalRead(i) == HIGH) ? '1' : '0';
    return s;
}

// an_read(): อ่าน A0..A5 ความละเอียด 12 บิต (0..4095) คืน "v0,v1,v2,v3,v4,v5"
String an_read() {
    String s;
    for (int i = 0; i < NUM_A; i++) {
        if (i) s += ',';
        s += String(analogRead(APINS[i]));
    }
    return s;
}

// i2c_scan(ch): ch 0 = Wire (D20/D21), 1 = Wire1 (Qwiic), 2 = Wire2 (A4/A5)
// คืนที่อยู่ที่ตอบ (เลขฐานสิบ คั่นด้วย ',') สตริงว่างคือไม่พบ และ "-1" คือช่องไม่ถูกต้อง
String i2c_scan(int ch) {
    TwoWire* w = nullptr;
    if (ch == 0) w = &Wire;
    else if (ch == 1) w = &Wire1;
    else if (ch == 2) w = &Wire2;
    else return "-1";

    w->begin();
    String s;
    for (int addr = 1; addr < 127; addr++) {
        w->beginTransmission(addr);
        if (w->endTransmission() == 0) {
            if (s.length()) s += ',';
            s += String(addr);
        }
    }
    w->end();
    return s;
}

void setup() {
    analogReadResolution(12);
    Bridge.begin();
    Bridge.provide("io_mode", io_mode);
    Bridge.provide("io_write", io_write);
    Bridge.provide("io_read", io_read);
    Bridge.provide("an_read", an_read);
    Bridge.provide("i2c_scan", i2c_scan);
}

void loop() {}
