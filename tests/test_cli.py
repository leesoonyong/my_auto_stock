"""CLI smoke 테스트."""

import pytest

from my_auto_stock.cli import main


def test_cli_info_runs(capsys):
    rc = main(["info"])
    out = capsys.readouterr().out
    assert rc == 0
    assert "my_auto_stock" in out


def test_cli_backtest_runs(capsys):
    rc = main(["backtest", "--strategy", "sma_cross", "--days", "100"])
    out = capsys.readouterr().out
    assert rc == 0
    assert "total_return" in out


def test_cli_run_paper(capsys, monkeypatch):
    monkeypatch.setenv("TRADING_MODE", "paper")
    rc = main(["run", "--strategy", "sma_cross", "--symbols", "005930"])
    out = capsys.readouterr().out
    assert rc == 0
    assert "equity" in out


def test_cli_unknown_command_exits():
    with pytest.raises(SystemExit):
        main(["unknown"])
