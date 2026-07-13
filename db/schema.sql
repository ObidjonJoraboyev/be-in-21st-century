-- Enable the pgvector extension to allow vector similarity searches
CREATE EXTENSION IF NOT EXISTS vector;

-- Table to store finalized Telegram posts, metadata, and embeddings
CREATE TABLE IF NOT EXISTS posts (
    id SERIAL PRIMARY KEY,
    post_id BIGINT UNIQUE,                 -- The message ID of the post in the public Telegram Channel
    original_url TEXT,                     -- The YouTube/Instagram link that was processed
    title VARCHAR(512),                     -- Post title or brief summary descriptor
    uzbek_summary TEXT NOT NULL,           -- The generated Uzbek content summary
    embedding vector(1536),                -- Embedding vector (size 1536 for OpenAI text-embedding-3-small)
    created_at TIMESTAMP WITH TIME ZONE DEFAULT CURRENT_TIMESTAMP
);

-- Index for HNSW (Hierarchical Navigable Small World) search using Cosine distance
-- Note: HNSW is highly efficient for high-dimensional vector similarity queries
CREATE INDEX IF NOT EXISTS posts_hnsw_cosine_idx ON posts USING hnsw (embedding vector_cosine_ops);

-- Supporting table for tracking user comments metrics (needed for automatic media-kit generation)
CREATE TABLE IF NOT EXISTS comment_logs (
    id SERIAL PRIMARY KEY,
    post_id BIGINT REFERENCES posts(post_id) ON DELETE SET NULL,
    commenter_user_id BIGINT NOT NULL,
    comment_text TEXT,
    responded BOOLEAN DEFAULT FALSE,
    response_text TEXT,
    created_at TIMESTAMP WITH TIME ZONE DEFAULT CURRENT_TIMESTAMP
);

-- Index on post_id in comment_logs for quick query aggregation
CREATE INDEX IF NOT EXISTS comment_logs_post_id_idx ON comment_logs (post_id);

-- Table for tracking raw content inputs and source references
CREATE TABLE IF NOT EXISTS source_items (
    id SERIAL PRIMARY KEY,
    source_url TEXT,
    source_type VARCHAR(50),
    raw_text TEXT,
    status VARCHAR(20) DEFAULT 'pending',
    post_id BIGINT REFERENCES posts(post_id) ON DELETE SET NULL,
    submitted_by BIGINT,
    created_at TIMESTAMP WITH TIME ZONE DEFAULT CURRENT_TIMESTAMP
);

CREATE INDEX IF NOT EXISTS source_items_status_idx ON source_items (status);

-- Table for conversation/session tracking
CREATE TABLE IF NOT EXISTS bot_sessions (
    id SERIAL PRIMARY KEY,
    user_id BIGINT NOT NULL,
    chat_id BIGINT NOT NULL,
    started_at TIMESTAMP WITH TIME ZONE DEFAULT CURRENT_TIMESTAMP,
    last_active_at TIMESTAMP WITH TIME ZONE DEFAULT CURRENT_TIMESTAMP,
    message_count INTEGER DEFAULT 0
);

CREATE INDEX IF NOT EXISTS bot_sessions_user_id_idx ON bot_sessions (user_id);
