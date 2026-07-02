# Getting YUVA AI Live — Railway + Vercel

Follow these steps and you'll have a real URL you can share in about 10 minutes.

---

## What you need first

- Your project on **GitHub** (push the repo if you haven't already)
- A **Railway** account at https://railway.com (free, sign in with GitHub)
- A **Vercel** account at https://vercel.com (free, sign in with GitHub)

---

## Step 1 — Push to GitHub

```bash
cd yuva-ai-v3
git init
git add .
git commit -m "Initial commit"
git remote add origin https://github.com/AKARSH24012006/yuva-ai-v3.git
git push -u origin main
```

---

## Step 2 — Deploy the backend on Railway

### 2a. Create a new project

1. Go to https://railway.com → **New Project**
2. Choose **Deploy from GitHub repo**
3. Select your `yuva-ai-v3` repo
4. Railway detects `railway.toml` in the root automatically

### 2b. Add PostgreSQL

1. In your Railway project, click **+ New** → **Database** → **Add PostgreSQL**
2. Railway creates a Postgres instance and connects it to your project
3. Click on the Postgres service → **Connect** tab
4. Copy the values for:
   - `PGHOST`
   - `PGPORT`
   - `PGDATABASE`
   - `PGUSER`
   - `PGPASSWORD`

### 2c. Add Redis

1. Click **+ New** → **Database** → **Add Redis**
2. Click on the Redis service → **Connect** tab
3. Copy the values for:
   - `REDISHOST`
   - `REDISPORT`

### 2d. Set environment variables

Click your **API service** → **Variables** tab → add these:

| Variable | Value |
|---|---|
| `POSTGRES_HOST` | (PGHOST from step 2b) |
| `POSTGRES_PORT` | (PGPORT from step 2b) |
| `POSTGRES_DB` | (PGDATABASE from step 2b) |
| `POSTGRES_USER` | (PGUSER from step 2b) |
| `POSTGRES_PASSWORD` | (PGPASSWORD from step 2b) |
| `REDIS_HOST` | (REDISHOST from step 2c) |
| `REDIS_PORT` | (REDISPORT from step 2c) |
| `SECRET_KEY` | (run `openssl rand -hex 32` locally to generate one) |
| `DEFAULT_LLM_PROVIDER` | `openai` |
| `OPENAI_API_KEY` | (your OpenAI API key) |
| `APP_ENV` | `production` |
| `DEBUG` | `false` |
| `CORS_ORIGINS_STR` | (leave blank for now — fill in after Step 3 gives you the Vercel URL) |

### 2e. Deploy

Railway deploys automatically when you save the variables. Watch the **Deploy Logs** tab — you'll see:

```
Running database migrations...
Seeding RAG knowledge base...
Starting API...
Application startup complete.
```

Once it says "Your service is live", click **Settings** → **Networking** → **Generate Domain**. You'll get a URL like `https://yuva-ai-production.up.railway.app`.

**Test it:** open `https://your-railway-url.up.railway.app/api/docs` — you should see the Swagger UI.

---

## Step 3 — Deploy the frontend on Vercel

### 3a. Import your repo

1. Go to https://vercel.com → **Add New Project**
2. Import your `yuva-ai-v3` repo from GitHub
3. Vercel will detect it as a Vite project

### 3b. Configure the build

In the Vercel project settings:

| Field | Value |
|---|---|
| **Framework Preset** | Vite |
| **Root Directory** | `frontend` |
| **Build Command** | `npm run build` |
| **Output Directory** | `dist` |

### 3c. Set the backend URL

Add this environment variable in Vercel:

| Variable | Value |
|---|---|
| `VITE_API_BASE_URL` | `https://your-railway-url.up.railway.app/api/v1` |

Replace `your-railway-url` with the actual domain from Step 2e.

### 3d. Deploy

Click **Deploy**. Vercel gives you a URL like `https://yuva-ai-dennis.vercel.app` in about 60 seconds.

---

## Step 4 — Connect frontend URL back to backend

1. Go back to **Railway** → your API service → **Variables**
2. Set `CORS_ORIGINS_STR` = `https://yuva-ai-dennis.vercel.app` (your actual Vercel URL)
3. Railway redeploys automatically

---

## Step 5 — Train the ML model (one-time)

In Railway → your API service → **Shell** tab:

```bash
python -m app.ml.career_classifier.train
```

This runs once and registers the model in the database. After this, the Career Agent uses real ML predictions instead of keyword heuristics.

---

## Done

You now have:
- **Frontend**: `https://yuva-ai-dennis.vercel.app` — React dashboard, agent chat
- **Backend API**: `https://your-url.up.railway.app/api/docs` — Swagger UI, all endpoints
- **Health check**: `https://your-url.up.railway.app/api/v1/health/ready`

Share the Vercel URL with anyone — they can register, log in, and use the Career Agent.

---

## Cost

**Railway free tier**: $5/month of compute credit (enough for a demo/student project running at low traffic).
**Vercel free tier**: unlimited for personal projects.

If you want to keep it free indefinitely, Railway's Hobby plan ($5/month) covers a small Postgres + Redis + API with normal usage.

---

## Troubleshooting

**"Application failed to start"** → Check Railway deploy logs. Usually means a wrong env var (typo in POSTGRES_HOST, etc.)

**"Could not connect to database"** → Double-check that you copied the Railway Postgres values into the API service's variables, not the Postgres service itself.

**"CORS error" in the browser** → Make sure `CORS_ORIGINS_STR` in Railway exactly matches your Vercel URL (no trailing slash).

**"I don't have enough signal in your profile"** → Update your profile first: go to the dashboard, fill in your interests and target domain, then ask the Career Agent again.
