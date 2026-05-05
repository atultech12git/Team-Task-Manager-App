from datetime import datetime

from flask import Blueprint, jsonify, request
from flask_jwt_extended import get_jwt_identity, jwt_required

from decorators import role_required
from extensions import db
from models import Project, ProjectMember, Task

tasks_bp = Blueprint("tasks", __name__)

ALLOWED_STATUS = {"TODO", "IN_PROGRESS", "DONE"}


def _is_project_member(project_id, user_id):
    return ProjectMember.query.filter_by(project_id=project_id, user_id=user_id).first() is not None


def _parse_due_date(value):
    if value in (None, ""):
        return None
    try:
        return datetime.fromisoformat(value)
    except ValueError:
        # Supports HTML datetime-local values like "2026-05-05T16:30".
        try:
            return datetime.strptime(value, "%Y-%m-%dT%H:%M")
        except ValueError:
            return None


@tasks_bp.post("/project/<int:project_id>")
@jwt_required()
def create_task(project_id):
    user_id = int(get_jwt_identity())
    if not _is_project_member(project_id, user_id):
        return jsonify({"error": "you are not a member of this project"}), 403

    data = request.get_json() or {}
    title = data.get("title", "").strip()
    description = data.get("description", "").strip()
    status = data.get("status", "TODO").upper()
    due_date_raw = data.get("due_date")
    assigned_to_raw = data.get("assigned_to")

    if not title:
        return jsonify({"error": "title is required"}), 400
    if status not in ALLOWED_STATUS:
        return jsonify({"error": "invalid status"}), 400

    due_date = _parse_due_date(due_date_raw)
    if due_date_raw not in (None, "") and due_date is None:
        return jsonify({"error": "due_date must be valid datetime"}), 400

    assigned_to = None
    if assigned_to_raw not in (None, ""):
        try:
            assigned_to = int(assigned_to_raw)
        except (TypeError, ValueError):
            return jsonify({"error": "assigned_to must be a valid user id"}), 400

    if assigned_to is not None and not _is_project_member(project_id, assigned_to):
        return jsonify({"error": "assignee must be a project member"}), 400

    if not Project.query.get(project_id):
        return jsonify({"error": "project not found"}), 404

    task = Task(
        title=title,
        description=description,
        status=status,
        due_date=due_date,
        project_id=project_id,
        assigned_to=assigned_to,
        created_by=user_id,
    )
    db.session.add(task)
    db.session.commit()

    return jsonify({"message": "task created", "task_id": task.id}), 201


@tasks_bp.get("/project/<int:project_id>")
@jwt_required()
def list_tasks(project_id):
    user_id = int(get_jwt_identity())
    if not _is_project_member(project_id, user_id):
        return jsonify({"error": "you are not a member of this project"}), 403

    tasks = Task.query.filter_by(project_id=project_id).all()
    data = [
        {
            "id": t.id,
            "title": t.title,
            "description": t.description,
            "status": t.status,
            "due_date": t.due_date.isoformat() if t.due_date else None,
            "assigned_to": t.assigned_to,
            "assigned_to_name": t.assignee.name if t.assignee else None,
        }
        for t in tasks
    ]
    return jsonify(data)


@tasks_bp.patch("/<int:task_id>")
@jwt_required()
def update_task(task_id):
    user_id = int(get_jwt_identity())
    task = Task.query.get(task_id)
    if not task:
        return jsonify({"error": "task not found"}), 404

    if not _is_project_member(task.project_id, user_id):
        return jsonify({"error": "you are not a project member"}), 403

    data = request.get_json() or {}

    if "title" in data:
        task.title = data["title"].strip()
    if "description" in data:
        task.description = data["description"].strip()
    if "status" in data:
        status = data["status"].upper()
        if status not in ALLOWED_STATUS:
            return jsonify({"error": "invalid status"}), 400
        task.status = status
    if "due_date" in data:
        due_date = _parse_due_date(data["due_date"])
        if data["due_date"] not in (None, "") and due_date is None:
            return jsonify({"error": "due_date must be valid datetime"}), 400
        task.due_date = due_date
    if "assigned_to" in data:
        assigned_to = data["assigned_to"]
        if assigned_to not in (None, ""):
            try:
                assigned_to = int(assigned_to)
            except (TypeError, ValueError):
                return jsonify({"error": "assigned_to must be a valid user id"}), 400
        else:
            assigned_to = None
        if assigned_to is not None and not _is_project_member(task.project_id, assigned_to):
            return jsonify({"error": "assignee must be a project member"}), 400
        task.assigned_to = assigned_to

    db.session.commit()
    return jsonify({"message": "task updated"})


@tasks_bp.delete("/<int:task_id>")
@role_required("ADMIN")
def delete_task(task_id):
    task = Task.query.get(task_id)
    if not task:
        return jsonify({"error": "task not found"}), 404

    db.session.delete(task)
    db.session.commit()
    return jsonify({"message": "task deleted"})
