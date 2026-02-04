# app.py
# Single-file Flask To-Do Web App (Professional Frontend + Backend) with Auth + CRUD using MySQL
# + EXTRA FEATURES: Search, Filter, Priority, Due Date, Notes, Sort, Clear Completed

import os
from datetime import datetime, date

from flask import Flask, redirect, request, url_for, flash, render_template_string
from flask_sqlalchemy import SQLAlchemy
from flask_login import (
    LoginManager,
    UserMixin,
    login_user,
    logout_user,
    login_required,
    current_user,
)
from werkzeug.security import generate_password_hash, check_password_hash
from sqlalchemy import or_, case

# ----------------------------
# Config
# ----------------------------
app = Flask(__name__)
app.config["SECRET_KEY"] = os.environ.get("SECRET_KEY", "dev-secret-change-me")

# Using SQLite for development (no separate database server needed)
app.config["SQLALCHEMY_DATABASE_URI"] = os.environ.get(
    "DATABASE_URL", "sqlite:///todo_app.db"
)
app.config["SQLALCHEMY_TRACK_MODIFICATIONS"] = False

db = SQLAlchemy(app)
login_manager = LoginManager(app)
login_manager.login_view = "login"


# ----------------------------
# Models
# ----------------------------
class User(UserMixin, db.Model):
    __tablename__ = "users"
    id = db.Column(db.Integer, primary_key=True)

    username = db.Column(db.String(80), unique=True, nullable=False, index=True)
    password_hash = db.Column(db.String(255), nullable=False)

    created_at = db.Column(db.DateTime, default=datetime.utcnow, nullable=False)
    tasks = db.relationship("Task", backref="user", cascade="all, delete-orphan")

    def set_password(self, raw_password: str) -> None:
        self.password_hash = generate_password_hash(raw_password)

    def check_password(self, raw_password: str) -> bool:
        return check_password_hash(self.password_hash, raw_password)


class Task(db.Model):
    __tablename__ = "tasks"
    id = db.Column(db.Integer, primary_key=True)

    title = db.Column(db.String(200), nullable=False)
    notes = db.Column(db.Text, nullable=True)
    priority = db.Column(db.String(10), default="Low")
    due_date = db.Column(db.Date, nullable=True)

    is_done = db.Column(db.Boolean, default=False, nullable=False)
    user_id = db.Column(db.Integer, db.ForeignKey("users.id"), nullable=False)

    created_at = db.Column(db.DateTime, default=datetime.utcnow, nullable=False)
    updated_at = db.Column(
        db.DateTime, default=datetime.utcnow, onupdate=datetime.utcnow, nullable=False
    )


@login_manager.user_loader
def load_user(user_id: str):
    return db.session.get(User, int(user_id))


# ----------------------------
# Helpers
# ----------------------------
def fmt_dt(dt: datetime | None) -> str:
    if not dt:
        return ""
    return dt.strftime("%b %d, %Y • %I:%M %p")


def fmt_date(d: date | None) -> str:
    if not d:
        return ""
    return d.strftime("%b %d, %Y")


def parse_date(s: str | None):
    if not s:
        return None
    try:
        return datetime.strptime(s, "%Y-%m-%d").date()
    except ValueError:
        return None


def priority_rank_expr():
    return case(
        (Task.priority == "High", 3),
        (Task.priority == "Medium", 2),
        (Task.priority == "Low", 1),
        else_=0,
    )


# ----------------------------
# Frontend Templates (inline)
# ----------------------------
BASE_HTML = """
<!doctype html>
<html lang="en">
<head>
  <meta charset="utf-8" />
  <meta name="viewport" content="width=device-width,initial-scale=1" />
  <title>{{ title or "To-Do" }}</title>
  <style>
    :root{
      --bg:#0b1220; --panel:rgba(255,255,255,.06); --panel2:rgba(255,255,255,.08);
      --border:rgba(255,255,255,.12); --text:rgba(255,255,255,.92);
      --muted:rgba(255,255,255,.72); --muted2:rgba(255,255,255,.55);
      --shadow:0 18px 45px rgba(0,0,0,.35); --radius:18px;
      --primary:#7c5cff; --primary2:#5b86ff;
      --success:#2ee59d; --danger:#ff4d6d; --warn:#ffcc66;
    }
    *{box-sizing:border-box}
    body{
      margin:0; color:var(--text);
      font-family: ui-sans-serif, system-ui, -apple-system, Segoe UI, Roboto, Arial;
      background:
        radial-gradient(1200px 600px at 20% 0%, rgba(124,92,255,.25), transparent 60%),
        radial-gradient(1000px 600px at 90% 15%, rgba(91,134,255,.22), transparent 55%),
        radial-gradient(700px 500px at 50% 100%, rgba(46,229,157,.12), transparent 60%),
        var(--bg);
    }
    a{color:inherit;text-decoration:none}
    .container{max-width:1020px;margin:28px auto;padding:0 16px 40px}
    .nav{
      display:flex;align-items:center;justify-content:space-between;gap:14px;
      padding:14px;border:1px solid var(--border);border-radius:var(--radius);
      background:linear-gradient(180deg,var(--panel),transparent);
      box-shadow:var(--shadow);backdrop-filter:blur(10px)
    }
    .brand{display:flex;align-items:center;gap:10px;min-width:0}
    .logo{
      width:38px;height:38px;border-radius:12px;
      background:linear-gradient(135deg,var(--primary),var(--primary2));
      display:grid;place-items:center;box-shadow:0 12px 25px rgba(124,92,255,.25)
    }
    .brand-title{display:flex;flex-direction:column;line-height:1.15;min-width:0}
    .brand-title b{font-size:14px}
    .brand-title span{font-size:12px;color:var(--muted2);white-space:nowrap;overflow:hidden;text-overflow:ellipsis;max-width:380px}
    .nav-actions{display:flex;gap:10px;flex-wrap:wrap;justify-content:flex-end;align-items:center}
    .chip{padding:8px 10px;border:1px solid var(--border);border-radius:999px;background:rgba(255,255,255,.06);color:var(--muted);font-size:12px}
    .btn{
      border:1px solid var(--border);border-radius:12px;padding:10px 12px;
      background:rgba(255,255,255,.06);color:var(--text);cursor:pointer;
      display:inline-flex;align-items:center;gap:8px;font-weight:700;font-size:13px;
      transition:transform .08s ease, background .15s ease
    }
    .btn:hover{background:rgba(255,255,255,.1)}
    .btn:active{transform:translateY(1px)}
    .btn-primary{background:linear-gradient(135deg,rgba(124,92,255,.95),rgba(91,134,255,.95));border-color:rgba(124,92,255,.35)}
    .btn-danger{background:rgba(255,77,109,.1);border-color:rgba(255,77,109,.35);color:#ffd1da}
    .btn-ghost{background:transparent}
    .grid{display:grid;grid-template-columns:1.2fr .8fr;gap:16px;margin-top:16px}
    @media(max-width:900px){.grid{grid-template-columns:1fr}.brand-title span{max-width:240px}}
    .card{border:1px solid var(--border);border-radius:var(--radius);background:linear-gradient(180deg,var(--panel2),rgba(255,255,255,.04));box-shadow:var(--shadow);backdrop-filter:blur(10px)}
    .card-inner{padding:16px}
    .h1{font-size:22px;margin:0}
    .sub{margin-top:6px;color:var(--muted);font-size:13px}
    .flash{margin-top:14px;padding:12px 14px;border-radius:14px;border:1px solid var(--border);background:rgba(255,255,255,.06);color:var(--muted)}
    .flash.ok{border-color:rgba(46,229,157,.35);background:rgba(46,229,157,.08);color:rgba(230,255,247,.92)}
    .flash.err{border-color:rgba(255,77,109,.38);background:rgba(255,77,109,.08);color:rgba(255,223,229,.92)}
    .field{display:flex;flex-direction:column;gap:6px}
    label{font-size:12px;color:var(--muted2)}

    input[type=text], input[type=password], textarea, select, input[type=date]{
      border:1px solid var(--border);
      background:rgba(255,255,255,.06);
      color:var(--text);
      padding:12px;border-radius:14px;outline:none;font-size:14px
    }
    textarea{min-height:90px;resize:vertical}

    /* ✅ FIX: Select dropdown white background issue (Windows/Chrome) */
    select{
      color-scheme: dark;
      background-color: rgba(255,255,255,.06);
      color: var(--text);
    }
    select option{
      background: #0f172a;
      color: rgba(255,255,255,.92);
    }
    select option:hover,
    select option:checked{
      background: #1f2a44;
      color: rgba(255,255,255,.95);
    }
    select:focus{
      border-color: rgba(124,92,255,.6);
      box-shadow: 0 0 0 4px rgba(124,92,255,.12);
    }
    input[type="date"]{
      color-scheme: dark;
    }

    .row{display:flex;gap:10px;align-items:center;flex-wrap:wrap}
    .small{font-size:12px;color:var(--muted2)}
    .divider{height:1px;background:var(--border);margin:14px 0}
    .pill{display:inline-flex;align-items:center;gap:6px;padding:6px 10px;border-radius:999px;font-size:12px;border:1px solid var(--border);background:rgba(255,255,255,.06);color:var(--muted)}
    .pill-green{border-color:rgba(46,229,157,.35);background:rgba(46,229,157,.08);color:rgba(230,255,247,.92)}
    .pill-yellow{border-color:rgba(255,204,102,.32);background:rgba(255,204,102,.08);color:rgba(255,244,217,.92)}
    .pill-red{border-color:rgba(255,77,109,.35);background:rgba(255,77,109,.08);color:rgba(255,223,229,.92)}
    .tasks-top{display:flex;align-items:flex-end;justify-content:space-between;gap:10px;flex-wrap:wrap;padding-bottom:10px;border-bottom:1px solid var(--border)}
    .task{display:flex;align-items:flex-start;justify-content:space-between;gap:12px;padding:14px;border-radius:16px;border:1px solid var(--border);background:rgba(255,255,255,.05);margin-top:12px}
    .task-left{display:flex;gap:12px;min-width:0;flex:1}
    .check{width:18px;height:18px;border-radius:6px;border:1px solid var(--border);display:grid;place-items:center;margin-top:3px;background:rgba(255,255,255,.05);flex:0 0 auto}
    .check.done{border-color:rgba(46,229,157,.45);background:rgba(46,229,157,.10)}
    .title{font-weight:800;font-size:14px;word-break:break-word}
    .title.done{text-decoration:line-through;color:rgba(255,255,255,.55)}
    .meta{margin-top:6px;font-size:12px;color:var(--muted2)}
    .task-actions{display:flex;gap:8px;flex-wrap:wrap;justify-content:flex-end}
    .searchbar{display:flex;gap:10px;flex-wrap:wrap;margin-top:12px}
    .footer{margin-top:16px;text-align:center;color:rgba(255,255,255,.35);font-size:12px}
  </style>
</head>
<body>
  <div class="container">
    <div class="nav">
      <div class="brand">
        <div class="logo">
          <svg width="18" height="18" viewBox="0 0 24 24" fill="none">
            <path d="M9 12l2 2 4-5" stroke="white" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"/>
            <path d="M21 12a9 9 0 11-18 0 9 9 0 0118 0z" stroke="white" stroke-width="2" opacity=".9"/>
          </svg>
        </div>
        <div class="brand-title">
          <b>To-Do Workspace</b>
          <span>
            {% if current_user.is_authenticated %}
              Logged in as {{ current_user.username }} • Search, Filter, Priority, Due Dates
            {% else %}
              Professional Flask To-Do app with SQLite
            {% endif %}
          </span>
        </div>
      </div>

      <div class="nav-actions">
        {% if current_user.is_authenticated %}
          <span class="chip">Session Active</span>
          <a class="btn btn-ghost" href="{{ url_for('tasks') }}">Tasks</a>
          <a class="btn btn-danger" href="{{ url_for('logout') }}">Logout</a>
        {% else %}
          <a class="btn btn-ghost" href="{{ url_for('login') }}">Login</a>
          <a class="btn btn-primary" href="{{ url_for('register') }}">Register</a>
        {% endif %}
      </div>
    </div>

    {% with messages = get_flashed_messages(with_categories=true) %}
      {% if messages %}
        {% for category, msg in messages %}
          <div class="flash {{ 'ok' if category=='success' else 'err' }}">{{ msg }}</div>
        {% endfor %}
      {% endif %}
    {% endwith %}

    {{ body|safe }}

    <div class="footer">Single-file Flask project • Extra features enabled</div>
  </div>

  <script>
    (function(){
      const input = document.querySelector('input[name="title"]');
      if(input){ input.focus(); }
    })();
  </script>
</body>
</html>
"""

# ----------------------------
# Pages
# ----------------------------
LOGIN_HTML = """
<div class="grid">
  <div class="card"><div class="card-inner">
    <h1 class="h1">Welcome back</h1>
    <div class="sub">Login to continue managing your tasks.</div>

    <form method="post" style="margin-top:14px;display:flex;flex-direction:column;gap:10px;">
      <div class="field">
        <label>Username</label>
        <input name="username" type="text" placeholder="e.g. ikram" required />
      </div>
      <div class="field">
        <label>Password</label>
        <input name="password" type="password" placeholder="Your password" required />
      </div>

      <div class="row" style="margin-top:6px;">
        <button class="btn btn-primary" type="submit">Login</button>
        <span class="small">No account? <a class="pill" href="{{ url_for('register') }}">Create one</a></span>
      </div>
    </form>
  </div></div>

  <div class="card"><div class="card-inner">
    <h1 class="h1">New Features</h1>
    <div class="sub">Search • Filters • Priority • Due date • Notes</div>
    <div class="divider"></div>
    <div class="row">
      <span class="pill pill-green">Secure passwords</span>
      <span class="pill">Private tasks</span>
      <span class="pill pill-yellow">Sort & Filters</span>
    </div>
  </div></div>
</div>
"""

REGISTER_HTML = """
<div class="grid">
  <div class="card"><div class="card-inner">
    <h1 class="h1">Create account</h1>
    <div class="sub">Start tracking tasks in seconds.</div>

    <form method="post" style="margin-top:14px;display:flex;flex-direction:column;gap:10px;">
      <div class="field">
        <label>Username</label>
        <input name="username" type="text" minlength="3" required />
      </div>
      <div class="field">
        <label>Password</label>
        <input name="password" type="password" minlength="6" required />
      </div>

      <div class="row" style="margin-top:6px;">
        <button class="btn btn-primary" type="submit">Create Account</button>
        <span class="small">Already registered? <a class="pill" href="{{ url_for('login') }}">Login</a></span>
      </div>
    </form>
  </div></div>

  <div class="card"><div class="card-inner">
    <h1 class="h1">Tip</h1>
    <div class="sub">Use a strong password and a unique username.</div>
    <div class="divider"></div>
    <div class="small">Database: SQLite • Driver: Built-in</div>
  </div></div>
</div>
"""

TASKS_HTML = """
<div class="grid">
  <div class="card"><div class="card-inner">

    <div class="tasks-top">
      <div>
        <h1 class="h1">Your Tasks</h1>
        <div class="sub">Search, filter, sort, and manage tasks professionally.</div>
      </div>

      <div class="row">
        <span class="pill {{ 'pill-green' if done_count==total_count and total_count>0 else 'pill-yellow' }}">
          {{ done_count }}/{{ total_count }} done
        </span>

        <form method="post" action="{{ url_for('clear_completed') }}">
          <button class="btn btn-danger" type="submit" onclick="return confirm('Clear all completed tasks?');">
            Clear Completed
          </button>
        </form>
      </div>
    </div>

    <!-- Search + Filter + Sort -->
    <form method="get" action="{{ url_for('tasks') }}">
      <div class="searchbar">
        <input type="text" name="q" value="{{ q }}" placeholder="Search tasks..." />
        <select name="status">
          <option value="all"   {% if status=='all' %}selected{% endif %}>All</option>
          <option value="active"{% if status=='active' %}selected{% endif %}>Active</option>
          <option value="done"  {% if status=='done' %}selected{% endif %}>Completed</option>
        </select>

        <select name="sort">
          <option value="new" {% if sort=='new' %}selected{% endif %}>Newest</option>
          <option value="old" {% if sort=='old' %}selected{% endif %}>Oldest</option>
          <option value="due" {% if sort=='due' %}selected{% endif %}>Due Date</option>
          <option value="pri" {% if sort=='pri' %}selected{% endif %}>Priority</option>
        </select>

        <button class="btn btn-ghost" type="submit">Apply</button>
        <a class="btn btn-ghost" href="{{ url_for('tasks') }}">Reset</a>
      </div>
    </form>

    <!-- Add Task -->
    <div class="divider"></div>
    <form method="post" action="{{ url_for('create_task') }}">
      <div class="row">
        <input name="title" type="text" placeholder="Task title..." required style="flex:1;min-width:220px;" />
        <select name="priority">
          <option>Low</option>
          <option selected>Medium</option>
          <option>High</option>
        </select>
        <input type="date" name="due_date" />
      </div>
      <div class="row" style="margin-top:10px;">
        <textarea name="notes" placeholder="Notes (optional)"></textarea>
      </div>
      <div class="row" style="margin-top:10px;">
        <button class="btn btn-primary" type="submit">Add Task</button>
      </div>
    </form>

    <!-- Tasks list -->
    {% if tasks %}
      {% for t in tasks %}
        <div class="task">
          <div class="task-left">
            <div class="check {{ 'done' if t.is_done else '' }}">
              {% if t.is_done %}
                <svg width="12" height="12" viewBox="0 0 24 24" fill="none">
                  <path d="M20 6L9 17l-5-5" stroke="white" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"/>
                </svg>
              {% endif %}
            </div>

            <div style="min-width:0;">
              <div class="title {{ 'done' if t.is_done else '' }}">{{ t.title }}</div>

              <div class="row" style="margin-top:6px;">
                {% if t.priority == 'High' %}
                  <span class="pill pill-red">High</span>
                {% elif t.priority == 'Medium' %}
                  <span class="pill pill-yellow">Medium</span>
                {% else %}
                  <span class="pill">Low</span>
                {% endif %}

                {% if t.due_date %}
                  <span class="pill">Due: {{ fmt_date(t.due_date) }}</span>
                {% endif %}
              </div>

              {% if t.notes %}
                <div class="meta">📝 {{ t.notes }}</div>
              {% endif %}

              <div class="meta">
                Created: {{ fmt_dt(t.created_at) }}
                {% if t.updated_at %} • Updated: {{ fmt_dt(t.updated_at) }}{% endif %}
              </div>
            </div>
          </div>

          <div class="task-actions">
            <form method="post" action="{{ url_for('toggle_task', task_id=t.id) }}">
              <button class="btn" type="submit">{{ 'Undo' if t.is_done else 'Done' }}</button>
            </form>
            <a class="btn btn-ghost" href="{{ url_for('edit_task', task_id=t.id) }}">Edit</a>
            <form method="post" action="{{ url_for('delete_task', task_id=t.id) }}"
                  onsubmit="return confirm('Delete this task?');">
              <button class="btn btn-danger" type="submit">Delete</button>
            </form>
          </div>
        </div>
      {% endfor %}
    {% else %}
      <div class="small" style="margin-top:14px;">No tasks found. Try adding a new one ✨</div>
    {% endif %}

  </div></div>

  <div class="card"><div class="card-inner">
    <h1 class="h1">Dashboard</h1>
    <div class="sub">Quick overview of your work.</div>
    <div class="divider"></div>

    <div class="row">
      <span class="pill">Total: {{ total_count }}</span>
      <span class="pill pill-green">Done: {{ done_count }}</span>
      <span class="pill pill-yellow">Active: {{ total_count - done_count }}</span>
    </div>

    <div class="divider"></div>
    <div class="small">
      • Use Search to find tasks quickly<br/>
      • Set Due Date to stay on time<br/>
      • Priority helps you focus on important tasks<br/>
    </div>
  </div></div>
</div>
"""

EDIT_TASK_HTML = """
<div class="grid">
  <div class="card"><div class="card-inner">
    <h1 class="h1">Edit Task</h1>
    <div class="sub">Update title, notes, priority and due date.</div>

    <form method="post" style="margin-top:14px;display:flex;flex-direction:column;gap:10px;">
      <div class="field">
        <label>Title</label>
        <input name="title" type="text" value="{{ task.title }}" required />
      </div>

      <div class="field">
        <label>Priority</label>
        <select name="priority">
          <option value="Low" {% if task.priority=='Low' %}selected{% endif %}>Low</option>
          <option value="Medium" {% if task.priority=='Medium' %}selected{% endif %}>Medium</option>
          <option value="High" {% if task.priority=='High' %}selected{% endif %}>High</option>
        </select>
      </div>

      <div class="field">
        <label>Due Date</label>
        <input type="date" name="due_date" value="{{ task.due_date.isoformat() if task.due_date else '' }}" />
      </div>

      <div class="field">
        <label>Notes</label>
        <textarea name="notes" placeholder="Optional notes...">{{ task.notes or '' }}</textarea>
      </div>

      <div class="row">
        <label style="display:flex; gap:10px; align-items:center; cursor:pointer;">
          <input name="is_done" type="checkbox" {% if task.is_done %}checked{% endif %} />
          <span class="small">Mark as completed</span>
        </label>
      </div>

      <div class="row" style="margin-top:6px;">
        <button class="btn btn-primary" type="submit">Save</button>
        <a class="btn btn-ghost" href="{{ url_for('tasks') }}">Cancel</a>
      </div>
    </form>
  </div></div>

  <div class="card"><div class="card-inner">
    <h1 class="h1">Task info</h1>
    <div class="sub">Details for this task.</div>
    <div class="divider"></div>

    <div class="small">
      <b>ID:</b> <span class="muted">{{ task.id }}</span><br/>
      <b>Created:</b> <span class="muted">{{ fmt_dt(task.created_at) }}</span><br/>
      <b>Updated:</b> <span class="muted">{{ fmt_dt(task.updated_at) }}</span><br/>
      <b>Due:</b> <span class="muted">{{ fmt_date(task.due_date) if task.due_date else '-' }}</span><br/>
      <b>Priority:</b> <span class="muted">{{ task.priority }}</span>
    </div>
  </div></div>
</div>
"""


def render_page(body_html: str, **context):
    return render_template_string(
        BASE_HTML,
        body=render_template_string(body_html, **context),
        **context,
    )


# ----------------------------
# Routes
# ----------------------------
@app.get("/")
def home():
    if current_user.is_authenticated:
        return redirect(url_for("tasks"))
    return redirect(url_for("login"))


@app.route("/register", methods=["GET", "POST"])
def register():
    if current_user.is_authenticated:
        return redirect(url_for("tasks"))

    if request.method == "POST":
        username = (request.form.get("username") or "").strip()
        password = request.form.get("password") or ""

        if len(username) < 3:
            flash("Username must be at least 3 characters.", "error")
            return render_page(REGISTER_HTML, title="Register")

        if len(password) < 6:
            flash("Password must be at least 6 characters.", "error")
            return render_page(REGISTER_HTML, title="Register")

        if User.query.filter_by(username=username).first():
            flash("Username already taken. Try another.", "error")
            return render_page(REGISTER_HTML, title="Register")

        user = User(username=username)
        user.set_password(password)
        db.session.add(user)
        db.session.commit()

        flash("Account created! Please login.", "success")
        return redirect(url_for("login"))

    return render_page(REGISTER_HTML, title="Register")


@app.route("/login", methods=["GET", "POST"])
def login():
    if current_user.is_authenticated:
        return redirect(url_for("tasks"))

    if request.method == "POST":
        username = (request.form.get("username") or "").strip()
        password = request.form.get("password") or ""

        user = User.query.filter_by(username=username).first()
        if not user or not user.check_password(password):
            flash("Invalid username or password.", "error")
            return render_page(LOGIN_HTML, title="Login")

        login_user(user)
        flash("Logged in successfully.", "success")
        return redirect(url_for("tasks"))

    return render_page(LOGIN_HTML, title="Login")


@app.get("/logout")
@login_required
def logout():
    logout_user()
    flash("Logged out.", "success")
    return redirect(url_for("login"))


@app.get("/tasks")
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

    return render_page(
        TASKS_HTML,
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


@app.post("/tasks/create")
@login_required
def create_task():
    title = (request.form.get("title") or "").strip()
    notes = (request.form.get("notes") or "").strip() or None
    priority = (request.form.get("priority") or "Low").strip()
    due_date = parse_date(request.form.get("due_date"))

    if not title:
        flash("Task title cannot be empty.", "error")
        return redirect(url_for("tasks"))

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
    return redirect(url_for("tasks"))


@app.post("/tasks/<int:task_id>/toggle")
@login_required
def toggle_task(task_id: int):
    t = Task.query.filter_by(id=task_id, user_id=current_user.id).first()
    if not t:
        flash("Task not found.", "error")
        return redirect(url_for("tasks"))

    t.is_done = not t.is_done
    db.session.commit()

    flash("Task updated.", "success")
    return redirect(url_for("tasks"))


@app.route("/tasks/<int:task_id>/edit", methods=["GET", "POST"])
@login_required
def edit_task(task_id: int):
    t = Task.query.filter_by(id=task_id, user_id=current_user.id).first()
    if not t:
        flash("Task not found.", "error")
        return redirect(url_for("tasks"))

    if request.method == "POST":
        title = (request.form.get("title") or "").strip()
        notes = (request.form.get("notes") or "").strip() or None
        priority = (request.form.get("priority") or "Low").strip()
        due_date = parse_date(request.form.get("due_date"))
        is_done = request.form.get("is_done") == "on"

        if not title:
            flash("Title cannot be empty.", "error")
            return render_page(
                EDIT_TASK_HTML,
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
        return redirect(url_for("tasks"))

    return render_page(
        EDIT_TASK_HTML, title="Edit Task", task=t, fmt_dt=fmt_dt, fmt_date=fmt_date
    )


@app.post("/tasks/<int:task_id>/delete")
@login_required
def delete_task(task_id: int):
    t = Task.query.filter_by(id=task_id, user_id=current_user.id).first()
    if not t:
        flash("Task not found.", "error")
        return redirect(url_for("tasks"))

    db.session.delete(t)
    db.session.commit()

    flash("Task deleted.", "success")
    return redirect(url_for("tasks"))


@app.post("/tasks/clear-completed")
@login_required
def clear_completed():
    Task.query.filter_by(user_id=current_user.id, is_done=True).delete()
    db.session.commit()
    flash("Completed tasks cleared.", "success")
    return redirect(url_for("tasks"))


# ----------------------------
# Create tables & run
# ----------------------------
with app.app_context():
    db.create_all()

if __name__ == "__main__":
    app.run(debug=True)
