import os
import uuid
from functools import wraps
from datetime import datetime, timezone
from werkzeug.utils import secure_filename
from flask import Flask, flash, redirect, render_template, request, session, url_for
from flask_wtf.csrf import CSRFProtect
from supabase import create_client, Client

SUPABASE_URL = os.environ.get("SUPABASE_URL", "").strip()
SUPABASE_SERVICE_ROLE_KEY = os.environ.get("SUPABASE_SERVICE_ROLE_KEY", "").strip()
SUPABASE_BUCKET = os.environ.get("SUPABASE_BUCKET", "student-documents").strip()
ADMIN_USERNAME = os.environ.get("ADMIN_USERNAME", "admin")
ADMIN_PASSWORD = os.environ.get("ADMIN_PASSWORD", "")
SECRET_KEY = os.environ.get("SECRET_KEY", "")

app = Flask(__name__)
app.config.update(
    SECRET_KEY=SECRET_KEY or "development-only-change-this",
    SESSION_COOKIE_HTTPONLY=True,
    SESSION_COOKIE_SAMESITE="Lax",
    SESSION_COOKIE_SECURE=os.environ.get("COOKIE_SECURE", "true").lower() == "true",
    MAX_CONTENT_LENGTH=10 * 1024 * 1024,
)
csrf = CSRFProtect(app)

supabase: Client | None = None
if SUPABASE_URL and SUPABASE_SERVICE_ROLE_KEY:
    supabase = create_client(SUPABASE_URL, SUPABASE_SERVICE_ROLE_KEY)


def login_required(view):
    @wraps(view)
    def wrapped(*args, **kwargs):
        if not session.get("logged_in"):
            return redirect(url_for("login", next=request.path))
        return view(*args, **kwargs)
    return wrapped


@app.after_request
def security_headers(response):
    response.headers["X-Content-Type-Options"] = "nosniff"
    response.headers["X-Frame-Options"] = "DENY"
    response.headers["Referrer-Policy"] = "strict-origin-when-cross-origin"
    response.headers["Content-Security-Policy"] = (
        "default-src 'self'; style-src 'self' https://fonts.googleapis.com; "
        "font-src 'self' https://fonts.gstatic.com; img-src 'self' data:; "
        "form-action 'self'; frame-ancestors 'none'"
    )
    return response


def require_supabase():
    if supabase is None:
        raise RuntimeError("Supabase is not configured. Set SUPABASE_URL and SUPABASE_SERVICE_ROLE_KEY.")


@app.route("/")
def index():
    if not session.get("logged_in"):
        return redirect(url_for("login"))
    students = []
    uploads = []
    try:
        require_supabase()
        result = supabase.table("students").select("*").order("id", desc=True).execute()
        students = result.data or []
        upload_result = supabase.table("uploads").select("*").order("id", desc=True).limit(5).execute()
        uploads = upload_result.data or []
        storage_ready = True
    except Exception:
        app.logger.exception("Could not load dashboard data from Supabase")
        flash("Could not load Supabase data. Check your Supabase configuration and SQL setup.", "error")
        storage_ready = False
    return render_template(
        "index.html",
        students=students,
        upload_count=len(uploads),
        uploads=uploads,
        s3_configured=storage_ready and bool(supabase),
        bucket=SUPABASE_BUCKET,
    )


@app.route("/login", methods=["GET", "POST"])
def login():
    if request.method == "POST":
        username = request.form.get("username", "")
        password = request.form.get("password", "")
        if ADMIN_PASSWORD and username == ADMIN_USERNAME and password == ADMIN_PASSWORD:
            session.clear()
            session["logged_in"] = True
            return redirect(url_for("index"))
        flash("Login failed. Check your credentials and server configuration.", "error")
    return render_template("login.html")


@app.post("/logout")
@login_required
def logout():
    session.clear()
    return redirect(url_for("login"))


@app.post("/students")
@login_required
def add_student():
    name = request.form.get("name", "").strip()
    email = request.form.get("email", "").strip()
    course = request.form.get("course", "").strip()
    if not all([name, email, course]):
        flash("Please complete all student fields.", "error")
    elif len(name) > 100 or len(email) > 150 or len(course) > 100:
        flash("One or more fields are too long.", "error")
    else:
        try:
            require_supabase()
            supabase.table("students").insert({
                "name": name, "email": email, "course": course
            }).execute()
            flash("Student added successfully.", "success")
        except Exception:
            app.logger.exception("Student insert failed")
            flash("Could not save student. Check the Supabase table setup.", "error")
    return redirect(url_for("index"))


@app.post("/students/<int:student_id>/delete")
@login_required
def delete_student(student_id):
    try:
        require_supabase()
        supabase.table("students").delete().eq("id", student_id).execute()
        flash("Student record deleted.", "success")
    except Exception:
        app.logger.exception("Student delete failed")
        flash("Could not delete student record.", "error")
    return redirect(url_for("index"))


@app.post("/upload")
@login_required
def upload_file():
    uploaded = request.files.get("file")
    if not uploaded or not uploaded.filename:
        flash("Choose a file to upload.", "error")
        return redirect(url_for("index"))
    try:
        require_supabase()
        original_name = secure_filename(uploaded.filename)
        object_name = f"{uuid.uuid4().hex}_{original_name}"
        file_bytes = uploaded.read()
        supabase.storage.from_(SUPABASE_BUCKET).upload(
            path=object_name,
            file=file_bytes,
            file_options={"content-type": uploaded.mimetype or "application/octet-stream", "upsert": "false"},
        )
        supabase.table("uploads").insert({
            "filename": original_name,
            "storage_path": object_name,
            "uploaded_at": datetime.now(timezone.utc).isoformat(),
        }).execute()
        flash("File uploaded to Supabase Storage successfully.", "success")
    except Exception:
        app.logger.exception("Supabase Storage upload failed")
        flash("Upload failed. Check the bucket name, storage setup and server key.", "error")
    return redirect(url_for("index"))


@app.get("/health")
def health():
    return {"status": "ok", "supabase_configured": supabase is not None}, 200


@app.context_processor
def inject_globals():
    return {"recent_uploads": []}


if __name__ == "__main__":
    app.run(host="127.0.0.1", port=5000, debug=False)
