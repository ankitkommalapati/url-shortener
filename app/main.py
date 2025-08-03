from flask import Flask, request, jsonify, redirect
from models import db, URLMapping
import os
import logging

# Setup logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

def create_app():
    app = Flask(__name__)
    
    # Configuration
    app.config['SQLALCHEMY_DATABASE_URI'] = os.environ.get('DATABASE_URL', 'sqlite:///url_shortener.db')
    app.config['SQLALCHEMY_TRACK_MODIFICATIONS'] = False
    app.config['SECRET_KEY'] = os.environ.get('SECRET_KEY', 'dev-secret-key')
    
    # Initialize database
    db.init_app(app)
    
    # Routes
    @app.route('/', methods=['GET'])
    def health_check():
        """Health check endpoint"""
        return jsonify({
            'status': 'URL Shortener API is running',
            'version': '1.0',
            'endpoints': {
                'shorten': 'POST /api/shorten',
                'redirect': 'GET /<short_code>',
                'analytics': 'GET /api/stats/<short_code>'
            }
        }), 200
    
    @app.route('/api/shorten', methods=['POST'])
    def shorten_url():
        """Shorten a URL"""
        try:
            # Validate content type
            if not request.is_json:
                return jsonify({'error': 'Content-Type must be application/json'}), 400
            
            data = request.get_json()
            
            # Validate request data
            if not data:
                return jsonify({'error': 'No JSON data provided'}), 400
            
            if 'url' not in data:
                return jsonify({'error': 'Missing required field: url'}), 400
            
            original_url = data['url'].strip()
            
            # Validate URL
            if not original_url:
                return jsonify({'error': 'URL cannot be empty'}), 400
            
            if not URLMapping.is_valid_url(original_url):
                return jsonify({'error': 'Invalid URL format. Must include http:// or https://'}), 400
            
            # Check if URL already exists
            existing_mapping = URLMapping.query.filter_by(original_url=original_url).first()
            if existing_mapping:
                logger.info(f"Returning existing short code for URL: {original_url}")
                return jsonify({
                    'short_code': existing_mapping.short_code,
                    'short_url': f'http://localhost:5000/{existing_mapping.short_code}',
                    'original_url': original_url,
                    'message': 'URL already shortened'
                }), 200
            
            # Generate short code
            short_code = URLMapping.generate_short_code()
            
            # Create new mapping
            url_mapping = URLMapping(
                original_url=original_url,
                short_code=short_code
            )
            
            db.session.add(url_mapping)
            db.session.commit()
            
            logger.info(f"Created short URL: {short_code} -> {original_url}")
            
            return jsonify({
                'short_code': short_code,
                'short_url': f'http://localhost:5000/{short_code}',
                'original_url': original_url,
                'message': 'URL shortened successfully'
            }), 201
        
        except Exception as e:
            db.session.rollback()
            logger.error(f"Error shortening URL: {str(e)}")
            return jsonify({'error': 'Failed to shorten URL'}), 500
    
    @app.route('/<short_code>', methods=['GET'])
    def redirect_url(short_code):
        """Redirect to original URL"""
        try:
            # Validate short code format
            if not short_code or len(short_code) != 6:
                return jsonify({'error': 'Invalid short code format'}), 400
            
            # Find URL mapping
            url_mapping = URLMapping.query.filter_by(short_code=short_code).first()
            
            if not url_mapping:
                return jsonify({'error': 'Short code not found'}), 404
            
            # Increment click count
            url_mapping.clicks += 1
            db.session.commit()
            
            logger.info(f"Redirecting {short_code} to {url_mapping.original_url} (clicks: {url_mapping.clicks})")
            
            # Redirect to original URL
            return redirect(url_mapping.original_url, code=302)
        
        except Exception as e:
            logger.error(f"Error redirecting {short_code}: {str(e)}")
            return jsonify({'error': 'Redirect failed'}), 500
    
    @app.route('/api/stats/<short_code>', methods=['GET'])
    def get_analytics(short_code):
        """Get analytics for a short code"""
        try:
            # Validate short code format
            if not short_code or len(short_code) != 6:
                return jsonify({'error': 'Invalid short code format'}), 400
            
            # Find URL mapping
            url_mapping = URLMapping.query.filter_by(short_code=short_code).first()
            
            if not url_mapping:
                return jsonify({'error': 'Short code not found'}), 404
            
            return jsonify({
                'url': url_mapping.original_url,
                'clicks': url_mapping.clicks,
                'created_at': url_mapping.created_at.isoformat(),
                'short_code': short_code,
                'short_url': f'http://localhost:5000/{short_code}'
            }), 200
        
        except Exception as e:
            logger.error(f"Error getting analytics for {short_code}: {str(e)}")
            return jsonify({'error': 'Failed to get analytics'}), 500
    
    # Additional utility endpoints
    @app.route('/api/list', methods=['GET'])
    def list_urls():
        """List all shortened URLs (for debugging/admin)"""
        try:
            page = request.args.get('page', 1, type=int)
            per_page = min(request.args.get('per_page', 10, type=int), 100)
            
            mappings = URLMapping.query.order_by(URLMapping.created_at.desc()).paginate(
                page=page, per_page=per_page, error_out=False
            )
            
            return jsonify({
                'urls': [mapping.to_dict() for mapping in mappings.items],
                'total': mappings.total,
                'pages': mappings.pages,
                'current_page': page
            }), 200
        
        except Exception as e:
            logger.error(f"Error listing URLs: {str(e)}")
            return jsonify({'error': 'Failed to list URLs'}), 500
    
    # Error handlers
    @app.errorhandler(404)
    def not_found(error):
        return jsonify({'error': 'Endpoint not found'}), 404
    
    @app.errorhandler(405)
    def method_not_allowed(error):
        return jsonify({'error': 'Method not allowed'}), 405
    
    @app.errorhandler(500)
    def internal_error(error):
        db.session.rollback()
        return jsonify({'error': 'Internal server error'}), 500
    
    return app

def init_database(app):
    """Initialize database"""
    with app.app_context():
        db.create_all()
        print("Database initialized successfully")

# Create app instance
app = create_app()

if __name__ == '__main__':
    init_database(app)
    app.run(debug=True, host='0.0.0.0', port=5000)