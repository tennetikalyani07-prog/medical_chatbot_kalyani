
from flask import Flask, render_template, request, jsonify
import json
import re

app = Flask(__name__)

# Load Knowledge Base
with open("knowledge_base.json", "r", encoding="utf-8") as file:
    knowledge_base = json.load(file)


def clean_text(text):
    return re.sub(r"[^a-z0-9\s]", " ", text.lower()).strip()


def chatbot_response(user_message):

    message = clean_text(user_message)

    if not message:
        return "Please enter a health-related question."

    # Greeting
    greetings = ["hello", "hi", "hey", "good morning", "good evening"]

    if message in greetings:
        return knowledge_base["general"]["greeting"]

    # Emergency keyword detection
    emergency_keywords = [
        "chest pain",
        "difficulty breathing",
        "cannot breathe",
        "severe bleeding",
        "stroke",
        "fainting",
        "unconscious"
    ]

    if any(word in message for word in emergency_keywords):
        return knowledge_base["general"]["emergency"]

    # Search knowledge base before applying the general medicine-safety rule.
    # This allows disease-related medication information while keeping generic
    # medicine requests from receiving a personal recommendation.
    best_match = None
    highest_score = 0

    for disease in knowledge_base["diseases"]:

        score = 0

        for keyword in disease["keywords"]:

            keyword = clean_text(keyword)

            if keyword and re.search(
                r"\b" + re.escape(keyword) + r"\b",
                message
            ):
                score += 2

        for symptom in disease["symptoms"]:

            symptom = clean_text(symptom)

            if symptom and re.search(
                r"\b" + re.escape(symptom) + r"\b",
                message
            ):
                score += 1

        if score > highest_score:
            highest_score = score
            best_match = disease

    # Medicine safety response
    medicine_keywords = [
        "medicine",
        "medication",
        "tablet",
        "which drug",
        "what drug",
        "dosage",
        "dose",
        "prescribe",
        "prescription"
    ]

    if any(word in message for word in medicine_keywords) and not (
        best_match and highest_score >= 2
    ):
        return knowledge_base["general"]["medicine"]

    # Generate response
    if best_match and highest_score >= 2:

        response = f"""
Possible health topic: {best_match['name']}

Common symptoms:
{', '.join(best_match['symptoms'])}

Possible causes:
{best_match['causes']}

General advice:
{best_match['advice']}

Prevention:
{best_match['prevention']}

Related medicine information:
{best_match.get('medicine', knowledge_base["general"]["medicine"])}

This information is educational only and is not a prescription.
These symptoms do not confirm this condition. Consult a qualified
healthcare professional before starting or changing medicine.
"""

        return response

    return knowledge_base["general"]["fallback"]


@app.route("/")
def home():
    return render_template("index.html")


@app.route("/chat", methods=["POST"])
def chat():

    data = request.get_json()

    if not data:
        return jsonify({"response": "Please enter a message."}), 400

    user_message = data.get("message", "")

    if not isinstance(user_message, str):
        return jsonify({"response": "Invalid message."}), 400

    if len(user_message) > 500:
        return jsonify({"response": "Please enter a shorter message."}), 400

    response = chatbot_response(user_message)

    return jsonify({"response": response})


if __name__ == "__main__":
    app.run(debug=True)
