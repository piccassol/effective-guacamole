# ARK FastAPI Template

Production-ready FastAPI boilerplate with async patterns, JWT auth, rate limiting, and clean architecture.

## Features

- **Async-first** — Full async/await support with asyncpg and aioredis
- **JWT Authentication** — Access + refresh token flow with secure defaults
- **Rate Limiting** — Redis-backed rate limiting middleware
- **Database** — SQLAlchemy 2.0 async with Alembic migrations
- **Validation** — Pydantic v2 for request/response schemas
- **Testing** — pytest-asyncio setup with fixtures
- **Docker** — Multi-stage Dockerfile for minimal production images
- **CI/CD** — GitHub Actions workflow included

## Quick Start

```bash
# Clone and setup
git clone https://github.com/piccassol/ark-fastapi-template.git
cd ark-fastapi-template

# Create virtual environment
python -m venv venv
source venv/bin/activate  # or `venv\Scripts\activate` on Windows

# Install dependencies
pip install -r requirements.txt

# Copy environment file
cp .env.example .env

# Run database migrations
alembic upgrade head

# Start development server
uvicorn app.main:app --reload
```

## Project Structure

```
ark-fastapi-template/
├── app/
│   ├── api/
│   │   └── v1/
│   │       ├── endpoints/
│   │       │   ├── auth.py
│   │       │   └── users.py
│   │       ├── deps.py
│   │       └── __init__.py
│   ├── core/
│   │   ├── config.py
│   │   ├── security.py
│   │   └── middleware.py
│   ├── db/
│   │   ├── session.py
│   │   └── base.py
│   ├── models/
│   │   └── user.py
│   ├── schemas/
│   │   └── user.py
│   ├── services/
│   │   └── user.py
│   └── main.py
├── alembic/
├── tests/
├── docker-compose.yml
├── Dockerfile
├── requirements.txt
└── .env.example
```

## API Documentation

Once running, visit:
- Swagger UI: `http://localhost:8000/api/v1/docs`
- ReDoc: `http://localhost:8000/api/v1/redoc`

## Environment Variables

| Variable | Description | Default |
|----------|-------------|---------|
| `DATABASE_URL` | PostgreSQL connection string | - |
| `REDIS_URL` | Redis connection string | - |
| `SECRET_KEY` | JWT signing key | - |
| `CORS_ORIGINS` | Allowed origins (comma-separated) | `http://localhost:3000` |
| `RATE_LIMIT_RPM` | Requests per minute | `60` |

## Docker

```bash
# Development
docker-compose up -d

# Production build
docker build -t ark-api:latest .
docker run -p 8000:8000 ark-api:latest
```

## Testing

```bash
# Run all tests
pytest

# With coverage
pytest --cov=app --cov-report=html
```

## License

MIT — Use freely for your own projects.

---

Built by [Noah Michél](https://github.com/piccassol) @ [ARK Technologies](https://arktechnologies.ai)
