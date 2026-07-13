# Be in 21st Century (21-Asrda Yashang)

**Be in 21st Century** is an AI-assisted Telegram media and community project for ambitious people who want to think better, build smarter, and stay ahead in business, startups, and AI.

It curates useful lessons from books, founder stories, startup case studies, AI updates, interviews, and short-form videos, then turns them into clear Uzbek posts that are practical, fast to read, and easy to discuss.

The goal is not just to publish content. The goal is to build a trusted community of builders, founders, students, and curious people who want to learn modern skills and discover useful ideas every day.

---

## Why this exists

Most people do not need more noise. They need:

- better ideas,
- clearer thinking,
- practical business advice,
- AI explanations they can actually use,
- and a place where ambitious people gather.

This project exists to become that place.

Later, that audience can naturally support future products, startup launches, early user acquisition, feedback loops, and community-driven growth.

---

## What the project does

The platform does four things:

1. **Finds useful content** from business, startup, and AI sources.
2. **Transforms it** into short, readable Uzbek posts with a strong takeaway.
3. **Publishes it** to a public Telegram channel.
4. **Supports discussion** with an AI Telegram mentor bot in the linked group.

The output should feel like a daily stream of practical lessons, not just a content dump.

---

## Product principles

- **Practical over flashy**
- **Clear over clever**
- **Useful over noisy**
- **Human over robotic**
- **Trust over automation**
- **Community over content alone**

---

## High-level architecture

The system is designed in three decoupled phases:

```
[ PHASE 1: CONTENT INTAKE ]
Admin adds a link, topic, book excerpt, or video source
        |
        v
[ PHASE 2: AI PROCESSING ]
Transcript extraction -> Uzbek summarization -> takeaway generation -> post formatting
        |
        v
[ PHASE 3: COMMUNITY LOOP ]
Public Telegram channel post -> comments in linked group -> AI mentor replies -> discussion continues
```

### Component A — Content Pipeline

Handles content intake and transformation.

- Accept source links or text inputs
- Extract transcript or source text when needed
- Summarize and localize into natural Uzbek
- Generate a strong headline and takeaway
- Publish the final post to the Telegram channel

### Component B — Memory Layer

Stores published content and related metadata for reuse (Supabase PostgreSQL with pgvector).

- Keep past posts searchable
- Store embeddings for semantic lookup
- Support related-post retrieval
- Help the bot answer comments with context

### Component C — Telegram Community Bot

Replies in the discussion group with useful, relevant responses.

- Listen for comments
- Find related posts via cosine-distance vector search
- Generate short Uzbek replies
- Keep tone consistent with the channel
- Avoid spam and low-value responses

---

## Repository structure

```
be_in_21st_century/
├── README.md               # This file
├── requirements.txt        # Python package dependencies
├── .env.example            # Environment variables template
├── .gitignore              # Git ignore rules
├── config.json             # Affiliate links, sponsorship info, and disclaimers
├── Dockerfile              # Container deployment
├── Procfile                # Process manager (Heroku/Railway)
├── db/
│   └── schema.sql          # Supabase pgvector schema migration
├── make/
│   └── blueprint.json      # Make.com scenario JSON configuration
├── bot/
│   ├── config.py           # Configuration loading & validation
│   ├── database.py         # Supabase connection & vector cosine-search
│   ├── persona.py          # Prompt engineering, affiliate & disclaimer injection
│   ├── pipeline.py         # Content extraction, summarization & publishing
│   ├── rate_limiter.py     # Sliding window rate limiter
│   └── main.py             # Telegram Bot daemon entrypoint
├── content/
│   ├── sources/            # Raw content inputs
│   ├── drafts/             # Work-in-progress posts
│   └── templates/          # Post format templates
├── scripts/
│   ├── summarize.py        # CLI: YouTube/Instagram/text summarizer + publisher
│   └── generate_media_kit.py  # PDF advertiser performance report compiler
└── tests/
    └── test_bot.py         # Unit tests
```

---

## Features

### 1) Daily curated posts

The system publishes short, polished posts based on business books, startup essays, founder interviews, AI announcements, product lessons, marketing insights, and user acquisition ideas.

### 2) Uzbek localization

Content is rewritten into clear, modern Uzbek so it feels native, not translated word-for-word.

### 3) Strong takeaway format

Each post includes the main idea, a short explanation, a practical takeaway, and optionally a question to spark comments.

### 4) AI mentor in comments

The discussion-group bot replies to users with context-aware, concise, useful answers.

### 5) Searchable content memory

Older posts can be reused, referenced, or linked when related questions appear.

### 6) Media kit generation

The system can compile engagement data into a simple advertiser or partner report.

---

## Recommended post format

Every post should be easy to scan:

```
[Headline]

[1-3 short paragraphs explaining the idea]

[Why this matters]

[What to do with it today]

[Optional question]
```

Example:

```
How great founders think about first customers

Most founders waste time polishing the product before talking to users.
The real job is to learn what people actually struggle with.

Why it matters:
Early customers teach you faster than any theory.

Today's action:
Talk to 3 people who have the problem you want to solve.
```

---

## Bot personality

The bot should sound like a smart, helpful mentor.

**Good behavior:** short and clear replies, practical suggestions, respectful tone, no unnecessary jargon, no fake certainty, no spam.

**Bad behavior:** long robotic answers, repeated generic advice, overexplaining obvious things, pretending to know everything.

---

## Content pillars

Posts work best when they come from a broad but focused angle:

- Business thinking
- Startup building
- AI capabilities
- Books and ideas
- Growth and distribution
- Sales and customer acquisition
- Founder psychology
- Productivity for builders

This is not a pure news channel. It is a **daily knowledge channel for ambitious builders**.

---

## User experience goals

The audience should feel:

- "I learned something useful."
- "This is worth my time."
- "This channel helps me think like a founder."
- "I should keep coming back."

If the user experience feels like random summaries, the product fails. If it feels like a trusted mentor or curator, it works.

---

## Installation

### 1. Create a Python environment

```bash
cd /path/to/be_in_21st_century
python3 -m venv venv
source venv/bin/activate
pip install -r requirements.txt
```

### 2. Configure environment variables

Copy the example file:

```bash
cp .env.example .env
```

Then fill in the required values.

**Required variables:**

| Variable | Description |
|---|---|
| `TELEGRAM_BOT_TOKEN` | Telegram bot token from BotFather |
| `TELEGRAM_CHANNEL_ID` | Public channel ID |
| `TELEGRAM_GROUP_ID` | Linked discussion group ID |
| `AUTHORIZED_ADMIN_IDS` | Comma-separated admin user IDs (for `/stats`) |
| `LLM_PROVIDER` | `openai` or `gemini` |
| `OPENAI_API_KEY` | If using OpenAI |
| `GEMINI_API_KEY` | If using Gemini |
| `DB_HOST` | Database host |
| `DB_PORT` | Database port |
| `DB_NAME` | Database name |
| `DB_USER` | Database user |
| `DB_PASSWORD` | Database password |

**Optional variables:** `ADMIN_CHAT_ID`, `RATE_LIMIT_WINDOW_SECONDS`, `RATE_LIMIT_MAX_REQUESTS`, `DEFAULT_LANGUAGE`, `POST_TEMPLATE_MODE`

---

## Deployment

### Docker

```bash
docker build -t be-in-21st-century .
docker run --env-file .env be-in-21st-century
```

### Railway / Heroku

Push the repo and the `Procfile` will start the bot as a worker process. Set all required environment variables in the platform dashboard.

---

## Database setup

The database stores published content, embeddings, and comment history.

**Main tables:**

| Table | Purpose |
|---|---|
| `posts` | Published content and metadata |
| `comment_logs` | Comment events and bot responses |
| `source_items` | Raw inputs and source references |
| `bot_sessions` | Conversation/session tracking |

Run `db/schema.sql` in your Supabase SQL Editor to set up the schema. This installs the `vector` extension and creates the tables with an HNSW index on the embedding column.

**pgvector behavior:**

- Store each post embedding
- Compare comment intent to past content
- Fetch the closest relevant posts
- Use them in the reply context

---

## Telegram workflow

**Channel workflow:**

1. Admin submits a source.
2. Pipeline extracts the content.
3. AI turns it into a clean Uzbek post.
4. The post is published in the channel.
5. The linked discussion group receives the conversation.

**Group workflow:**

1. A user comments.
2. The bot reads the comment.
3. The bot finds relevant context from old posts.
4. The bot replies briefly and usefully.
5. The discussion continues.

---

## Make.com scenario

If you use Make.com for automation, the scenario can:

- Receive a webhook from the admin input form
- Fetch the source content
- Call the LLM for summarization
- Format the post
- Send it to Telegram
- Store the result in PostgreSQL

Import `make/blueprint.json` as a new scenario and configure the webhook, Apify, OpenAI, and Supabase connections.

---

## Summarizing content (YouTube, Instagram, Telegram, books)

### Via Telegram bot (recommended)

Just send a link or forward a post directly to the bot in private chat:

- **YouTube link** — bot transcript oladi va summarize qiladi
- **Instagram reel/post link** — caption va tavsifni oladi
- **Telegram post link** (t.me/channel/123) — post matnini oladi
- **Forward** — boshqa kanaldan postni forward qiling, bot matnini ishlatadi
- **Oddiy matn** — kitob parchasi yoki maqolani to'g'ridan-to'g'ri yozing

Bot avtomatik: kontent oladi -> o'zbek tilida summarize qiladi -> kanalga post qiladi -> DB'ga saqlaydi.

Admin buyruqlari: `/help`, `/stats`

### Via CLI script

```bash
# YouTube video
python3 scripts/summarize.py "https://www.youtube.com/watch?v=VIDEO_ID"

# Instagram post or reel
python3 scripts/summarize.py "https://www.instagram.com/reel/SHORTCODE/"

# Telegram post
python3 scripts/summarize.py "https://t.me/channel_name/123"

# Book chapter or article from a text file
python3 scripts/summarize.py --file content/sources/book_chapter.txt

# Paste raw text directly
python3 scripts/summarize.py --text "Your text content here..."

# Preview without publishing (dry run)
python3 scripts/summarize.py --dry-run "https://youtu.be/VIDEO_ID"

# Summarize but don't post to Telegram
python3 scripts/summarize.py --no-publish "https://youtu.be/VIDEO_ID"
```

---

## Running the bot

```bash
python3 bot/main.py
```

Make sure:

- The bot is added to the discussion group as an administrator
- Permissions are correct
- The environment variables are loaded
- The database is reachable

---

## Media kit generation

Generate a report for partners or advertisers:

```bash
python3 scripts/generate_media_kit.py
```

The report includes total posts, total comments, reply rate, engagement count, top-performing topics, and audience activity summary. Output: `media_kit_report.pdf`.

---

## Testing

```bash
python3 -m pytest tests/
```

Tests should cover: rate limiting, database lookup, content formatting, persona consistency, post publishing behavior, and error handling.

---

## Content quality rules

Before publishing, every post should pass these checks:

- Is it actually useful?
- Is it easy to understand quickly?
- Does it sound natural in Uzbek?
- Is the takeaway clear?
- Would a smart person forward it?
- Does it create trust?
- Does it feel like a human curated it?

If the answer is no, do not publish it.

---

## Roadmap

### Phase 1 — Audience first
Build the channel, publish consistently, identify what content performs best, grow trust and repeat readers.

### Phase 2 — Better curation
Improve source selection, add stronger summaries, refine the writing style, make the channel feel more premium.

### Phase 3 — Community depth
Improve the discussion bot, add topic memory, support more natural replies, encourage stronger discussion.

### Phase 4 — Product leverage
Use the audience to test startup ideas, launch new products, recruit first users, collect feedback fast.

---

## Growth strategy

The real value of the project is not only content distribution. It is audience compounding.

The channel should become a place where ambitious people learn daily, future founders gather, useful discussions happen, new products can be launched, and early users can be found quickly.

Every post should build trust.

---

## Success metrics

Track things like:

- Daily active readers
- Comments per post
- Forwards/shares
- Repeat engagement
- Click-through rate on links
- Bot reply usefulness
- Number of people who return after 7 days
- Number of future users acquired from the audience

---

## About the brand

**Be in 21st Century** is the name of the channel and community. It represents a simple idea: **if you want to build in the modern world, you need modern thinking.**

---

## License

Choose the license that matches your distribution plan. If this is a personal community project, you can keep it private or add a custom license later.
