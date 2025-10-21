// SPDX-License-Identifier: MIT
pragma solidity ^0.8.19;

/**
 * @title KYC Registry Smart Contract
 * @dev Manages KYC verification records on blockchain
 * @author KYC Verification Team
 */
contract KYCRegistry {
    
    // Events
    event VerificationAdded(
        address indexed user,
        bytes32 indexed documentHash,
        string ipfsHash,
        bool verified,
        uint256 timestamp
    );
    
    event VerificationUpdated(
        address indexed user,
        bytes32 indexed documentHash,
        bool verified,
        uint256 timestamp
    );
    
    event UserStatusChanged(
        address indexed user,
        bool isVerified,
        uint256 timestamp
    );
    
    // Structs
    struct Verification {
        bytes32 documentHash;      // Hash of the document
        string ipfsHash;           // IPFS hash for document storage
        bool isVerified;           // Verification status
        uint256 timestamp;         // Verification timestamp
        address verifier;          // Address of verifier
        string documentType;       // Type of document (passport, license, etc.)
        uint8 confidenceScore;     // AI confidence score (0-100)
        bool exists;               // Flag to check if verification exists
    }
    
    struct UserProfile {
        bool isVerified;           // Overall user verification status
        uint256 verificationCount; // Number of documents verified
        uint256 lastVerification; // Timestamp of last verification
        bool isActive;             // User account status
    }
    
    // State variables
    address public owner;
    address public admin;
    
    // Mappings
    mapping(address => UserProfile) public userProfiles;
    mapping(address => mapping(bytes32 => Verification)) public verifications;
    mapping(address => bytes32[]) public userDocuments;
    mapping(address => bool) public authorizedVerifiers;
    
    // Constants
    uint8 public constant MIN_CONFIDENCE_SCORE = 70;
    uint256 public constant VERIFICATION_VALIDITY_PERIOD = 365 days;
    
    // Modifiers
    modifier onlyOwner() {
        require(msg.sender == owner, "Only owner can call this function");
        _;
    }
    
    modifier onlyAdmin() {
        require(msg.sender == admin || msg.sender == owner, "Only admin can call this function");
        _;
    }
    
    modifier onlyAuthorizedVerifier() {
        require(authorizedVerifiers[msg.sender] || msg.sender == owner, "Not authorized verifier");
        _;
    }
    
    modifier validConfidenceScore(uint8 _score) {
        require(_score >= 0 && _score <= 100, "Invalid confidence score");
        _;
    }
    
    /**
     * @dev Constructor sets the contract owner
     */
    constructor() {
        owner = msg.sender;
        admin = msg.sender;
        authorizedVerifiers[msg.sender] = true;
    }
    
    /**
     * @dev Add a new verification record
     * @param _user Address of the user being verified
     * @param _documentHash Hash of the document
     * @param _ipfsHash IPFS hash for document storage
     * @param _isVerified Verification status
     * @param _documentType Type of document
     * @param _confidenceScore AI confidence score
     */
    function addVerification(
        address _user,
        bytes32 _documentHash,
        string memory _ipfsHash,
        bool _isVerified,
        string memory _documentType,
        uint8 _confidenceScore
    ) external onlyAuthorizedVerifier validConfidenceScore(_confidenceScore) {
        require(_user != address(0), "Invalid user address");
        require(_documentHash != bytes32(0), "Invalid document hash");
        require(bytes(_ipfsHash).length > 0, "Invalid IPFS hash");
        require(bytes(_documentType).length > 0, "Invalid document type");
        
        // Check if verification already exists
        require(!verifications[_user][_documentHash].exists, "Verification already exists");
        
        // Only accept verification if confidence score meets minimum requirement
        bool finalVerificationStatus = _isVerified && (_confidenceScore >= MIN_CONFIDENCE_SCORE);
        
        // Create verification record
        verifications[_user][_documentHash] = Verification({
            documentHash: _documentHash,
            ipfsHash: _ipfsHash,
            isVerified: finalVerificationStatus,
            timestamp: block.timestamp,
            verifier: msg.sender,
            documentType: _documentType,
            confidenceScore: _confidenceScore,
            exists: true
        });
        
        // Add to user's document list
        userDocuments[_user].push(_documentHash);
        
        // Update user profile
        userProfiles[_user].verificationCount++;
        userProfiles[_user].lastVerification = block.timestamp;
        
        // Update overall verification status
        _updateUserVerificationStatus(_user);
        
        emit VerificationAdded(
            _user,
            _documentHash,
            _ipfsHash,
            finalVerificationStatus,
            block.timestamp
        );
    }
    
    /**
     * @dev Update an existing verification record
     * @param _user Address of the user
     * @param _documentHash Hash of the document
     * @param _isVerified New verification status
     * @param _confidenceScore New confidence score
     */
    function updateVerification(
        address _user,
        bytes32 _documentHash,
        bool _isVerified,
        uint8 _confidenceScore
    ) external onlyAuthorizedVerifier validConfidenceScore(_confidenceScore) {
        require(verifications[_user][_documentHash].exists, "Verification does not exist");
        
        bool finalVerificationStatus = _isVerified && (_confidenceScore >= MIN_CONFIDENCE_SCORE);
        
        verifications[_user][_documentHash].isVerified = finalVerificationStatus;
        verifications[_user][_documentHash].confidenceScore = _confidenceScore;
        verifications[_user][_documentHash].timestamp = block.timestamp;
        verifications[_user][_documentHash].verifier = msg.sender;
        
        // Update user's overall verification status
        _updateUserVerificationStatus(_user);
        
        emit VerificationUpdated(_user, _documentHash, finalVerificationStatus, block.timestamp);
    }
    
    /**
     * @dev Internal function to update user's overall verification status
     * @param _user Address of the user
     */
    function _updateUserVerificationStatus(address _user) internal {
        bytes32[] memory documents = userDocuments[_user];
        bool hasValidVerification = false;
        
        for (uint256 i = 0; i < documents.length; i++) {
            Verification memory verification = verifications[_user][documents[i]];
            
            // Check if verification is valid and not expired
            if (verification.isVerified && 
                (block.timestamp - verification.timestamp) <= VERIFICATION_VALIDITY_PERIOD) {
                hasValidVerification = true;
                break;
            }
        }
        
        bool previousStatus = userProfiles[_user].isVerified;
        userProfiles[_user].isVerified = hasValidVerification;
        userProfiles[_user].isActive = true;
        
        // Emit event if status changed
        if (previousStatus != hasValidVerification) {
            emit UserStatusChanged(_user, hasValidVerification, block.timestamp);
        }
    }
    
    /**
     * @dev Get verification details for a specific document
     * @param _user Address of the user
     * @param _documentHash Hash of the document
     * @return Verification details
     */
    function getVerification(address _user, bytes32 _documentHash) 
        external view returns (
            bytes32 documentHash,
            string memory ipfsHash,
            bool isVerified,
            uint256 timestamp,
            address verifier,
            string memory documentType,
            uint8 confidenceScore
        ) {
        require(verifications[_user][_documentHash].exists, "Verification does not exist");
        
        Verification memory verification = verifications[_user][_documentHash];
        
        return (
            verification.documentHash,
            verification.ipfsHash,
            verification.isVerified,
            verification.timestamp,
            verification.verifier,
            verification.documentType,
            verification.confidenceScore
        );
    }
    
    /**
     * @dev Get user profile information
     * @param _user Address of the user
     * @return User profile details
     */
    function getUserProfile(address _user) 
        external view returns (
            bool isVerified,
            uint256 verificationCount,
            uint256 lastVerification,
            bool isActive
        ) {
        UserProfile memory profile = userProfiles[_user];
        
        return (
            profile.isVerified,
            profile.verificationCount,
            profile.lastVerification,
            profile.isActive
        );
    }
    
    /**
     * @dev Get all document hashes for a user
     * @param _user Address of the user
     * @return Array of document hashes
     */
    function getUserDocuments(address _user) external view returns (bytes32[] memory) {
        return userDocuments[_user];
    }
    
    /**
     * @dev Check if a document hash is verified
     * @param _user Address of the user
     * @param _documentHash Hash of the document
     * @return Verification status
     */
    function isDocumentVerified(address _user, bytes32 _documentHash) external view returns (bool) {
        if (!verifications[_user][_documentHash].exists) {
            return false;
        }
        
        Verification memory verification = verifications[_user][_documentHash];
        
        // Check if verification is still valid (not expired)
        bool isValid = (block.timestamp - verification.timestamp) <= VERIFICATION_VALIDITY_PERIOD;
        
        return verification.isVerified && isValid;
    }
    
    /**
     * @dev Check if a user is verified
     * @param _user Address of the user
     * @return Verification status
     */
    function isUserVerified(address _user) external view returns (bool) {
        return userProfiles[_user].isVerified;
    }
    
    /**
     * @dev Add an authorized verifier
     * @param _verifier Address of the verifier to authorize
     */
    function addAuthorizedVerifier(address _verifier) external onlyAdmin {
        require(_verifier != address(0), "Invalid verifier address");
        authorizedVerifiers[_verifier] = true;
    }
    
    /**
     * @dev Remove an authorized verifier
     * @param _verifier Address of the verifier to remove
     */
    function removeAuthorizedVerifier(address _verifier) external onlyAdmin {
        require(_verifier != owner, "Cannot remove owner");
        authorizedVerifiers[_verifier] = false;
    }
    
    /**
     * @dev Check if an address is an authorized verifier
     * @param _verifier Address to check
     * @return Authorization status
     */
    function isAuthorizedVerifier(address _verifier) external view returns (bool) {
        return authorizedVerifiers[_verifier];
    }
    
    /**
     * @dev Change admin address
     * @param _newAdmin Address of the new admin
     */
    function changeAdmin(address _newAdmin) external onlyOwner {
        require(_newAdmin != address(0), "Invalid admin address");
        admin = _newAdmin;
        authorizedVerifiers[_newAdmin] = true;
    }
    
    /**
     * @dev Transfer ownership
     * @param _newOwner Address of the new owner
     */
    function transferOwnership(address _newOwner) external onlyOwner {
        require(_newOwner != address(0), "Invalid owner address");
        owner = _newOwner;
        authorizedVerifiers[_newOwner] = true;
    }
    
    /**
     * @dev Deactivate a user account
     * @param _user Address of the user to deactivate
     */
    function deactivateUser(address _user) external onlyAdmin {
        userProfiles[_user].isActive = false;
        userProfiles[_user].isVerified = false;
        
        emit UserStatusChanged(_user, false, block.timestamp);
    }
    
    /**
     * @dev Get contract statistics
     * @return Total number of verifications and verified users
     */
    function getContractStats() external view returns (uint256 totalVerifications, uint256 verifiedUsers) {
        // This is a simplified implementation
        // In a real contract, you might want to maintain these counters
        return (0, 0);
    }
    
    /**
     * @dev Emergency pause function
     */
    function pause() external onlyOwner {
        // Implement pause functionality if needed
    }
    
    /**
     * @dev Emergency unpause function
     */
    function unpause() external onlyOwner {
        // Implement unpause functionality if needed
    }
}