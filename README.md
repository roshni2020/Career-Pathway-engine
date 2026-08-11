# EvidPath

EvidPath is an AI-powered career planning platform that turns resume and project evidence into practical career guidance. It helps users identify skill gaps, compare career paths, generate personalized learning roadmaps, discover suitable roles, and track learning progress.

EvidPath will be available at https://evidpath.com.

## Features

- Email and password authentication
- Google sign-in support
- PDF resume skill extraction
- Project evidence analysis
- Career-role matching
- Role-specific skill-gap analysis
- Personalized career learning roadmaps
- Skill return-on-investment recommendations
- Career and role comparisons
- Course and certification recommendations
- Job-market insights and job listings
- Saved analyses and user profiles
- Learning checklists and progress tracking
- AI career assistant
- Light and dark themes
- Responsive interface for desktop and mobile

## How It Works

1. Create an account or sign in.
2. Upload a PDF resume or enter skills manually.
3. Select a target career role.
4. Review your current skill coverage and missing skills.
5. Generate a prioritized career learning roadmap.
6. Find learning resources for the recommended skills.
7. Track completed skills and monitor progress.

## Technology Stack

### Frontend

- React
- React Router
- Tailwind CSS
- Framer Motion
- React Flow
- Axios
- Lucide React

### Backend

- Python
- FastAPI
- SQLAlchemy
- PostgreSQL
- JWT authentication
- Sentence Transformers
- Anthropic API
- YouTube Data API

### Deployment

- Vercel for the React frontend
- A persistent Python host for the FastAPI backend
- PostgreSQL for production data
- `evidpath.com` as the production domain

## Project Structure

```
evidpath/
├── api/                 # FastAPI routes, models, authentication and database
├── core/                # Career analysis and custom-role engines
├── data/                # Career and skill datasets
├── frontend/            # React application
├── mapper/              # Resume-to-skill mapping
├── market/              # Job-market integrations
├── parser/              # Resume and project parsing
├── ragx/                # Retrieval and AI explanations
├── recommender/         # Course recommendations
├── roadmap/             # Career-roadmap generation
├── scripts/             # Data and migration utilities
├── tests/               # Backend tests
├── Dockerfile
├── docker-compose.yml
└── requirements.txt
```

## Local Development

### Prerequisites

Install:

- Python 3.11 or newer
- Node.js 18 or newer
- PostgreSQL, or use the local SQLite configuration
- Git

### Clone the Repository

```bash
git clone https://github.com/YOUR_USERNAME/evidpath.git
cd evidpath
```

### Backend Setup

Create a Python virtual environment:

```bash
python -m venv .venv
```

Activate it on Windows:

```powershell
.venv\Scripts\Activate.ps1
```

Activate it on macOS or Linux:

```bash
source .venv/bin/activate
```

Install dependencies:

```bash
pip install -r requirements.txt
```

Copy the environment template:

```bash
cp .env.example .env
```

On Windows PowerShell:

```powershell
Copy-Item .env.example .env
```

Start the backend:

```bash
uvicorn api.main:app --reload --host 127.0.0.1 --port 8000
```

The API will be available at:

- API: `http://localhost:8000`
- Documentation: `http://localhost:8000/docs`

### Frontend Setup

Open another terminal:

```bash
cd frontend
npm install
npm start
```

The frontend will be available at:

```
http://localhost:3000
```

## Environment Variables

Create a root `.env` file for the backend.

```env
DATABASE_URL=sqlite:///./career_helper.db
SECRET_KEY=replace-with-a-long-random-secret
LLM_PROVIDER=openai
OPENAI_API_KEY=
ANTHROPIC_API_KEY=
YOUTUBE_API_KEY=
GOOGLE_CLIENT_ID=
RESEND_API_KEY=
EMAIL_FROM="EvidPath <noreply@evidpath.com>"
OWNER_EMAIL=
FRONTEND_URL=https://evidpath.com
```

For the frontend, configure:

```env
REACT_APP_API_BASE=http://localhost:8000
REACT_APP_GOOGLE_CLIENT_ID=your-client-id.apps.googleusercontent.com
```

Never commit real `.env` files, API keys, database credentials, access tokens, or uploaded resumes.

## Running Tests

### Backend

```bash
python -m pytest -q
```

### Frontend

```bash
cd frontend
npm test -- --watchAll=false
```

### Production Build

```bash
cd frontend
npm run build
```

## Deploying the Frontend to Vercel

Import the GitHub repository into Vercel and use the default build settings for a React app.
