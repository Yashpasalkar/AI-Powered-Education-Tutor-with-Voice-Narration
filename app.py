from flask import Flask, render_template, request, redirect, url_for, session, jsonify, flash, send_file
import io, sys, contextlib, os, json, sqlite3
import pandas as pd
from functools import wraps
from datetime import datetime


app = Flask(__name__)
app.secret_key = 'your_secret_key'  # replace with a secure random key for production


DB_FILE = 'users.db'
EXCEL_FILE = 'users.xlsx'


# ----------- Capture Python Output ----------- #
@contextlib.contextmanager
def stdoutIO(stdout=None):
    old_stdout = sys.stdout
    if stdout is None:
        stdout = io.StringIO()
    sys.stdout = stdout
    try:
        yield stdout
    finally:
        sys.stdout = old_stdout


# ----------- Database Setup ----------- #
def init_user_db():
    conn = sqlite3.connect(DB_FILE)
    # users table with role
    conn.execute('''
        CREATE TABLE IF NOT EXISTS users (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            fullname TEXT,
            username TEXT UNIQUE,
            email TEXT,
            password TEXT,
            role TEXT DEFAULT 'student'
        )
    ''')
    # quizzes table (ensure subject column exists)
    conn.execute('''
        CREATE TABLE IF NOT EXISTS quizzes (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            language TEXT,
            title TEXT,
            subject TEXT,
            description TEXT
        )
    ''')
    # questions table
    conn.execute('''
        CREATE TABLE IF NOT EXISTS questions (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            quiz_id INTEGER,
            question TEXT,
            options TEXT,
            answer TEXT,
            FOREIGN KEY (quiz_id) REFERENCES quizzes(id)
        )
    ''')
    # attempts table
    conn.execute('''
        CREATE TABLE IF NOT EXISTS attempts (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            user_id INTEGER,
            quiz_id INTEGER,
            score INTEGER,
            total INTEGER,
            taken_at TEXT,
            details TEXT,
            FOREIGN KEY (user_id) REFERENCES users(id),
            FOREIGN KEY (quiz_id) REFERENCES quizzes(id)
        )
    ''')
    conn.commit()
    conn.close()


def export_users_to_excel():
    conn = sqlite3.connect(DB_FILE)
    try:
        df = pd.read_sql_query("SELECT fullname, username, email FROM users", conn)
        df.to_excel(EXCEL_FILE, index=False)
    except Exception:
        # ignore gracefully if export fails
        pass
    finally:
        conn.close()


# Seed example quizzes and questions if none exist
def seed_quizzes():
    conn = sqlite3.connect(DB_FILE)
    cur = conn.cursor()
    cur.execute("SELECT COUNT(*) FROM quizzes")
    if cur.fetchone()[0] == 0:
        # ----------------- Python Quiz (5 questions) -----------------
        cur.execute("INSERT INTO quizzes (language, title) VALUES (?, ?)", ("python", "Python Basics Quiz"))
        quiz_id = cur.lastrowid
        python_questions = [
            (quiz_id,
             "What is the output of: print(2 + 3)?",
             json.dumps(["5", "23", "Error", "None"]),
             "5"),
            (quiz_id,
             "Which keyword is used to define a function in Python?",
             json.dumps(["func", "function", "def", "lambda"]),
             "def"),
            (quiz_id,
             "What is the data type of the expression 3 / 1 in Python 3?",
             json.dumps(["int", "float", "str", "bool"]),
             "float"),
            (quiz_id,
             "Which data structure is ordered and immutable?",
             json.dumps(["list", "set", "tuple", "dict"]),
             "tuple"),
            (quiz_id,
             "How do you start a comment in Python?",
             json.dumps(["// comment", "/* comment */", "# comment", "<!-- comment -->"]),
             "# comment"),
        ]
        cur.executemany("INSERT INTO questions (quiz_id, question, options, answer) VALUES (?, ?, ?, ?)", python_questions)

        # ----------------- C Quiz (5 questions) -----------------
        cur.execute("INSERT INTO quizzes (language, title) VALUES (?, ?)", ("c", "C Basics Quiz"))
        quiz_id = cur.lastrowid
        c_questions = [
            (quiz_id,
             "Which header file is required for printf() in C?",
             json.dumps(["stdio.h", "conio.h", "stdlib.h", "string.h"]),
             "stdio.h"),
            (quiz_id,
             "Which function is the entry point of a standard C program?",
             json.dumps(["main", "start", "init", "run"]),
             "main"),
            (quiz_id,
             "What symbol is used to indicate a single-line comment in C?",
             json.dumps(["#", "//", "/* */", "<!-- -->"]),
             "//"),
            (quiz_id,
             "Which data type is typically used to store a single character in C?",
             json.dumps(["int", "char", "float", "double"]),
             "char"),
            (quiz_id,
             "Which operator is used to get the address of a variable in C?",
             json.dumps(["&", "*", "%", "$"]),
             "&"),
        ]
        cur.executemany("INSERT INTO questions (quiz_id, question, options, answer) VALUES (?, ?, ?, ?)", c_questions)

        # ----------------- C++ Quiz (5 questions) -----------------
        cur.execute("INSERT INTO quizzes (language, title) VALUES (?, ?)", ("cpp", "C++ Basics Quiz"))
        quiz_id = cur.lastrowid
        cpp_questions = [
            (quiz_id,
             "Which keyword is used to create an object-oriented class in C++?",
             json.dumps(["struct", "class", "object", "module"]),
             "class"),
            (quiz_id,
             "Which operator is used for scope resolution in C++?",
             json.dumps(["::", ":", ".", "->"]),
             "::"),
            (quiz_id,
             "What header is required to use std::cout?",
             json.dumps(["<iostream>", "<stdio.h>", "<stream>", "<cout>"]),
             "<iostream>"),
            (quiz_id,
             "Which feature allows functions to have the same name but different parameters?",
             json.dumps(["Overloading", "Overriding", "Polymorphism", "Inheritance"]),
             "Overloading"),
            (quiz_id,
             "Which keyword specifies inheritance access specifier for public inheritance?",
             json.dumps(["private", "protected", "public", "friend"]),
             "public"),
        ]
        cur.executemany("INSERT INTO questions (quiz_id, question, options, answer) VALUES (?, ?, ?, ?)", cpp_questions)

        # ----------------- Java Quiz (5 questions) -----------------
        cur.execute("INSERT INTO quizzes (language, title) VALUES (?, ?)", ("java", "Java Basics Quiz"))
        quiz_id = cur.lastrowid
        java_questions = [
            (quiz_id,
             "Which method is the entry point for a Java application?",
             json.dumps(["start()", "main()", "run()", "init()"]),
             "main()"),
            (quiz_id,
             "Which keyword is used to inherit a class in Java?",
             json.dumps(["implements", "extends", "inherits", "uses"]),
             "extends"),
            (quiz_id,
             "Which package contains the ArrayList class?",
             json.dumps(["java.util", "java.lang", "java.io", "java.collection"]),
             "java.util"),
            (quiz_id,
             "What is the size (in bytes) of an int in Java?",
             json.dumps(["2", "4", "8", "Depends on JVM"]),
             "4"),
            (quiz_id,
             "Which keyword declares a constant value in Java?",
             json.dumps(["const", "final", "static", "immutable"]),
             "final"),
        ]
        cur.executemany("INSERT INTO questions (quiz_id, question, options, answer) VALUES (?, ?, ?, ?)", java_questions)

    conn.commit()
    conn.close()


# ----------- Login required decorator ----------- #
def login_required(f):
    @wraps(f)
    def decorated_function(*args, **kwargs):
        if 'user' not in session:
            return redirect(url_for('login', next=request.path))
        return f(*args, **kwargs)
    return decorated_function


def admin_login_required(f):
    @wraps(f)
    def decorated_function(*args, **kwargs):
        if 'user' not in session:
            return redirect(url_for('login', next=request.path))
        conn = sqlite3.connect(DB_FILE)
        cur = conn.cursor()
        cur.execute("SELECT role FROM users WHERE username=?", (session['user'],))
        role = cur.fetchone()
        conn.close()
        if not role or role[0] != 'admin':
            flash("❌ Admin access required", "danger")
            return redirect(url_for('root'))
        return f(*args, **kwargs)
    return decorated_function


# ----------- Helper funcs ----------- #
def get_user_id(username):
    conn = sqlite3.connect(DB_FILE)
    cur = conn.cursor()
    cur.execute("SELECT id FROM users WHERE username=?", (username,))
    r = cur.fetchone()
    conn.close()
    return r[0] if r else None


# ----------- Routes ----------- #
@app.route('/')
def root():
    if 'user' in session:
        # default to python page
        return render_template('index.html', language='python')
    return redirect(url_for('login'))


@app.route('/c')
@login_required
def c_page():
    return render_template('index.html', language='c')


@app.route('/cpp')
@login_required
def cpp_page():
    return render_template('index.html', language='cpp')


@app.route('/java')
@login_required
def java_page():
    return render_template('index.html', language='java')


@app.route('/about')
@login_required
def about():
    return render_template('about.html')


# ----------- Quiz endpoints ----------- #
@app.route('/quiz/<lang>')
@login_required
def quiz(lang):
    conn = sqlite3.connect(DB_FILE)
    cur = conn.cursor()
    cur.execute("SELECT id, title FROM quizzes WHERE language=?", (lang,))
    quiz_row = cur.fetchone()
    if not quiz_row:
        conn.close()
        return render_template('quiz.html', quiz_id=None, title=f"No quiz for {lang}", questions=[])
    quiz_id, title = quiz_row
    cur.execute("SELECT id, question, options FROM questions WHERE quiz_id=?", (quiz_id,))
    questions = []
    for qid, question, options in cur.fetchall():
        try:
            options_list = json.loads(options)
        except Exception:
            options_list = []
        questions.append({
            'id': qid,
            'question': question,
            'choices': options_list
        })
    conn.close()
    return render_template('quiz.html', quiz_id=quiz_id, title=title, questions=questions)


@app.route('/submit_quiz', methods=['POST'])
@login_required
def submit_quiz():
    user = session['user']
    user_id = get_user_id(user)
    quiz_id = int(request.form.get('quiz_id', 0))
    if not user_id or not quiz_id:
        return redirect(url_for('root'))

    conn = sqlite3.connect(DB_FILE)
    cur = conn.cursor()
    cur.execute("SELECT id, answer FROM questions WHERE quiz_id=?", (quiz_id,))
    rows = cur.fetchall()
    answers = {str(row[0]): row[1] for row in rows}
    selected = {}
    correct = 0
    total = len(answers)

    for qid, ans in answers.items():
        sel = request.form.get('q_' + qid, '')
        selected[qid] = sel
        if sel == ans:
            correct += 1

    score = correct
    details = json.dumps({'selected': selected, 'answers': answers})
    taken_at = datetime.utcnow().isoformat()
    cur.execute("INSERT INTO attempts (user_id, quiz_id, score, total, taken_at, details) VALUES (?, ?, ?, ?, ?, ?)",
                (user_id, quiz_id, score, total, taken_at, details))
    conn.commit()
    conn.close()
    return redirect(url_for('progress'))


@app.route('/progress')
@login_required
def progress():
    user = session['user']
    user_id = get_user_id(user)
    conn = sqlite3.connect(DB_FILE)
    cur = conn.cursor()
    cur.execute("""
        SELECT a.score, a.total, a.taken_at, q.title, q.language
        FROM attempts a
        JOIN quizzes q ON a.quiz_id = q.id
        WHERE a.user_id = ?
        ORDER BY a.taken_at DESC
    """, (user_id,))
    rows = cur.fetchall()
    attempts = [{'score': r[0], 'total': r[1], 'taken_at': r[2], 'quiz_title': r[3], 'language': r[4]} for r in rows]

    # best score per language
    cur.execute("""
        SELECT q.language, MAX(a.score) as best_score
        FROM attempts a
        JOIN quizzes q ON a.quiz_id = q.id
        WHERE a.user_id = ?
        GROUP BY q.language
    """, (user_id,))
    best = cur.fetchall()
    best_scores = {r[0]: r[1] for r in best}
    conn.close()
    return render_template('progress.html', attempts=attempts, best_scores=best_scores)


# ----------- Run Code & Explanations ----------- #
@app.route('/run_code', methods=['POST'])
@login_required
def run_code():
    code = request.form.get('code', '')
    user_input = request.form.get('user_input', '')
    # NOTE: This replacement is simple and insecure; consider a better input injection approach or sandboxing.
    code = code.replace("input(", f"'{user_input}'  # input(")
    try:
        with stdoutIO() as s:
            # still dangerous; keep minimal globals (but __builtins__ is available here)
            exec(code, {"__builtins__": __builtins__}, {})
        output = s.getvalue()
    except Exception as e:
        output = f"❌ Error: {str(e)}"
    return jsonify({'output': output})


@app.route('/get_explanation', methods=['POST'])
@login_required
def get_explanation():
    topic = request.form.get('topic', '')
    lang = request.form.get('language', 'python')

    json_files = {
        "python": "python.json",
        "c": "c.json",
        "cpp": "cpp.json",
        "java": "java.json"
    }

    file_name = json_files.get(lang)
    if not file_name:
        return jsonify({"code": "", "explanation": "⚠️ Language not supported."})

    try:
        json_path = os.path.join('static/json', file_name)
        with open(json_path, 'r', encoding='utf-8') as f:
            topics = json.load(f)
        data = topics.get(topic, {"code": "", "explanation": "⚠️ Topic not found for selected language."})
    except Exception as e:
        data = {"code": "", "explanation": f"❌ Error loading explanation: {str(e)}"}

    return jsonify(data)


# ----------- Register / Login / Forgot / Logout ----------- #
@app.route('/register', methods=['GET', 'POST'])
def register():
    if request.method == 'POST':
        fullname = request.form.get('fullname', '')
        username = request.form.get('username', '')
        email = request.form.get('email', '')
        password = request.form.get('password', '')
        role = request.form.get('role', 'student')  # default role is student

        conn = sqlite3.connect(DB_FILE)
        try:
            conn.execute(
                "INSERT INTO users (fullname, username, email, password, role) VALUES (?, ?, ?, ?, ?)",
                (fullname, username, email, password, role)
            )
            conn.commit()
            export_users_to_excel()
            return "<script>alert('✅ Registered successfully!'); window.location.href='/login';</script>"
        except sqlite3.IntegrityError:
            return "<script>alert('❌ Username already exists!'); window.location.href='/register';</script>"
        finally:
            conn.close()

    return render_template("register.html")


@app.route('/login', methods=['GET', 'POST'])
def login():
    if request.method == 'POST':
        username = request.form.get('username', '')
        password = request.form.get('password', '')
        next_url = request.args.get('next') or request.form.get('next') or url_for('root')

        conn = sqlite3.connect(DB_FILE)
        cur = conn.cursor()
        cur.execute("SELECT username, role FROM users WHERE username=? AND password=?", (username, password))
        user = cur.fetchone()
        conn.close()

        if user:
            session['user'] = user[0]
            if user[1] == 'admin':
                return redirect(url_for('admin_dashboard'))
            return redirect(next_url)
        else:
            return "<script>alert('❌ Invalid credentials!'); window.location.href='/login';</script>"

    next_url = request.args.get('next', '')
    return render_template("login.html", next=next_url)


@app.route('/forgot', methods=['GET', 'POST'])
def forgot():
    if request.method == 'POST':
        username = request.form.get('username', '')
        conn = sqlite3.connect(DB_FILE)
        cur = conn.cursor()
        cur.execute("SELECT password FROM users WHERE username=?", (username,))
        result = cur.fetchone()
        conn.close()

        if result:
            # In production, send password reset email instead of revealing password
            return f"<script>alert('Your password is: {result[0]}'); window.location.href='/login';</script>"
        else:
            return "<script>alert('❌ Username not found!'); window.location.href='/forgot';</script>"

    return render_template("forgot.html")


@app.route('/logout')
def logout():
    session.pop('user', None)
    return redirect(url_for('login'))


def query_db(query, args=(), one=False):
    conn = sqlite3.connect(DB_FILE)
    conn.row_factory = sqlite3.Row
    cur = conn.cursor()
    cur.execute(query, args)
    rv = cur.fetchall()
    conn.commit()
    conn.close()
    return (rv[0] if rv else None) if one else rv


@app.route('/admin/dashboard')
@admin_login_required
def admin_dashboard():
    conn = sqlite3.connect(DB_FILE)
    cur = conn.cursor()
    cur.execute("SELECT COUNT(*) FROM users WHERE role = 'student'")
    total_users = cur.fetchone()[0] or 0
    cur.execute("SELECT COUNT(*) FROM quizzes")
    total_quizzes = cur.fetchone()[0] or 0
    cur.execute("SELECT COUNT(*) FROM questions")
    total_questions = cur.fetchone()[0] or 0
    cur.execute("SELECT COUNT(DISTINCT subject) FROM quizzes")
    total_subjects = cur.fetchone()[0] or 0
    cur.execute("""SELECT AVG(CASE WHEN total>0 THEN (CAST(score AS FLOAT)/total)*100 END) FROM attempts""")

    avg_score = cur.fetchone()[0]
    conn.close()
    avg_score = round(avg_score, 2) if avg_score is not None else None
    return render_template('admin_dashboard.html',
                           total_users=total_users,
                           total_subjects=total_subjects,
                           total_quizzes=total_quizzes,
                           total_questions=total_questions,
                           avg_score=avg_score)


@app.route('/admin/students')
@admin_login_required
def admin_students():
    conn = sqlite3.connect(DB_FILE)
    conn.row_factory = sqlite3.Row
    cur = conn.cursor()
    cur.execute("""
   SELECT u.id, u.fullname, u.username, u.email,
       COUNT(a.id) as attempts,
       ROUND(AVG(CASE WHEN a.total>0 THEN (CAST(a.score AS FLOAT)/a.total)*100 END),2) as avg_percent,
       MAX(a.taken_at) as last_attempt
FROM users u
LEFT JOIN attempts a ON u.id = a.user_id
WHERE u.role = 'student'
GROUP BY u.id
ORDER BY u.id ASC
    """)

    students = [dict(r) for r in cur.fetchall()]
    conn.close()
    return render_template('admin_students.html', students=students)


@app.route('/admin/student/<int:user_id>/progress')
@admin_login_required
def admin_student_progress(user_id):
    conn = sqlite3.connect(DB_FILE)
    conn.row_factory = sqlite3.Row
    cur = conn.cursor()
    cur.execute("SELECT id, fullname, username FROM users WHERE id = ?", (user_id,))
    user = cur.fetchone()
    if not user:
        conn.close()
        flash('User not found', 'danger')
        return redirect(url_for('admin_students'))
    cur.execute("""
    SELECT a.id, a.quiz_id, q.title as quiz_title, a.score, a.total, a.taken_at
    FROM attempts a
    LEFT JOIN quizzes q ON a.quiz_id = q.id
    WHERE a.user_id = ?
    ORDER BY a.taken_at ASC
    """, (user_id,))

    attempts = [dict(r) for r in cur.fetchall()]
    conn.close()
    labels = [a['quiz_title'] or f"Quiz {a['quiz_id']}" for a in attempts]

    percentages = [round((a['score'] / a['total']) * 100, 2) if a['total'] and a['total'] > 0 else 0 for a in attempts]
    return render_template('admin_student_progress.html', user=user, attempts=attempts, labels=json.dumps(labels),
                           percentages=json.dumps(percentages))


@app.route('/admin/student/<int:user_id>/export')
@admin_login_required
def admin_student_export(user_id):
    conn = sqlite3.connect(DB_FILE)
    cur = conn.cursor()
    cur.execute("SELECT fullname, username, email FROM users WHERE id = ?", (user_id,))
    u = cur.fetchone()
    if not u:
        conn.close()
        flash('User not found', 'danger')
        return redirect(url_for('admin_students'))
    cur.execute("""
SELECT 
    a.id, 
    q.title AS quiz_title, 
    a.score, 
    a.total, 
    a.taken_at
FROM attempts a
LEFT JOIN quizzes q ON a.quiz_id = q.id
WHERE a.user_id = ?
ORDER BY a.taken_at ASC
""", (user_id,))

    rows = cur.fetchall()
    conn.close()
    df = pd.DataFrame(rows, columns=['Attempt ID', 'Quiz Title', 'Score', 'Total', 'Taken At'])
    output = io.BytesIO()
    with pd.ExcelWriter(output, engine='openpyxl') as writer:
        df.to_excel(writer, index=False, sheet_name='progress')
    output.seek(0)
    filename = f"{u[1]}_progress.xlsx"

    return send_file(output, as_attachment=True, download_name=filename,
                     mimetype='application/vnd.openxmlformats-officedocument.spreadsheetml.sheet')


def ensure_subjects_table():
    conn = sqlite3.connect(DB_FILE)
    cur = conn.cursor()
    cur.execute("""
CREATE TABLE IF NOT EXISTS subjects (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    name TEXT UNIQUE NOT NULL
)
""")

    conn.commit()
    conn.close()


ensure_subjects_table()


@app.route('/admin/subjects', methods=['GET', 'POST'])
@admin_login_required
def admin_subjects():
    ensure_subjects_table()
    conn = sqlite3.connect(DB_FILE)
    conn.row_factory = sqlite3.Row
    cur = conn.cursor()
    if request.method == 'POST':
        name = request.form.get('name')
        if name:
            try:
                cur.execute("INSERT INTO subjects (name) VALUES (?)", (name.strip(),))
                conn.commit()
                flash('Subject added', 'success')
            except Exception as e:
                flash('Could not add subject: ' + str(e), 'danger')
        return redirect(url_for('admin_subjects'))
    cur.execute("SELECT * FROM subjects ORDER BY id DESC")
    subjects = [dict(r) for r in cur.fetchall()]
    conn.close()
    return render_template('admin_subjects.html', subjects=subjects)


@app.route('/admin/subjects/delete/<int:subject_id>', methods=['POST'])
@admin_login_required
def admin_subject_delete(subject_id):
    conn = sqlite3.connect(DB_FILE)
    cur = conn.cursor()
    cur.execute("DELETE FROM subjects WHERE id = ?", (subject_id,))
    conn.commit()
    conn.close()
    flash('Subject deleted', 'info')
    return redirect(url_for('admin_subjects'))


@app.route('/admin/quizzes', methods=['GET', 'POST'])
@admin_login_required
def admin_quizzes():
    ensure_subjects_table()
    conn = sqlite3.connect(DB_FILE)
    conn.row_factory = sqlite3.Row
    cur = conn.cursor()
    if request.method == 'POST':
        title = request.form.get('title')
        subject_id = request.form.get('subject_id')
        description = request.form.get('description') or ''
        language = request.form.get('language') or ''
        if title and subject_id and language:
            cur.execute("SELECT name FROM subjects WHERE id = ?", (subject_id,))
            s = cur.fetchone()
            subject_name = s[0] if s else ''
            cur.execute("INSERT INTO quizzes (title, subject, description, language) VALUES (?, ?, ?, ?)",
                        (title.strip(), subject_name, description.strip(), language))
            conn.commit()
            flash('Quiz added', 'success')
        else:
            flash('Provide title, subject, and language', 'warning')
        return redirect(url_for('admin_quizzes'))
    cur.execute("SELECT * FROM quizzes ORDER BY id DESC")
    quizzes = [dict(r) for r in cur.fetchall()]
    cur.execute("SELECT * FROM subjects ORDER BY id DESC")
    subjects = [dict(r) for r in cur.fetchall()]
    conn.close()
    return render_template('admin_quizzes.html', quizzes=quizzes, subjects=subjects)


@app.route('/admin/quizzes/delete/<int:quiz_id>', methods=['POST'])
@admin_login_required
def admin_quiz_delete(quiz_id):
    conn = sqlite3.connect(DB_FILE)
    cur = conn.cursor()
    cur.execute("DELETE FROM questions WHERE quiz_id = ?", (quiz_id,))
    cur.execute("DELETE FROM quizzes WHERE id = ?", (quiz_id,))
    conn.commit()
    conn.close()
    flash('Quiz and its questions deleted', 'info')
    return redirect(url_for('admin_quizzes'))


@app.route('/admin/questions', methods=['GET', 'POST'])
@admin_login_required
def admin_questions():
    conn = sqlite3.connect(DB_FILE)
    conn.row_factory = sqlite3.Row
    cur = conn.cursor()
    if request.method == 'POST':
        quiz_id = request.form.get('quiz_id')
        question = request.form.get('question')
        option1 = request.form.get('option1') or ''
        option2 = request.form.get('option2') or ''
        option3 = request.form.get('option3') or ''
        option4 = request.form.get('option4') or ''
        correct = request.form.get('correct') or ''
        if quiz_id and question:
            try:
                options_json = json.dumps({'A': option1, 'B': option2, 'C': option3, 'D': option4})
                cur.execute("""INSERT INTO questions (quiz_id, question, options, answer) VALUES (?, ?, ?, ?)""",
                            (quiz_id, question.strip(), options_json, correct.strip()))
                conn.commit()
                flash('Question added', 'success')
            except Exception as e:
                flash('Could not add question: ' + str(e), 'danger')
        else:
            flash('Provide quiz and question text', 'warning')
        return redirect(url_for('admin_questions'))
    cur.execute(
        """SELECT q.id, q.quiz_id, q.question, q.options, q.answer, qu.title as quiz_title
           FROM questions q LEFT JOIN quizzes qu ON q.quiz_id = qu.id ORDER BY q.id DESC"""
    )
    questions = [dict(r) for r in cur.fetchall()]
    cur.execute("SELECT id, title FROM quizzes ORDER BY id DESC")
    quizzes = [dict(r) for r in cur.fetchall()]
    conn.close()
    return render_template('admin_questions.html', questions=questions, quizzes=quizzes)


@app.route('/admin/questions/delete/<int:question_id>', methods=['POST'])
@admin_login_required
def admin_question_delete(question_id):
    conn = sqlite3.connect(DB_FILE)
    cur = conn.cursor()
    cur.execute("DELETE FROM questions WHERE id = ?", (question_id,))
    conn.commit()
    conn.close()
    flash('Question deleted', 'info')
    return redirect(url_for('admin_questions'))


if __name__ == '__main__':
    init_user_db()
    seed_quizzes()
    app.run(host='0.0.0.0', port=5000, debug=True)
