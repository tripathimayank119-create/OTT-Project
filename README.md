# OTT Content Aggregator API

A high-performance asynchronous OTT Content Aggregator API built with FastAPI, PostgreSQL, Redis, and SQLAlchemy. It provides a RESTful API for managing titles (movies/TV shows), genres, platforms, and user authentication across multiple streaming platforms.

## Project Structure

```
OTT-Project/
├── app/                    # Source code
│   ├── main.py            # FastAPI application entry point
│   ├── core/              # Core configuration and security
│   ├── api/               # API routes and endpoints
│   ├── models/            # SQLAlchemy ORM models
│   ├── schemas/           # Pydantic v2 models for request/response
│   ├── services/          # Business logic layer
│   ├── repositories/      # Data access layer
│   ├── integrations/      # External OTT platform providers
│   ├── middleware/         # Request ID and logging middleware
│   └── workers/           # Celery app and background tasks
├── tests/                 # pytest test suite (45 tests)
├── migrations/            # Alembic database migrations
├── frontend/              # React SPA (served by FastAPI)
├── docs/                  # Documentation
├── .env.example           # Environment variable examples
├── requirements.txt       # Python dependencies
├── pyproject.toml         # Project configuration
├── Dockerfile             # Container configuration
├── docker-compose.yml     # Local multi-service stack
└── render.yaml            # Render deployment config
```

## Technology Stack

- **Framework**: FastAPI (Python 3.12+)
- **Database**: PostgreSQL (async via asyncpg), SQLite for tests
- **ORM**: SQLAlchemy 2.0 (async)
- **Validation**: Pydantic v2
- **Authentication**: JWT (PyJWT) with Argon2 password hashing, refresh-token rotation
- **Caching**: Redis (with circuit breaker)
- **Background tasks**: Celery (with in-process fallback)
- **HTTP Client**: httpx
- **Testing**: pytest, httpx

## Installation

### Prerequisites

- Python 3.12 or higher
- PostgreSQL database
- Redis server

### Local Setup

1. **Clone the repository**
   ```bash
   git clone https://github.com/tripathimayank119-create/OTT-Project.git
   cd OTT-Project
   ```

2. **Create a virtual environment**
   ```bash
   python -m venv venv
   source venv/bin/activate  # On Windows: venv\Scripts\activate
   ```

3. **Install dependencies**
   ```bash
   pip install -r requirements.txt
   ```

4. **Configure environment variables**
   ```bash
   cp .env.example .env
   # Edit .env with your specific settings
   ```

5. **Start PostgreSQL and Redis**
   - PostgreSQL: `postgres -D /usr/local/var/postgres` (or start via your preferred method)
   - Redis: `redis-server` (or start via your preferred method)

6. **Run the application**
   ```bash
   uvicorn app.main:app --reload
   ```

   The API will be available at `http://127.0.0.1:8000`
   - Swagger UI: `http://127.0.0.1:8000/docs`
   - ReDoc: `http://127.0.0.1:8000/redoc`

## Environment Variables

Copy `.env.example` to `.env` and configure the following:

| Variable | Default | Description |
|---|---|---|
| `DATABASE_URL` | `postgresql+asyncpg://postgres:postgres@localhost/ott_aggregator` | PostgreSQL connection string |
| `REDIS_URL` | `redis://localhost:6379/0` | Redis connection string |
| `SECRET_KEY` | `change-this-secret-key-in-production` | JWT secret key (must change for production) |
| `ALGORITHM` | `HS256` | JWT algorithm |
| `ACCESS_TOKEN_EXPIRE_MINUTES` | `30` | Access token expiration in minutes |
| `ENV` | `development` | Environment name |
| `DEBUG` | `True` | Debug mode |

## API Endpoints

### Authentication (`/api/v1/auth`)

| Method | Endpoint | Description | Example |
|---|---|---|---|
| `POST` | `/register` | Register a new user | `curl -X POST http://127.0.0.1:8000/api/v1/auth/register -H "Content-Type: application/json" -d '{"email": "user@example.com", "password": "password123"}'` |
| `POST` | `/login` | Login and receive JWT token | `curl -X POST http://127.0.0.1:8000/api/v1/auth/login -H "Content-Type: application/json" -d '{"email": "user@example.com", "password": "password123"}'` |

### Users (`/api/v1/users`)

| Method | Endpoint | Description | Example |
|---|---|---|---|
| `GET` | `/me` | Get current user profile (requires auth) | `curl -X GET http://127.0.0.1:8000/api/v1/users/me -H "Authorization: Bearer <token>"` |

### Titles (`/api/v1/titles`)

| Method | Endpoint | Description | Example |
|---|---|---|---|
| `POST` | `/` | Create a new title | `curl -X POST http://127.0.0.1:8000/api/v1/titles -H "Content-Type: application/json" -H "Authorization: Bearer <token>" -d '{"title": "Stranger Things", "release_year": 2016, "rating": 8.7, "genre_ids": [1, 2], "platform_ids": [1]}'` |
| `GET` | `/` | List all titles with pagination | `curl -X GET "http://127.0.0.1:8000/api/v1/titles?skip=0&limit=10" -H "Authorization: Bearer <token>"` |
| `GET` | `/{title_id}` | Get a title by ID | `curl -X GET http://127.0.0.1:8000/api/v1/titles/1 -H "Authorization: Bearer <token>"` |

### Genres (`/api/v1/genres`)

| Method | Endpoint | Description |
|---|---|---|
| `GET` | `/` | List all genres |

### Platforms (`/api/v1/platforms`)

| Method | Endpoint | Description |
|---|---|---|
| `GET` | `/` | List all platforms |

### Search (`/api/v1/search`)

| Method | Endpoint | Description | Example |
|---|---|---|---|
| `GET` | `/` | Search titles with filters | `curl "http://127.0.0.1:8000/api/v1/search?query=Stranger&genre_id=1&rating_min=8.0"` |

### Sync (`/api/v1/sync`)

| Method | Endpoint | Description | Example |
|---|---|---|---|
| `POST` | `/start` | Start background OTT data synchronization | `curl -X POST http://127.0.0.1:8000/api/v1/sync/start` |

## Testing

Run the test suite:
```bash
pytest
```

All 43 tests pass, covering:
- **Unit tests**: auth_service, cache_service, catalog_service, dependencies, pagination, search_service
- **Integration tests**: auth endpoints, title endpoints, search endpoints, user endpoints

### Testing New Features

```bash
# Run specific test file
pytest tests/unit/test_auth_service.py -v

# Run integration tests only
pytest tests/integration/ -v

# Run with verbose output
pytest -v --tb=short
```

## PostgreSQL Configuration

### Local Development

```bash
# Start PostgreSQL
postgres -D /usr/local/var/postgres

# Create the database
createdb ott_aggregator

# Verify connection
psql -U postgres -d ott_aggregator -c "\dt"
```

### Docker Development

```bash
docker-compose up -d db redis
# Then access the app via the network
```

## Virtual Environment Setup

### Option 1: Built-in venv

```bash
python -m venv venv
# Activate:
# Linux/macOS: source venv/bin/activate
# Windows: venv\Scripts\activate
pip install -r requirements.txt
```

### Option 2: Conda

```bash
conda create -n ott-aggregator python=3.12 -y
conda activate ott-aggregator
pip install -r requirements.txt
```

### Option 3: pipenv

```bash
pipenv install --py 3.12
pipenv shell
```

## API Documentation

- **Swagger UI**: `http://127.0.0.1:8000/docs` - Interactive API documentation with try-out feature
- **ReDoc**: `http://127.0.0.1:8000/redoc` - Alternative API documentation format
- All endpoints are auto-documented by FastAPI using Pydantic schema models