from flask import Flask, request, jsonify
import json

app = Flask(__name__)

@app.route("/trigger-reminder", methods=["POST"])
def trigger_reminder():
    data = request.get_json()
    task = data.get("task_title", "Study session")

    with open("pending_reminder.json", "w") as f:
        json.dump({"task_title": task}, f)

    return jsonify({"status": "success", "message": "Reminder received"}), 200

if __name__ == "__main__":
    app.run(port=5000)