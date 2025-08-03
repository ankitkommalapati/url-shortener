# URL Shortener API Documentation

## Base URL

http://localhost:5000

## Endpoints

### Health Check

- **GET** `/`
- **Description**: Check API status and get endpoint information
- **Response**: 200 OK

```json
{
  "status": "URL Shortener API is running",
  "version": "1.0",
  "endpoints": {
    "shorten": "POST /api/shorten",
    "redirect": "GET /<short_code>",
    "analytics": "GET /api/stats/<short_code>"
  }
}


##  Shorten URL
POST /api/shorten
Description: Create a short URL from a long URL
Content-Type: application/json
Request Body:
{
  "url": "https://www.example.com/very/long/url"
}
Response: 201 Created (new) / 200 OK (existing)
{
  "short_code": "abc123",
  "short_url": "http://localhost:5000/abc123",
  "original_url": "https://www.example.com/very/long/url",
  "message": "URL shortened successfully"
}


##  Redirect to Original URL
GET /<short_code>
Description: Redirect to the original URL and increment click count
Response: 302 Found (redirect) / 404 Not Found
Example: GET /abc123 redirects to original URL


##  Get Analytics
GET /api/stats/<short_code>
Description: Get analytics data for a short code
Response: 200 OK / 404 Not Found
{
  "url": "https://www.example.com/very/long/url",
  "clicks": 5,
  "created_at": "2024-01-01T10:00:00",
  "short_code": "abc123",
  "short_url": "http://localhost:5000/abc123"
}


##  List URLs (Admin/Debug)
GET /api/list?page=1&per_page=10
Description: List all shortened URLs (paginated)
Parameters:
page (optional): Page number (default: 1)
per_page (optional): Items per page (default: 10, max: 100)
Response: 200 OK
{
  "urls": [
    {
      "original_url": "https://example.com",
      "short_code": "abc123",
      "short_url": "http://localhost:5000/abc123",
      "clicks": 5,
      "created_at": "2024-01-01T10:00:00"
    }
  ],
  "total": 1,
  "pages": 1,
  "current_page": 1
}


##  Technical Requirements
URL Validation
URLs must include http:// or https:// protocol
URLs must have a valid domain name
Empty URLs are rejected


##  Short Code Format
6 characters long
Alphanumeric (a-z, A-Z, 0-9)
Unique across all mappings
Case-sensitive


##  Error Handling
Proper HTTP status codes
Descriptive error messages
Database rollback on failures
Concurrent request handling


##  Click Tracking
Increment count on each redirect
Thread-safe counter updates
Analytics preserved even if original URL changes
```
