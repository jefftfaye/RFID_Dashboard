"""
RFID Dashboard Web Server
A Flask-based web application for uploading and managing RFID data from anywhere.
"""

from flask import Flask, request, jsonify, render_template, send_from_directory
from werkzeug.utils import secure_filename
import sqlite3
import csv
import json
import os
from datetime import datetime
from io import StringIO
import logging

app = Flask(__name__)
app.config['MAX_CONTENT_LENGTH'] = 16 * 1024 * 1024  # 16MB max file size
app.config['UPLOAD_FOLDER'] = 'uploads'
app.config['DATABASE'] = 'rfid_data.db'

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

# Ensure upload directory exists
os.makedirs(app.config['UPLOAD_FOLDER'], exist_ok=True)

# Allowed file extensions
ALLOWED_EXTENSIONS = {'csv', 'json', 'txt'}

def allowed_file(filename):
    """Check if file extension is allowed"""
    return '.' in filename and filename.rsplit('.', 1)[1].lower() in ALLOWED_EXTENSIONS

def get_db():
    """Get database connection"""
    conn = sqlite3.connect(app.config['DATABASE'])
    conn.row_factory = sqlite3.Row
    return conn

def init_db():
    """Initialize the database"""
    conn = get_db()
    cursor = conn.cursor()

    cursor.execute('''
        CREATE TABLE IF NOT EXISTS rfid_scans (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            tag_id TEXT NOT NULL,
            reader_id TEXT,
            location TEXT,
            timestamp DATETIME NOT NULL,
            data TEXT,
            upload_source TEXT,
            created_at DATETIME DEFAULT CURRENT_TIMESTAMP
        )
    ''')

    cursor.execute('''
        CREATE INDEX IF NOT EXISTS idx_tag_id ON rfid_scans(tag_id)
    ''')

    cursor.execute('''
        CREATE INDEX IF NOT EXISTS idx_timestamp ON rfid_scans(timestamp)
    ''')

    conn.commit()
    conn.close()
    logger.info("Database initialized successfully")

# Initialize database on startup
init_db()

@app.route('/')
def index():
    """Main page with upload interface"""
    return render_template('index.html')

@app.route('/dashboard')
def dashboard():
    """Dashboard page for viewing RFID data"""
    return render_template('dashboard.html')

@app.route('/api/upload', methods=['POST'])
def upload_file():
    """
    Upload RFID data via file (CSV or JSON)

    Expected CSV format:
    tag_id,reader_id,location,timestamp,data

    Expected JSON format:
    [{"tag_id": "...", "reader_id": "...", "location": "...", "timestamp": "...", "data": "..."}]
    """
    if 'file' not in request.files:
        return jsonify({'error': 'No file provided'}), 400

    file = request.files['file']

    if file.filename == '':
        return jsonify({'error': 'No file selected'}), 400

    if not allowed_file(file.filename):
        return jsonify({'error': 'File type not allowed. Use CSV, JSON, or TXT'}), 400

    try:
        filename = secure_filename(file.filename)
        file_ext = filename.rsplit('.', 1)[1].lower()

        # Save the uploaded file
        filepath = os.path.join(app.config['UPLOAD_FOLDER'],
                                f"{datetime.now().strftime('%Y%m%d_%H%M%S')}_{filename}")
        file.save(filepath)

        # Process the file based on type
        records_added = 0

        if file_ext == 'csv':
            records_added = process_csv_file(filepath)
        elif file_ext == 'json':
            records_added = process_json_file(filepath)
        elif file_ext == 'txt':
            records_added = process_txt_file(filepath)

        logger.info(f"File uploaded: {filename}, records added: {records_added}")

        return jsonify({
            'success': True,
            'message': f'Successfully uploaded {records_added} records',
            'records_added': records_added,
            'filename': filename
        }), 200

    except Exception as e:
        logger.error(f"Error uploading file: {str(e)}")
        return jsonify({'error': f'Error processing file: {str(e)}'}), 500

def process_csv_file(filepath):
    """Process CSV file and insert into database"""
    conn = get_db()
    cursor = conn.cursor()
    records_added = 0

    with open(filepath, 'r', encoding='utf-8') as f:
        csv_reader = csv.DictReader(f)

        for row in csv_reader:
            tag_id = row.get('tag_id', '').strip()
            reader_id = row.get('reader_id', '').strip()
            location = row.get('location', '').strip()
            timestamp = row.get('timestamp', datetime.now().isoformat())
            data = row.get('data', '')

            if tag_id:  # Only insert if tag_id is present
                cursor.execute('''
                    INSERT INTO rfid_scans (tag_id, reader_id, location, timestamp, data, upload_source)
                    VALUES (?, ?, ?, ?, ?, ?)
                ''', (tag_id, reader_id, location, timestamp, data, 'file_upload'))
                records_added += 1

    conn.commit()
    conn.close()
    return records_added

def process_json_file(filepath):
    """Process JSON file and insert into database"""
    conn = get_db()
    cursor = conn.cursor()
    records_added = 0

    with open(filepath, 'r', encoding='utf-8') as f:
        data = json.load(f)

        # Handle both single object and array of objects
        if isinstance(data, dict):
            data = [data]

        for record in data:
            tag_id = record.get('tag_id', '').strip()
            reader_id = record.get('reader_id', '')
            location = record.get('location', '')
            timestamp = record.get('timestamp', datetime.now().isoformat())
            extra_data = record.get('data', '')

            if tag_id:
                cursor.execute('''
                    INSERT INTO rfid_scans (tag_id, reader_id, location, timestamp, data, upload_source)
                    VALUES (?, ?, ?, ?, ?, ?)
                ''', (tag_id, reader_id, location, timestamp, extra_data, 'file_upload'))
                records_added += 1

    conn.commit()
    conn.close()
    return records_added

def process_txt_file(filepath):
    """Process TXT file (assumes CSV format) and insert into database"""
    return process_csv_file(filepath)

@app.route('/api/scan', methods=['POST'])
def add_scan():
    """
    Add a single RFID scan via API

    POST /api/scan
    Content-Type: application/json

    Body:
    {
        "tag_id": "RFID123456",
        "reader_id": "READER001",
        "location": "Warehouse A",
        "timestamp": "2025-11-17T10:30:00",
        "data": "Additional data"
    }
    """
    try:
        data = request.get_json()

        if not data or 'tag_id' not in data:
            return jsonify({'error': 'tag_id is required'}), 400

        tag_id = data['tag_id']
        reader_id = data.get('reader_id', '')
        location = data.get('location', '')
        timestamp = data.get('timestamp', datetime.now().isoformat())
        extra_data = data.get('data', '')

        conn = get_db()
        cursor = conn.cursor()

        cursor.execute('''
            INSERT INTO rfid_scans (tag_id, reader_id, location, timestamp, data, upload_source)
            VALUES (?, ?, ?, ?, ?, ?)
        ''', (tag_id, reader_id, location, timestamp, extra_data, 'api'))

        scan_id = cursor.lastrowid
        conn.commit()
        conn.close()

        logger.info(f"Scan added via API: tag_id={tag_id}, scan_id={scan_id}")

        return jsonify({
            'success': True,
            'message': 'Scan added successfully',
            'scan_id': scan_id
        }), 201

    except Exception as e:
        logger.error(f"Error adding scan: {str(e)}")
        return jsonify({'error': f'Error adding scan: {str(e)}'}), 500

@app.route('/api/scans', methods=['GET'])
def get_scans():
    """
    Get RFID scans with optional filtering

    Query parameters:
    - tag_id: Filter by tag ID
    - reader_id: Filter by reader ID
    - location: Filter by location
    - start_date: Filter by start date (ISO format)
    - end_date: Filter by end date (ISO format)
    - limit: Number of records to return (default: 100)
    - offset: Offset for pagination (default: 0)
    """
    try:
        # Get query parameters
        tag_id = request.args.get('tag_id')
        reader_id = request.args.get('reader_id')
        location = request.args.get('location')
        start_date = request.args.get('start_date')
        end_date = request.args.get('end_date')
        limit = int(request.args.get('limit', 100))
        offset = int(request.args.get('offset', 0))

        # Build query
        query = 'SELECT * FROM rfid_scans WHERE 1=1'
        params = []

        if tag_id:
            query += ' AND tag_id = ?'
            params.append(tag_id)

        if reader_id:
            query += ' AND reader_id = ?'
            params.append(reader_id)

        if location:
            query += ' AND location LIKE ?'
            params.append(f'%{location}%')

        if start_date:
            query += ' AND timestamp >= ?'
            params.append(start_date)

        if end_date:
            query += ' AND timestamp <= ?'
            params.append(end_date)

        query += ' ORDER BY timestamp DESC LIMIT ? OFFSET ?'
        params.extend([limit, offset])

        conn = get_db()
        cursor = conn.cursor()
        cursor.execute(query, params)

        scans = [dict(row) for row in cursor.fetchall()]

        # Get total count
        count_query = query.split('ORDER BY')[0].replace('SELECT *', 'SELECT COUNT(*)')
        cursor.execute(count_query, params[:-2])  # Exclude LIMIT and OFFSET params
        total_count = cursor.fetchone()[0]

        conn.close()

        return jsonify({
            'success': True,
            'scans': scans,
            'total': total_count,
            'limit': limit,
            'offset': offset
        }), 200

    except Exception as e:
        logger.error(f"Error retrieving scans: {str(e)}")
        return jsonify({'error': f'Error retrieving scans: {str(e)}'}), 500

@app.route('/api/stats', methods=['GET'])
def get_stats():
    """Get statistics about RFID scans"""
    try:
        conn = get_db()
        cursor = conn.cursor()

        # Total scans
        cursor.execute('SELECT COUNT(*) FROM rfid_scans')
        total_scans = cursor.fetchone()[0]

        # Unique tags
        cursor.execute('SELECT COUNT(DISTINCT tag_id) FROM rfid_scans')
        unique_tags = cursor.fetchone()[0]

        # Unique readers
        cursor.execute('SELECT COUNT(DISTINCT reader_id) FROM rfid_scans WHERE reader_id != ""')
        unique_readers = cursor.fetchone()[0]

        # Unique locations
        cursor.execute('SELECT COUNT(DISTINCT location) FROM rfid_scans WHERE location != ""')
        unique_locations = cursor.fetchone()[0]

        # Recent scans (last 24 hours)
        cursor.execute('''
            SELECT COUNT(*) FROM rfid_scans
            WHERE timestamp >= datetime('now', '-1 day')
        ''')
        recent_scans = cursor.fetchone()[0]

        # Top tags
        cursor.execute('''
            SELECT tag_id, COUNT(*) as count
            FROM rfid_scans
            GROUP BY tag_id
            ORDER BY count DESC
            LIMIT 10
        ''')
        top_tags = [{'tag_id': row[0], 'count': row[1]} for row in cursor.fetchall()]

        conn.close()

        return jsonify({
            'success': True,
            'stats': {
                'total_scans': total_scans,
                'unique_tags': unique_tags,
                'unique_readers': unique_readers,
                'unique_locations': unique_locations,
                'recent_scans_24h': recent_scans,
                'top_tags': top_tags
            }
        }), 200

    except Exception as e:
        logger.error(f"Error retrieving stats: {str(e)}")
        return jsonify({'error': f'Error retrieving stats: {str(e)}'}), 500

@app.route('/api/health', methods=['GET'])
def health_check():
    """Health check endpoint"""
    return jsonify({
        'status': 'healthy',
        'timestamp': datetime.now().isoformat()
    }), 200

if __name__ == '__main__':
    # Run the Flask development server
    # For production, use a WSGI server like gunicorn
    app.run(host='0.0.0.0', port=5000, debug=True)
