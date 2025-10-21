"""
IPFS Client for KYC Verification System

This module handles interactions with IPFS for distributed document storage.
"""

import ipfshttpclient
import json
import hashlib
import logging
from typing import Dict, List, Optional, Any, BinaryIO
from pathlib import Path
import mimetypes
import base64
from datetime import datetime

logger = logging.getLogger(__name__)


class IPFSClient:
    """
    Client for interacting with IPFS network for document storage.
    """
    
    def __init__(self, ipfs_url: str = "http://localhost:5001"):
        """
        Initialize IPFS client.
        
        Args:
            ipfs_url: URL of IPFS node API
        """
        self.ipfs_url = ipfs_url
        self.client = None
        self._connect()
    
    def _connect(self):
        """Connect to IPFS node."""
        try:
            self.client = ipfshttpclient.connect(self.ipfs_url)
            
            # Test connection
            node_info = self.client.version()
            logger.info(f"Connected to IPFS node version: {node_info['Version']}")
            
        except Exception as e:
            logger.error(f"Failed to connect to IPFS at {self.ipfs_url}: {str(e)}")
            self.client = None
    
    def upload_document(self, file_path: str, metadata: Optional[Dict[str, Any]] = None) -> Dict[str, Any]:
        """
        Upload a document to IPFS.
        
        Args:
            file_path: Path to the document file
            metadata: Additional metadata to store with the document
            
        Returns:
            Dictionary containing upload results
        """
        try:
            if not self.client:
                return {
                    'success': False,
                    'error': 'IPFS client not connected'
                }
            
            file_path = Path(file_path)
            if not file_path.exists():
                return {
                    'success': False,
                    'error': 'File does not exist'
                }
            
            # Calculate file hash
            file_hash = self._calculate_file_hash(file_path)
            
            # Get file info
            file_stats = file_path.stat()
            mime_type, _ = mimetypes.guess_type(str(file_path))
            
            # Prepare metadata
            upload_metadata = {
                'filename': file_path.name,
                'size': file_stats.st_size,
                'mime_type': mime_type,
                'upload_timestamp': datetime.now().isoformat(),
                'file_hash': file_hash
            }
            
            if metadata:
                upload_metadata.update(metadata)
            
            # Upload file to IPFS
            with open(file_path, 'rb') as file:
                ipfs_result = self.client.add(file)
            
            ipfs_hash = ipfs_result['Hash']
            
            # Upload metadata as separate file
            metadata_json = json.dumps(upload_metadata, indent=2)
            metadata_result = self.client.add_json(upload_metadata)
            metadata_hash = metadata_result
            
            # Pin the files to ensure they stay in the network
            self.client.pin.add(ipfs_hash)
            self.client.pin.add(metadata_hash)
            
            logger.info(f"File uploaded to IPFS: {ipfs_hash}")
            
            return {
                'success': True,
                'ipfs_hash': ipfs_hash,
                'metadata_hash': metadata_hash,
                'file_size': file_stats.st_size,
                'file_hash': file_hash,
                'metadata': upload_metadata
            }
            
        except Exception as e:
            logger.error(f"Error uploading document to IPFS: {str(e)}")
            return {
                'success': False,
                'error': str(e)
            }
    
    def download_document(self, ipfs_hash: str, output_path: Optional[str] = None) -> Dict[str, Any]:
        """
        Download a document from IPFS.
        
        Args:
            ipfs_hash: IPFS hash of the document
            output_path: Optional path to save the file
            
        Returns:
            Dictionary containing download results
        """
        try:
            if not self.client:
                return {
                    'success': False,
                    'error': 'IPFS client not connected'
                }
            
            # Download file content
            file_content = self.client.cat(ipfs_hash)
            
            # Determine output path
            if not output_path:
                output_path = f"downloads/{ipfs_hash}"
            
            output_path = Path(output_path)
            output_path.parent.mkdir(parents=True, exist_ok=True)
            
            # Save file
            with open(output_path, 'wb') as f:
                f.write(file_content)
            
            logger.info(f"File downloaded from IPFS: {ipfs_hash} -> {output_path}")
            
            return {
                'success': True,
                'ipfs_hash': ipfs_hash,
                'output_path': str(output_path),
                'file_size': len(file_content)
            }
            
        except Exception as e:
            logger.error(f"Error downloading document from IPFS: {str(e)}")
            return {
                'success': False,
                'error': str(e)
            }
    
    def get_document_content(self, ipfs_hash: str) -> Dict[str, Any]:
        """
        Get document content as bytes without saving to file.
        
        Args:
            ipfs_hash: IPFS hash of the document
            
        Returns:
            Dictionary containing document content
        """
        try:
            if not self.client:
                return {
                    'success': False,
                    'error': 'IPFS client not connected'
                }
            
            # Get file content
            file_content = self.client.cat(ipfs_hash)
            
            return {
                'success': True,
                'ipfs_hash': ipfs_hash,
                'content': file_content,
                'size': len(file_content)
            }
            
        except Exception as e:
            logger.error(f"Error getting document content from IPFS: {str(e)}")
            return {
                'success': False,
                'error': str(e)
            }
    
    def get_metadata(self, metadata_hash: str) -> Dict[str, Any]:
        """
        Get document metadata from IPFS.
        
        Args:
            metadata_hash: IPFS hash of the metadata
            
        Returns:
            Dictionary containing metadata
        """
        try:
            if not self.client:
                return {
                    'success': False,
                    'error': 'IPFS client not connected'
                }
            
            # Get metadata
            metadata = self.client.get_json(metadata_hash)
            
            return {
                'success': True,
                'metadata_hash': metadata_hash,
                'metadata': metadata
            }
            
        except Exception as e:
            logger.error(f"Error getting metadata from IPFS: {str(e)}")
            return {
                'success': False,
                'error': str(e)
            }
    
    def verify_document(self, ipfs_hash: str, expected_hash: Optional[str] = None) -> Dict[str, Any]:
        """
        Verify document integrity on IPFS.
        
        Args:
            ipfs_hash: IPFS hash of the document
            expected_hash: Expected file hash for verification
            
        Returns:
            Dictionary containing verification results
        """
        try:
            if not self.client:
                return {
                    'success': False,
                    'error': 'IPFS client not connected'
                }
            
            # Check if file exists on IPFS
            try:
                file_stat = self.client.object.stat(ipfs_hash)
                exists = True
            except:
                exists = False
            
            if not exists:
                return {
                    'success': False,
                    'error': 'Document not found on IPFS'
                }
            
            # Get file content and calculate hash
            file_content = self.client.cat(ipfs_hash)
            actual_hash = hashlib.sha256(file_content).hexdigest()
            
            # Verify hash if provided
            hash_matches = True
            if expected_hash:
                hash_matches = actual_hash == expected_hash
            
            return {
                'success': True,
                'ipfs_hash': ipfs_hash,
                'exists': exists,
                'file_size': len(file_content),
                'actual_hash': actual_hash,
                'expected_hash': expected_hash,
                'hash_matches': hash_matches,
                'is_valid': exists and hash_matches
            }
            
        except Exception as e:
            logger.error(f"Error verifying document on IPFS: {str(e)}")
            return {
                'success': False,
                'error': str(e)
            }
    
    def pin_document(self, ipfs_hash: str) -> Dict[str, Any]:
        """
        Pin a document to ensure it stays in the IPFS network.
        
        Args:
            ipfs_hash: IPFS hash of the document
            
        Returns:
            Dictionary containing pin results
        """
        try:
            if not self.client:
                return {
                    'success': False,
                    'error': 'IPFS client not connected'
                }
            
            # Pin the file
            self.client.pin.add(ipfs_hash)
            
            logger.info(f"Document pinned: {ipfs_hash}")
            
            return {
                'success': True,
                'ipfs_hash': ipfs_hash,
                'pinned': True
            }
            
        except Exception as e:
            logger.error(f"Error pinning document: {str(e)}")
            return {
                'success': False,
                'error': str(e)
            }
    
    def unpin_document(self, ipfs_hash: str) -> Dict[str, Any]:
        """
        Unpin a document from IPFS.
        
        Args:
            ipfs_hash: IPFS hash of the document
            
        Returns:
            Dictionary containing unpin results
        """
        try:
            if not self.client:
                return {
                    'success': False,
                    'error': 'IPFS client not connected'
                }
            
            # Unpin the file
            self.client.pin.rm(ipfs_hash)
            
            logger.info(f"Document unpinned: {ipfs_hash}")
            
            return {
                'success': True,
                'ipfs_hash': ipfs_hash,
                'unpinned': True
            }
            
        except Exception as e:
            logger.error(f"Error unpinning document: {str(e)}")
            return {
                'success': False,
                'error': str(e)
            }
    
    def list_pins(self) -> Dict[str, Any]:
        """
        List all pinned documents.
        
        Returns:
            Dictionary containing list of pinned documents
        """
        try:
            if not self.client:
                return {
                    'success': False,
                    'error': 'IPFS client not connected'
                }
            
            # Get list of pinned objects
            pins = list(self.client.pin.ls()['Keys'].keys())
            
            return {
                'success': True,
                'pinned_documents': pins,
                'count': len(pins)
            }
            
        except Exception as e:
            logger.error(f"Error listing pins: {str(e)}")
            return {
                'success': False,
                'error': str(e)
            }
    
    def get_node_info(self) -> Dict[str, Any]:
        """
        Get IPFS node information.
        
        Returns:
            Dictionary containing node information
        """
        try:
            if not self.client:
                return {
                    'success': False,
                    'error': 'IPFS client not connected'
                }
            
            # Get node version and ID
            version_info = self.client.version()
            node_id = self.client.id()
            
            return {
                'success': True,
                'node_info': {
                    'version': version_info['Version'],
                    'commit': version_info.get('Commit', ''),
                    'node_id': node_id['ID'],
                    'addresses': node_id.get('Addresses', []),
                    'agent_version': node_id.get('AgentVersion', ''),
                    'protocol_version': node_id.get('ProtocolVersion', '')
                }
            }
            
        except Exception as e:
            logger.error(f"Error getting node info: {str(e)}")
            return {
                'success': False,
                'error': str(e)
            }
    
    def _calculate_file_hash(self, file_path: Path) -> str:
        """Calculate SHA-256 hash of a file."""
        try:
            hash_sha256 = hashlib.sha256()
            with open(file_path, "rb") as f:
                for chunk in iter(lambda: f.read(4096), b""):
                    hash_sha256.update(chunk)
            return hash_sha256.hexdigest()
        except Exception as e:
            logger.error(f"Error calculating file hash: {str(e)}")
            return ""
    
    def upload_from_bytes(self, data: bytes, filename: str, 
                         metadata: Optional[Dict[str, Any]] = None) -> Dict[str, Any]:
        """
        Upload data from bytes to IPFS.
        
        Args:
            data: Bytes data to upload
            filename: Name for the file
            metadata: Additional metadata
            
        Returns:
            Dictionary containing upload results
        """
        try:
            if not self.client:
                return {
                    'success': False,
                    'error': 'IPFS client not connected'
                }
            
            # Calculate data hash
            data_hash = hashlib.sha256(data).hexdigest()
            
            # Prepare metadata
            upload_metadata = {
                'filename': filename,
                'size': len(data),
                'upload_timestamp': datetime.now().isoformat(),
                'data_hash': data_hash
            }
            
            if metadata:
                upload_metadata.update(metadata)
            
            # Upload data to IPFS
            ipfs_result = self.client.add_bytes(data)
            ipfs_hash = ipfs_result
            
            # Upload metadata
            metadata_result = self.client.add_json(upload_metadata)
            metadata_hash = metadata_result
            
            # Pin the files
            self.client.pin.add(ipfs_hash)
            self.client.pin.add(metadata_hash)
            
            logger.info(f"Data uploaded to IPFS: {ipfs_hash}")
            
            return {
                'success': True,
                'ipfs_hash': ipfs_hash,
                'metadata_hash': metadata_hash,
                'data_size': len(data),
                'data_hash': data_hash,
                'metadata': upload_metadata
            }
            
        except Exception as e:
            logger.error(f"Error uploading data to IPFS: {str(e)}")
            return {
                'success': False,
                'error': str(e)
            }
    
    def get_file_info(self, ipfs_hash: str) -> Dict[str, Any]:
        """
        Get file information from IPFS.
        
        Args:
            ipfs_hash: IPFS hash of the file
            
        Returns:
            Dictionary containing file information
        """
        try:
            if not self.client:
                return {
                    'success': False,
                    'error': 'IPFS client not connected'
                }
            
            # Get file statistics
            file_stat = self.client.object.stat(ipfs_hash)
            
            return {
                'success': True,
                'ipfs_hash': ipfs_hash,
                'file_info': {
                    'hash': file_stat.get('Hash', ipfs_hash),
                    'size': file_stat.get('DataSize', 0),
                    'cumulative_size': file_stat.get('CumulativeSize', 0),
                    'blocks': file_stat.get('NumLinks', 0)
                }
            }
            
        except Exception as e:
            logger.error(f"Error getting file info: {str(e)}")
            return {
                'success': False,
                'error': str(e)
            }
    
    def is_connected(self) -> bool:
        """Check if IPFS client is connected."""
        try:
            if not self.client:
                return False
            
            # Test connection with a simple call
            self.client.version()
            return True
            
        except Exception:
            return False


# Example usage
if __name__ == "__main__":
    ipfs_client = IPFSClient()
    
    # Test connection
    if ipfs_client.is_connected():
        print("Connected to IPFS")
        
        # Get node info
        node_info = ipfs_client.get_node_info()
        print("Node Info:", json.dumps(node_info, indent=2))
        
        # Example upload (uncomment to test)
        # result = ipfs_client.upload_document("sample_document.pdf")
        # print("Upload Result:", json.dumps(result, indent=2))
    else:
        print("Failed to connect to IPFS")