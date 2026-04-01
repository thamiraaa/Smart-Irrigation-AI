import sqlite3
import requests
import os
import warnings
from datetime import datetime
from flask import Flask, render_template, request, redirect, url_for, session, jsonify
from functools import wraps

warnings.filterwarnings("ignore", category=UserWarning)

app = Flask(__name__)
app.secret_key = "smart_irrigation_enterprise_secure_key"

DB_PATH = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'irrigation.db')
API_KEY = "e663be3023473249b8b9cd29f9f2711c"

# Farm coordinates registry
FARM_CONFIG = {
    "coimbatore": {"lat": 10.9121, "lon": 77.0376, "name": "Coimbatore Farm"},
    "salem": {"lat": 11.6643, "lon": 78.1460, "name": "Salem Orchard"},
    "chennai": {"lat": 13.0827, "lon": 80.2707, "name": "Chennai Plot"},
    "krishnagiri": {"lat": 12.5266, "lon": 78.2148, "name": "Krishnagiri Farm"}
}

def login_required(f):
    @wraps(f)
    def decorated_function(*args, **kwargs):
        if 'user' not in session: return redirect(url_for('login'))
        return f(*args, **kwargs)
    return decorated_function

def init_db():
    conn = sqlite3.connect(DB_PATH)
    c = conn.cursor()
    c.execute('CREATE TABLE IF NOT EXISTS history (timestamp TEXT, username TEXT, city TEXT, moisture REAL, temp REAL, decision TEXT)')
    c.execute('CREATE TABLE IF NOT EXISTS users (username TEXT PRIMARY KEY, password TEXT)')
    c.execute("SELECT COUNT(*) FROM users")
    if c.fetchone()[0] == 0:
        c.execute("INSERT INTO users VALUES (?, ?)", ('admin', 'admin123'))
    conn.commit()
    conn.close()

init_db()

@app.route('/')
@login_required
def home():
    return render_template('index.html', user=session['user'])

@app.route('/login', methods=['GET', 'POST'])
def login():
    if request.method == 'POST':
        username, password = request.form.get('username'), request.form.get('password')
        conn = sqlite3.connect(DB_PATH); c = conn.cursor()
        c.execute("SELECT password FROM users WHERE username = ?", (username,))
        res = c.fetchone(); conn.close()
        if res and res[0] == password:
            session['user'] = username
            return redirect(url_for('home'))
    return render_template('login.html')

@app.route('/predict', methods=['GET', 'POST'])
@login_required
def predict():
    if request.method == 'POST':
        user = session.get('user')
        city = request.form.get('city', 'coimbatore').lower()
        moisture = float(request.form.get('moisture', 0))
        
        url = f"http://api.openweathermap.org/data/2.5/weather?q={city}&appid={API_KEY}&units=metric"
        try:
            res = requests.get(url).json()
            temp = res['main']['temp'] if res.get("cod") == 200 else 30.0
        except: temp = 30.0

        decision = "PUMP OFF" if moisture >= 400 else "PUMP ON"

        conn = sqlite3.connect(DB_PATH); c = conn.cursor()
        c.execute("INSERT INTO history VALUES (?, ?, ?, ?, ?, ?)", 
                  (datetime.now().strftime("%Y-%m-%d %H:%M:%S"), user, city, moisture, temp, decision))
        conn.commit(); conn.close()
        
        return render_template('index.html', prediction=decision, temp=temp, city=city.capitalize(), user=user)
    return redirect(url_for('home'))

@app.route('/history')
@login_required
def history():
    conn = sqlite3.connect(DB_PATH); c = conn.cursor()
    c.execute("SELECT timestamp, city, moisture, temp, decision FROM history WHERE username=? ORDER BY timestamp DESC", (session['user'],))
    data = c.fetchall(); conn.close()
    return render_template('history.html', logs=data)

@app.route('/analytics')
@login_required
def analytics():
    user = session['user']
    conn = sqlite3.connect(DB_PATH); c = conn.cursor()
    c.execute("SELECT timestamp, moisture, city FROM history WHERE username=? ORDER BY timestamp DESC LIMIT 7", (user,))
    raw_data = c.fetchall(); conn.close()

    if not raw_data:
        return render_template('analytics.html', chart_labels=[], recent_moisture=[], prev_moisture=[], farm_location="No Data")

    chart_data = raw_data[::-1]
    chart_labels = [row[0].split(' ')[1] for row in chart_data] 
    recent_moisture = [row[1] for row in chart_data]
    farm_location = raw_data[0][2].capitalize()
    
    farm = FARM_CONFIG.get(farm_location.lower(), FARM_CONFIG["coimbatore"])
    
    avg_val = sum(recent_moisture) / len(recent_moisture)
    prev_moisture = [round(avg_val, 1)] * len(recent_moisture)

    return render_template('analytics.html', 
                           chart_labels=chart_labels, 
                           recent_moisture=recent_moisture, 
                           prev_moisture=prev_moisture, 
                           farm_location=farm_location,
                           farm_lat=farm['lat'],
                           farm_lon=farm['lon'])

@app.route('/map_dashboard')
@login_required
def map_dashboard():
    # 1. Fetch the LATEST entry from history for THIS user
    conn = sqlite3.connect(DB_PATH); c = conn.cursor()
    c.execute("SELECT city, moisture FROM history WHERE username=? ORDER BY timestamp DESC LIMIT 1", (session['user'],))
    res = c.fetchone(); conn.close()
    
    # 2. Use the city from the database, or default to coimbatore if empty
    current_city = res[0].lower() if res else "coimbatore"
    current_moisture = res[1] if res else 0
    
    # 3. Get coordinates from config based on the dynamic city name
    # If the city isn't in our list, it defaults to the Coimbatore coordinates
    farm = FARM_CONFIG.get(current_city, FARM_CONFIG["coimbatore"])

    return render_template('map_view.html', 
                           farm_lat=farm['lat'], 
                           farm_lon=farm['lon'], 
                           farm_name=current_city.capitalize(), # Dynamic name for the popup
                           moisture=current_moisture, 
                           farm_location=current_city.capitalize()) # Dynamic title

@app.route('/logout')
def logout():
    session.pop('user', None)
    return redirect(url_for('login'))

if __name__ == '__main__':
    app.run(debug=True)