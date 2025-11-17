# RFID Dashboard Web Server

A comprehensive web application for uploading, managing, and visualizing RFID data from anywhere. Built with Flask and SQLite.

## Features

- **File Upload Interface**: Easy-to-use web interface for uploading CSV, JSON, or TXT files
- **REST API**: Full-featured API for programmatic data uploads
- **Real-time Dashboard**: Interactive dashboard for viewing and analyzing RFID scans
- **Statistics**: Comprehensive statistics including total scans, unique tags, and more
- **Filtering**: Advanced filtering by tag ID, reader ID, location, and date range
- **Data Storage**: SQLite database for reliable data persistence
- **Multiple Upload Sources**: Support file uploads and direct API calls

## Quick Start

### Installation

1. Clone the repository:
```bash
git clone <repository-url>
cd RFID_Dashboard
```

2. Install dependencies:
```bash
pip install -r requirements.txt
```

3. Run the application:
```bash
python app.py
```

The server will start on `http://localhost:5000`

### Production Deployment

For production, use gunicorn:
```bash
gunicorn -w 4 -b 0.0.0.0:5000 app:app
```

## Usage

### Web Interface

1. **Upload Data**: Navigate to `http://localhost:5000/` to access the upload interface
2. **View Dashboard**: Navigate to `http://localhost:5000/dashboard` to view your data

### Data Format

#### CSV Format
```csv
tag_id,reader_id,location,timestamp,data
RFID001,READER01,Warehouse A,2025-11-17T10:30:00,Item scanned
RFID002,READER01,Warehouse A,2025-11-17T10:31:00,Item scanned
RFID003,READER02,Warehouse B,2025-11-17T10:32:00,Item scanned
```

#### JSON Format
```json
[
  {
    "tag_id": "RFID001",
    "reader_id": "READER01",
    "location": "Warehouse A",
    "timestamp": "2025-11-17T10:30:00",
    "data": "Item scanned"
  },
  {
    "tag_id": "RFID002",
    "reader_id": "READER01",
    "location": "Warehouse A",
    "timestamp": "2025-11-17T10:31:00",
    "data": "Item scanned"
  }
]
```

**Field Descriptions:**
- `tag_id` (required): Unique RFID tag identifier
- `reader_id` (optional): RFID reader identifier
- `location` (optional): Physical location of the scan
- `timestamp` (optional): Scan timestamp in ISO format (defaults to current time)
- `data` (optional): Additional metadata or information

## REST API Documentation

### Base URL
```
http://localhost:5000/api
```

### Endpoints

#### 1. Upload File

Upload a CSV, JSON, or TXT file containing RFID data.

**Endpoint:** `POST /api/upload`

**Content-Type:** `multipart/form-data`

**Parameters:**
- `file`: The file to upload (CSV, JSON, or TXT)

**Example (cURL):**
```bash
curl -X POST http://localhost:5000/api/upload \
  -F "file=@rfid_data.csv"
```

**Response:**
```json
{
  "success": true,
  "message": "Successfully uploaded 100 records",
  "records_added": 100,
  "filename": "rfid_data.csv"
}
```

#### 2. Add Single Scan

Add a single RFID scan record via API.

**Endpoint:** `POST /api/scan`

**Content-Type:** `application/json`

**Request Body:**
```json
{
  "tag_id": "RFID123456",
  "reader_id": "READER001",
  "location": "Warehouse A",
  "timestamp": "2025-11-17T10:30:00",
  "data": "Additional info"
}
```

**Example (cURL):**
```bash
curl -X POST http://localhost:5000/api/scan \
  -H "Content-Type: application/json" \
  -d '{
    "tag_id": "RFID123456",
    "reader_id": "READER001",
    "location": "Warehouse A",
    "timestamp": "2025-11-17T10:30:00",
    "data": "Item scanned"
  }'
```

**Response:**
```json
{
  "success": true,
  "message": "Scan added successfully",
  "scan_id": 42
}
```

#### 3. Get Scans

Retrieve RFID scans with optional filtering and pagination.

**Endpoint:** `GET /api/scans`

**Query Parameters:**
- `tag_id` (optional): Filter by specific tag ID
- `reader_id` (optional): Filter by reader ID
- `location` (optional): Filter by location (partial match)
- `start_date` (optional): Filter by start date (ISO format)
- `end_date` (optional): Filter by end date (ISO format)
- `limit` (optional): Number of records to return (default: 100)
- `offset` (optional): Offset for pagination (default: 0)

**Example (cURL):**
```bash
# Get all scans (paginated)
curl http://localhost:5000/api/scans?limit=50&offset=0

# Filter by tag ID
curl http://localhost:5000/api/scans?tag_id=RFID001

# Filter by date range
curl http://localhost:5000/api/scans?start_date=2025-11-01T00:00:00&end_date=2025-11-30T23:59:59

# Filter by location
curl http://localhost:5000/api/scans?location=Warehouse
```

**Response:**
```json
{
  "success": true,
  "scans": [
    {
      "id": 1,
      "tag_id": "RFID001",
      "reader_id": "READER01",
      "location": "Warehouse A",
      "timestamp": "2025-11-17T10:30:00",
      "data": "Item scanned",
      "upload_source": "api",
      "created_at": "2025-11-17T10:30:01"
    }
  ],
  "total": 100,
  "limit": 50,
  "offset": 0
}
```

#### 4. Get Statistics

Get comprehensive statistics about your RFID data.

**Endpoint:** `GET /api/stats`

**Example (cURL):**
```bash
curl http://localhost:5000/api/stats
```

**Response:**
```json
{
  "success": true,
  "stats": {
    "total_scans": 1543,
    "unique_tags": 245,
    "unique_readers": 12,
    "unique_locations": 8,
    "recent_scans_24h": 156,
    "top_tags": [
      {
        "tag_id": "RFID001",
        "count": 87
      },
      {
        "tag_id": "RFID002",
        "count": 65
      }
    ]
  }
}
```

#### 5. Health Check

Check if the server is running.

**Endpoint:** `GET /api/health`

**Example (cURL):**
```bash
curl http://localhost:5000/api/health
```

**Response:**
```json
{
  "status": "healthy",
  "timestamp": "2025-11-17T10:30:00.123456"
}
```

## Python API Client Example

```python
import requests
import json

# Base URL
BASE_URL = "http://localhost:5000/api"

# Upload a file
with open('rfid_data.csv', 'rb') as f:
    files = {'file': f}
    response = requests.post(f"{BASE_URL}/upload", files=files)
    print(response.json())

# Add a single scan
scan_data = {
    "tag_id": "RFID12345",
    "reader_id": "READER01",
    "location": "Warehouse A",
    "data": "Item scanned"
}
response = requests.post(f"{BASE_URL}/scan", json=scan_data)
print(response.json())

# Get scans with filters
params = {
    "location": "Warehouse A",
    "limit": 10
}
response = requests.get(f"{BASE_URL}/scans", params=params)
scans = response.json()
print(f"Found {scans['total']} scans")

# Get statistics
response = requests.get(f"{BASE_URL}/stats")
stats = response.json()
print(f"Total scans: {stats['stats']['total_scans']}")
```

## IoT Device Integration Example

```python
import requests
import time
from datetime import datetime

# RFID reader configuration
READER_ID = "READER001"
LOCATION = "Warehouse A"
SERVER_URL = "http://your-server:5000/api/scan"

def send_rfid_scan(tag_id):
    """Send RFID scan to server"""
    data = {
        "tag_id": tag_id,
        "reader_id": READER_ID,
        "location": LOCATION,
        "timestamp": datetime.now().isoformat()
    }

    try:
        response = requests.post(SERVER_URL, json=data, timeout=5)
        if response.status_code == 201:
            print(f"Successfully sent scan for tag: {tag_id}")
        else:
            print(f"Error sending scan: {response.text}")
    except Exception as e:
        print(f"Connection error: {e}")

# Simulate RFID scanning
while True:
    # Replace with actual RFID reader code
    tag_id = read_rfid_tag()  # Your RFID reader function
    if tag_id:
        send_rfid_scan(tag_id)
    time.sleep(1)
```

## Database Schema

The application uses SQLite with the following schema:

```sql
CREATE TABLE rfid_scans (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    tag_id TEXT NOT NULL,
    reader_id TEXT,
    location TEXT,
    timestamp DATETIME NOT NULL,
    data TEXT,
    upload_source TEXT,
    created_at DATETIME DEFAULT CURRENT_TIMESTAMP
);

CREATE INDEX idx_tag_id ON rfid_scans(tag_id);
CREATE INDEX idx_timestamp ON rfid_scans(timestamp);
```

## Configuration

Edit `app.py` to configure:

```python
app.config['MAX_CONTENT_LENGTH'] = 16 * 1024 * 1024  # Max file size (16MB)
app.config['UPLOAD_FOLDER'] = 'uploads'              # Upload directory
app.config['DATABASE'] = 'rfid_data.db'              # Database file
```

## Security Considerations

### For Production Deployment:

1. **Enable HTTPS**: Use SSL/TLS certificates
2. **Add Authentication**: Implement API keys or OAuth
3. **Rate Limiting**: Add rate limiting to prevent abuse
4. **Input Validation**: Additional validation is recommended
5. **CORS**: Configure CORS properly for your domain
6. **Firewall**: Restrict access to trusted IPs if possible

### Example: Adding API Key Authentication

```python
from functools import wraps
from flask import request, jsonify

API_KEY = "your-secret-api-key"

def require_api_key(f):
    @wraps(f)
    def decorated_function(*args, **kwargs):
        key = request.headers.get('X-API-Key')
        if key != API_KEY:
            return jsonify({'error': 'Invalid API key'}), 401
        return f(*args, **kwargs)
    return decorated_function

@app.route('/api/scan', methods=['POST'])
@require_api_key
def add_scan():
    # Your code here
    pass
```

## Troubleshooting

### Common Issues

1. **Port already in use**:
   ```bash
   # Change the port in app.py or use:
   python app.py --port 5001
   ```

2. **Database locked**:
   - Close any other connections to the database
   - Check file permissions

3. **File upload fails**:
   - Check file size limits
   - Ensure uploads directory exists and is writable

## License

Apache License 2.0

## Contributing

Contributions are welcome! Please submit pull requests or open issues.

## Support

For issues and questions, please open a GitHub issue.
