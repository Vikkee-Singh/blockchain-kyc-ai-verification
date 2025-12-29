# Blockchain KYC AI Verification System

## Overview
A comprehensive KYC (Know Your Customer) verification system that combines blockchain technology with AI-powered document verification to create a secure, transparent, and efficient identity verification solution.

## Features
- AI-powered document verification and fraud detection
- Blockchain-based immutable record keeping
- IPFS distributed storage for documents
- OCR engine for document text extraction
- RESTful API for integration
- Web-based frontend interface
- Smart contracts for automated verification
- Comprehensive testing suite

## Technology Stack
- **Backend**: Python (Flask/FastAPI)
- **Blockchain**: Ethereum, Solidity smart contracts
- **AI/ML**: TensorFlow, OpenCV, Tesseract OCR
- **Storage**: IPFS for distributed file storage
- **Frontend**: React.js
- **Database**: PostgreSQL
- **Containerization**: Docker
- **Testing**: PyTest

## Project Structure
```
blockchain-kyc-ai-verification/
├── README.md
├── LICENSE
├── .gitignore
├── requirements.txt
├── docker-compose.yml
├── docs/
├── src/
├── tests/
├── data/
├── scripts/
└── config/
```

## Quick Start
1. Clone the repository
2. Run `./scripts/setup.sh` to install dependencies
3. Configure blockchain settings in `config/`
4. Deploy smart contracts with `python scripts/deploy_contracts.py`
5. Start the services with `docker-compose up`

## Documentation
- [Architecture Overview](docs/architecture.md)
- [API Documentation](docs/api-documentation.md)
- [User Guide](docs/user-guide.md)

## Testing
Run the test suite:
```bash
./scripts/run_tests.sh
```

## Contributing
Please read our contribution guidelines before submitting pull requests.

## License
This project is licensed under the MIT License - see the [LICENSE](LICENSE) file for details.

<!-- # RUN this before starting the app to set up env variables -->
<!-- 
ganache --chain.chainId 1337 --wallet.totalAccounts 10 --wallet.defaultBalance 100 --wallet.accountKeysPath ./ganache-keys.json
# In another terminal:
cat ./ganache-keys.json  # find an account and its privateKey 
-->
