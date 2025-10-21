#!/bin/bash

# Setup script for Blockchain KYC AI Verification System
# This script sets up the development environment

set -e

echo "🚀 Setting up Blockchain KYC AI Verification System..."

# Colors for output
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
BLUE='\033[0;34m'
NC='\033[0m' # No Color

# Function to print colored output
print_status() {
    echo -e "${BLUE}[INFO]${NC} $1"
}

print_success() {
    echo -e "${GREEN}[SUCCESS]${NC} $1"
}

print_warning() {
    echo -e "${YELLOW}[WARNING]${NC} $1"
}

print_error() {
    echo -e "${RED}[ERROR]${NC} $1"
}

# Check if Python 3.9+ is installed
check_python() {
    print_status "Checking Python installation..."
    
    if command -v python3 &> /dev/null; then
        PYTHON_VERSION=$(python3 -c 'import sys; print(".".join(map(str, sys.version_info[:2])))')
        REQUIRED_VERSION="3.9"
        
        if python3 -c "import sys; exit(0 if sys.version_info >= (3, 9) else 1)"; then
            print_success "Python $PYTHON_VERSION found"
        else
            print_error "Python 3.9+ is required. Found version: $PYTHON_VERSION"
            exit 1
        fi
    else
        print_error "Python 3 is not installed"
        exit 1
    fi
}

# Check if Node.js is installed
check_nodejs() {
    print_status "Checking Node.js installation..."
    
    if command -v node &> /dev/null; then
        NODE_VERSION=$(node --version)
        print_success "Node.js $NODE_VERSION found"
    else
        print_warning "Node.js not found. Install Node.js 16+ for frontend development"
    fi
}

# Check if Docker is installed
check_docker() {
    print_status "Checking Docker installation..."
    
    if command -v docker &> /dev/null; then
        DOCKER_VERSION=$(docker --version)
        print_success "Docker found: $DOCKER_VERSION"
        
        if command -v docker-compose &> /dev/null || docker compose version &> /dev/null; then
            print_success "Docker Compose found"
        else
            print_error "Docker Compose is required"
            exit 1
        fi
    else
        print_error "Docker is required for running the full system"
        exit 1
    fi
}

# Create virtual environment
setup_python_env() {
    print_status "Setting up Python virtual environment..."
    
    if [ ! -d "venv" ]; then
        python3 -m venv venv
        print_success "Virtual environment created"
    else
        print_warning "Virtual environment already exists"
    fi
    
    # Activate virtual environment
    source venv/bin/activate
    
    # Upgrade pip
    python -m pip install --upgrade pip
    
    print_success "Virtual environment activated"
}

# Install Python dependencies
install_python_deps() {
    print_status "Installing Python dependencies..."
    
    # Make sure we're in the virtual environment
    if [[ "$VIRTUAL_ENV" == "" ]]; then
        source venv/bin/activate
    fi
    
    # Install requirements
    pip install -r requirements.txt
    
    print_success "Python dependencies installed"
}

# Install system dependencies for computer vision
install_system_deps() {
    print_status "Installing system dependencies..."
    
    if [[ "$OSTYPE" == "darwin"* ]]; then
        # macOS
        if command -v brew &> /dev/null; then
            print_status "Installing dependencies via Homebrew..."
            brew install tesseract
            brew install poppler
            print_success "System dependencies installed via Homebrew"
        else
            print_warning "Homebrew not found. Please install Tesseract OCR manually"
            print_warning "Visit: https://github.com/tesseract-ocr/tesseract"
        fi
    elif [[ "$OSTYPE" == "linux-gnu"* ]]; then
        # Linux
        if command -v apt-get &> /dev/null; then
            print_status "Installing dependencies via apt..."
            sudo apt-get update
            sudo apt-get install -y tesseract-ocr libtesseract-dev poppler-utils
            print_success "System dependencies installed via apt"
        elif command -v yum &> /dev/null; then
            print_status "Installing dependencies via yum..."
            sudo yum install -y tesseract poppler-utils
            print_success "System dependencies installed via yum"
        else
            print_warning "Package manager not found. Please install Tesseract OCR manually"
        fi
    else
        print_warning "OS not recognized. Please install Tesseract OCR manually"
    fi
}

# Create necessary directories
create_directories() {
    print_status "Creating project directories..."
    
    directories=(
        "data/uploads"
        "data/processed"
        "data/sample_documents"
        "data/test_datasets"
        "logs"
        "models"
        "src/ai_verification/models"
        "src/blockchain/abis"
        "config"
    )
    
    for dir in "${directories[@]}"; do
        mkdir -p "$dir"
    done
    
    print_success "Project directories created"
}

# Create configuration files
create_config_files() {
    print_status "Creating configuration files..."
    
    # Create blockchain configuration
    cat > config/blockchain_config.json << EOF
{
  "rpc_url": "http://localhost:8545",
  "chain_id": 1337,
  "gas_limit": 6721975,
  "gas_price": 20000000000,
  "contracts": {
    "kyc_registry": {
      "address": "",
      "abi_path": "src/blockchain/abis/KYCRegistry.json"
    },
    "document_verification": {
      "address": "",
      "abi_path": "src/blockchain/abis/DocumentVerification.json"
    }
  }
}
EOF

    # Create development configuration
    cat > config/development.yaml << EOF
# Development Configuration
database:
  url: postgresql://kyc_user:kyc_password@localhost:5432/kyc_verification
  
redis:
  url: redis://localhost:6379
  
ipfs:
  url: http://localhost:5001
  
blockchain:
  config_file: config/blockchain_config.json
  
ai:
  models_path: models/
  ocr_language: eng
  confidence_threshold: 70
  
api:
  host: 0.0.0.0
  port: 8000
  debug: true
  
logging:
  level: INFO
  file: logs/app.log
EOF

    # Create production configuration template
    cat > config/production.yaml << EOF
# Production Configuration Template
# Copy this file and update with production values

database:
  url: postgresql://user:password@db_host:5432/kyc_verification
  
redis:
  url: redis://redis_host:6379
  
ipfs:
  url: http://ipfs_host:5001
  
blockchain:
  config_file: config/blockchain_config.json
  
ai:
  models_path: models/
  ocr_language: eng
  confidence_threshold: 80
  
api:
  host: 0.0.0.0
  port: 8000
  debug: false
  
logging:
  level: WARNING
  file: logs/app.log
  
security:
  jwt_secret: "CHANGE_THIS_SECRET_KEY"
  cors_origins: ["https://yourdomain.com"]
EOF

    # Create environment file template
    cat > .env.example << EOF
# Environment Variables Template
# Copy this file to .env and update with your values

# Database
DATABASE_URL=postgresql://kyc_user:kyc_password@localhost:5432/kyc_verification

# Redis
REDIS_URL=redis://localhost:6379

# Blockchain
BLOCKCHAIN_URL=http://localhost:8545
BLOCKCHAIN_PRIVATE_KEY=your_private_key_here

# IPFS
IPFS_URL=http://localhost:5001

# JWT
JWT_SECRET_KEY=your_secret_key_here
JWT_ALGORITHM=HS256

# AI Service
AI_MODEL_PATH=./models/
OCR_LANGUAGE=eng

# API
API_HOST=0.0.0.0
API_PORT=8000
DEBUG=true

# Logging
LOG_LEVEL=INFO
LOG_FILE=logs/app.log
EOF

    print_success "Configuration files created"
}

# Initialize git hooks (if in git repo)
setup_git_hooks() {
    if [ -d ".git" ]; then
        print_status "Setting up git hooks..."
        
        # Create pre-commit hook for code formatting
        cat > .git/hooks/pre-commit << 'EOF'
#!/bin/bash
# Pre-commit hook for code formatting

echo "Running pre-commit checks..."

# Check if black is available
if command -v black &> /dev/null; then
    echo "Formatting Python code with black..."
    black --check src/ tests/ || {
        echo "Code formatting issues found. Run 'black src/ tests/' to fix."
        exit 1
    }
fi

# Check if flake8 is available
if command -v flake8 &> /dev/null; then
    echo "Running flake8 linter..."
    flake8 src/ tests/ || {
        echo "Linting issues found. Please fix before committing."
        exit 1
    }
fi

echo "Pre-commit checks passed!"
EOF

        chmod +x .git/hooks/pre-commit
        print_success "Git hooks configured"
    fi
}

# Generate sample data
generate_sample_data() {
    print_status "Generating sample data..."
    
    # Create sample document for testing
    python3 << 'EOF'
import cv2
import numpy as np
from pathlib import Path

# Create sample passport image
img = np.ones((600, 800, 3), dtype=np.uint8) * 255

# Add border
cv2.rectangle(img, (20, 20), (780, 580), (0, 0, 0), 3)

# Add title
cv2.putText(img, 'PASSPORT', (300, 80), cv2.FONT_HERSHEY_SIMPLEX, 2, (0, 0, 0), 3)

# Add sample text
texts = [
    ('UNITED STATES OF AMERICA', 250, 150),
    ('JOHN DOE', 100, 250),
    ('PASSPORT NO: 123456789', 100, 300),
    ('DATE OF BIRTH: 01/01/1990', 100, 350),
    ('PLACE OF BIRTH: NEW YORK, USA', 100, 400),
    ('DATE OF ISSUE: 01/01/2020', 100, 450),
    ('DATE OF EXPIRY: 01/01/2030', 100, 500)
]

for text, x, y in texts:
    cv2.putText(img, text, (x, y), cv2.FONT_HERSHEY_SIMPLEX, 0.8, (0, 0, 0), 2)

# Add photo placeholder
cv2.rectangle(img, (500, 200), (650, 400), (200, 200, 200), -1)
cv2.putText(img, 'PHOTO', (530, 310), cv2.FONT_HERSHEY_SIMPLEX, 1, (0, 0, 0), 2)

# Save sample document
Path('data/sample_documents').mkdir(parents=True, exist_ok=True)
cv2.imwrite('data/sample_documents/sample_passport.png', img)

print("Sample passport image created")
EOF

    print_success "Sample data generated"
}

# Check prerequisites
check_prerequisites() {
    print_status "Checking prerequisites..."
    check_python
    check_nodejs
    check_docker
    print_success "Prerequisites check completed"
}

# Main setup function
main() {
    echo "🔧 Blockchain KYC AI Verification System Setup"
    echo "=============================================="
    
    check_prerequisites
    create_directories
    setup_python_env
    install_system_deps
    install_python_deps
    create_config_files
    setup_git_hooks
    generate_sample_data
    
    echo ""
    echo "✅ Setup completed successfully!"
    echo ""
    echo "Next steps:"
    echo "1. Copy .env.example to .env and update with your configuration"
    echo "2. Start the services: docker-compose up -d"
    echo "3. Deploy smart contracts: python scripts/deploy_contracts.py"
    echo "4. Run tests: ./scripts/run_tests.sh"
    echo ""
    echo "For more information, see the README.md file."
}

# Run main function
main "$@"