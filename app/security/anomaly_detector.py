"""
Anomaly detector — scans the audit_logs table for suspicious access patterns.

Three types of anomalies are detected:

1. OUT-OF-HOURS ACCESS
   → Any action performed between 6:00 PM and 8:00 AM
   → Severity: warning
   → Why: patient records should only be accessed during business hours

2. HIGH-VOLUME QUERIES
   → One user making more than 50 requests in 10 minutes
   → Severity: critical
   → Why: could be data scraping or an automated attack

3. FAILED LOGIN BURSTS
   → More than 5 failed login attempts from one IP in 15 minutes
   → Severity: critical
   → Why: brute force password attack

The flow when the detector runs:
    Step 1 → query the audit_logs table for recent entries
    Step 2 → run each detection rule against the entries
    Step 3 → for any match, update the severity of those entries
    Step 4 → return a summary of all anomalies found

This runs:
    → on a background schedule (every 5 minutes) when the server is running
    → can also be triggered manually via the /audit/scan endpoint
"""

from datetime import datetime, timedelta, timezone
from typing import Optional

from sqlalchemy.orm import Session
from sqlalchemy import func

from app.models.audit_log import AuditLog


class AnomalyDetector:
    """Groups all anomaly detection logic in one place."""

    @staticmethod
    def detect_out_of_hours(
        db: Session,
        hours_back: int = 24,
    ) -> list[dict]:
        """
        Finding all audit entries from the last N hours that happened outside
        business hours (before 8am or after 6pm).

        The flow:
            Step 1 → calculate the cutoff time (now minus hours_back)
            Step 2 → query all audit entries after the cutoff
            Step 3 → filter in Python for entries where the hour is < 8 or >= 18
            Step 4 → update their severity to "warning" if it was "normal"
            Step 5 → return the list of flagged entries
        """
        cutoff = datetime.now(timezone.utc) - timedelta(hours=hours_back)

        # pulling recent entries that are still marked as "normal"
        entries = (
            db.query(AuditLog)
            .filter(
                AuditLog.created_at >= cutoff,
                AuditLog.severity == "normal",
                AuditLog.staff_username != "middleware",
            )
            .all()
        )

        flagged = []
        for entry in entries:
            if entry.created_at is None:
                continue

            hour = entry.created_at.hour
            if hour < 8 or hour >= 18:
                entry.severity = "warning"
                entry.details = (
                    f"{entry.details or ''} | "
                    f"FLAGGED: Out-of-hours access at {entry.created_at.strftime('%H:%M')}"
                )
                flagged.append({
                    "id": entry.id,
                    "staff_username": entry.staff_username,
                    "action": entry.action,
                    "time": entry.created_at.isoformat(),
                    "reason": "out_of_hours",
                })

        if flagged:
            db.commit()

        return flagged

    @staticmethod
    def detect_high_volume(
        db: Session,
        threshold: int = 50,
        window_minutes: int = 10,
    ) -> list[dict]:
        """
        Finding users who made more than `threshold` requests in the last
        `window_minutes` minutes.

        The flow:
            Step 1 → calculate the cutoff time
            Step 2 → group audit entries by staff_username
            Step 3 → count entries per user in the time window
            Step 4 → filter for users who exceed the threshold
            Step 5 → flag all their recent entries as "critical"
            Step 6 → return the list of flagged users
        """
        cutoff = datetime.now(timezone.utc) - timedelta(minutes=window_minutes)

        # counting requests per user in the time window
        user_counts = (
            db.query(
                AuditLog.staff_username,
                func.count(AuditLog.id).label("request_count"),
            )
            .filter(
                AuditLog.created_at >= cutoff,
                AuditLog.staff_username != "middleware",
            )
            .group_by(AuditLog.staff_username)
            .having(func.count(AuditLog.id) > threshold)
            .all()
        )

        flagged = []
        for username, count in user_counts:
            # fetching all recent entries from this user and updating in Python
            # using Python-side update instead of SQL concat() for cross-database compatibility
            entries = (
                db.query(AuditLog)
                .filter(
                    AuditLog.staff_username == username,
                    AuditLog.created_at >= cutoff,
                )
                .all()
            )

            for entry in entries:
                entry.severity = "critical"
                existing = entry.details or ""
                entry.details = (
                    f"{existing} | FLAGGED: High volume — "
                    f"{count} requests in {window_minutes} min"
                )

            flagged.append({
                "staff_username": username,
                "request_count": count,
                "window_minutes": window_minutes,
                "reason": "high_volume",
            })

        if flagged:
            db.commit()

        return flagged

    @staticmethod
    def detect_failed_login_burst(
        db: Session,
        threshold: int = 5,
        window_minutes: int = 15,
    ) -> list[dict]:
        """
        Finding IP addresses with more than `threshold` failed logins
        in the last `window_minutes` minutes.

        The flow:
            Step 1 → calculate the cutoff time
            Step 2 → query audit entries where action = "FAILED_LOGIN"
            Step 3 → group by IP address
            Step 4 → count failures per IP
            Step 5 → filter for IPs that exceed the threshold
            Step 6 → flag those entries as "critical"
            Step 7 → return the list of flagged IPs
        """
        cutoff = datetime.now(timezone.utc) - timedelta(minutes=window_minutes)

        ip_counts = (
            db.query(
                AuditLog.ip_address,
                func.count(AuditLog.id).label("fail_count"),
            )
            .filter(
                AuditLog.action == "FAILED_LOGIN",
                AuditLog.created_at >= cutoff,
            )
            .group_by(AuditLog.ip_address)
            .having(func.count(AuditLog.id) > threshold)
            .all()
        )

        flagged = []
        for ip, count in ip_counts:
            # fetching and updating in Python for cross-database compatibility
            entries = (
                db.query(AuditLog)
                .filter(
                    AuditLog.ip_address == ip,
                    AuditLog.action == "FAILED_LOGIN",
                    AuditLog.created_at >= cutoff,
                )
                .all()
            )

            for entry in entries:
                entry.severity = "critical"
                existing = entry.details or ""
                entry.details = (
                    f"{existing} | FLAGGED: Brute force — "
                    f"{count} failed logins in {window_minutes} min"
                )

            flagged.append({
                "ip_address": ip,
                "fail_count": count,
                "window_minutes": window_minutes,
                "reason": "failed_login_burst",
            })

        if flagged:
            db.commit()

        return flagged

    @staticmethod
    def run_full_scan(db: Session) -> dict:
        """
        Running all three detection rules and returning a combined report.

        The flow:
            Step 1 → run out-of-hours detection
            Step 2 → run high-volume detection
            Step 3 → run failed-login-burst detection
            Step 4 → combine results into a single report
            Step 5 → return the report
        """
        out_of_hours = AnomalyDetector.detect_out_of_hours(db)
        high_volume = AnomalyDetector.detect_high_volume(db)
        failed_logins = AnomalyDetector.detect_failed_login_burst(db)

        total_flags = len(out_of_hours) + len(high_volume) + len(failed_logins)

        return {
            "scan_time": datetime.now(timezone.utc).isoformat(),
            "total_anomalies_found": total_flags,
            "out_of_hours_flags": out_of_hours,
            "high_volume_flags": high_volume,
            "failed_login_flags": failed_logins,
        }
