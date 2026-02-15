from flask import Flask, render_template, request, jsonify
from agent_logic import process_message
from database import get_conversation_history
import uuid

app = Flask(__name__)

# Enforce a single user session for simplicity as requested
# In a real app, this would be managed via cookies/session
GLOBAL_SESSION_ID = "global_user_session"

@app.route('/')
def index():
    return render_template('index.html')

@app.route('/chat', methods=['POST'])
def chat():
    data = request.json
    user_message = data.get('message')
    if not user_message:
        return jsonify({"error": "No message provided"}), 400
    
    response = process_message(user_message, GLOBAL_SESSION_ID)
    return jsonify({"response": response})

@app.route('/history', methods=['GET'])
def history():
    history = get_conversation_history(GLOBAL_SESSION_ID)
    return jsonify({"history": history})

if __name__ == '__main__':
    app.run(debug=True, port=5000)
