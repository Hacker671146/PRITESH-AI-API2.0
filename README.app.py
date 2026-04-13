from flask import Flask, jsonify
import requests
import time
import threading
from datetime import datetime

app = Flask(__name__)

# Live Data Store
data_store = {
    "status": "running",
    "engine": "PRITESH AI ENGINE v4.0",
    "timestamp": None,
    "total_bets": 0,
    "wins": 0,
    "losses": 0,
    "accuracy": 0.0,
    "current_issue": None,
    "latest_result": None,
    "next_issue": None,
    "next_prediction": None,
    "history": []   # Last 20 results
}

API_URL = "https://draw.ar-lottery01.com/WinGo/WinGo_30S/GetHistoryIssuePage.json?ts="

def ai_logic(data):
    if not data:
        return "SMALL"
    last_nums = [int(x.get('number', 0)) for x in data[:5]]
    avg = sum(last_nums) / len(last_nums)
    return "BIG" if avg < 4.6 else "SMALL"

def background_worker():
    last_processed_issue = None
    while True:
        try:
            ts = int(time.time() * 1000)
            r = requests.get(f"{API_URL}{ts}", timeout=8)
            api_data = r.json().get('data', {}).get('list', [])

            if not api_data:
                time.sleep(2)
                continue

            latest = api_data[0]
            curr_issue = int(latest['issueNumber'])
            curr_num = int(latest['number'])
            curr_res = "SMALL" if curr_num <= 4 else "BIG"
            curr_result_str = f"{curr_num} ({curr_res})"

            # If our prediction just got result
            if data_store.get("next_issue") == curr_issue and data_store.get("next_prediction"):
                pred = data_store["next_prediction"]
                status = "✅ WIN" if pred == curr_res else "❌ LOSS"

                data_store["total_bets"] += 1
                if "WIN" in status:
                    data_store["wins"] += 1
                else:
                    data_store["losses"] += 1
                data_store["accuracy"] = round((data_store["wins"] / data_store["total_bets"]) * 100, 2)

                data_store["history"].append({
                    "issue": curr_issue,
                    "result": curr_result_str,
                    "prediction": pred,
                    "status": status,
                    "time": datetime.now().strftime("%H:%M:%S")
                })
                if len(data_store["history"]) > 20:
                    data_store["history"].pop(0)

            # New issue detected → generate prediction
            if curr_issue != last_processed_issue:
                prediction = ai_logic(api_data)
                next_issue_num = curr_issue + 1

                data_store.update({
                    "timestamp": int(time.time()),
                    "current_issue": curr_issue,
                    "latest_result": curr_result_str,
                    "next_issue": next_issue_num,
                    "next_prediction": prediction
                })
                last_processed_issue = curr_issue

        except:
            pass
        
        time.sleep(2)

# Start background AI thread
threading.Thread(target=background_worker, daemon=True).start()

# ==================== JSON ENDPOINT ====================
@app.route('/api/data')
def get_data():
    data_store["timestamp"] = int(time.time())
    return jsonify(data_store)

@app.route('/')
def home():
    return """
    <h1 style="font-family:Arial;text-align:center;margin-top:80px;color:#f59e0b;">
        🚀 PRITESH AI ENGINE v4.0<br><br>
        <a href="/api/data" style="color:white;font-size:22px;">
            View Live JSON → /api/data
        </a>
    </h1>
    """

if __name__ == '__main__':
    app.run(host='0.0.0.0', port=5000)
