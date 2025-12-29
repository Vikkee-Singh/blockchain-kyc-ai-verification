#!/bin/bash
#
# Startup script for KYC Verification API
# Usage: 
#   ./start.sh local     # Start with local configuration
#   ./start.sh dev       # Start with development configuration  
#   ./start.sh prod      # Start with production configuration
#

set -e

# Colors for output
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
BLUE='\033[0;34m'
NC='\033[0m' # No Color

# Function to print colored output
print_info() {
    echo -e "${BLUE}ℹ️  $1${NC}"
}

print_success() {
    echo -e "${GREEN}✅ $1${NC}"
}

print_warning() {
    echo -e "${YELLOW}⚠️  $1${NC}"
}

print_error() {
    echo -e "${RED}❌ $1${NC}"
}

# Get environment argument
ENVIRONMENT=${1:-local}

# Validate environment
case "$ENVIRONMENT" in
    "local"|"l")
        ENV_NAME="local"
        CONFIG_FILE="config/local.yaml"
        ;;
    "development"|"dev"|"d")
        ENV_NAME="development"
        CONFIG_FILE="config/development.yaml"
        ;;
    "production"|"prod"|"p")
        ENV_NAME="production"
        CONFIG_FILE="config/production.yaml"
        ;;
    *)
        print_error "Invalid environment: $ENVIRONMENT"
        echo "Valid options: local, development, production"
        exit 1
        ;;
esac

print_info "Starting KYC Verification API"
print_info "Environment: $ENV_NAME"
print_info "Config file: $CONFIG_FILE"

# Check if config file exists
if [ ! -f "$CONFIG_FILE" ]; then
    print_error "Configuration file not found: $CONFIG_FILE"
    exit 1
fi

print_success "Configuration file found: $CONFIG_FILE"

# Check Python dependencies
print_info "Checking Python dependencies..."

if ! python3 -c "import flask, flask_cors, yaml" 2>/dev/null; then
    print_warning "Some Python dependencies are missing"
    print_info "Installing basic dependencies..."
    pip3 install flask flask-cors pyyaml
fi

# Determine which server to start based on environment and dependencies
if [ "$ENV_NAME" = "local" ]; then
    print_info "Starting simple server for local development"
    python3 simple_server.py "$ENV_NAME"
elif python3 -c "import sqlalchemy, flask_jwt_extended, redis, cv2" 2>/dev/null; then
    print_success "Full dependencies available - starting complete API server"
    python3 src/api/app.py "$ENV_NAME"
else
    print_warning "Full dependencies not available - starting simple server"
    print_info "For full functionality, install: pip install -r requirements.txt"
    python3 simple_server.py "$ENV_NAME"
fi