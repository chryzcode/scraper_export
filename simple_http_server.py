#!/usr/bin/env python3
"""
Simple HTTP Server for Real Estate Scraper
No Flask required - uses built-in Python HTTP server
"""

import http.server
import socketserver
import json
import threading
import asyncio
from urllib.parse import urlparse, parse_qs
from reliable_scraper_service import ReliableScraperService

class ScraperHTTPHandler(http.server.BaseHTTPRequestHandler):
    """HTTP handler for scraper API"""
    
    def __init__(self, *args, scraper_service=None, **kwargs):
        self.scraper_service = scraper_service
        super().__init__(*args, **kwargs)
    
    def do_GET(self):
        """Handle GET requests"""
        parsed_path = urlparse(self.path)
        path = parsed_path.path
        
        try:
            if path == '/':
                self.serve_dashboard()
            elif path == '/api/status':
                self.serve_status()
            elif path == '/api/properties':
                self.serve_properties()
            elif path.startswith('/api/properties/'):
                reference = path.split('/')[-1]
                self.serve_property(reference)
            else:
                self.send_error(404, "Not Found")
        except Exception as e:
            self.send_error(500, f"Internal Server Error: {str(e)}")
    
    def do_POST(self):
        """Handle POST requests"""
        parsed_path = urlparse(self.path)
        path = parsed_path.path
        
        try:
            if path == '/api/scrape/start':
                self.start_scraping()
            elif path == '/api/scrape/stop':
                self.stop_scraping()
            else:
                self.send_error(404, "Not Found")
        except Exception as e:
            self.send_error(500, f"Internal Server Error: {str(e)}")
    
    def serve_dashboard(self):
        """Serve the web dashboard"""
        html = self.get_dashboard_html()
        self.send_response(200)
        self.send_header('Content-type', 'text/html')
        self.end_headers()
        self.wfile.write(html.encode())
    
    def serve_status(self):
        """Serve scraping status"""
        status = self.scraper_service.get_scraping_status()
        self.send_json_response({'success': True, 'status': status})
    
    def serve_properties(self):
        """Serve all properties"""
        properties = self.scraper_service.get_all_properties_as_html()
        self.send_json_response(properties)
    
    def serve_property(self, reference):
        """Serve specific property"""
        property_data = self.scraper_service.get_property_by_reference(reference)
        if property_data:
            self.send_json_response({'success': True, 'property': property_data})
        else:
            self.send_error(404, "Property not found")
    
    def start_scraping(self):
        """Start scraping process"""
        def run_scraping():
            loop = asyncio.new_event_loop()
            asyncio.set_event_loop(loop)
            loop.run_until_complete(self.scraper_service.start_scraping())
            loop.close()
        
        thread = threading.Thread(target=run_scraping)
        thread.start()
        
        self.send_json_response({'success': True, 'message': 'Scraping started'})
    
    def stop_scraping(self):
        """Stop scraping process"""
        self.send_json_response({'success': True, 'message': 'Scraping stop requested'})
    
    def send_json_response(self, data):
        """Send JSON response"""
        self.send_response(200)
        self.send_header('Content-type', 'application/json')
        self.send_header('Access-Control-Allow-Origin', '*')
        self.end_headers()
        self.wfile.write(json.dumps(data).encode())
    
    def get_dashboard_html(self):
        """Get dashboard HTML"""
        return """
<!DOCTYPE html>
<html lang="en">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>Real Estate Scraper Dashboard</title>
    <style>
        body {
            font-family: Arial, sans-serif;
            margin: 0;
            padding: 20px;
            background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
            min-height: 100vh;
        }
        .container {
            max-width: 1200px;
            margin: 0 auto;
            background: white;
            border-radius: 20px;
            padding: 30px;
            box-shadow: 0 20px 40px rgba(0,0,0,0.1);
        }
        .header {
            text-align: center;
            margin-bottom: 30px;
            padding: 20px;
            background: linear-gradient(135deg, #ff6b35 0%, #f7931e 100%);
            color: white;
            border-radius: 15px;
        }
        .controls {
            display: flex;
            gap: 15px;
            margin-bottom: 30px;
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
        .status {
            background: #e3f2fd;
            padding: 20px;
            border-radius: 10px;
            margin-bottom: 30px;
            border-left: 4px solid #2196f3;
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
            text-align: center;
            box-shadow: 0 2px 4px rgba(0,0,0,0.1);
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
            transition: transform 0.3s ease;
        }
        .property-card:hover {
            transform: translateY(-5px);
        }
        .loading {
            text-align: center;
            padding: 40px;
            color: #666;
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
    </style>
</head>
<body>
    <div class="container">
        <div class="header">
            <h1>🏠 Real Estate Scraper Dashboard</h1>
            <p>Simple HTTP Server - No Flask Required!</p>
        </div>
        
        <div class="controls">
            <button class="btn btn-primary" onclick="startScraping()">🚀 Start Scraping</button>
            <button class="btn btn-secondary" onclick="stopScraping()">⏹️ Stop Scraping</button>
            <button class="btn btn-primary" onclick="loadProperties()">🔄 Refresh Properties</button>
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
            </div>
        </div>
        
        <div id="propertiesContainer">
            <div class="loading">
                <p>Click "Refresh Properties" to load properties...</p>
            </div>
        </div>
    </div>
    
    <div class="notification" id="notification"></div>
    
    <script>
        async function startScraping() {
            try {
                const response = await fetch('/api/scrape/start', { method: 'POST' });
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
                const result = await response.json();
                const status = result.status;
                
                document.getElementById('totalProperties').textContent = status.total_properties;
                document.getElementById('isRunning').textContent = status.is_running ? 'Running' : 'Stopped';
                document.getElementById('lastUpdate').textContent = status.last_scrape_time ? 
                    new Date(status.last_scrape_time).toLocaleTimeString() : 'Never';
                
            } catch (error) {
                console.error('Error loading status:', error);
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
        
        // Load status on page load
        loadStatus();
    </script>
</body>
</html>
        """

def create_handler(scraper_service):
    """Create handler with scraper service"""
    def handler(*args, **kwargs):
        return ScraperHTTPHandler(*args, scraper_service=scraper_service, **kwargs)
    return handler

def main():
    """Start the HTTP server"""
    print("🚀 Starting Simple HTTP Server for Real Estate Scraper")
    print("📱 Web Dashboard: http://localhost:8000")
    print("🔌 API Endpoints:")
    print("   - GET  /api/status - Get scraping status")
    print("   - GET  /api/properties - Get all properties")
    print("   - POST /api/scrape/start - Start scraping")
    print("   - POST /api/scrape/stop - Stop scraping")
    
    # Initialize scraper service
    scraper_service = ReliableScraperService()
    
    # Create handler with scraper service
    handler = create_handler(scraper_service)
    
    # Start server
    with socketserver.TCPServer(("", 8000), handler) as httpd:
        print("🌐 Server running on http://localhost:8000")
        httpd.serve_forever()

if __name__ == '__main__':
    main()
