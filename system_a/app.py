from flask import Flask, jsonify
from datetime import datetime

app = Flask(__name__)

@app.route('/api/data')
def get_data():
    return jsonify({
        "items": [
            {"id": 1, "name": "item_one", "value": 100},
            {"id": 2, "name": "item_two", "value": 200},
            {"id": 3, "name": "item_three", "value": 300}
        ],
        "timestamp": datetime.utcnow().isoformat() + "Z"
    })

@app.route('/health')
def health():
    return jsonify({"status": "healthy"})

if __name__ == '__main__':
    app.run(host='0.0.0.0', port=5001)
