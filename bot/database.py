import logging
import psycopg2
from psycopg2.extras import RealDictCursor
import bot.config as config

logger = logging.getLogger(__name__)

# Conditional LLM imports for embeddings
if config.LLM_PROVIDER == "openai":
    from openai import OpenAI
    openai_client = OpenAI(api_key=config.OPENAI_API_KEY)
elif config.LLM_PROVIDER == "gemini":
    import google.generativeai as genai
    genai.configure(api_key=config.GEMINI_API_KEY)

def get_db_connection():
    """Establish a connection to the PostgreSQL database."""
    return psycopg2.connect(
        host=config.DB_HOST,
        port=config.DB_PORT,
        database=config.DB_NAME,
        user=config.DB_USER,
        password=config.DB_PASSWORD
    )

def generate_embedding(text: str) -> list:
    """Generate vector embedding for a given text based on the LLM provider."""
    if not text.strip():
        # Fallback empty vector
        dim = 1536 if config.LLM_PROVIDER == "openai" else 768
        return [0.0] * dim

    try:
        if config.LLM_PROVIDER == "openai":
            response = openai_client.embeddings.create(
                model="text-embedding-3-small",
                input=text
            )
            return response.data[0].embedding
        elif config.LLM_PROVIDER == "gemini":
            response = genai.embed_content(
                model="models/text-embedding-004",
                content=text,
                task_type="retrieval_query"
            )
            return response["embedding"]
    except Exception as e:
        logger.error("Error generating embedding via %s: %s", config.LLM_PROVIDER, e)
        # Default fallback vector
        dim = 1536 if config.LLM_PROVIDER == "openai" else 768
        return [0.0] * dim

def find_similar_posts(query_text: str, limit: int = 2) -> list:
    """Find historical posts in the vector database matching the user query."""
    query_vector = generate_embedding(query_text)
    
    conn = get_db_connection()
    try:
        with conn.cursor(cursor_factory=RealDictCursor) as cur:
            # Query matching entries sorted by cosine distance (smallest value is most similar)
            cur.execute("""
                SELECT post_id, original_url, title, uzbek_summary,
                       (embedding <=> %s::vector) AS distance
                FROM posts
                ORDER BY distance ASC
                LIMIT %s;
            """, (query_vector, limit))
            return cur.fetchall()
    except Exception as e:
        logger.error("Failed to query database for similar posts: %s", e)
        return []
    finally:
        conn.close()

def log_comment(post_id: int, commenter_user_id: int, comment_text: str, responded: bool = False, response_text: str = None):
    """Log comment transactions to support monthly performance reports."""
    conn = get_db_connection()
    try:
        with conn.cursor() as cur:
            # Check if post_id exists to satisfy foreign key constraint
            cur.execute("SELECT 1 FROM posts WHERE post_id = %s LIMIT 1;", (post_id,))
            exists = cur.fetchone()
            
            if exists:
                cur.execute("""
                    INSERT INTO comment_logs (post_id, commenter_user_id, comment_text, responded, response_text)
                    VALUES (%s, %s, %s, %s, %s);
                """, (post_id, commenter_user_id, comment_text, responded, response_text))
            else:
                # Log without post_id reference if it's a general thread conversation
                cur.execute("""
                    INSERT INTO comment_logs (commenter_user_id, comment_text, responded, response_text)
                    VALUES (%s, %s, %s, %s);
                """, (commenter_user_id, comment_text, responded, response_text))
            conn.commit()
    except Exception as e:
        logger.error("Failed to log user comment: %s", e)
    finally:
        conn.close()
