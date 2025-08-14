# InfraModAI Backend

Cloud Platform Modernization - Intelligent AI Platform Backend

## Overview

InfraModAI is an intelligent, multi-agent AI platform that automates infrastructure discovery and cloud modernization planning. This backend provides a robust FastAPI-based API with Google SSO authentication, role-based access control, and comprehensive infrastructure analysis capabilities.

## Features

### ✅ Implemented (Phase 1)
- **Complete FastAPI Backend Structure**
- **Google SSO Authentication** with JWT tokens
- **Role-Based Access Control** (Admin, Operator, Viewer)
- **Refresh Token Rotation** for enhanced security
- **Database Models** for all entities (PostgreSQL)
- **Alembic Database Migrations**
- **CORS & Security Headers**
- **Rate Limiting** on authentication endpoints
- **Comprehensive Error Handling**
- **API Documentation** (Swagger/ReDoc)
- **Basic Test Structure**

### 🚧 Planned (Future Phases)
- Cloud Provider Integration (AWS, GCP, Azure)
- File Upload & Processing (CSV/Excel)
- AI Agent Orchestration (LangGraph)
- Real-time Analysis Execution
- Report Generation (PDF/Excel)
- WebSocket Notifications

## Architecture

```
backend/
├── app/
│   ├── __init__.py
│   ├── main.py                 # FastAPI application
│   ├── config.py              # Configuration management
│   ├── auth/                  # Authentication system
│   │   ├── jwt.py            # JWT token handling
│   │   ├── oauth.py          # Google OAuth2
│   │   └── models.py         # Auth Pydantic models
│   ├── api/v1/               # API endpoints
│   │   ├── endpoints/
│   │   │   ├── auth.py       # Authentication endpoints
│   │   │   ├── analysis.py   # Analysis management
│   │   │   ├── agents.py     # AI agents
│   │   │   └── dashboard.py  # Dashboard metrics
│   │   └── deps.py           # Dependencies
│   ├── core/                 # Core functionality
│   │   ├── database.py       # Database configuration
│   │   └── security.py       # Security utilities
│   ├── models/               # SQLAlchemy models
│   │   ├── user.py          # User models
│   │   ├── analysis.py      # Analysis models
│   │   ├── agent.py         # Agent & cloud models
│   │   └── report.py        # Report models
│   └── services/            # Business logic
│       ├── cloud_analyzer.py
│       └── ai_agents.py
├── alembic/                 # Database migrations
├── tests/                   # Test suite
├── requirements.txt
├── .env.example
└── README.md
```

## API Endpoints

### Authentication
- `POST /api/v1/auth/google/login` - Google SSO login
- `POST /api/v1/auth/refresh` - Refresh access token  
- `POST /api/v1/auth/logout` - Logout user
- `GET /api/v1/auth/me` - Get current user info

### Analysis Management
- `GET /api/v1/analyses` - List analyses (with filtering/pagination)
- `POST /api/v1/analyses` - Create analysis
- `GET /api/v1/analyses/{id}` - Get analysis details
- `PUT /api/v1/analyses/{id}` - Update analysis
- `DELETE /api/v1/analyses/{id}` - Delete analysis
- `POST /api/v1/analyses/{id}/start` - Start analysis
- `GET /api/v1/analyses/{id}/status` - Get analysis status

### AI Agents
- `GET /api/v1/agents` - List available agents
- `GET /api/v1/agents/{id}` - Get agent details

### Dashboard
- `GET /api/v1/dashboard/metrics` - Get dashboard metrics

## Setup Instructions

### Prerequisites
- Python 3.11+
- PostgreSQL 12+
- Google Cloud Project (for OAuth)

### 1. Clone Repository
```bash
cd backend
```

### 2. Create Virtual Environment
```bash
python -m venv venv
source venv/bin/activate  # On Windows: venv\\Scripts\\activate
```

### 3. Install Dependencies
```bash
pip install -r requirements.txt
```

### 4. Configure Environment
```bash
cp .env.example .env
```

Edit `.env` file with your configurations:
- Database URL
- Google OAuth credentials
- JWT secret key
- Frontend URL

### 5. Set Up Database
```bash
# Create database
createdb inframodai

# Run migrations
alembic upgrade head
```

### 6. Run Development Server
```bash
uvicorn app.main:app --host 0.0.0.0 --port 8000 --reload
```

### 7. Access API Documentation
- Swagger UI: http://localhost:8000/docs
- ReDoc: http://localhost:8000/redoc

## Database Schema

### Users Table
Stores user authentication and profile information with Google SSO integration.

### Analyses Table  
Manages infrastructure analysis projects with configuration and status tracking.

### Cloud Credentials Table
Securely stores encrypted cloud provider credentials.

### Other Tables
- `uploaded_files` - File upload tracking
- `agents` - AI agent configurations
- `analysis_agents` - Agent-analysis relationships
- `analysis_jobs` - Job execution tracking
- `workflow_logs` - Workflow execution logs
- `reports` - Generated reports
- `notifications` - User notifications
- `templates` - Analysis templates
- `user_sessions` - Session management

## Authentication Flow

1. **Frontend** sends Google ID token to `/auth/google/login`
2. **Backend** verifies token with Google's servers
3. **Backend** creates/updates user record
4. **Backend** generates JWT access token (15 min) & refresh token (30 days)
5. **Backend** returns tokens + user info, sets refresh token as httpOnly cookie
6. **Frontend** uses access token for API calls
7. **Frontend** refreshes tokens using `/auth/refresh` endpoint

## Security Features

- **JWT Tokens** with short expiration (15 min access, 30 day refresh)
- **Refresh Token Rotation** (single-use tokens)
- **httpOnly Cookies** for refresh tokens
- **Rate Limiting** on auth endpoints (10 req/min)
- **Security Headers** (OWASP recommendations)
- **Role-Based Access Control** (Admin/Operator/Viewer)
- **Encrypted Cloud Credentials** storage
- **CORS** protection

## Error Handling

Standardized error codes:
- `AUTH001` - Invalid/expired token
- `AUTH002` - Google auth failed  
- `AUTH003` - Insufficient permissions
- `VAL001` - Invalid input format
- `RES001` - Resource not found

## Testing

```bash
# Run tests
pytest

# Run with coverage
pytest --cov=app tests/
```

## Development Scripts

```bash
# Create new migration
alembic revision --autogenerate -m "description"

# Apply migrations
alembic upgrade head

# Downgrade migrations  
alembic downgrade -1

# Reset database
alembic downgrade base
alembic upgrade head
```

## Deployment

### Google Cloud Run
The application is designed for deployment on Google Cloud Run:

```bash
# Build container
docker build -t gcr.io/your-project/inframodai-backend .

# Deploy to Cloud Run
gcloud run deploy inframodai-backend \
  --image gcr.io/your-project/inframodai-backend \
  --platform managed \
  --region us-central1 \
  --allow-unauthenticated
```

### Environment Variables
Production environment requires:
- `DATABASE_URL` - PostgreSQL connection string
- `GOOGLE_CLIENT_ID` - Google OAuth client ID
- `GOOGLE_CLIENT_SECRET` - Google OAuth client secret  
- `JWT_SECRET_KEY` - Strong random key for JWT signing
- `FRONTEND_URL` - Frontend application URL
- `ENCRYPTION_KEY` - 32-byte key for credential encryption

## Contributing

1. Follow existing code structure and patterns
2. Add comprehensive tests for new features
3. Update API documentation
4. Run linting: `black app/ && isort app/`
5. Ensure all tests pass: `pytest`

## License

[Your License Here]