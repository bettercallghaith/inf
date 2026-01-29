# Instagram & Website Analyzer API

A FastAPI application that analyzes Instagram accounts and websites with focus on Qatar contact information.

## 📁 Folder Structure

```
instagram-website-analyzer/
│
├── app/
│   └── main.py              # Main FastAPI application
│
├── requirements.txt          # Python dependencies
├── docker-compose.yml        # Docker compose configuration
├── Dockerfile                # Docker configuration
├── .env.example              # Environment variables template
├── test_api.py               # Test script
└── README.md                 # This file
```

## Features

### Instagram Analysis (`/api/instagram`)
- ✅ Follower count
- ✅ Following count
- ✅ Number of posts
- ✅ Engagement rate (calculated from recent posts)
- ✅ Last posted date
- ✅ Verification status
- ✅ Private/Public status
- ✅ Biography

### Website Analysis (`/api/website`)
- ✅ Detects Qatar phone numbers (+974)
- ✅ Extracts email addresses
- ✅ Measures page load time
- ✅ Calculates content quality score
- ✅ Word count analysis
- ✅ Contact information detection

## Installation

1. Navigate to project directory:
```bash
cd instagram-website-analyzer
```

2. Install dependencies:
```bash
pip install -r requirements.txt
```

## Usage

### Method 1: Direct Python (Port 4999)

```bash
cd app
python main.py
```

### Method 2: Uvicorn (Port 4999)

```bash
uvicorn app.main:app --reload --host 0.0.0.0 --port 4999
```

### Method 3: Docker

```bash
docker-compose up --build
```

The API will be available at `http://localhost:4999`

### API Documentation
- Swagger UI: `http://localhost:4999/docs`
- ReDoc: `http://localhost:4999/redoc`

## API Endpoints

### 1. Instagram Analysis

**Endpoint:** `POST /api/instagram`

**Request:**
```json
{
  "username": "cristiano"
}
```

**Response:**
```json
{
  "username": "cristiano",
  "followers": 650000000,
  "following": 580,
  "posts_count": 3500,
  "account_created": "N/A",
  "engagement_rate": 2.45,
  "last_posted_date": "2026-01-26 14:30:00",
  "is_verified": true,
  "is_private": false,
  "biography": "Footballer"
}
```

### 2. Website Analysis

**Endpoint:** `POST /api/website`

**Request:**
```json
{
  "url": "https://www.notjustanalytics.com"
}
```

**Response:**
```json
{
  "url": "https://www.notjustanalytics.com",
  "has_974_number": true,
  "phone_numbers_974": ["+974 12345678", "974 87654321"],
  "emails": ["info@example.com", "contact@example.com"],
  "page_load_time": 1.85,
  "content_quality_score": 85.0,
  "word_count": 1250,
  "has_contact_info": true
}
```

## Content Quality Score Breakdown

The website quality score is calculated based on:
- **Content Length** (up to 30 points): More content = better
- **Title Tag** (10 points): Has proper title
- **Meta Description** (10 points): Has meta description
- **Headings** (15 points): Uses H1, H2, H3 tags
- **Images Alt Text** (10 points): >50% of images have alt text
- **Load Time** (up to 15 points): Faster = better
  - < 2 seconds: 15 points
  - < 4 seconds: 10 points
  - < 6 seconds: 5 points
- **Contact Info** (10 points): Has phone or email

**Total Score:** 100 points

## Example Usage with cURL

### Check Instagram:
```bash
curl -X POST "http://localhost:4999/api/instagram" \
  -H "Content-Type: application/json" \
  -d '{"username": "cristiano"}'
```

### Check Website:
```bash
curl -X POST "http://localhost:4999/api/website" \
  -H "Content-Type: application/json" \
  -d '{"url": "https://www.notjustanalytics.com"}'
```

## Example Usage with Python

```python
import requests

BASE_URL = "http://localhost:4999"

# Instagram analysis
response = requests.post(
    f"{BASE_URL}/api/instagram",
    json={"username": "cristiano"}
)
print(response.json())

# Website analysis
response = requests.post(
    f"{BASE_URL}/api/website",
    json={"url": "https://www.notjustanalytics.com"}
)
print(response.json())
```

## Testing

Run the test script:
```bash
python test_api.py
```

Make sure the API is running on port 4999 before testing.

## Notes

- **Instagram**: Uses `instagrapi` library which works with public Instagram data
- **Website**: Analyzes publicly accessible websites, extracts Qatar phone numbers (+974) and emails
- No Instagram login required for public accounts
- Rate limiting may apply for Instagram API calls
- **Port**: Runs on port 4999 by default

## Troubleshooting

### Port already in use
```bash
# Check what's using port 4999
lsof -i :4999

# Kill the process if needed
kill -9 <PID>
```

### Instagram analysis fails:
- Make sure the username is correct
- Check if the account is public
- Instagram may temporarily block too many requests

### Website analysis fails:
- Check if the URL is correct and accessible
- Some websites may block automated requests
- Increase timeout if needed (currently 30s)

## Environment Variables

Copy `.env.example` to `.env` and customize if needed:
```bash
cp .env.example .env
```

Default values work fine for most cases.
