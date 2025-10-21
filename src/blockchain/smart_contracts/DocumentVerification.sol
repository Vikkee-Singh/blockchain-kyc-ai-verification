// SPDX-License-Identifier: MIT
pragma solidity ^0.8.19;

/**
 * @title Document Verification Smart Contract
 * @dev Handles document hash storage and verification on blockchain
 * @author KYC Verification Team
 */
contract DocumentVerification {
    
    // Events
    event DocumentStored(
        bytes32 indexed documentHash,
        string ipfsHash,
        address indexed owner,
        string documentType,
        uint256 timestamp
    );
    
    event DocumentVerified(
        bytes32 indexed documentHash,
        address indexed verifier,
        bool isValid,
        uint8 confidenceScore,
        uint256 timestamp
    );
    
    event DocumentRevoked(
        bytes32 indexed documentHash,
        address indexed revoker,
        string reason,
        uint256 timestamp
    );
    
    // Structs
    struct DocumentRecord {
        bytes32 documentHash;      // Unique hash of the document
        string ipfsHash;           // IPFS hash for distributed storage
        address owner;             // Owner of the document
        string documentType;       // Type of document (passport, license, etc.)
        uint256 createdAt;         // Creation timestamp
        bool isValid;              // Validity status
        bool isRevoked;            // Revocation status
        address verifiedBy;        // Address that verified the document
        uint8 confidenceScore;     // AI confidence score (0-100)
        uint256 verifiedAt;        // Verification timestamp
        string metadata;           // Additional metadata (JSON string)
        bool exists;               // Flag to check existence
    }
    
    struct VerificationAttempt {
        address verifier;
        bool result;
        uint8 confidenceScore;
        uint256 timestamp;
        string notes;
    }
    
    // State variables
    address public owner;
    mapping(address => bool) public authorizedVerifiers;
    mapping(bytes32 => DocumentRecord) public documents;
    mapping(bytes32 => VerificationAttempt[]) public verificationHistory;
    mapping(address => bytes32[]) public ownerDocuments;
    
    // Statistics
    uint256 public totalDocuments;
    uint256 public totalVerified;
    uint256 public totalRevoked;
    
    // Constants
    uint8 public constant MIN_CONFIDENCE_THRESHOLD = 70;
    uint256 public constant VERIFICATION_COOLDOWN = 1 hours;
    
    // Modifiers
    modifier onlyOwner() {
        require(msg.sender == owner, "Only owner can call this function");
        _;
    }
    
    modifier onlyAuthorizedVerifier() {
        require(authorizedVerifiers[msg.sender] || msg.sender == owner, "Not authorized verifier");
        _;
    }
    
    modifier documentExists(bytes32 _documentHash) {
        require(documents[_documentHash].exists, "Document does not exist");
        _;
    }
    
    modifier notRevoked(bytes32 _documentHash) {
        require(!documents[_documentHash].isRevoked, "Document is revoked");
        _;
    }
    
    modifier validConfidenceScore(uint8 _score) {
        require(_score <= 100, "Invalid confidence score");
        _;
    }
    
    /**
     * @dev Constructor sets the contract owner
     */
    constructor() {
        owner = msg.sender;
        authorizedVerifiers[msg.sender] = true;
    }
    
    /**
     * @dev Store a new document hash
     * @param _documentHash Unique hash of the document
     * @param _ipfsHash IPFS hash for document storage
     * @param _documentType Type of document
     * @param _metadata Additional metadata as JSON string
     */
    function storeDocument(
        bytes32 _documentHash,
        string memory _ipfsHash,
        string memory _documentType,
        string memory _metadata
    ) external {
        require(_documentHash != bytes32(0), "Invalid document hash");
        require(bytes(_ipfsHash).length > 0, "Invalid IPFS hash");
        require(bytes(_documentType).length > 0, "Invalid document type");
        require(!documents[_documentHash].exists, "Document already exists");
        
        // Create document record
        documents[_documentHash] = DocumentRecord({
            documentHash: _documentHash,
            ipfsHash: _ipfsHash,
            owner: msg.sender,
            documentType: _documentType,
            createdAt: block.timestamp,
            isValid: false,
            isRevoked: false,
            verifiedBy: address(0),
            confidenceScore: 0,
            verifiedAt: 0,
            metadata: _metadata,
            exists: true
        });
        
        // Add to owner's document list
        ownerDocuments[msg.sender].push(_documentHash);
        
        // Update statistics
        totalDocuments++;
        
        emit DocumentStored(
            _documentHash,
            _ipfsHash,
            msg.sender,
            _documentType,
            block.timestamp
        );
    }
    
    /**
     * @dev Verify a document
     * @param _documentHash Hash of the document to verify
     * @param _isValid Verification result
     * @param _confidenceScore AI confidence score
     * @param _notes Additional verification notes
     */
    function verifyDocument(
        bytes32 _documentHash,
        bool _isValid,
        uint8 _confidenceScore,
        string memory _notes
    ) external 
        onlyAuthorizedVerifier 
        documentExists(_documentHash) 
        notRevoked(_documentHash)
        validConfidenceScore(_confidenceScore) {
        
        DocumentRecord storage doc = documents[_documentHash];
        
        // Check cooldown period for re-verification
        if (doc.verifiedAt > 0) {
            require(
                block.timestamp >= doc.verifiedAt + VERIFICATION_COOLDOWN,
                "Verification cooldown period active"
            );
        }
        
        // Determine final validity based on confidence score
        bool finalValidity = _isValid && (_confidenceScore >= MIN_CONFIDENCE_THRESHOLD);
        
        // Update document record
        doc.isValid = finalValidity;
        doc.verifiedBy = msg.sender;
        doc.confidenceScore = _confidenceScore;
        doc.verifiedAt = block.timestamp;
        
        // Record verification attempt
        verificationHistory[_documentHash].push(VerificationAttempt({
            verifier: msg.sender,
            result: finalValidity,
            confidenceScore: _confidenceScore,
            timestamp: block.timestamp,
            notes: _notes
        }));
        
        // Update statistics
        if (finalValidity && !doc.isValid) {
            totalVerified++;
        }
        
        emit DocumentVerified(
            _documentHash,
            msg.sender,
            finalValidity,
            _confidenceScore,
            block.timestamp
        );
    }
    
    /**
     * @dev Revoke a document
     * @param _documentHash Hash of the document to revoke
     * @param _reason Reason for revocation
     */
    function revokeDocument(
        bytes32 _documentHash,
        string memory _reason
    ) external documentExists(_documentHash) {
        DocumentRecord storage doc = documents[_documentHash];
        
        // Only owner or document owner can revoke
        require(
            msg.sender == owner || msg.sender == doc.owner,
            "Not authorized to revoke this document"
        );
        
        require(!doc.isRevoked, "Document already revoked");
        
        // Revoke document
        doc.isRevoked = true;
        doc.isValid = false;
        
        // Update statistics
        totalRevoked++;
        if (doc.isValid) {
            totalVerified--;
        }
        
        emit DocumentRevoked(_documentHash, msg.sender, _reason, block.timestamp);
    }
    
    /**
     * @dev Get document details
     * @param _documentHash Hash of the document
     * @return Document details
     */
    function getDocument(bytes32 _documentHash) 
        external view documentExists(_documentHash)
        returns (
            bytes32 documentHash,
            string memory ipfsHash,
            address documentOwner,
            string memory documentType,
            uint256 createdAt,
            bool isValid,
            bool isRevoked,
            address verifiedBy,
            uint8 confidenceScore,
            uint256 verifiedAt,
            string memory metadata
        ) {
        
        DocumentRecord memory doc = documents[_documentHash];
        
        return (
            doc.documentHash,
            doc.ipfsHash,
            doc.owner,
            doc.documentType,
            doc.createdAt,
            doc.isValid,
            doc.isRevoked,
            doc.verifiedBy,
            doc.confidenceScore,
            doc.verifiedAt,
            doc.metadata
        );
    }
    
    /**
     * @dev Get verification history for a document
     * @param _documentHash Hash of the document
     * @return Array of verification attempts
     */
    function getVerificationHistory(bytes32 _documentHash) 
        external view documentExists(_documentHash)
        returns (VerificationAttempt[] memory) {
        
        return verificationHistory[_documentHash];
    }
    
    /**
     * @dev Get documents owned by an address
     * @param _owner Address of the owner
     * @return Array of document hashes
     */
    function getOwnerDocuments(address _owner) external view returns (bytes32[] memory) {
        return ownerDocuments[_owner];
    }
    
    /**
     * @dev Check if document is valid and not revoked
     * @param _documentHash Hash of the document
     * @return Validity status
     */
    function isDocumentValid(bytes32 _documentHash) external view returns (bool) {
        if (!documents[_documentHash].exists) {
            return false;
        }
        
        DocumentRecord memory doc = documents[_documentHash];
        return doc.isValid && !doc.isRevoked;
    }
    
    /**
     * @dev Get document verification status
     * @param _documentHash Hash of the document
     * @return isValid, isRevoked, confidenceScore, verifiedAt
     */
    function getDocumentStatus(bytes32 _documentHash) 
        external view documentExists(_documentHash)
        returns (bool isValid, bool isRevoked, uint8 confidenceScore, uint256 verifiedAt) {
        
        DocumentRecord memory doc = documents[_documentHash];
        return (doc.isValid, doc.isRevoked, doc.confidenceScore, doc.verifiedAt);
    }
    
    /**
     * @dev Add authorized verifier
     * @param _verifier Address to authorize
     */
    function addAuthorizedVerifier(address _verifier) external onlyOwner {
        require(_verifier != address(0), "Invalid verifier address");
        authorizedVerifiers[_verifier] = true;
    }
    
    /**
     * @dev Remove authorized verifier
     * @param _verifier Address to remove authorization
     */
    function removeAuthorizedVerifier(address _verifier) external onlyOwner {
        require(_verifier != owner, "Cannot remove owner");
        authorizedVerifiers[_verifier] = false;
    }
    
    /**
     * @dev Check if address is authorized verifier
     * @param _verifier Address to check
     * @return Authorization status
     */
    function isAuthorizedVerifier(address _verifier) external view returns (bool) {
        return authorizedVerifiers[_verifier];
    }
    
    /**
     * @dev Transfer contract ownership
     * @param _newOwner Address of new owner
     */
    function transferOwnership(address _newOwner) external onlyOwner {
        require(_newOwner != address(0), "Invalid owner address");
        owner = _newOwner;
        authorizedVerifiers[_newOwner] = true;
    }
    
    /**
     * @dev Get contract statistics
     * @return totalDocuments, totalVerified, totalRevoked
     */
    function getContractStats() external view returns (
        uint256 _totalDocuments,
        uint256 _totalVerified,
        uint256 _totalRevoked
    ) {
        return (totalDocuments, totalVerified, totalRevoked);
    }
    
    /**
     * @dev Batch verify multiple documents
     * @param _documentHashes Array of document hashes
     * @param _validityResults Array of verification results
     * @param _confidenceScores Array of confidence scores
     */
    function batchVerifyDocuments(
        bytes32[] memory _documentHashes,
        bool[] memory _validityResults,
        uint8[] memory _confidenceScores
    ) external onlyAuthorizedVerifier {
        require(
            _documentHashes.length == _validityResults.length &&
            _validityResults.length == _confidenceScores.length,
            "Array lengths must match"
        );
        
        for (uint256 i = 0; i < _documentHashes.length; i++) {
            if (documents[_documentHashes[i]].exists && !documents[_documentHashes[i]].isRevoked) {
                verifyDocument(_documentHashes[i], _validityResults[i], _confidenceScores[i], "Batch verification");
            }
        }
    }
    
    /**
     * @dev Update document metadata
     * @param _documentHash Hash of the document
     * @param _metadata New metadata
     */
    function updateDocumentMetadata(
        bytes32 _documentHash,
        string memory _metadata
    ) external documentExists(_documentHash) {
        DocumentRecord storage doc = documents[_documentHash];
        require(msg.sender == doc.owner, "Only document owner can update metadata");
        
        doc.metadata = _metadata;
    }
    
    /**
     * @dev Check if caller owns a document
     * @param _documentHash Hash of the document
     * @return Ownership status
     */
    function isDocumentOwner(bytes32 _documentHash) external view returns (bool) {
        return documents[_documentHash].exists && documents[_documentHash].owner == msg.sender;
    }
}