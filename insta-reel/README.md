# Instagram Reel Scraper - Free GraphQL API | No Authentication Required

> A Python-based Instagram scraper that extracts public reel metadata, video URLs, and engagement metrics using reverse-engineered GraphQL API without requiring authentication or API keys.

[![Python Version](https://img.shields.io/badge/python-3.7%2B-blue.svg)](https://www.python.org/downloads/)
[![License](https://img.shields.io/badge/license-MIT-green.svg)](LICENSE)
[![Maintenance](https://img.shields.io/badge/maintained-yes-brightgreen.svg)](https://github.com/yourusername/instagram-reel-scraper)

## 📋 Table of Contents

- [Features](#features)
- [How It Works](#how-it-works)
- [Installation](#installation)
- [Usage](#usage)
- [Output Structure](#output-structure)
- [Workflow Methodology](#workflow-methodology)
- [Error Handling](#error-handling)
- [Legal Disclaimer](#legal-disclaimer)
- [Contributing](#contributing)
- [License](#license)

## ✨ Features

- **No Authentication Required**: Scrape public Instagram reels without login credentials
- **Comprehensive Data Extraction**: Get video URLs, thumbnails, captions, engagement metrics, and metadata
- **Multiple Video Quality Options**: Access videos in resolutions from 240p to 1080p
- **DASH Manifest Support**: Extract adaptive streaming video segments
- **Robust Error Handling**: Built-in rate limiting, timeout, and HTTP error management
- **Browser Mimicry**: Authentic headers and payloads to bypass detection
- **JSON Output**: Clean, structured data saved automatically

## 🔍 How It Works

This scraper uses reverse-engineering techniques to interact with Instagram's internal GraphQL API:

1. **Shortcode Extraction**: Parses Instagram reel URLs to extract unique identifiers
2. **GraphQL Query**: Sends authenticated-looking requests to Instagram's GraphQL endpoint
3. **Response Parsing**: Extracts and structures comprehensive reel metadata
4. **Data Export**: Saves results in clean JSON format for further processing

### Data Retrieved

- 📹 **Video Information**: Multiple quality URLs, dimensions, duration, DASH manifests
- 🖼️ **Images**: Thumbnail URLs in various resolutions
- 👤 **User Data**: Username, profile picture, verification status
- 📊 **Engagement**: Like count, comment count, view count
- 🎵 **Audio**: Original sound information and audio URLs
- 📝 **Content**: Full captions and metadata

## 🚀 Installation

### Prerequisites

- Python 3.7 or higher
- pip package manager

### Install Dependencies

```bash
pip install requests
```

### Clone Repository

```bash
git clone https://github.com/yourusername/instagram-reel-scraper.git
cd instagram-reel-scraper
```

## 💻 Usage

### Basic Usage

```python
python graphql_api_media_shrtcode_info.py
```

When prompted, enter an Instagram reel URL:
```
Enter Instagram reel URL: https://www.instagram.com/oxford.mathematics/reel/DOvzTywjPGN/
```

### Command Line Usage

```bash
python graphql_api_media_shrtcode_info.py "https://www.instagram.com/reel/YOUR_REEL_ID/"
```

### Programmatic Usage

```python
from graphql_api_media_shrtcode_info import scrape_instagram_reel

url = "https://www.instagram.com/oxford.mathematics/reel/DOvzTywjPGN/"
result = scrape_instagram_reel(url)

if not result['error']:
    print(f"Video URL: {result['data']['data']['xdt_api__v1__media__shortcode__web_info']['items'][0]['video_versions'][0]['url']}")
    print(f"Likes: {result['data']['data']['xdt_api__v1__media__shortcode__web_info']['items'][0]['like_count']}")
else:
    print(f"Error: {result['message']}")
```

## 📦 Output Structure

The script generates a JSON file named `{SHORTCODE}_response.json` with the following structure:

```json
{
  "data": {
    "xdt_api__v1__media__shortcode__web_info": {
      "items": [
        {
          "code": "DOvzTywjPGN",
          "video_versions": [...],
          "image_versions2": {...},
          "user": {...},
          "like_count": 10046,
          "comment_count": 163,
          "caption": {...},
          "clips_metadata": {...}
        }
      ]
    }
  }
}
```

### Example Output

```
Scraping: https://www.instagram.com/oxford.mathematics/reel/DOvzTywjPGN/

Status: SUCCESS
Message: Success
Status Code: 200
File saved: DOvzTywjPGN_response.json
```

## 🛠️ Workflow Methodology

This project follows a systematic reverse-engineering approach:

### 1. **API Discovery**
- Inspect Instagram's network requests using Chrome DevTools
- Identify GraphQL endpoints and query structures

### 2. **Request Analysis**
- Extract headers, cookies, and payload formats
- Document authentication mechanisms and parameters

### 3. **Curl to Python Conversion**
- Use Postman to convert browser requests to Python code
- Test and validate API responses

### 4. **Dynamic Parameter Generation**
- Build functions to generate URL-specific payloads
- Implement shortcode extraction and encoding

### 5. **Browser Mimicry**
- Collect authentic headers from real browser sessions
- Replicate user-agent strings and CSRF tokens

### 6. **Testing & Refinement**
- Validate against multiple reel URLs
- Implement error handling for edge cases

### 7. **Production Deployment**
- Package as reusable Python module
- Add comprehensive error handling and logging

## ⚠️ Error Handling

The script includes robust error handling for common scenarios:

| Error Code | Description | Solution |
|------------|-------------|----------|
| 429 | Rate Limited | Wait and retry later |
| 404 | Reel Not Found | Check URL or privacy settings |
| 408 | Request Timeout | Check internet connection |
| 500 | Server Error | Retry after some time |

### Example Error Response

```json
{
  "error": true,
  "status_code": 429,
  "message": "Rate limited. Please try again later."
}
```

## 🔧 Advanced Configuration

### Custom Headers

You can modify headers in the script for better compatibility:

```python
headers = {
    'user-agent': 'Your Custom User Agent',
    'x-csrftoken': 'Your CSRF Token',
    'x-ig-app-id': '936619743392459'
}
```

### Timeout Configuration

Adjust request timeout (default: 10 seconds):

```python
response = requests.post(url, headers=headers, data=payload, timeout=30)
```

## 📊 Use Cases

- **Content Analysis**: Analyze trending reels and engagement patterns
- **Data Collection**: Build datasets for machine learning projects
- **Market Research**: Track competitor content and performance
- **Archiving**: Backup public content for research purposes
- **Analytics**: Monitor brand mentions and user-generated content

## ⚖️ Legal Disclaimer

**IMPORTANT**: This tool is for educational purposes only.

- Only scrape **public** content
- Respect Instagram's Terms of Service and robots.txt
- Do not use for commercial purposes without permission
- Implement rate limiting to avoid overwhelming servers
- Be aware that web scraping may violate terms of service

**The authors are not responsible for misuse of this tool.**

## 🤝 Contributing

Contributions are welcome! Please follow these guidelines:

1. Fork the repository
2. Create a feature branch (`git checkout -b feature/AmazingFeature`)
3. Commit changes (`git commit -m 'Add AmazingFeature'`)
4. Push to branch (`git push origin feature/AmazingFeature`)
5. Open a Pull Request

### Development Setup

```bash
git clone https://github.com/yourusername/instagram-reel-scraper.git
cd instagram-reel-scraper
pip install -r requirements.txt
```

## 📝 TODO

- [ ] Add support for Instagram posts (not just reels)
- [ ] Implement comment scraping functionality
- [ ] Add bulk URL processing
- [ ] Create GUI interface
- [ ] Add proxy support for rate limit mitigation
- [ ] Implement data export to CSV/Excel

## 🐛 Known Issues

- Rate limiting may occur with excessive requests
- Private or age-restricted content cannot be accessed
- Video URLs may expire after some time

## 📚 Resources

- [Instagram GraphQL API Documentation](https://developers.facebook.com/docs/instagram-api/)
- [Python Requests Library](https://requests.readthedocs.io/)
- [Web Scraping Best Practices](https://www.scrapehero.com/web-scraping-best-practices/)

## 📄 License

This project is licensed under the MIT License - see the [LICENSE](LICENSE) file for details.

## 👨‍💻 Author

**Your Name**
- GitHub: [@seotanvirbd](https://github.com/seotanvirbd)
- LinkedIn: [Mohammad Tanvir](https://www.linkedin.com/in/seotanvirbd/)

## ⭐ Show Your Support

If this project helped you, please give it a ⭐️!

## 📞 Contact

For questions or feedback, please open an issue on GitHub.

---

**Made with ❤️ for the developer community**
