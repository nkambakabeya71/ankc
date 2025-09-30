# app.py
from flask import Flask, render_template, request, jsonify, session
from services.pdf_service import extract_text_from_pdf
from services.ai_service import ask_gemini_with_history, reset_chat
import os
import uuid

app = Flask(__name__)
app.secret_key = "supersecretkey"

# Assign unique ID per session
@app.before_request
def assign_user_id():
    if "user_id" not in session:
        session["user_id"] = str(uuid.uuid4())

# Home page
@app.route("/")
def index():
    return render_template("index.html")

# 📂 Upload PDF
@app.route("/upload", methods=["POST"])
def upload():
    if "file" not in request.files:
        return jsonify({"error": "Aucun fichier sélectionné"}), 400

    file = request.files["file"]
    if file.filename == "":
        return jsonify({"error": "Aucun fichier sélectionné"}), 400

    upload_path = os.path.join("uploads", file.filename)
    file.save(upload_path)

    pdf_text = extract_text_from_pdf(upload_path)

    session["pdf_text"] = pdf_text
    reset_chat(session["user_id"])

    return jsonify({"message": "✅ PDF téléchargé avec succès!", "filename": file.filename})

# 💬 Chat with Davinci
@app.route("/ask", methods=["POST"])
def ask():
    try:
        data = request.get_json(force=True)
        question = data.get("question", "").strip()
        if not question:
            return jsonify({"error": "Aucune question fournie"}), 400

        pdf_text = session.get("pdf_text", "")

        answer = ask_gemini_with_history(
            user_id=session["user_id"],
            question=question,
            pdf_text=pdf_text
        )

        return jsonify({"answer": answer})

    except Exception as e:
        print("❌ Erreur dans /ask:", str(e))
        return jsonify({"error": str(e)}), 500

if __name__ == "__main__":
    os.makedirs("uploads", exist_ok=True)
    app.run(debug=True)
