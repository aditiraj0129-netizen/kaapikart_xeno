"""
Email alerts for the daily loyalty check.

Two kinds of alert, sent to different people on purpose:
- CLIENT alert  -> Suresh (Store Operations Head), cc Neha.
  For bill and points problems that affect customers at the counter.
- INTERNAL alert -> Xeno implementation team.
  For problems in OUR tooling (for example the demo walkthrough or an
  automated check crashing). The client should not get our internal errors.

By default emails are only written to the outbox/ folder as .eml files
(you can open them in Apple Mail). Real sending happens ONLY if you pass
--send AND set SMTP settings in environment variables. This prototype
does not send anything unless you set that up yourself.
"""

import os
import smtplib
from datetime import datetime
from email.message import EmailMessage
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
OUTBOX = ROOT / "outbox"

# Fictional addresses (.example is a reserved domain that never delivers).
# Override with environment variables if you test with real inboxes.
OPS_HEAD_EMAIL = os.environ.get("KK_OPS_EMAIL", "suresh@kaapikart.example")
MARKETING_EMAIL = os.environ.get("KK_MARKETING_EMAIL", "neha@kaapikart.example")
XENO_TEAM_EMAIL = os.environ.get("KK_XENO_EMAIL", "implementation-team@xeno.example")
SENDER_EMAIL = os.environ.get("KK_SENDER_EMAIL", "aditi.raj@xeno.example")


def build_client_alert(findings, failed_checks, reference_date, body_text):
    """
    Email to Suresh (cc Neha). Subject says how serious it is, so it can be
    filtered and noticed. body_text comes from health_monitor.build_ops_alert().
    """
    critical = int((findings["severity"] == "Critical").sum()) if not findings.empty else 0
    warning = int((findings["severity"] == "Warning").sum()) if not findings.empty else 0
    day = reference_date.strftime("%d %b %Y")
    if critical:
        subject = f"[Action needed] Kaapi Kart loyalty check {day}: {critical} critical, {warning} warning"
    elif warning:
        subject = f"[FYI] Kaapi Kart loyalty check {day}: {warning} warning"
    else:
        subject = f"[All clear] Kaapi Kart loyalty check {day}"

    body = body_text
    if failed_checks:
        body += "\n\nGo-live readiness checks still failing:\n" + "\n".join(
            f"- {cid}: {evidence}" for cid, evidence in failed_checks)

    msg = EmailMessage()
    msg["From"] = SENDER_EMAIL
    msg["To"] = OPS_HEAD_EMAIL
    msg["Cc"] = MARKETING_EMAIL
    msg["Subject"] = subject
    msg.set_content(body)
    return msg


def build_internal_alert(title, details):
    """Email to the Xeno team when our own automation fails."""
    msg = EmailMessage()
    msg["From"] = SENDER_EMAIL
    msg["To"] = XENO_TEAM_EMAIL
    msg["Subject"] = f"[Internal] {title}"
    msg.set_content(
        "This is an internal alert. Do not forward to the client.\n\n"
        f"{details}\n\nTime: {datetime.now():%d %b %Y %H:%M}"
    )
    return msg


def save_to_outbox(msg, outbox=None):
    """Write the email as a .eml file and return its path."""
    outbox = Path(outbox or OUTBOX)
    outbox.mkdir(parents=True, exist_ok=True)
    safe = "".join(ch if ch.isalnum() else "_" for ch in msg["Subject"])[:70].strip("_")
    path = outbox / f"{datetime.now():%Y%m%d_%H%M%S}_{safe}.eml"
    path.write_bytes(bytes(msg))
    return path


def send_via_smtp(msg):
    """
    Send for real. Needs these environment variables:
    KK_SMTP_HOST, KK_SMTP_PORT (default 587), KK_SMTP_USER, KK_SMTP_PASSWORD.
    Raises a clear error if they are missing.
    """
    host = os.environ.get("KK_SMTP_HOST")
    user = os.environ.get("KK_SMTP_USER")
    password = os.environ.get("KK_SMTP_PASSWORD")
    if not (host and user and password):
        raise RuntimeError("SMTP is not configured (set KK_SMTP_HOST, KK_SMTP_USER, KK_SMTP_PASSWORD). "
                           "The email was saved to the outbox instead.")
    port = int(os.environ.get("KK_SMTP_PORT", "587"))
    with smtplib.SMTP(host, port, timeout=20) as server:
        server.starttls()
        server.login(user, password)
        server.send_message(msg)
