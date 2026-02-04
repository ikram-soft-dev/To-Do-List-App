# 📝 Flask To-Do List Web Application

A **professional Flask To-Do List web application** with a modern frontend UI + backend logic.  
It includes **Authentication (Register/Login/Logout)** and **Task CRUD** with extra features like **Search, Filter, Sort, Priority, Due Date, Notes**, and **Clear Completed**.

---

## ✅ Features

### 🔐 Authentication
- Register new users
- Login / Logout using sessions (Flask-Login)
- Secure password hashing (Werkzeug)

### ✅ Task Management (CRUD)
- Create tasks
- View tasks
- Update tasks (Edit)
- Delete tasks
- Mark tasks Done / Undo

### ⭐ Extra Functionality
- Search tasks by **Title** and **Notes**
- Filter tasks: **All / Active / Completed**
- Sort tasks: **Newest / Oldest / Due Date / Priority**
- Priority levels: **Low / Medium / High**
- Optional **Due Date**
- Optional **Notes**
- Clear all completed tasks
- Dashboard counters (Total / Done / Active)

### 🎨 Professional Frontend UI
- Clean and responsive dark UI
- Modern layout and buttons
- Fixed dropdown issue on Windows/Chrome (`select` options visible)

---

## 🧰 Tech Stack

- Python 3.8+
- Flask
- Flask-SQLAlchemy
- Flask-Login
- SQLite (for development)
- Jinja2 Templates
- CSS3 with modern styling

---

## 📁 Project Structure

```
T0 DO LIST APP/
├── app/
│   ├── __init__.py          # Application factory
│   ├── models.py            # Database models
│   ├── routes.py            # Application routes
│   ├── utils.py             # Helper functions
│   ├── static/
│   │   └── css/
│   │       └── style.css    # Main stylesheet
│   └── templates/
│       ├── base.html        # Base template
│       ├── login.html       # Login page
│       ├── register.html    # Registration page
│       ├── tasks.html       # Main tasks page
│       └── edit_task.html   # Edit task page
├── instance/
│   └── todo_app.db         # SQLite database
├── run.py                  # Application runner
├── requirements.txt        # Dependencies
└── README.md              # This file
```

---

## 📦 Installation

### 1) Create Virtual Environment (Recommended)

```bash
python -m venv venv

# Activate virtual environment
# Windows:
venv\Scripts\activate
# macOS/Linux:
source venv/bin/activate
```

### 2) Install Dependencies

```bash
pip install -r requirements.txt
```

### 3) Run the Application

```bash
python run.py
```

The application will be available at: **http://127.0.0.1:5000**

---

## 🚀 Usage

1. **Register** a new account or **Login** with existing credentials
2. **Add tasks** with title, priority, due date, and notes
3. **Search** tasks by title or notes content
4. **Filter** by status (All/Active/Completed)
5. **Sort** by newest, oldest, due date, or priority
6. **Edit** tasks to update details
7. **Mark** tasks as done/undone
8. **Delete** individual tasks
9. **Clear** all completed tasks at once

---

## 🔧 Configuration

### Environment Variables

- `SECRET_KEY`: Flask secret key (default: "dev-secret-change-me")
- `DATABASE_URL`: Database connection string (default: SQLite)

### Database

The application uses SQLite by default, which creates a `todo_app.db` file in the `instance/` directory. No additional database setup required.

---

## 🎨 Features Showcase

- **Modern Dark UI** with gradient backgrounds
- **Responsive Design** that works on all devices
- **Professional Typography** and spacing
- **Smooth Animations** and hover effects
- **Accessible Forms** with proper labels
- **Flash Messages** for user feedback
- **Session Management** with Flask-Login
- **Secure Password Hashing** with Werkzeug

---

## 🛠️ Development

### Project Structure Explained

- **`app/__init__.py`**: Application factory pattern for creating Flask app
- **`app/models.py`**: SQLAlchemy database models (User, Task)
- **`app/routes.py`**: All application routes and view functions
- **`app/utils.py`**: Helper functions for date formatting and queries
- **`app/templates/`**: Jinja2 HTML templates
- **`app/static/css/`**: CSS stylesheets
- **`run.py`**: Main application runner

### Adding New Features

1. Add new routes in `app/routes.py`
2. Create corresponding templates in `app/templates/`
3. Update models in `app/models.py` if needed
4. Add utility functions in `app/utils.py`

---

## 📝 License

This project is open source and available under the MIT License.

---

## 🤝 Contributing

1. Fork the repository
2. Create a feature branch
3. Make your changes
4. Test thoroughly
5. Submit a pull request

---

**Built with ❤️ using Flask and modern web technologies**