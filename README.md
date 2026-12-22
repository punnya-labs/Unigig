# UniGig

UniGig is a student and local-employer gig marketplace. The repository contains the Module 5 admin shell scaffold.

- frontend: React and TypeScript dashboard, responsive navigation, overview cards, pending work, and audit trail presentation.
- backend: Django and Django REST Framework project with a protected overview endpoint.
- Existing public HTML pages remain at the repository root while the admin app is developed separately.

## Run locally

Frontend (Node.js):

    cd frontend
    npm install
    npm run dev

Backend (Python):

    cd backend
    python -m venv .venv
    .venv\Scripts\activate
    pip install -r requirements.txt
    python manage.py migrate
    python manage.py createsuperuser
    python manage.py runserver

Vite proxies /api and /django-admin to Django on 127.0.0.1:8000. Create a staff user with createsuperuser, then open the frontend and use its sign-in link. Both the session check and dashboard endpoint require an authenticated staff account. The dashboard labels its figures as preview values until the API returns live data.

The API currently returns zero counts and empty queues because marketplace models and audit records have not been implemented. Modules 6–8 will connect the overview to those data sources. Development settings use SQLite and a placeholder secret key; replace these through environment based settings before deployment.
