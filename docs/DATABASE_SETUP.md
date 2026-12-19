# Database setup

TechStore supports two database backends:

- **SQLite** for local development. It is selected when `DATABASE_URL` is not set.
- **Neon PostgreSQL** for hosted deployment. Set `DATABASE_URL` to your Neon connection string.

The application runs idempotent schema initialization from `database.initialize_database()`. Existing SQLite conversation and ticket tables are upgraded in place by adding the new columns; their existing rows are retained.

## Local development

Copy `.env.example` to `.env` and set the Gemini values. The defaults use `support.db` and seed the existing demo orders in local SQLite.

```bash
pip install -r requirements.txt
python -c "from database import create_database; create_database()"
streamlit run app.py
```

To use a different SQLite file, set `SQLITE_DB_PATH`. To disable demo order seeding, set `SEED_DEMO_DATA=false`.

## Streamlit Community Cloud with Neon

1. Create a PostgreSQL project in Neon.
2. Copy its pooled or direct PostgreSQL connection string. Keep the password private.
3. In Streamlit Community Cloud, open the app's **Settings → Secrets**.
4. Add the following values, replacing the placeholders:

```toml
DATABASE_URL = "postgresql://USER:PASSWORD@HOST/DBNAME?sslmode=require"
SEED_DEMO_DATA = "false"
GEMINI_API_KEY = "your_gemini_api_key"
GEMINI_MODEL = "your_supported_gemini_model"
```

5. Redeploy or restart the Streamlit app. `create_database()` creates or upgrades the application schema on startup.

Never commit a real `.env` or `.streamlit/secrets.toml` file.

## Important migration note

This database layer creates and upgrades schemas; it does **not** copy existing rows from a local `support.db` file into Neon. Data migration will need a separate, deliberate export/import step. That is intentional: local demo records should not be mistaken for real customer data.

## Current schema foundation

The first database milestone establishes these tables:

- `schema_migrations`: applied schema version tracking.
- `staff_users`: individual admin and support-agent accounts, including password-hash storage and role flags.
- `conversations`: existing message/response records plus anonymous session IDs and expiry timestamps.
- `orders`: order lookup records.
- `tickets`: support requests plus assignment and resolution/expiry fields.
- `products`: product catalog records for the next implementation milestone.

FAQ vector storage and the pgvector extension will be added with the RAG integration milestone, after confirming the embedding dimensions and retrieval implementation.

## Retention

Conversation rows are assigned a 90-day expiry timestamp when saved. Resolved support tickets are assigned an expiry timestamp 365 days after resolution. `purge_expired_data()` deletes records whose expiry timestamps have passed. A scheduled invocation of this cleanup function must be configured before treating automatic retention as operational in a hosted environment.

## Tests

Run the database-layer tests without calling Gemini or Neon:

```bash
python -m unittest tests.test_database_layer -v
```

The PostgreSQL connection path requires the `psycopg` driver and a valid `DATABASE_URL`; its live connectivity is not tested by the local SQLite test suite.
