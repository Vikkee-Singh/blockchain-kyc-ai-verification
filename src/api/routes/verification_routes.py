"""
Verification routes for KYC Verification API.

This module handles verification operations and status tracking.
"""

from datetime import datetime
from flask import Blueprint, request, jsonify, current_app
from flask_jwt_extended import jwt_required, get_jwt_identity, get_jwt
import logging

from ..models import db, User, Document, Verification, VerificationStatus, VerificationResult

logger = logging.getLogger(__name__)

verification_bp = Blueprint('verification', __name__)


@verification_bp.route('/', methods=['GET'])
@jwt_required()
def get_verifications():
    """Get user's verifications."""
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
        
        # Get query parameters
        status = request.args.get('status')
        verification_type = request.args.get('type')
        page = int(request.args.get('page', 1))
        per_page = min(int(request.args.get('per_page', 10)), 100)
        
        # Build query
        query = Verification.query.filter_by(user_id=user.id)
        
        if status:
            query = query.filter_by(status=status)
        
        if verification_type:
            query = query.filter_by(verification_type=verification_type)
        
        # Paginate results
        verifications = query.order_by(Verification.created_at.desc()).paginate(
            page=page, per_page=per_page, error_out=False
        )
        
        return jsonify({
            'verifications': [v.to_dict() for v in verifications.items],
            'pagination': {
                'page': page,
                'per_page': per_page,
                'total': verifications.total,
                'pages': verifications.pages,
                'has_next': verifications.has_next,
                'has_prev': verifications.has_prev
            }
        }), 200
    
    except Exception as e:
        logger.error(f"Get verifications error: {str(e)}")
        return jsonify({
            'error': {
                'code': 'VERIFICATIONS_FETCH_FAILED',
                'message': 'Failed to fetch verifications'
            }
        }), 500


@verification_bp.route('/<verification_id>', methods=['GET'])
@jwt_required()
def get_verification(verification_id):
    """Get specific verification."""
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
        
        return jsonify({
            'verification': verification.to_dict()
        }), 200
    
    except Exception as e:
        logger.error(f"Get verification error: {str(e)}")
        return jsonify({
            'error': {
                'code': 'VERIFICATION_FETCH_FAILED',
                'message': 'Failed to fetch verification'
            }
        }), 500


@verification_bp.route('/start', methods=['POST'])
@jwt_required()
def start_verification():
    """Start a new verification process."""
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
        
        if not data.get('verification_type'):
            return jsonify({
                'error': {
                    'code': 'MISSING_TYPE',
                    'message': 'Verification type is required'
                }
            }), 400
        
        verification_type = data['verification_type']
        
        # Validate verification type
        if not Verification.validate_verification_type(verification_type):
            return jsonify({
                'error': {
                    'code': 'INVALID_TYPE',
                    'message': f'Invalid verification type: {verification_type}'
                }
            }), 400
        
        # Check if document is required and provided
        document_id = data.get('document_id')
        document = None
        
        if verification_type == 'document' and not document_id:
            return jsonify({
                'error': {
                    'code': 'MISSING_DOCUMENT',
                    'message': 'Document ID is required for document verification'
                }
            }), 400
        
        if document_id:
            document = Document.query.filter_by(id=document_id, user_id=user.id).first()
            if not document:
                return jsonify({
                    'error': {
                        'code': 'DOCUMENT_NOT_FOUND',
                        'message': 'Document not found'
                    }
                }), 404
        
        # Create verification record
        verification = Verification(
            user_id=user.id,
            document_id=document_id,
            verification_type=verification_type,
            verification_metadata=data.get('metadata', {})
        )
        
        verification.save()
        
        # Start verification process
        verification.start_verification()
        
        # Trigger verification processing (background task or sync fallback)
        if verification_type == 'document' and document:
            from ..app import process_document_verification
            if current_app.celery:
                # If Celery is configured, pass verification_id to update same record
                try:
                    process_document_verification.delay(document.id, user.id, verification.id)
                except Exception:
                    # Fallback to sync if delay not available
                    process_document_verification(document.id, user.id, verification.id)
            else:
                # Sync processing to avoid stuck in-progress state
                process_document_verification(document.id, user.id, verification.id)
        
        logger.info(f"Verification started: {verification.id} for user {user.email}")
        
        return jsonify({
            'message': 'Verification started successfully',
            'verification': verification.to_dict()
        }), 201
    
    except Exception as e:
        logger.error(f"Start verification error: {str(e)}")
        return jsonify({
            'error': {
                'code': 'VERIFICATION_START_FAILED',
                'message': 'Failed to start verification'
            }
        }), 500


@verification_bp.route('/<verification_id>/status', methods=['GET'])
@jwt_required()
def get_verification_status(verification_id):
    """Get verification status."""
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
        
        # Derive is_fraudulent from is_verified
        is_fraudulent = None if verification.is_verified is None else (not bool(verification.is_verified))

        status_info = {
            'verification_id': verification.id,
            'status': verification.status,
            'result': verification.result,
            'is_verified': verification.is_verified,
            'is_fraudulent': is_fraudulent,
            'confidence_score': verification.confidence_score,
            'started_at': verification.started_at.isoformat() if verification.started_at else None,
            'completed_at': verification.completed_at.isoformat() if verification.completed_at else None,
            'processing_time': verification.processing_time,
            'verification_summary': verification.get_verification_summary()
        }
        
        return jsonify(status_info), 200
    
    except Exception as e:
        logger.error(f"Get verification status error: {str(e)}")
        return jsonify({
            'error': {
                'code': 'STATUS_FETCH_FAILED',
                'message': 'Failed to fetch verification status'
            }
        }), 500


@verification_bp.route('/<verification_id>/results', methods=['GET'])
@jwt_required()
def get_verification_results(verification_id):
    """Get detailed verification results."""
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
        
        if verification.status != VerificationStatus.COMPLETED.value:
            return jsonify({
                'error': {
                    'code': 'VERIFICATION_NOT_COMPLETED',
                    'message': 'Verification is not completed yet'
                }
            }), 400
        
        is_fraudulent = None if verification.is_verified is None else (not bool(verification.is_verified))

        results = {
            'verification_id': verification.id,
            'status': verification.status,
            'result': verification.result,
            'is_verified': verification.is_verified,
            'is_fraudulent': is_fraudulent,
            'confidence_score': verification.confidence_score,
            'risk_score': verification.risk_score,
            'fraud_indicators': verification.fraud_indicators,
            'extracted_data': verification.extracted_data,
            'verification_details': verification.verification_details,
            'anomalies_detected': verification.anomalies_detected,
            'quality_metrics': verification.get_quality_metrics(),
            'blockchain_info': {
                'blockchain_hash': verification.blockchain_hash,
                'ipfs_hash': verification.ipfs_hash,
                'smart_contract_address': verification.smart_contract_address,
                'block_number': verification.block_number
            },
            'compliance_checks': {
                'sanctions_check': verification.sanctions_check,
                'pep_check': verification.pep_check,
                'watchlist_check': verification.watchlist_check
            },
            'review_info': {
                'reviewed_by': verification.reviewed_by,
                'review_notes': verification.review_notes,
                'reviewed_at': verification.reviewed_at.isoformat() if verification.reviewed_at else None
            }
        }
        
        return jsonify({
            'results': results
        }), 200
    
    except Exception as e:
        logger.error(f"Get verification results error: {str(e)}")
        return jsonify({
            'error': {
                'code': 'RESULTS_FETCH_FAILED',
                'message': 'Failed to fetch verification results'
            }
        }), 500


@verification_bp.route('/stats', methods=['GET'])
@jwt_required()
def get_verification_stats():
    """Get verification statistics for current user."""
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
        
        # Get verification counts by status
        status_counts = {}
        for status in VerificationStatus:
            count = Verification.query.filter_by(user_id=user.id, status=status.value).count()
            status_counts[status.value] = count
        
        # Get verification counts by result
        result_counts = {}
        for result in VerificationResult:
            count = Verification.query.filter_by(user_id=user.id, result=result.value).count()
            result_counts[result.value] = count
        
        # Get verification counts by type
        type_counts = {}
        verification_types = ['document', 'identity', 'facial', 'address', 'phone', 'email']
        for v_type in verification_types:
            count = Verification.query.filter_by(user_id=user.id, verification_type=v_type).count()
            type_counts[v_type] = count
        
        # Calculate averages
        user_verifications = Verification.query.filter_by(user_id=user.id).all()
        
        avg_confidence = 0
        avg_processing_time = 0
        if user_verifications:
            confidence_scores = [v.confidence_score for v in user_verifications if v.confidence_score is not None]
            if confidence_scores:
                avg_confidence = sum(confidence_scores) / len(confidence_scores)
            
            processing_times = [v.processing_time for v in user_verifications if v.processing_time is not None]
            if processing_times:
                avg_processing_time = sum(processing_times) / len(processing_times)
        
        total_verifications = len(user_verifications)
        passed_verifications = sum(1 for v in user_verifications if v.result == VerificationResult.PASSED.value)
        
        stats = {
            'total_verifications': total_verifications,
            'passed_verifications': passed_verifications,
            'failed_verifications': result_counts.get(VerificationResult.FAILED.value, 0),
            'inconclusive_verifications': result_counts.get(VerificationResult.INCONCLUSIVE.value, 0),
            'pass_rate': (passed_verifications / total_verifications * 100) if total_verifications > 0 else 0,
            'average_confidence_score': round(avg_confidence, 2),
            'average_processing_time': round(avg_processing_time, 2),
            'status_breakdown': status_counts,
            'result_breakdown': result_counts,
            'type_breakdown': type_counts
        }
        
        return jsonify({
            'stats': stats
        }), 200
    
    except Exception as e:
        logger.error(f"Get verification stats error: {str(e)}")
        return jsonify({
            'error': {
                'code': 'STATS_FETCH_FAILED',
                'message': 'Failed to fetch verification statistics'
            }
        }), 500


@verification_bp.route('/types', methods=['GET'])
def get_verification_types():
    """Get supported verification types."""
    try:
        verification_types = [
            {
                'value': 'document',
                'label': 'Document Verification',
                'description': 'Verify identity documents using AI analysis'
            },
            {
                'value': 'identity',
                'label': 'Identity Verification',
                'description': 'Comprehensive identity verification'
            },
            {
                'value': 'facial',
                'label': 'Facial Recognition',
                'description': 'Face matching and liveness detection'
            },
            {
                'value': 'address',
                'label': 'Address Verification',
                'description': 'Verify residential address'
            },
            {
                'value': 'phone',
                'label': 'Phone Verification',
                'description': 'Verify phone number ownership'
            },
            {
                'value': 'email',
                'label': 'Email Verification',
                'description': 'Verify email address ownership'
            }
        ]
        
        return jsonify({
            'verification_types': verification_types
        }), 200
    
    except Exception as e:
        logger.error(f"Get verification types error: {str(e)}")
        return jsonify({
            'error': {
                'code': 'FETCH_TYPES_FAILED',
                'message': 'Failed to fetch verification types'
            }
        }), 500


@verification_bp.route('/<verification_id>/reprocess', methods=['POST'])
@jwt_required()
def reprocess_verification(verification_id):
    """Reprocess a verification."""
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
        
        # Check if verification can be reprocessed
        if verification.status == VerificationStatus.IN_PROGRESS.value:
            return jsonify({
                'error': {
                    'code': 'VERIFICATION_IN_PROGRESS',
                    'message': 'Verification is already in progress'
                }
            }), 400
        
        # Reset verification status
        verification.status = VerificationStatus.PENDING.value
        verification.result = None
        verification.is_verified = None
        verification.confidence_score = None
        verification.fraud_indicators = None
        verification.anomalies_detected = None
        verification.error_details = None
        verification.started_at = None
        verification.completed_at = None
        verification.processing_time = None
        
        verification.save()
        
        # Trigger reprocessing
        if verification.verification_type == 'document' and verification.document_id:
            from ..app import process_document_verification
            if current_app.celery:
                process_document_verification.delay(verification.document_id, user.id)
        
        logger.info(f"Verification reprocessing started: {verification.id} for user {user.email}")
        
        return jsonify({
            'message': 'Verification reprocessing started',
            'verification': verification.to_dict()
        }), 200
    
    except Exception as e:
        logger.error(f"Reprocess verification error: {str(e)}")
        return jsonify({
            'error': {
                'code': 'REPROCESS_FAILED',
                'message': 'Failed to reprocess verification'
            }
        }), 500