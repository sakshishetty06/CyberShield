
# CyberShield
### Cybersecurity Incident Reporting and Management System

CyberShield is a web-based application designed to simplify cybersecurity incident reporting, tracking, assignment, and resolution.

The system provides a centralized platform where users can report security incidents and administrators can monitor, manage, assign, and resolve them.

## Features

- User Registration and Login
- Secure Password Hashing
- Role-Based Access Control (Admin and User)
- Cybersecurity Incident Reporting
- Incident Severity Classification
- Incident Status Tracking
- Incident Assignment to Team Members
- Incident Resolution Management
- Admin Dashboard
- User Dashboard
- Incident Statistics and Charts
- MySQL Database Integration

## Technologies Used

| Technology | Purpose |
|---|---|
| HTML | Page Structure |
| CSS | Styling |
| JavaScript | Frontend Interactions |
| Python | Backend Programming |
| Flask | Web Framework |
| MySQL | Database Management |
| Chart.js | Dashboard Charts |
| Git & GitHub | Version Control |

## Database

The project uses MySQL with the following main tables:

1. Users
2. Incident Types
3. Severity Levels
4. Incidents
5. Assignments
6. Resolutions

The database uses primary keys, foreign keys, constraints, and relationships to maintain data integrity.

## Installation and Setup

### 1. Clone the Repository

```bash
git clone https://github.com/sakshishetty06/CyberShield.git
```

### 2. Open the Project Folder

```bash
cd CyberShield
```

### 3. Create a Virtual Environment

```bash
python -m venv .venv
```

### 4. Activate the Virtual Environment

Windows:

```bash
.venv\Scripts\activate
```

### 5. Install Dependencies

```bash
python -m pip install -r requirements.txt
```

### 6. Configure Environment Variables

Create a `.env` file in the project root:

```text
FLASK_SECRET_KEY=your_secret_key
MYSQL_PASSWORD=your_mysql_password
FLASK_DEBUG=1
```

Replace the placeholders with your own values.

### 7. Set Up the Database

Create the MySQL database and execute the SQL script provided in the `database` folder.

### 8. Run the Application

```bash
python app.py
```

Open your browser and visit:

http://127.0.0.1:5000/

## Project Purpose

CyberShield aims to provide an organized and efficient approach to cybersecurity incident management while demonstrating database management concepts such as relational database design, normalization, SQL queries, joins, aggregate functions, nested queries, and views.

## Developed By

**Sakshi Shetty**

B.Tech – Computer Science and Engineering (Cybersecurity)

S-VYASA Deemed-to-be University
