import os
from flask import Flask, render_template, request, redirect, url_for, flash, session
from flask_sqlalchemy import SQLAlchemy
from werkzeug.utils import secure_filename

app = Flask(__name__)
app.secret_key = "supersecretkey123"

# DATABASE CONFIGURATION
app.config['SQLALCHEMY_DATABASE_URI'] = 'sqlite:///alo.db'
app.config['SQLALCHEMY_TRACK_MODIFICATIONS'] = False

# UPLOAD FOLDER
UPLOAD_FOLDER = 'static/images'
os.makedirs(UPLOAD_FOLDER, exist_ok=True)
app.config['UPLOAD_FOLDER'] = UPLOAD_FOLDER
ALLOWED_EXTENSIONS = {'png','jpg','jpeg','gif','mp4','mov'}

db = SQLAlchemy(app)

# DATABASE MODELS
class Dress(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    image = db.Column(db.String(200), nullable=False)
    caption = db.Column(db.String(200), nullable=False)

class Order(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(255), nullable=False)
    email = db.Column(db.String(255), nullable=False)
    dress = db.Column(db.String(255), nullable=False)
    quantity = db.Column(db.Integer, nullable=False)

class StyleSubmission(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(255), nullable=False)
    email = db.Column(db.String(255), nullable=False)
    description = db.Column(db.Text, nullable=False)
    file = db.Column(db.String(255), nullable=True)

# --------------------------
# ADMIN CREDENTIALS
# --------------------------
ADMIN_USERNAME = "Adminalo"
ADMIN_PASSWORD = "Yimikalove12@"

# --------------------------
# UTILITY FUNCTIONS
# --------------------------
def allowed_file(filename):
    return '.' in filename and filename.rsplit('.',1)[1].lower() in ALLOWED_EXTENSIONS

# --------------------------
# ROUTES
# --------------------------
@app.route('/')
def index():
    dresses = Dress.query.all()
    return render_template('index.html', dresses=dresses)

@app.route('/gallery')
def gallery():
    dresses = Dress.query.all()
    return render_template('gallery.html', dresses=dresses)

@app.route('/order', methods=['GET','POST'])
def order():
    if request.method=='POST':
        name = request.form.get('name')
        email = request.form.get('email')
        dress = request.form.get('dress')
        quantity = request.form.get('quantity')
        new_order = Order(name=name,email=email,dress=dress,quantity=quantity)
        db.session.add(new_order)
        db.session.commit()
        flash("Order placed successfully!")
        return redirect(url_for('index'))
    dresses = Dress.query.all()
    return render_template('order.html', dresses=dresses)

@app.route('/submit_style', methods=['GET','POST'])
def submit_style():
    if request.method=='POST':
        name = request.form.get('name')
        email = request.form.get('email')
        description = request.form.get('description')
        file = request.files.get('file')
        filename = None
        if file and allowed_file(file.filename):
            filename = secure_filename(file.filename)
            file.save(os.path.join(app.config['UPLOAD_FOLDER'], filename))
        submission = StyleSubmission(name=name,email=email,description=description,file=filename)
        db.session.add(submission)
        db.session.commit()
        flash("Style submitted successfully!")
        return redirect(url_for('index'))
    return render_template('submit_style.html')

# --------------------------
# ADMIN LOGIN & LOGOUT
# --------------------------
@app.route('/login', methods=['GET','POST'])
def login():
    if request.method=='POST':
        username = request.form.get('username')
        password = request.form.get('password')
        if username == ADMIN_USERNAME and password == ADMIN_PASSWORD:
            session['admin'] = True
            flash("Login successful!")
            return redirect(url_for('admin'))
        else:
            flash("Invalid credentials. Please try again.")
            return redirect(url_for('login'))
    return render_template('login.html')

@app.route('/logout')
def logout():
    session.pop('admin', None)
    flash("Logged out successfully.")
    return redirect(url_for('index'))

# --------------------------
# PROTECT ADMIN ROUTES
# --------------------------
@app.before_request
def restrict_admin():
    protected_routes = ['admin', 'upload', 'delete_dress']
    if request.endpoint in protected_routes:
        if not session.get('admin'):
            flash("Please log in as admin to access this page.")
            return redirect(url_for('login'))

# --------------------------
# ADMIN DASHBOARD
# --------------------------
@app.route('/admin')
def admin():
    dresses = Dress.query.all()
    orders = Order.query.all()
    submissions = StyleSubmission.query.all()
    return render_template('admin.html', dresses=dresses, orders=orders, submissions=submissions)

@app.route('/upload', methods=['POST'])
def upload():
    file = request.files.get('file')
    caption = request.form.get('caption')
    if not file or not allowed_file(file.filename):
        flash("Invalid file")
        return redirect(url_for('admin'))
    filename = secure_filename(file.filename)
    file.save(os.path.join(app.config['UPLOAD_FOLDER'], filename))
    new_dress = Dress(image=filename, caption=caption)
    db.session.add(new_dress)
    db.session.commit()
    flash("Upload successful")
    return redirect(url_for('admin'))

@app.route('/delete/<int:id>', methods=['POST'])
def delete_dress(id):
    dress = Dress.query.get_or_404(id)
    file_path = os.path.join(app.config['UPLOAD_FOLDER'], dress.image)
    if os.path.exists(file_path):
        os.remove(file_path)
    db.session.delete(dress)
    db.session.commit()
    flash("Deleted successfully")
    return redirect(url_for('admin'))

# --------------------------
# RUN APP
# --------------------------
if __name__=="__main__":
    with app.app_context():
        db.create_all()
    app.run(debug=True)
