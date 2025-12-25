#!/usr/bin/env python3
"""
Standalone Flask Web App for Real Estate Scraper
NO DATABASE REQUIRED - Uses only JSON files
"""

from flask import Flask, jsonify, request, render_template_string
from flask_cors import CORS
import asyncio
import threading
import time
import json
from datetime import datetime
from pathlib import Path
from reliable_scraper_service import ReliableScraperService

app = Flask(__name__)
CORS(app)  # Enable CORS for web app integration

# Initialize scraper service (NO DATABASE - JSON only)
scraper_service = ReliableScraperService()
scraping_thread = None
monitoring_thread = None

# Simple HTML Dashboard Template
DASHBOARD_TEMPLATE = """
<!DOCTYPE html>
<html lang="en">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>Real Estate Scraper Dashboard</title>
    <style>
        * {
            margin: 0;
            padding: 0;
            box-sizing: border-box;
        }
        
        body {
            font-family: 'Segoe UI', Tahoma, Geneva, Verdana, sans-serif;
            background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
            min-height: 100vh;
            padding: 20px;
        }
        
        .container {
            max-width: 1400px;
            margin: 0 auto;
            background: white;
            border-radius: 20px;
            box-shadow: 0 20px 40px rgba(0,0,0,0.1);
            overflow: hidden;
        }
        
        .header {
            background: linear-gradient(135deg, #ff6b35 0%, #f7931e 100%);
            color: white;
            padding: 30px;
            text-align: center;
        }
        
        .header h1 {
            font-size: 2.5em;
            margin-bottom: 10px;
        }
        
        .header p {
            font-size: 1.2em;
            opacity: 0.9;
        }
        
        .controls {
            padding: 30px;
            background: #f8f9fa;
            border-bottom: 1px solid #e9ecef;
        }
        
        .control-group {
            display: flex;
            gap: 20px;
            align-items: center;
            flex-wrap: wrap;
        }
        
        .btn {
            padding: 12px 24px;
            border: none;
            border-radius: 8px;
            font-size: 16px;
            font-weight: 600;
            cursor: pointer;
            transition: all 0.3s ease;
            text-decoration: none;
            display: inline-block;
        }
        
        .btn-primary {
            background: #ff6b35;
            color: white;
        }
        
        .btn-primary:hover {
            background: #e55a2b;
            transform: translateY(-2px);
        }
        
        .btn-secondary {
            background: #6c757d;
            color: white;
        }
        
        .btn-secondary:hover {
            background: #5a6268;
        }
        
        .btn-success {
            background: #28a745;
            color: white;
        }
        
        .btn-danger {
            background: #dc3545;
            color: white;
        }
        
        .status {
            padding: 20px 30px;
            background: #e3f2fd;
            border-left: 4px solid #2196f3;
            margin: 20px 30px;
            border-radius: 0 8px 8px 0;
        }
        
        .status h3 {
            color: #1976d2;
            margin-bottom: 10px;
        }
        
        .status-grid {
            display: grid;
            grid-template-columns: repeat(auto-fit, minmax(200px, 1fr));
            gap: 15px;
            margin-top: 15px;
        }
        
        .stat-card {
            background: white;
            padding: 20px;
            border-radius: 8px;
            box-shadow: 0 2px 4px rgba(0,0,0,0.1);
            text-align: center;
        }
        
        .stat-number {
            font-size: 2em;
            font-weight: bold;
            color: #ff6b35;
        }
        
        .stat-label {
            color: #666;
            margin-top: 5px;
        }
        
        .properties-section {
            padding: 30px;
        }
        
        .properties-grid {
            display: grid;
            grid-template-columns: repeat(auto-fill, minmax(350px, 1fr));
            gap: 25px;
            margin-top: 20px;
        }
        
        .property-card {
            background: white;
            border-radius: 12px;
            overflow: hidden;
            box-shadow: 0 4px 12px rgba(0,0,0,0.1);
            transition: transform 0.3s ease, box-shadow 0.3s ease;
        }
        
        .property-card:hover {
            transform: translateY(-5px);
            box-shadow: 0 8px 25px rgba(0,0,0,0.15);
        }
        
        .loading {
            text-align: center;
            padding: 40px;
            color: #666;
        }
        
        .spinner {
            border: 4px solid #f3f3f3;
            border-top: 4px solid #ff6b35;
            border-radius: 50%;
            width: 40px;
            height: 40px;
            animation: spin 1s linear infinite;
            margin: 0 auto 20px;
        }
        
        @keyframes spin {
            0% { transform: rotate(0deg); }
            100% { transform: rotate(360deg); }
        }
        
        .notification {
            position: fixed;
            top: 20px;
            right: 20px;
            background: #28a745;
            color: white;
            padding: 15px 20px;
            border-radius: 8px;
            box-shadow: 0 4px 12px rgba(0,0,0,0.15);
            transform: translateX(400px);
            transition: transform 0.3s ease;
            z-index: 1000;
        }
        
        .notification.show {
            transform: translateX(0);
        }
        
        .notification.error {
            background: #dc3545;
        }
        
        .notification.warning {
            background: #ffc107;
            color: #333;
        }
        
        .info-box {
            background: #d1ecf1;
            border: 1px solid #bee5eb;
            border-radius: 8px;
            padding: 15px;
            margin: 20px 30px;
            color: #0c5460;
        }
        
        .info-box h4 {
            margin-bottom: 10px;
            color: #0c5460;
        }
        
        @media (max-width: 768px) {
            .control-group {
                flex-direction: column;
                align-items: stretch;
            }
            
            .btn {
                width: 100%;
                margin-bottom: 10px;
            }
            
            .properties-grid {
                grid-template-columns: 1fr;
            }
        }
    </style>
</head>
<body>
    <div class="container">
        <div class="header">
            <h1>🏠 Real Estate Scraper Dashboard</h1>
            <p>Standalone Flask App - No Database Required!</p>
        </div>
        
        <div class="info-box">
            <h4>📁 Data Storage</h4>
            <p>This app uses only JSON files for data storage - no database required!</p>
            <ul style="margin-top: 10px; padding-left: 20px;">
                <li><strong>property_data.json</strong> - All scraped properties</li>
                <li><strong>scraper_state.json</strong> - Scraping progress state</li>
            </ul>
        </div>
        
        <div class="controls">
            <div class="control-group">
                <button class="btn btn-primary" onclick="startScraping()">🚀 Start Scraping</button>
                <button class="btn btn-secondary" onclick="stopScraping()">⏹️ Stop Scraping</button>
                <button class="btn btn-success" onclick="loadProperties()">🔄 Refresh Properties</button>
                <button class="btn btn-secondary" onclick="startMonitoring()">👁️ Start Monitoring</button>
                <button class="btn btn-danger" onclick="stopMonitoring()">⏹️ Stop Monitoring</button>
            </div>
        </div>
        
        <div class="status" id="status">
            <h3>📊 Scraping Status</h3>
            <div class="status-grid" id="statusGrid">
                <div class="stat-card">
                    <div class="stat-number" id="totalProperties">-</div>
                    <div class="stat-label">Total Properties</div>
                </div>
                <div class="stat-card">
                    <div class="stat-number" id="isRunning">-</div>
                    <div class="stat-label">Status</div>
                </div>
                <div class="stat-card">
                    <div class="stat-number" id="lastUpdate">-</div>
                    <div class="stat-label">Last Update</div>
                </div>
                <div class="stat-card">
                    <div class="stat-number" id="newProperties">-</div>
                    <div class="stat-label">New Today</div>
                </div>
            </div>
        </div>
        
        <div class="properties-section">
            <h2>🏘️ Properties</h2>
            <div id="propertiesContainer">
                <div class="loading">
                    <div class="spinner"></div>
                    <p>Loading properties...</p>
                </div>
            </div>
        </div>
    </div>
    
    <div class="notification" id="notification"></div>
    
    <script>
        let isConnected = false;
        let eventSource = null;
        
        // Initialize
        document.addEventListener('DOMContentLoaded', function() {
            loadStatus();
            loadProperties();
        });
        
        // API Functions
        async function startScraping() {
            try {
                const response = await fetch('/api/scrape/start', { 
                    method: 'POST',
                    headers: { 'Content-Type': 'application/json' },
                    body: JSON.stringify({ max_pages: 10 })
                });
                const result = await response.json();
                
                if (result.success) {
                    showNotification('Scraping started successfully!', 'success');
                    loadStatus();
                } else {
                    showNotification('Failed to start scraping: ' + result.error, 'error');
                }
            } catch (error) {
                showNotification('Error starting scraping: ' + error.message, 'error');
            }
        }
        
        async function stopScraping() {
            try {
                const response = await fetch('/api/scrape/stop', { method: 'POST' });
                const result = await response.json();
                
                if (result.success) {
                    showNotification('Scraping stopped', 'warning');
                    loadStatus();
                } else {
                    showNotification('Failed to stop scraping: ' + result.error, 'error');
                }
            } catch (error) {
                showNotification('Error stopping scraping: ' + error.message, 'error');
            }
        }
        
        async function loadProperties() {
            try {
                const response = await fetch('/api/properties');
                const properties = await response.json();
                
                displayProperties(properties);
                showNotification(`Loaded ${properties.length} properties`, 'success');
            } catch (error) {
                showNotification('Error loading properties: ' + error.message, 'error');
            }
        }
        
        async function loadStatus() {
            try {
                const response = await fetch('/api/status');
                const status = await response.json();
                
                document.getElementById('totalProperties').textContent = status.total_properties;
                document.getElementById('isRunning').textContent = status.is_running ? 'Running' : 'Stopped';
                document.getElementById('lastUpdate').textContent = status.last_scrape_time ? 
                    new Date(status.last_scrape_time).toLocaleTimeString() : 'Never';
                document.getElementById('newProperties').textContent = status.new_properties_today || 0;
                
            } catch (error) {
                console.error('Error loading status:', error);
            }
        }
        
        async function startMonitoring() {
            try {
                const response = await fetch('/api/monitoring/start', { 
                    method: 'POST',
                    headers: { 'Content-Type': 'application/json' },
                    body: JSON.stringify({ interval_minutes: 30 })
                });
                const result = await response.json();
                
                if (result.success) {
                    showNotification('Monitoring started', 'success');
                    connectToUpdates();
                } else {
                    showNotification('Failed to start monitoring: ' + result.error, 'error');
                }
            } catch (error) {
                showNotification('Error starting monitoring: ' + error.message, 'error');
            }
        }
        
        async function stopMonitoring() {
            try {
                const response = await fetch('/api/monitoring/stop', { method: 'POST' });
                const result = await response.json();
                
                if (result.success) {
                    showNotification('Monitoring stopped', 'warning');
                    disconnectFromUpdates();
                } else {
                    showNotification('Failed to stop monitoring: ' + result.error, 'error');
                }
            } catch (error) {
                showNotification('Error stopping monitoring: ' + error.message, 'error');
            }
        }
        
        function connectToUpdates() {
            if (eventSource) {
                eventSource.close();
            }
            
            eventSource = new EventSource('/api/updates');
            eventSource.onmessage = function(event) {
                const data = JSON.parse(event.data);
                handleUpdate(data);
            };
            
            eventSource.onerror = function(event) {
                console.error('EventSource failed:', event);
                setTimeout(connectToUpdates, 5000); // Reconnect after 5 seconds
            };
            
            isConnected = true;
        }
        
        function disconnectFromUpdates() {
            if (eventSource) {
                eventSource.close();
                eventSource = null;
            }
            isConnected = false;
        }
        
        function handleUpdate(data) {
            if (data.type === 'property_change') {
                showNotification(`Property ${data.change_type}: ${data.reference}`, 'success');
                loadProperties(); // Refresh properties
                loadStatus(); // Refresh status
            }
        }
        
        function displayProperties(properties) {
            const container = document.getElementById('propertiesContainer');
            
            if (properties.length === 0) {
                container.innerHTML = '<div class="loading"><p>No properties found</p></div>';
                return;
            }
            
            container.innerHTML = properties.map(property => `
                <div class="property-card">
                    ${property.html_card || '<div style="padding: 20px; text-align: center; color: #666;">No HTML card available</div>'}
                </div>
            `).join('');
        }
        
        function showNotification(message, type = 'success') {
            const notification = document.getElementById('notification');
            notification.textContent = message;
            notification.className = `notification ${type} show`;
            
            setTimeout(() => {
                notification.classList.remove('show');
            }, 3000);
        }
        
        // Auto-refresh status every 30 seconds
        setInterval(loadStatus, 30000);
    </script>
</body>
</html>
"""

# WebSocket-like updates (using Server-Sent Events)
connected_clients = []

class WebAppIntegration:
    """Integration layer for web app - NO DATABASE"""
    
    def __init__(self):
        self.scraper = scraper_service
        self.setup_change_callbacks()
    
    def setup_change_callbacks(self):
        """Setup callbacks for real-time updates"""
        self.scraper.add_change_callback(self.on_property_change)
    
    def on_property_change(self, change):
        """Handle property changes and notify web app"""
        print(f"Property change detected: {change.type} - {change.reference}")
        
        # Broadcast to connected clients
        self.broadcast_update({
            'type': 'property_change',
            'change_type': change.type,
            'reference': change.reference,
            'timestamp': datetime.now().isoformat(),
            'property_data': change.property_data,
            'old_data': change.old_data
        })
    
    def broadcast_update(self, data):
        """Broadcast updates to all connected clients"""
        for client in connected_clients:
            try:
                client['queue'].put(data)
            except Exception as e:
                print(f"Error broadcasting to client: {e}")
                connected_clients.remove(client)

# Initialize integration
web_app = WebAppIntegration()

def calculate_new_properties_today():
    """Calculate new properties added today"""
    try:
        from datetime import datetime, date
        today = date.today().isoformat()
        
        with open('property_data.json', 'r', encoding='utf-8') as f:
            properties = json.load(f)
        
        new_today = 0
        for prop in properties:
            scraped_at = prop.get('scraped_at', '')
            if scraped_at and scraped_at.startswith(today):
                new_today += 1
        
        return new_today
    except Exception:
        return 0

@app.route('/')
def index():
    """Serve the web app dashboard"""
    return render_template_string(DASHBOARD_TEMPLATE)

# API Endpoints - ALL STANDALONE, NO DATABASE

@app.route('/api/status')
def get_status():
    """Get current scraping status"""
    try:
        status = scraper_service.get_scraping_status()
        return jsonify({
            'success': True,
            'status': status,
            'new_properties_today': calculate_new_properties_today(),
            'data_source': 'JSON files only - No database'
        })
    except Exception as e:
        return jsonify({'success': False, 'error': str(e)}), 500

@app.route('/api/properties')
def get_properties():
    """Get all properties as HTML cards"""
    try:
        properties = scraper_service.get_all_properties_as_html()
        return jsonify(properties)
    except Exception as e:
        return jsonify({'success': False, 'error': str(e)}), 500

@app.route('/api/properties/<reference>')
def get_property(reference):
    """Get specific property by reference"""
    try:
        property_data = scraper_service.get_property_by_reference(reference)
        if property_data:
            return jsonify({'success': True, 'property': property_data})
        else:
            return jsonify({'success': False, 'error': 'Property not found'}), 404
    except Exception as e:
        return jsonify({'success': False, 'error': str(e)}), 500

@app.route('/api/scrape/start', methods=['POST'])
def start_scraping():
    """Start scraping process"""
    try:
        data = request.get_json() or {}
        max_pages = data.get('max_pages')
        
        # Run scraping in background thread
        def run_scraping():
            loop = asyncio.new_event_loop()
            asyncio.set_event_loop(loop)
            loop.run_until_complete(scraper_service.start_scraping(max_pages))
            loop.close()
        
        global scraping_thread
        if scraping_thread and scraping_thread.is_alive():
            return jsonify({'success': False, 'error': 'Scraping already running'}), 400
        
        scraping_thread = threading.Thread(target=run_scraping)
        scraping_thread.start()
        
        return jsonify({'success': True, 'message': 'Scraping started'})
    except Exception as e:
        return jsonify({'success': False, 'error': str(e)}), 500

@app.route('/api/scrape/stop', methods=['POST'])
def stop_scraping():
    """Stop scraping process"""
    try:
        global scraping_thread
        
        if scraping_thread and scraping_thread.is_alive():
            # Signal the scraper service to stop
            scraper_service.stop_scraping()
            
            # Wait for thread to finish (with timeout)
            scraping_thread.join(timeout=5)
            
            if scraping_thread.is_alive():
                return jsonify({'success': False, 'error': 'Scraping stop timeout'}), 500
            
            return jsonify({'success': True, 'message': 'Scraping stopped successfully'})
        else:
            return jsonify({'success': True, 'message': 'No scraping process running'})
            
    except Exception as e:
        return jsonify({'success': False, 'error': str(e)}), 500

@app.route('/api/monitoring/start', methods=['POST'])
def start_monitoring():
    """Start automatic monitoring"""
    try:
        data = request.get_json() or {}
        interval = data.get('interval_minutes', 30)
        
        def run_monitoring():
            loop = asyncio.new_event_loop()
            asyncio.set_event_loop(loop)
            loop.run_until_complete(scraper_service.start_monitoring(interval))
            loop.close()
        
        global monitoring_thread
        if monitoring_thread and monitoring_thread.is_alive():
            return jsonify({'success': False, 'error': 'Monitoring already running'}), 400
        
        monitoring_thread = threading.Thread(target=run_monitoring)
        monitoring_thread.start()
        
        return jsonify({'success': True, 'message': f'Monitoring started with {interval} minute intervals'})
    except Exception as e:
        return jsonify({'success': False, 'error': str(e)}), 500

@app.route('/api/monitoring/stop', methods=['POST'])
def stop_monitoring():
    """Stop automatic monitoring"""
    try:
        # Note: This would need to be implemented in the scraper service
        return jsonify({'success': True, 'message': 'Monitoring stop requested'})
    except Exception as e:
        return jsonify({'success': False, 'error': str(e)}), 500

@app.route('/api/updates')
def get_updates():
    """Server-Sent Events endpoint for real-time updates"""
    from flask import Response
    import queue
    
    def event_stream():
        client_queue = queue.Queue()
        client_id = f"client_{time.time()}"
        
        # Add client to connected clients
        connected_clients.append({
            'id': client_id,
            'queue': client_queue
        })
        
        try:
            while True:
                try:
                    # Wait for updates
                    data = client_queue.get(timeout=30)
                    yield f"data: {json.dumps(data)}\n\n"
                except queue.Empty:
                    # Send keepalive
                    yield f"data: {json.dumps({'type': 'keepalive', 'timestamp': datetime.now().isoformat()})}\n\n"
        except GeneratorExit:
            # Remove client when connection closes
            connected_clients[:] = [c for c in connected_clients if c['id'] != client_id]
    
    return Response(event_stream(), mimetype='text/event-stream')

@app.route('/api/files')
def get_files_info():
    """Get information about JSON files used"""
    try:
        files_info = {
            'property_data_json': {
                'exists': Path('property_data.json').exists(),
                'size': Path('property_data.json').stat().st_size if Path('property_data.json').exists() else 0,
                'modified': datetime.fromtimestamp(Path('property_data.json').stat().st_mtime).isoformat() if Path('property_data.json').exists() else None
            },
            'scraper_state_json': {
                'exists': Path('scraper_state.json').exists(),
                'size': Path('scraper_state.json').stat().st_size if Path('scraper_state.json').exists() else 0,
                'modified': datetime.fromtimestamp(Path('scraper_state.json').stat().st_mtime).isoformat() if Path('scraper_state.json').exists() else None
            }
        }
        
        # Also include the actual scraper state content
        if Path('scraper_state.json').exists():
            try:
                with open('scraper_state.json', 'r', encoding='utf-8') as f:
                    files_info['scraper_state'] = json.load(f)
            except Exception as e:
                files_info['scraper_state'] = {'error': f'Could not read state file: {str(e)}'}
        else:
            files_info['scraper_state'] = {'exists': False}
        
        return jsonify({'success': True, 'files': files_info})
    except Exception as e:
        return jsonify({'success': False, 'error': str(e)}), 500

if __name__ == '__main__':
    print("Starting Standalone Flask Real Estate Scraper")
    print("Web Dashboard: http://localhost:8000")
    print("API Endpoints:")
    print("   - GET  /api/status - Get scraping status")
    print("   - GET  /api/properties - Get all properties")
    print("   - POST /api/scrape/start - Start scraping")
    print("   - POST /api/scrape/stop - Stop scraping")
    print("   - POST /api/monitoring/start - Start monitoring")
    print("   - GET  /api/updates - Real-time updates (SSE)")
    print("   - GET  /api/files - JSON files information")
    print("")
    print("Data Storage: JSON files only - NO DATABASE REQUIRED!")
    print("   - property_data.json - All scraped properties")
    print("   - scraper_state.json - Scraping progress state")
    
    app.run(debug=True, host='0.0.0.0', port=8000)
