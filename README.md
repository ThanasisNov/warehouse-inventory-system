# Warehouse Inventory System

Local transaction-based inventory management app for a company warehouse.

Stock is never stored as a final editable number. Warehouse and crew quantities are calculated from immutable transactions.

## Stack

- Backend: Python FastAPI
- Database: SQLite
- Frontend: React with Vite
- Reports: Excel `.xlsx` export with `openpyxl`
- UI languages: English and Greek, switchable from the app sidebar

## Setup

### Backend

```bash
cd backend
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
python -m app.seed
uvicorn main:app --reload
```

The API runs at `http://localhost:8000`.

If file watching is not available in your local environment, run without reload:

```bash
uvicorn main:app
```

### Frontend

In another terminal:

```bash
cd frontend
npm install
npm run dev
```

The web app runs at `http://localhost:5173`.

By default, the frontend calls `http://localhost:8000/api`. To point it to another backend, set:

```bash
VITE_API_BASE_URL=https://your-backend.example.com
```

## Verification

Run backend tests:

```bash
cd backend
python3 -m pytest
```

Run a frontend production build:

```bash
cd frontend
npm run build
```

## Exports

Excel exports are available from the Reports page after the backend is running:

- Warehouse stock
- Crew stock
- Transaction history

## Demo Deployment

### Backend on Render

1. Create a new Web Service in Render.
2. Connect the GitHub repository.
3. Set the Root Directory to `backend`.
4. Use this build command:

```bash
pip install -r requirements.txt
```

5. Use this start command:

```bash
uvicorn main:app --host 0.0.0.0 --port $PORT
```

6. Add this environment variable after the Vercel frontend is created:

```bash
FRONTEND_URL=https://your-vercel-app.vercel.app
```

The backend creates the SQLite database automatically on startup and safely creates demo data without duplicating the seeded records. The health check is available at:

```text
GET /health
```

### Frontend on Vercel

1. Import the GitHub repository in Vercel.
2. Set the Root Directory to `frontend`.
3. Add this environment variable:

```bash
VITE_API_BASE_URL=https://your-render-service.onrender.com
```

4. Deploy.

After deployment, open the Vercel URL and confirm the dashboard loads. The frontend will call the Render API at `/api`.

## Business Rules

- Transactions are immutable. Corrections are made with new adjustment transactions.
- Warehouse stock is calculated from warehouse-affecting transactions.
- Crew stock is calculated from crew-affecting transactions.
- Negative warehouse stock is blocked by backend validation.
- Negative crew stock is blocked by backend validation.
- Crews, items, and categories are marked inactive instead of hard deleted.
- Dates may be backdated.

## Main API Endpoints

- `GET/POST /api/categories`
- `PATCH /api/categories/{id}/inactive`
- `GET/POST /api/items`
- `PATCH /api/items/{id}/inactive`
- `GET/POST /api/crews`
- `PATCH /api/crews/{id}/inactive`
- `GET/POST /api/transactions`
- `GET /api/stock/warehouse`
- `GET /api/stock/crews`
- `GET /api/dashboard`
- `GET /api/reports/warehouse-stock.xlsx`
- `GET /api/reports/crew-stock.xlsx`
- `GET /api/reports/transactions.xlsx`
- `GET /health`

## Notes

The seed script is idempotent and can be rerun safely. To start fresh, stop the backend and delete `backend/warehouse.db`, then rerun `python -m app.seed`.
