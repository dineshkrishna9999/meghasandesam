from datetime import UTC, datetime
from unittest.mock import patch

from pressroom.publish_backup import needs_publish, publish


def run(at: str, status: str = "completed", conclusion: str = "success") -> dict[str, str]:
    return {"createdAt": at, "status": status, "conclusion": conclusion}


def test_missed_morning_trigger_even_when_live_was_recently_refreshed() -> None:
    before_press = run("2026-12-31T00:28:00Z")
    assert not needs_publish([before_press], datetime(2026, 12, 31, 0, 39, tzinfo=UTC))
    assert needs_publish([before_press], datetime(2026, 12, 31, 0, 40, tzinfo=UTC))


def test_december_31_outage_and_manual_recovery() -> None:
    overnight = run("2026-12-30T20:25:18Z")
    recovery = run("2026-12-31T01:08:56Z")
    assert needs_publish([overnight], datetime(2026, 12, 31, 1, 8, tzinfo=UTC))
    assert not needs_publish([recovery, overnight], datetime(2026, 12, 31, 1, 12, tzinfo=UTC))
    assert not needs_publish([recovery, overnight], datetime(2026, 12, 31, 1, 44, tzinfo=UTC))
    assert needs_publish([recovery, overnight], datetime(2026, 12, 31, 2, 10, tzinfo=UTC))


def test_skip_active_runs_and_back_off_after_failure() -> None:
    now = datetime(2026, 12, 31, 1, 8, tzinfo=UTC)
    assert not needs_publish([run("2026-12-31T00:50:00Z", "queued", "")], now)
    assert not needs_publish([run("2026-12-31T01:04:00Z", conclusion="failure")], now)
    assert needs_publish([run("2026-12-31T00:50:00Z", conclusion="failure")], now)


def test_charger_only_skips_github_on_battery() -> None:
    with (
        patch("subprocess.check_output", return_value="Now drawing from 'Battery Power'") as power,
        patch("subprocess.run") as dispatch,
    ):
        publish("hourly-ac")
        power.assert_called_once_with(["/usr/bin/pmset", "-g", "batt"], text=True)
        dispatch.assert_not_called()


def test_manual_publish_dispatches_but_does_not_duplicate_active_work() -> None:
    with patch("subprocess.check_output") as history, patch("subprocess.run") as dispatch:
        history.return_value = '[{"status":"in_progress"}]'
        publish("now")
        dispatch.assert_not_called()
        history.return_value = '[{"status":"completed"}]'
        publish("now")
        dispatch.assert_called_once()
        assert dispatch.call_args.args[0][1:4] == ["workflow", "run", "publish.yml"]
