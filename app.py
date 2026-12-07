
import os
from dotenv import load_dotenv

# Load secret values from .env
load_dotenv()

from flask import Flask, render_template, request, redirect, session
from database import get_connection
from werkzeug.security import generate_password_hash, check_password_hash
from functools import wraps

app = Flask(__name__)

# Secure secret key from .env
app.secret_key = os.getenv("FLASK_SECRET_KEY")

if not app.secret_key:
    raise RuntimeError("FLASK_SECRET_KEY is missing from your .env file.")


# ADMIN PERMISSION CHECK
def admin_required(route_function):
    @wraps(route_function)
    def wrapper(*args, **kwargs):
        if 'user_id' not in session:
            return redirect('/')

        if session.get('role') != 'admin':
            return "Access Denied! Admin privileges required.", 403

        return route_function(*args, **kwargs)

    return wrapper


@app.route('/')
def home():
    return render_template('login.html')


@app.route('/register', methods=['GET', 'POST'])
def register():
    if request.method == 'POST':
        name = request.form['full_name']
        email = request.form['email']
        phone = request.form['phone']
        password = request.form['password']

        password_hash = generate_password_hash(password)

        connection = get_connection()
        cursor = connection.cursor()

        try:
            cursor.execute("""
                INSERT INTO users
                (full_name, email, phone, password_hash)
                VALUES (%s, %s, %s, %s)
            """, (name, email, phone or None, password_hash))

            connection.commit()
            return redirect('/')

        except Exception as e:
            connection.rollback()
            return f"Registration failed: {e}"

        finally:
            cursor.close()
            connection.close()

    return render_template('register.html')


@app.route('/login', methods=['POST'])
def login():
    email = request.form['email']
    password = request.form['password']

    connection = get_connection()
    cursor = connection.cursor(dictionary=True)

    try:
        cursor.execute(
            "SELECT * FROM users WHERE email = %s",
            (email,)
        )
        user = cursor.fetchone()

    finally:
        cursor.close()
        connection.close()

    if user and check_password_hash(user['password_hash'], password):
        session['user_id'] = user['user_id']
        session['name'] = user['full_name']
        session['role'] = user['role']

        if user['role'] == 'admin':
            return redirect('/admin')

        return redirect('/dashboard')

    return "Invalid email or password!"


# ADMIN DASHBOARD
@app.route('/admin')
@admin_required
def admin_dashboard():

    connection = get_connection()
    cursor = connection.cursor(dictionary=True)

    try:
        cursor.execute("SELECT COUNT(*) AS total_users FROM users")
        total_users = cursor.fetchone()['total_users']

        cursor.execute("""
            SELECT COUNT(*) AS total_incidents
            FROM incidents
        """)
        total_incidents = cursor.fetchone()['total_incidents']

        cursor.execute("""
            SELECT COUNT(*) AS total_admins
            FROM users
            WHERE role = 'admin'
        """)
        total_admins = cursor.fetchone()['total_admins']

        cursor.execute("""
            SELECT COUNT(*) AS normal_users
            FROM users
            WHERE role = 'user'
        """)
        normal_users = cursor.fetchone()['normal_users']

        cursor.execute("""
            SELECT
                user_id,
                full_name,
                email,
                phone,
                role,
                created_at
            FROM users
            ORDER BY created_at DESC
        """)
        users = cursor.fetchall()

        cursor.execute("""
            SELECT
                i.incident_id,
                i.title,
                u.full_name AS reported_by,
                t.type_name,
                s.severity_name,
                i.status,
                i.reported_at
            FROM incidents i
            JOIN users u ON i.user_id = u.user_id
            JOIN incident_types t ON i.type_id = t.type_id
            JOIN severity_levels s ON i.severity_id = s.severity_id
            ORDER BY i.reported_at DESC
            LIMIT 5
        """)
        recent_incidents = cursor.fetchall()

    finally:
        cursor.close()
        connection.close()

    return render_template(
        'admin_dashboard.html',
        name=session['name'],
        total_users=total_users,
        total_incidents=total_incidents,
        total_admins=total_admins,
        normal_users=normal_users,
        users=users,
        recent_incidents=recent_incidents
    )


# USER DASHBOARD
@app.route('/dashboard')
def dashboard():
    if 'user_id' not in session:
        return redirect('/')

    connection = get_connection()
    cursor = connection.cursor(dictionary=True)

    try:
        cursor.execute("SELECT COUNT(*) AS total FROM incidents")
        total = cursor.fetchone()['total']

        cursor.execute("""
            SELECT COUNT(*) AS pending
            FROM incidents WHERE status = 'Pending'
        """)
        pending = cursor.fetchone()['pending']

        cursor.execute("""
            SELECT COUNT(*) AS resolved
            FROM incidents WHERE status = 'Resolved'
        """)
        resolved = cursor.fetchone()['resolved']

        cursor.execute("""
            SELECT COUNT(*) AS investigating
            FROM incidents WHERE status = 'Under Investigation'
        """)
        investigating = cursor.fetchone()['investigating']

        cursor.execute("""
            SELECT COUNT(*) AS closed
            FROM incidents WHERE status = 'Closed'
        """)
        closed = cursor.fetchone()['closed']

        cursor.execute("""
            SELECT s.severity_name, COUNT(i.incident_id) AS total
            FROM severity_levels s
            LEFT JOIN incidents i
            ON s.severity_id = i.severity_id
            GROUP BY s.severity_id, s.severity_name
            ORDER BY s.severity_id
        """)
        severity_data = cursor.fetchall()

        cursor.execute("""
            SELECT status, COUNT(*) AS total
            FROM incidents
            GROUP BY status
        """)
        status_data = cursor.fetchall()

        cursor.execute("""
            SELECT
                i.incident_id,
                i.title,
                u.full_name AS reported_by,
                s.severity_name,
                i.status,
                i.reported_at
            FROM incidents i
            JOIN users u ON i.user_id = u.user_id
            JOIN severity_levels s ON i.severity_id = s.severity_id
            ORDER BY i.reported_at DESC
            LIMIT 5
        """)
        recent_incidents = cursor.fetchall()

    finally:
        cursor.close()
        connection.close()

    return render_template(
        'dashboard.html',
        name=session['name'],
        total=total,
        pending=pending,
        resolved=resolved,
        investigating=investigating,
        closed=closed,
        severity_data=severity_data,
        status_data=status_data,
        recent_incidents=recent_incidents
    )


# REPORT INCIDENT
@app.route('/report', methods=['GET', 'POST'])
def report_incident():
    if 'user_id' not in session:
        return redirect('/')

    connection = get_connection()
    cursor = connection.cursor(dictionary=True)

    if request.method == 'POST':
        title = request.form['title']
        description = request.form['description']
        type_id = request.form['type_id']
        severity_id = request.form['severity_id']

        try:
            cursor.execute("""
                INSERT INTO incidents
                (user_id, type_id, severity_id, title, description)
                VALUES (%s, %s, %s, %s, %s)
            """, (
                session['user_id'],
                type_id,
                severity_id,
                title,
                description
            ))

            connection.commit()
            return redirect('/dashboard')

        except Exception as e:
            connection.rollback()
            return f"Incident reporting failed: {e}"

        finally:
            cursor.close()
            connection.close()

    cursor.execute("SELECT * FROM incident_types")
    incident_types = cursor.fetchall()

    cursor.execute("SELECT * FROM severity_levels")
    severity_levels = cursor.fetchall()

    cursor.close()
    connection.close()

    return render_template(
        'report_incident.html',
        incident_types=incident_types,
        severity_levels=severity_levels
    )


# MANAGE INCIDENTS
@app.route('/manage')
def manage_incidents():
    if 'user_id' not in session:
        return redirect('/')

    connection = get_connection()
    cursor = connection.cursor(dictionary=True)

    try:
        cursor.execute("""
            SELECT
                i.incident_id,
                i.title,
                u.full_name AS reported_by,
                t.type_name,
                s.severity_name,
                i.status,
                i.reported_at
            FROM incidents i
            JOIN users u ON i.user_id = u.user_id
            JOIN incident_types t ON i.type_id = t.type_id
            JOIN severity_levels s ON i.severity_id = s.severity_id
            ORDER BY i.reported_at DESC
        """)

        incidents = cursor.fetchall()

    finally:
        cursor.close()
        connection.close()

    return render_template(
        'manage_incidents.html',
        incidents=incidents
    )


# INCIDENT DETAILS
@app.route('/incident/<int:incident_id>', methods=['GET', 'POST'])
def incident_details(incident_id):
    if 'user_id' not in session:
        return redirect('/')

    connection = get_connection()
    cursor = connection.cursor(dictionary=True)

    if request.method == 'POST':

        if session.get('role') != 'admin':
            cursor.close()
            connection.close()
            return "Access Denied! Only admins can update incident status.", 403

        new_status = request.form['status']

        allowed_statuses = [
            'Pending',
            'Under Investigation',
            'Resolved',
            'Closed'
        ]

        if new_status not in allowed_statuses:
            cursor.close()
            connection.close()
            return "Invalid incident status!"

        try:
            cursor.execute("""
                UPDATE incidents
                SET status = %s
                WHERE incident_id = %s
            """, (new_status, incident_id))

            connection.commit()

        except Exception as e:
            connection.rollback()
            cursor.close()
            connection.close()
            return f"Status update failed: {e}"

        return redirect(f'/incident/{incident_id}')

    try:
        cursor.execute("""
            SELECT
                i.incident_id,
                i.title,
                i.description,
                i.status,
                i.reported_at,
                u.full_name AS reported_by,
                u.email,
                t.type_name,
                s.severity_name
            FROM incidents i
            JOIN users u ON i.user_id = u.user_id
            JOIN incident_types t ON i.type_id = t.type_id
            JOIN severity_levels s ON i.severity_id = s.severity_id
            WHERE i.incident_id = %s
        """, (incident_id,))

        incident = cursor.fetchone()

        if not incident:
            return "Incident not found!"

        cursor.execute("""
            SELECT
                r.resolution_details,
                r.remarks,
                r.resolved_at,
                u.full_name AS resolved_by
            FROM resolutions r
            JOIN users u ON r.resolved_by = u.user_id
            WHERE r.incident_id = %s
        """, (incident_id,))

        resolution = cursor.fetchone()

        cursor.execute("""
            SELECT user_id, full_name, email
            FROM users
            ORDER BY full_name
        """)
        team_members = cursor.fetchall()

        cursor.execute("""
            SELECT
                a.assignment_id,
                a.assignment_status,
                a.assigned_at,
                assigned_user.full_name AS assigned_to_name,
                assigned_by_user.full_name AS assigned_by_name
            FROM assignments a
            JOIN users assigned_user
                ON a.assigned_to = assigned_user.user_id
            JOIN users assigned_by_user
                ON a.assigned_by = assigned_by_user.user_id
            WHERE a.incident_id = %s
            ORDER BY a.assigned_at DESC
        """, (incident_id,))

        assignments = cursor.fetchall()

    finally:
        cursor.close()
        connection.close()

    return render_template(
        'incident_details.html',
        incident=incident,
        resolution=resolution,
        team_members=team_members,
        assignments=assignments
    )


# RESOLVE INCIDENT - ADMIN ONLY
@app.route('/resolve/<int:incident_id>', methods=['POST'])
@admin_required
def resolve_incident(incident_id):

    resolution_details = request.form['resolution_details']
    remarks = request.form['remarks']

    connection = get_connection()
    cursor = connection.cursor()

    try:
        cursor.execute("""
            INSERT INTO resolutions
            (incident_id, resolved_by, resolution_details, remarks)
            VALUES (%s, %s, %s, %s)
            ON DUPLICATE KEY UPDATE
            resolved_by = VALUES(resolved_by),
            resolution_details = VALUES(resolution_details),
            remarks = VALUES(remarks)
        """, (
            incident_id,
            session['user_id'],
            resolution_details,
            remarks
        ))

        cursor.execute("""
            UPDATE incidents
            SET status = 'Resolved'
            WHERE incident_id = %s
        """, (incident_id,))

        connection.commit()

    except Exception as e:
        connection.rollback()
        return f"Resolution could not be saved: {e}"

    finally:
        cursor.close()
        connection.close()

    return redirect(f'/incident/{incident_id}')


# ASSIGN INCIDENT - ADMIN ONLY
@app.route('/assign/<int:incident_id>', methods=['POST'])
@admin_required
def assign_incident(incident_id):

    assigned_to = request.form['assigned_to']
    assignment_status = request.form['assignment_status']

    allowed_statuses = ['Assigned', 'In Progress', 'Completed']

    if assignment_status not in allowed_statuses:
        return "Invalid assignment status!"

    connection = get_connection()
    cursor = connection.cursor()

    try:
        cursor.execute("""
            INSERT INTO assignments
            (incident_id, assigned_to, assigned_by, assignment_status)
            VALUES (%s, %s, %s, %s)
        """, (
            incident_id,
            assigned_to,
            session['user_id'],
            assignment_status
        ))

        connection.commit()

    except Exception as e:
        connection.rollback()
        return f"Assignment failed: {e}"

    finally:
        cursor.close()
        connection.close()

    return redirect(f'/incident/{incident_id}')


# LOGOUT
@app.route('/logout')
def logout():
    session.clear()
    return redirect('/')


if __name__ == '__main__':
    app.run(debug=os.getenv("FLASK_DEBUG", "0") == "1")
