# Plant Doctor

A minimal full-stack app to diagnose plant issues.

- **frontend/** — React + Vite app, mobile-view only (camera capture, image
  compression, and diagnosis results screen)

- **backend/** — Python (FastAPI) API. POST `/analyze` accepts a plant image
  (multipart/form-data) and returns a structured JSON diagnosis (disease,
  fertilizers, organic remedy, prevention tip) powered by the Groq vision model.

## How to get a Groq API key

1. Go to [console.groq.com](https://console.groq.com) and sign up for a free account
2. Navigate to the "API Keys" section
3. Click "Create API Key" and copy the key
4. Add it to your `.env` file as `GROQ_API_KEY=your_key_here`

## How to set up .env

1. Copy the example env file:
   ```bash
   cp .env.example .env
   ```
2. Add your GROQ_API_KEY to the `.env` file:
   ```bash
   GROQ_API_KEY=your_groq_api_key_here
   ```
3. If running frontend via Docker, also configure VITE_API_URL:
   ```bash
   VITE_API_URL=http://backend:8000
   ```

## Run with Docker Compose

```bash
docker-compose up --build
```

- Frontend: http://localhost:3000
- Backend:  http://localhost:8000

## Run locally (without Docker)

### Backend
```bash
cd backend
pip install -r requirements.txt
uvicorn main:app --reload --port 8000
```

### Frontend
```bash
cd frontend
npm install
npm run dev