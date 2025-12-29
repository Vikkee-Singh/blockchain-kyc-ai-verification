#!/bin/bash

# PostgreSQL Setup Script for KYC Verification System
# This script sets up PostgreSQL and installs required Python dependencies

set -e  # Exit on any error

echo "╔═══════════════════════════════════════════════════════════════╗"
echo "║              KYC Verification PostgreSQL Setup               ║"
echo "║                                                               ║"
echo "║  This script will:                                            ║"
echo "║  1. Install PostgreSQL (if not already installed)            ║"
echo "║  2. Create database and user                                  ║"
echo "║  3. Install Python dependencies                               ║"
echo "║  4. Generate encryption keys                                  ║"
echo "║                                                               ║"
echo "╚═══════════════════════════════════════════════════════════════╝"
echo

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

# Check if running on macOS or Linux
if [[ "$OSTYPE" == "darwin"* ]]; then
    OS="macos"
elif [[ "$OSTYPE" == "linux-gnu"* ]]; then
    OS="linux"
else
    print_error "Unsupported operating system: $OSTYPE"
    exit 1
fi

print_status "Detected OS: $OS"

# Function to install PostgreSQL
install_postgresql() {
    print_status "Installing PostgreSQL..."
    
    if [[ "$OS" == "macos" ]]; then
        # Check if Homebrew is installed
        if ! command -v brew &> /dev/null; then
            print_error "Homebrew not found. Please install Homebrew first:"
            echo "  /bin/bash -c \"\$(curl -fsSL https://raw.githubusercontent.com/Homebrew/install/HEAD/install.sh)\""
            exit 1
        fi
        
        # Install PostgreSQL using Homebrew
        brew install postgresql@15
        
        # Start PostgreSQL service
        brew services start postgresql@15
        
        print_success "PostgreSQL installed and started using Homebrew"
        
    elif [[ "$OS" == "linux" ]]; then
        # Check if running on Ubuntu/Debian or CentOS/RHEL
        if command -v apt-get &> /dev/null; then
            # Ubuntu/Debian
            sudo apt-get update
            sudo apt-get install -y postgresql postgresql-contrib
            sudo systemctl start postgresql
            sudo systemctl enable postgresql
        elif command -v yum &> /dev/null; then
            # CentOS/RHEL
            sudo yum install -y postgresql-server postgresql-contrib
            sudo postgresql-setup initdb
            sudo systemctl start postgresql
            sudo systemctl enable postgresql
        else
            print_error "Unsupported Linux distribution"
            exit 1
        fi
        
        print_success "PostgreSQL installed and started"
    fi
}

# Function to check if PostgreSQL is running
check_postgresql() {
    print_status "Checking PostgreSQL status..."
    
    if command -v pg_isready &> /dev/null; then
        if pg_isready -q; then
            print_success "PostgreSQL is running"
            return 0
        else
            print_warning "PostgreSQL is installed but not running"
            return 1
        fi
    else
        print_warning "PostgreSQL is not installed"
        return 1
    fi
}

# Function to create database and user
setup_database() {
    print_status "Setting up database and user..."
    
    # Database configuration
    DB_NAME_LOCAL="kyc_verification_local"
    DB_NAME_DEV="kyc_verification_dev"
    DB_NAME_PROD="kyc_verification_prod"
    DB_USER="kyc_user"
    DB_PASSWORD="kyc_password"
    
    # Create user and databases
    if [[ "$OS" == "macos" ]]; then
        # On macOS with Homebrew, we can connect as the current user
        createuser -s "$DB_USER" 2>/dev/null || true
        psql -c "ALTER USER $DB_USER WITH PASSWORD '$DB_PASSWORD';" 2>/dev/null || true
        createdb -O "$DB_USER" "$DB_NAME_LOCAL" 2>/dev/null || true
        createdb -O "$DB_USER" "$DB_NAME_DEV" 2>/dev/null || true
        createdb -O "$DB_USER" "$DB_NAME_PROD" 2>/dev/null || true
    elif [[ "$OS" == "linux" ]]; then
        # On Linux, we need to use sudo to connect as postgres user
        sudo -u postgres psql -c "CREATE USER $DB_USER WITH PASSWORD '$DB_PASSWORD';" 2>/dev/null || true
        sudo -u postgres psql -c "ALTER USER $DB_USER CREATEDB;" 2>/dev/null || true
        sudo -u postgres createdb -O "$DB_USER" "$DB_NAME_LOCAL" 2>/dev/null || true
        sudo -u postgres createdb -O "$DB_USER" "$DB_NAME_DEV" 2>/dev/null || true
        sudo -u postgres createdb -O "$DB_USER" "$DB_NAME_PROD" 2>/dev/null || true
    fi
    
    print_success "Database and user created successfully"
    echo "  - User: $DB_USER"
    echo "  - Databases: $DB_NAME_LOCAL, $DB_NAME_DEV, $DB_NAME_PROD"
}

# Function to install Python dependencies
install_python_deps() {
    print_status "Installing Python dependencies..."
    
    # Check if requirements-postgres.txt exists
    if [[ ! -f "requirements-postgres.txt" ]]; then
        print_error "requirements-postgres.txt not found in current directory"
        exit 1
    fi
    
    # Install dependencies
    pip install -r requirements-postgres.txt
    
    print_success "Python dependencies installed successfully"
}

# Function to generate encryption keys
generate_keys() {
    print_status "Generating encryption keys..."
    
    # Generate Fernet encryption key
    python3 -c "
from cryptography.fernet import Fernet
import secrets

# Generate encryption key
encryption_key = Fernet.generate_key().decode()

# Generate secret keys
secret_key = secrets.token_urlsafe(32)
jwt_secret_key = secrets.token_urlsafe(32)

print('# Generated Security Keys for KYC Verification System')
print('# Add these to your environment variables or configuration files')
print('# DO NOT COMMIT THESE KEYS TO VERSION CONTROL')
print()
print(f'SECRET_KEY=\"{secret_key}\"')
print(f'JWT_SECRET_KEY=\"{jwt_secret_key}\"')
print(f'ENCRYPTION_KEY=\"{encryption_key}\"')
print()
print('# For local development, you can add these to your shell profile:')
print(f'export SECRET_KEY=\"{secret_key}\"')
print(f'export JWT_SECRET_KEY=\"{jwt_secret_key}\"')
print(f'export ENCRYPTION_KEY=\"{encryption_key}\"')
" > .env.example
    
    print_success "Encryption keys generated and saved to .env.example"
    print_warning "Please copy .env.example to .env and update your configuration"
}

# Function to test database connection
test_connection() {
    print_status "Testing database connection..."
    
    python3 -c "
import psycopg2
import sys

try:
    conn = psycopg2.connect(
        host='localhost',
        database='kyc_verification_local',
        user='kyc_user',
        password='kyc_password'
    )
    cursor = conn.cursor()
    cursor.execute('SELECT version();')
    version = cursor.fetchone()
    print(f'✓ Successfully connected to PostgreSQL: {version[0]}')
    cursor.close()
    conn.close()
except Exception as e:
    print(f'✗ Database connection failed: {e}')
    sys.exit(1)
"
    
    print_success "Database connection test passed"
}

# Main execution
main() {
    print_status "Starting PostgreSQL setup..."
    
    # Check if PostgreSQL is already running
    if ! check_postgresql; then
        install_postgresql
    fi
    
    # Setup database
    setup_database
    
    # Install Python dependencies
    install_python_deps
    
    # Generate encryption keys
    generate_keys
    
    # Test database connection
    test_connection
    
    echo
    print_success "PostgreSQL setup completed successfully!"
    echo
    echo "Next steps:"
    echo "1. Review and copy .env.example to .env"
    echo "2. Run the server: python postgres_server.py local"
    echo "3. Test the API endpoints"
    echo
    echo "API Endpoints:"
    echo "  POST /api/auth/register - Register new user"
    echo "  POST /api/auth/login - Login user" 
    echo "  GET /api/auth/profile - Get user profile (JWT required)"
    echo "  POST /api/auth/logout - Logout user (JWT required)"
    echo "  GET /api/health - Health check"
    echo
}

# Run main function
main