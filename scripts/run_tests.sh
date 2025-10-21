#!/bin/bash

# Test runner script for Blockchain KYC AI Verification System

set -e

# Colors for output
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
BLUE='\033[0;34m'
NC='\033[0m' # No Color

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

# Function to check if virtual environment is active
check_venv() {
    if [[ "$VIRTUAL_ENV" == "" ]]; then
        print_status "Activating virtual environment..."
        if [ -f "venv/bin/activate" ]; then
            source venv/bin/activate
        else
            print_error "Virtual environment not found. Run ./scripts/setup.sh first."
            exit 1
        fi
    fi
}

# Function to run Python tests
run_python_tests() {
    print_status "Running Python tests..."
    
    # Install test dependencies if not already installed
    pip install pytest pytest-cov pytest-mock coverage
    
    # Run tests with coverage
    python -m pytest tests/ -v --cov=src --cov-report=html --cov-report=term-missing
    
    if [ $? -eq 0 ]; then
        print_success "Python tests completed successfully"
    else
        print_error "Python tests failed"
        return 1
    fi
}

# Function to run linting
run_linting() {
    print_status "Running code linting..."
    
    # Install linting tools if not already installed
    pip install black flake8 isort mypy
    
    print_status "Running black (code formatter)..."
    black --check src/ tests/ scripts/
    
    print_status "Running isort (import sorting)..."
    isort --check-only src/ tests/ scripts/
    
    print_status "Running flake8 (linter)..."
    flake8 src/ tests/ --max-line-length=100 --ignore=E203,W503
    
    print_status "Running mypy (type checker)..."
    mypy src/ --ignore-missing-imports
    
    if [ $? -eq 0 ]; then
        print_success "Linting completed successfully"
    else
        print_error "Linting failed"
        return 1
    fi
}

# Function to run security checks
run_security_checks() {
    print_status "Running security checks..."
    
    # Install security tools
    pip install bandit safety
    
    print_status "Running bandit (security linter)..."
    bandit -r src/ -f json -o security_report.json || true
    bandit -r src/
    
    print_status "Running safety (dependency vulnerability check)..."
    safety check
    
    print_success "Security checks completed"
}

# Function to test smart contracts
test_smart_contracts() {
    print_status "Testing smart contracts..."
    
    # Check if Node.js and npm are available
    if command -v npm &> /dev/null; then
        print_status "Installing Hardhat for contract testing..."
        
        # Create temporary package.json if it doesn't exist
        if [ ! -f "package.json" ]; then
            cat > package.json << EOF
{
  "name": "kyc-verification-contracts",
  "version": "1.0.0",
  "description": "Smart contracts for KYC verification",
  "scripts": {
    "test": "hardhat test"
  },
  "devDependencies": {
    "@nomiclabs/hardhat-ethers": "^2.0.0",
    "@nomiclabs/hardhat-waffle": "^2.0.0",
    "chai": "^4.2.0",
    "ethereum-waffle": "^3.0.0",
    "ethers": "^5.0.0",
    "hardhat": "^2.9.0"
  }
}
EOF
        fi
        
        # Install dependencies
        npm install
        
        # Initialize Hardhat if config doesn't exist
        if [ ! -f "hardhat.config.js" ]; then
            cat > hardhat.config.js << 'EOF'
require("@nomiclabs/hardhat-waffle");

module.exports = {
  solidity: "0.8.19",
  networks: {
    localhost: {
      url: "http://127.0.0.1:8545"
    }
  }
};
EOF
        fi
        
        # Create test directory if it doesn't exist
        mkdir -p test
        
        # Create basic contract test if it doesn't exist
        if [ ! -f "test/KYCRegistry.test.js" ]; then
            cat > test/KYCRegistry.test.js << 'EOF'
const { expect } = require("chai");
const { ethers } = require("hardhat");

describe("KYCRegistry", function () {
  let kycRegistry;
  let owner;
  let addr1;
  let addr2;

  beforeEach(async function () {
    [owner, addr1, addr2] = await ethers.getSigners();
    
    const KYCRegistry = await ethers.getContractFactory("KYCRegistry");
    kycRegistry = await KYCRegistry.deploy();
    await kycRegistry.deployed();
  });

  describe("Deployment", function () {
    it("Should set the right owner", async function () {
      expect(await kycRegistry.owner()).to.equal(owner.address);
    });

    it("Should set owner as authorized verifier", async function () {
      expect(await kycRegistry.isAuthorizedVerifier(owner.address)).to.equal(true);
    });
  });

  describe("Verification Management", function () {
    it("Should add verification successfully", async function () {
      const documentHash = ethers.utils.keccak256(ethers.utils.toUtf8Bytes("test_document"));
      const ipfsHash = "QmTestHash123";
      const documentType = "passport";
      const confidenceScore = 85;

      await expect(
        kycRegistry.addVerification(
          addr1.address,
          documentHash,
          ipfsHash,
          true,
          documentType,
          confidenceScore
        )
      ).to.emit(kycRegistry, "VerificationAdded");
    });

    it("Should not allow duplicate verifications", async function () {
      const documentHash = ethers.utils.keccak256(ethers.utils.toUtf8Bytes("test_document"));
      const ipfsHash = "QmTestHash123";
      const documentType = "passport";
      const confidenceScore = 85;

      await kycRegistry.addVerification(
        addr1.address,
        documentHash,
        ipfsHash,
        true,
        documentType,
        confidenceScore
      );

      await expect(
        kycRegistry.addVerification(
          addr1.address,
          documentHash,
          ipfsHash,
          true,
          documentType,
          confidenceScore
        )
      ).to.be.revertedWith("Verification already exists");
    });
  });
});
EOF
        fi
        
        # Run contract tests
        npx hardhat test
        
        if [ $? -eq 0 ]; then
            print_success "Smart contract tests completed successfully"
        else
            print_error "Smart contract tests failed"
            return 1
        fi
    else
        print_warning "Node.js not found. Skipping smart contract tests."
    fi
}

# Function to run integration tests
run_integration_tests() {
    print_status "Running integration tests..."
    
    # Check if Docker is running
    if ! docker info > /dev/null 2>&1; then
        print_warning "Docker is not running. Skipping integration tests."
        return 0
    fi
    
    # Start test services
    print_status "Starting test services with Docker Compose..."
    docker-compose -f docker-compose.test.yml up -d
    
    # Wait for services to be ready
    sleep 30
    
    # Run integration tests
    python -m pytest tests/integration/ -v
    
    # Clean up test services
    print_status "Cleaning up test services..."
    docker-compose -f docker-compose.test.yml down
    
    if [ $? -eq 0 ]; then
        print_success "Integration tests completed successfully"
    else
        print_error "Integration tests failed"
        return 1
    fi
}

# Function to generate test report
generate_test_report() {
    print_status "Generating test report..."
    
    # Create reports directory
    mkdir -p reports
    
    # Generate coverage report
    if [ -d "htmlcov" ]; then
        mv htmlcov reports/coverage
        print_success "Coverage report available at reports/coverage/index.html"
    fi
    
    # Generate security report summary
    if [ -f "security_report.json" ]; then
        python3 << 'EOF'
import json

try:
    with open('security_report.json', 'r') as f:
        data = json.load(f)
    
    issues = data.get('results', [])
    high_severity = [i for i in issues if i.get('issue_severity') == 'HIGH']
    medium_severity = [i for i in issues if i.get('issue_severity') == 'MEDIUM']
    low_severity = [i for i in issues if i.get('issue_severity') == 'LOW']
    
    print(f"Security Scan Results:")
    print(f"  High severity issues: {len(high_severity)}")
    print(f"  Medium severity issues: {len(medium_severity)}")
    print(f"  Low severity issues: {len(low_severity)}")
    
    if high_severity:
        print("\nHigh severity issues found:")
        for issue in high_severity:
            print(f"  - {issue.get('test_name', 'Unknown')}: {issue.get('issue_text', 'No description')}")
except:
    print("Could not parse security report")
EOF
        mv security_report.json reports/
    fi
    
    print_success "Test reports generated in reports/ directory"
}

# Main function
main() {
    echo "🧪 Running Test Suite for Blockchain KYC AI Verification System"
    echo "==============================================================="
    
    # Parse command line arguments
    RUN_ALL=true
    RUN_UNIT=false
    RUN_LINT=false
    RUN_SECURITY=false
    RUN_CONTRACTS=false
    RUN_INTEGRATION=false
    
    while [[ $# -gt 0 ]]; do
        case $1 in
            --unit)
                RUN_ALL=false
                RUN_UNIT=true
                shift
                ;;
            --lint)
                RUN_ALL=false
                RUN_LINT=true
                shift
                ;;
            --security)
                RUN_ALL=false
                RUN_SECURITY=true
                shift
                ;;
            --contracts)
                RUN_ALL=false
                RUN_CONTRACTS=true
                shift
                ;;
            --integration)
                RUN_ALL=false
                RUN_INTEGRATION=true
                shift
                ;;
            --help)
                echo "Usage: $0 [OPTIONS]"
                echo ""
                echo "Options:"
                echo "  --unit        Run unit tests only"
                echo "  --lint        Run linting only"
                echo "  --security    Run security checks only"
                echo "  --contracts   Run smart contract tests only"
                echo "  --integration Run integration tests only"
                echo "  --help        Show this help message"
                echo ""
                echo "If no options are specified, all tests will be run."
                exit 0
                ;;
            *)
                print_error "Unknown option: $1"
                exit 1
                ;;
        esac
    done
    
    # Check virtual environment
    check_venv
    
    # Run tests based on options
    if [ "$RUN_ALL" = true ]; then
        run_python_tests
        run_linting
        run_security_checks
        test_smart_contracts
        run_integration_tests
        generate_test_report
    else
        if [ "$RUN_UNIT" = true ]; then
            run_python_tests
        fi
        
        if [ "$RUN_LINT" = true ]; then
            run_linting
        fi
        
        if [ "$RUN_SECURITY" = true ]; then
            run_security_checks
        fi
        
        if [ "$RUN_CONTRACTS" = true ]; then
            test_smart_contracts
        fi
        
        if [ "$RUN_INTEGRATION" = true ]; then
            run_integration_tests
        fi
        
        generate_test_report
    fi
    
    print_success "Test suite completed!"
    echo ""
    echo "📊 Check the reports/ directory for detailed results"
}

# Make sure script is executable
chmod +x "$0"

# Run main function
main "$@"