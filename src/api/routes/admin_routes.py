"""
Admin routes for KYC Verification API.

This module handles administrative operations and management functions.
"""

from datetime import datetime, timedelta
from flask import Blueprint, request, jsonify, current_app
from flask_jwt_extended import jwt_required, get_jwt_identity, get_jwt
import logging

from ..models import db, User, Document, Verification, DocumentStatus, VerificationStatus

logger = logging.getLogger(__name__)

admin_bp = Blueprint('admin', __name__)


def require_admin():
    """Decorator to require admin privileges."""
    def decorator(f):
        def wrapper(*args, **kwargs):
            current_user_id = get_jwt_identity()
            user = User.find_by_id(current_user_id)
            
            if not user or not user.is_admin:
                return jsonify({
                    'error': {
                        'code': 'ADMIN_REQUIRED',
                        'message': 'Admin privileges required'
                    }
                }), 403
            
            return f(*args, **kwargs)
        wrapper.__name__ = f.__name__
        return wrapper
    return decorator


@admin_bp.route('/dashboard', methods=['GET'])
@jwt_required()
@require_admin()
def get_admin_dashboard():
    """Get admin dashboard statistics."""
    try:
        # User statistics
        total_users = User.query.count()
        active_users = User.query.filter_by(is_active=True).count()
        verified_users = User.query.filter_by(is_verified=True).count()
        admin_users = User.query.filter_by(is_admin=True).count()
        
        # Recent registrations (last 30 days)
        thirty_days_ago = datetime.utcnow() - timedelta(days=30)
        recent_registrations = User.query.filter(User.created_at >= thirty_days_ago).count()
        
        # Document statistics
        total_documents = Document.query.count()
        pending_documents = Document.query.filter_by(status=DocumentStatus.UPLOADED.value).count()
        processing_documents = Document.query.filter_by(status=DocumentStatus.PROCESSING.value).count()
        completed_documents = Document.query.filter_by(status=DocumentStatus.COMPLETED.value).count()
        failed_documents = Document.query.filter_by(status=DocumentStatus.FAILED.value).count()
        
        # Verification statistics
        total_verifications = Verification.query.count()
        pending_verifications = Verification.query.filter_by(status=VerificationStatus.PENDING.value).count()
        in_progress_verifications = Verification.query.filter_by(status=VerificationStatus.IN_PROGRESS.value).count()
        completed_verifications = Verification.query.filter_by(status=VerificationStatus.COMPLETED.value).count()
        
        # Recent activity (last 24 hours)
        twenty_four_hours_ago = datetime.utcnow() - timedelta(hours=24)
        recent_documents = Document.query.filter(Document.created_at >= twenty_four_hours_ago).count()
        recent_verifications = Verification.query.filter(Verification.created_at >= twenty_four_hours_ago).count()
        
        # System status
        system_status = {
            'database': 'operational',
            'blockchain': 'operational' if current_app.blockchain_client else 'unavailable',
            'ipfs': 'operational' if current_app.ipfs_client else 'unavailable',
            'redis': 'operational' if current_app.redis_client else 'unavailable'
        }
        
        dashboard_data = {
            'users': {
                'total': total_users,
                'active': active_users,
                'verified': verified_users,
                'admin': admin_users,
                'recent_registrations': recent_registrations
            },
            'documents': {
                'total': total_documents,
                'pending': pending_documents,
                'processing': processing_documents,
                'completed': completed_documents,
                'failed': failed_documents,
                'recent': recent_documents
            },
            'verifications': {
                'total': total_verifications,
                'pending': pending_verifications,
                'in_progress': in_progress_verifications,
                'completed': completed_verifications,
                'recent': recent_verifications
            },
            'system_status': system_status
        }
        
        return jsonify({
            'dashboard': dashboard_data
        }), 200
    
    except Exception as e:
        logger.error(f"Get admin dashboard error: {str(e)}")
        return jsonify({
            'error': {
                'code': 'DASHBOARD_FETCH_FAILED',
                'message': 'Failed to fetch dashboard data'
            }
        }), 500


@admin_bp.route('/users', methods=['GET'])
@jwt_required()
@require_admin()
def get_all_users():
    """Get all users with pagination."""
    try:
        page = int(request.args.get('page', 1))
        per_page = min(int(request.args.get('per_page', 20)), 100)
        search = request.args.get('search', '')
        status = request.args.get('status')
        kyc_status = request.args.get('kyc_status')
        
        # Build query
        query = User.query
        
        if search:
            search_filter = f"%{search}%"
            query = query.filter(
                (User.email.ilike(search_filter)) |
                (User.first_name.ilike(search_filter)) |
                (User.last_name.ilike(search_filter))
            )
        
        if status == 'active':
            query = query.filter_by(is_active=True)
        elif status == 'inactive':
            query = query.filter_by(is_active=False)
        
        if kyc_status:
            query = query.filter_by(kyc_status=kyc_status)
        
        # Paginate results
        users = query.order_by(User.created_at.desc()).paginate(
            page=page, per_page=per_page, error_out=False
        )
        
        return jsonify({
            'users': [user.to_dict() for user in users.items],
            'pagination': {
                'page': page,
                'per_page': per_page,
                'total': users.total,
                'pages': users.pages,
                'has_next': users.has_next,
                'has_prev': users.has_prev
            }
        }), 200
    
    except Exception as e:
        logger.error(f"Get all users error: {str(e)}")
        return jsonify({
            'error': {
                'code': 'USERS_FETCH_FAILED',
                'message': 'Failed to fetch users'
            }
        }), 500


@admin_bp.route('/users/<user_id>', methods=['GET'])
@jwt_required()
@require_admin()
def get_user_details(user_id):
    """Get detailed user information."""
    try:
        user = User.find_by_id(user_id)
        
        if not user:
            return jsonify({
                'error': {
                    'code': 'USER_NOT_FOUND',
                    'message': 'User not found'
                }
            }), 404
        
        # Get user's documents and verifications
        documents = [doc.to_dict() for doc in user.documents]
        verifications = [v.to_dict() for v in user.verifications]
        
        user_details = user.to_dict(include_sensitive=False)
        user_details['documents'] = documents
        user_details['verifications'] = verifications
        
        return jsonify({
            'user': user_details
        }), 200
    
    except Exception as e:
        logger.error(f"Get user details error: {str(e)}")
        return jsonify({
            'error': {
                'code': 'USER_DETAILS_FETCH_FAILED',
                'message': 'Failed to fetch user details'
            }
        }), 500


@admin_bp.route('/users/<user_id>/status', methods=['PUT'])
@jwt_required()
@require_admin()
def update_user_status(user_id):
    """Update user status (active/inactive)."""
    try:
        user = User.find_by_id(user_id)
        
        if not user:
            return jsonify({
                'error': {
                    'code': 'USER_NOT_FOUND',
                    'message': 'User not found'
                }
            }), 404
        
        data = request.get_json()
        
        if 'is_active' in data:
            user.is_active = bool(data['is_active'])
        
        if 'kyc_status' in data:
            kyc_status = data['kyc_status']
            kyc_level = data.get('kyc_level')
            risk_score = data.get('risk_score')
            user.update_kyc_status(kyc_status, kyc_level, risk_score)
        
        user.save()
        
        current_user_id = get_jwt_identity()
        admin_user = User.find_by_id(current_user_id)
        
        logger.info(f"User status updated: {user.email} by admin {admin_user.email}")
        
        return jsonify({
            'message': 'User status updated successfully',
            'user': user.to_dict()
        }), 200
    
    except Exception as e:
        logger.error(f"Update user status error: {str(e)}")
        return jsonify({
            'error': {
                'code': 'USER_STATUS_UPDATE_FAILED',
                'message': 'Failed to update user status'
            }
        }), 500


@admin_bp.route('/verifications/pending-review', methods=['GET'])
@jwt_required()
@require_admin()
def get_pending_reviews():
    """Get verifications pending manual review."""
    try:
        page = int(request.args.get('page', 1))
        per_page = min(int(request.args.get('per_page', 20)), 100)
        
        # Get verifications needing review
        pending_verifications = Verification.find_pending_review()
        
        # Apply pagination manually since it's a custom query
        start = (page - 1) * per_page
        end = start + per_page
        paginated_verifications = pending_verifications[start:end]
        
        total = len(pending_verifications)
        pages = (total + per_page - 1) // per_page
        
        return jsonify({
            'verifications': [v.to_dict() for v in paginated_verifications],
            'pagination': {
                'page': page,
                'per_page': per_page,
                'total': total,
                'pages': pages,
                'has_next': end < total,
                'has_prev': page > 1
            }
        }), 200
    
    except Exception as e:
        logger.error(f"Get pending reviews error: {str(e)}")
        return jsonify({
            'error': {
                'code': 'PENDING_REVIEWS_FETCH_FAILED',
                'message': 'Failed to fetch pending reviews'
            }
        }), 500


@admin_bp.route('/verifications/<verification_id>/review', methods=['POST'])
@jwt_required()
@require_admin()
def review_verification(verification_id):
    """Review a verification manually."""
    try:
        current_user_id = get_jwt_identity()
        admin_user = User.find_by_id(current_user_id)
        
        verification = Verification.find_by_id(verification_id)
        
        if not verification:
            return jsonify({
                'error': {
                    'code': 'VERIFICATION_NOT_FOUND',
                    'message': 'Verification not found'
                }
            }), 404
        
        data = request.get_json()
        
        if 'approved' not in data or 'notes' not in data:
            return jsonify({
                'error': {
                    'code': 'MISSING_REVIEW_DATA',
                    'message': 'Approval status and notes are required'
                }
            }), 400
        
        approved = bool(data['approved'])
        notes = data['notes']
        
        # Add review
        verification.add_review(admin_user.id, notes, approved)
        
        logger.info(f"Verification reviewed: {verification.id} by admin {admin_user.email}")
        
        return jsonify({
            'message': 'Verification reviewed successfully',
            'verification': verification.to_dict()
        }), 200
    
    except Exception as e:
        logger.error(f"Review verification error: {str(e)}")
        return jsonify({
            'error': {
                'code': 'VERIFICATION_REVIEW_FAILED',
                'message': 'Failed to review verification'
            }
        }), 500


@admin_bp.route('/system/stats', methods=['GET'])
@jwt_required()
@require_admin()
def get_system_stats():
    """Get comprehensive system statistics."""
    try:
        # Time-based statistics
        now = datetime.utcnow()
        last_24h = now - timedelta(hours=24)
        last_7d = now - timedelta(days=7)
        last_30d = now - timedelta(days=30)
        
        stats = {
            'users': {
                'total': User.query.count(),
                'last_24h': User.query.filter(User.created_at >= last_24h).count(),
                'last_7d': User.query.filter(User.created_at >= last_7d).count(),
                'last_30d': User.query.filter(User.created_at >= last_30d).count(),
                'verified': User.query.filter_by(is_verified=True).count(),
                'kyc_breakdown': {
                    'pending': User.query.filter_by(kyc_status='pending').count(),
                    'in_progress': User.query.filter_by(kyc_status='in_progress').count(),
                    'approved': User.query.filter_by(kyc_status='approved').count(),
                    'rejected': User.query.filter_by(kyc_status='rejected').count()
                }
            },
            'documents': Document.get_verification_stats(),
            'verifications': Verification.get_verification_stats(),
            'performance': {
                'average_processing_time': Verification.get_average_processing_time()
            }
        }
        
        return jsonify({
            'system_stats': stats
        }), 200
    
    except Exception as e:
        logger.error(f"Get system stats error: {str(e)}")
        return jsonify({
            'error': {
                'code': 'SYSTEM_STATS_FETCH_FAILED',
                'message': 'Failed to fetch system statistics'
            }
        }), 500


@admin_bp.route('/system/health', methods=['GET'])
@jwt_required()
@require_admin()
def get_system_health():
    """Get detailed system health information."""
    try:
        health_info = {
            'timestamp': datetime.utcnow().isoformat(),
            'services': {
                'database': 'unknown',
                'redis': 'unavailable',
                'blockchain': 'unavailable',
                'ipfs': 'unavailable'
            },
            'metrics': {
                'uptime': None,
                'memory_usage': None,
                'cpu_usage': None
            },
            'errors': []
        }
        
        # Check database
        try:
            db.session.execute('SELECT 1')
            health_info['services']['database'] = 'healthy'
        except Exception as e:
            health_info['services']['database'] = 'unhealthy'
            health_info['errors'].append(f"Database: {str(e)}")
        
        # Check Redis
        if current_app.redis_client:
            try:
                current_app.redis_client.ping()
                health_info['services']['redis'] = 'healthy'
            except Exception as e:
                health_info['services']['redis'] = 'unhealthy'
                health_info['errors'].append(f"Redis: {str(e)}")
        
        # Check blockchain
        if current_app.blockchain_client:
            try:
                network_info = current_app.blockchain_client.get_network_info()
                if network_info.get('success'):
                    health_info['services']['blockchain'] = 'healthy'
                else:
                    health_info['services']['blockchain'] = 'unhealthy'
            except Exception as e:
                health_info['services']['blockchain'] = 'unhealthy'
                health_info['errors'].append(f"Blockchain: {str(e)}")
        
        # Check IPFS
        if current_app.ipfs_client:
            try:
                if current_app.ipfs_client.is_connected():
                    health_info['services']['ipfs'] = 'healthy'
                else:
                    health_info['services']['ipfs'] = 'unhealthy'
            except Exception as e:
                health_info['services']['ipfs'] = 'unhealthy'
                health_info['errors'].append(f"IPFS: {str(e)}")
        
        # Determine overall health
        unhealthy_services = [k for k, v in health_info['services'].items() if v == 'unhealthy']
        if unhealthy_services:
            health_info['status'] = 'unhealthy'
        elif any(v == 'unavailable' for v in health_info['services'].values()):
            health_info['status'] = 'degraded'
        else:
            health_info['status'] = 'healthy'
        
        return jsonify({
            'health': health_info
        }), 200
    
    except Exception as e:
        logger.error(f"Get system health error: {str(e)}")
        return jsonify({
            'error': {
                'code': 'HEALTH_CHECK_FAILED',
                'message': 'Failed to check system health'
            }
        }), 500


@admin_bp.route('/logs', methods=['GET'])
@jwt_required()
@require_admin()
def get_system_logs():
    """Get system logs (placeholder implementation)."""
    try:
        # In a production system, this would integrate with your logging system
        # For now, return a placeholder response
        
        logs = [
            {
                'timestamp': datetime.utcnow().isoformat(),
                'level': 'INFO',
                'message': 'System operating normally',
                'source': 'system'
            }
        ]
        
        return jsonify({
            'logs': logs
        }), 200
    
    except Exception as e:
        logger.error(f"Get system logs error: {str(e)}")
        return jsonify({
            'error': {
                'code': 'LOGS_FETCH_FAILED',
                'message': 'Failed to fetch system logs'
            }
        }), 500