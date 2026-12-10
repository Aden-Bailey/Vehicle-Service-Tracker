# Vehicle Service Tracker

## Project Overview

The Vehicle Service Tracker is a secure web application
that allows users to manage vehicles, track maintenance
records, and monitor vehicle-related expenses.

This application was developed for the CY310 Security & Assurance
course using Secure Software Development Life Cycle
(Secure SDLC) principles.

## Objectives

- Provide secure user registration and authentication.
- Allow users to manage their personal vehicles.
- Track vehicle maintenance history and expenses.
- Protect user information from unauthorized access.
- Demonstrate secure software development practices.

## Application Features

- User registration and login
- Vehicle creation, editing, and deletion
- Maintenance record creation and deletion
- Individual vehicle service history
- Maintenance expense dashboard
- Visual expense breakdown
- Security event audit logging

## Technologies Used

| Technology | Purpose |
|---|---|
| Python | Backend programming |
| Flask | Web application framework |
| SQLite | Database management |
| HTML/CSS | User interface |
| Jinja2 | Dynamic HTML templates |
| Werkzeug | Password hashing |
| Flask-WTF | CSRF protection |
| Flask-Limiter | Login rate limiting |
| pytest | Automated testing |
| Nmap | Network service assessment |
| pip-audit | Dependency vulnerability scanning |
| PlantUML | System architecture modeling |

## Security Features

- Secure password hashing
- Minimum password length of 12 characters
- Parameterized SQL queries
- Cross-Site Request Forgery protection
- Login rate limiting
- User-based access control
- Server-side input validation
- Session expiration
- HTTPOnly and SameSite cookies
- Security audit logging
- Environment-based secret key storage

## System Architecture

![System Architecture](docs/System_Architecture.png)

## Database Design

The SQLite database contains four primary tables:

- users
- vehicles
- service_records
- audit_logs

Foreign key relationships maintain data integrity
between users, vehicles, and maintenance records.

## Installation Instructions

### 1. Create a virtual environment

    python -m venv .venv

### 2. Activate the virtual environment

Windows PowerShell:

    .\.venv\Scripts\Activate.ps1

### 3. Install dependencies

    python -m pip install -r requirements.txt

### 4. Configure the environment

Create a .env file containing a unique SECRET_KEY.

Generate a secure random key using:

    python -c "import secrets; print(secrets.token_hex(32))"

Store the generated value in .env:

    SECRET_KEY=your_generated_key

Never commit the .env file to version control.

### 5. Initialize the database

    python database.py

### 6. Start the application

    python -m flask --app app run --port 5001

Open the following address in a web browser:

    http://127.0.0.1:5001

## Automated Testing

Run the automated tests:

    python -m pytest -v

Generate a coverage report:

    python -m pytest --cov=app --cov=database --cov-report=term-missing -v

Recorded testing results:

- Total tests: 19
- Passed: 19
- Failed: 0
- Overall statement coverage: 85%
- Application coverage: 84%
- Database coverage: 90%

## Security Validation

The following security behaviors were successfully tested:

- SQL injection login prevention
- Login rate limiting
- Unauthenticated access prevention
- Vehicle ownership verification
- Unauthorized vehicle deletion prevention
- CSRF protection
- Password hashing
- Invalid input rejection

## Vulnerability Assessment

Nmap identified the application's HTTP service on
localhost port 5001.

The initial dependency audit identified 12 vulnerability
entries representing six unique vulnerability IDs in pip.

After updating pip, the subsequent dependency audit
reported no known vulnerabilities.

See SECURITY.md for additional security assessment details.

## Current Limitations

The application is intended for local development and
educational demonstration. It is not configured for
production deployment.

The current implementation uses local HTTP, a Flask
development server, and in-memory rate-limit storage.

## Future Improvements

- HTTPS deployment
- Multi-factor authentication
- Persistent rate-limit storage
- Automated database backups
- Maintenance reminder notifications
- Exportable maintenance reports
- Mobile interface improvements
- Additional security testing

## Author

Aden Bailey

CY310 Security & Assurance

Fall 2026
