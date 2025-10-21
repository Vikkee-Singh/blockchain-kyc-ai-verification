"""
Database configuration and setup for KYC Verification API.

This module initializes the SQLAlchemy database instance and provides
database management utilities.
"""

from flask_sqlalchemy import SQLAlchemy
from flask_migrate import Migrate
from datetime import datetime
import uuid

# Initialize SQLAlchemy
db = SQLAlchemy()
migrate = Migrate()


def init_db(app):
    """Initialize database with Flask app."""
    db.init_app(app)
    migrate.init_app(app, db)
    
    with app.app_context():
        # Create all tables
        db.create_all()


def generate_uuid():
    """Generate a UUID string."""
    return str(uuid.uuid4())


def get_timestamp():
    """Get current UTC timestamp."""
    return datetime.utcnow()


class BaseModel(db.Model):
    """Base model with common fields."""
    __abstract__ = True
    
    id = db.Column(db.String(36), primary_key=True, default=generate_uuid)
    created_at = db.Column(db.DateTime, default=get_timestamp, nullable=False)
    updated_at = db.Column(db.DateTime, default=get_timestamp, onupdate=get_timestamp, nullable=False)
    
    def to_dict(self, exclude_fields=None):
        """Convert model instance to dictionary."""
        exclude_fields = exclude_fields or []
        result = {}
        
        for column in self.__table__.columns:
            if column.name not in exclude_fields:
                value = getattr(self, column.name)
                if isinstance(value, datetime):
                    value = value.isoformat()
                result[column.name] = value
        
        return result
    
    def save(self):
        """Save the model instance."""
        db.session.add(self)
        db.session.commit()
        return self
    
    def delete(self):
        """Delete the model instance."""
        db.session.delete(self)
        db.session.commit()
    
    @classmethod
    def find_by_id(cls, id):
        """Find model instance by ID."""
        return cls.query.filter_by(id=id).first()
    
    @classmethod
    def find_all(cls):
        """Find all model instances."""
        return cls.query.all()


class TimestampMixin:
    """Mixin for timestamp fields."""
    created_at = db.Column(db.DateTime, default=get_timestamp, nullable=False)
    updated_at = db.Column(db.DateTime, default=get_timestamp, onupdate=get_timestamp, nullable=False)


def create_tables(app):
    """Create all database tables."""
    with app.app_context():
        db.create_all()


def drop_tables(app):
    """Drop all database tables."""
    with app.app_context():
        db.drop_all()


def reset_database(app):
    """Reset database by dropping and recreating all tables."""
    with app.app_context():
        db.drop_all()
        db.create_all()