"""
Lead Finder Agent - Beta MVP
Scans Reddit for service requests, classifies them, and sends alerts.
"""

import os
import json
import praw
from anthropic import Anthropic
from supabase import create_client
import resend
from datetime import datetime, timezone

# ============================================
# CONFIGURATION - Fill in your API keys
# ============================================

ANTHROPIC_API_KEY = os.getenv("ANTHROPIC_API_KEY", "your-key-here")
REDDIT_CLIENT_ID = os.getenv("REDDIT_CLIENT_ID", "your-id-here")
REDDIT_CLIENT_SECRET = os.getenv("REDDIT_CLIENT_SECRET", "your-secret-here")
REDDIT_USER_AGENT = "LeadFinder/1.0"
SUPABASE_URL = os.getenv("SUPABASE_URL", "your-url-here")
SUPABASE_KEY = os.getenv("SUPABASE_KEY", "your-key-here")
RESEND_API_KEY = os.getenv("RESEND_API_KEY", "your-key-here")

# Your email for alerts (change this!)
ALERT_EMAIL = "your-email@gmail.com"

# Subreddits to scan (local city subreddits work best)
SUBREDDITS = [
    "Austin",
    "Denver", 
    "Phoenix",
    "Dallas",
    # Add more local subreddits
]

# Service categories to detect
SERVICES = [
    "landscaping",
    "lawn care", 
    "tree service",
    "pool cleaning",
    "house cleaning",
    "pressure washing",
    "handyman",
    "plumbing",
    "electrical",
    "HVAC",
    "roofing",
    "painting",
    "moving",
    "junk removal",
]

# ============================================
# CLASSIFIER PROMPT
# ============================================

CLASSIFIER_PROMPT = """You are a lead classifier for home services. Analyze this social media post and determine if someone is looking for a service provider.

POST:
{post_title}

{post_body}

SUBREDDIT: r/{subreddit}

---

Analyze this post and respond with JSON only (no other text):

{{
  "is_lead": true/false,
  "confidence": 0.0-1.0,
  "service_type": "one of: landscaping, lawn care, tree service, pool cleaning, house cleaning, pressure washing, handyman, plumbing, electrical, HVAC, roofing, painting, moving, junk removal, other, none",
  "urgency": "low/medium/high",
  "location_mentioned": "any location/neighborhood/zip mentioned or null",
  "summary": "one sentence summary of what they need"
}}

Rules:
- is_lead = true ONLY if they're actively looking for someone to hire
- NOT a lead: sharing photos, complaining, asking general questions, selling services
- IS a lead: "looking for a landscaper", "need recommendations for...", "anyone know a good..."
- If no service request detected, set is_lead: false and service_type: "none"
"""

# ============================================
# INITIALIZE CLIENTS
# ============================================

def init_clients():
    """Initialize all API clients"""
    anthropic = Anthropic(api_key=ANTHROPIC_API_KEY)
    
    reddit = praw.Reddit(
        client_id=REDDIT_CLIENT_ID,
        client_secret=REDDIT_CLIENT_SECRET,
        user_agent=REDDIT_USER_AGENT,
    )
    
    supabase = create_client(SUPABASE_URL, SUPABASE_KEY)
    
    resend.api_key = RESEND_API_KEY
    
    return anthropic, reddit, supabase

# ============================================
# CORE FUNCTIONS
# ============================================

def classify_post(anthropic, title: str, body: str, subreddit: str) -> dict:
    """Use Claude to classify if a post is a service lead"""
    
    prompt = CLASSIFIER_PROMPT.format(
        post_title=title,
        post_body=body or "(no body text)",
        subreddit=subreddit
    )
    
    response = anthropic.messages.create(
        model="claude-haiku-4-20250414",  # Cheapest, fast enough for classification
        max_tokens=500,
        messages=[{"role": "user", "content": prompt}]
    )
    
    # Parse JSON from response
    try:
        result = json.loads(response.content[0].text)
        return result
    except json.JSONDecodeError:
        return {"is_lead": False, "error": "Failed to parse response"}


def fetch_recent_posts(reddit, subreddit_name: str, limit: int = 25):
    """Fetch recent posts from a subreddit"""
    try:
        subreddit = reddit.subreddit(subreddit_name)
        posts = []
        for post in subreddit.new(limit=limit):
            posts.append({
                "id": post.id,
                "title": post.title,
                "body": post.selftext,
                "url": f"https://reddit.com{post.permalink}",
                "created_utc": datetime.fromtimestamp(post.created_utc, tz=timezone.utc),
                "subreddit": subreddit_name,
            })
        return posts
    except Exception as e:
        print(f"Error fetching r/{subreddit_name}: {e}")
        return []


def is_already_processed(supabase, post_id: str) -> bool:
    """Check if we've already processed this post"""
    result = supabase.table("processed_posts").select("id").eq("post_id", post_id).execute()
    return len(result.data) > 0


def save_lead(supabase, post: dict, classification: dict):
    """Save a detected lead to the database"""
    
    # Save to leads table
    lead_data = {
        "post_id": post["id"],
        "post_url": post["url"],
        "subreddit": post["subreddit"],
        "title": post["title"],
        "body": post["body"][:1000] if post["body"] else None,  # Truncate long posts
        "service_type": classification.get("service_type"),
        "urgency": classification.get("urgency"),
        "location": classification.get("location_mentioned"),
        "summary": classification.get("summary"),
        "confidence": classification.get("confidence"),
        "detected_at": datetime.now(timezone.utc).isoformat(),
    }
    
    supabase.table("leads").insert(lead_data).execute()
    
    # Mark as processed
    supabase.table("processed_posts").insert({
        "post_id": post["id"],
        "processed_at": datetime.now(timezone.utc).isoformat(),
    }).execute()
    
    return lead_data


def mark_as_processed(supabase, post_id: str):
    """Mark a post as processed (even if not a lead)"""
    supabase.table("processed_posts").insert({
        "post_id": post_id,
        "processed_at": datetime.now(timezone.utc).isoformat(),
    }).execute()


def send_alert_email(lead: dict):
    """Send email alert for a new lead"""
    
    subject = f"🎯 New Lead: {lead['service_type']} in r/{lead['subreddit']}"
    
    html_body = f"""
    <h2>New Service Lead Detected!</h2>
    
    <p><strong>Service:</strong> {lead['service_type']}</p>
    <p><strong>Urgency:</strong> {lead['urgency']}</p>
    <p><strong>Location:</strong> {lead.get('location') or 'Not specified'}</p>
    <p><strong>Confidence:</strong> {lead['confidence']:.0%}</p>
    
    <h3>Summary</h3>
    <p>{lead['summary']}</p>
    
    <h3>Original Post</h3>
    <p><strong>{lead['title']}</strong></p>
    <p>{lead.get('body') or '(no body)'}</p>
    
    <p><a href="{lead['post_url']}">View on Reddit →</a></p>
    """
    
    try:
        resend.Emails.send({
            "from": "Lead Finder <alerts@resend.dev>",  # Use your domain after setup
            "to": ALERT_EMAIL,
            "subject": subject,
            "html": html_body,
        })
        print(f"  ✉️  Alert sent to {ALERT_EMAIL}")
    except Exception as e:
        print(f"  ⚠️  Failed to send email: {e}")


# ============================================
# MAIN LOOP
# ============================================

def run_scan():
    """Run one scan cycle across all subreddits"""
    
    print("\n" + "="*50)
    print(f"🔍 Starting scan at {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
    print("="*50)
    
    anthropic, reddit, supabase = init_clients()
    
    total_posts = 0
    total_leads = 0
    
    for subreddit_name in SUBREDDITS:
        print(f"\n📍 Scanning r/{subreddit_name}...")
        
        posts = fetch_recent_posts(reddit, subreddit_name)
        print(f"   Found {len(posts)} recent posts")
        
        for post in posts:
            total_posts += 1
            
            # Skip if already processed
            if is_already_processed(supabase, post["id"]):
                continue
            
            # Classify the post
            classification = classify_post(
                anthropic,
                post["title"],
                post["body"],
                post["subreddit"]
            )
            
            if classification.get("is_lead") and classification.get("confidence", 0) > 0.6:
                print(f"   ✅ LEAD: {post['title'][:50]}...")
                print(f"      Service: {classification.get('service_type')}")
                print(f"      Confidence: {classification.get('confidence'):.0%}")
                
                # Save and alert
                lead = save_lead(supabase, post, classification)
                send_alert_email(lead)
                total_leads += 1
            else:
                # Mark as processed so we don't re-check
                mark_as_processed(supabase, post["id"])
    
    print(f"\n📊 Scan complete: {total_posts} posts checked, {total_leads} leads found")
    return total_leads


# ============================================
# ENTRY POINT
# ============================================

if __name__ == "__main__":
    # Run once (for testing)
    run_scan()
    
    # For continuous running, uncomment below:
    # import time
    # while True:
    #     run_scan()
    #     print("\n⏳ Waiting 15 minutes before next scan...")
    #     time.sleep(900)  # 15 minutes
