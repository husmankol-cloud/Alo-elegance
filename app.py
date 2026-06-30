from flask import Flask, render_template, request, redirect, url_for, flash, session
import sqlite3
import os
from functools import wraps
from werkzeug.utils import secure_filename
from dotenv import load_dotenv

load_dotenv()

app = Flask(__name__)
app.secret_key = os.environ.get("SECRET_KEY")

UPLOAD_FOLDER = os.path.join(app.root_path, "static", "images")
app.config["UPLOAD_FOLDER"] = UPLOAD_FOLDER
app.config["MAX_CONTENT_LENGTH"] = 20 * 1024 * 1024

ADMIN_USERNAME = os.environ.get("ADMIN_USERNAME")
ADMIN_PASSWORD = os.environ.get("ADMIN_PASSWORD")

DB_PATH = os.path.join(app.root_path, "instance", "alo_elegance.db")

ALLOWED_EXTENSIONS = {"jpg", "jpeg", "png", "gif", "mp4", "mov"}


def allowed_file(filename):
    return "." in filename and filename.rsplit(".", 1)[1].lower() in ALLOWED_EXTENSIONS


def get_db():
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    return conn


def init_db():
    os.makedirs(os.path.dirname(DB_PATH), exist_ok=True)
    conn = get_db()
    c = conn.cursor()
    c.execute("CREATE TABLE IF NOT EXISTS dresses (id INTEGER PRIMARY KEY AUTOINCREMENT, caption TEXT NOT NULL, image TEXT NOT NULL)")
    c.execute("CREATE TABLE IF NOT EXISTS orders (id INTEGER PRIMARY KEY AUTOINCREMENT, name TEXT NOT NULL, email TEXT NOT NULL, dress TEXT NOT NULL, quantity INTEGER NOT NULL)")
    c.execute("CREATE TABLE IF NOT EXISTS submissions (id INTEGER PRIMARY KEY AUTOINCREMENT, name TEXT NOT NULL, email TEXT NOT NULL, description TEXT NOT NULL, file TEXT)")
    conn.commit()
    conn.close()


def login_required(f):
    @wraps(f)
    def decorated_function(*args, **kwargs):
        if not session.get("logged_in"):
            flash("Please log in to access the admin dashboard.")
            return redirect(url_for("login"))
        return f(*args, **kwargs)
    return decorated_function


@app.route("/")
def index():
    conn = get_db()
    dresses = conn.execute("SELECT * FROM dresses ORDER BY id DESC").fetchall()
    conn.close()
    return render_template("index.html", dresses=dresses)


@app.route("/gallery")
def gallery():
    conn = get_db()
    dresses = conn.execute("SELECT * FROM dresses ORDER BY id DESC").fetchall()
    conn.close()
    return render_template("gallery.html", dresses=dresses)


@app.route("/dress/<int:dress_id>")
def dress_detail(dress_id):
    conn = get_db()
    dress = conn.execute("SELECT * FROM dresses WHERE id = ?", (dress_id,)).fetchone()
    conn.close()
    if dress is None:
        flash("Dress not found.")
        return redirect(url_for("gallery"))
    return render_template("dress.html", dress=dress)


@app.route("/order", methods=["GET", "POST"])
def order():
    conn = get_db()
    if request.method == "POST":
        name = request.form.get("name", "").strip()
        email = request.form.get("email", "").strip()
        dress_choice = request.form.get("dress", "").strip()
        quantity = request.form.get("quantity", "").strip()

        if not name or not email or not dress_choice or not quantity:
            flash("Please fill in all fields.")
            conn.close()
            return redirect(url_for("order"))

        if "@" not in email or "." not in email:
            flash("Please enter a valid email address.")
            conn.close()
            return redirect(url_for("order"))

        if not quantity.isdigit() or int(quantity) < 1:
            flash("Quantity must be a number of at least 1.")
            conn.close()
            return redirect(url_for("order"))

        conn.execute("INSERT INTO orders (name, email, dress, quantity) VALUES (?, ?, ?, ?)", (name, email, dress_choice, quantity))
        conn.commit()
        conn.close()
        flash(f"Thank you {name}! Your order for '{dress_choice}' has been received.")
        return redirect(url_for("order"))

    dresses = conn.execute("SELECT * FROM dresses ORDER BY id DESC").fetchall()
    conn.close()
    return render_template("order.html", dresses=dresses)


@app.route("/submit-style", methods=["GET", "POST"])
def submit_style():
    if request.method == "POST":
        name = request.form.get("name", "").strip()
        email = request.form.get("email", "").strip()
        description = request.form.get("description", "").strip()
        file = request.files.get("file")

        if not name or not email or not description:
            flash("Please fill in your name, email and description.")
            return redirect(url_for("submit_style"))

        if "@" not in email or "." not in email:
            flash("Please enter a valid email address.")
            return redirect(url_for("submit_style"))

        filename = None
        if file and file.filename != "":
            if not allowed_file(file.filename):
                flash("Only image and video files are allowed (jpg, png, mp4, mov).")
                return redirect(url_for("submit_style"))
            filename = secure_filename(file.filename)
            file.save(os.path.join(app.config["UPLOAD_FOLDER"], filename))

        conn = get_db()
        conn.execute("INSERT INTO submissions (name, email, description, file) VALUES (?, ?, ?, ?)", (name, email, description, filename))
        conn.commit()
        conn.close()

        flash(f"Thanks {name}! Your style submission has been received.")
        return redirect(url_for("submit_style"))

    return render_template("submit_style.html")


@app.route("/login", methods=["GET", "POST"])
def login():
    if session.get("logged_in"):
        return redirect(url_for("admin"))
    if request.method == "POST":
        username = request.form.get("username")
        password = request.form.get("password")
        if username == ADMIN_USERNAME and password == ADMIN_PASSWORD:
            session["logged_in"] = True
            flash(f"Welcome back, {username}!")
            return redirect(url_for("admin"))
        else:
            flash("Wrong username or password.")
    return render_template("login.html")


@app.route("/logout")
def logout():
    session.clear()
    flash("You have been logged out.")
    return redirect(url_for("login"))


@app.route("/admin")
@login_required
def admin():
    conn = get_db()
    dresses = conn.execute("SELECT * FROM dresses ORDER BY id DESC").fetchall()
    orders = conn.execute("SELECT * FROM orders ORDER BY id DESC").fetchall()
    submissions = conn.execute("SELECT * FROM submissions ORDER BY id DESC").fetchall()
    conn.close()
    return render_template("admin.html", dresses=dresses, orders=orders, submissions=submissions)


@app.route("/upload", methods=["POST"])
@login_required
def upload():
    file = request.files.get("file")
    caption = request.form.get("caption", "").strip()

    if not file or file.filename == "":
        flash("No file selected.")
        return redirect(url_for("admin"))

    if not caption:
        flash("Please enter a caption.")
        return redirect(url_for("admin"))

    if not allowed_file(file.filename):
        flash("Only image and video files are allowed (jpg, png, mp4, mov).")
        return redirect(url_for("admin"))

    filename = secure_filename(file.filename)
    file.save(os.path.join(app.config["UPLOAD_FOLDER"], filename))

    conn = get_db()
    conn.execute("INSERT INTO dresses (caption, image) VALUES (?, ?)", (caption, filename))
    conn.commit()
    conn.close()

    flash(f"'{caption}' uploaded successfully!")
    return redirect(url_for("admin"))


@app.route("/delete/<int:id>", methods=["POST"])
@login_required
def delete_dress(id):
    conn = get_db()
    dress = conn.execute("SELECT * FROM dresses WHERE id = ?", (id,)).fetchone()
    if dress:
        file_path = os.path.join(app.config["UPLOAD_FOLDER"], dress["image"])
        if os.path.exists(file_path):
            os.remove(file_path)
        conn.execute("DELETE FROM dresses WHERE id = ?", (id,))
        conn.commit()
        flash(f"'{dress['caption']}' deleted.")
    conn.close()
    return redirect(url_for("admin"))


@app.errorhandler(413)
def file_too_large(e):
    flash("File is too large. Maximum size is 20MB.")
    return redirect(request.referrer or url_for("index"))


if __name__ == "__main__":
    init_db()
    app.run(host="0.0.0.0", port=5000, debug=True)
