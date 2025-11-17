from flask import Flask, request, jsonify
from flask_cors import CORS
from flask_limiter import Limiter
from flask_limiter.util import get_remote_address
from playwright.sync_api import sync_playwright, TimeoutError as PlaywrightTimeoutError
import random
import time
import os
import uuid
import logging
from urllib.parse import urlparse
from typing import Optional, Dict, Any

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)

app = Flask(__name__)
CORS(app)

# Rate limiting configuration
limiter = Limiter(
    app=app,
    key_func=get_remote_address,
    default_limits=["100 per hour", "20 per minute"],
    storage_uri="memory://"
)

# Configuration from environment variables
DEBUG_MODE = os.getenv('DEBUG_MODE', 'False').lower() == 'true'
HEADLESS_MODE = os.getenv('HEADLESS_MODE', 'True').lower() == 'true'
PAGE_TIMEOUT = int(os.getenv('PAGE_TIMEOUT', '30000'))  # 30 seconds default
WAIT_TIMEOUT = int(os.getenv('WAIT_TIMEOUT', '10000'))  # 10 seconds default
ENABLE_SCREENSHOTS = os.getenv('ENABLE_SCREENSHOTS', 'False').lower() == 'true'

# User agents for rotation
USER_AGENTS = [
    "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36",
    "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36",
    "Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36",
]

def validate_url(url: str) -> bool:
    """
    Validate that the URL is a legitimate Copart URL.

    Args:
        url: The URL to validate

    Returns:
        bool: True if valid, False otherwise
    """
    try:
        parsed = urlparse(url)
        # Only allow HTTPS Copart URLs
        if parsed.scheme != 'https':
            logger.warning(f"Invalid scheme: {parsed.scheme}")
            return False

        # Whitelist Copart domains
        allowed_domains = ['www.copart.com', 'copart.com']
        if parsed.netloc not in allowed_domains:
            logger.warning(f"Invalid domain: {parsed.netloc}")
            return False

        return True
    except Exception as e:
        logger.error(f"URL validation error: {e}")
        return False

def scrape_vehicle_image(url: str) -> Optional[str]:
    """
    Scrape vehicle image from a Copart URL using Playwright.

    Args:
        url: The Copart vehicle URL to scrape

    Returns:
        str: The image URL if found, None otherwise

    Raises:
        Exception: For various scraping errors
    """
    browser = None
    try:
        with sync_playwright() as p:
            # Launch browser in headless mode
            logger.info(f"Launching browser (headless={HEADLESS_MODE})")
            browser = p.chromium.launch(
                headless=HEADLESS_MODE,
                args=['--no-sandbox', '--disable-setuid-sandbox']
            )

            # Create a new page
            page = browser.new_page()

            # Set headers to mimic a real browser
            page.set_extra_http_headers({
                "User-Agent": random.choice(USER_AGENTS),
                "Accept-Language": "en-US,en;q=0.9",
                "Accept-Encoding": "gzip, deflate, br",
                "Referer": "https://www.google.com/",
                "DNT": "1",
                "Connection": "keep-alive",
                "Upgrade-Insecure-Requests": "1"
            })

            # Navigate to the URL with timeout
            logger.info(f"Navigating to URL: {url}")
            try:
                page.goto(url, timeout=PAGE_TIMEOUT, wait_until="domcontentloaded")
            except PlaywrightTimeoutError:
                logger.error(f"Page load timeout for URL: {url}")
                raise Exception("Page load timeout")

            # Wait for the page to be interactive
            page.wait_for_load_state("networkidle", timeout=WAIT_TIMEOUT)

            # Scroll to load lazy images
            logger.info("Scrolling to load lazy images...")
            page.evaluate("window.scrollTo(0, document.body.scrollHeight)")

            # Wait for images to load with a reasonable timeout
            time.sleep(2)  # Brief wait for lazy loading

            # Capture screenshot if enabled (for debugging)
            if ENABLE_SCREENSHOTS:
                screenshot_path = f"/tmp/debug_{uuid.uuid4()}.png"
                page.screenshot(path=screenshot_path)
                logger.info(f"Screenshot saved: {screenshot_path}")

            # Try to find the image with primary selector
            img_url = None
            try:
                logger.info("Attempting primary selector: div.p-image-container-box img")
                img_tag = page.wait_for_selector(
                    "div.p-image-container-box img",
                    timeout=WAIT_TIMEOUT,
                    state="visible"
                )
                if img_tag:
                    img_url = img_tag.get_attribute("src")
                    logger.info(f"Found image with primary selector: {img_url}")
            except PlaywrightTimeoutError:
                logger.warning("Primary selector timeout, trying fallback")

            # Fallback: Search all img tags if primary selector fails
            if not img_url:
                logger.info("Searching all <img> tags for Copart images")
                img_tags = page.query_selector_all("img")
                for img in img_tags:
                    src = img.get_attribute("src")
                    if src and ("copart" in src.lower() or "vehicle" in src.lower()):
                        img_url = src
                        logger.info(f"Found image with fallback: {img_url}")
                        break

            # Close the browser properly
            browser.close()

            if img_url:
                # Ensure we return absolute URLs
                if img_url.startswith('//'):
                    img_url = 'https:' + img_url
                elif img_url.startswith('/'):
                    img_url = 'https://www.copart.com' + img_url

                logger.info(f"Successfully scraped image URL: {img_url}")
                return img_url
            else:
                logger.warning("No image found on the page")
                return None

    except Exception as e:
        logger.error(f"Scraping error: {str(e)}", exc_info=True)
        # Ensure browser is closed even on error
        if browser:
            try:
                browser.close()
            except:
                pass
        raise

@app.route('/health', methods=['GET'])
def health_check():
    """Health check endpoint for monitoring."""
    return jsonify({
        "status": "healthy",
        "service": "copart-image-scraper",
        "version": "2.0.0"
    }), 200

@app.route('/scrape-image', methods=['POST'])
@limiter.limit("10 per minute")
def scrape_image():
    """
    API endpoint to scrape vehicle images from Copart URLs.

    Request body:
        {
            "WebsiteURL": "https://www.copart.com/lot/12345678"
        }

    Returns:
        {
            "VehicleImage": "https://..."
        }
        or
        {
            "error": "Error message"
        }
    """
    try:
        # Validate request body
        if not request.json:
            return jsonify({"error": "Request body must be JSON"}), 400

        data = request.json
        website_url = data.get("WebsiteURL")

        # Validate URL presence
        if not website_url:
            return jsonify({"error": "WebsiteURL is required"}), 400

        # Validate URL is a string
        if not isinstance(website_url, str):
            return jsonify({"error": "WebsiteURL must be a string"}), 400

        # Validate URL format and domain
        if not validate_url(website_url):
            return jsonify({
                "error": "Invalid URL. Only HTTPS Copart URLs are allowed"
            }), 400

        logger.info(f"Scraping request for URL: {website_url}")

        # Scrape the image
        image_url = scrape_vehicle_image(website_url)

        if image_url:
            return jsonify({"VehicleImage": image_url}), 200
        else:
            return jsonify({
                "error": "No vehicle image found on the page"
            }), 404

    except PlaywrightTimeoutError:
        logger.error("Timeout error during scraping")
        return jsonify({
            "error": "Request timeout. The page took too long to load"
        }), 504

    except Exception as e:
        logger.error(f"Unexpected error: {str(e)}", exc_info=True)
        # Don't expose internal errors in production
        if DEBUG_MODE:
            return jsonify({"error": str(e)}), 500
        else:
            return jsonify({
                "error": "An internal error occurred. Please try again later"
            }), 500

@app.errorhandler(429)
def ratelimit_handler(e):
    """Handle rate limit errors."""
    return jsonify({
        "error": "Rate limit exceeded. Please try again later"
    }), 429

if __name__ == "__main__":
    port = int(os.getenv('PORT', 5000))
    app.run(
        host="0.0.0.0",
        port=port,
        debug=DEBUG_MODE,
        threaded=True  # Enable multi-threading
    )
