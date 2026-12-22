#!/bin/bash
# รันบน PC (Git Bash): build เว็บ แล้วสร้างไฟล์ติดตั้งสำหรับลูกค้า dist/atd5-unoq-full-demo.tar.gz
# ลูกค้าแตกไฟล์บนบอร์ดแล้วรัน ./install.sh  (ดู INSTALL.md)
set -e
cd "$(dirname "$0")"
(cd svelte && { [ -d node_modules ] || npm ci; } && npm run build)

STAGE="dist/atd5-unoq-full-demo"
rm -rf dist && mkdir -p "$STAGE"
cp -r svelte/build "$STAGE/web"
cp -r server models mcu board-setup "$STAGE/"
cp run.sh stop.sh install.sh INSTALL.md "$STAGE/"
find "$STAGE" -name __pycache__ -type d -prune -exec rm -rf {} +
echo "$(git rev-parse --short HEAD 2>/dev/null || echo dev) $(date +%Y-%m-%d)" > "$STAGE/VERSION"
# กันไฟล์ที่ถูกแก้บน Windows กลายเป็น CRLF (สคริปต์ .sh/.desktop ที่มี CR จะรันบนบอร์ดไม่ได้)
find "$STAGE" \( -name "*.sh" -o -name "*.desktop" -o -name "*.py" \) -exec sed -i "s/\r$//" {} +
chmod +x "$STAGE"/*.sh
tar -C dist -czf dist/atd5-unoq-full-demo.tar.gz atd5-unoq-full-demo
ls -l dist/atd5-unoq-full-demo.tar.gz
