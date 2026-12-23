# UniGig — Part-Time Job Finder

Student and local-employer gig marketplace using **Python Django + DRF** (backend API) with a future **React Native (Expo)** mobile app.

## Project Structure

```text
Unigig/
├── .env.example        # Environment variables template (PostgreSQL & Django)
├── .gitignore
├── agent.md            # Master project & architecture guide
├── README.md
├── docs/
│   └── modules.md      # Phase & module breakdown
├── web/                # Public landing, login & sign-up frontend
│   ├── index.html
│   ├── login.html
│   ├── signup.html
│   ├── css/
│   │   ├── style.css
│   │   └── auth.css
│   └── js/
│       ├── script.js
│       └── auth.js
├── backend/            # Django + DRF backend API
│   ├── manage.py
│   ├── requirements.txt
│   ├── config/
│   └── dashboard/
└── frontend/           # React + TypeScript Admin Console (Vite)
    ├── index.html
    ├── package.json
    └── src/
```

## Run Backend + Landing Page (Recommended)

```powershell
cd backend
.\venv\Scripts\activate
pip install -r requirements.txt
python manage.py migrate
python manage.py runserver
```

Then open:
- **Landing Page:** http://127.0.0.1:8000/
- **Login Page:** http://127.0.0.1:8000/login.html
- **Sign Up Page:** http://127.0.0.1:8000/signup.html
- **API Status:** http://127.0.0.1:8000/api/
- **Django Admin:** http://127.0.0.1:8000/django-admin/

## Switch from SQLite to PostgreSQL

Currently local development defaults to **SQLite** (`backend/db.sqlite3`). To connect PostgreSQL:

1. Install PostgreSQL and create a database (e.g. `unigig`).
2. Copy `.env.example` to `.env` and fill in `POSTGRES_DB`, `POSTGRES_USER`, `POSTGRES_PASSWORD`, `POSTGRES_HOST`, and `POSTGRES_PORT`.
3. Uncomment `psycopg[binary]` in `backend/requirements.txt` and run `pip install -r requirements.txt`.
4. Run `python manage.py migrate` and `python manage.py createsuperuser`.

## Run React Admin Console (Optional, requires Node.js)

```powershell
cd frontend
npm install
npm run dev
```
