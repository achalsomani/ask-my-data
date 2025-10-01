# Ask My Data

AI-powered dashboard to explore datasets, filters, and charts.

## Getting started

- Requirements: Node 18+, npm, backend (Python 3.10+)

### Frontend
1. cd frontend
2. npm install
3. add to .env -  NEXT_PUBLIC_API_URL="http://localhost:8000"
4. npm run dev

### Backend
1. cd backend
2. python -m pip install -r requirements.txt
3. add OPENAI_API_KEY to .env
4. run - python app/main.py

## Project structure

- frontend: Next.js 14 (React 18, TypeScript), Tailwind, shadcn/ui
- backend: FastAPI service for uploads and queries
- data: Sample datasets and scripts
- scripts: Utilities (e.g., data generation)

## Features

- Data upload (parquet/csv, <10MB) handled by FastAPI backend
- Scrollable table view of loaded data (preview up to 1000 rows)
- Dashboard layout: Chart (top-left), Chat (top-right), Data (bottom)
- Theming via Tailwind + shadcn/ui
- Chat-to-SQL: prompt -> SQL with basic viz hint (bar/line) and filter chip

### Sample questions
- Total sales by region
- Average profit by product
- Sales trend over time
- Show top 10 products by profit
