from flask import Blueprint, redirect, request, url_for, flash, render_template
from flask_login import login_user, logout_user, login_required, current_user
from sqlalchemy import or_
from app import db
from app.models import User, Task
from app.utils import fmt_dt, fmt_date, parse_date, priority_rank_expr

main = Blueprint('main', __name__)

@main.get("/")
def home():
    if current_user.is_authenticated:
        return redirect(url_for("main.tasks"))
    return redirect(url_for("main.login"))


@main.route("/register", methods=["GET", "POST"])
def register():
    if current_user.is_authenticated:
        return redirect(url_for("main.tasks"))

    if request.method == "POST":
        username = (request.form.get("username") or "").strip()
        password = request.form.get("password") or ""

        if len(username) < 3:
            flash("Username must be at least 3 characters.", "error")
            return render_template("register.html", title="Register")

        if len(password) < 6:
            flash("Password must be at least 6 characters.", "error")
            return render_template("register.html", title="Register")

        if User.query.filter_by(username=username).first():
            flash("Username already taken. Try another.", "error")
            return render_template("register.html", title="Register")

        user = User(username=username)
        user.set_password(password)
        db.session.add(user)
        db.session.commit()

        flash("Account created! Please login.", "success")
        return redirect(url_for("main.login"))

    return render_template("register.html", title="Register")


@main.route("/login", methods=["GET", "POST"])
def login():
    if current_user.is_authenticated:
        return redirect(url_for("main.tasks"))

    if request.method == "POST":
        username = (request.form.get("username") or "").strip()
        password = request.form.get("password") or ""

        user = User.query.filter_by(username=username).first()
        if not user or not user.check_password(password):
            flash("Invalid username or password.", "error")
            return render_template("login.html", title="Login")

        login_user(user)
        flash("Logged in successfully.", "success")
        return redirect(url_for("main.tasks"))

    return render_template("login.html", title="Login")


@main.get("/logout")
@login_required
def logout():
    logout_user()
    flash("Logged out.", "success")
    return redirect(url_for("main.login"))


@main.get("/tasks")
@login_required
def tasks():
    q = (request.args.get("q") or "").strip()
    status = (request.args.get("status") or "all").strip()
    sort = (request.args.get("sort") or "new").strip()

    query = Task.query.filter_by(user_id=current_user.id)

    if q:
        like = f"%{q}%"
        query = query.filter(or_(Task.title.like(like), Task.notes.like(like)))

    if status == "active":
        query = query.filter(Task.is_done.is_(False))
    elif status == "done":
        query = query.filter(Task.is_done.is_(True))

    if sort == "old":
        query = query.order_by(Task.created_at.asc())
    elif sort == "due":
        query = query.order_by(
            Task.due_date.is_(None), Task.due_date.asc(), Task.created_at.desc()
        )
    elif sort == "pri":
        query = query.order_by(priority_rank_expr().desc(), Task.created_at.desc())
    else:
        query = query.order_by(Task.created_at.desc())

    user_tasks = query.all()

    total = Task.query.filter_by(user_id=current_user.id).count()
    done = Task.query.filter_by(user_id=current_user.id, is_done=True).count()

    return render_template(
        "tasks.html",
        title="Tasks",
        tasks=user_tasks,
        total_count=total,
        done_count=done,
        fmt_dt=fmt_dt,
        fmt_date=fmt_date,
        q=q,
        status=status,
        sort=sort,
    )


@main.post("/tasks/create")
@login_required
def create_task():
    title = (request.form.get("title") or "").strip()
    notes = (request.form.get("notes") or "").strip() or None
    priority = (request.form.get("priority") or "Low").strip()
    due_date = parse_date(request.form.get("due_date"))

    if not title:
        flash("Task title cannot be empty.", "error")
        return redirect(url_for("main.tasks"))

    if priority not in {"Low", "Medium", "High"}:
        priority = "Low"

    t = Task(
        title=title,
        notes=notes,
        priority=priority,
        due_date=due_date,
        user_id=current_user.id,
    )
    db.session.add(t)
    db.session.commit()

    flash("Task added.", "success")
    return redirect(url_for("main.tasks"))


@main.post("/tasks/<int:task_id>/toggle")
@login_required
def toggle_task(task_id: int):
    t = Task.query.filter_by(id=task_id, user_id=current_user.id).first()
    if not t:
        flash("Task not found.", "error")
        return redirect(url_for("main.tasks"))

    t.is_done = not t.is_done
    db.session.commit()

    flash("Task updated.", "success")
    return redirect(url_for("main.tasks"))


@main.route("/tasks/<int:task_id>/edit", methods=["GET", "POST"])
@login_required
def edit_task(task_id: int):
    t = Task.query.filter_by(id=task_id, user_id=current_user.id).first()
    if not t:
        flash("Task not found.", "error")
        return redirect(url_for("main.tasks"))

    if request.method == "POST":
        title = (request.form.get("title") or "").strip()
        notes = (request.form.get("notes") or "").strip() or None
        priority = (request.form.get("priority") or "Low").strip()
        due_date = parse_date(request.form.get("due_date"))
        is_done = request.form.get("is_done") == "on"

        if not title:
            flash("Title cannot be empty.", "error")
            return render_template(
                "edit_task.html",
                title="Edit Task",
                task=t,
                fmt_dt=fmt_dt,
                fmt_date=fmt_date,
            )

        if priority not in {"Low", "Medium", "High"}:
            priority = "Low"

        t.title = title
        t.notes = notes
        t.priority = priority
        t.due_date = due_date
        t.is_done = is_done
        db.session.commit()

        flash("Task saved.", "success")
        return redirect(url_for("main.tasks"))

    return render_template(
        "edit_task.html", title="Edit Task", task=t, fmt_dt=fmt_dt, fmt_date=fmt_date
    )


@main.post("/tasks/<int:task_id>/delete")
@login_required
def delete_task(task_id: int):
    t = Task.query.filter_by(id=task_id, user_id=current_user.id).first()
    if not t:
        flash("Task not found.", "error")
        return redirect(url_for("main.tasks"))

    db.session.delete(t)
    db.session.commit()

    flash("Task deleted.", "success")
    return redirect(url_for("main.tasks"))


@main.post("/tasks/clear-completed")
@login_required
def clear_completed():
    Task.query.filter_by(user_id=current_user.id, is_done=True).delete()
    db.session.commit()
    flash("Completed tasks cleared.", "success")
    return redirect(url_for("main.tasks"))