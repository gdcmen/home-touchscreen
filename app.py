from flask import Flask, render_template, jsonify, request, send_from_directory
from flask_cors import CORS
import json
import os
from datetime import datetime, timedelta
import requests
from dotenv import load_dotenv

# Load environment variables
load_dotenv()

app = Flask(__name__)
CORS(app)

# Configuration
DATA_DIR = "data"
IMAGES_DIR = "images"
TASKS_FILE = os.path.join(DATA_DIR, "tasks.json")
EVENTS_FILE = os.path.join(DATA_DIR, "events.json")
STOCKS_FILE = os.path.join(DATA_DIR, "stocks.json")
CONFIG_FILE = os.path.join(DATA_DIR, "config.json")

# API Keys from environment
OPENWEATHER_API_KEY = os.getenv('OPENWEATHER_API_KEY', '')
ALPHA_VANTAGE_API_KEY = os.getenv('ALPHA_VANTAGE_API_KEY', '')
FMP_API_KEY = os.getenv('FMP_API_KEY', '')
LOCATION = os.getenv('LOCATION', 'Madrid,ES')

# Create directories if they don't exist
os.makedirs(DATA_DIR, exist_ok=True)
os.makedirs(IMAGES_DIR, exist_ok=True)

# Initialize data files
def init_data_files():
    if not os.path.exists(TASKS_FILE):
        with open(TASKS_FILE, 'w', encoding='utf-8') as f:
            json.dump([
                {"id": 1, "description": "groceries", "due": "FEB-8", "complete": True},
                {"id": 2, "description": "laundry", "due": "FEB-9", "complete": False}
            ], f)
    
    if not os.path.exists(EVENTS_FILE):
        with open(EVENTS_FILE, 'w', encoding='utf-8') as f:
            json.dump([
                {"id": 1, "date": "3-FEB", "description": "CUMPLE GUILLERMO"},
                {"id": 2, "date": "14-FEB", "description": "SAN VALENTÍN"}
            ], f)
    
    if not os.path.exists(STOCKS_FILE):
        with open(STOCKS_FILE, 'w', encoding='utf-8') as f:
            json.dump([
                {"symbol": "AAPL", "name": "Apple Inc.", "price": "0.00", "currency": "USD", "change": 0},
                {"symbol": "GOOGL", "name": "Alphabet Inc.", "price": "0.00", "currency": "USD", "change": 0}
            ], f)
    
    if not os.path.exists(CONFIG_FILE):
        with open(CONFIG_FILE, 'w', encoding='utf-8') as f:
            json.dump({
                "current_user": "GUILLERMO",
                "is_authenticated": False,
                "location": LOCATION
            }, f)

init_data_files()

# Routes
@app.route('/')
def index():
    return render_template('dashboard.html')

@app.route('/api/user', methods=['GET', 'POST'])
def user():
    if request.method == 'POST':
        data = request.json
        with open(CONFIG_FILE, 'r', encoding='utf-8') as f:
            config = json.load(f)
        
        config['current_user'] = data.get('name', 'Guest').upper()
        config['is_authenticated'] = data.get('is_authenticated', False)
        
        with open(CONFIG_FILE, 'w', encoding='utf-8') as f:
            json.dump(config, f)
        
        return jsonify(config)
    else:
        with open(CONFIG_FILE, 'r', encoding='utf-8') as f:
            return jsonify(json.load(f))

@app.route('/api/tasks', methods=['GET', 'POST'])
def tasks():
    if request.method == 'POST':
        data = request.json
        with open(TASKS_FILE, 'r', encoding='utf-8') as f:
            tasks = json.load(f)
        
        if 'id' in data:
            # Update existing task
            for task in tasks:
                if task['id'] == data['id']:
                    task.update(data)
                    break
        else:
            # Add new task
            data['id'] = max([t.get('id', 0) for t in tasks] + [0]) + 1
            tasks.append(data)
        
        with open(TASKS_FILE, 'w', encoding='utf-8') as f:
            json.dump(tasks, f)
        
        return jsonify(tasks)
    else:
        with open(TASKS_FILE, 'r', encoding='utf-8') as f:
            return jsonify(json.load(f))

@app.route('/api/tasks/<int:task_id>', methods=['DELETE'])
def delete_task(task_id):
    with open(TASKS_FILE, 'r', encoding='utf-8') as f:
        tasks = json.load(f)
    
    tasks = [t for t in tasks if t['id'] != task_id]
    
    with open(TASKS_FILE, 'w', encoding='utf-8') as f:
        json.dump(tasks, f)
    
    return jsonify(tasks)

@app.route('/api/events', methods=['GET', 'POST'])
def events():
    if request.method == 'POST':
        data = request.json
        with open(EVENTS_FILE, 'r', encoding='utf-8') as f:
            events = json.load(f)
        
        if 'id' in data:
            # Update existing event
            for event in events:
                if event['id'] == data['id']:
                    event.update(data)
                    break
        else:
            # Add new event
            data['id'] = max([e.get('id', 0) for e in events] + [0]) + 1
            events.append(data)
        
        with open(EVENTS_FILE, 'w', encoding='utf-8') as f:
            json.dump(events, f)
        
        return jsonify(events)
    else:
        with open(EVENTS_FILE, 'r', encoding='utf-8') as f:
            return jsonify(json.load(f))

@app.route('/api/events/<int:event_id>', methods=['DELETE'])
def delete_event(event_id):
    with open(EVENTS_FILE, 'r', encoding='utf-8') as f:
        events = json.load(f)
    
    events = [e for e in events if e['id'] != event_id]
    
    with open(EVENTS_FILE, 'w', encoding='utf-8') as f:
        json.dump(events, f)
    
    return jsonify(events)

@app.route('/api/stocks', methods=['GET'])
def get_stocks():
    with open(STOCKS_FILE, 'r', encoding='utf-8') as f:
        stocks = json.load(f)
    
    # Update stock prices from API
    for stock in stocks:
        try:
            stock_data = fetch_stock_price(stock['symbol'])
            if stock_data:
                stock.update(stock_data)
        except Exception as e:
            print(f"Error fetching {stock['symbol']}: {e}")
    
    # Save updated prices
    with open(STOCKS_FILE, 'w', encoding='utf-8') as f:
        json.dump(stocks, f)
    
    return jsonify(stocks)

@app.route('/api/stocks', methods=['POST'])
def update_stocks():
    data = request.json
    with open(STOCKS_FILE, 'w', encoding='utf-8') as f:
        json.dump(data, f)
    return jsonify(data)

@app.route('/api/stocks/add', methods=['POST'])
def add_stock():
    data = request.json
    symbol = data.get('symbol', '').upper()
    
    with open(STOCKS_FILE, 'r', encoding='utf-8') as f:
        stocks = json.load(f)
    
    # Check if already exists
    if any(s['symbol'] == symbol for s in stocks):
        return jsonify({"error": "Stock already exists"}), 400
    
    # Fetch initial data
    stock_data = fetch_stock_price(symbol)
    if not stock_data:
        return jsonify({"error": "Could not fetch stock data"}), 400
    
    stocks.append(stock_data)
    
    with open(STOCKS_FILE, 'w', encoding='utf-8') as f:
        json.dump(stocks, f)
    
    return jsonify(stocks)

def fetch_stock_price(symbol):
    """Fetch stock price using Alpha Vantage or FMP API"""
    
    # Try Alpha Vantage first
    if ALPHA_VANTAGE_API_KEY:
        try:
            url = f"https://www.alphavantage.co/query?function=GLOBAL_QUOTE&symbol={symbol}&apikey={ALPHA_VANTAGE_API_KEY}"
            response = requests.get(url, timeout=5)
            data = response.json()
            
            if "Global Quote" in data and data["Global Quote"]:
                quote = data["Global Quote"]
                return {
                    "symbol": symbol,
                    "name": symbol,
                    "price": f"{float(quote.get('05. price', 0)):.2f}",
                    "currency": "USD",
                    "change": round(float(quote.get('10. change percent', '0').replace('%', '')), 2)
                }
        except Exception as e:
            print(f"Alpha Vantage error for {symbol}: {e}")
    
    # Try Financial Modeling Prep as fallback
    if FMP_API_KEY:
        try:
            url = f"https://financialmodelingprep.com/api/v3/quote/{symbol}?apikey={FMP_API_KEY}"
            response = requests.get(url, timeout=5)
            data = response.json()
            
            if data and len(data) > 0:
                quote = data[0]
                return {
                    "symbol": symbol,
                    "name": quote.get('name', symbol),
                    "price": f"{quote.get('price', 0):.2f}",
                    "currency": "USD",
                    "change": round(quote.get('changesPercentage', 0), 2)
                }
        except Exception as e:
            print(f"FMP error for {symbol}: {e}")
    
    # Return default if both fail
    return {
        "symbol": symbol,
        "name": symbol,
        "price": "0.00",
        "currency": "USD",
        "change": 0
    }

@app.route('/api/weather')
def weather():
    """Fetch weather from OpenWeatherMap API"""
    
    if not OPENWEATHER_API_KEY:
        # Return mock data if no API key
        return jsonify({
            "current": {"temp": 25, "condition": "Sunny"},
            "forecast": [
                {"day": "JUE", "high": 27, "low": 11, "condition": "sunny", "icon": "01d"},
                {"day": "VIE", "high": 29, "low": 14, "condition": "cloudy", "icon": "02d"},
                {"day": "SÁB", "high": 33, "low": 12, "condition": "sunny", "icon": "01d"},
                {"day": "DOM", "high": 25, "low": 10, "condition": "sunny", "icon": "01d"},
                {"day": "LUN", "high": 22, "low": 11, "condition": "sunny", "icon": "01d"}
            ]
        })
    
    try:
        # Fetch 5-day forecast
        url = f"https://api.openweathermap.org/data/2.5/forecast?q={LOCATION}&appid={OPENWEATHER_API_KEY}&units=metric&lang=es"
        response = requests.get(url, timeout=5)
        data = response.json()
        
        if response.status_code != 200:
            raise Exception(data.get('message', 'API error'))
        
        # Process forecast data
        forecast = []
        daily_data = {}
        
        # Spanish day names
        days_es = ['LUN', 'MAR', 'MIÉ', 'JUE', 'VIE', 'SÁB', 'DOM']
        
        for item in data['list'][:40]:  # Next 5 days (8 readings per day)
            date = datetime.fromtimestamp(item['dt'])
            day_key = date.strftime('%Y-%m-%d')
            
            if day_key not in daily_data:
                daily_data[day_key] = {
                    'day': days_es[date.weekday()],
                    'temps': [],
                    'conditions': [],
                    'icons': []
                }
            
            daily_data[day_key]['temps'].append(item['main']['temp'])
            daily_data[day_key]['conditions'].append(item['weather'][0]['main'])
            daily_data[day_key]['icons'].append(item['weather'][0]['icon'])
        
        # Calculate daily averages
        for day_key in sorted(daily_data.keys())[:5]:
            day_info = daily_data[day_key]
            forecast.append({
                'day': day_info['day'],
                'high': round(max(day_info['temps'])),
                'low': round(min(day_info['temps'])),
                'condition': day_info['conditions'][len(day_info['conditions'])//2].lower(),
                'icon': day_info['icons'][len(day_info['icons'])//2]
            })
        
        # Get current weather
        current_url = f"https://api.openweathermap.org/data/2.5/weather?q={LOCATION}&appid={OPENWEATHER_API_KEY}&units=metric&lang=es"
        current_response = requests.get(current_url, timeout=5)
        current_data = current_response.json()
        
        return jsonify({
            "current": {
                "temp": round(current_data['main']['temp']),
                "condition": current_data['weather'][0]['main']
            },
            "forecast": forecast
        })
        
    except Exception as e:
        print(f"Weather API error: {e}")
        # Return mock data on error
        return jsonify({
            "current": {"temp": 25, "condition": "Sunny"},
            "forecast": [
                {"day": "JUE", "high": 27, "low": 11, "condition": "sunny", "icon": "01d"},
                {"day": "VIE", "high": 29, "low": 14, "condition": "cloudy", "icon": "02d"},
                {"day": "SÁB", "high": 33, "low": 12, "condition": "sunny", "icon": "01d"},
                {"day": "DOM", "high": 25, "low": 10, "condition": "sunny", "icon": "01d"},
                {"day": "LUN", "high": 22, "low": 11, "condition": "sunny", "icon": "01d"}
            ]
        })

@app.route('/api/images')
def images():
    try:
        image_files = [f for f in os.listdir(IMAGES_DIR) 
                       if f.lower().endswith(('.png', '.jpg', '.jpeg', '.gif', '.webp', '.bmp'))]
        return jsonify(image_files)
    except Exception as e:
        print(f"Error listing images: {e}")
        return jsonify([])

@app.route('/images/<path:filename>')
def serve_image(filename):
    return send_from_directory(IMAGES_DIR, filename)

if __name__ == '__main__':
    print("=" * 50)
    print("Dashboard Server Starting...")
    print("=" * 50)
    print(f"OpenWeather API: {'✓ Configured' if OPENWEATHER_API_KEY else '✗ Not configured (using mock data)'}")
    print(f"Stock API: {'✓ Configured' if (ALPHA_VANTAGE_API_KEY or FMP_API_KEY) else '✗ Not configured (using default data)'}")
    print(f"Location: {LOCATION}")
    print("=" * 50)
    print("Access dashboard at: http://localhost:5000")
    print("Press CTRL+C to stop the server")
    print("=" * 50)
    app.run(debug=True, host='0.0.0.0', port=5000)