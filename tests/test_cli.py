from typer.testing import CliRunner

import lipsa.cli.main as cli


def test_search_dry_run_has_no_database_or_provider_side_effects(monkeypatch):
    monkeypatch.setattr(cli, "require_acknowledgment", lambda **kwargs: True)

    def unexpected_call(*args, **kwargs):
        raise AssertionError("dry run must not access the database or provider")

    monkeypatch.setattr(cli, "get_session", unexpected_call)
    monkeypatch.setattr(cli, "get_backend", unexpected_call)

    result = CliRunner().invoke(
        cli.app,
        [
            "search",
            "#ai",
            "--dry-run",
            "--purpose",
            "Academic research on AI discourse",
        ],
    )

    assert result.exit_code == 0, result.output
    assert "Dry run complete" in result.output
    assert "Search failed" not in result.output


def test_search_failure_marks_persisted_run_failed(monkeypatch):
    from types import SimpleNamespace
    from unittest.mock import MagicMock

    monkeypatch.setattr(cli, "require_acknowledgment", lambda **kwargs: True)
    session = MagicMock()
    job = SimpleNamespace(id="job-id")
    run = SimpleNamespace(id="run-id")

    class FailingBackend:
        name = "test"

        def search_posts(self, query, filters):
            raise RuntimeError("provider unavailable")

    monkeypatch.setattr(cli, "get_session", lambda: session)
    monkeypatch.setattr(cli, "get_backend", lambda provider: FailingBackend())
    monkeypatch.setattr(cli, "create_search_job", lambda *args, **kwargs: job)
    monkeypatch.setattr(cli, "create_job_run", lambda *args, **kwargs: run)
    finish_run = MagicMock()
    monkeypatch.setattr(cli, "finish_job_run", finish_run)
    monkeypatch.setattr(cli, "audit_log_event", lambda **kwargs: None)

    result = CliRunner().invoke(
        cli.app,
        ["search", "#ai", "--purpose", "Academic research on AI discourse"],
    )

    assert result.exit_code == 1
    finish_run.assert_called_once_with(
        session, "run-id", status="failed", error_message="provider unavailable"
    )
    assert session.commit.call_count == 2


def test_set_token_uses_hidden_confirmed_prompt(monkeypatch):
    from lipsa import config

    stored = []
    monkeypatch.setattr(
        config,
        "set_provider_token",
        lambda provider, token: stored.append((provider, token)),
    )
    secret = "example-secret-token"

    result = CliRunner().invoke(
        cli.app,
        ["config", "set-token", "apify"],
        input=f"{secret}\n{secret}\n",
    )

    assert result.exit_code == 0, result.output
    assert secret not in result.output
    assert stored == [("apify", secret)]
