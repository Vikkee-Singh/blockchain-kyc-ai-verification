"""
Blockchain routes for KYC Verification API.

This module handles blockchain-related operations and queries.
"""

from datetime import datetime
from flask import Blueprint, request, jsonify, current_app
from flask_jwt_extended import jwt_required, get_jwt_identity, get_jwt
import logging

from ..models import db, User, Document, Verification

logger = logging.getLogger(__name__)

blockchain_bp = Blueprint('blockchain', __name__)


@blockchain_bp.route('/status', methods=['GET'])
@jwt_required()
def get_blockchain_status():
    """Get blockchain connection status."""
    try:
        status_info = {
            'connected': False,
            'network': None,
            'block_number': None,
            'account': None,
            'balance': None,
            'contract_addresses': {},
            'ipfs_connected': False
        }
        
        # Check blockchain connection
        if current_app.blockchain_client:
            try:
                network_info = current_app.blockchain_client.get_network_info()
                if network_info.get('success'):
                    status_info['connected'] = True
                    status_info['network'] = network_info.get('network')
                    status_info['block_number'] = network_info.get('block_number')
                    status_info['account'] = network_info.get('account')
                    status_info['balance'] = network_info.get('balance')
                    
                    # Get contract addresses
                    contracts = current_app.blockchain_client.get_contract_addresses()
                    status_info['contract_addresses'] = contracts
                    
            except Exception as e:
                logger.error(f"Blockchain status check error: {str(e)}")
        
        # Check IPFS connection
        if current_app.ipfs_client:
            try:
                status_info['ipfs_connected'] = current_app.ipfs_client.is_connected()
            except Exception as e:
                logger.error(f"IPFS status check error: {str(e)}")
        
        return jsonify({
            'blockchain_status': status_info
        }), 200
    
    except Exception as e:
        logger.error(f"Get blockchain status error: {str(e)}")
        return jsonify({
            'error': {
                'code': 'STATUS_FETCH_FAILED',
                'message': 'Failed to fetch blockchain status'
            }
        }), 500


@blockchain_bp.route('/user-registrations', methods=['GET'])
@jwt_required()
def get_user_registrations():
    """Get user's blockchain registrations."""
    try:
        current_user_id = get_jwt_identity()
        user = User.find_by_id(current_user_id)
        
        if not user:
            return jsonify({
                'error': {
                    'code': 'USER_NOT_FOUND',
                    'message': 'User not found'
                }
            }), 404
        
        registrations = []
        
        if current_app.blockchain_client and user.wallet_address:
            try:
                # Get user's blockchain registrations
                user_registrations = current_app.blockchain_client.get_user_verifications(user.wallet_address)
                
                if user_registrations.get('success'):
                    registrations = user_registrations.get('verifications', [])
                
            except Exception as e:
                logger.error(f"Fetch user registrations error: {str(e)}")
        
        return jsonify({
            'registrations': registrations,
            'wallet_address': user.wallet_address
        }), 200
    
    except Exception as e:
        logger.error(f"Get user registrations error: {str(e)}")
        return jsonify({
            'error': {
                'code': 'REGISTRATIONS_FETCH_FAILED',
                'message': 'Failed to fetch blockchain registrations'
            }
        }), 500


@blockchain_bp.route('/identity/register', methods=['POST'])
@jwt_required()
def register_identity_on_chain():
    """Register user's identity hash on IdentityRegistry with optional metadata."""
    try:
        current_user_id = get_jwt_identity()
        user = User.find_by_id(current_user_id)
        if not user:
            return jsonify({'error': {'code': 'USER_NOT_FOUND','message': 'User not found'}}), 404

        data = request.get_json(silent=True) or {}
        identity_hash_text = data.get('identity_hash_text') or user.email
        metadata = data.get('metadata', '')

        if not current_app.blockchain_client:
            return jsonify({'error': {'code': 'BLOCKCHAIN_NOT_AVAILABLE','message': 'Blockchain client not available'}}), 503

        result = current_app.blockchain_client.register_identity(identity_hash_text, metadata)
        status = 200 if result.get('success') else 500
        return jsonify({'result': result}), status
    except Exception as e:
        logger.error(f"Register identity error: {str(e)}")
        return jsonify({'error': {'code': 'IDENTITY_REGISTER_FAILED','message': 'Failed to register identity'}}), 500


@blockchain_bp.route('/identity/grant', methods=['POST'])
@jwt_required()
def grant_identity_access():
    """Grant consent to institution for accessing identity."""
    try:
        current_user_id = get_jwt_identity()
        user = User.find_by_id(current_user_id)
        if not user:
            return jsonify({'error': {'code': 'USER_NOT_FOUND','message': 'User not found'}}), 404

        data = request.get_json(silent=True) or {}
        institution_address = data.get('institution_address')
        identity_hash_text = data.get('identity_hash_text') or user.email
        if not institution_address:
            return jsonify({'error': {'code': 'MISSING_INSTITUTION','message': 'Institution address required'}}), 400

        if not current_app.blockchain_client:
            return jsonify({'error': {'code': 'BLOCKCHAIN_NOT_AVAILABLE','message': 'Blockchain client not available'}}), 503

        result = current_app.blockchain_client.grant_access(institution_address, identity_hash_text)
        status = 200 if result.get('success') else 500
        return jsonify({'result': result}), status
    except Exception as e:
        logger.error(f"Grant access error: {str(e)}")
        return jsonify({'error': {'code': 'GRANT_ACCESS_FAILED','message': 'Failed to grant access'}}), 500


@blockchain_bp.route('/identity/revoke', methods=['POST'])
@jwt_required()
def revoke_identity_access():
    """Revoke consent for institution."""
    try:
        current_user_id = get_jwt_identity()
        user = User.find_by_id(current_user_id)
        if not user:
            return jsonify({'error': {'code': 'USER_NOT_FOUND','message': 'User not found'}}), 404

        data = request.get_json(silent=True) or {}
        institution_address = data.get('institution_address')
        identity_hash_text = data.get('identity_hash_text') or user.email
        if not institution_address:
            return jsonify({'error': {'code': 'MISSING_INSTITUTION','message': 'Institution address required'}}), 400

        if not current_app.blockchain_client:
            return jsonify({'error': {'code': 'BLOCKCHAIN_NOT_AVAILABLE','message': 'Blockchain client not available'}}), 503

        result = current_app.blockchain_client.revoke_access(institution_address, identity_hash_text)
        status = 200 if result.get('success') else 500
        return jsonify({'result': result}), status
    except Exception as e:
        logger.error(f"Revoke access error: {str(e)}")
        return jsonify({'error': {'code': 'REVOKE_ACCESS_FAILED','message': 'Failed to revoke access'}}), 500


@blockchain_bp.route('/identity/audit', methods=['GET'])
@jwt_required()
def get_identity_audit():
    """Get audit trail for identity consent events."""
    try:
        current_user_id = get_jwt_identity()
        user = User.find_by_id(current_user_id)
        if not user:
            return jsonify({'error': {'code': 'USER_NOT_FOUND','message': 'User not found'}}), 404

        identity_hash_text = request.args.get('identity_hash_text') or user.email
        if not current_app.blockchain_client:
            return jsonify({'error': {'code': 'BLOCKCHAIN_NOT_AVAILABLE','message': 'Blockchain client not available'}}), 503

        result = current_app.blockchain_client.get_audit_trail(identity_hash_text)
        status = 200 if result.get('success') else 500
        return jsonify({'audit': result}), status
    except Exception as e:
        logger.error(f"Get audit error: {str(e)}")
        return jsonify({'error': {'code': 'AUDIT_FETCH_FAILED','message': 'Failed to fetch audit trail'}}), 500


@blockchain_bp.route('/verification/<verification_id>/blockchain-info', methods=['GET'])
@jwt_required()
def get_verification_blockchain_info(verification_id):
    """Get blockchain information for a verification."""
    try:
        current_user_id = get_jwt_identity()
        user = User.find_by_id(current_user_id)
        
        if not user:
            return jsonify({
                'error': {
                    'code': 'USER_NOT_FOUND',
                    'message': 'User not found'
                }
            }), 404
        
        verification = Verification.query.filter_by(id=verification_id, user_id=user.id).first()
        
        if not verification:
            return jsonify({
                'error': {
                    'code': 'VERIFICATION_NOT_FOUND',
                    'message': 'Verification not found'
                }
            }), 404
        
        blockchain_info = {
            'verification_id': verification.id,
            'blockchain_hash': verification.blockchain_hash,
            'ipfs_hash': verification.ipfs_hash,
            'smart_contract_address': verification.smart_contract_address,
            'block_number': verification.block_number,
            'on_blockchain': bool(verification.blockchain_hash),
            'on_ipfs': bool(verification.ipfs_hash)
        }
        
        # Get additional blockchain details if available
        if verification.blockchain_hash and current_app.blockchain_client:
            try:
                tx_details = current_app.blockchain_client.get_transaction_details(verification.blockchain_hash)
                if tx_details.get('success'):
                    blockchain_info.update({
                        'transaction_details': tx_details.get('transaction'),
                        'block_hash': tx_details.get('block_hash'),
                        'gas_used': tx_details.get('gas_used'),
                        'timestamp': tx_details.get('timestamp')
                    })
            except Exception as e:
                logger.error(f"Fetch transaction details error: {str(e)}")
        
        # Get IPFS metadata if available
        if verification.ipfs_hash and current_app.ipfs_client:
            try:
                ipfs_metadata = current_app.ipfs_client.get_metadata(verification.ipfs_hash)
                if ipfs_metadata.get('success'):
                    blockchain_info['ipfs_metadata'] = ipfs_metadata.get('metadata')
            except Exception as e:
                logger.error(f"Fetch IPFS metadata error: {str(e)}")
        
        return jsonify({
            'blockchain_info': blockchain_info
        }), 200
    
    except Exception as e:
        logger.error(f"Get verification blockchain info error: {str(e)}")
        return jsonify({
            'error': {
                'code': 'BLOCKCHAIN_INFO_FETCH_FAILED',
                'message': 'Failed to fetch blockchain information'
            }
        }), 500


@blockchain_bp.route('/verify-on-chain/<verification_id>', methods=['POST'])
@jwt_required()
def verify_on_chain(verification_id):
    """Verify a verification record against blockchain data."""
    try:
        current_user_id = get_jwt_identity()
        user = User.find_by_id(current_user_id)
        
        if not user:
            return jsonify({
                'error': {
                    'code': 'USER_NOT_FOUND',
                    'message': 'User not found'
                }
            }), 404
        
        verification = Verification.query.filter_by(id=verification_id, user_id=user.id).first()
        
        if not verification:
            return jsonify({
                'error': {
                    'code': 'VERIFICATION_NOT_FOUND',
                    'message': 'Verification not found'
                }
            }), 404
        
        if not verification.blockchain_hash:
            return jsonify({
                'error': {
                    'code': 'NOT_ON_BLOCKCHAIN',
                    'message': 'Verification is not recorded on blockchain'
                }
            }), 400
        
        verification_result = {
            'verification_id': verification.id,
            'is_valid': False,
            'blockchain_hash': verification.blockchain_hash,
            'on_chain_data': None,
            'matches': False,
            'discrepancies': []
        }
        
        if current_app.blockchain_client:
            try:
                # Verify against blockchain
                chain_verification = current_app.blockchain_client.verify_verification_on_chain(
                    verification.blockchain_hash,
                    user.wallet_address,
                    verification.document.document_hash if verification.document else None
                )
                
                if chain_verification.get('success'):
                    verification_result['is_valid'] = True
                    verification_result['on_chain_data'] = chain_verification.get('data')
                    verification_result['matches'] = chain_verification.get('matches', False)
                    verification_result['discrepancies'] = chain_verification.get('discrepancies', [])
                
            except Exception as e:
                logger.error(f"Blockchain verification error: {str(e)}")
                verification_result['error'] = str(e)
        
        return jsonify({
            'verification_result': verification_result
        }), 200
    
    except Exception as e:
        logger.error(f"Verify on chain error: {str(e)}")
        return jsonify({
            'error': {
                'code': 'CHAIN_VERIFICATION_FAILED',
                'message': 'Failed to verify on blockchain'
            }
        }), 500


@blockchain_bp.route('/register-wallet', methods=['POST'])
@jwt_required()
def register_wallet():
    """Register or update user's wallet address."""
    try:
        current_user_id = get_jwt_identity()
        user = User.find_by_id(current_user_id)
        
        if not user:
            return jsonify({
                'error': {
                    'code': 'USER_NOT_FOUND',
                    'message': 'User not found'
                }
            }), 404
        
        data = request.get_json()
        
        if not data.get('wallet_address'):
            return jsonify({
                'error': {
                    'code': 'MISSING_WALLET_ADDRESS',
                    'message': 'Wallet address is required'
                }
            }), 400
        
        wallet_address = data['wallet_address']
        
        # Validate wallet address format
        if not wallet_address.startswith('0x') or len(wallet_address) != 42:
            return jsonify({
                'error': {
                    'code': 'INVALID_WALLET_ADDRESS',
                    'message': 'Invalid Ethereum wallet address format'
                }
            }), 400
        
        # Check if wallet address is already used by another user
        existing_user = User.find_by_wallet_address(wallet_address)
        if existing_user and existing_user.id != user.id:
            return jsonify({
                'error': {
                    'code': 'WALLET_ALREADY_REGISTERED',
                    'message': 'Wallet address is already registered to another user'
                }
            }), 409
        
        # Update user's wallet address
        user.wallet_address = wallet_address
        user.save()
        
        logger.info(f"Wallet address registered for user: {user.email}")
        
        return jsonify({
            'message': 'Wallet address registered successfully',
            'wallet_address': wallet_address
        }), 200
    
    except Exception as e:
        logger.error(f"Register wallet error: {str(e)}")
        return jsonify({
            'error': {
                'code': 'WALLET_REGISTRATION_FAILED',
                'message': 'Failed to register wallet address'
            }
        }), 500


@blockchain_bp.route('/network-stats', methods=['GET'])
def get_network_stats():
    """Get blockchain network statistics."""
    try:
        stats = {
            'total_verifications': 0,
            'total_users': 0,
            'network_name': None,
            'latest_block': None,
            'contract_addresses': {},
            'gas_price': None
        }
        
        if current_app.blockchain_client:
            try:
                network_stats = current_app.blockchain_client.get_network_statistics()
                if network_stats.get('success'):
                    stats.update(network_stats.get('stats', {}))
            except Exception as e:
                logger.error(f"Network stats error: {str(e)}")
        
        return jsonify({
            'network_stats': stats
        }), 200
    
    except Exception as e:
        logger.error(f"Get network stats error: {str(e)}")
        return jsonify({
            'error': {
                'code': 'NETWORK_STATS_FETCH_FAILED',
                'message': 'Failed to fetch network statistics'
            }
        }), 500


@blockchain_bp.route('/ipfs/upload', methods=['POST'])
@jwt_required()
def upload_to_ipfs():
    """Upload data to IPFS."""
    try:
        current_user_id = get_jwt_identity()
        user = User.find_by_id(current_user_id)
        
        if not user:
            return jsonify({
                'error': {
                    'code': 'USER_NOT_FOUND',
                    'message': 'User not found'
                }
            }), 404
        
        data = request.get_json()
        
        if not data.get('data'):
            return jsonify({
                'error': {
                    'code': 'MISSING_DATA',
                    'message': 'Data to upload is required'
                }
            }), 400
        
        if not current_app.ipfs_client:
            return jsonify({
                'error': {
                    'code': 'IPFS_NOT_AVAILABLE',
                    'message': 'IPFS service is not available'
                }
            }), 503
        
        try:
            # Upload to IPFS
            upload_result = current_app.ipfs_client.upload_json_data(
                data['data'],
                metadata={
                    'user_id': user.id,
                    'timestamp': datetime.utcnow().isoformat(),
                    'type': data.get('type', 'custom')
                }
            )
            
            if upload_result.get('success'):
                logger.info(f"Data uploaded to IPFS by user: {user.email}")
                
                return jsonify({
                    'message': 'Data uploaded to IPFS successfully',
                    'ipfs_hash': upload_result['ipfs_hash'],
                    'size': upload_result.get('size'),
                    'metadata': upload_result.get('metadata')
                }), 200
            else:
                return jsonify({
                    'error': {
                        'code': 'IPFS_UPLOAD_FAILED',
                        'message': upload_result.get('error', 'Failed to upload to IPFS')
                    }
                }), 500
        
        except Exception as e:
            logger.error(f"IPFS upload error: {str(e)}")
            return jsonify({
                'error': {
                    'code': 'IPFS_UPLOAD_ERROR',
                    'message': 'Error uploading to IPFS'
                }
            }), 500
    
    except Exception as e:
        logger.error(f"Upload to IPFS error: {str(e)}")
        return jsonify({
            'error': {
                'code': 'UPLOAD_FAILED',
                'message': 'Failed to upload to IPFS'
            }
        }), 500


@blockchain_bp.route('/ipfs/<ipfs_hash>', methods=['GET'])
@jwt_required()
def get_from_ipfs(ipfs_hash):
    """Retrieve data from IPFS."""
    try:
        if not current_app.ipfs_client:
            return jsonify({
                'error': {
                    'code': 'IPFS_NOT_AVAILABLE',
                    'message': 'IPFS service is not available'
                }
            }), 503
        
        try:
            # Retrieve from IPFS
            retrieve_result = current_app.ipfs_client.retrieve_data(ipfs_hash)
            
            if retrieve_result.get('success'):
                return jsonify({
                    'ipfs_hash': ipfs_hash,
                    'data': retrieve_result['data'],
                    'metadata': retrieve_result.get('metadata'),
                    'size': retrieve_result.get('size')
                }), 200
            else:
                return jsonify({
                    'error': {
                        'code': 'IPFS_RETRIEVE_FAILED',
                        'message': retrieve_result.get('error', 'Failed to retrieve from IPFS')
                    }
                }), 404
        
        except Exception as e:
            logger.error(f"IPFS retrieve error: {str(e)}")
            return jsonify({
                'error': {
                    'code': 'IPFS_RETRIEVE_ERROR',
                    'message': 'Error retrieving from IPFS'
                }
            }), 500
    
    except Exception as e:
        logger.error(f"Get from IPFS error: {str(e)}")
        return jsonify({
            'error': {
                'code': 'RETRIEVE_FAILED',
                'message': 'Failed to retrieve from IPFS'
            }
        }), 500