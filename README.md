# Dressroom

Virtual dressroom service on Google Gemini API.

## Overview

| Person | Product | Result |
| --- | --- | --- |
| ![That's me :3](/docs/assets/person.jpg) | ![Product](/docs/assets/jacket.png) | ![Result](/docs/assets/result.png) |


Online fashion E-commerce could not have tried-on their products. Customer wants to know this cloth fits to them.
Here, the Dressroom, virtual try-on solution for online fashion E-commerce.

With this, E-commerce can offer their customers of trying-on their product by uploading customer's photo!

Product that used here: [MUSINSA | EXCONTAINER Classic Button Suede Blazer (DARK BROWN)](https://global.musinsa.com/ca/goods/5361513)

## Structure

```
dressroom/
├── backend/
├── frontend/
├── firebase.json
├── Dockerfile
├── README.md
├── LICENSE
└── requirements.txt
```

## Features

- Register, Login (Auth by JWT)
- Register shop, management
- Virtual dressroom service by uploading user's picture
- PC/Mobile UI support
- Firebase Hosting
- Backend in Google Cloud Platform(GCP) with Django

---

# Try out your Dressroom!

## Local development

### PostgreSQL and Django with Docker Compose

From the repository root, start Docker Desktop and run

```bash
cp -n backend/.env.example backend/.env
docker compose up -d --build
docker compose logs -f api
```

Stop any previous Django server on port 8000 first. Compose starts PostgreSQL 17
on 127.0.0.1:5432, waits for readiness, migrates the database, and runs Django
on http://127.0.0.1:8000. Start React separately below. Rebuild after backend edits.
The local credentials and debug settings are for development only.

Compose overrides DATABASE_URL with the internal db hostname. Existing SQLite
data stays separate. Register a new account for a fresh database.
Run `docker compose exec api python manage.py test users` to test.
Use `docker compose down` to stop both services and retain the named database volume.
Adding `-v` deletes the volume and its data.

### Alternative: Django on the host

Use Python 3.12. For PostgreSQL, run `docker compose up -d --wait db`
and use the 127.0.0.1 DATABASE_URL from backend/.env.example in backend/.env.
For SQLite, set DATABASE_URL=sqlite:///db.sqlite3 and run from the repository root.

```bash
cp -n backend/.env.example backend/.env
python3 -m venv .venv
.venv/bin/python -m pip install -r requirements.txt
.venv/bin/python backend/manage.py migrate
.venv/bin/python backend/manage.py runserver 127.0.0.1:8000
```

The example enables registration and disables AI. With AI_ENABLED=False,
generation returns HTTP 503 before consuming quota.

### React

```bash
cp -n frontend/.env.example frontend/.env
cd frontend
npm ci
npm run dev -- --host 127.0.0.1 --port 5173 --strictPort
```

Open http://127.0.0.1:5173/register to create a test account.
Set VITE_API_BASE_URL and VITE_DEMO_MODE for production before building.

### 3. Firebase Hosting

```bash
# Firebase CLI
npm install -g firebase-tools

# Login and deploy
firebase login
firebase init
firebase deploy
```

## API

- Register: `/api/register/`
- Log in: `/api/login/`
- Create a shop: `/api/shops/`
- Get dressed: `/api/generate/`

Check out the details on docs/API.md
