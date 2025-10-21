# User Guide

## Getting Started

### Prerequisites
- Python 3.9 or higher
- Node.js 16 or higher
- Docker and Docker Compose
- Git

### Installation

1. **Clone the Repository**
   ```bash
   git clone https://github.com/your-username/blockchain-kyc-ai-verification.git
   cd blockchain-kyc-ai-verification
   ```

2. **Setup Environment**
   ```bash
   # Run the setup script
   chmod +x scripts/setup.sh
   ./scripts/setup.sh
   ```

3. **Start Services**
   ```bash
   # Start all services with Docker Compose
   docker-compose up -d
   ```

4. **Deploy Smart Contracts**
   ```bash
   # Deploy contracts to local blockchain
   python scripts/deploy_contracts.py
   ```

5. **Access the Application**
   - Frontend: http://localhost:3000
   - API: http://localhost:8000
   - API Documentation: http://localhost:8000/docs

## Using the System

### 1. User Registration

1. Visit http://localhost:3000
2. Click "Sign Up" to create a new account
3. Fill in your details:
   - Username
   - Email address
   - Password
   - First and last name
4. Click "Register" to create your account
5. You'll receive a confirmation email (in development, check logs)

### 2. User Login

1. On the homepage, click "Sign In"
2. Enter your username and password
3. Click "Login" to access your dashboard

### 3. Document Upload

1. From your dashboard, click "Upload Document"
2. Select the document type:
   - Passport
   - Driver's License
   - National ID
3. Choose your document file (PDF, JPG, or PNG)
4. Click "Upload" to submit your document

### 4. Verification Process

After uploading, your document goes through several verification steps:

1. **Document Storage**: Uploaded to IPFS for distributed storage
2. **AI Analysis**: 
   - OCR text extraction
   - Fraud detection
   - Document classification
3. **Blockchain Recording**: Results recorded on blockchain
4. **Notification**: You'll receive verification results

### 5. Viewing Results

1. Go to "My Documents" in your dashboard
2. View verification status:
   - **Pending**: Document is being processed
   - **Completed**: Verification finished
   - **Failed**: Verification failed (see details)
3. Click on any document to see detailed results:
   - Verification confidence score
   - Extracted information
   - Fraud indicators (if any)
   - Blockchain transaction hash

## Features Overview

### Document Types Supported
- **Passports**: International travel documents
- **Driver's Licenses**: Government-issued driving permits
- **National IDs**: Government identity cards
- **Utility Bills**: For address verification (coming soon)

### AI Verification Features
- **OCR Text Extraction**: Automatically extract text from documents
- **Fraud Detection**: Identify potentially fraudulent documents
- **Document Classification**: Automatically categorize document types
- **Quality Assessment**: Check document image quality

### Blockchain Features
- **Immutable Records**: All verification results stored permanently
- **Transparency**: Verification history cannot be altered
- **Decentralized Storage**: Documents stored on IPFS network
- **Smart Contracts**: Automated verification workflows

## Troubleshooting

### Common Issues

#### 1. Upload Fails
**Problem**: Document upload returns an error
**Solutions**:
- Check file size (max 10MB)
- Ensure file format is supported (PDF, JPG, PNG)
- Verify internet connection
- Try refreshing the page

#### 2. Verification Stuck
**Problem**: Verification status remains "Pending"
**Solutions**:
- Wait 2-3 minutes for processing
- Check if AI service is running: `docker-compose ps`
- Restart services: `docker-compose restart`
- Check logs: `docker-compose logs ai_service`

#### 3. Login Issues
**Problem**: Cannot log in with correct credentials
**Solutions**:
- Verify username and password
- Check if backend API is running
- Clear browser cache and cookies
- Try password reset (if implemented)

#### 4. Blockchain Connection
**Problem**: Smart contract operations fail
**Solutions**:
- Ensure Ganache is running: `docker-compose ps ganache`
- Check contract deployment: `python scripts/deploy_contracts.py`
- Verify blockchain configuration in `config/blockchain_config.json`

### Error Messages

#### "Invalid document format"
- File must be PDF, JPG, or PNG
- Check file extension and content type

#### "Verification timeout"
- AI service may be overloaded
- Retry after a few minutes
- Contact administrator if persistent

#### "Blockchain transaction failed"
- Check Ganache blockchain status
- Ensure sufficient gas limit
- Verify contract addresses

### Getting Help

1. **Check Logs**
   ```bash
   # View all service logs
   docker-compose logs
   
   # View specific service logs
   docker-compose logs api
   docker-compose logs ai_service
   ```

2. **Service Status**
   ```bash
   # Check running services
   docker-compose ps
   
   # Restart specific service
   docker-compose restart api
   ```

3. **Database Issues**
   ```bash
   # Access database
   docker-compose exec postgres psql -U kyc_user -d kyc_verification
   
   # Run migrations
   python scripts/migrate_database.py
   ```

## API Usage

### For Developers

If you want to integrate with the KYC system programmatically:

1. **Get API Token**
   ```bash
   curl -X POST http://localhost:8000/api/v1/auth/login \
     -H "Content-Type: application/json" \
     -d '{"username": "your_username", "password": "your_password"}'
   ```

2. **Upload Document**
   ```bash
   curl -X POST http://localhost:8000/api/v1/documents/upload \
     -H "Authorization: Bearer YOUR_TOKEN" \
     -F "file=@document.pdf" \
     -F "document_type=passport"
   ```

3. **Check Status**
   ```bash
   curl -X GET http://localhost:8000/api/v1/documents/DOCUMENT_ID/status \
     -H "Authorization: Bearer YOUR_TOKEN"
   ```

### API Documentation
Visit http://localhost:8000/docs for interactive API documentation.

## Configuration

### Environment Variables
Create a `.env` file in the project root:

```env
# Database
DATABASE_URL=postgresql://kyc_user:kyc_password@localhost:5432/kyc_verification

# Redis
REDIS_URL=redis://localhost:6379

# Blockchain
BLOCKCHAIN_URL=http://localhost:8545
CONTRACT_ADDRESS=0x...

# IPFS
IPFS_URL=http://localhost:5001

# JWT
JWT_SECRET_KEY=your-secret-key
JWT_ALGORITHM=HS256

# AI Service
AI_MODEL_PATH=./models/
OCR_LANGUAGE=eng
```

### Blockchain Configuration
Edit `config/blockchain_config.json`:

```json
{
  "network": "development",
  "rpc_url": "http://localhost:8545",
  "contract_address": "0x...",
  "gas_limit": 6721975,
  "gas_price": 20000000000
}
```

## Security Best Practices

### For Users
1. Use strong passwords
2. Don't share your account credentials
3. Log out after each session
4. Only upload legitimate documents
5. Report suspicious activity

### For Administrators
1. Keep API keys secure
2. Use HTTPS in production
3. Regularly update dependencies
4. Monitor for unusual activity
5. Backup blockchain data
6. Implement rate limiting

## Support

For technical support or questions:
- Create an issue on GitHub
- Check the FAQ section
- Review API documentation
- Contact development team

## Advanced Usage

### Custom AI Models
To use your own AI models:

1. Place model files in `src/ai_verification/models/`
2. Update model configuration in `config/ai_config.yaml`
3. Restart AI service

### Multiple Blockchain Networks
Configure multiple networks in `config/blockchain_config.json`:

```json
{
  "networks": {
    "development": {
      "rpc_url": "http://localhost:8545"
    },
    "testnet": {
      "rpc_url": "https://ropsten.infura.io/v3/YOUR_KEY"
    }
  }
}
```

### Scaling
For production deployment:

1. Use managed database services
2. Configure load balancers
3. Set up monitoring and alerting
4. Implement backup strategies
5. Use CDN for static assets