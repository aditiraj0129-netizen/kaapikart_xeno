"""Tests for email alerts and the daily check script."""
import email
from datetime import date

import pandas as pd
import pytest

import modules.alerting as alerting
from modules.alerting import build_client_alert, build_internal_alert, save_to_outbox, send_via_smtp

REF = date(2026, 6, 15)
COLUMNS = ["check", "severity", "affected", "customer_impact", "action", "notify"]


@pytest.fixture
def outbox(tmp_path, monkeypatch):
    monkeypatch.setattr(alerting, "OUTBOX", tmp_path / "outbox")
    return tmp_path / "outbox"


def findings(*severities):
    return pd.DataFrame([{"check": "x", "severity": s, "affected": "T1", "customer_impact": "i",
                          "action": "a", "notify": "n"} for s in severities], columns=COLUMNS)


def test_client_alert_goes_to_suresh_cc_neha():
    msg = build_client_alert(findings("Critical", "Warning"), [], REF, "body")
    assert msg["To"] == alerting.OPS_HEAD_EMAIL and msg["Cc"] == alerting.MARKETING_EMAIL
    assert msg["Subject"].startswith("[Action needed]") and "1 critical, 1 warning" in msg["Subject"]


def test_subject_levels():
    assert build_client_alert(findings("Warning"), [], REF, "b")["Subject"].startswith("[FYI]")
    assert build_client_alert(findings(), [], REF, "b")["Subject"].startswith("[All clear]")


def test_failed_checks_listed_in_body():
    msg = build_client_alert(findings("Critical"), [("RC2", "T Nagar has no credited bill")], REF, "body")
    assert "RC2: T Nagar" in msg.get_content()


def test_internal_alert_never_goes_to_client():
    msg = build_internal_alert("Demo failed", "details")
    assert msg["To"] == alerting.XENO_TEAM_EMAIL
    assert "Do not forward to the client" in msg.get_content()


def test_save_to_outbox_writes_readable_eml(outbox):
    path = save_to_outbox(build_internal_alert("Test", "details"))
    assert path.parent == outbox and path.suffix == ".eml"
    parsed = email.message_from_bytes(path.read_bytes())
    assert parsed["Subject"] == "[Internal] Test"


def test_send_without_smtp_settings_raises(monkeypatch):
    for var in ["KK_SMTP_HOST", "KK_SMTP_USER", "KK_SMTP_PASSWORD"]:
        monkeypatch.delenv(var, raising=False)
    with pytest.raises(RuntimeError, match="not configured"):
        send_via_smtp(build_internal_alert("x", "y"))


def test_daily_check_emails_suresh_and_returns_1_on_critical(outbox):
    from scripts.daily_check import main
    code = main(["--reference-date", "2026-06-15", "--go-live-date", "2026-06-12"])
    files = list(outbox.glob("*.eml"))
    assert code == 1 and len(files) == 1
    parsed = email.message_from_bytes(files[0].read_bytes())
    assert parsed["To"] == alerting.OPS_HEAD_EMAIL
    assert "T109" in parsed.get_payload(decode=True).decode()
