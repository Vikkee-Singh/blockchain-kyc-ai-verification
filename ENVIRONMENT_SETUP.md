# Environment Configuration Guide

This guide explains how to run the KYC Verification API with different environment configurations.

## 🌍 Available Environments

### 1. **Local** (`local`)
- **Purpose**: Local development with minimal dependencies
- **Database**: SQLite (no external database required)
- **Port**: 3001
- **Features**: Simple setup, fast development iteration

### 2. **Development** (`development`)
- **Purpose**: Development with full services (Docker)
- **Database**: PostgreSQL
- **Port**: 8000
- **Features**: Full stack with Redis, IPFS, blockchain simulation

### 3. **Production** (`production`)
- **Purpose**: Production deployment
- **Database**: PostgreSQL with connection pooling
- **Port**: 8000 (configurable)
- **Features**: Security hardening, monitoring, scalability

## 🚀 Quick Start

### Option 1: Using Start Script (Recommended)

```bash
# Local development (SQLite, port 3001)
./start.sh local

# Development with Docker services
./start.sh dev

# Production deployment
./start.sh prod
```

### Option 2: Direct Python Execution

```bash
# Local
python3 simple_server.py local

# Development 
python3 src/api/app.py development

# Production
python3 src/api/app.py production
```

### Option 3: Docker Compose

```bash
# Local development
docker-compose -f docker-compose.local.yml up

# Development with full services
docker-compose -f docker-compose.yml up

# Production deployment
docker-compose -f docker-compose.production.yml up -d
```

## ⚙️ Configuration Files

| Environment | Config File | Description |
|-------------|-------------|-------------|
| `local` | `config/local.yaml` | SQLite, minimal setup, port 3001 |
| `development` | `config/development.yaml` | PostgreSQL, Docker services, port 8000 |
| `production` | `config/production.yaml` | Production-ready, security hardened |

## 🔧 Environment Variables

### Local Development (`.env.local`)
```bash
FLASK_ENV=local
PORT=3001
REACT_APP_API_URL=http://localhost:3001/api/v1
```

### Production (`.env.production`)
```bash
FLASK_ENV=production
JWT_SECRET_KEY=your_secure_jwt_secret
POSTGRES_PASSWORD=your_secure_password
# ... see .env.production for complete list
```

## 📊 Environment Comparison

| Feature | Local | Development | Production |
|---------|--------|-------------|------------|
| **Database** | SQLite | PostgreSQL | PostgreSQL |
| **Port** | 3001 | 8000 | 8000 |
| **Debug** | ON | ON | OFF |
| **CORS** | Permissive | Permissive | Restricted |
| **Security** | Basic | Basic | Hardened |
| **Dependencies** | Minimal | Full | Full |
| **Docker** | Optional | Required | Required |

## 🛠️ Setup Instructions

### 1. Local Development Setup

```bash
# Clone repository
git clone <repository-url>
cd blockchain-kyc-ai-verification

# Install minimal dependencies
pip3 install flask flask-cors pyyaml

# Start local server
./start.sh local
```

**Access:**
- Backend: http://localhost:3001
- Frontend: http://localhost:3000

### 2. Development Setup

```bash
# Install full dependencies
pip install -r requirements.txt

# Start with Docker (includes PostgreSQL, Redis, IPFS)
docker-compose up -d

# Or start without Docker
./start.sh dev
```

**Access:**
- Backend: http://localhost:8000
- Frontend: http://localhost:3000
- Database: PostgreSQL at localhost:5432

### 3. Production Setup

```bash
# Copy and configure environment variables
cp .env.production .env
# Edit .env with your production values

# Start production services
docker-compose -f docker-compose.production.yml up -d

# Or configure manually and run
./start.sh prod
```

## 🔍 Troubleshooting

### Common Issues

1. **Port already in use**
   ```bash
   # Check what's using the port
   lsof -i :3001
   
   # Use different port
   PORT=3002 ./start.sh local
   ```

2. **Database connection error**
   ```bash
   # For development, ensure PostgreSQL is running
   docker-compose up postgres -d
   
   # For local, database is created automatically (SQLite)
   ```

3. **CORS errors**
   - Check `cors_origins` in config file
   - Ensure frontend URL matches CORS configuration

### Environment Detection

The application detects environment in this order:
1. Command line argument: `python app.py local`
2. `FLASK_ENV` environment variable
3. `ENV` environment variable  
4. Default: `development`

## 📝 Development Workflow

### Local Development (Recommended for quick iteration)
```bash
# Terminal 1: Start backend
./start.sh local

# Terminal 2: Start frontend
cd src/frontend
npm start

# Access app at http://localhost:3000
```

### Full Development (With all services)
```bash
# Start all services
docker-compose up -d

# Access app at http://localhost:3000
# Backend at http://localhost:8000
```

## 🔐 Security Notes

### Local/Development
- Uses weak secrets (fine for development)
- Debug mode enabled
- Permissive CORS
- Basic logging

### Production
- **MUST** change all default secrets
- Debug mode disabled
- Restricted CORS
- Comprehensive logging
- Security headers enabled

## 📦 Dependencies by Environment

### Local
- flask
- flask-cors
- pyyaml

### Development/Production
- All requirements from `requirements.txt`
- PostgreSQL
- Redis
- Optional: IPFS, Blockchain services

## 🌐 Frontend Environment Detection

The frontend automatically detects the environment and connects to:

- **Local**: `http://localhost:3001/api/v1`
- **Development**: `http://localhost:8000/api/v1`
- **Production**: `https://yourdomain.com/api/v1`

Override with: `REACT_APP_API_URL=http://custom-url/api/v1`

## 🎯 Next Steps

1. **Start with local** for quick development
2. **Move to development** when you need full features
3. **Deploy to production** with proper security configuration

For more details, see the main README.md file.