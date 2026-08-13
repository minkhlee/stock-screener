# Stock Screener Web (Nuxt 3)

Frontend web gọi chung FastAPI backend. **Không ảnh hưởng** module Flutter mobile.

## Stack

- Nuxt 3 + Vue 3 + TypeScript
- Tailwind CSS + Be Vietnam Pro
- Chart.js (radar, bar, line)

## Chạy local

```bash
# Backend phải chạy trước (port 8000)
cd web
cp .env.example .env
npm install
npm run dev
```

Mở http://localhost:3000

Đổi API URL:

```bash
# .env
NUXT_PUBLIC_API_BASE=http://localhost:8000
```

## Docker

```bash
# Từ thư mục gốc
docker compose up --build web
```

Web: http://localhost:3000

## Trang

| Route | Mô tả |
|-------|--------|
| `/` | Top cổ phiếu (điểm tổng hợp) |
| `/strategies` | Chọn chiến lược |
| `/screener/:strategy` | value / growth / dividend / quality |
| `/filter` | Bộ lọc tùy chỉnh |
| `/compare` | So sánh 2–5 mã |
| `/stocks/:symbol` | Chi tiết + chart + giá KN |
