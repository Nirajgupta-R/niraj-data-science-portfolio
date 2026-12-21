
import os
import sqlite3
import time
from datetime import date, timedelta
from functools import wraps

from dotenv import load_dotenv
from flask import (
    Flask,
    render_template,
    redirect,
    url_for,
    flash,
    abort,
    g,
    request,
)
from flask_login import (
    LoginManager,
    UserMixin,
    login_user,
    logout_user,
    login_required,
    current_user,
)
from flask_wtf.csrf import CSRFProtect
from werkzeug.security import (
    generate_password_hash,
    check_password_hash,
)

from forms import RegistrationForm, LoginForm


# =========================================================
# CONFIGURATION
# =========================================================

load_dotenv()

app = Flask(__name__, instance_relative_config=True)

secret_key = os.getenv("SECRET_KEY")

if not secret_key or secret_key == "PASTE_YOUR_GENERATED_SECRET_KEY_HERE":
    raise RuntimeError(
        "Set a real SECRET_KEY in your .env file before starting the app."
    )

app.config.update(
    SECRET_KEY=secret_key,
    SESSION_COOKIE_HTTPONLY=True,
    SESSION_COOKIE_SAMESITE="Lax",
    # Local development uses HTTP. Enable True for HTTPS deployment.
    SESSION_COOKIE_SECURE=False,
)

csrf = CSRFProtect(app)

os.makedirs(app.instance_path, exist_ok=True)
DATABASE = os.path.join(app.instance_path, "portfolio.db")

login_manager = LoginManager()
login_manager.login_view = "login"
login_manager.login_message = "Please sign in to access that page."
login_manager.login_message_category = "warning"
login_manager.init_app(app)


# =========================================================
# PUBLIC PAGE INFORMATION
# =========================================================

PAGES = {
    "about": {
        "title": "About Me",
        "description": "My background, education and career goals.",
        "icon": "user-round",
    },
    "skills": {
        "title": "Technical Skills",
        "description": (
            "Python, SQL, analytics, machine learning and deep learning."
        ),
        "icon": "code-2",
    },
    "projects": {
        "title": "My Projects",
        "description": "Explore my data science and analytics projects.",
        "icon": "folder-kanban",
    },
    "ml-lab": {
        "title": "Interactive ML Lab",
        "description": (
            "A workspace for machine learning experiments and predictions."
        ),
        "icon": "brain-circuit",
    },
    "analytics": {
        "title": "Data Analytics",
        "description": (
            "Sales trends, business metrics and data visualizations."
        ),
        "icon": "chart-no-axes-combined",
    },
    "assistant": {
        "title": "AI Data Assistant",
        "description": "Ask questions about my projects and datasets.",
        "icon": "message-circle",
    },
    "research": {
        "title": "Research & Certifications",
        "description": "Research, training and professional development.",
        "icon": "graduation-cap",
    },
    "contact": {
        "title": "Contact",
        "description": "Connect with me for opportunities and collaboration.",
        "icon": "mail",
    },
}


# =========================================================
# DATABASE CONNECTION
# =========================================================

def get_db():
    if "db" not in g:
        g.db = sqlite3.connect(DATABASE)
        g.db.row_factory = sqlite3.Row
        g.db.execute("PRAGMA foreign_keys = ON")

    return g.db


@app.teardown_appcontext
def close_db(exception=None):
    db = g.pop("db", None)

    if db is not None:
        db.close()


def init_db():
    db = get_db()

    # Users table
    db.execute("""
        CREATE TABLE IF NOT EXISTS users (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT NOT NULL,
            email TEXT NOT NULL UNIQUE COLLATE NOCASE,
            password_hash TEXT NOT NULL,
            role TEXT NOT NULL DEFAULT 'visitor'
                CHECK (role IN ('visitor', 'admin')),
            created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
        )
    """)

    # Contact messages table
    db.execute("""
        CREATE TABLE IF NOT EXISTS contact_messages (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT NOT NULL,
            email TEXT NOT NULL,
            subject TEXT NOT NULL,
            message TEXT NOT NULL,
            created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
        )
    """)

    # Failed login attempts and temporary lockout
    db.execute("""
        CREATE TABLE IF NOT EXISTS login_attempts (
            email TEXT PRIMARY KEY COLLATE NOCASE,
            failed_count INTEGER NOT NULL DEFAULT 0,
            locked_until INTEGER NOT NULL DEFAULT 0
        )
    """)

    db.commit()

    # Create initial admin if configured and not already present
    admin_email = os.getenv("ADMIN_EMAIL", "").strip().lower()
    admin_password = os.getenv("ADMIN_PASSWORD", "")

    if admin_email and admin_password:
        existing = db.execute(
            "SELECT id, role FROM users WHERE email = ?",
            (admin_email,),
        ).fetchone()

        if existing is None:
            db.execute(
                """
                INSERT INTO users (name, email, password_hash, role)
                VALUES (?, ?, ?, ?)
                """,
                (
                    "Portfolio Admin",
                    admin_email,
                    generate_password_hash(admin_password),
                    "admin",
                ),
            )
            db.commit()
            app.logger.info("Initial admin account created.")

        elif existing["role"] != "admin":
            app.logger.warning(
                "ADMIN_EMAIL already belongs to a non-admin account. "
                "It was NOT automatically promoted."
            )


with app.app_context():
    init_db()


# =========================================================
# USER MODEL
# =========================================================

class User(UserMixin):
    def __init__(self, row):
        self.id = str(row["id"])
        self.name = row["name"]
        self.email = row["email"]
        self.role = row["role"]

    @property
    def is_admin(self):
        return self.role == "admin"


def find_user_by_email(email):
    row = get_db().execute(
        "SELECT * FROM users WHERE email = ?",
        (email.strip().lower(),),
    ).fetchone()

    return User(row) if row else None


@login_manager.user_loader
def load_user(user_id):
    row = get_db().execute(
        "SELECT * FROM users WHERE id = ?",
        (user_id,),
    ).fetchone()

    return User(row) if row else None


# =========================================================
# ACCESS CONTROL
# =========================================================

def admin_required(view_function):
    @wraps(view_function)
    @login_required
    def wrapped_view(*args, **kwargs):
        if not current_user.is_admin:
            abort(403)

        return view_function(*args, **kwargs)

    return wrapped_view


@app.route("/sitemap.xml", methods=["GET"])
def sitemap():
    base_url = "https://niraj-data-science-portfolio.onrender.com"

    pages = [f"{base_url}/"]
    pages.extend(f"{base_url}/{page}" for page in PAGES)

    xml = render_template("sitemap.xml", pages=pages)

    return app.response_class(xml, mimetype="application/xml")


@app.route("/robots.txt", methods=["GET"])
def robots_txt():
    content = """User-agent: *
Allow: /

Sitemap: https://niraj-data-science-portfolio.onrender.com/sitemap.xml
"""
    return app.response_class(content, mimetype="text/plain")


# =========================================================
# PUBLIC PORTFOLIO
# =========================================================

@app.route("/")
def home():
    return render_template(
        "dashboard.html",
        page_title="Overview",
        active_page="overview",
    )


@app.route("/<page>")
def section(page):
    if page not in PAGES:
        abort(404)

    return render_template(
        "section.html",
        page_title=PAGES[page]["title"],
        page_data=PAGES[page],
        active_page=page,
    )


# =========================================================
# CONTACT FORM
# =========================================================

@app.route("/contact", methods=["GET", "POST"])
def contact():
    if request.method == "POST":
        name = request.form.get("name", "").strip()
        email = request.form.get("email", "").strip()
        subject = request.form.get("subject", "").strip()
        message = request.form.get("message", "").strip()

        if not all([name, email, subject, message]):
            flash("Please complete all contact form fields.", "warning")
            return redirect(url_for("contact"))

        if (
            len(name) > 100
            or len(email) > 254
            or len(subject) > 150
            or len(message) > 5000
            or "@" not in email
        ):
            flash(
                "Please check the length and format of your details.",
                "danger",
            )
            return redirect(url_for("contact"))

        db = get_db()

        db.execute(
            """
            INSERT INTO contact_messages (name, email, subject, message)
            VALUES (?, ?, ?, ?)
            """,
            (name, email, subject, message),
        )
        db.commit()

        flash("Your message has been sent successfully.", "success")
        return redirect(url_for("contact"))

    return render_template(
        "section.html",
        page_title=PAGES["contact"]["title"],
        page_data=PAGES["contact"],
        active_page="contact",
    )


# =========================================================
# REGISTRATION
# =========================================================

@app.route("/register", methods=["GET", "POST"])
def register():
    if current_user.is_authenticated:
        return redirect(url_for("workspace"))

    form = RegistrationForm()

    if form.validate_on_submit():
        name = form.name.data.strip()
        email = form.email.data.strip().lower()

        if find_user_by_email(email):
            flash(
                "An account with this email already exists. Please sign in.",
                "warning",
            )
            return redirect(url_for("login"))

        db = get_db()

        try:
            cursor = db.execute(
                """
                INSERT INTO users (name, email, password_hash, role)
                VALUES (?, ?, ?, 'visitor')
                """,
                (
                    name,
                    email,
                    generate_password_hash(form.password.data),
                ),
            )
            db.commit()

            row = db.execute(
                "SELECT * FROM users WHERE id = ?",
                (cursor.lastrowid,),
            ).fetchone()

        except sqlite3.IntegrityError:
            db.rollback()
            flash(
                "Unable to create this account. Please try again.",
                "danger",
            )
            return render_template("register.html", form=form)

        login_user(User(row))
        flash("Your account has been created successfully.", "success")
        return redirect(url_for("workspace"))

    return render_template("register.html", form=form)


# =========================================================
# LOGIN WITH TEMPORARY LOCKOUT
# =========================================================

@app.route("/login", methods=["GET", "POST"])
def login():
    if current_user.is_authenticated:
        if current_user.is_admin:
            return redirect(url_for("admin_dashboard"))

        return redirect(url_for("workspace"))

    form = LoginForm()

    if form.validate_on_submit():
        email = form.email.data.strip().lower()
        password = form.password.data
        db = get_db()
        current_time = int(time.time())

        # Check whether this email is temporarily locked.
        attempt = db.execute(
            """
            SELECT failed_count, locked_until
            FROM login_attempts
            WHERE email = ?
            """,
            (email,),
        ).fetchone()

        if attempt and attempt["locked_until"] > current_time:
            remaining_seconds = attempt["locked_until"] - current_time
            remaining_minutes = max(
                1,
                (remaining_seconds + 59) // 60,
            )

            flash(
                "Too many failed login attempts. "
                f"Try again in {remaining_minutes} minute(s).",
                "danger",
            )
            return render_template("login.html", form=form)

        # Clear the counter after a previous lock has expired.
        if attempt and attempt["locked_until"] != 0:
            db.execute(
                "DELETE FROM login_attempts WHERE email = ?",
                (email,),
            )
            db.commit()
            attempt = None

        user = find_user_by_email(email)

        if user:
            row = db.execute(
                "SELECT password_hash FROM users WHERE id = ?",
                (user.id,),
            ).fetchone()
        else:
            row = None

        # Successful login
        if row and check_password_hash(row["password_hash"], password):
            db.execute(
                "DELETE FROM login_attempts WHERE email = ?",
                (email,),
            )
            db.commit()

            login_user(user)
            flash(f"Welcome back, {user.name}!", "success")

            if user.is_admin:
                return redirect(url_for("admin_dashboard"))

            return redirect(url_for("workspace"))

        # Failed login: increment the counter.
        failed_count = (
            attempt["failed_count"] + 1 if attempt else 1
        )

        if failed_count >= 5:
            locked_until = current_time + (15 * 60)

            db.execute(
                """
                INSERT INTO login_attempts
                    (email, failed_count, locked_until)
                VALUES (?, ?, ?)
                ON CONFLICT(email) DO UPDATE SET
                    failed_count = excluded.failed_count,
                    locked_until = excluded.locked_until
                """,
                (email, failed_count, locked_until),
            )
            db.commit()

            flash(
                "Too many failed login attempts. "
                "Login is temporarily locked for 15 minutes.",
                "danger",
            )

        else:
            db.execute(
                """
                INSERT INTO login_attempts
                    (email, failed_count, locked_until)
                VALUES (?, ?, 0)
                ON CONFLICT(email) DO UPDATE SET
                    failed_count = excluded.failed_count,
                    locked_until = 0
                """,
                (email, failed_count),
            )
            db.commit()

            remaining_attempts = 5 - failed_count

            flash(
                "Invalid email or password. "
                f"{remaining_attempts} attempt(s) remaining.",
                "danger",
            )

    return render_template("login.html", form=form)


# =========================================================
# LOGOUT
# =========================================================

@app.route("/logout", methods=["POST"])
@login_required
def logout():
    logout_user()
    flash("You have been signed out.", "success")
    return redirect(url_for("login"))


# =========================================================
# PRIVATE WORKSPACE
# =========================================================

@app.route("/workspace")
@login_required
def workspace():
    return render_template(
        "workspace.html",
        active_page="workspace",
    )


# =========================================================
# ADMIN DASHBOARD
# =========================================================

@app.route("/admin")
@admin_required
def admin_dashboard():
    db = get_db()

    search = request.args.get("q", "").strip()
    role = request.args.get("role", "").strip().lower()

    try:
        page = max(1, int(request.args.get("page", 1)))
    except (TypeError, ValueError):
        page = 1

    per_page = 10

    visitor_count = db.execute(
        "SELECT COUNT(*) AS total FROM users WHERE role = 'visitor'"
    ).fetchone()["total"]

    admin_count = db.execute(
        "SELECT COUNT(*) AS total FROM users WHERE role = 'admin'"
    ).fetchone()["total"]

    # User search and role filter
    conditions = []
    params = []

    if search:
        conditions.append("(name LIKE ? OR email LIKE ?)")
        params.extend([f"%{search}%", f"%{search}%"])

    if role in ("visitor", "admin"):
        conditions.append("role = ?")
        params.append(role)

    where_sql = (
        " WHERE " + " AND ".join(conditions)
        if conditions
        else ""
    )

    total_users = db.execute(
        "SELECT COUNT(*) AS total FROM users" + where_sql,
        params,
    ).fetchone()["total"]

    total_pages = max(1, (total_users + per_page - 1) // per_page)
    page = min(page, total_pages)
    offset = (page - 1) * per_page

    recent_users = db.execute(
        """
        SELECT id, name, email, role, created_at
        FROM users
        """
        + where_sql
        + " ORDER BY id DESC LIMIT ? OFFSET ?",
        params + [per_page, offset],
    ).fetchall()

    # Contact inbox
    contact_messages = db.execute(
        """
        SELECT id, name, email, subject, message, created_at
        FROM contact_messages
        ORDER BY id DESC
        LIMIT 10
        """
    ).fetchall()

    message_count = db.execute(
        "SELECT COUNT(*) AS total FROM contact_messages"
    ).fetchone()["total"]

    # Login security summary
    current_time = int(time.time())

    security_summary = db.execute(
        """
        SELECT
            COALESCE(SUM(failed_count), 0) AS total_failed_attempts,
            COALESCE(SUM(
                CASE
                    WHEN locked_until > ? THEN 1
                    ELSE 0
                END
            ), 0) AS currently_locked
        FROM login_attempts
        """,
        (current_time,),
    ).fetchone()

    # Login security table
    security_attempts = db.execute(
        """
        SELECT
            email,
            failed_count,
            locked_until,
            CASE
                WHEN locked_until > ? THEN 1
                ELSE 0
            END AS is_locked,
            CASE
                WHEN locked_until > ?
                THEN datetime(
                    locked_until,
                    'unixepoch',
                    'localtime'
                )
                ELSE NULL
            END AS lock_expires_at
        FROM login_attempts
        WHERE failed_count > 0
        ORDER BY locked_until DESC, failed_count DESC
        LIMIT 20
        """,
        (current_time, current_time),
    ).fetchall()

    # Analytics: total registered accounts
    total_accounts = db.execute(
        "SELECT COUNT(*) AS total FROM users"
    ).fetchone()["total"]

    # Registrations in the last seven days
    registration_rows = db.execute(
        """
        SELECT
            date(created_at) AS day,
            COUNT(*) AS total
        FROM users
        WHERE date(created_at) >= date('now', '-6 days')
          AND date(created_at) <= date('now')
        GROUP BY date(created_at)
        ORDER BY day
        """
    ).fetchall()

    registration_data = {
        row["day"]: row["total"]
        for row in registration_rows
    }

    today = date.today()
    analytics_labels = []
    registration_counts = []
    message_counts = []

    for days_ago in range(6, -1, -1):
        current_day = today - timedelta(days=days_ago)
        day_key = current_day.isoformat()

        analytics_labels.append(current_day.strftime("%d %b"))
        registration_counts.append(
            registration_data.get(day_key, 0)
        )

        daily_messages = db.execute(
            """
            SELECT COUNT(*) AS total
            FROM contact_messages
            WHERE date(created_at) = ?
            """,
            (day_key,),
        ).fetchone()["total"]

        message_counts.append(daily_messages)

    return render_template(
        "admin.html",
        active_page="admin",
        visitor_count=visitor_count,
        admin_count=admin_count,
        recent_users=recent_users,
        search=search,
        role_filter=role,
        page=page,
        total_pages=total_pages,
        total_users=total_users,
        contact_messages=contact_messages,
        message_count=message_count,
        security_summary=security_summary,
        security_attempts=security_attempts,
        total_accounts=total_accounts,
        analytics_labels=analytics_labels,
        registration_counts=registration_counts,
        message_counts=message_counts,
    )


# =========================================================
# DELETE VISITOR ACCOUNT
# =========================================================

@app.route("/admin/users/<int:user_id>/delete", methods=["POST"])
@admin_required
def delete_user(user_id):
    db = get_db()

    user = db.execute(
        "SELECT id, name, role FROM users WHERE id = ?",
        (user_id,),
    ).fetchone()

    if user is None:
        flash("User not found.", "warning")
        return redirect(url_for("admin_dashboard"))

    if user["role"] != "visitor":
        flash(
            "Only visitor accounts can be deleted here.",
            "danger",
        )
        return redirect(url_for("admin_dashboard"))

    db.execute(
        "DELETE FROM users WHERE id = ? AND role = 'visitor'",
        (user_id,),
    )
    db.commit()

    flash(
        f"Visitor account '{user['name']}' deleted.",
        "success",
    )
    return redirect(url_for("admin_dashboard"))


# =========================================================
# DELETE CONTACT MESSAGE
# =========================================================

@app.route(
    "/admin/messages/<int:message_id>/delete",
    methods=["POST"],
)
@admin_required
def delete_message(message_id):
    db = get_db()

    message = db.execute(
        "SELECT id FROM contact_messages WHERE id = ?",
        (message_id,),
    ).fetchone()

    if message is None:
        flash("Message not found.", "warning")
    else:
        db.execute(
            "DELETE FROM contact_messages WHERE id = ?",
            (message_id,),
        )
        db.commit()
        flash(
            "Contact message deleted successfully.",
            "success",
        )

    return redirect(url_for("admin_dashboard"))


# =========================================================
# ERROR PAGES
# =========================================================

@app.errorhandler(403)
def forbidden(error):
    return render_template(
        "section.html",
        page_title="Access Denied",
        page_data={
            "title": "Access Denied",
            "description": (
                "This page is restricted to authorized administrators."
            ),
            "icon": "shield-alert",
        },
        active_page="",
    ), 403


@app.errorhandler(404)
def not_found(error):
    return render_template(
        "section.html",
        page_title="Page Not Found",
        page_data={
            "title": "Page Not Found",
            "description": "The page you requested does not exist.",
            "icon": "circle-alert",
        },
        active_page="",
    ), 404


# =========================================================
# RUN APPLICATION
# =========================================================

if __name__ == "__main__":
    app.run(debug=True)







