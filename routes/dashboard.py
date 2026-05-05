from datetime import datetime

from flask import Blueprint, jsonify
from flask_jwt_extended import get_jwt_identity, jwt_required

from models import Task

dashboard_bp = Blueprint("dashboard", __name__)


@dashboard_bp.get("/summary")
@jwt_required()
def summary():
    user_id = int(get_jwt_identity())
    tasks = Task.query.filter_by(assigned_to=user_id).all()

    total = len(tasks)
    todo = len([t for t in tasks if t.status == "TODO"])
    in_progress = len([t for t in tasks if t.status == "IN_PROGRESS"])
    done = len([t for t in tasks if t.status == "DONE"])
    now = datetime.utcnow()
    overdue = len([t for t in tasks if t.due_date and t.due_date < now and t.status != "DONE"])

    return jsonify(
        {
            "total_tasks": total,
            "todo": todo,
            "in_progress": in_progress,
            "done": done,
            "overdue": overdue,
        }
    )
