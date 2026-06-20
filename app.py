import os
import json
from flask import Flask, request, jsonify
from flask_cors import CORS
from google import genai
from google.genai import types
from dotenv import load_dotenv

# .env file load karne ke liye
load_dotenv()

app = Flask(__name__)
CORS(app)  # Taaki frontend bypass easily ho sake

# Initialize Gemini Client (Yeh automatically .env se GEMINI_API_KEY utha lega)
client = genai.Client()

def ask_gemini_agent(system_instruction, user_input):
    """Helper function jo strictly system instructions aur JSON rules follow karega"""
    try:
        response = client.models.generate_content(
            model='gemini-2.5-flash',
            contents=f"Analyze this financial text:\n\n{user_input}",
            config=types.GenerateContentConfig(
                system_instruction=system_instruction,
                response_mime_type="application/json",  # Output ko structured JSON lock kar rahe hain
                temperature=0.1  # Low temperature matlab constant, logical answers
            ),
        )
        return response.text
    except Exception as e:
        return f'{{"error": "Agent failed: {str(e)}"}}'

# --- THE PERSONAL CFO AGENT CREW PROMPTS ---

EXPENSE_PARSER_PROMPT = """
You are an expert Expense Parser Agent. Analyze the financial text or logs provided by the user.
Extract all individual expenses, categorize them (e.g., Food, Travel, Entertainment, Bills), and find the amounts.
Return a JSON object with this exact structure:
{
  "expenses": [
    {"item": "Pizza", "category": "Food", "amount": 500},
    {"item": "Uber ride", "category": "Travel", "amount": 250}
  ]
}
If no explicit expenses are found, return an empty list. Do not include any extra text.
"""

SUBSCRIPTION_TRACKER_PROMPT = """
You are a Subscription Tracker Agent. Scan the text to identify recurring subscriptions, software tools, streaming platforms, or memberships. Look out for unnecessary or duplicate services.
Return a JSON object with this exact structure:
{
  "subscriptions": [
    {"name": "Netflix", "cost": 199, "status": "Active", "recommendation": "Keep"},
    {"name": "Gym Membership", "cost": 1500, "status": "Unused/Rarely Mentioned", "recommendation": "Cancel"}
  ]
}
If none found, return an empty list.
"""

FINANCIAL_ADVISOR_PROMPT = """
You are the Chief Financial Advisor Agent. Review the user's overall spending pattern mentioned in the text. Provide a final savings score (1 to 10) and actionable bullet points for budgeting.
Return a JSON object with this exact structure:
{
  "savings_score": 6.5,
  "summary": "You are spending heavily on dining out and premium entertainment subscriptions.",
  "tips": [
    "Switch Netflix to a lower tier to save money.",
    "Limit restaurant spend to weekends only."
  ]
}
"""

# --- BACKEND API ENDPOINT ---
@app.route('/')
def index():
    with open("index.html", "r", encoding="utf-8") as f:
        return f.read()

@app.route('/api/analyze-finance', methods=['POST'])
def analyze_finance():
    data = request.json
    if not data or 'text' not in data:
        return jsonify({"error": "No transaction details or logs provided."}), 400
    
    user_text = data['text']
    
    try:
        # Multi-Agent execution begins (Teeno specialized roles parallel/sequential analyze karenge)
        expense_data = json.loads(ask_gemini_agent(EXPENSE_PARSER_PROMPT, user_text))
        subscription_data = json.loads(ask_gemini_agent(SUBSCRIPTION_TRACKER_PROMPT, user_text))
        advisor_data = json.loads(ask_gemini_agent(FINANCIAL_ADVISOR_PROMPT, user_text))
        
        # Consolidation of data for Dashboard orchestration
        cfo_dashboard_report = {
            "expenses_breakdown": expense_data.get("expenses", []),
            "subscriptions_breakdown": subscription_data.get("subscriptions", []),
            "advisory_report": advisor_data
        }
        
        return jsonify(cfo_dashboard_report), 200
        
    except Exception as e:
        return jsonify({"error": f"Agent orchestration failed: {str(e)}"}), 500

if __name__ == '__main__':
    port = int(os.environ.get('PORT', 5000))
    app.run(host='0.0.0.0', port=port, debug=True)