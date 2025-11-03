import os
<<<<<<< HEAD
import re
from flask import Flask, render_template, request, redirect, url_for, flash, send_from_directory
import mysql.connector
from mysql.connector import Error
from werkzeug.utils import secure_filename
import PyPDF2
import docx2txt
import spacy
from config import DB_HOST, DB_PORT, DB_USER, DB_PASSWORD, DB_NAME, UPLOAD_FOLDER, ALLOWED_EXTENSIONS, SECRET_KEY

# Ensure upload folder exists
os.makedirs(UPLOAD_FOLDER, exist_ok=True)

nlp = None
try:
    nlp = spacy.load("en_core_web_sm")
except Exception:
    # spaCy model might not be present in some containers; app still works with keyword matching
    nlp = None

app = Flask(__name__, static_folder="static", template_folder="templates")
app.config['UPLOAD_FOLDER'] = UPLOAD_FOLDER
app.secret_key = SECRET_KEY

DB_CONFIG = {
    'host': DB_HOST,
    'port': DB_PORT,
    'user': DB_USER,
    'password': DB_PASSWORD,
    'database': DB_NAME
}

def get_db_connection():
    return mysql.connector.connect(**DB_CONFIG)

def allowed_file(filename):
    return '.' in filename and filename.rsplit('.', 1)[1].lower() in ALLOWED_EXTENSIONS

def extract_text(path):
    ext = path.rsplit('.', 1)[1].lower()
    text = ""
    try:
        if ext == 'pdf':
            with open(path, 'rb') as f:
                reader = PyPDF2.PdfReader(f)
                for p in reader.pages:
                    text += p.extract_text() or ""
        elif ext == 'docx':
            text = docx2txt.process(path) or ""
    except Exception as e:
        print("Error extracting:", e)
    return text

def load_skills_list():
    skills_file = os.path.join(os.path.dirname(__file__), 'skills.txt')
    if not os.path.exists(skills_file):
        return []
    with open(skills_file, 'r', encoding='utf-8') as f:
        return [line.strip().lower() for line in f if line.strip()]

SKILLS_LIST = load_skills_list()

def extract_skills_from_text(text):
    text_low = text.lower()
    found = set()
    for skill in SKILLS_LIST:
        pattern = r'\b' + re.escape(skill) + r'\b'
        if re.search(pattern, text_low):
            found.add(skill)
    return sorted(list(found))

def extract_experience_years(text):
    matches = re.findall(r'(\d+(\.\d+)?)\s*(?:years|yrs|year)', text.lower())
    if matches:
        try:
            nums = [float(m[0]) for m in matches]
            return max(nums)
        except:
            pass
    return 0.0

def compute_score(candidate_skills, candidate_exp, required_skills):
    if not required_skills:
        skill_score = 0
    else:
        req = [s.strip().lower() for s in required_skills.split(',') if s.strip()]
        matched = [s for s in req if s in candidate_skills]
        skill_score = (len(matched) / max(1, len(req))) * 100
    exp_weight = min(candidate_exp * 2, 20)
    final = skill_score * 0.8 + exp_weight * 0.2
    return round(final, 2)

@app.route('/')
def index():
    conn = get_db_connection()
    cur = conn.cursor(dictionary=True)
    cur.execute("SELECT id, role FROM job_roles")
    roles = cur.fetchall()
    cur.close()
    conn.close()
    return render_template('index.html', roles=roles)

@app.route('/upload', methods=['GET','POST'])
def upload():
    if request.method == 'POST':
        name = request.form.get('name', '').strip()
        email = request.form.get('email', '').strip()
        role_id = request.form.get('role')
        file = request.files.get('resume')
        if not name or not email or not role_id or not file:
            flash("Please provide name, email, role and upload resume.")
            return redirect(request.url)
        if not allowed_file(file.filename):
            flash("Only PDF or DOCX files allowed.")
            return redirect(request.url)
        # Get role details
        conn = get_db_connection()
        cur = conn.cursor(dictionary=True)
        cur.execute("SELECT role, required_skills FROM job_roles WHERE id = %s", (role_id,))
        row = cur.fetchone()
        cur.close()
        conn.close()
        if not row:
            flash("Selected job role not found.")
            return redirect(request.url)
        applied_role = row['role']
        required_skills = row['required_skills']

        filename = secure_filename(file.filename)
        save_path = os.path.join(app.config['UPLOAD_FOLDER'], filename)
        base, ext = os.path.splitext(filename)
        counter = 1
        while os.path.exists(save_path):
            filename = f"{base}_{counter}{ext}"
            save_path = os.path.join(app.config['UPLOAD_FOLDER'], filename)
            counter += 1
        file.save(save_path)

        text = extract_text(save_path)
        skills = extract_skills_from_text(text)
        exp = extract_experience_years(text)
        score = compute_score(skills, exp, required_skills)

        conn = get_db_connection()
        cur = conn.cursor()
        sql = """INSERT INTO candidates (name, email, skills, experience_years, resume_score, resume_file, applied_role)
        VALUES (%s,%s,%s,%s,%s,%s,%s)"""
        cur.execute(sql, (name, email, ','.join(skills), exp, score, filename, applied_role))
        conn.commit()
        cur.close()
        conn.close()

        return render_template('success.html', name=name, score=score)
    else:
        conn = get_db_connection()
        cur = conn.cursor(dictionary=True)
        cur.execute("SELECT id, role FROM job_roles")
        roles = cur.fetchall()
        cur.close()
        conn.close()
        return render_template('upload.html', roles=roles)

@app.route('/admin', methods=['GET','POST'])
def admin_login():
    if request.method == 'POST':
        user = request.form.get('username')
        pwd = request.form.get('password')
        if user == 'admin' and pwd == 'admin123':
            return redirect(url_for('dashboard'))
        else:
            flash("Invalid credentials.")
            return redirect(request.url)
    return render_template('admin_login.html')

@app.route('/dashboard')
def dashboard():
    conn = get_db_connection()
    cur = conn.cursor(dictionary=True)
    cur.execute("SELECT COUNT(*) as total FROM candidates")
    total = cur.fetchone()['total']
    cur.execute("SELECT COUNT(*) as shortlisted FROM candidates WHERE status='Shortlisted'")
    shortlisted = cur.fetchone()['shortlisted']
    cur.execute("SELECT COUNT(*) as pending FROM candidates WHERE status='Pending'")
    pending = cur.fetchone()['pending']
    cur.execute("SELECT COUNT(*) as rejected FROM candidates WHERE status='Rejected'")
    rejected = cur.fetchone()['rejected']
    cur.execute("SELECT * FROM candidates ORDER BY resume_score DESC, created_at DESC")
    candidates = cur.fetchall()
    cur.close()
    conn.close()
    return render_template('admin_dashboard.html', total=total, shortlisted=shortlisted,
                           pending=pending, rejected=rejected, candidates=candidates)

@app.route('/candidate/<int:cand_id>')
def candidate_view(cand_id):
    conn = get_db_connection()
    cur = conn.cursor(dictionary=True)
    cur.execute("SELECT * FROM candidates WHERE id=%s", (cand_id,))
    cand = cur.fetchone()
    cur.close()
    conn.close()
    if not cand:
        flash("Candidate not found")
        return redirect(url_for('dashboard'))
    return render_template('view_candidate.html', c=cand)

@app.route('/download/<filename>')
def download_resume(filename):
    return send_from_directory(app.config['UPLOAD_FOLDER'], filename, as_attachment=True)

@app.route('/action/<int:cand_id>/<action>')
def candidate_action(cand_id, action):
    if action not in ('Shortlist','Reject','Pending'):
        flash("Invalid action.")
        return redirect(url_for('dashboard'))
    status = 'Shortlisted' if action == 'Shortlist' else ('Rejected' if action == 'Reject' else 'Pending')
    conn = get_db_connection()
    cur = conn.cursor()
    cur.execute("UPDATE candidates SET status=%s WHERE id=%s", (status, cand_id))
    conn.commit()
    cur.close()
    conn.close()
    return redirect(url_for('dashboard'))

if __name__ == '__main__':
    app.run(host='0.0.0.0', port=5000, debug=True)
    
=======
from flask import Flask, render_template, request, redirect, url_for, jsonify
from flask_mysqldb import MySQL

app = Flask(__name__)

# Configure MySQL from environment variables
app.config['MYSQL_HOST'] = os.environ.get('MYSQL_HOST', 'localhost')
app.config['MYSQL_USER'] = os.environ.get('MYSQL_USER', 'default_user')
app.config['MYSQL_PASSWORD'] = os.environ.get('MYSQL_PASSWORD', 'default_password')
app.config['MYSQL_DB'] = os.environ.get('MYSQL_DB', 'default_db')

# Initialize MySQL
mysql = MySQL(app)

def init_db():
    with app.app_context():
        cur = mysql.connection.cursor()
        cur.execute('''
        CREATE TABLE IF NOT EXISTS messages (
            id INT AUTO_INCREMENT PRIMARY KEY,
            message TEXT
        );
        ''')
        mysql.connection.commit()  
        cur.close()

@app.route('/')
def hello():
    cur = mysql.connection.cursor()
    cur.execute('SELECT message FROM messages')
    messages = cur.fetchall()
    cur.close()
    return render_template('index.html', messages=messages)

@app.route('/submit', methods=['POST'])
def submit():
    new_message = request.form.get('new_message')
    cur = mysql.connection.cursor()
    cur.execute('INSERT INTO messages (message) VALUES (%s)', [new_message])
    mysql.connection.commit()
    cur.close()
    return jsonify({'message': new_message})

if __name__ == '__main__':
    init_db()
    app.run(host='0.0.0.0', port=5000, debug=True)

>>>>>>> e99d28ad3ede3dc3b981fb8b5b7119ad3b827e13
