from app import snapwarm


def test_only_for_a_snapshot(monkeypatch):
    monkeypatch.delenv("AWS_LAMBDA_INITIALIZATION_TYPE", raising=False)
    assert not snapwarm.for_snapshot()
    monkeypatch.setenv("AWS_LAMBDA_INITIALIZATION_TYPE", "on-demand")
    assert not snapwarm.for_snapshot()
    monkeypatch.setenv("AWS_LAMBDA_INITIALIZATION_TYPE", "snap-start")
    assert snapwarm.for_snapshot()


def test_warm_runs_every_part(monkeypatch):
    seen = []
    monkeypatch.setattr(snapwarm, "emit", lambda event, **kw: seen.append((event, kw)))
    snapwarm.warm()
    assert seen[-1][0] == "snapwarm"
    assert seen[-1][1]["parts"] == ["cities", "chart", "anthropic"]
