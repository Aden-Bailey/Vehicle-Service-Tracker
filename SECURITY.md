# Vehicle Service Tracker - Security Assessment

## 1. Security Overview

The Vehicle Service Tracker was developed using Secure SDLC
principles. Security controls were incorporated throughout
the design, development, testing, and evaluation phases.

## 2. Potential Vulnerabilities and CVSS Assessment

The following CVSS v3.1 scores are illustrative estimates
for hypothetical vulnerabilities before security controls
are applied. They are not confirmed vulnerabilities in
the completed application.

| Vulnerability | CVSS Score | Severity | Mitigation |
|---|---:|---|---|
| SQL Injection | 9.8 | Critical | Parameterized SQL queries |
| Broken Access Control | 8.1 | High | User ownership verification |
| Cross-Site Scripting (XSS) | 6.1 | Medium | Jinja2 automatic escaping |
| Cross-Site Request Forgery | 6.5 | Medium | Flask-WTF CSRF protection |

## 3. Additional Security Controls

- Password hashing using Werkzeug.
- Minimum password length of 12 characters.
- Login rate limiting of five attempts per minute.
- Session expiration after 30 minutes.
- HTTPOnly and SameSite session cookies.
- Server-side input validation.
- Security event audit logging.
- Environment-based secret key storage.

## 4. Nmap Service Assessment

Target: 127.0.0.1
Port: 5001/tcp
State: Open
Service: HTTP
Server: Werkzeug 3.1.9
Python Version: 3.13.7

The scan confirmed that the application was accessible
on its intended local development port.

## 5. Dependency Vulnerability Assessment

Tool: pip-audit

Initial findings:
- 12 reported vulnerability entries.
- Six unique vulnerability identifiers.
- Affected package: pip version 25.2.

Remediation:
- Updated pip to a newer version.
- Repeated the dependency vulnerability scan.

Final result:
- No known vulnerabilities found by pip-audit.

## 6. Security Testing Results

- Automated tests: 19 passed, 0 failed.
- Overall statement coverage: 85%.
- SQL injection login test: Passed.
- Login rate limiting test: Passed.
- Unauthenticated access test: Passed.
- Vehicle ownership verification: Passed.
- Unauthorized vehicle deletion test: Passed.
- CSRF protection test: Passed.
- Password hashing verification: Passed.

## 7. Remaining Risks and Future Improvements

- Enable HTTPS for production deployment.
- Enable Secure session cookies when HTTPS is configured.
- Replace the Flask development server with a production
  WSGI server.
- Use persistent rate-limit storage.
- Implement multi-factor authentication.
- Implement automated database backups.
- Conduct additional penetration testing.
- Increase automated test coverage.

## 8. Conclusion

The application demonstrated successful implementation
of multiple security controls. Automated and manual
testing verified the tested security behaviors.

The dependency assessment also demonstrated successful
vulnerability detection, remediation, and verification.

These results do not guarantee that the application
is free from all security vulnerabilities.