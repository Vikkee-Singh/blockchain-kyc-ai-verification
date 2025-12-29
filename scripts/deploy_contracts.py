#!/usr/bin/env python3
"""
Smart Contract Deployment Script

This script deploys the KYC Registry and Document Verification smart contracts
to the blockchain network.
"""

import json
import os
import sys
from pathlib import Path
from web3 import Web3
from eth_account import Account
import solcx
from solcx import compile_source

# Add src to path for imports
sys.path.insert(0, str(Path(__file__).parent.parent / "src"))

from blockchain.blockchain_client import BlockchainClient


class ContractDeployer:
    """Smart contract deployment manager."""
    
    def __init__(self, config_path="config/blockchain_config.json"):
        """Initialize deployer with configuration."""
        self.config_path = config_path
        self.blockchain_client = None
        self.w3 = None
        self.account = None
        
        self._load_configuration()
        self._setup_connection()
    
    def _load_configuration(self):
        """Load blockchain configuration."""
        try:
            with open(self.config_path, 'r') as f:
                self.config = json.load(f)
        except FileNotFoundError:
            print(f"❌ Configuration file not found: {self.config_path}")
            sys.exit(1)
    
    def _setup_connection(self):
        """Setup blockchain connection."""
        try:
            # Initialize Web3 connection
            self.w3 = Web3(Web3.HTTPProvider(self.config["rpc_url"]))
            
            if not self.w3.is_connected():
                print("❌ Failed to connect to blockchain network")
                sys.exit(1)
            
            print(f"✅ Connected to blockchain at {self.config['rpc_url']}")
            
            # Setup account
            private_key = os.getenv('BLOCKCHAIN_PRIVATE_KEY')
            if not private_key:
                print("❌ BLOCKCHAIN_PRIVATE_KEY environment variable not set")
                print("   Please set your private key in the .env file")
                sys.exit(1)
            
            self.account = Account.from_key(private_key)
            print(f"✅ Account loaded: {self.account.address}")
            
            # Check account balance
            balance = self.w3.eth.get_balance(self.account.address)
            balance_eth = self.w3.from_wei(balance, 'ether')
            print(f"💰 Account balance: {balance_eth} ETH")
            
            if balance_eth < 0.1:
                print("⚠️  Warning: Low account balance. Make sure you have enough ETH for deployment.")
            
        except Exception as e:
            print(f"❌ Error setting up connection: {str(e)}")
            sys.exit(1)
    
    def compile_contracts(self):
        """Compile Solidity contracts."""
        print("🔨 Compiling smart contracts...")
        
        try:
            # Install solc if not already installed
            try:
                solcx.get_installed_solc_versions()
            except:
                print("📦 Installing Solidity compiler...")
                solcx.install_solc('0.8.19')
            
            solcx.set_solc_version('0.8.19')
            
            # Compile KYC Registry contract
            kyc_registry_path = Path("src/blockchain/smart_contracts/KYCRegistry.sol")
            with open(kyc_registry_path, 'r') as f:
                kyc_registry_source = f.read()
            
            kyc_compiled = compile_source(kyc_registry_source)
            kyc_contract_interface = kyc_compiled['<stdin>:KYCRegistry']
            
            # Compile Document Verification contract
            doc_verification_path = Path("src/blockchain/smart_contracts/DocumentVerification.sol")
            with open(doc_verification_path, 'r') as f:
                doc_verification_source = f.read()
            
            doc_compiled = compile_source(doc_verification_source)
            doc_contract_interface = doc_compiled['<stdin>:DocumentVerification']

            # Compile Identity Registry contract
            identity_registry_path = Path("src/blockchain/smart_contracts/IdentityRegistry.sol")
            with open(identity_registry_path, 'r') as f:
                identity_registry_source = f.read()

            identity_compiled = compile_source(identity_registry_source)
            identity_contract_interface = identity_compiled['<stdin>:IdentityRegistry']
            
            print("✅ Contracts compiled successfully")
            
            return {
                'kyc_registry': kyc_contract_interface,
                'document_verification': doc_contract_interface,
                'identity_registry': identity_contract_interface
            }
            
        except Exception as e:
            print(f"❌ Error compiling contracts: {str(e)}")
            sys.exit(1)
    
    def deploy_contract(self, contract_interface, contract_name, constructor_args=None):
        """Deploy a single contract."""
        print(f"🚀 Deploying {contract_name}...")
        
        try:
            # Create contract instance
            contract = self.w3.eth.contract(
                abi=contract_interface['abi'],
                bytecode=contract_interface.get('bytecode', contract_interface.get('bin'))
            )
            
            # Build constructor transaction
            if constructor_args:
                constructor = contract.constructor(*constructor_args)
            else:
                constructor = contract.constructor()
            
            # Estimate gas
            gas_estimate = constructor.estimate_gas({'from': self.account.address})
            print(f"⛽ Estimated gas: {gas_estimate}")
            
            # Build transaction
            transaction = constructor.build_transaction({
                'chainId': self.config["chain_id"],
                'gas': min(gas_estimate + 100000, self.config["gas_limit"]),
                'gasPrice': self.config["gas_price"],
                'nonce': self.w3.eth.get_transaction_count(self.account.address),
                'from': self.account.address
            })
            
            # Sign transaction
            signed_txn = self.w3.eth.account.sign_transaction(transaction, self.account.key)
            
            # Send transaction
            tx_hash = self.w3.eth.send_raw_transaction(signed_txn.rawTransaction)
            print(f"📤 Transaction sent: {tx_hash.hex()}")
            
            # Wait for receipt
            print("⏳ Waiting for transaction to be mined...")
            tx_receipt = self.w3.eth.wait_for_transaction_receipt(tx_hash)
            
            if tx_receipt.status == 1:
                print(f"✅ {contract_name} deployed successfully!")
                print(f"📍 Contract address: {tx_receipt.contractAddress}")
                print(f"🧾 Gas used: {tx_receipt.gasUsed}")
                
                return {
                    'address': tx_receipt.contractAddress,
                    'abi': contract_interface['abi'],
                    'bytecode': contract_interface.get('bytecode', contract_interface.get('bin')),
                    'transaction_hash': tx_hash.hex(),
                    'gas_used': tx_receipt.gasUsed
                }
            else:
                print(f"❌ {contract_name} deployment failed!")
                return None
                
        except Exception as e:
            print(f"❌ Error deploying {contract_name}: {str(e)}")
            return None
    
    def save_contract_artifacts(self, contract_name, contract_data):
        """Save contract ABI and address to files."""
        # Create ABIs directory
        abi_dir = Path("src/blockchain/abis")
        abi_dir.mkdir(parents=True, exist_ok=True)
        
        # Save ABI
        abi_file = abi_dir / f"{contract_name}.json"
        with open(abi_file, 'w') as f:
            json.dump(contract_data['abi'], f, indent=2)
        
        print(f"💾 ABI saved to {abi_file}")
        
        # Update configuration with contract address
        # Map contract name to config key
        if contract_name == 'KYCRegistry':
            contract_key = 'kyc_registry'
        elif contract_name == 'DocumentVerification':
            contract_key = 'document_verification'
        elif contract_name == 'IdentityRegistry':
            contract_key = 'identity_registry'
        else:
            contract_key = contract_name.lower()
        if contract_key in self.config['contracts']:
            self.config['contracts'][contract_key]['address'] = contract_data['address']
        
        # Save updated configuration
        with open(self.config_path, 'w') as f:
            json.dump(self.config, f, indent=2)
        
        print(f"📝 Configuration updated with contract address")
    
    def deploy_all_contracts(self):
        """Deploy all smart contracts."""
        print("🏗️  Starting contract deployment...")
        print("=" * 50)
        
        # Compile contracts
        compiled_contracts = self.compile_contracts()
        
        deployed_contracts = {}
        
        # Deploy KYC Registry
        print("\n" + "=" * 30)
        kyc_result = self.deploy_contract(
            compiled_contracts['kyc_registry'],
            'KYCRegistry'
        )
        
        if kyc_result:
            deployed_contracts['KYCRegistry'] = kyc_result
            self.save_contract_artifacts('KYCRegistry', kyc_result)
        else:
            print("❌ Failed to deploy KYC Registry contract")
            return False
        
        # Deploy Document Verification
        print("\n" + "=" * 30)
        doc_result = self.deploy_contract(
            compiled_contracts['document_verification'],
            'DocumentVerification'
        )
        
        if doc_result:
            deployed_contracts['DocumentVerification'] = doc_result
            self.save_contract_artifacts('DocumentVerification', doc_result)
        else:
            print("❌ Failed to deploy Document Verification contract")
            return False

        # Deploy Identity Registry
        print("\n" + "=" * 30)
        id_result = self.deploy_contract(
            compiled_contracts['identity_registry'],
            'IdentityRegistry'
        )

        if id_result:
            deployed_contracts['IdentityRegistry'] = id_result
            self.save_contract_artifacts('IdentityRegistry', id_result)
        else:
            print("❌ Failed to deploy Identity Registry contract")
            return False
        
        # Print summary
        print("\n" + "=" * 50)
        print("🎉 All contracts deployed successfully!")
        print("\nDeployment Summary:")
        print("-" * 30)
        
        total_gas = 0
        for name, data in deployed_contracts.items():
            print(f"{name}:")
            print(f"  Address: {data['address']}")
            print(f"  Gas Used: {data['gas_used']}")
            total_gas += data['gas_used']
        
        print(f"\nTotal Gas Used: {total_gas}")
        
        # Calculate total cost
        total_cost_wei = total_gas * self.config["gas_price"]
        total_cost_eth = self.w3.from_wei(total_cost_wei, 'ether')
        print(f"Total Deployment Cost: {total_cost_eth} ETH")
        
        return True
    
    def verify_deployment(self):
        """Verify that contracts are deployed and working."""
        print("\n🔍 Verifying deployment...")
        
        try:
            # Initialize blockchain client
            self.blockchain_client = BlockchainClient(self.config_path)
            
            # Test KYC Registry
            if self.blockchain_client.kyc_registry_contract:
                print("✅ KYC Registry contract loaded successfully")
                
                # Test contract call
                try:
                    owner = self.blockchain_client.kyc_registry_contract.functions.owner().call()
                    print(f"✅ KYC Registry owner: {owner}")
                except Exception as e:
                    print(f"⚠️  Warning: Could not call KYC Registry: {str(e)}")
            else:
                print("❌ KYC Registry contract not loaded")
            
            # Test Document Verification
            if self.blockchain_client.document_verification_contract:
                print("✅ Document Verification contract loaded successfully")
                
                # Test contract call
                try:
                    owner = self.blockchain_client.document_verification_contract.functions.owner().call()
                    print(f"✅ Document Verification owner: {owner}")
                except Exception as e:
                    print(f"⚠️  Warning: Could not call Document Verification: {str(e)}")
            else:
                print("❌ Document Verification contract not loaded")
            
            print("✅ Deployment verification completed")
            return True
            
        except Exception as e:
            print(f"❌ Error during verification: {str(e)}")
            return False


def main():
    """Main deployment function."""
    print("🚀 Smart Contract Deployment Script")
    print("=" * 40)
    
    # Check environment
    if not os.getenv('BLOCKCHAIN_PRIVATE_KEY'):
        print("❌ BLOCKCHAIN_PRIVATE_KEY environment variable not set")
        print("   Please create a .env file with your private key:")
        print("   BLOCKCHAIN_PRIVATE_KEY=your_private_key_here")
        sys.exit(1)
    
    # Initialize deployer
    deployer = ContractDeployer()
    
    # Deploy contracts
    success = deployer.deploy_all_contracts()
    
    if success:
        # Verify deployment
        deployer.verify_deployment()
        
        print("\n🎉 Deployment completed successfully!")
        print("\nNext steps:")
        print("1. Update your .env file with the contract addresses")
        print("2. Start the API server: python src/api/app.py")
        print("3. Run tests: python -m pytest tests/")
    else:
        print("\n❌ Deployment failed!")
        sys.exit(1)


if __name__ == "__main__":
    main()