// SPDX-License-Identifier: MIT
pragma solidity ^0.8.19;

/**
 * @title Identity Registry Smart Contract
 * @dev Stores identity hashes, manages consent, and provides audit trail
 */
contract IdentityRegistry {
    // Events
    event IdentityRegistered(address indexed user, bytes32 indexed identityHash, uint256 timestamp, string metadata);
    event IdentityVerified(address indexed user, bytes32 indexed identityHash, bool verified, uint256 timestamp);
    event AccessGranted(address indexed user, address indexed institution, bytes32 indexed identityHash, uint256 timestamp);
    event AccessRevoked(address indexed user, address indexed institution, bytes32 indexed identityHash, uint256 timestamp);

    struct IdentityRecord {
        bytes32 identityHash;
        uint256 timestamp;
        bool verified;
        string metadata; // optional JSON metadata
        bool exists;
    }

    struct AccessEntry {
        address institution;
        bytes32 identityHash;
        uint256 timestamp;
        bool granted;
    }

    address public owner;
    mapping(address => IdentityRecord) public identities; // user => identity record
    mapping(address => mapping(address => bool)) public accessPermissions; // user => institution => granted
    mapping(bytes32 => AccessEntry[]) public auditTrail; // identityHash => access events

    modifier onlyOwner() {
        require(msg.sender == owner, "Only owner");
        _;
    }

    modifier onlyUser(address _user) {
        require(msg.sender == _user || msg.sender == owner, "Not authorized");
        _;
    }

    constructor() {
        owner = msg.sender;
    }

    function registerIdentity(bytes32 _identityHash, string memory _metadata) external {
        require(_identityHash != bytes32(0), "Invalid hash");
        IdentityRecord storage rec = identities[msg.sender];
        rec.identityHash = _identityHash;
        rec.timestamp = block.timestamp;
        rec.verified = false;
        rec.metadata = _metadata;
        rec.exists = true;
        emit IdentityRegistered(msg.sender, _identityHash, block.timestamp, _metadata);
    }

    function verifyIdentity(bytes32 _identityHash) external onlyOwner {
        // Simplified: owner verifies identity
        require(_identityHash != bytes32(0), "Invalid hash");
        // Find user by identityHash (linear search not feasible on-chain; expect off-chain lookup)
        // For demo purposes, assume caller passes current user's hash
        IdentityRecord storage rec = identities[msg.sender];
        require(rec.identityHash == _identityHash && rec.exists, "Identity not found");
        rec.verified = true;
        emit IdentityVerified(msg.sender, _identityHash, true, block.timestamp);
    }

    function grantAccess(address _institution, bytes32 _identityHash) external {
        require(_institution != address(0), "Invalid institution");
        IdentityRecord storage rec = identities[msg.sender];
        require(rec.exists && rec.identityHash == _identityHash, "Identity mismatch");
        accessPermissions[msg.sender][_institution] = true;
        auditTrail[_identityHash].push(AccessEntry({
            institution: _institution,
            identityHash: _identityHash,
            timestamp: block.timestamp,
            granted: true
        }));
        emit AccessGranted(msg.sender, _institution, _identityHash, block.timestamp);
    }

    function revokeAccess(address _institution, bytes32 _identityHash) external {
        require(_institution != address(0), "Invalid institution");
        IdentityRecord storage rec = identities[msg.sender];
        require(rec.exists && rec.identityHash == _identityHash, "Identity mismatch");
        accessPermissions[msg.sender][_institution] = false;
        auditTrail[_identityHash].push(AccessEntry({
            institution: _institution,
            identityHash: _identityHash,
            timestamp: block.timestamp,
            granted: false
        }));
        emit AccessRevoked(msg.sender, _institution, _identityHash, block.timestamp);
    }

    function hasAccess(address _user, address _institution) external view returns (bool) {
        return accessPermissions[_user][_institution];
    }

    function getAuditTrail(bytes32 _identityHash) external view returns (AccessEntry[] memory) {
        return auditTrail[_identityHash];
    }

    function getIdentity(address _user) external view returns (bytes32 identityHash, uint256 timestamp, bool verified, string memory metadata) {
        IdentityRecord memory rec = identities[_user];
        require(rec.exists, "Identity not found");
        return (rec.identityHash, rec.timestamp, rec.verified, rec.metadata);
    }
}