from flask import Flask, render_template, request, redirect, session
from flask_mysqldb import MySQL

app = Flask(__name__)
app.secret_key = "studentproject"

app.config['MYSQL_HOST'] = 'localhost'
app.config['MYSQL_USER'] = 'root'
app.config['MYSQL_PASSWORD'] = ''
app.config['MYSQL_DB'] = 'student_management'

mysql = MySQL(app)

@app.route('/', methods=['GET', 'POST'])
def login():
    if request.method == 'POST':
        username = request.form['username']
        password = request.form['password']

        cur = mysql.connection.cursor()
        cur.execute("SELECT * FROM admin WHERE username=%s AND password=%s", (username, password))
        admin = cur.fetchone()

        if admin:
            session['admin'] = username
            return redirect('/dashboard')
        else:
            error = "Invalid Username or Password"
            return render_template('login.html', error=error)

    return render_template('login.html')

@app.route('/dashboard')
def dashboard():
    if 'admin' not in session:
        return redirect('/')

    search = request.args.get('search')

    cur = mysql.connection.cursor()

    if search:
        cur.execute("""
        SELECT * FROM students
        WHERE name LIKE %s
        OR course LIKE %s
        OR branch LIKE %s
        """, (f"%{search}%", f"%{search}%", f"%{search}%"))
    else:
        cur.execute("SELECT * FROM students")

    students = cur.fetchall()

    total_students = len(students)
    total_paid = sum(int(student[5] or 0) for student in students)
    total_pending = sum(int(student[6] or 0) for student in students)

    return render_template(
        'dashboard.html',
        students=students,
        total_students=total_students,
        total_paid=total_paid,
        total_pending=total_pending
    )

@app.route('/add', methods=['GET', 'POST'])
def add_student():
    if 'admin' not in session:
        return redirect('/')

    if request.method == 'POST':
        name = request.form['name']
        email = request.form['email']
        phone = request.form['phone']
        course = request.form['course']
        branch = request.form['branch']
        class_name = request.form['class_name']

        total_fee = 75000
        paid_fee = int(request.form['paid_fee'])

        if paid_fee > total_fee:
            error = "Paid fee cannot exceed total fee of 75000"
            return render_template('add_student.html', error=error)
        pending_fee = total_fee - paid_fee

        cur = mysql.connection.cursor()

        cur.execute("SELECT * FROM students WHERE email=%s", (email,))
        existing_student = cur.fetchone()

        if existing_student:
            error = "Email already registered"
            return render_template('add_student.html', error=error)

        cur.execute(
            "INSERT INTO students(name, email, phone, course, paid_fee, pending_fee, branch, class_name) VALUES(%s, %s, %s, %s, %s, %s, %s, %s)",
            (name, email, phone, course, paid_fee, pending_fee, branch, class_name)
        )
        mysql.connection.commit()

        return redirect('/dashboard')

    return render_template('add_student.html')


@app.route('/delete/<int:id>')
def delete_student(id):
    if 'admin' not in session:
        return redirect('/')

    cur = mysql.connection.cursor()
    cur.execute("DELETE FROM students WHERE id=%s", (id,))
    mysql.connection.commit()

    return redirect('/dashboard')


@app.route('/logout')
def logout():
    session.clear()
    return redirect('/')



@app.route('/edit/<int:id>', methods=['GET', 'POST'])
def edit_student(id):
    if 'admin' not in session:
        return redirect('/')
    cur = mysql.connection.cursor()

    if request.method == 'POST':
        name = request.form['name']
        email = request.form['email']
        phone = request.form['phone']
        course = request.form['course']
        branch = request.form['branch']
        class_name = request.form['class_name']

        paid_fee = int(request.form['paid_fee'])

        extra_fee = request.form.get('extra_fee', '0')
        if extra_fee == '':
            extra_fee = 0
        extra_fee = int(extra_fee)

        paid_fee = paid_fee + extra_fee

        total_fee = 75000
        pending_fee = max(0, total_fee - paid_fee)

        cur.execute("""
        UPDATE students
        SET name=%s, email=%s, phone=%s, course=%s, paid_fee=%s, pending_fee=%s, branch=%s, class_name=%s
        WHERE id=%s
        """, (name, email, phone, course, paid_fee, pending_fee, branch, class_name, id))

        mysql.connection.commit()
        return redirect('/dashboard')

    cur.execute("SELECT * FROM students WHERE id=%s", (id,))
    student = cur.fetchone()

    return render_template('edit_student.html', student=student)


if __name__ == "__main__":
    app.run(debug=True)