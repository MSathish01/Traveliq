# OpsDesk Deployment Guide

**Purpose:** Step-by-step instructions for deploying OpsDesk backend to production hosting platforms  
**Last Updated:** December 16, 2026  
**Target Platforms:** Render, Railway, Fly.io (Free/Low-cost tiers)

---

## Overview

OpsDesk backend can be deployed to any platform supporting:
- Python 3.11+
- Docker containers OR Python buildpacks
- Environment variable configuration
- Persistent storage (for SQLite) OR PostgreSQL connection

---

## Quick Links

| Platform | Backend Deployment | Frontend (Already Deployed) |
|----------|-------------------|----------------------------|
| **Render** | [render.com](https://render.com) | N/A (Vercel hosts frontend) |
| **Railway** | [railway.app](https://railway.app) | N/A |
| **Fly.io** | [fly.io](https://fly.io) | N/A |
| **Frontend** | N/A | ✅ **Live:** [opsdesk-traveli.vercel.app](https://opsdesk-traveli.vercel.app) |

---

## Option 1: Deploy to Render (Recommended)

### Step 1: Create Render Account
1. Go to [render.com](https://render.com) and sign up
2. Connect your GitHub account
3. Free tier includes: 750 hours/month, automatic deploys

### Step 2: Create New Web Service
1. Click **"New +"** → **"Web Service"**
2. Connect repository: `YOUR_GITHUB_USERNAME/Traveliq`
3. Configuration:
   - **Name:** `opsdesk-backend`
   - **Region:** Choose closest to users (e.g., Oregon, Frankfurt)
   - **Branch:** `main`
   - **Root Directory:** leave empty
   - **Runtime:** `Docker` OR `Python 3`
   - **Build Command:** (if using Python) `pip install -r requirements.txt`
   - **Start Command:** `uvicorn opsdesk.backend.app.main:app --host 0.0.0.0 --port $PORT`

### Step 3: Configure Environment Variables

Click **"Environment"** tab and add:

| Key | Value | Notes |
|-----|-------|-------|
| `SECRET_KEY` | `[Generate Random]` | **REQUIRED** - Use random 32+ char string |
| `DATABASE_URL` | `sqlite:///opsdesk.db` | For demo; use PostgreSQL for production |
| `SEED_ON_START` | `true` | Auto-generate demo data on cold start |
| `CORS_ORIGINS` | `https://opsdesk-traveli.vercel.app,https://YOUR_FRONTEND_URL` | Frontend URL |
| `PORT` | `10000` | Render uses port 10000 by default |

**To generate SECRET_KEY:**
```bash
python -c "import secrets; print(secrets.token_urlsafe(32))"
```

### Step 4: Deploy
1. Click **"Create Web Service"**
2. Wait 2-5 minutes for first build
3. Your backend URL: `https://opsdesk-backend.onrender.com`
4. Test health: `https://opsdesk-backend.onrender.com/health`

### Step 5: Update Frontend API URL
Update frontend environment variable on Vercel:
- Variable: `VITE_API_BASE_URL`
- Value: `https://opsdesk-backend.onrender.com`

---

## Option 2: Deploy to Railway

### Step 1: Create Railway Account
1. Go to [railway.app](https://railway.app)
2. Sign in with GitHub
3. Free tier includes: $5 credit/month

### Step 2: Deploy from GitHub
1. Click **"New Project"** → **"Deploy from GitHub repo"**
2. Select `Traveliq` repository
3. Railway auto-detects Python/Docker

### Step 3: Environment Variables

Add in **"Variables"** tab:

```
SECRET_KEY=your-random-secret-key-here
DATABASE_URL=sqlite:///opsdesk.db
SEED_ON_START=true
CORS_ORIGINS=https://opsdesk-traveli.vercel.app
PORT=8000
```

### Step 4: Generate Domain
1. Go to **"Settings"** tab
2. Click **"Generate Domain"**
3. Your URL: `https://opsdesk-backend.up.railway.app`

### Step 5: Verify Deployment
```bash
curl https://YOUR_RAILWAY_URL/health
```

---

## Option 3: Deploy to Fly.io

### Step 1: Install Fly CLI
```bash
# Windows (PowerShell)
powershell -Command "iwr https://fly.io/install.ps1 -useb | iex"

# macOS/Linux
curl -L https://fly.io/install.sh | sh
```

### Step 2: Login and Launch
```bash
cd Traveliq
fly auth login
fly launch
```

### Step 3: Configure
When prompted:
- **App name:** `opsdesk-backend`
- **Region:** Choose closest
- **PostgreSQL:** No (use SQLite for demo)
- **Redis:** No

### Step 4: Set Secrets
```bash
fly secrets set SECRET_KEY="your-random-secret-here"
fly secrets set SEED_ON_START="true"
fly secrets set CORS_ORIGINS="https://opsdesk-traveli.vercel.app"
```

### Step 5: Deploy
```bash
fly deploy
```

Your app: `https://opsdesk-backend.fly.dev`

---

## Production Database: PostgreSQL (Recommended)

For production workloads beyond demo, use PostgreSQL instead of SQLite.

### On Render:
1. Click **"New +"** → **"PostgreSQL"**
2. Free tier: 90 days, 256MB RAM
3. Copy **Internal Database URL**
4. Set as `DATABASE_URL` environment variable

### On Railway:
1. Click **"+ New"** → **"Database"** → **"PostgreSQL"**
2. Railway auto-provisions and connects
3. Use `DATABASE_URL` reference variable

### On Fly.io:
```bash
fly postgres create
fly postgres attach opsdesk-postgres
```

---

## Health Check Endpoint

**URL:** `GET /health`

**Response:**
```json
{
  "status": "ok",
  "app": "OpsDesk",
  "version": "0.1.0",
  "database": "sqlite_wal"
}
```

**Use for:**
- Platform health checks (Render, Railway, Fly)
- Uptime monitoring (UptimeRobot, Pingdom)
- Load balancer checks

---

## Cold Start Handling

**Problem:** Free-tier platforms sleep after inactivity. First request is slow (10-30s).

**Solution Implemented:**

### Backend
- `SEED_ON_START=true` regenerates demo data on startup
- Deterministic seed ensures consistent demo accounts
- Fast seeding (~2-3 seconds)

### Frontend (Recommended Enhancement)
Add loading message in `src/api/client.ts`:

```typescript
// Detect slow first request (cold start)
const COLD_START_THRESHOLD = 5000; // 5 seconds

export async function apiRequest(url: string, options: RequestInit = {}) {
  const startTime = Date.now();
  
  try {
    const response = await fetch(url, options);
    return response;
  } catch (error) {
    const elapsed = Date.now() - startTime;
    if (elapsed > COLD_START_THRESHOLD) {
      // Show user-friendly message
      throw new Error('Server is waking up from sleep. Please try again in 10 seconds.');
    }
    throw error;
  }
}
```

**UI Enhancement:**
Show banner on first load: "⏳ Waking up server... This takes 10-15 seconds on free hosting."

---

## Troubleshooting

### Issue: Health check fails

**Symptoms:**
```
curl https://your-app.onrender.com/health
# Error: Connection refused
```

**Solutions:**
1. Check deployment logs: Look for Python errors
2. Verify `PORT` environment variable matches platform
3. Ensure `--host 0.0.0.0` in start command (not `127.0.0.1`)
4. Check CORS settings include frontend URL

### Issue: Database resets on every deploy

**Why:** SQLite file is ephemeral on free hosting (no persistent disk)

**Solutions:**
- **Short term:** Use `SEED_ON_START=true` to auto-regenerate
- **Long term:** Migrate to PostgreSQL (persistent)

### Issue: "Module not found" errors

**Cause:** Incomplete `requirements.txt`

**Fix:**
```bash
# Regenerate requirements
pip freeze > requirements.txt

# Or ensure these are present:
fastapi>=0.110.0
uvicorn[standard]>=0.27.0
sqlalchemy>=2.0.25
alembic>=1.13.1
pydantic-settings>=2.1.0
pyjwt>=2.8.0
passlib[bcrypt]>=1.7.4
python-multipart>=0.0.6
```

### Issue: CORS errors in browser

**Symptoms:**
```
Access to fetch at 'https://backend.com/api/v1/tickets' from origin 'https://frontend.com' 
has been blocked by CORS policy
```

**Fix:**
Add frontend URL to `CORS_ORIGINS` environment variable:
```
CORS_ORIGINS=https://opsdesk-traveli.vercel.app,http://localhost:5173
```

### Issue: Slow responses (>5s)

**Causes:**
1. **Cold start** (first request after sleep)
2. **SQLite on slow disk**
3. **Seed data generation** on every request

**Solutions:**
1. Keep service awake with UptimeRobot pings every 5 min
2. Upgrade to PostgreSQL
3. Set `SEED_ON_START=false` after first successful start

---

## Post-Deployment Checklist

- [ ] Health endpoint returns `{"status": "ok"}`
- [ ] Demo login works: `agent1@opsdesk.example.test` / `DemoOpsDesk2026!`
- [ ] Can create a ticket from frontend
- [ ] Can view tickets in queue
- [ ] Can open ticket detail
- [ ] Update README.md with live backend URL
- [ ] Update frontend `VITE_API_BASE_URL` on Vercel
- [ ] Test from mobile device (cold start experience)
- [ ] Set up uptime monitoring (optional)

---

## Security Checklist for Production

⚠️ **IMPORTANT:** OpsDesk uses demo configuration. Before real production:

- [ ] Generate strong `SECRET_KEY` (32+ random characters)
- [ ] Change all demo passwords
- [ ] Enable HTTPS only (platforms do this by default)
- [ ] Restrict CORS to known frontend domains
- [ ] Set `DEBUG=false`
- [ ] Review all environment variables
- [ ] Set up database backups (PostgreSQL)
- [ ] Add rate limiting (e.g., slowapi middleware)
- [ ] Enable logging to external service (Sentry, Logtail)
- [ ] Review SQL injection protection (SQLAlchemy is safe by default)
- [ ] Scan dependencies: `pip-audit`

---

## Monitoring & Maintenance

### Keep Backend Alive (Prevent Sleep)

**UptimeRobot Setup (Free):**
1. Go to [uptimerobot.com](https://uptimerobot.com)
2. Add monitor: **HTTP(s)**
3. URL: `https://your-backend.com/health`
4. Interval: **5 minutes**
5. Alert contacts: Your email

**Expected Uptime:** 99%+ (platform dependent)

### View Logs

**Render:**
- Dashboard → Select service → "Logs" tab
- Real-time streaming logs

**Railway:**
- Project → "Deployments" → Click deployment → "Logs"

**Fly.io:**
```bash
fly logs
```

### Database Size Monitoring

SQLite file grows with data. Monitor:
```bash
# Check database size
ls -lh opsdesk.db
```

If size >100MB on free tier, consider:
- Archive old closed tickets
- Migrate to PostgreSQL
- Clear and re-seed demo data

---

## Demo Reset Button (Admin Feature)

Already implemented! Admin users can reset demo data:

**Endpoint:** `POST /api/v1/seed/demo`  
**Auth:** Admin role required  
**UI:** Admin panel → "Reset Demo Data" button

**Security:** This endpoint requires authentication and admin role check (see `main.py:124`).

---

## Support & Next Steps

### For the Finale Presentation

1. **Have backup plan:** Record video of working app before demo day
2. **Test on mobile hotspot:** Verify app works on cellular (not just WiFi)
3. **Print QR code:** Link to live app for judges' phones
4. **Prepare offline mode:** Have local instance ready if internet fails

### Production Scaling

See `docs/scaling.md` for:
- PostgreSQL partitioning
- Read replicas
- Event streaming architecture
- Horizontal scaling with load balancers

---

## Quick Reference: Environment Variables

| Variable | Required | Default | Purpose |
|----------|----------|---------|---------|
| `SECRET_KEY` | ✅ Yes | `opsdesk-demo...` | JWT token signing |
| `DATABASE_URL` | No | `sqlite:///opsdesk.db` | Database connection |
| `SEED_ON_START` | No | `false` | Auto-generate demo data |
| `CORS_ORIGINS` | No | `localhost:5173` | Allowed frontend URLs |
| `PORT` | No | `8000` | HTTP listen port |
| `DEBUG` | No | `false` | Debug mode (verbose logs) |

---

**Deployment Complete!** 🚀

Your OpsDesk backend is now live and ready for judges to test.

**Last Updated:** December 16, 2026  
**Maintained by:** Team Travel Mate (VOYAGEHACK 4.0)
