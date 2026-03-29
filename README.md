# 🎯 Lead Finder Beta

Scans Reddit for people looking for home services (landscaping, cleaning, etc.) and sends you email alerts.

## Quick Start (30 minutes)

### Step 1: Get API Keys (15 min)

#### Claude API
1. Go to [console.anthropic.com](https://console.anthropic.com)
2. Sign up / log in
3. Go to API Keys → Create Key
4. Copy the key (starts with `sk-ant-`)

#### Reddit API  
1. Go to [reddit.com/prefs/apps](https://www.reddit.com/prefs/apps)
2. Click "create another app..."
3. Fill in:
   - Name: `LeadFinder`
   - Type: `script`
   - Redirect URI: `http://localhost:8000`
4. Click Create
5. Copy the ID (under the app name) and Secret

#### Supabase
1. Go to [supabase.com](https://supabase.com)
2. Create new project (free tier)
3. Go to Settings → API
4. Copy Project URL and `anon` public key

#### Resend (for emails)
1. Go to [resend.com](https://resend.com)
2. Sign up (free tier = 3000 emails/month)
3. Go to API Keys → Create
4. Copy the key

---

### Step 2: Set Up Database (5 min)

1. In Supabase, go to SQL Editor
2. Paste contents of `database-schema.sql`
3. Click Run

---

### Step 3: Configure & Run (10 min)

```bash
# Clone or download files
cd lead-finder

# Install dependencies
pip install -r requirements.txt

# Copy env template
cp .env.example .env

# Edit .env with your API keys
nano .env  # or use any editor

# Update ALERT_EMAIL in main.py to your email

# Run it!
python main.py
```

---

## How It Works

```
Reddit Posts → Claude Classifier → Database → Email Alert
     ↓               ↓                ↓            ↓
  "Need a       Is this a lead?    Save lead    You get
  landscaper"   Service type?      to Supabase  notified
```

The classifier looks for posts like:
- "Looking for a landscaper in Austin"
- "Anyone know a good pool cleaner?"
- "Need recommendations for house cleaning"

And ignores:
- People selling services
- General questions
- Complaints without service requests

---

## Customization

### Add more subreddits
Edit `SUBREDDITS` list in `main.py`:
```python
SUBREDDITS = [
    "Austin",
    "Denver",
    "YourCity",  # Add your target cities
]
```

### Add more service types
Edit `SERVICES` list in `main.py`:
```python
SERVICES = [
    "landscaping",
    "your_service",  # Add more
]
```

### Change scan frequency
Uncomment the loop at the bottom of `main.py`:
```python
while True:
    run_scan()
    time.sleep(900)  # Scan every 15 minutes
```

---

## Running Continuously

### Option A: Keep terminal open
```bash
python main.py  # With the while loop uncommented
```

### Option B: Deploy to Railway (recommended)
1. Push code to GitHub
2. Connect Railway to your repo
3. Add environment variables in Railway dashboard
4. It runs 24/7 for free

### Option C: Run on schedule with cron
```bash
# Edit crontab
crontab -e

# Add this line (runs every 15 minutes)
*/15 * * * * cd /path/to/lead-finder && python main.py
```

---

## Costs

| Service | Free Tier | After Free |
|---------|-----------|------------|
| Claude API | $5 credit | ~$0.001/post |
| Reddit API | Unlimited | Free |
| Supabase | 500MB | $25/mo |
| Resend | 3000 emails/mo | $20/mo |

**Realistic cost at scale:** $10-30/month for thousands of scans.

---

## Next Steps (after beta works)

1. **Add SMS alerts** - Use Twilio instead of email
2. **Add provider matching** - Match leads to provider preferences  
3. **Build dashboard** - Simple web UI to view leads
4. **Add more sources** - Nextdoor, Facebook Groups, etc.

---

## Troubleshooting

**"Reddit API error"**
- Check your client ID and secret
- Make sure the app type is "script"

**"Supabase error"**  
- Check your URL and key
- Make sure you ran the schema SQL

**"No leads found"**
- This is normal! Not every scan finds leads
- Try adding more active subreddits
- Check the posts manually to verify

---

Built with Claude 🤖
