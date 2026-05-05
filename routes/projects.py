from flask import Blueprint, jsonify, request
from flask_jwt_extended import get_jwt_identity, jwt_required

from decorators import role_required
from extensions import db
from models import Project, ProjectMember, User

projects_bp = Blueprint("projects", __name__)


@projects_bp.post("")
@role_required("ADMIN")
def create_project():
    data = request.get_json() or {}
    name = data.get("name", "").strip()
    description = data.get("description", "").strip()
    user_id = int(get_jwt_identity())

    if not name:
        return jsonify({"error": "project name is required"}), 400

    project = Project(name=name, description=description, created_by=user_id)
    db.session.add(project)
    db.session.flush()

    # Creator is automatically added as ADMIN in project.
    member = ProjectMember(project_id=project.id, user_id=user_id, project_role="ADMIN")
    db.session.add(member)
    db.session.commit()

    return jsonify({"message": "project created", "project_id": project.id}), 201


@projects_bp.get("")
@jwt_required()
def list_projects():
    user_id = int(get_jwt_identity())
    memberships = ProjectMember.query.filter_by(user_id=user_id).all()
    project_ids = [m.project_id for m in memberships]
    projects = Project.query.filter(Project.id.in_(project_ids)).all() if project_ids else []

    data = [{"id": p.id, "name": p.name, "description": p.description} for p in projects]
    return jsonify(data)


@projects_bp.post("/<int:project_id>/members")
@role_required("ADMIN")
def add_member(project_id):
    data = request.get_json() or {}
    email = data.get("email", "").strip().lower()
    project_role = data.get("project_role", "MEMBER").upper()

    if project_role not in ["ADMIN", "MEMBER"]:
        return jsonify({"error": "project_role must be ADMIN or MEMBER"}), 400

    if not email:
        return jsonify({"error": "email is required"}), 400

    project = Project.query.get(project_id)
    if not project:
        return jsonify({"error": "project not found"}), 404

    user = User.query.filter_by(email=email).first()
    if not user:
        return jsonify({"error": "user not found"}), 404

    exists = ProjectMember.query.filter_by(project_id=project_id, user_id=user.id).first()
    if exists:
        return jsonify({"error": "user already in project"}), 409

    member = ProjectMember(project_id=project_id, user_id=user.id, project_role=project_role)
    db.session.add(member)
    db.session.commit()

    return jsonify({"message": "member added"})


@projects_bp.get("/<int:project_id>/members")
@jwt_required()
def list_members(project_id):
    user_id = int(get_jwt_identity())
    membership = ProjectMember.query.filter_by(project_id=project_id, user_id=user_id).first()
    if not membership:
        return jsonify({"error": "you are not a member of this project"}), 403

    members = (
        db.session.query(ProjectMember, User)
        .join(User, User.id == ProjectMember.user_id)
        .filter(ProjectMember.project_id == project_id)
        .all()
    )
    data = [
        {
            "user_id": user.id,
            "name": user.name,
            "email": user.email,
            "project_role": pm.project_role,
        }
        for pm, user in members
    ]
    return jsonify(data)
