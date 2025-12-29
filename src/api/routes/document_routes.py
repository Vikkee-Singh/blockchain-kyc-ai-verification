"""
Document routes for KYC Verification API.

This module handles document upload, management, and retrieval operations.
"""

import os
import uuid
from datetime import datetime
from flask import Blueprint, request, jsonify, current_app, send_file
from flask_jwt_extended import jwt_required, get_jwt_identity
from werkzeug.utils import secure_filename
import logging

from ..models import db, User, Document, DocumentType, DocumentStatus

logger = logging.getLogger(__name__)

document_bp = Blueprint('documents', __name__)


def allowed_file(filename):
    """Check if file extension is allowed."""
    ALLOWED_EXTENSIONS = {'png', 'jpg', 'jpeg', 'gif', 'bmp', 'tiff', 'pdf'}
    return '.' in filename and \
           filename.rsplit('.', 1)[1].lower() in ALLOWED_EXTENSIONS


def get_file_type_from_extension(filename):
    """Get file type from extension."""
    extension = filename.rsplit('.', 1)[1].lower()
    if extension in {'png', 'jpg', 'jpeg', 'gif', 'bmp', 'tiff'}:
        return 'image'
    elif extension == 'pdf':
        return 'pdf'
    return 'unknown'


@document_bp.route('/', methods=['GET'])
@jwt_required()
def get_documents():
    """Get user's documents."""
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
        document_type = request.args.get('type')
        status = request.args.get('status')
        page = int(request.args.get('page', 1))
        per_page = min(int(request.args.get('per_page', 10)), 100)
        
        # Build query
        query = Document.query.filter_by(user_id=user.id)
        
        if document_type:
            query = query.filter_by(document_type=document_type)
        
        if status:
            query = query.filter_by(status=status)
        
        # Paginate results
        documents = query.order_by(Document.created_at.desc()).paginate(
            page=page, per_page=per_page, error_out=False
        )
        
        return jsonify({
            'documents': [doc.to_dict() for doc in documents.items],
            'pagination': {
                'page': page,
                'per_page': per_page,
                'total': documents.total,
                'pages': documents.pages,
                'has_next': documents.has_next,
                'has_prev': documents.has_prev
            }
        }), 200
    
    except Exception as e:
        logger.error(f"Get documents error: {str(e)}")
        return jsonify({
            'error': {
                'code': 'DOCUMENTS_FETCH_FAILED',
                'message': 'Failed to fetch documents'
            }
        }), 500


@document_bp.route('/<document_id>', methods=['GET'])
@jwt_required()
def get_document(document_id):
    """Get specific document."""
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
        
        document = Document.query.filter_by(id=document_id, user_id=user.id).first()
        
        if not document:
            return jsonify({
                'error': {
                    'code': 'DOCUMENT_NOT_FOUND',
                    'message': 'Document not found'
                }
            }), 404
        
        # Record access
        document.record_access()
        
        return jsonify({
            'document': document.to_dict()
        }), 200
    
    except Exception as e:
        logger.error(f"Get document error: {str(e)}")
        return jsonify({
            'error': {
                'code': 'DOCUMENT_FETCH_FAILED',
                'message': 'Failed to fetch document'
            }
        }), 500


@document_bp.route('/upload', methods=['POST'])
@jwt_required()
def upload_document():
    """Upload a new document."""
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
        
        # Check if file is in request
        if 'file' not in request.files:
            return jsonify({
                'error': {
                    'code': 'NO_FILE',
                    'message': 'No file provided'
                }
            }), 400
        
        file = request.files['file']
        document_type = request.form.get('document_type')
        
        if file.filename == '':
            return jsonify({
                'error': {
                    'code': 'NO_FILE_SELECTED',
                    'message': 'No file selected'
                }
            }), 400
        
        if not document_type:
            return jsonify({
                'error': {
                    'code': 'MISSING_DOCUMENT_TYPE',
                    'message': 'Document type is required'
                }
            }), 400
        
        # Validate document type
        if not Document.validate_document_type(document_type):
            return jsonify({
                'error': {
                    'code': 'INVALID_DOCUMENT_TYPE',
                    'message': f'Invalid document type: {document_type}'
                }
            }), 400
        
        # Validate file
        if not allowed_file(file.filename):
            return jsonify({
                'error': {
                    'code': 'INVALID_FILE_TYPE',
                    'message': 'File type not allowed'
                }
            }), 400
        
        # Check file size
        file.seek(0, os.SEEK_END)
        file_size = file.tell()
        file.seek(0)
        
        max_size = Document.get_max_file_size()
        if file_size > max_size:
            return jsonify({
                'error': {
                    'code': 'FILE_TOO_LARGE',
                    'message': f'File size exceeds maximum allowed size of {max_size // (1024*1024)}MB'
                }
            }), 413
        
        # Check MIME type
        if not Document.is_supported_mime_type(file.content_type):
            return jsonify({
                'error': {
                    'code': 'UNSUPPORTED_MIME_TYPE',
                    'message': f'MIME type {file.content_type} is not supported'
                }
            }), 400
        
        # Generate unique filename
        file_extension = os.path.splitext(file.filename)[1].lower()
        unique_filename = f"{uuid.uuid4().hex}{file_extension}"
        
        # Create user-specific upload directory
        user_upload_dir = os.path.join(current_app.config['UPLOAD_FOLDER'], user.id)
        os.makedirs(user_upload_dir, exist_ok=True)
        
        file_path = os.path.join(user_upload_dir, unique_filename)
        
        # Save file
        file.save(file_path)
        
        # Create document record
        document = Document(
            user_id=user.id,
            document_type=document_type,
            file_name=secure_filename(file.filename),
            file_path=file_path,
            file_size=file_size,
            mime_type=file.content_type,
            upload_ip_address=request.remote_addr,
            metadata={
                'original_filename': file.filename,
                'upload_timestamp': datetime.utcnow().isoformat(),
                'user_agent': request.headers.get('User-Agent'),
                'document_number': request.form.get('document_number'),
                'issuing_authority': request.form.get('issuing_authority'),
                'issue_date': request.form.get('issue_date'),
                'expiry_date': request.form.get('expiry_date'),
                'country_code': request.form.get('country_code')
            }
        )
        
        # Set additional fields if provided
        if request.form.get('document_number'):
            document.document_number = request.form.get('document_number')
        if request.form.get('issuing_authority'):
            document.issuing_authority = request.form.get('issuing_authority')
        if request.form.get('issue_date'):
            try:
                document.issue_date = datetime.strptime(request.form.get('issue_date'), '%Y-%m-%d').date()
            except ValueError:
                pass
        if request.form.get('expiry_date'):
            try:
                document.expiry_date = datetime.strptime(request.form.get('expiry_date'), '%Y-%m-%d').date()
            except ValueError:
                pass
        if request.form.get('country_code'):
            document.country_code = request.form.get('country_code')
        
        document.save()
        
        # Trigger verification process (background task or sync fallback)
        from ..app import process_document_verification
        if current_app.celery:
            try:
                process_document_verification.delay(document.id, user.id)
            except Exception:
                process_document_verification(document.id, user.id)
        else:
            process_document_verification(document.id, user.id)
        
        logger.info(f"Document uploaded: {document.id} by user {user.email}")
        
        return jsonify({
            'message': 'Document uploaded successfully',
            'document': document.to_dict()
        }), 201
    
    except Exception as e:
        logger.error(f"Upload document error: {str(e)}")
        return jsonify({
            'error': {
                'code': 'UPLOAD_FAILED',
                'message': 'Failed to upload document'
            }
        }), 500


@document_bp.route('/<document_id>/download', methods=['GET'])
@jwt_required()
def download_document(document_id):
    """Download document file."""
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
        
        document = Document.query.filter_by(id=document_id, user_id=user.id).first()
        
        if not document:
            return jsonify({
                'error': {
                    'code': 'DOCUMENT_NOT_FOUND',
                    'message': 'Document not found'
                }
            }), 404
        
        # Check if file exists
        if not os.path.exists(document.file_path):
            return jsonify({
                'error': {
                    'code': 'FILE_NOT_FOUND',
                    'message': 'Document file not found on server'
                }
            }), 404
        
        # Record access
        document.record_access()
        
        # Return file
        return send_file(
            document.file_path,
            as_attachment=True,
            download_name=document.file_name,
            mimetype=document.mime_type
        )
    
    except Exception as e:
        logger.error(f"Download document error: {str(e)}")
        return jsonify({
            'error': {
                'code': 'DOWNLOAD_FAILED',
                'message': 'Failed to download document'
            }
        }), 500


@document_bp.route('/<document_id>', methods=['DELETE'])
@jwt_required()
def delete_document(document_id):
    """Delete document."""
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
        
        document = Document.query.filter_by(id=document_id, user_id=user.id).first()
        
        if not document:
            return jsonify({
                'error': {
                    'code': 'DOCUMENT_NOT_FOUND',
                    'message': 'Document not found'
                }
            }), 404
        
        # Delete file from filesystem
        try:
            if os.path.exists(document.file_path):
                os.remove(document.file_path)
        except Exception as e:
            logger.warning(f"Failed to delete file {document.file_path}: {str(e)}")
        
        # Delete document record
        document.delete()
        
        logger.info(f"Document deleted: {document_id} by user {user.email}")
        
        return jsonify({
            'message': 'Document deleted successfully'
        }), 200
    
    except Exception as e:
        logger.error(f"Delete document error: {str(e)}")
        return jsonify({
            'error': {
                'code': 'DELETE_FAILED',
                'message': 'Failed to delete document'
            }
        }), 500


@document_bp.route('/<document_id>/metadata', methods=['PUT'])
@jwt_required()
def update_document_metadata(document_id):
    """Update document metadata."""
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
        
        document = Document.query.filter_by(id=document_id, user_id=user.id).first()
        
        if not document:
            return jsonify({
                'error': {
                    'code': 'DOCUMENT_NOT_FOUND',
                    'message': 'Document not found'
                }
            }), 404
        
        data = request.get_json()
        
        # Update allowed metadata fields
        updatable_fields = [
            'document_number', 'issuing_authority', 'country_code'
        ]
        
        for field in updatable_fields:
            if field in data:
                setattr(document, field, data[field])
        
        # Update date fields
        if 'issue_date' in data:
            try:
                document.issue_date = datetime.strptime(data['issue_date'], '%Y-%m-%d').date()
            except (ValueError, TypeError):
                pass
        
        if 'expiry_date' in data:
            try:
                document.expiry_date = datetime.strptime(data['expiry_date'], '%Y-%m-%d').date()
            except (ValueError, TypeError):
                pass
        
        # Update metadata
        if 'metadata' in data and isinstance(data['metadata'], dict):
            if document.metadata is None:
                document.metadata = {}
            document.metadata.update(data['metadata'])
        
        document.save()
        
        logger.info(f"Document metadata updated: {document_id} by user {user.email}")
        
        return jsonify({
            'message': 'Document metadata updated successfully',
            'document': document.to_dict()
        }), 200
    
    except Exception as e:
        logger.error(f"Update document metadata error: {str(e)}")
        return jsonify({
            'error': {
                'code': 'UPDATE_FAILED',
                'message': 'Failed to update document metadata'
            }
        }), 500


@document_bp.route('/types', methods=['GET'])
def get_document_types():
    """Get supported document types."""
    try:
        document_types = [
            {
                'value': doc_type.value,
                'label': doc_type.value.replace('_', ' ').title(),
                'description': f'{doc_type.value.replace("_", " ").title()} document'
            }
            for doc_type in DocumentType
        ]
        
        return jsonify({
            'document_types': document_types,
            'supported_mime_types': Document.get_supported_mime_types(),
            'max_file_size': Document.get_max_file_size()
        }), 200
    
    except Exception as e:
        logger.error(f"Get document types error: {str(e)}")
        return jsonify({
            'error': {
                'code': 'FETCH_TYPES_FAILED',
                'message': 'Failed to fetch document types'
            }
        }), 500


@document_bp.route('/stats', methods=['GET'])
@jwt_required()
def get_document_stats():
    """Get document statistics for current user."""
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
        
        # Get document counts by status
        status_counts = {}
        for status in DocumentStatus:
            count = Document.query.filter_by(user_id=user.id, status=status.value).count()
            status_counts[status.value] = count
        
        # Get document counts by type
        type_counts = {}
        for doc_type in DocumentType:
            count = Document.query.filter_by(user_id=user.id, document_type=doc_type.value).count()
            type_counts[doc_type.value] = count
        
        # Get verification stats
        total_documents = Document.query.filter_by(user_id=user.id).count()
        verified_documents = Document.query.filter_by(user_id=user.id, is_verified=True).count()
        rejected_documents = Document.query.filter_by(user_id=user.id, is_verified=False).count()
        
        stats = {
            'total_documents': total_documents,
            'verified_documents': verified_documents,
            'rejected_documents': rejected_documents,
            'pending_documents': total_documents - verified_documents - rejected_documents,
            'verification_rate': (verified_documents / total_documents * 100) if total_documents > 0 else 0,
            'status_breakdown': status_counts,
            'type_breakdown': type_counts
        }
        
        return jsonify({
            'stats': stats
        }), 200
    
    except Exception as e:
        logger.error(f"Get document stats error: {str(e)}")
        return jsonify({
            'error': {
                'code': 'STATS_FETCH_FAILED',
                'message': 'Failed to fetch document statistics'
            }
        }), 500