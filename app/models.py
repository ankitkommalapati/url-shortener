from flask_sqlalchemy import SQLAlchemy
from datetime import datetime
import string
import random

db = SQLAlchemy()

class URLMapping(db.Model):
    __tablename__ = 'url_mappings'
    
    id = db.Column(db.Integer, primary_key=True)
    original_url = db.Column(db.Text, nullable=False)
    short_code = db.Column(db.String(6), unique=True, nullable=False, index=True)
    clicks = db.Column(db.Integer, default=0)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    
    def __repr__(self):
        return f'<URLMapping {self.short_code} -> {self.original_url}>'
    
    def to_dict(self):
        """Convert to dictionary for JSON serialization"""
        return {
            'original_url': self.original_url,
            'short_code': self.short_code,
            'short_url': f'http://localhost:5000/{self.short_code}',
            'clicks': self.clicks,
            'created_at': self.created_at.isoformat()
        }
    
    @staticmethod
    def generate_short_code():
        """Generate a unique 6-character alphanumeric code"""
        characters = string.ascii_letters + string.digits
        while True:
            code = ''.join(random.choice(characters) for _ in range(6))
            if not URLMapping.query.filter_by(short_code=code).first():
                return code
    
    @staticmethod
    def is_valid_url(url):
        """Validate URL format"""
        try:
            from urllib.parse import urlparse
            result = urlparse(url)
            return all([result.scheme, result.netloc]) and result.scheme in ['http', 'https']
        except:
            return False