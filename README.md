# Copart Image Scraper API

A production-ready Flask API that scrapes vehicle images from Copart URLs using Playwright.

## Version 2.0.0 - Production Ready

This version includes comprehensive security, performance, and stability improvements.

## Features

- ✅ **Headless Browser Automation** - Uses Playwright in headless mode
- ✅ **Security Hardened** - URL validation, rate limiting, and SSRF protection
- ✅ **Production Ready** - Proper error handling, logging, and resource management
- ✅ **Multi-threaded** - Handles concurrent requests efficiently
- ✅ **Health Checks** - Monitoring endpoint for deployment platforms
- ✅ **Configurable** - Environment variables for all settings
- ✅ **Rate Limited** - Prevents abuse with configurable limits
- ✅ **Timeout Protection** - Prevents hanging on slow/unresponsive sites

## API Endpoints

### POST /scrape-image

Scrapes a vehicle image from a Copart URL.

**Request:**
```json
{
  "WebsiteURL": "https://www.copart.com/lot/12345678"
}
```

**Response (Success):**
```json
{
  "VehicleImage": "https://cs.copart.com/v1/..."
}
```

**Response (Error):**
```json
{
  "error": "Error message"
}
```

**Rate Limits:**
- 10 requests per minute per IP
- 100 requests per hour per IP

### GET /health

Health check endpoint for monitoring.

**Response:**
```json
{
  "status": "healthy",
  "service": "copart-image-scraper",
  "version": "2.0.0"
}
```

## Installation

### Local Development

1. Clone the repository:
```bash
git clone <repository-url>
cd copart-image-scraping
```

2. Install Python dependencies:
```bash
pip install -r requirements.txt
```

3. Install Playwright browsers:
```bash
playwright install chromium
```

4. Copy environment variables (optional):
```bash
cp .env.example .env
```

5. Run the server:
```bash
python api.py
```

The API will be available at `http://localhost:5000`

### Docker Deployment

Build and run with Docker:

```bash
docker build -t copart-scraper .
docker run -p 5000:5000 copart-scraper
```

### Vercel Deployment

1. Install Vercel CLI:
```bash
npm install -g vercel
```

2. Deploy:
```bash
vercel
```

### Render Deployment

1. Connect your repository to Render
2. Set build command: `bash render-build.sh && pip install -r requirements.txt`
3. Set start command: `gunicorn api:app --bind 0.0.0.0:5000`

## Environment Variables

| Variable | Default | Description |
|----------|---------|-------------|
| `DEBUG_MODE` | `False` | Enable debug mode (DO NOT use in production) |
| `HEADLESS_MODE` | `True` | Run browser in headless mode |
| `PAGE_TIMEOUT` | `30000` | Page load timeout in milliseconds |
| `WAIT_TIMEOUT` | `10000` | Element wait timeout in milliseconds |
| `ENABLE_SCREENSHOTS` | `False` | Save debug screenshots to /tmp |
| `PORT` | `5000` | Server port |

## Security Features

### URL Validation
- Only accepts HTTPS URLs
- Whitelists Copart domains only
- Prevents SSRF attacks

### Rate Limiting
- Per-IP rate limiting
- Configurable limits
- Protection against DoS attacks

### Error Handling
- No internal error exposure in production
- Structured logging
- Proper timeout handling

### Resource Management
- Proper browser cleanup on errors
- No resource leaks
- Efficient multi-threading

## Example Usage

### cURL
```bash
curl -X POST http://localhost:5000/scrape-image \
  -H "Content-Type: application/json" \
  -d '{"WebsiteURL": "https://www.copart.com/lot/12345678"}'
```

### Python
```python
import requests

response = requests.post(
    'http://localhost:5000/scrape-image',
    json={'WebsiteURL': 'https://www.copart.com/lot/12345678'}
)

if response.status_code == 200:
    image_url = response.json()['VehicleImage']
    print(f"Image URL: {image_url}")
else:
    print(f"Error: {response.json()['error']}")
```

### JavaScript
```javascript
fetch('http://localhost:5000/scrape-image', {
  method: 'POST',
  headers: {
    'Content-Type': 'application/json',
  },
  body: JSON.stringify({
    WebsiteURL: 'https://www.copart.com/lot/12345678'
  })
})
.then(response => response.json())
.then(data => {
  if (data.VehicleImage) {
    console.log('Image URL:', data.VehicleImage);
  } else {
    console.error('Error:', data.error);
  }
});
```

## Changelog

### Version 2.0.0 (Current)

**Critical Fixes:**
- ✅ Fixed headless mode (was disabled, now enabled by default)
- ✅ Fixed vercel.json pointing to wrong file
- ✅ Fixed resource leaks on errors
- ✅ Fixed single-threaded server (now multi-threaded)
- ✅ Fixed hardcoded screenshot paths

**Security Improvements:**
- ✅ Added URL validation and SSRF protection
- ✅ Added rate limiting
- ✅ Removed debug mode from production
- ✅ Added proper error handling (no internal error exposure)
- ✅ Added request validation

**Performance Improvements:**
- ✅ Added configurable timeouts
- ✅ Improved wait strategies (networkidle instead of fixed delays)
- ✅ Reduced wait time from 5s to 2s for lazy loading
- ✅ Added browser args for better performance (--no-sandbox)

**New Features:**
- ✅ Added health check endpoint
- ✅ Added structured logging
- ✅ Added environment variable configuration
- ✅ Added type hints and docstrings
- ✅ Added absolute URL normalization
- ✅ Updated User-Agent strings to latest Chrome

**Code Quality:**
- ✅ Added comprehensive documentation
- ✅ Fixed package.json (removed incorrect Flask npm dependencies)
- ✅ Added .env.example for configuration reference
- ✅ Improved error messages and logging

## Troubleshooting

### "Invalid URL" Error
Make sure you're using HTTPS and a valid Copart domain (www.copart.com or copart.com).

### "Rate limit exceeded" Error
You've exceeded the rate limit. Wait a minute and try again, or adjust rate limits in code.

### "Page load timeout" Error
The target page took too long to load. This could be due to:
- Slow network connection
- Copart site being down
- Invalid URL

Try increasing `PAGE_TIMEOUT` environment variable.

### "No vehicle image found" Error
The scraper couldn't find an image on the page. This could be due to:
- Invalid lot number
- Copart changed their HTML structure
- Page doesn't have images yet

## Development

### Running Tests
```bash
# TODO: Add unit tests
pytest
```

### Code Style
```bash
# Format code
black api.py

# Lint code
pylint api.py
```

## License

MIT License

## Contributing

Pull requests are welcome. For major changes, please open an issue first to discuss what you would like to change.

## Support

For issues and questions, please open an issue on GitHub.
