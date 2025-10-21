"""
Test suite for Blockchain module
"""

import pytest
import json
from unittest.mock import patch, MagicMock
from src.blockchain.blockchain_client import BlockchainClient
from src.blockchain.ipfs_client import IPFSClient


class TestBlockchainClient:
    """Test cases for BlockchainClient class."""
    
    @pytest.fixture
    def mock_config(self):
        """Mock blockchain configuration."""
        return {
            "rpc_url": "http://localhost:8545",
            "chain_id": 1337,
            "gas_limit": 6721975,
            "gas_price": 20000000000,
            "contracts": {
                "kyc_registry": {
                    "address": "0x1234567890123456789012345678901234567890",
                    "abi_path": "test_abi.json"
                }
            }
        }
    
    @patch('src.blockchain.blockchain_client.Web3')
    def test_initialization(self, mock_web3, mock_config):
        """Test BlockchainClient initialization."""
        mock_web3_instance = MagicMock()
        mock_web3.HTTPProvider.return_value = MagicMock()
        mock_web3.return_value = mock_web3_instance
        mock_web3_instance.is_connected.return_value = True
        
        with patch.object(BlockchainClient, '_load_config', return_value=mock_config):
            client = BlockchainClient()
            
            assert client.config == mock_config
            assert client.w3 is not None
    
    @patch('src.blockchain.blockchain_client.Web3')
    def test_register_verification_success(self, mock_web3, mock_config):
        """Test successful verification registration."""
        mock_web3_instance = MagicMock()
        mock_web3.return_value = mock_web3_instance
        mock_web3_instance.is_connected.return_value = True
        
        # Mock contract
        mock_contract = MagicMock()
        mock_web3_instance.eth.contract.return_value = mock_contract
        
        # Mock transaction
        mock_function = MagicMock()
        mock_contract.functions.addVerification.return_value = mock_function
        mock_function.estimate_gas.return_value = 100000
        mock_function.build_transaction.return_value = {'nonce': 0}
        
        # Mock account
        mock_account = MagicMock()
        mock_account.address = "0x" + "1" * 40
        mock_account.key = "0x" + "a" * 64
        
        # Mock receipt
        mock_receipt = MagicMock()
        mock_receipt.transactionHash.hex.return_value = "0x" + "b" * 64
        mock_receipt.blockNumber = 12345
        mock_receipt.gasUsed = 95000
        mock_receipt.status = 1
        
        mock_web3_instance.eth.wait_for_transaction_receipt.return_value = mock_receipt
        mock_web3_instance.eth.get_transaction_count.return_value = 0
        mock_web3_instance.eth.send_raw_transaction.return_value = "0x" + "c" * 64
        mock_web3_instance.eth.account.sign_transaction.return_value = MagicMock(rawTransaction="0x" + "d" * 64)
        
        with patch.object(BlockchainClient, '_load_config', return_value=mock_config):
            client = BlockchainClient()
            client.kyc_registry_contract = mock_contract
            client.account = mock_account
            
            result = client.register_verification(
                "0x" + "2" * 40,
                "document_hash",
                "ipfs_hash",
                True,
                "passport",
                85
            )
            
            assert result['success'] is True
            assert 'transaction_hash' in result
    
    def test_register_verification_no_contract(self, mock_config):
        """Test verification registration without contract."""
        with patch.object(BlockchainClient, '_load_config', return_value=mock_config):
            with patch.object(BlockchainClient, '_initialize_connection'):
                client = BlockchainClient()
                client.kyc_registry_contract = None
                
                result = client.register_verification(
                    "0x" + "2" * 40,
                    "document_hash",
                    "ipfs_hash",
                    True,
                    "passport",
                    85
                )
                
                assert result['success'] is False
                assert 'KYC Registry contract not available' in result['error']
    
    def test_get_verification_status(self, mock_config):
        """Test getting verification status."""
        mock_contract = MagicMock()
        mock_contract.functions.getVerification.return_value.call.return_value = [
            b'\x12' * 32,  # document hash
            "ipfs_hash",    # ipfs hash
            True,           # is_verified
            1634567890,     # timestamp
            "0x" + "3" * 40, # verifier
            "passport",     # document_type
            85              # confidence_score
        ]
        
        with patch.object(BlockchainClient, '_load_config', return_value=mock_config):
            with patch.object(BlockchainClient, '_initialize_connection'):
                client = BlockchainClient()
                client.kyc_registry_contract = mock_contract
                
                result = client.get_verification_status(
                    "0x" + "2" * 40,
                    "document_hash"
                )
                
                assert result['success'] is True
                assert 'verification' in result


class TestIPFSClient:
    """Test cases for IPFSClient class."""
    
    @patch('src.blockchain.ipfs_client.ipfshttpclient')
    def test_initialization_success(self, mock_ipfs):
        """Test successful IPFS client initialization."""
        mock_client = MagicMock()
        mock_ipfs.connect.return_value = mock_client
        mock_client.version.return_value = {'Version': '0.9.0'}
        
        client = IPFSClient()
        
        assert client.client is not None
        mock_ipfs.connect.assert_called_once()
    
    @patch('src.blockchain.ipfs_client.ipfshttpclient')
    def test_initialization_failure(self, mock_ipfs):
        """Test IPFS client initialization failure."""
        mock_ipfs.connect.side_effect = Exception("Connection failed")
        
        client = IPFSClient()
        
        assert client.client is None
    
    @patch('src.blockchain.ipfs_client.ipfshttpclient')
    @patch('builtins.open', create=True)
    @patch('os.path.exists')
    def test_upload_document_success(self, mock_exists, mock_open, mock_ipfs):
        """Test successful document upload."""
        mock_exists.return_value = True
        mock_client = MagicMock()
        mock_ipfs.connect.return_value = mock_client
        mock_client.version.return_value = {'Version': '0.9.0'}
        mock_client.add.return_value = {'Hash': 'QmTest123'}
        mock_client.add_json.return_value = 'QmMetadata456'
        
        # Mock file operations
        mock_file = MagicMock()
        mock_file.stat.return_value.st_size = 1024
        mock_open.return_value.__enter__.return_value = mock_file
        
        with patch('pathlib.Path.exists', return_value=True):
            with patch('pathlib.Path.stat') as mock_stat:
                mock_stat.return_value.st_size = 1024
                
                client = IPFSClient()
                
                with patch.object(client, '_calculate_file_hash', return_value='abcdef123'):
                    result = client.upload_document("/fake/path/document.pdf")
                
                assert result['success'] is True
                assert result['ipfs_hash'] == 'QmTest123'
                assert result['metadata_hash'] == 'QmMetadata456'
    
    @patch('src.blockchain.ipfs_client.ipfshttpclient')
    def test_upload_document_no_client(self, mock_ipfs):
        """Test document upload without IPFS client."""
        mock_ipfs.connect.side_effect = Exception("Connection failed")
        
        client = IPFSClient()
        result = client.upload_document("/fake/path/document.pdf")
        
        assert result['success'] is False
        assert 'IPFS client not connected' in result['error']
    
    @patch('src.blockchain.ipfs_client.ipfshttpclient')
    def test_download_document_success(self, mock_ipfs):
        """Test successful document download."""
        mock_client = MagicMock()
        mock_ipfs.connect.return_value = mock_client
        mock_client.version.return_value = {'Version': '0.9.0'}
        mock_client.cat.return_value = b'file content'
        
        with patch('builtins.open', create=True) as mock_open:
            mock_file = MagicMock()
            mock_open.return_value.__enter__.return_value = mock_file
            
            with patch('pathlib.Path.mkdir'):
                client = IPFSClient()
                result = client.download_document('QmTest123', '/fake/output/path')
                
                assert result['success'] is True
                assert result['ipfs_hash'] == 'QmTest123'
                assert result['file_size'] == 12
    
    @patch('src.blockchain.ipfs_client.ipfshttpclient')
    def test_verify_document_success(self, mock_ipfs):
        """Test successful document verification."""
        mock_client = MagicMock()
        mock_ipfs.connect.return_value = mock_client
        mock_client.version.return_value = {'Version': '0.9.0'}
        mock_client.object.stat.return_value = {'Hash': 'QmTest123'}
        mock_client.cat.return_value = b'file content'
        
        client = IPFSClient()
        result = client.verify_document('QmTest123')
        
        assert result['success'] is True
        assert result['exists'] is True
        assert 'actual_hash' in result
    
    @patch('src.blockchain.ipfs_client.ipfshttpclient')
    def test_get_node_info(self, mock_ipfs):
        """Test getting IPFS node information."""
        mock_client = MagicMock()
        mock_ipfs.connect.return_value = mock_client
        mock_client.version.return_value = {
            'Version': '0.9.0',
            'Commit': 'abc123'
        }
        mock_client.id.return_value = {
            'ID': 'QmNodeId123',
            'Addresses': ['/ip4/127.0.0.1/tcp/4001'],
            'AgentVersion': 'go-ipfs/0.9.0',
            'ProtocolVersion': 'ipfs/0.1.0'
        }
        
        client = IPFSClient()
        result = client.get_node_info()
        
        assert result['success'] is True
        assert 'node_info' in result
        assert result['node_info']['version'] == '0.9.0'
        assert result['node_info']['node_id'] == 'QmNodeId123'
    
    @patch('src.blockchain.ipfs_client.ipfshttpclient')
    def test_is_connected_true(self, mock_ipfs):
        """Test connection check when connected."""
        mock_client = MagicMock()
        mock_ipfs.connect.return_value = mock_client
        mock_client.version.return_value = {'Version': '0.9.0'}
        
        client = IPFSClient()
        
        assert client.is_connected() is True
    
    @patch('src.blockchain.ipfs_client.ipfshttpclient')
    def test_is_connected_false(self, mock_ipfs):
        """Test connection check when not connected."""
        mock_ipfs.connect.side_effect = Exception("Connection failed")
        
        client = IPFSClient()
        
        assert client.is_connected() is False


# Integration tests
class TestBlockchainIntegration:
    """Integration tests for blockchain components."""
    
    @patch('src.blockchain.blockchain_client.Web3')
    @patch('src.blockchain.ipfs_client.ipfshttpclient')
    def test_complete_document_workflow(self, mock_ipfs, mock_web3):
        """Test complete document storage and verification workflow."""
        # Mock IPFS
        mock_ipfs_client = MagicMock()
        mock_ipfs.connect.return_value = mock_ipfs_client
        mock_ipfs_client.version.return_value = {'Version': '0.9.0'}
        mock_ipfs_client.add.return_value = {'Hash': 'QmTestDoc123'}
        mock_ipfs_client.add_json.return_value = 'QmTestMeta456'
        
        # Mock blockchain
        mock_web3_instance = MagicMock()
        mock_web3.return_value = mock_web3_instance
        mock_web3_instance.is_connected.return_value = True
        
        mock_contract = MagicMock()
        mock_web3_instance.eth.contract.return_value = mock_contract
        
        # Mock successful transaction
        mock_receipt = MagicMock()
        mock_receipt.transactionHash.hex.return_value = "0x" + "a" * 64
        mock_receipt.blockNumber = 12345
        mock_receipt.gasUsed = 95000
        mock_receipt.status = 1
        mock_web3_instance.eth.wait_for_transaction_receipt.return_value = mock_receipt
        
        # Initialize clients
        config = {
            "rpc_url": "http://localhost:8545",
            "chain_id": 1337,
            "gas_limit": 6721975,
            "gas_price": 20000000000,
            "contracts": {}
        }
        
        with patch.object(BlockchainClient, '_load_config', return_value=config):
            with patch.object(BlockchainClient, '_load_contracts'):
                blockchain_client = BlockchainClient()
                blockchain_client.document_verification_contract = mock_contract
                blockchain_client.account = MagicMock()
                blockchain_client.account.address = "0x" + "1" * 40
        
        ipfs_client = IPFSClient()
        
        # Test workflow
        # 1. Upload to IPFS
        with patch('pathlib.Path.exists', return_value=True):
            with patch('pathlib.Path.stat') as mock_stat:
                mock_stat.return_value.st_size = 1024
                with patch.object(ipfs_client, '_calculate_file_hash', return_value='abcdef123'):
                    upload_result = ipfs_client.upload_document("/fake/document.pdf")
        
        assert upload_result['success'] is True
        
        # 2. Store on blockchain
        with patch.object(blockchain_client, '_execute_transaction') as mock_execute:
            mock_execute.return_value = {
                'success': True,
                'transaction_hash': "0x" + "b" * 64
            }
            
            store_result = blockchain_client.store_document(
                "document_hash",
                upload_result['ipfs_hash'],
                "passport",
                json.dumps(upload_result['metadata'])
            )
        
        assert store_result['success'] is True


if __name__ == "__main__":
    # Run tests
    pytest.main([__file__, "-v"])