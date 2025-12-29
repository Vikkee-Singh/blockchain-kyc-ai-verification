"""
Blockchain Client for KYC Verification System

This module handles interactions with Ethereum blockchain and smart contracts.
"""

import json
import logging
from typing import Dict, List, Optional, Any, Tuple
from pathlib import Path
from web3 import Web3
from web3.contract import Contract
from eth_account import Account
import os
from datetime import datetime

logger = logging.getLogger(__name__)


class BlockchainClient:
    """
    Client for interacting with blockchain and smart contracts.
    """
    
    def __init__(self, config_path: str = "config/blockchain_config.json"):
        """
        Initialize blockchain client.
        
        Args:
            config_path: Path to blockchain configuration file
        """
        self.config = self._load_config(config_path)
        self.w3 = None
        self.kyc_registry_contract = None
        self.document_verification_contract = None
        self.identity_registry_contract = None
        self.account = None
        
        self._initialize_connection()
        self._load_contracts()
    
    def _load_config(self, config_path: str) -> Dict[str, Any]:
        """Load blockchain configuration."""
        try:
            with open(config_path, 'r') as f:
                config = json.load(f)
            
            # Set default values if not provided
            default_config = {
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
            
            # Merge with defaults
            for key, value in default_config.items():
                if key not in config:
                    config[key] = value
            
            return config
            
        except FileNotFoundError:
            logger.warning(f"Config file {config_path} not found. Using default configuration.")
            return {
                "rpc_url": "http://localhost:8545",
                "chain_id": 1337,
                "gas_limit": 6721975,
                "gas_price": 20000000000,
                "contracts": {}
            }
        except Exception as e:
            logger.error(f"Error loading config: {str(e)}")
            raise
    
    def _initialize_connection(self):
        """Initialize Web3 connection."""
        try:
            self.w3 = Web3(Web3.HTTPProvider(self.config["rpc_url"]))
            
            if not self.w3.is_connected():
                raise ConnectionError("Unable to connect to blockchain network")
            
            logger.info(f"Connected to blockchain network at {self.config['rpc_url']}")
            
            # Set up account if private key is provided
            private_key = os.getenv('BLOCKCHAIN_PRIVATE_KEY')
            if private_key:
                self.account = Account.from_key(private_key)
                logger.info(f"Account loaded: {self.account.address}")
            else:
                logger.warning("No private key provided. Some operations may not be available.")
                
        except Exception as e:
            logger.error(f"Error initializing blockchain connection: {str(e)}")
            raise
    
    def _load_contracts(self):
        """Load smart contract instances."""
        try:
            # Load KYC Registry contract
            if "kyc_registry" in self.config["contracts"]:
                kyc_config = self.config["contracts"]["kyc_registry"]
                if kyc_config.get("address") and kyc_config.get("abi_path"):
                    kyc_abi = self._load_abi(kyc_config["abi_path"])
                    self.kyc_registry_contract = self.w3.eth.contract(
                        address=kyc_config["address"],
                        abi=kyc_abi
                    )
                    logger.info("KYC Registry contract loaded")
            
            # Load Document Verification contract
            if "document_verification" in self.config["contracts"]:
                doc_config = self.config["contracts"]["document_verification"]
                if doc_config.get("address") and doc_config.get("abi_path"):
                    doc_abi = self._load_abi(doc_config["abi_path"])
                    self.document_verification_contract = self.w3.eth.contract(
                        address=doc_config["address"],
                        abi=doc_abi
                    )
                    logger.info("Document Verification contract loaded")

            # Load Identity Registry contract
            if "identity_registry" in self.config["contracts"]:
                id_config = self.config["contracts"]["identity_registry"]
                if id_config.get("address") and id_config.get("abi_path"):
                    id_abi = self._load_abi(id_config["abi_path"])
                    self.identity_registry_contract = self.w3.eth.contract(
                        address=id_config["address"],
                        abi=id_abi
                    )
                    logger.info("Identity Registry contract loaded")
                    
        except Exception as e:
            logger.error(f"Error loading contracts: {str(e)}")
    
    def _load_abi(self, abi_path: str) -> List[Dict]:
        """Load contract ABI from file."""
        try:
            with open(abi_path, 'r') as f:
                abi_data = json.load(f)
            
            # Handle different ABI file formats
            if isinstance(abi_data, dict) and 'abi' in abi_data:
                return abi_data['abi']
            elif isinstance(abi_data, list):
                return abi_data
            else:
                raise ValueError("Invalid ABI format")
                
        except FileNotFoundError:
            logger.error(f"ABI file not found: {abi_path}")
            return []
        except Exception as e:
            logger.error(f"Error loading ABI from {abi_path}: {str(e)}")
            return []
    
    def register_verification(self, user_address: str, document_hash: str, 
                            ipfs_hash: str, is_verified: bool, 
                            document_type: str, confidence_score: int) -> Dict[str, Any]:
        """
        Register a verification on the KYC Registry contract.
        
        Args:
            user_address: Address of the user being verified
            document_hash: Hash of the document
            ipfs_hash: IPFS hash for document storage
            is_verified: Verification status
            document_type: Type of document
            confidence_score: AI confidence score (0-100)
            
        Returns:
            Transaction result
        """
        try:
            if not self.kyc_registry_contract:
                return {
                    'success': False,
                    'error': 'KYC Registry contract not available'
                }
            
            if not self.account:
                return {
                    'success': False,
                    'error': 'No account configured for transactions'
                }
            
            # Convert document hash to bytes32
            doc_hash_bytes = self.w3.keccak(text=document_hash)
            
            # Build transaction
            function_call = self.kyc_registry_contract.functions.addVerification(
                user_address,
                doc_hash_bytes,
                ipfs_hash,
                is_verified,
                document_type,
                confidence_score
            )
            
            # Estimate gas
            gas_estimate = function_call.estimate_gas({'from': self.account.address})
            
            # Build transaction
            transaction = function_call.build_transaction({
                'chainId': self.config["chain_id"],
                'gas': min(gas_estimate + 50000, self.config["gas_limit"]),
                'gasPrice': self.config["gas_price"],
                'nonce': self.w3.eth.get_transaction_count(self.account.address),
                'from': self.account.address
            })
            
            # Sign and send transaction
            signed_txn = self.w3.eth.account.sign_transaction(transaction, self.account.key)
            tx_hash = self.w3.eth.send_raw_transaction(signed_txn.rawTransaction)
            
            # Wait for transaction receipt
            receipt = self.w3.eth.wait_for_transaction_receipt(tx_hash)
            
            return {
                'success': True,
                'transaction_hash': receipt.transactionHash.hex(),
                'block_number': receipt.blockNumber,
                'gas_used': receipt.gasUsed,
                'status': receipt.status
            }
            
        except Exception as e:
            logger.error(f"Error registering verification: {str(e)}")
            return {
                'success': False,
                'error': str(e)
            }
    
    def store_document(self, document_hash: str, ipfs_hash: str, 
                      document_type: str, metadata: str = "") -> Dict[str, Any]:
        """
        Store a document hash on the Document Verification contract.
        
        Args:
            document_hash: Hash of the document
            ipfs_hash: IPFS hash for document storage
            document_type: Type of document
            metadata: Additional metadata
            
        Returns:
            Transaction result
        """
        try:
            if not self.document_verification_contract:
                return {
                    'success': False,
                    'error': 'Document Verification contract not available'
                }
            
            if not self.account:
                return {
                    'success': False,
                    'error': 'No account configured for transactions'
                }
            
            # Convert document hash to bytes32
            doc_hash_bytes = self.w3.keccak(text=document_hash)
            
            # Build transaction
            function_call = self.document_verification_contract.functions.storeDocument(
                doc_hash_bytes,
                ipfs_hash,
                document_type,
                metadata
            )
            
            # Estimate gas
            gas_estimate = function_call.estimate_gas({'from': self.account.address})
            
            # Build transaction
            transaction = function_call.build_transaction({
                'chainId': self.config["chain_id"],
                'gas': min(gas_estimate + 50000, self.config["gas_limit"]),
                'gasPrice': self.config["gas_price"],
                'nonce': self.w3.eth.get_transaction_count(self.account.address),
                'from': self.account.address
            })
            
            # Sign and send transaction
            signed_txn = self.w3.eth.account.sign_transaction(transaction, self.account.key)
            tx_hash = self.w3.eth.send_raw_transaction(signed_txn.rawTransaction)
            
            # Wait for transaction receipt
            receipt = self.w3.eth.wait_for_transaction_receipt(tx_hash)
            
            return {
                'success': True,
                'transaction_hash': receipt.transactionHash.hex(),
                'block_number': receipt.blockNumber,
                'gas_used': receipt.gasUsed,
                'status': receipt.status
            }
            
        except Exception as e:
            logger.error(f"Error storing document: {str(e)}")
            return {
                'success': False,
                'error': str(e)
            }
    
    def verify_document_on_chain(self, document_hash: str, is_valid: bool, 
                                confidence_score: int, notes: str = "") -> Dict[str, Any]:
        """
        Verify a document on the blockchain.
        
        Args:
            document_hash: Hash of the document
            is_valid: Verification result
            confidence_score: AI confidence score
            notes: Additional notes
            
        Returns:
            Transaction result
        """
        try:
            if not self.document_verification_contract:
                return {
                    'success': False,
                    'error': 'Document Verification contract not available'
                }
            
            # Convert document hash to bytes32
            doc_hash_bytes = self.w3.keccak(text=document_hash)
            
            # Build transaction
            function_call = self.document_verification_contract.functions.verifyDocument(
                doc_hash_bytes,
                is_valid,
                confidence_score,
                notes
            )
            
            # Execute transaction
            result = self._execute_transaction(function_call)
            return result
            
        except Exception as e:
            logger.error(f"Error verifying document on chain: {str(e)}")
            return {
                'success': False,
                'error': str(e)
            }
    
    def get_verification_status(self, user_address: str, document_hash: str) -> Dict[str, Any]:
        """
        Get verification status from blockchain.
        
        Args:
            user_address: Address of the user
            document_hash: Hash of the document
            
        Returns:
            Verification status
        """
        try:
            if not self.kyc_registry_contract:
                return {
                    'success': False,
                    'error': 'KYC Registry contract not available'
                }
            
            # Convert document hash to bytes32
            doc_hash_bytes = self.w3.keccak(text=document_hash)
            
            # Call contract function
            verification_data = self.kyc_registry_contract.functions.getVerification(
                user_address, doc_hash_bytes
            ).call()
            
            return {
                'success': True,
                'verification': {
                    'document_hash': verification_data[0].hex(),
                    'ipfs_hash': verification_data[1],
                    'is_verified': verification_data[2],
                    'timestamp': verification_data[3],
                    'verifier': verification_data[4],
                    'document_type': verification_data[5],
                    'confidence_score': verification_data[6]
                }
            }
            
        except Exception as e:
            logger.error(f"Error getting verification status: {str(e)}")
            return {
                'success': False,
                'error': str(e)
            }
    
    def get_user_profile(self, user_address: str) -> Dict[str, Any]:
        """
        Get user profile from blockchain.
        
        Args:
            user_address: Address of the user
            
        Returns:
            User profile data
        """
        try:
            if not self.kyc_registry_contract:
                return {
                    'success': False,
                    'error': 'KYC Registry contract not available'
                }
            
            # Call contract function
            profile_data = self.kyc_registry_contract.functions.getUserProfile(
                user_address
            ).call()
            
            return {
                'success': True,
                'profile': {
                    'is_verified': profile_data[0],
                    'verification_count': profile_data[1],
                    'last_verification': profile_data[2],
                    'is_active': profile_data[3]
                }
            }
            
        except Exception as e:
            logger.error(f"Error getting user profile: {str(e)}")
            return {
                'success': False,
                'error': str(e)
            }
    
    def is_document_verified(self, user_address: str, document_hash: str) -> bool:
        """
        Check if a document is verified on blockchain.
        
        Args:
            user_address: Address of the user
            document_hash: Hash of the document
            
        Returns:
            Verification status
        """
        try:
            if not self.kyc_registry_contract:
                return False
            
            # Convert document hash to bytes32
            doc_hash_bytes = self.w3.keccak(text=document_hash)
            
            # Call contract function
            is_verified = self.kyc_registry_contract.functions.isDocumentVerified(
                user_address, doc_hash_bytes
            ).call()
            
            return is_verified
            
        except Exception as e:
            logger.error(f"Error checking document verification: {str(e)}")
            return False
    
    def get_document_details(self, document_hash: str) -> Dict[str, Any]:
        """
        Get document details from blockchain.
        
        Args:
            document_hash: Hash of the document
            
        Returns:
            Document details
        """
        try:
            if not self.document_verification_contract:
                return {
                    'success': False,
                    'error': 'Document Verification contract not available'
                }
            
            # Convert document hash to bytes32
            doc_hash_bytes = self.w3.keccak(text=document_hash)
            
            # Call contract function
            document_data = self.document_verification_contract.functions.getDocument(
                doc_hash_bytes
            ).call()
            
            return {
                'success': True,
                'document': {
                    'document_hash': document_data[0].hex(),
                    'ipfs_hash': document_data[1],
                    'owner': document_data[2],
                    'document_type': document_data[3],
                    'created_at': document_data[4],
                    'is_valid': document_data[5],
                    'is_revoked': document_data[6],
                    'verified_by': document_data[7],
                    'confidence_score': document_data[8],
                    'verified_at': document_data[9],
                    'metadata': document_data[10]
                }
            }
            
        except Exception as e:
            logger.error(f"Error getting document details: {str(e)}")
            return {
                'success': False,
                'error': str(e)
            }
    
    def _execute_transaction(self, function_call) -> Dict[str, Any]:
        """Execute a contract function call as transaction."""
        try:
            if not self.account:
                return {
                    'success': False,
                    'error': 'No account configured for transactions'
                }
            
            # Estimate gas
            gas_estimate = function_call.estimate_gas({'from': self.account.address})
            
            # Build transaction
            transaction = function_call.build_transaction({
                'chainId': self.config["chain_id"],
                'gas': min(gas_estimate + 50000, self.config["gas_limit"]),
                'gasPrice': self.config["gas_price"],
                'nonce': self.w3.eth.get_transaction_count(self.account.address),
                'from': self.account.address
            })
            
            # Sign and send transaction
            signed_txn = self.w3.eth.account.sign_transaction(transaction, self.account.key)
            tx_hash = self.w3.eth.send_raw_transaction(signed_txn.rawTransaction)
            
            # Wait for transaction receipt
            receipt = self.w3.eth.wait_for_transaction_receipt(tx_hash)
            
            return {
                'success': True,
                'transaction_hash': receipt.transactionHash.hex(),
                'block_number': receipt.blockNumber,
                'gas_used': receipt.gasUsed,
                'status': receipt.status
            }
            
        except Exception as e:
            logger.error(f"Error executing transaction: {str(e)}")
            return {
                'success': False,
                'error': str(e)
            }

    # Identity Registry interactions
    def register_identity(self, identity_hash_text: str, metadata: str = "") -> Dict[str, Any]:
        try:
            if not self.identity_registry_contract:
                return {'success': False, 'error': 'Identity Registry contract not available'}
            # Convert hash to bytes32 deterministically from text
            identity_hash = self.w3.keccak(text=identity_hash_text)
            fn = self.identity_registry_contract.functions.registerIdentity(identity_hash, metadata)
            return self._execute_transaction(fn)
        except Exception as e:
            logger.error(f"Error registering identity: {str(e)}")
            return {'success': False, 'error': str(e)}

    def verify_identity(self, identity_hash_text: str) -> Dict[str, Any]:
        try:
            if not self.identity_registry_contract:
                return {'success': False, 'error': 'Identity Registry contract not available'}
            identity_hash = self.w3.keccak(text=identity_hash_text)
            fn = self.identity_registry_contract.functions.verifyIdentity(identity_hash)
            return self._execute_transaction(fn)
        except Exception as e:
            logger.error(f"Error verifying identity: {str(e)}")
            return {'success': False, 'error': str(e)}

    def grant_access(self, institution_address: str, identity_hash_text: str) -> Dict[str, Any]:
        try:
            if not self.identity_registry_contract:
                return {'success': False, 'error': 'Identity Registry contract not available'}
            identity_hash = self.w3.keccak(text=identity_hash_text)
            fn = self.identity_registry_contract.functions.grantAccess(Web3.to_checksum_address(institution_address), identity_hash)
            return self._execute_transaction(fn)
        except Exception as e:
            logger.error(f"Error granting access: {str(e)}")
            return {'success': False, 'error': str(e)}

    def revoke_access(self, institution_address: str, identity_hash_text: str) -> Dict[str, Any]:
        try:
            if not self.identity_registry_contract:
                return {'success': False, 'error': 'Identity Registry contract not available'}
            identity_hash = self.w3.keccak(text=identity_hash_text)
            fn = self.identity_registry_contract.functions.revokeAccess(Web3.to_checksum_address(institution_address), identity_hash)
            return self._execute_transaction(fn)
        except Exception as e:
            logger.error(f"Error revoking access: {str(e)}")
            return {'success': False, 'error': str(e)}

    def get_audit_trail(self, identity_hash_text: str) -> Dict[str, Any]:
        try:
            if not self.identity_registry_contract:
                return {'success': False, 'error': 'Identity Registry contract not available'}
            identity_hash = self.w3.keccak(text=identity_hash_text)
            entries = self.identity_registry_contract.functions.getAuditTrail(identity_hash).call()
            result = []
            for e in entries:
                result.append({
                    'institution': e[0],
                    'identity_hash': e[1].hex(),
                    'timestamp': e[2],
                    'granted': e[3]
                })
            return {'success': True, 'audit_trail': result}
        except Exception as e:
            logger.error(f"Error fetching audit trail: {str(e)}")
            return {'success': False, 'error': str(e)}
    
    def get_contract_stats(self) -> Dict[str, Any]:
        """Get statistics from both contracts."""
        stats = {}
        
        try:
            # Get KYC Registry stats
            if self.kyc_registry_contract:
                # This would depend on the contract implementation
                stats['kyc_registry'] = {
                    'contract_address': self.kyc_registry_contract.address
                }
            
            # Get Document Verification stats
            if self.document_verification_contract:
                contract_stats = self.document_verification_contract.functions.getContractStats().call()
                stats['document_verification'] = {
                    'contract_address': self.document_verification_contract.address,
                    'total_documents': contract_stats[0],
                    'total_verified': contract_stats[1],
                    'total_revoked': contract_stats[2]
                }
            
            return {
                'success': True,
                'stats': stats
            }
            
        except Exception as e:
            logger.error(f"Error getting contract stats: {str(e)}")
            return {
                'success': False,
                'error': str(e)
            }
    
    def get_network_info(self) -> Dict[str, Any]:
        """Get blockchain network information."""
        try:
            latest_block = self.w3.eth.get_block('latest')
            
            return {
                'success': True,
                'network_info': {
                    'is_connected': self.w3.is_connected(),
                    'chain_id': self.w3.eth.chain_id,
                    'latest_block': latest_block.number,
                    'gas_price': self.w3.eth.gas_price,
                    'account_address': self.account.address if self.account else None,
                    'account_balance': self.w3.eth.get_balance(self.account.address) if self.account else 0
                }
            }
            
        except Exception as e:
            logger.error(f"Error getting network info: {str(e)}")
            return {
                'success': False,
                'error': str(e)
            }


# Example usage
if __name__ == "__main__":
    client = BlockchainClient()
    
    # Get network info
    network_info = client.get_network_info()
    print("Network Info:", json.dumps(network_info, indent=2))
    
    # Example document storage
    # result = client.store_document(
    #     "sample_document_hash",
    #     "QmSampleIPFSHash",
    #     "passport",
    #     '{"uploaded_by": "user123"}'
    # )
    # print("Store Result:", json.dumps(result, indent=2))