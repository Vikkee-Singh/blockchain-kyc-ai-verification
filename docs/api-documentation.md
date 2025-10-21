# API Documentation

## Base URL
```
Development: http://localhost:8000/api/v1
Production: https://api.kyc-verification.com/v1
```

## Authentication
All API endpoints require authentication using JWT tokens.

### Headers
```
Authorization: Bearer <jwt_token>
Content-Type: application/json
```

## Endpoints

### Authentication

#### POST /auth/register
Register a new user account.

**Request Body:**
```json
{
  "username": "string",
  "email": "string",
  "password": "string",
  "first_name": "string",
  "last_name": "string"
}
```

**Response:**
```json
{
  "message": "User registered successfully",
  "user_id": "uuid",
  "access_token": "jwt_token"
}
```

#### POST /auth/login
Authenticate user and receive access token.

**Request Body:**
```json
{
  "username": "string",
  "password": "string"
}
```

**Response:**
```json
{
  "access_token": "jwt_token",
  "token_type": "bearer",
  "expires_in": 3600,
  "user": {
    "id": "uuid",
    "username": "string",
    "email": "string"
  }
}
```

### Document Verification

#### POST /documents/upload
Upload a document for KYC verification.

**Request:**
- Content-Type: multipart/form-data
- File: document file (PDF, JPG, PNG)
- document_type: "passport" | "driver_license" | "national_id"

**Response:**
```json
{
  "document_id": "uuid",
  "ipfs_hash": "string",
  "status": "uploaded",
  "message": "Document uploaded successfully"
}
```

#### GET /documents/{document_id}/verify
Start verification process for uploaded document.

**Response:**
```json
{
  "verification_id": "uuid",
  "status": "processing",
  "estimated_completion": "2023-10-18T15:30:00Z"
}
```

#### GET /documents/{document_id}/status
Get verification status and results.

**Response:**
```json
{
  "document_id": "uuid",
  "status": "completed",
  "verification_result": {
    "is_valid": true,
    "confidence_score": 0.95,
    "fraud_indicators": [],
    "extracted_data": {
      "name": "John Doe",
      "document_number": "123456789",
      "expiry_date": "2025-12-31"
    }
  },
  "blockchain_hash": "0x...",
  "timestamp": "2023-10-18T15:30:00Z"
}
```

#### GET /documents
List user's documents and verification status.

**Query Parameters:**
- page: integer (default: 1)
- limit: integer (default: 10)
- status: "pending" | "completed" | "failed"

**Response:**
```json
{
  "documents": [
    {
      "document_id": "uuid",
      "document_type": "passport",
      "status": "completed",
      "uploaded_at": "2023-10-18T14:00:00Z",
      "verified_at": "2023-10-18T15:30:00Z"
    }
  ],
  "pagination": {
    "page": 1,
    "limit": 10,
    "total": 25,
    "pages": 3
  }
}
```

### Blockchain Operations

#### GET /blockchain/verify/{document_hash}
Verify document hash on blockchain.

**Response:**
```json
{
  "hash": "0x...",
  "verified": true,
  "block_number": 12345,
  "transaction_hash": "0x...",
  "timestamp": "2023-10-18T15:30:00Z"
}
```

#### POST /blockchain/register
Register verification result on blockchain.

**Request Body:**
```json
{
  "document_hash": "string",
  "verification_result": "boolean",
  "ipfs_hash": "string"
}
```

**Response:**
```json
{
  "transaction_hash": "0x...",
  "block_number": 12345,
  "gas_used": 45000,
  "status": "confirmed"
}
```

### AI Verification

#### POST /ai/analyze
Analyze document using AI models.

**Request Body:**
```json
{
  "document_id": "uuid",
  "analysis_type": ["ocr", "fraud_detection", "classification"]
}
```

**Response:**
```json
{
  "analysis_id": "uuid",
  "results": {
    "ocr": {
      "extracted_text": "string",
      "confidence": 0.98
    },
    "fraud_detection": {
      "is_fraudulent": false,
      "confidence": 0.92,
      "indicators": []
    },
    "classification": {
      "document_type": "passport",
      "confidence": 0.99
    }
  }
}
```

### User Management

#### GET /users/profile
Get current user profile.

**Response:**
```json
{
  "user_id": "uuid",
  "username": "string",
  "email": "string",
  "first_name": "string",
  "last_name": "string",
  "created_at": "2023-10-18T10:00:00Z",
  "verification_status": "verified",
  "document_count": 3
}
```

#### PUT /users/profile
Update user profile.

**Request Body:**
```json
{
  "first_name": "string",
  "last_name": "string",
  "email": "string"
}
```

## Error Responses

### Standard Error Format
```json
{
  "error": {
    "code": "string",
    "message": "string",
    "details": "string"
  }
}
```

### HTTP Status Codes
- `200`: Success
- `201`: Created
- `400`: Bad Request
- `401`: Unauthorized
- `403`: Forbidden
- `404`: Not Found
- `422`: Validation Error
- `500`: Internal Server Error

### Common Error Codes
- `INVALID_TOKEN`: JWT token is invalid or expired
- `DOCUMENT_NOT_FOUND`: Document ID does not exist
- `VERIFICATION_FAILED`: Document verification failed
- `BLOCKCHAIN_ERROR`: Blockchain operation failed
- `AI_SERVICE_ERROR`: AI analysis service unavailable

## Rate Limiting
- 100 requests per minute per user
- 10 document uploads per hour per user
- Rate limit headers included in responses

## Webhooks

### Verification Complete
Called when document verification is completed.

**Endpoint:** POST to configured webhook URL

**Payload:**
```json
{
  "event": "verification_complete",
  "document_id": "uuid",
  "user_id": "uuid",
  "status": "completed",
  "result": {
    "is_valid": true,
    "confidence_score": 0.95
  },
  "timestamp": "2023-10-18T15:30:00Z"
}
```

## SDK Examples

### Python
```python
import requests

# Authentication
response = requests.post("http://localhost:8000/api/v1/auth/login", 
                        json={"username": "user", "password": "pass"})
token = response.json()["access_token"]

# Upload document
headers = {"Authorization": f"Bearer {token}"}
files = {"file": open("document.pdf", "rb")}
data = {"document_type": "passport"}
response = requests.post("http://localhost:8000/api/v1/documents/upload",
                        headers=headers, files=files, data=data)
```

### JavaScript
```javascript
// Authentication
const response = await fetch('http://localhost:8000/api/v1/auth/login', {
  method: 'POST',
  headers: { 'Content-Type': 'application/json' },
  body: JSON.stringify({ username: 'user', password: 'pass' })
});
const { access_token } = await response.json();

// Upload document
const formData = new FormData();
formData.append('file', document.getElementById('file').files[0]);
formData.append('document_type', 'passport');

const uploadResponse = await fetch('http://localhost:8000/api/v1/documents/upload', {
  method: 'POST',
  headers: { 'Authorization': `Bearer ${access_token}` },
  body: formData
});
```