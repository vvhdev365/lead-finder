-- ============================================
-- LEAD FINDER DATABASE SCHEMA
-- Run this in Supabase SQL Editor
-- ============================================

-- Table: leads
-- Stores all detected service leads
CREATE TABLE leads (
    id UUID DEFAULT gen_random_uuid() PRIMARY KEY,
    post_id TEXT UNIQUE NOT NULL,
    post_url TEXT NOT NULL,
    subreddit TEXT NOT NULL,
    title TEXT NOT NULL,
    body TEXT,
    service_type TEXT NOT NULL,
    urgency TEXT DEFAULT 'medium',
    location TEXT,
    summary TEXT,
    confidence FLOAT,
    detected_at TIMESTAMPTZ DEFAULT NOW(),
    status TEXT DEFAULT 'new',  -- new, contacted, converted, archived
    notes TEXT
);

-- Table: processed_posts  
-- Tracks which posts we've already analyzed (prevents duplicates)
CREATE TABLE processed_posts (
    id UUID DEFAULT gen_random_uuid() PRIMARY KEY,
    post_id TEXT UNIQUE NOT NULL,
    processed_at TIMESTAMPTZ DEFAULT NOW()
);

-- Table: providers (for later - when you add provider matching)
CREATE TABLE providers (
    id UUID DEFAULT gen_random_uuid() PRIMARY KEY,
    email TEXT UNIQUE NOT NULL,
    name TEXT,
    service_types TEXT[],  -- Array of services they offer
    zip_codes TEXT[],      -- Array of ZIP codes they serve
    is_active BOOLEAN DEFAULT true,
    created_at TIMESTAMPTZ DEFAULT NOW()
);

-- Indexes for faster queries
CREATE INDEX idx_leads_service_type ON leads(service_type);
CREATE INDEX idx_leads_subreddit ON leads(subreddit);
CREATE INDEX idx_leads_detected_at ON leads(detected_at DESC);
CREATE INDEX idx_leads_status ON leads(status);
CREATE INDEX idx_processed_posts_post_id ON processed_posts(post_id);

-- ============================================
-- QUICK QUERIES (for testing)
-- ============================================

-- View recent leads
-- SELECT * FROM leads ORDER BY detected_at DESC LIMIT 20;

-- Count leads by service type
-- SELECT service_type, COUNT(*) FROM leads GROUP BY service_type ORDER BY count DESC;

-- Count leads by subreddit
-- SELECT subreddit, COUNT(*) FROM leads GROUP BY subreddit ORDER BY count DESC;
