import pandas as pd
from sklearn.tree import DecisionTreeClassifier
import requests
import os

# --- 1. SETTINGS & API CONFIG ---
# Your active API Key from OpenWeather
API_KEY = "e663be3023473249b8b9cd29f9f2711c" 
DATA_FILE = 'irrigation_data.csv'

def train_ai():
    if os.path.exists(DATA_FILE):
        try:
            # Loading the INTELLIGENT IRRIGATION SYSTEM dataset
            df = pd.read_csv(DATA_FILE)
            
            # Cleaning column names to match Kaggle's structure (moisture, temp, pump)
            df.columns = df.columns.str.strip().str.lower()
            
            # Features: moisture and temp | Target: pump
            X = df[['moisture', 'temp']] 
            y = df['pump']
            
            # Training the Decision Tree Classifier
            model = DecisionTreeClassifier()
            model.fit(X, y)
            print("✅ AI Brain Trained successfully with Kaggle Data!")
            return model
        except Exception as e:
            print(f"❌ Data Error: {e}")
            return None
    else:
        print(f"❌ ERROR: '{DATA_FILE}' not found in {os.getcwd()}")
        return None

def get_live_weather(city):
    url = f"http://api.openweathermap.org/data/2.5/weather?q={city}&appid={API_KEY}&units=metric"
    try:
        res = requests.get(url).json()
        if res.get("cod") == 200:
            return res['main']['temp']
        else:
            print(f"⚠️ City not found. Using default temp (30°C).")
            return 30.0
    except:
        return 30.0

# --- MAIN EXECUTION ---
print("--- SMART IRRIGATION SYSTEM ---")
ai_model = train_ai()

if ai_model:
    # 1. Check for Manual Harvest Override
    harvest_mode = input("🚜 Is it harvest season? (yes/no): ").strip().lower()
    
    if harvest_mode == 'yes':
        print("\n[RESULT] ⚠️ MANUAL OVERRIDE: Pump is OFF to protect the harvest.")
    else:
        # 2. Get User & API Inputs
        city_name = input("📍 Enter your city: ")
        try:
            current_moisture = float(input("💧 Enter current moisture (0-1000): "))
            
            # 3. Get Live Data
            live_temp = get_live_weather(city_name)
            
            # 4. AI Prediction
            # Scikit-learn expects a DataFrame for prediction
            input_df = pd.DataFrame([[current_moisture, live_temp]], columns=['moisture', 'temp'])
            prediction = ai_model.predict(input_df)

            print(f"\n--- {city_name.upper()} STATUS ---")
            print(f"Live Temperature: {live_temp}°C")
            print(f"Soil Moisture: {current_moisture}")
            
            if prediction[0] == 1:
                print("AI DECISION: >>> PUMP ON <<<")
            else:
                print("AI DECISION: >>> PUMP OFF <<<")
                
        except ValueError:
            print("❌ Invalid input. Please enter numbers for moisture.")
else:
    print("Program stopped. Please ensure 'irrigation_data.csv' is in the folder.")