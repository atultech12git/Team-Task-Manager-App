# Team Task Manager

A collaborative web-based application designed to streamline team productivity by enabling efficient task assignment, tracking, and project management. 
Built with Flask, it provides a simple yet powerful interface for managing workflows in real time.


 ## Features
 User Authentication (Login/Register)
 Role-Based Access Control (Admin / Team Members)
 Create, Assign & Manage Tasks
 Track Task Status (Pending, In Progress, Completed)
 Project-Based Task Organization
 Real-Time Updates
 Clean and User-Friendly Interface

## Tech Stack
- Python (Flask)
- Flask-SQLAlchemy
- SQLite (default for basic usage)
- JWT Authentication

## Folder Structure
```
Task Manager Final/
├─ app.py
├─ config.py
├─ extensions.py
├─ models.py
├─ decorators.py
├─ requirements.txt
├─ routes/
│  ├─ auth.py
│  ├─ projects.py
│  ├─ tasks.py
│  └─ dashboard.py
└─ templates/
   └─ index.html
