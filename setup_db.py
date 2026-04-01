import sqlite3
from datetime import datetime

# 1. Connect to the database file (it will create it if it doesn't exist)
conn = sqlite3.connect('irrigation.db')
c = conn.cursor()

# 2. Create the table structure to match your app.py
print("Creating table structure...")
c.execute('''CREATE TABLE IF NOT EXISTS history 
             (timestamp TEXT, city TEXT, moisture REAL, temp REAL, decision TEXT)''')

# 3. Add some "Live" sample data so the history isn't empty
print("Inserting sample data...")
now = datetime.now().strftime("%Y-%m-%d %H:%M")

# Sample rows: (Time, City, Moisture, Temp, Decision)
sample_logs = [
    (now, 'Chennai', 450.0, 31.5, 'PUMP OFF'),
    (now, 'Chennai', 180.0, 32.2, 'PUMP ON'),
    (now, 'Mumbai', 210.0, 29.5, 'PUMP ON')
]

c.executemany("INSERT INTO history VALUES (?, ?, ?, ?, ?)", sample_logs)

# 4. Save and close
conn.commit()
conn.close()

print("Success! 'irrigation.db' is now ready with sample data.")