import pytest
import json
from app.main import create_app
from models import db, URLMapping

@pytest.fixture
def app():
    """Create application for testing"""
    app = create_app()
    app.config['TESTING'] = True
    app.config['SQLALCHEMY_DATABASE_URI'] = 'sqlite:///:memory:'
    
    with app.app_context():
        db.create_all()
        yield app
        db.drop_all()

@pytest.fixture
def client(app):
    """Create test client"""
    return app.test_client()

@pytest.fixture
def sample_url_mapping(app):
    """Create sample URL mapping for testing"""
    with app.app_context():
        mapping = URLMapping(
            original_url='https://www.example.com/very/long/url',
            short_code='abc123'
        )
        db.session.add(mapping)
        db.session.commit()
        return mapping

def test_health_check(client):
    """Test health check endpoint"""
    response = client.get('/')
    assert response.status_code == 200
    data = json.loads(response.data)
    assert 'status' in data
    assert 'URL Shortener API is running' in data['status']

def test_shorten_valid_url(client):
    """Test shortening a valid URL"""
    url_data = {
        'url': 'https://www.example.com/very/long/url'
    }
    response = client.post('/api/shorten',
                          data=json.dumps(url_data),
                          content_type='application/json')
    
    assert response.status_code == 201
    data = json.loads(response.data)
    assert 'short_code' in data
    assert 'short_url' in data
    assert len(data['short_code']) == 6
    assert data['original_url'] == url_data['url']

def test_shorten_invalid_url(client):
    """Test shortening an invalid URL"""
    url_data = {
        'url': 'not-a-valid-url'
    }
    response = client.post('/api/shorten',
                          data=json.dumps(url_data),
                          content_type='application/json')
    
    assert response.status_code == 400
    data = json.loads(response.data)
    assert 'error' in data

def test_shorten_missing_url(client):
    """Test shortening with missing URL"""
    response = client.post('/api/shorten',
                          data=json.dumps({}),
                          content_type='application/json')
    
    assert response.status_code == 400
    data = json.loads(response.data)
    assert 'error' in data
    assert 'Missing required field: url' in data['error']

def test_shorten_no_json(client):
    """Test shortening without JSON content type"""
    response = client.post('/api/shorten',
                          data='url=https://example.com')
    
    assert response.status_code == 400
    data = json.loads(response.data)
    assert 'Content-Type must be application/json' in data['error']

def test_redirect_existing_code(client, sample_url_mapping):
    """Test redirecting with existing short code"""
    response = client.get(f'/{sample_url_mapping.short_code}')
    assert response.status_code == 302
    assert response.location == sample_url_mapping.original_url

def test_redirect_nonexistent_code(client):
    """Test redirecting with non-existent short code"""
    response = client.get('/xyz999')
    assert response.status_code == 404
    data = json.loads(response.data)
    assert 'Short code not found' in data['error']

def test_redirect_invalid_code_format(client):
    """Test redirecting with invalid short code format"""
    response = client.get('/abc')  # Too short
    assert response.status_code == 400
    data = json.loads(response.data)
    assert 'Invalid short code format' in data['error']

def test_analytics_existing_code(client, sample_url_mapping):
    """Test analytics for existing short code"""
    # First, make a redirect to increment clicks
    client.get(f'/{sample_url_mapping.short_code}')
    
    response = client.get(f'/api/stats/{sample_url_mapping.short_code}')
    assert response.status_code == 200
    data = json.loads(response.data)
    assert 'url' in data
    assert 'clicks' in data
    assert 'created_at' in data
    assert data['clicks'] == 1
    assert data['url'] == sample_url_mapping.original_url

def test_analytics_nonexistent_code(client):
    """Test analytics for non-existent short code"""
    response = client.get('/api/stats/xyz999')
    assert response.status_code == 404
    data = json.loads(response.data)
    assert 'Short code not found' in data['error']

def test_click_tracking(client, sample_url_mapping):
    """Test that clicks are properly tracked"""
    # Make multiple redirects
    for _ in range(3):
        client.get(f'/{sample_url_mapping.short_code}')
    
    # Check analytics
    response = client.get(f'/api/stats/{sample_url_mapping.short_code}')
    data = json.loads(response.data)
    assert data['clicks'] == 3

def test_duplicate_url_shortening(client):
    """Test shortening the same URL twice"""
    url_data = {'url': 'https://www.example.com/test'}
    
    # First request
    response1 = client.post('/api/shorten',
                           data=json.dumps(url_data),
                           content_type='application/json')
    assert response1.status_code == 201
    data1 = json.loads(response1.data)
    
    # Second request with same URL
    response2 = client.post('/api/shorten',
                           data=json.dumps(url_data),
                           content_type='application/json')
    assert response2.status_code == 200
    data2 = json.loads(response2.data)
    
    # Should return the same short code
    assert data1['short_code'] == data2['short_code']

def test_list_urls(client, sample_url_mapping):
    """Test listing all URLs"""
    response = client.get('/api/list')
    assert response.status_code == 200
    data = json.loads(response.data)
    assert 'urls' in data
    assert 'total' in data
    assert len(data['urls']) >= 1

def test_url_validation_edge_cases(client):
    """Test URL validation edge cases"""
    test_cases = [
        {'url': '', 'should_fail': True},
        {'url': 'http://example.com', 'should_fail': False},
        {'url': 'https://example.com', 'should_fail': False},
        {'url': 'ftp://example.com', 'should_fail': True},
        {'url': 'example.com', 'should_fail': True},
        {'url': 'https://example.com/path?query=1', 'should_fail': False},
    ]
    
    for case in test_cases:
        response = client.post('/api/shorten',
                              data=json.dumps({'url': case['url']}),
                              content_type='application/json')
        
        if case['should_fail']:
            assert response.status_code == 400
        else:
            assert response.status_code in [200, 201]

def test_short_code_uniqueness(client):
    """Test that short codes are unique"""
    url_data1 = {'url': 'https://www.example1.com'}
    url_data2 = {'url': 'https://www.example2.com'}
    
    response1 = client.post('/api/shorten',
                           data=json.dumps(url_data1),
                           content_type='application/json')
    response2 = client.post('/api/shorten',
                           data=json.dumps(url_data2),
                           content_type='application/json')
    
    data1 = json.loads(response1.data)
    data2 = json.loads(response2.data)
    
    assert data1['short_code'] != data2['short_code']

def test_concurrent_requests(client):
    """Test handling concurrent requests"""
    import threading
    import time
    
    results = []
    
    def make_request():
        url_data = {'url': f'https://example.com/{time.time()}'}
        response = client.post('/api/shorten',
                              data=json.dumps(url_data),
                              content_type='application/json')
        results.append(response.status_code)
    
    # Create multiple threads
    threads = []
    for _ in range(5):
        thread = threading.Thread(target=make_request)
        threads.append(thread)
        thread.start()
    
    # Wait for all threads to complete
    for thread in threads:
        thread.join()
    
    # All requests should succeed
    assert all(status in [200, 201] for status in results)