# Hostel Management Database System

A comprehensive web-based hostel management system for room allotment and visitor tracking, built with Python Flask and MySQL.

## 📋 Project Overview

**Project Title**: Hostel Management Database System for Room Allotment and Visitor Tracking  
**Technology Stack**: Python Flask + MySQL + HTML/CSS  


---

## 🚀 Features

### Student Portal
- 👤 View personal profile and details
- 🚪 View room details and roommates
- 📋 View visitor history
- 🔄 Request room changes
- 🔧 Report maintenance issues

### Visitor Portal
- 📝 Register new visits
- ✅ Check-out after visits
- 📋 View visit history by contact number
- 🔍 Track visit status (Pending/Approved/Rejected/Completed)

### Admin Portal
- 👨‍🎓 Manage students (Add, Update, Delete)
- 🏠 Allocate rooms to students
- 🚪 View all rooms with occupancy status
- 👥 View and manage visitor logs
- ✅ Approve/Reject visitor requests
- 🔄 Approve/Reject room change requests
- 🔧 Manage maintenance requests
- 📊 Generate comprehensive reports
- 👨‍💼 Manage warden accounts

---

## 🛠️ Advanced Database Features

### Triggers (2)
- **after_allotment_insert**: Auto-updates room occupancy when student allocated
- **after_allotment_update**: Auto-updates room occupancy when student vacates

### Stored Procedures (4)
- **DailyVisitorSummary**: Generates detailed visitor statistics for any date
- **RoomOccupancyReport**: Provides room occupancy analysis by type
- **StudentAnalytics**: Shows student distribution and visitor statistics
- **MaintenanceReport**: Analyzes maintenance request patterns

### Views (2)
- **StudentRoomView**: Combined view of student and room information
- **DashboardAnalytics**: Real-time analytics for admin dashboard

---

## 📋 Prerequisites

- Python 3.8 or higher
- MySQL 8.0 or higher
- pip (Python package manager)

---

## 🔧 Installation & Setup

### Step 1: Clone or Download the Project
```bash
git clone <repository-url>
cd Project
```

### Step 2: Install Python Dependencies
```bash
pip install -r requirements.txt
```

### Step 3: Setup MySQL Database

1. **Start MySQL Server**
   - Open MySQL Workbench or command line
   - Ensure MySQL service is running

2. **Import Database Schema**
   ```sql
   -- Open MySQL Workbench or command line
   -- Run the database_schema.sql file
   source database_schema.sql;
   ```
   
   Or in MySQL Workbench:
   - File → Open SQL Script
   - Select `database_schema.sql`
   - Execute the script

3. **Update Database Configuration**
   
   Open `app.py` and update the database credentials:
   ```python
   DB_CONFIG = {
       'host': 'localhost',
       'user': 'root',
       'password': 'xxx_mysql_password_xxx',  # Change this to your MySQL password
       'database': 'hostel_management'
   }
   ```

4. **Update Secret Key**
   
   In `app.py`, update the secret key:
   ```python
   app.secret_key = 'xxx_secret_key_xxx_change_in_production'  # Change this
   ```

### Step 4: Run the Application
```bash
python app.py
```

The application will start on `http://localhost:5000`

---

## 🎯 Usage

### Default Login Credentials

**Note**: After setting up the database, you'll need to create admin and student accounts with proper passwords. The sample data includes placeholder passwords that should be updated.

**Student Login:**
- Student ID: `CS001`
- Password: Set during database setup (check `database_schema.sql`)

**Admin Login:**
- Email: `admin@hostel.com`
- Password: Set during database setup (check `database_schema.sql`)

**Visitor Portal:**
- No login required
- Register visits using contact number

---

## 📊 Database Schema

### Main Tables (8)

1. **Student**: Student information and credentials
2. **Room**: Room details with capacity and occupancy
3. **Allotment**: Room allocation records
4. **Visitor**: Visitor entry and exit logs
5. **RoomChangeRequest**: Student room change requests
6. **MaintenanceRequest**: Maintenance issue reports
7. **Admin**: Admin/Warden accounts
8. **Department**: Department master data

### Database Constraints
- ✅ Primary Keys on all tables
- ✅ Foreign Keys with CASCADE options
- ✅ CHECK constraints for data validation
- ✅ UNIQUE constraints for data consistency

### Sample Data Included
- 5 Departments (CS, EC, ME, CV, IT)
- 16 Rooms across 2 blocks
- 8 Sample students
- 1 Admin account
- Sample visitors and maintenance requests

---

## 📁 Project Structure

```
Project/
│
├── app.py                      # Flask application (850+ lines)
├── database_schema.sql         # Database setup script (550+ lines)
├── requirements.txt            # Python dependencies
├── README.md                   # This file
│
├── static/
│   └── css/
│       └── style.css          # Modern CSS styling (700+ lines)
│
└── templates/                  # 24 HTML pages
    ├── index.html             # Landing page
    ├── 404.html, 500.html     # Error pages
    │
    ├── student_login.html
    ├── student_dashboard.html
    ├── student_profile.html
    ├── student_room_details.html
    ├── student_visitor_history.html
    ├── student_room_change.html
    ├── student_maintenance.html
    │
    ├── visitor_portal.html
    ├── visitor_register.html
    ├── visitor_checkout.html
    ├── visitor_history.html
    │
    ├── admin_login.html
    ├── admin_dashboard.html
    ├── admin_students.html
    ├── admin_allocate.html
    ├── admin_rooms.html
    ├── admin_visitors.html
    ├── admin_room_changes.html
    ├── admin_maintenance.html
    ├── admin_reports.html
    └── admin_wardens.html
```

---

## 🔍 SQL Queries Reference

### Common SELECT Queries

**Student Profile with Department and Room:**
```sql
SELECT s.*, d.Dept_Name, r.Room_No, r.Room_Type, r.Block, r.Floor
FROM Student s
LEFT JOIN Department d ON s.Dept_ID = d.Dept_ID
LEFT JOIN Allotment a ON s.Student_ID = a.Student_ID AND a.Status = 'Active'
LEFT JOIN Room r ON a.Room_No = r.Room_No
WHERE s.Student_ID = 'CS001';
```

**Room Details with Roommates:**
```sql
SELECT r.*, a.Allotment_Date,
       GROUP_CONCAT(CONCAT(s.Name, ' (', s.Student_ID, ')') SEPARATOR ', ') as Roommates
FROM Allotment a
JOIN Room r ON a.Room_No = r.Room_No
LEFT JOIN Allotment a2 ON r.Room_No = a2.Room_No AND a2.Status = 'Active' AND a2.Student_ID != 'CS001'
LEFT JOIN Student s ON a2.Student_ID = s.Student_ID
WHERE a.Student_ID = 'CS001' AND a.Status = 'Active'
GROUP BY r.Room_No, a.Allotment_Date;
```

**Available Rooms:**
```sql
SELECT * FROM Room 
WHERE Current_Occupancy < Capacity
ORDER BY Block, Floor, Room_No;
```

### Stored Procedures Usage

**Daily Visitor Summary:**
```sql
CALL DailyVisitorSummary('2024-11-05');
```

**Room Occupancy Report:**
```sql
CALL RoomOccupancyReport();
```

**Maintenance Report:**
```sql
CALL MaintenanceReport();
```

### Views Usage

**Student Room View:**
```sql
SELECT * FROM StudentRoomView WHERE Student_ID = 'CS001';
```

**Dashboard Analytics:**
```sql
SELECT * FROM DashboardAnalytics;
```

---

## 🎨 Features Implemented

### Database Concepts

✅ **Complex Queries**
- JOIN operations for student-room relationships
- Subqueries for availability checks
- GROUP BY for analytics
- Aggregate functions (COUNT, SUM, AVG)

✅ **Triggers**
- Automatic room status updates
- Occupancy tracking

✅ **Stored Procedures**
- Daily visitor reports
- Room occupancy analysis
- Maintenance tracking

✅ **Views**
- Simplified data access
- Dashboard analytics

✅ **Constraints**
- Foreign keys for referential integrity
- CHECK constraints for data validation
- UNIQUE constraints for data consistency

### Web Application Features

✅ **User Authentication**
- Separate login systems for students and admin
- Session management
- Login required decorators

✅ **CRUD Operations**
- Create, Read, Update, Delete for all entities
- Form validation
- Transaction management

✅ **Responsive Design**
- Modern, gradient-based UI
- Mobile-friendly layout
- Color-coded status indicators

✅ **Real-time Updates**
- Live occupancy status
- Automatic timestamp recording
- Status tracking

---

## 🐛 Troubleshooting

### Database Connection Error
- Ensure MySQL server is running
- Check database credentials in `app.py`
- Verify database 'hostel_management' exists
- Make sure you've updated the password placeholder

### Module Not Found Error
- Run: `pip install -r requirements.txt`
- Ensure you're in the correct directory

### Port Already in Use
- Change port in `app.py`: `app.run(debug=True, port=5001)`

### Authentication Issues
- Verify that you've set up the database with proper passwords
- Check that sample data has been inserted correctly

---

## 📝 Testing the Application

1. **Test Student Features**
   - Login with a student account
   - View profile and room details
   - Submit room change request
   - Report maintenance issue

2. **Test Visitor Features**
   - Register a new visit
   - Note the Visit ID
   - Check out using the Visit ID
   - View history using contact number

3. **Test Admin Features**
   - Login as admin
   - View dashboard analytics
   - Allocate rooms to students
   - Approve visitor requests
   - Generate reports

---


## 🔐 Security Note

⚠️ **Important**: This is an academic project. For production use:
- Implement proper password hashing (use bcrypt or similar)
- Add CSRF protection
- Use environment variables for sensitive data (replace `xxx_*_xxx` placeholders)
- Add input validation and sanitization
- Implement rate limiting
- Use HTTPS
- Never commit actual passwords or secret keys to version control

**Before pushing to GitHub:**
- All sensitive information has been replaced with `xxx_*_xxx` placeholders
- Update these placeholders with your actual values before running the application

---

## 📧 Support

For any issues or questions:
1. Check the Troubleshooting section
2. Review error messages in the terminal
3. Verify database schema is imported correctly
4. Ensure all dependencies are installed
5. Make sure all `xxx_*_xxx` placeholders are replaced with actual values

---

## 📜 License

This is an academic project for educational purposes.

---

**Developed by**: K K Madhumitha  

