# Stock Screener

Hệ thống **lọc – phân tích – chấm điểm cổ phiếu Việt Nam** dựa trên chỉ số tài chính cơ bản, gồm:

- **Backend** Python (FastAPI + PostgreSQL + Docker)
- **Web** Nuxt 3 (Vue) — http://localhost:3000
- **Mobile** Flutter (iOS/Android)

> Disclaimer: Giá khuyến nghị và xếp hạng chỉ mang tính tham khảo, **không phải** lời khuyên đầu tư.

## Kiến trúc nhanh

```
vnstock / FireAnt / Vietstock
            │
      Ingestion adapters
            │
       PostgreSQL ── Scoring engine
            │
        FastAPI REST
         /         \
   Nuxt 3 Web    Flutter Mobile
```

Chiến lược chấm điểm: **Value / Growth / Dividend / Quality** + điểm **Overall**.

Mobile và Web **độc lập** — cùng contract API, không chia sẻ UI code.

## Yêu cầu

- Docker Desktop (khuyến nghị)
- Python 3.11+ (nếu chạy backend ngoài Docker)
- Node.js 20+ (cho web Nuxt)
- Flutter 3.22+ (cho mobile app)
- (Tuỳ chọn) `FIREANT_TOKEN` nếu muốn dùng FireAnt

## Chạy backend bằng Docker

```bash
# Từ thư mục gốc dự án
cp backend/.env.example backend/.env
# (tuỳ chọn) thêm FIREANT_TOKEN vào .env hoặc môi trường

docker compose up --build
```

Services:

| Service    | URL / port        | Mô tả                          |
|------------|-------------------|--------------------------------|
| web        | http://localhost:3000 | Nuxt 3 frontend            |
| backend    | http://localhost:8000 | FastAPI + Swagger `/docs`  |
| postgres   | localhost:5432    | user/pass/db: `screener`       |
| ingestion  | (worker)          | Scheduler + bootstrap mẫu      |

### Seed dữ liệu

**Cách 1 – Demo (không cần API ngoài, nhanh):**

```bash
docker compose exec backend python -m ingestion.seed_demo
```

**Cách 2 – Ingestion thật (vnstock + nguồn khác):**

```bash
# Seed 20 mã đầu (background)
curl -X POST http://localhost:8000/admin/seed -H "Content-Type: application/json" -d "{\"limit\": 20}"

# Hoặc một mã cụ thể
curl -X POST http://localhost:8000/admin/ingest/FPT
```

### API chính

- `GET /health`
- `GET /stocks` – danh sách + lọc
- `GET /screener/{strategy}` – `value|growth|dividend|quality|overall`
- `GET /stocks/{symbol}` – chi tiết + điểm + giá khuyến nghị
- `GET /stocks/{symbol}/financials`
- `GET /stocks/{symbol}/prices`
- `POST /compare` – body `{"symbols":["FPT","VNM"]}`
- `POST /admin/seed`, `POST /admin/ingest/{symbol}`, `POST /admin/score`

## Chạy backend local (không Docker)

```bash
cd backend
python -m venv .venv
# Windows:
.venv\Scripts\activate
pip install -r requirements.txt

# Cần PostgreSQL đang chạy (hoặc sửa DATABASE_URL)
# Sau đó:
uvicorn app.main:app --reload --port 8000

# Demo seed
python -m ingestion.seed_demo
```

## Web app (Nuxt 3)

```bash
cd web
cp .env.example .env   # NUXT_PUBLIC_API_BASE=http://localhost:8000
npm install
npm run dev
```

Mở http://localhost:3000 — parity với mobile: Top, Chiến lược, Bộ lọc, So sánh, Chi tiết.

Chi tiết thêm: [web/README.md](web/README.md)

## Mobile app (Flutter)

Flutter SDK chưa bắt buộc có sẵn khi generate project. Khởi tạo platform folders:

```bash
cd mobile
flutter create . --project-name stock_screener
flutter pub get
```

Chạy:

```bash
# Android emulator (API mặc định http://10.0.2.2:8000)
flutter run

# iOS simulator / desktop trỏ localhost
flutter run --dart-define=API_BASE_URL=http://127.0.0.1:8000

# Máy thật: thay bằng IP LAN của máy chạy backend
flutter run --dart-define=API_BASE_URL=http://192.168.1.10:8000
```

Màn hình chính:

1. **Top** – danh sách theo điểm tổng hợp  
2. **Chiến lược** – Value / Growth / Dividend / Quality  
3. **Bộ lọc** – P/E, ROE, cổ tức, sàn…  
4. **So sánh** – 2–5 mã cạnh nhau  
5. **Chi tiết** – radar điểm, BCTC, giá, vùng giá khuyến nghị  

## Nguồn dữ liệu

| Nguồn     | Vai trò                         | Ghi chú                                      |
|-----------|----------------------------------|----------------------------------------------|
| vnstock   | Chính (BCTC, chỉ số, giá)       | Miễn phí, có rate limit                      |
| FireAnt  | Bổ sung (cần token)             | `FIREANT_TOKEN` – tắt nếu không có           |
| Vietstock | Best-effort scrape              | Có thể hỏng khi đổi HTML; không bắt buộc     |

Ưu tiên hợp nhất: **vnstock > fireant > vietstock**.

## Tests

```bash
cd backend
pip install -r requirements.txt
pytest -q
```

## Cấu trúc thư mục

```
backend/
  app/           # FastAPI routers, schemas, services
  ingestion/     # adapters + jobs + worker + seed_demo
  scoring/       # metrics, strategies, valuation, engine
  db/            # SQLAlchemy models + Alembic
  tests/
web/             # Nuxt 3 frontend
mobile/
  lib/           # Flutter app
docker-compose.yml
```

## Lưu ý

- Ingestion toàn thị trường có thể mất lâu do rate limit.
- Worker tự seed vài mã mẫu nếu DB trống khi khởi động.
- Luôn kiểm tra disclaimer trước khi dùng kết quả để ra quyết định.
