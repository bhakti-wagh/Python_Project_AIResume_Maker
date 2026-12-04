from flask import Blueprint, jsonify, request, session

from app.services.career_coach import answer_question
from app.services.security import login_required, require_csrf

assistant_bp = Blueprint("assistant", __name__, url_prefix="/assistant")


@assistant_bp.route("/message", methods=["POST"])
@login_required
def message():
    require_csrf()
    question = request.form.get("question", "").strip()
    if not question:
        return jsonify(error="Type a question or choose a suggested prompt."), 400
    if len(question) > 400:
        return jsonify(error="Keep your question under 400 characters."), 400
    return jsonify(answer=answer_question(session["user_id"], question))
