from flask import Flask, render_template, request, redirect, url_for, session, jsonify, flash
import mysql.connector
from datetime import datetime, date
from functools import wraps

app = Flask(__name__)
app.secret_key = 'xxx_secret_key_xxx_change_in_production'

# Database Configuration
DB_CONFIG = {
    'host': 'localhost',
    'user': 'root',
    'password': 'xxx_mysql_password_xxx',  # Change this to your MySQL password
    'database': 'hostel_management'
}

# Database Connection Helper
def get_db_connection():
    try:
        connection = mysql.connector.connect(**DB_CONFIG)
        return connection
    except mysql.connector.Error as err:
        print(f"Database connection error: {err}")
        return None

# Login Required Decorator
def login_required(user_type=None):
    def decorator(f):
        @wraps(f)
        def decorated_function(*args, **kwargs):
            if 'user_id' not in session:
                flash('Please login first', 'error')
                return redirect(url_for('index'))
            if user_type and session.get('user_type') != user_type:
                flash('Unauthorized access', 'error')
                return redirect(url_for('index'))
            return f(*args, **kwargs)
        return decorated_function
    return decorator

# ============================================
# MAIN ROUTES
# ============================================

@app.route('/')
def index():
    return render_template('index.html')

@app.route('/logout')
def logout():
    session.clear()
    flash('Logged out successfully', 'success')
    return redirect(url_for('index'))

# ============================================
# STUDENT ROUTES
# ============================================

@app.route('/student/login', methods=['GET', 'POST'])
def student_login():
    if request.method == 'POST':
        student_id = request.form.get('student_id')
        password = request.form.get('password')
        
        conn = get_db_connection()
        if conn:
            cursor = conn.cursor(dictionary=True)
            cursor.execute("SELECT * FROM Student WHERE Student_ID = %s AND Password = %s", 
                         (student_id, password))
            student = cursor.fetchone()
            cursor.close()
            conn.close()
            
            if student:
                session['user_id'] = student['Student_ID']
                session['user_type'] = 'student'
                session['user_name'] = student['Name']
                flash('Login successful!', 'success')
                return redirect(url_for('student_dashboard'))
            else:
                flash('Invalid Student ID or Password', 'error')
        else:
            flash('Database connection error', 'error')
    
    return render_template('student_login.html')

@app.route('/student/dashboard')
@login_required('student')
def student_dashboard():
    return render_template('student_dashboard.html')

@app.route('/student/profile')
@login_required('student')
def student_profile():
    conn = get_db_connection()
    if conn:
        cursor = conn.cursor(dictionary=True)
        cursor.execute("""
            SELECT s.*, d.Dept_Name, r.Room_No, r.Room_Type, r.Block, r.Floor
            FROM Student s
            LEFT JOIN Department d ON s.Dept_ID = d.Dept_ID
            LEFT JOIN Allotment a ON s.Student_ID = a.Student_ID AND a.Status = 'Active'
            LEFT JOIN Room r ON a.Room_No = r.Room_No
            WHERE s.Student_ID = %s
        """, (session['user_id'],))
        profile = cursor.fetchone()
        cursor.close()
        conn.close()
        return render_template('student_profile.html', profile=profile)
    return redirect(url_for('student_dashboard'))

@app.route('/student/room_details')
@login_required('student')
def student_room_details():
    conn = get_db_connection()
    if conn:
        cursor = conn.cursor(dictionary=True)
        cursor.execute("""
            SELECT r.*, a.Allotment_Date,
                   GROUP_CONCAT(CONCAT(s.Name, ' (', s.Student_ID, ')') SEPARATOR ', ') as Roommates
            FROM Allotment a
            JOIN Room r ON a.Room_No = r.Room_No
            LEFT JOIN Allotment a2 ON r.Room_No = a2.Room_No AND a2.Status = 'Active' AND a2.Student_ID != %s
            LEFT JOIN Student s ON a2.Student_ID = s.Student_ID
            WHERE a.Student_ID = %s AND a.Status = 'Active'
            GROUP BY r.Room_No, a.Allotment_Date
        """, (session['user_id'], session['user_id']))
        room = cursor.fetchone()
        cursor.close()
        conn.close()
        return render_template('student_room_details.html', room=room)
    return redirect(url_for('student_dashboard'))

@app.route('/student/visitor_history')
@login_required('student')
def student_visitor_history():
    conn = get_db_connection()
    if conn:
        cursor = conn.cursor(dictionary=True)
        cursor.execute("""
            SELECT * FROM Visitor 
            WHERE Student_ID = %s 
            ORDER BY In_Time DESC
        """, (session['user_id'],))
        visitors = cursor.fetchall()
        cursor.close()
        conn.close()
        return render_template('student_visitor_history.html', visitors=visitors)
    return redirect(url_for('student_dashboard'))

@app.route('/student/room_change_request', methods=['GET', 'POST'])
@login_required('student')
def student_room_change():
    if request.method == 'POST':
        requested_room = request.form.get('requested_room')
        reason = request.form.get('reason')
        
        conn = get_db_connection()
        if conn:
            cursor = conn.cursor(dictionary=True)
            # Get current room
            cursor.execute("""
                SELECT Room_No FROM Allotment 
                WHERE Student_ID = %s AND Status = 'Active'
            """, (session['user_id'],))
            current = cursor.fetchone()
            
            if current:
                cursor.execute("""
                    INSERT INTO RoomChangeRequest 
                    (Student_ID, Current_Room, Requested_Room, Reason)
                    VALUES (%s, %s, %s, %s)
                """, (session['user_id'], current['Room_No'], requested_room, reason))
                conn.commit()
                flash('Room change request submitted successfully!', 'success')
            cursor.close()
            conn.close()
        return redirect(url_for('student_room_change'))
    
    # GET request - show form and available rooms
    conn = get_db_connection()
    available_rooms = []
    requests = []
    current_room = None
    
    if conn:
        cursor = conn.cursor(dictionary=True)
        
        # Get current room
        cursor.execute("""
            SELECT Room_No FROM Allotment 
            WHERE Student_ID = %s AND Status = 'Active'
        """, (session['user_id'],))
        current = cursor.fetchone()
        if current:
            current_room = current['Room_No']
        
        # Get available rooms
        cursor.execute("""
            SELECT * FROM Room 
            WHERE Occupancy_Status IN ('Vacant', 'Partially Occupied')
            AND Current_Occupancy < Capacity
            ORDER BY Block, Floor, Room_No
        """)
        available_rooms = cursor.fetchall()
        
        # Get previous requests
        cursor.execute("""
            SELECT * FROM RoomChangeRequest 
            WHERE Student_ID = %s 
            ORDER BY Request_Date DESC
        """, (session['user_id'],))
        requests = cursor.fetchall()
        
        cursor.close()
        conn.close()
    
    return render_template('student_room_change.html', 
                         available_rooms=available_rooms, 
                         requests=requests,
                         current_room=current_room)

@app.route('/student/maintenance_request', methods=['GET', 'POST'])
@login_required('student')
def student_maintenance():
    if request.method == 'POST':
        issue = request.form.get('issue')
        
        conn = get_db_connection()
        if conn:
            cursor = conn.cursor(dictionary=True)
            # Get current room
            cursor.execute("""
                SELECT Room_No FROM Allotment 
                WHERE Student_ID = %s AND Status = 'Active'
            """, (session['user_id'],))
            current = cursor.fetchone()
            
            if current:
                cursor.execute("""
                    INSERT INTO MaintenanceRequest (Student_ID, Room_No, Issue)
                    VALUES (%s, %s, %s)
                """, (session['user_id'], current['Room_No'], issue))
                conn.commit()
                flash('Maintenance request submitted successfully!', 'success')
            cursor.close()
            conn.close()
        return redirect(url_for('student_maintenance'))
    
    # GET request - show previous requests
    conn = get_db_connection()
    requests = []
    if conn:
        cursor = conn.cursor(dictionary=True)
        cursor.execute("""
            SELECT * FROM MaintenanceRequest 
            WHERE Student_ID = %s 
            ORDER BY Request_Date DESC
        """, (session['user_id'],))
        requests = cursor.fetchall()
        cursor.close()
        conn.close()
    
    return render_template('student_maintenance.html', requests=requests)

# ============================================
# VISITOR ROUTES
# ============================================

@app.route('/visitor/portal')
def visitor_portal():
    return render_template('visitor_portal.html')

@app.route('/visitor/register', methods=['GET', 'POST'])
def visitor_register():
    if request.method == 'POST':
        visitor_name = request.form.get('visitor_name')
        contact = request.form.get('contact')
        student_id = request.form.get('student_id')
        purpose = request.form.get('purpose')
        
        conn = get_db_connection()
        if conn:
            cursor = conn.cursor()
            cursor.execute("""
                INSERT INTO Visitor (Visitor_Name, Contact, Student_ID, Purpose, In_Time, Status)
                VALUES (%s, %s, %s, %s, NOW(), 'Pending')
            """, (visitor_name, contact, student_id, purpose))
            conn.commit()
            visit_id = cursor.lastrowid
            cursor.close()
            conn.close()
            
            session['visitor_id'] = visit_id
            session['visitor_name'] = visitor_name
            flash(f'Visit registered successfully! Your Visit ID is: {visit_id}', 'success')
            return redirect(url_for('visitor_portal'))
        
    # GET - show form with student list
    conn = get_db_connection()
    students = []
    if conn:
        cursor = conn.cursor(dictionary=True)
        cursor.execute("SELECT Student_ID, Name, Contact FROM Student ORDER BY Name")
        students = cursor.fetchall()
        cursor.close()
        conn.close()
    
    return render_template('visitor_register.html', students=students)

@app.route('/visitor/checkout', methods=['GET', 'POST'])
def visitor_checkout():
    if request.method == 'POST':
        visit_id = request.form.get('visit_id')
        
        conn = get_db_connection()
        if conn:
            cursor = conn.cursor()
            cursor.execute("""
                UPDATE Visitor 
                SET Out_Time = NOW(), Status = 'Completed'
                WHERE Visit_ID = %s AND Out_Time IS NULL
            """, (visit_id,))
            conn.commit()
            
            if cursor.rowcount > 0:
                flash('Check-out successful!', 'success')
            else:
                flash('Visit ID not found or already checked out', 'error')
            
            cursor.close()
            conn.close()
        return redirect(url_for('visitor_checkout'))
    
    return render_template('visitor_checkout.html')

@app.route('/visitor/history', methods=['GET', 'POST'])
def visitor_history():
    visitors = []
    if request.method == 'POST':
        contact = request.form.get('contact')
        
        conn = get_db_connection()
        if conn:
            cursor = conn.cursor(dictionary=True)
            cursor.execute("""
                SELECT v.*, s.Name as Student_Name 
                FROM Visitor v
                LEFT JOIN Student s ON v.Student_ID = s.Student_ID
                WHERE v.Contact = %s 
                ORDER BY v.In_Time DESC
            """, (contact,))
            visitors = cursor.fetchall()
            cursor.close()
            conn.close()
    
    return render_template('visitor_history.html', visitors=visitors)

# ============================================
# ADMIN ROUTES
# ============================================

@app.route('/admin/login', methods=['GET', 'POST'])
def admin_login():
    if request.method == 'POST':
        email = request.form.get('email')
        password = request.form.get('password')
        
        conn = get_db_connection()
        if conn:
            cursor = conn.cursor(dictionary=True)
            cursor.execute("SELECT * FROM Admin WHERE Email = %s AND Password = %s", 
                         (email, password))
            admin = cursor.fetchone()
            cursor.close()
            conn.close()
            
            if admin:
                session['user_id'] = admin['Admin_ID']
                session['user_type'] = 'admin'
                session['user_name'] = admin['Name']
                flash('Login successful!', 'success')
                return redirect(url_for('admin_dashboard'))
            else:
                flash('Invalid Email or Password', 'error')
        else:
            flash('Database connection error', 'error')
    
    return render_template('admin_login.html')

@app.route('/admin/dashboard')
@login_required('admin')
def admin_dashboard():
    conn = get_db_connection()
    analytics = {}
    
    if conn:
        cursor = conn.cursor(dictionary=True)
        cursor.execute("SELECT * FROM DashboardAnalytics")
        analytics = cursor.fetchone() or {}
        cursor.close()
        conn.close()
    
    return render_template('admin_dashboard.html', analytics=analytics)

@app.route('/admin/manage_students', methods=['GET', 'POST'])
@login_required('admin')
def admin_manage_students():
    if request.method == 'POST':
        action = request.form.get('action')
        
        conn = get_db_connection()
        if conn:
            cursor = conn.cursor()
            
            if action == 'add':
                cursor.execute("""
                    INSERT INTO Student (Student_ID, Name, Dept_ID, Year, Contact, Email, Password)
                    VALUES (%s, %s, %s, %s, %s, %s, %s)
                """, (
                    request.form.get('student_id'),
                    request.form.get('name'),
                    request.form.get('dept_id'),
                    request.form.get('year'),
                    request.form.get('contact'),
                    request.form.get('email'),
                    request.form.get('password')
                ))
                flash('Student added successfully!', 'success')
            
            elif action == 'update':
                cursor.execute("""
                    UPDATE Student 
                    SET Name = %s, Dept_ID = %s, Year = %s, Contact = %s, Email = %s
                    WHERE Student_ID = %s
                """, (
                    request.form.get('name'),
                    request.form.get('dept_id'),
                    request.form.get('year'),
                    request.form.get('contact'),
                    request.form.get('email'),
                    request.form.get('student_id')
                ))
                flash('Student updated successfully!', 'success')
            
            elif action == 'delete':
                cursor.execute("DELETE FROM Student WHERE Student_ID = %s", 
                             (request.form.get('student_id'),))
                flash('Student deleted successfully!', 'success')
            
            conn.commit()
            cursor.close()
            conn.close()
        
        return redirect(url_for('admin_manage_students'))
    
    # GET - show all students
    conn = get_db_connection()
    students = []
    departments = []
    
    if conn:
        cursor = conn.cursor(dictionary=True)
        cursor.execute("""
            SELECT s.*, d.Dept_Name 
            FROM Student s
            LEFT JOIN Department d ON s.Dept_ID = d.Dept_ID
            ORDER BY s.Student_ID
        """)
        students = cursor.fetchall()
        
        cursor.execute("SELECT * FROM Department ORDER BY Dept_Name")
        departments = cursor.fetchall()
        
        cursor.close()
        conn.close()
    
    return render_template('admin_students.html', students=students, departments=departments)

@app.route('/admin/allocate_room', methods=['GET', 'POST'])
@login_required('admin')
def admin_allocate_room():
    if request.method == 'POST':
        student_id = request.form.get('student_id')
        room_no = request.form.get('room_no')
        
        conn = get_db_connection()
        if conn:
            cursor = conn.cursor()
            cursor.execute("""
                INSERT INTO Allotment (Student_ID, Room_No, Allotment_Date, Status)
                VALUES (%s, %s, CURDATE(), 'Active')
            """, (student_id, room_no))
            conn.commit()
            flash('Room allocated successfully!', 'success')
            cursor.close()
            conn.close()
        
        return redirect(url_for('admin_allocate_room'))
    
    # GET - show unallocated students and available rooms
    conn = get_db_connection()
    unallocated_students = []
    available_rooms = []
    
    if conn:
        cursor = conn.cursor(dictionary=True)
        
        cursor.execute("""
            SELECT s.* FROM Student s
            LEFT JOIN Allotment a ON s.Student_ID = a.Student_ID AND a.Status = 'Active'
            WHERE a.Allotment_ID IS NULL
            ORDER BY s.Name
        """)
        unallocated_students = cursor.fetchall()
        
        cursor.execute("""
            SELECT * FROM Room 
            WHERE Current_Occupancy < Capacity
            ORDER BY Block, Floor, Room_No
        """)
        available_rooms = cursor.fetchall()
        
        cursor.close()
        conn.close()
    
    return render_template('admin_allocate.html', 
                         students=unallocated_students, 
                         rooms=available_rooms)

@app.route('/admin/vacate_room', methods=['POST'])
@login_required('admin')
def admin_vacate_room():
    student_id = request.form.get('student_id')
    
    conn = get_db_connection()
    if conn:
        cursor = conn.cursor()
        cursor.execute("""
            UPDATE Allotment 
            SET Status = 'Vacated'
            WHERE Student_ID = %s AND Status = 'Active'
        """, (student_id,))
        conn.commit()
        flash('Room vacated successfully!', 'success')
        cursor.close()
        conn.close()
    
    return redirect(url_for('admin_view_rooms'))

@app.route('/admin/view_rooms')
@login_required('admin')
def admin_view_rooms():
    conn = get_db_connection()
    rooms = []
    
    if conn:
        cursor = conn.cursor(dictionary=True)
        cursor.execute("""
            SELECT r.*, 
                   GROUP_CONCAT(CONCAT(s.Name, ' (', s.Student_ID, ')') SEPARATOR ', ') as Occupants
            FROM Room r
            LEFT JOIN Allotment a ON r.Room_No = a.Room_No AND a.Status = 'Active'
            LEFT JOIN Student s ON a.Student_ID = s.Student_ID
            GROUP BY r.Room_No
            ORDER BY r.Block, r.Floor, r.Room_No
        """)
        rooms = cursor.fetchall()
        cursor.close()
        conn.close()
    
    return render_template('admin_rooms.html', rooms=rooms)

@app.route('/admin/visitor_logs')
@login_required('admin')
def admin_visitor_logs():
    conn = get_db_connection()
    visitors = []
    
    if conn:
        cursor = conn.cursor(dictionary=True)
        cursor.execute("""
            SELECT v.*, s.Name as Student_Name, s.Contact as Student_Contact
            FROM Visitor v
            LEFT JOIN Student s ON v.Student_ID = s.Student_ID
            ORDER BY v.In_Time DESC
            LIMIT 100
        """)
        visitors = cursor.fetchall()
        cursor.close()
        conn.close()
    
    return render_template('admin_visitors.html', visitors=visitors)

@app.route('/admin/approve_visitor/<int:visit_id>')
@login_required('admin')
def admin_approve_visitor(visit_id):
    conn = get_db_connection()
    if conn:
        cursor = conn.cursor()
        cursor.execute("UPDATE Visitor SET Status = 'Approved' WHERE Visit_ID = %s", (visit_id,))
        conn.commit()
        flash('Visitor approved successfully!', 'success')
        cursor.close()
        conn.close()
    
    return redirect(url_for('admin_visitor_logs'))

@app.route('/admin/reject_visitor/<int:visit_id>')
@login_required('admin')
def admin_reject_visitor(visit_id):
    conn = get_db_connection()
    if conn:
        cursor = conn.cursor()
        cursor.execute("UPDATE Visitor SET Status = 'Rejected' WHERE Visit_ID = %s", (visit_id,))
        conn.commit()
        flash('Visitor rejected!', 'success')
        cursor.close()
        conn.close()
    
    return redirect(url_for('admin_visitor_logs'))

@app.route('/admin/room_change_requests')
@login_required('admin')
def admin_room_change_requests():
    conn = get_db_connection()
    requests = []
    
    if conn:
        cursor = conn.cursor(dictionary=True)
        cursor.execute("""
            SELECT rcr.*, s.Name as Student_Name, s.Contact
            FROM RoomChangeRequest rcr
            JOIN Student s ON rcr.Student_ID = s.Student_ID
            ORDER BY rcr.Request_Date DESC
        """)
        requests = cursor.fetchall()
        cursor.close()
        conn.close()
    
    return render_template('admin_room_changes.html', requests=requests)

@app.route('/admin/approve_room_change/<int:request_id>')
@login_required('admin')
def admin_approve_room_change(request_id):
    conn = get_db_connection()
    if conn:
        cursor = conn.cursor(dictionary=True)
        
        # Get request details
        cursor.execute("""
            SELECT * FROM RoomChangeRequest WHERE Request_ID = %s
        """, (request_id,))
        req = cursor.fetchone()
        
        if req:
            # Update old allotment
            cursor.execute("""
                UPDATE Allotment 
                SET Status = 'Vacated'
                WHERE Student_ID = %s AND Room_No = %s AND Status = 'Active'
            """, (req['Student_ID'], req['Current_Room']))
            
            # Create new allotment
            cursor.execute("""
                INSERT INTO Allotment (Student_ID, Room_No, Allotment_Date, Status)
                VALUES (%s, %s, CURDATE(), 'Active')
            """, (req['Student_ID'], req['Requested_Room']))
            
            # Update request status
            cursor.execute("""
                UPDATE RoomChangeRequest 
                SET Status = 'Approved', Admin_ID = %s, Response_Date = NOW()
                WHERE Request_ID = %s
            """, (session['user_id'], request_id))
            
            conn.commit()
            flash('Room change approved and processed!', 'success')
        
        cursor.close()
        conn.close()
    
    return redirect(url_for('admin_room_change_requests'))

@app.route('/admin/reject_room_change/<int:request_id>')
@login_required('admin')
def admin_reject_room_change(request_id):
    conn = get_db_connection()
    if conn:
        cursor = conn.cursor()
        cursor.execute("""
            UPDATE RoomChangeRequest 
            SET Status = 'Rejected', Admin_ID = %s, Response_Date = NOW()
            WHERE Request_ID = %s
        """, (session['user_id'], request_id))
        conn.commit()
        flash('Room change request rejected!', 'success')
        cursor.close()
        conn.close()
    
    return redirect(url_for('admin_room_change_requests'))

@app.route('/admin/maintenance_requests')
@login_required('admin')
def admin_maintenance_requests():
    conn = get_db_connection()
    requests = []
    
    if conn:
        cursor = conn.cursor(dictionary=True)
        cursor.execute("""
            SELECT mr.*, s.Name as Student_Name, s.Contact
            FROM MaintenanceRequest mr
            JOIN Student s ON mr.Student_ID = s.Student_ID
            ORDER BY mr.Request_Date DESC
        """)
        requests = cursor.fetchall()
        cursor.close()
        conn.close()
    
    return render_template('admin_maintenance.html', requests=requests)

@app.route('/admin/update_maintenance/<int:request_id>/<status>')
@login_required('admin')
def admin_update_maintenance(request_id, status):
    conn = get_db_connection()
    if conn:
        cursor = conn.cursor()
        if status == 'Resolved':
            cursor.execute("""
                UPDATE MaintenanceRequest 
                SET Status = %s, Resolution_Date = NOW()
                WHERE Request_ID = %s
            """, (status, request_id))
        else:
            cursor.execute("""
                UPDATE MaintenanceRequest 
                SET Status = %s
                WHERE Request_ID = %s
            """, (status, request_id))
        conn.commit()
        flash(f'Maintenance status updated to {status}!', 'success')
        cursor.close()
        conn.close()
    
    return redirect(url_for('admin_maintenance_requests'))

@app.route('/admin/reports')
@login_required('admin')
def admin_reports():
    conn = get_db_connection()
    reports = {}
    
    if conn:
        cursor = conn.cursor(dictionary=True)
        
        # Room Occupancy Report
        cursor.callproc('RoomOccupancyReport')
        for result in cursor.stored_results():
            reports['room_occupancy'] = result.fetchall()
        
        # Maintenance Report
        cursor.callproc('MaintenanceReport')
        stored_results = list(cursor.stored_results())
        if len(stored_results) >= 2:
            reports['maintenance_summary'] = stored_results[0].fetchall()
            reports['pending_maintenance'] = stored_results[1].fetchall()
        
        # Daily Visitor Summary (today)
        cursor.callproc('DailyVisitorSummary', (date.today(),))
        stored_results = list(cursor.stored_results())
        if len(stored_results) >= 2:
            reports['visitor_summary'] = stored_results[0].fetchall()
            reports['visitor_details'] = stored_results[1].fetchall()
        
        cursor.close()
        conn.close()
    
    return render_template('admin_reports.html', reports=reports)

@app.route('/admin/manage_wardens', methods=['GET', 'POST'])
@login_required('admin')
def admin_manage_wardens():
    if request.method == 'POST':
        action = request.form.get('action')
        
        conn = get_db_connection()
        if conn:
            cursor = conn.cursor()
            
            if action == 'add':
                cursor.execute("""
                    INSERT INTO Admin (Name, Email, Password, Phone)
                    VALUES (%s, %s, %s, %s)
                """, (
                    request.form.get('name'),
                    request.form.get('email'),
                    request.form.get('password'),
                    request.form.get('phone')
                ))
                flash('Warden added successfully!', 'success')
            
            elif action == 'update':
                cursor.execute("""
                    UPDATE Admin 
                    SET Name = %s, Email = %s, Phone = %s
                    WHERE Admin_ID = %s
                """, (
                    request.form.get('name'),
                    request.form.get('email'),
                    request.form.get('phone'),
                    request.form.get('admin_id')
                ))
                flash('Warden updated successfully!', 'success')
            
            conn.commit()
            cursor.close()
            conn.close()
        
        return redirect(url_for('admin_manage_wardens'))
    
    # GET - show all wardens
    conn = get_db_connection()
    wardens = []
    
    if conn:
        cursor = conn.cursor(dictionary=True)
        cursor.execute("SELECT * FROM Admin ORDER BY Name")
        wardens = cursor.fetchall()
        cursor.close()
        conn.close()
    
    return render_template('admin_wardens.html', wardens=wardens)

# ============================================
# ERROR HANDLERS
# ============================================

@app.errorhandler(404)
def page_not_found(e):
    return render_template('404.html'), 404

@app.errorhandler(500)
def internal_error(e):
    return render_template('500.html'), 500

if __name__ == '__main__':
    app.run(debug=True, host='0.0.0.0', port=5000)

