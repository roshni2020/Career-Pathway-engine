# EvidPath frontend

React frontend for EvidPath career learning roadmaps.

## Local development

```bash
npm install
npm start
```

The development frontend uses `http://localhost:8000` unless
`REACT_APP_API_BASE` is set.

## Tests and production build

```bash
npm test -- --watchAll=false
npm run build
```

## Deploy to Vercel

1. Import the repository and set **Root Directory** to `frontend`.
2. Use build command `npm run build` and output directory `build`.
3. Add these Vercel environment variables for Production and Preview:
   - `REACT_APP_API_BASE=https://your-fastapi-backend.example.com`
   - `REACT_APP_GOOGLE_CLIENT_ID=your-client-id.apps.googleusercontent.com`
4. Add `https://evidpath.com` and the Vercel preview/production origins to the
   FastAPI CORS list and Google OAuth authorized JavaScript origins.
5. Attach `evidpath.com` in Vercel only after the generated Vercel URL works.

Vercel hosts this frontend only. The FastAPI backend, PostgreSQL database, and
model files require a separate persistent backend host.
