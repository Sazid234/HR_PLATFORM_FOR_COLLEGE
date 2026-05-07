from __future__ import annotations

import os

import click
from flask import Flask

from app import create_app
from app.database.db import db
from app.models.employee import Employee
from app.models.user import User
from app.models.verification import (
    BankVerification,
    CreditCheck,
    DBSCheck,
    HomeOfficeCheck,
    Report,
    VerificationRequest,
)
from app.services.credit_service import mock_credit_check
from app.services.dbs_service import mock_dbs_check
from app.services.report_service import build_report_summary


app: Flask = create_app()


@app.cli.command("init-admin")
@click.option("--username", default="admin", show_default=True)
@click.option("--email", default="admin@example.com", show_default=True)
@click.option("--password", default="Admin1234!", show_default=True)
def init_admin(username: str, email: str, password: str) -> None:
    """Create an initial admin user if none exists."""
    db.create_all()
    existing = User.query.filter((User.username == username) | (User.email == email)).first()
    if existing:
        click.echo("Admin user already exists (username/email taken).")
        return

    user = User(username=username, email=email, role="Admin")
    user.set_password(password)
    db.session.add(user)
    db.session.commit()
    click.echo(f"Created admin user: {username} ({email})")


@app.cli.command("seed-demo")
@click.option("--admin-username", default="admin", show_default=True)
@click.option("--admin-email", default="admin@example.com", show_default=True)
@click.option("--admin-password", default="Admin1234!", show_default=True)
def seed_demo(admin_username: str, admin_email: str, admin_password: str) -> None:
    """Seed demo data (admin + employees + verification + report). Safe to re-run."""
    db.create_all()

    # Admin user (idempotent)
    admin = User.query.filter((User.username == admin_username) | (User.email == admin_email)).first()
    if not admin:
        admin = User(username=admin_username, email=admin_email, role="Admin")
        admin.set_password(admin_password)
        db.session.add(admin)
        db.session.commit()
        click.echo(f"Created admin user: {admin_username} ({admin_email})")
    else:
        click.echo("Admin user already exists (demo seed).")

    # Extra demo roles
    # If an old demo user "hr" exists and "Hr123" does not, rename it for consistency.
    old_hr = User.query.filter_by(username="hr").first()
    new_hr = User.query.filter_by(username="Hr123").first()
    if old_hr and not new_hr:
        old_hr.username = "Hr123"
        old_hr.role = "HR Officer"
        db.session.add(old_hr)
        db.session.commit()
        click.echo("Updated HR Officer username to: Hr123")

    hr = User.query.filter((User.username == "Hr123") | (User.email == "hr.officer@demo.local")).first()
    if not hr:
        hr = User(username="Hr123", email="hr.officer@demo.local", role="HR Officer")
        hr.set_password("HrOfficer123!")
        db.session.add(hr)
        db.session.commit()
        click.echo("Created HR Officer user: Hr123 (HrOfficer123!)")

    viewer = User.query.filter((User.username == "viewer") | (User.email == "viewer@demo.local")).first()
    if not viewer:
        viewer = User(username="viewer", email="viewer@demo.local", role="Viewer")
        viewer.set_password("Viewer123!")
        db.session.add(viewer)
        db.session.commit()
        click.echo("Created Viewer user: viewer (Viewer123!)")

    # Demo employees (idempotent by email)
    demo_employees = [
        {
            "full_name": "Ayesha Khan",
            "email": "ayesha.khan@demo.local",
            "department": "HR",
            "position": "HR Officer",
            "phone": "+44 7700 900001",
            "address": "London, UK",
        },
        {
            "full_name": "Liam Carter",
            "email": "liam.carter@demo.local",
            "department": "Finance",
            "position": "Analyst",
            "phone": "+44 7700 900002",
            "address": "Manchester, UK",
        },
        {
            "full_name": "Noah Singh",
            "email": "noah.singh@demo.local",
            "department": "IT",
            "position": "System Admin",
            "phone": "+44 7700 900003",
            "address": "Birmingham, UK",
        },
        {
            "full_name": "Emma Wilson",
            "email": "emma.wilson@demo.local",
            "department": "Operations",
            "position": "Coordinator",
            "phone": "+44 7700 900004",
            "address": "Leeds, UK",
        },
    ]

    created = 0
    for data in demo_employees:
        if Employee.query.filter_by(email=data["email"]).first():
            continue
        db.session.add(Employee(**data))
        created += 1
    if created:
        db.session.commit()
    click.echo(f"Employees created: {created}")

    # One completed "Full" verification + report for the first demo employee
    employee = Employee.query.filter_by(email="ayesha.khan@demo.local").first() or Employee.query.first()
    if not employee:
        click.echo("No employees available; skipping verification/report seed.")
        return

    vr = VerificationRequest.query.filter_by(employee_id=employee.id, request_type="Full").first()
    if not vr:
        vr = VerificationRequest(
            employee_id=employee.id,
            request_type="Full",
            status="Pending",
            priority="High",
            submitted_by=admin.username,
        )
        db.session.add(vr)
        db.session.commit()
        click.echo(f"Created verification request: #{vr.id}")
    else:
        click.echo("Verification request already exists (demo seed).")

    # Create check rows only if none exist yet for this employee
    from datetime import date, datetime, timedelta
    import random

    credit = CreditCheck.query.filter_by(employee_id=employee.id).order_by(CreditCheck.id.desc()).first()
    if not credit:
        r = mock_credit_check()
        credit = CreditCheck(
            employee_id=employee.id,
            credit_score=r.credit_score,
            agency_name=r.agency_name,
            status=r.status,
            remarks=r.remarks,
            checked_at=datetime.utcnow(),
        )
        db.session.add(credit)

    bank = BankVerification.query.filter_by(employee_id=employee.id).order_by(BankVerification.id.desc()).first()
    if not bank:
        bank = BankVerification(
            employee_id=employee.id,
            bank_name=random.choice(["HSBC (Mock)", "Barclays (Mock)", "NatWest (Mock)"]),
            account_status="Active",
            verification_result="Verified",
            checked_at=datetime.utcnow(),
        )
        db.session.add(bank)

    home = HomeOfficeCheck.query.filter_by(employee_id=employee.id).order_by(HomeOfficeCheck.id.desc()).first()
    if not home:
        home = HomeOfficeCheck(
            employee_id=employee.id,
            visa_status="Skilled Worker",
            work_permit="Valid",
            expiry_date=date.today() + timedelta(days=365),
            status="Approved",
        )
        db.session.add(home)

    dbs = DBSCheck.query.filter_by(employee_id=employee.id).order_by(DBSCheck.id.desc()).first()
    if not dbs:
        r = mock_dbs_check()
        dbs = DBSCheck(
            employee_id=employee.id,
            certificate_number=r.certificate_number,
            status=r.status,
            issue_date=r.issue_date,
            expiry_date=r.expiry_date,
            remarks=r.remarks,
        )
        db.session.add(dbs)

    vr.status = "Completed"
    db.session.add(vr)
    db.session.commit()

    report = Report.query.filter_by(employee_id=employee.id).order_by(Report.id.desc()).first()
    if not report:
        summary = build_report_summary(employee=employee, vr=vr, credit=credit, bank=bank, home=home, dbs=dbs)
        report = Report(employee_id=employee.id, report_summary=summary, generated_by=admin.username)
        db.session.add(report)
        db.session.commit()
        click.echo(f"Created report: #{report.id}")
    else:
        click.echo("Report already exists (demo seed).")


if __name__ == "__main__":
    port = int(os.environ.get("PORT", "5000"))
    app.run(host="0.0.0.0", port=port, debug=True)

