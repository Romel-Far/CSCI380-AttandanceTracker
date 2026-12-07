# MoSCoW Implementation Game Plan

## Project goal

Implement the attendance tracker enhancements in staged increments, prioritizing security and a dependable attendance data model before optional features.

> **Open decision:** “XYZ” in the MySQL security requirement is a placeholder. Confirm the intended security approach before implementation.

## 1. Foundation and decisions

- Review the current application, database schema, login flow, and attendance workflow on this branch.
- Confirm the MySQL security approach represented by **XYZ**.
- Define roles and permissions for Admin, Teacher, and Student.
- Establish a shared database access layer and parameterized-query convention.
- Define attendance statuses and rules: present, absent, late, excused; session timing; correction authority; and semester structure.
- Model attendance by student, class, and class session.

**Exit criteria:** schema and permission plan agreed; app connects using a dedicated, restricted database account.

## 2. Must Have

### Role-based login
- Implement Admin, Teacher, and Student authentication through a common login flow.
- Route each role to the appropriate dashboard.
- Enforce permissions in application logic and data queries—not only by hiding UI controls.
- Add logout and session handling.

### Password hashing and SQL injection protection
- Store password hashes using a password-hashing algorithm such as Argon2id or bcrypt; never store plaintext passwords.
- Plan a migration for existing demo accounts with plaintext passwords.
- Use parameterized SQL for all user-supplied values; avoid SQL string concatenation.
- Use generic login errors and validate inputs.

### MySQL security
- Use a dedicated application account with least-privilege permissions.
- Keep credentials out of source control; load them from environment variables or an ignored local configuration file.
- Restrict database network access to trusted hosts and use encrypted connections where supported.
- Document the selected XYZ controls and verify them.

### Core dashboard and analytics
- Admin: overall attendance and user/class summaries.
- Teacher: assigned classes, sessions, and attendance summaries.
- Student: personal attendance history and totals.
- Start with attendance rate, present/absent counts, and date/class trends.
- Ensure dashboards and analytics respect role-based data access.

### QR attendance and camera integration
- Generate a session-specific QR code for student check-in.
- Make codes short-lived and avoid embedding passwords or sensitive personal information.
- Validate codes against the active session before recording attendance.
- Prevent duplicate check-ins and record student, session, timestamp, and check-in method.
- Test camera permissions, expired/invalid codes, and a manual fallback.

**Must Have exit criteria:** all roles can log in securely, see permitted dashboard data, and record attendance using a validated QR flow.

## 3. Should Have

### Semester-long attendance
- Support semesters, classes, and individual class sessions.
- Store attendance per student and session, with a defined status.
- Add filters by student, class, date range, and semester.

### CSV and Excel export with Pandas
- Provide authorized export actions for filtered records.
- Use Pandas to create CSV and Excel files.
- Include student, class, session date, status, and correction details as appropriate.
- Apply the same role permissions to exports as to the UI.

### Professor attendance correction
- Allow teachers to correct attendance only for their assigned classes.
- Require a reason for each correction.
- Preserve the prior value and write the change to the audit log.

### Student login code
- Offer a session-bound, time-limited code as a QR alternative or fallback.
- Prevent reuse where practical; rate-limit attempts and guard against guessing.

### Audit logging
- Create an audit table recording the affected attendance record, old/new values, timestamp, and acting user ID.
- Configure the application database account to insert audit events but not update or delete them.
- Restrict audit-log viewing to authorized administrators.
- Log corrections and other changes to existing attendance records.
- Treat “hidden” as a UI detail, not a security measure; protect the table with database permissions.

**Should Have exit criteria:** semester records can be reviewed/exported, corrections are controlled, and attendance changes are traceable.

## 4. Could Have

Implement after the core workflow is stable:

1. **Student excusal requests:** submit a request with class/date and explanation.
2. **Teacher review and approval:** approve or deny requests; approved changes flow through the attendance correction and audit process.
3. **Automatic grading:** calculate attendance points using configurable class weights and documented rules; make results reviewable.
4. **Paper attendance import:** upload a structured file, preview student matches and errors, then confirm import.
5. **Speech to text:** add only after evaluating microphone permissions, privacy, and transcription accuracy.

## 5. Suggested delivery sequence

| Phase | Work | Completion check |
|---|---|---|
| 1 | Schema review, security decisions, shared database layer | App connects with restricted credentials |
| 2 | Role-based login, password hashing, SQL parameterization | Roles access only permitted pages and records |
| 3 | Class sessions, attendance records, dashboard analytics | Attendance can be recorded and summarized |
| 4 | QR generation and camera scanning, fallback check-in | Valid scans work; invalid, expired, and duplicate scans are rejected |
| 5 | Semester views, exports, corrections, audit log | Records filter/export correctly and changes are traceable |
| 6 | Excusal workflow, grading, paper import, speech-to-text | Optional features pass permission and data-integrity tests |

## 6. Decisions to settle early

- What does **XYZ** mean in the MySQL security requirement?
- Is attendance recorded per class session, and who creates sessions?
- What is the permitted check-in time window?
- Can teachers edit attendance after a session closes? Is admin approval required?
- What are the grading weights and excusal rules?
- Which roles may export records, and whose records may they export?

## Recommendation

Complete the Must Have scope before starting Could Have features. Settle the class-session attendance model and database permissions early because they affect nearly every later feature.
