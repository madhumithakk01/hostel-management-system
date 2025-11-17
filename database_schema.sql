-- Hostel Management Database System
-- Database Schema with Tables, Triggers, and Stored Procedures

DROP DATABASE IF EXISTS hostel_management;
CREATE DATABASE hostel_management;
USE hostel_management;

-- ============================================
-- TABLE DEFINITIONS
-- ============================================

-- Admin/Warden Table
CREATE TABLE Admin (
    Admin_ID INT PRIMARY KEY AUTO_INCREMENT,
    Name VARCHAR(100) NOT NULL,
    Email VARCHAR(100) UNIQUE NOT NULL,
    Password VARCHAR(255) NOT NULL,
    Phone VARCHAR(15),
    Created_At TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

-- Department Table
CREATE TABLE Department (
    Dept_ID INT PRIMARY KEY AUTO_INCREMENT,
    Dept_Name VARCHAR(100) NOT NULL UNIQUE
);

-- Student Table
CREATE TABLE Student (
    Student_ID VARCHAR(20) PRIMARY KEY,
    Name VARCHAR(100) NOT NULL,
    Dept_ID INT,
    Year INT CHECK (Year BETWEEN 1 AND 4),
    Contact VARCHAR(15),
    Email VARCHAR(100),
    Password VARCHAR(255) NOT NULL,
    Created_At TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (Dept_ID) REFERENCES Department(Dept_ID) ON DELETE SET NULL
);

-- Room Table
CREATE TABLE Room (
    Room_No VARCHAR(10) PRIMARY KEY,
    Room_Type VARCHAR(20) CHECK (Room_Type IN ('Single', 'Double', 'Triple', 'Quad')),
    Capacity INT NOT NULL,
    Current_Occupancy INT DEFAULT 0,
    Occupancy_Status VARCHAR(20) DEFAULT 'Vacant' CHECK (Occupancy_Status IN ('Vacant', 'Partially Occupied', 'Occupied')),
    Floor INT,
    Block VARCHAR(5)
);

-- Room Allotment Table
CREATE TABLE Allotment (
    Allotment_ID INT PRIMARY KEY AUTO_INCREMENT,
    Student_ID VARCHAR(20),
    Room_No VARCHAR(10),
    Allotment_Date DATE NOT NULL,
    Status VARCHAR(20) DEFAULT 'Active' CHECK (Status IN ('Active', 'Vacated')),
    FOREIGN KEY (Student_ID) REFERENCES Student(Student_ID) ON DELETE CASCADE,
    FOREIGN KEY (Room_No) REFERENCES Room(Room_No) ON DELETE CASCADE
);

-- Visitor Table
CREATE TABLE Visitor (
    Visit_ID INT PRIMARY KEY AUTO_INCREMENT,
    Visitor_Name VARCHAR(100) NOT NULL,
    Contact VARCHAR(15) NOT NULL,
    Student_ID VARCHAR(20),
    Purpose VARCHAR(255),
    In_Time DATETIME NOT NULL,
    Out_Time DATETIME,
    Status VARCHAR(20) DEFAULT 'Pending' CHECK (Status IN ('Pending', 'Approved', 'Rejected', 'Completed')),
    FOREIGN KEY (Student_ID) REFERENCES Student(Student_ID) ON DELETE SET NULL
);

-- Room Change Request Table
CREATE TABLE RoomChangeRequest (
    Request_ID INT PRIMARY KEY AUTO_INCREMENT,
    Student_ID VARCHAR(20),
    Current_Room VARCHAR(10),
    Requested_Room VARCHAR(10),
    Reason TEXT,
    Request_Date DATETIME DEFAULT CURRENT_TIMESTAMP,
    Status VARCHAR(20) DEFAULT 'Pending' CHECK (Status IN ('Pending', 'Approved', 'Rejected')),
    Admin_ID INT,
    Response_Date DATETIME,
    FOREIGN KEY (Student_ID) REFERENCES Student(Student_ID) ON DELETE CASCADE,
    FOREIGN KEY (Current_Room) REFERENCES Room(Room_No) ON DELETE SET NULL,
    FOREIGN KEY (Requested_Room) REFERENCES Room(Room_No) ON DELETE SET NULL,
    FOREIGN KEY (Admin_ID) REFERENCES Admin(Admin_ID) ON DELETE SET NULL
);

-- Maintenance Request Table
CREATE TABLE MaintenanceRequest (
    Request_ID INT PRIMARY KEY AUTO_INCREMENT,
    Student_ID VARCHAR(20),
    Room_No VARCHAR(10),
    Issue TEXT NOT NULL,
    Request_Date DATETIME DEFAULT CURRENT_TIMESTAMP,
    Status VARCHAR(20) DEFAULT 'Pending' CHECK (Status IN ('Pending', 'In Progress', 'Resolved')),
    Resolution_Date DATETIME,
    FOREIGN KEY (Student_ID) REFERENCES Student(Student_ID) ON DELETE CASCADE,
    FOREIGN KEY (Room_No) REFERENCES Room(Room_No) ON DELETE SET NULL
);

-- ============================================
-- TRIGGERS
-- ============================================

-- Trigger: Auto-update room occupancy status when student is allocated
DELIMITER //
CREATE TRIGGER after_allotment_insert
AFTER INSERT ON Allotment
FOR EACH ROW
BEGIN
    DECLARE room_capacity INT;
    DECLARE current_count INT;
    
    IF NEW.Status = 'Active' THEN
        -- Get room capacity
        SELECT Capacity INTO room_capacity FROM Room WHERE Room_No = NEW.Room_No;
        
        -- Update current occupancy
        UPDATE Room 
        SET Current_Occupancy = Current_Occupancy + 1
        WHERE Room_No = NEW.Room_No;
        
        -- Get updated count
        SELECT Current_Occupancy INTO current_count FROM Room WHERE Room_No = NEW.Room_No;
        
        -- Update occupancy status
        IF current_count >= room_capacity THEN
            UPDATE Room SET Occupancy_Status = 'Occupied' WHERE Room_No = NEW.Room_No;
        ELSEIF current_count > 0 THEN
            UPDATE Room SET Occupancy_Status = 'Partially Occupied' WHERE Room_No = NEW.Room_No;
        END IF;
    END IF;
END//
DELIMITER ;

-- Trigger: Auto-update room occupancy status when allotment is vacated
DELIMITER //
CREATE TRIGGER after_allotment_update
AFTER UPDATE ON Allotment
FOR EACH ROW
BEGIN
    DECLARE room_capacity INT;
    DECLARE current_count INT;
    
    IF OLD.Status = 'Active' AND NEW.Status = 'Vacated' THEN
        -- Decrease occupancy
        UPDATE Room 
        SET Current_Occupancy = GREATEST(Current_Occupancy - 1, 0)
        WHERE Room_No = OLD.Room_No;
        
        -- Get updated count and capacity
        SELECT Current_Occupancy, Capacity INTO current_count, room_capacity 
        FROM Room WHERE Room_No = OLD.Room_No;
        
        -- Update occupancy status
        IF current_count = 0 THEN
            UPDATE Room SET Occupancy_Status = 'Vacant' WHERE Room_No = OLD.Room_No;
        ELSEIF current_count < room_capacity THEN
            UPDATE Room SET Occupancy_Status = 'Partially Occupied' WHERE Room_No = OLD.Room_No;
        END IF;
    END IF;
END//
DELIMITER ;

-- ============================================
-- STORED PROCEDURES
-- ============================================

-- Stored Procedure: Daily Visitor Summary
DELIMITER //
CREATE PROCEDURE DailyVisitorSummary(IN report_date DATE)
BEGIN
    SELECT 
        DATE(In_Time) AS Visit_Date,
        COUNT(*) AS Total_Visits,
        COUNT(DISTINCT Student_ID) AS Students_Visited,
        COUNT(CASE WHEN Status = 'Completed' THEN 1 END) AS Completed_Visits,
        COUNT(CASE WHEN Status = 'Approved' AND Out_Time IS NULL THEN 1 END) AS Active_Visits,
        MIN(In_Time) AS First_Visit_Time,
        MAX(COALESCE(Out_Time, In_Time)) AS Last_Activity_Time
    FROM Visitor
    WHERE DATE(In_Time) = report_date
    GROUP BY DATE(In_Time);
    
    -- Detailed visitor list for the day
    SELECT 
        v.Visit_ID,
        v.Visitor_Name,
        v.Contact,
        v.Student_ID,
        s.Name AS Student_Name,
        v.Purpose,
        TIME(v.In_Time) AS Check_In,
        TIME(v.Out_Time) AS Check_Out,
        v.Status,
        TIMESTAMPDIFF(MINUTE, v.In_Time, COALESCE(v.Out_Time, NOW())) AS Duration_Minutes
    FROM Visitor v
    LEFT JOIN Student s ON v.Student_ID = s.Student_ID
    WHERE DATE(v.In_Time) = report_date
    ORDER BY v.In_Time DESC;
END//
DELIMITER ;

-- Stored Procedure: Room Occupancy Report
DELIMITER //
CREATE PROCEDURE RoomOccupancyReport()
BEGIN
    SELECT 
        Room_Type,
        COUNT(*) AS Total_Rooms,
        SUM(CASE WHEN Occupancy_Status = 'Vacant' THEN 1 ELSE 0 END) AS Vacant_Rooms,
        SUM(CASE WHEN Occupancy_Status = 'Partially Occupied' THEN 1 ELSE 0 END) AS Partial_Rooms,
        SUM(CASE WHEN Occupancy_Status = 'Occupied' THEN 1 ELSE 0 END) AS Full_Rooms,
        SUM(Current_Occupancy) AS Total_Students,
        SUM(Capacity) AS Total_Capacity,
        ROUND((SUM(Current_Occupancy) / SUM(Capacity)) * 100, 2) AS Occupancy_Percentage
    FROM Room
    GROUP BY Room_Type
    WITH ROLLUP;
END//
DELIMITER ;

-- Stored Procedure: Student Analytics
DELIMITER //
CREATE PROCEDURE StudentAnalytics()
BEGIN
    -- Total students by department and year
    SELECT 
        d.Dept_Name,
        s.Year,
        COUNT(*) AS Student_Count
    FROM Student s
    LEFT JOIN Department d ON s.Dept_ID = d.Dept_ID
    GROUP BY d.Dept_Name, s.Year
    ORDER BY d.Dept_Name, s.Year;
    
    -- Students with most visitors
    SELECT 
        s.Student_ID,
        s.Name,
        COUNT(v.Visit_ID) AS Total_Visitors,
        COUNT(CASE WHEN v.Status = 'Completed' THEN 1 END) AS Completed_Visits
    FROM Student s
    LEFT JOIN Visitor v ON s.Student_ID = v.Student_ID
    GROUP BY s.Student_ID, s.Name
    HAVING Total_Visitors > 0
    ORDER BY Total_Visitors DESC
    LIMIT 10;
END//
DELIMITER ;

-- Stored Procedure: Maintenance Report
DELIMITER //
CREATE PROCEDURE MaintenanceReport()
BEGIN
    SELECT 
        Status,
        COUNT(*) AS Request_Count,
        COUNT(DISTINCT Room_No) AS Affected_Rooms,
        AVG(CASE 
            WHEN Status = 'Resolved' THEN TIMESTAMPDIFF(HOUR, Request_Date, Resolution_Date)
            ELSE NULL 
        END) AS Avg_Resolution_Hours
    FROM MaintenanceRequest
    GROUP BY Status;
    
    -- Pending maintenance requests
    SELECT 
        mr.Request_ID,
        mr.Student_ID,
        s.Name AS Student_Name,
        mr.Room_No,
        mr.Issue,
        mr.Request_Date,
        DATEDIFF(NOW(), mr.Request_Date) AS Days_Pending
    FROM MaintenanceRequest mr
    LEFT JOIN Student s ON mr.Student_ID = s.Student_ID
    WHERE mr.Status IN ('Pending', 'In Progress')
    ORDER BY mr.Request_Date;
END//
DELIMITER ;

-- ============================================
-- VIEWS
-- ============================================

-- View: Student Room Details
CREATE VIEW StudentRoomView AS
SELECT 
    s.Student_ID,
    s.Name AS Student_Name,
    s.Contact,
    d.Dept_Name,
    s.Year,
    r.Room_No,
    r.Room_Type,
    r.Block,
    r.Floor,
    a.Allotment_Date
FROM Student s
LEFT JOIN Allotment a ON s.Student_ID = a.Student_ID AND a.Status = 'Active'
LEFT JOIN Room r ON a.Room_No = r.Room_No
LEFT JOIN Department d ON s.Dept_ID = d.Dept_ID;

-- View: Analytics Dashboard Data
CREATE VIEW DashboardAnalytics AS
SELECT 
    (SELECT COUNT(*) FROM Student) AS Total_Students,
    (SELECT COUNT(*) FROM Room WHERE Occupancy_Status = 'Vacant') AS Vacant_Rooms,
    (SELECT COUNT(*) FROM Room WHERE Occupancy_Status = 'Occupied') AS Occupied_Rooms,
    (SELECT COUNT(*) FROM Visitor WHERE DATE(In_Time) = CURDATE()) AS Today_Visitors,
    (SELECT COUNT(*) FROM Visitor WHERE Status = 'Approved' AND Out_Time IS NULL) AS Active_Visitors,
    (SELECT COUNT(*) FROM MaintenanceRequest WHERE Status IN ('Pending', 'In Progress')) AS Pending_Maintenance,
    (SELECT COUNT(*) FROM RoomChangeRequest WHERE Status = 'Pending') AS Pending_Room_Changes;

-- ============================================
-- SAMPLE DATA
-- ============================================

-- Insert Departments
INSERT INTO Department (Dept_Name) VALUES 
('Computer Science'), 
('Electronics'), 
('Mechanical'), 
('Civil'), 
('Information Technology');

-- Insert Admin
INSERT INTO Admin (Name, Email, Password, Phone) VALUES 
('Admin User', 'admin@hostel.com', 'xxx_admin_password_xxx', '9876543210');

-- Insert Rooms
INSERT INTO Room (Room_No, Room_Type, Capacity, Floor, Block) VALUES
-- Block A - Single Rooms
('A101', 'Single', 1, 1, 'A'),
('A102', 'Single', 1, 1, 'A'),
('A103', 'Double', 2, 1, 'A'),
('A104', 'Double', 2, 1, 'A'),
('A201', 'Double', 2, 2, 'A'),
('A202', 'Double', 2, 2, 'A'),
('A203', 'Triple', 3, 2, 'A'),
('A204', 'Triple', 3, 2, 'A'),
-- Block B - Larger Rooms
('B101', 'Triple', 3, 1, 'B'),
('B102', 'Triple', 3, 1, 'B'),
('B103', 'Quad', 4, 1, 'B'),
('B104', 'Quad', 4, 1, 'B'),
('B201', 'Double', 2, 2, 'B'),
('B202', 'Double', 2, 2, 'B'),
('B203', 'Triple', 3, 2, 'B'),
('B204', 'Quad', 4, 2, 'B');

-- Insert Sample Students
INSERT INTO Student (Student_ID, Name, Dept_ID, Year, Contact, Email, Password) VALUES
('CS001', 'Rahul Kumar', 1, 2, '9876543211', 'rahul@student.com', 'xxx_student_password_xxx'),
('CS002', 'Priya Sharma', 1, 3, '9876543212', 'priya@student.com', 'xxx_student_password_xxx'),
('EC001', 'Amit Patel', 2, 1, '9876543213', 'amit@student.com', 'xxx_student_password_xxx'),
('ME001', 'Sneha Reddy', 3, 2, '9876543214', 'sneha@student.com', 'xxx_student_password_xxx'),
('IT001', 'Vikram Singh', 5, 4, '9876543215', 'vikram@student.com', 'xxx_student_password_xxx'),
('CS003', 'Ananya Das', 1, 1, '9876543216', 'ananya@student.com', 'xxx_student_password_xxx'),
('EC002', 'Rohan Mehta', 2, 2, '9876543217', 'rohan@student.com', 'xxx_student_password_xxx'),
('CV001', 'Lakshmi Iyer', 4, 3, '9876543218', 'lakshmi@student.com', 'xxx_student_password_xxx');

-- Insert Sample Allotments
INSERT INTO Allotment (Student_ID, Room_No, Allotment_Date, Status) VALUES
('CS001', 'A103', '2024-08-01', 'Active'),
('CS002', 'A201', '2024-08-01', 'Active'),
('EC001', 'B101', '2024-08-01', 'Active'),
('ME001', 'A103', '2024-08-01', 'Active'),
('IT001', 'B103', '2024-08-01', 'Active'),
('CS003', 'A201', '2024-08-01', 'Active');

-- Insert Sample Visitors
INSERT INTO Visitor (Visitor_Name, Contact, Student_ID, Purpose, In_Time, Out_Time, Status) VALUES
('Ramesh Kumar', '9123456789', 'CS001', 'Family Visit', '2024-11-01 10:00:00', '2024-11-01 12:00:00', 'Completed'),
('Sunita Sharma', '9123456788', 'CS002', 'Parent Meeting', '2024-11-02 14:00:00', '2024-11-02 16:00:00', 'Completed'),
('Arun Patel', '9123456787', 'EC001', 'Friend Visit', '2024-11-04 11:00:00', NULL, 'Approved');

-- Insert Sample Maintenance Requests
INSERT INTO MaintenanceRequest (Student_ID, Room_No, Issue, Status) VALUES
('CS001', 'A103', 'Fan not working properly', 'Pending'),
('CS002', 'A201', 'Leaking tap in bathroom', 'In Progress'),
('IT001', 'B103', 'Door lock needs repair', 'Resolved');

SELECT 'Database schema created successfully!' AS Status;

