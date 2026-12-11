# =============================================================================
# HYDRA-UMC-SAFETY-ZONES - tests/test_observer.py
# Copyright (C) 2026 JuanenRac (Electro Hobby 3D) <electrohobby3d@gmail.com>
# GPL-3.0-or-later - see LICENSE
# =============================================================================
"""The observer against a real service on this machine: it releases the cell only with a fresh feed, and anything else leaves it INHIBITED."""
from __future__ import annotations

import json
import os
import socket
import subprocess
import sys
import time
import urllib.request
from datetime import datetime, timedelta, timezone
from pathlib import Path

import pytest

from hydra_umc_safety_zones import observer as obs
from hydra_umc_safety_zones.main import build_parser

TOKEN = "observer-token-of-the-test-0123456789"
ROOT = Path(__file__).resolve().parents[1]


@pytest.fixture(autouse=True)
def patient_calls(monkeypatch):
    """A loaded machine can take more than a second to answer; the tests are about the verdicts, not about speed."""
    monkeypatch.setattr(obs, "TIMEOUT_S", 20.0)


def stamp(seconds_ago: float = 0.0) -> str:
    return (datetime.now(timezone.utc) - timedelta(seconds=seconds_ago)).isoformat().replace("+00:00", "Z")


def person(x: float) -> dict:
    return {"id": "p1", "position": {"x": x, "y": 1.0, "z": 1.0}, "radiusM": 0.2}


@pytest.fixture(scope="module")
def service(tmp_path_factory):
    folder = tmp_path_factory.mktemp("observer")
    zones = folder / "zones.json"
    zones.write_text(json.dumps({
        "zones": [{"id": "cell", "level": "danger", "min": {"x": 0, "y": 0, "z": 0}, "max": {"x": 2, "y": 2, "z": 2}}],
        "calibration": {"version": "c1", "source": "manual", "calibrated_at": datetime.now(timezone.utc).date().isoformat(), "max_age_days": 30},
    }), encoding="utf-8")
    with socket.socket() as probe:
        probe.bind(("127.0.0.1", 0))
        port = probe.getsockname()[1]
    environment = {**os.environ, "PYTHONPATH": str(ROOT / "src"), "SAFETY_ZONES_STATEFUL": "1", "SAFETY_ZONES_OBSERVER_TOKEN": TOKEN, "SAFETY_ZONES_TOKEN": ""}
    process = subprocess.Popen(
        [sys.executable, "-m", "hydra_umc_safety_zones.main", "serve", "--port", str(port), "--zones-file", str(zones)],
        env=environment, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
    )
    url = f"http://127.0.0.1:{port}"
    try:
        deadline = time.monotonic() + 30
        while True:
            try:
                with socket.create_connection(("127.0.0.1", port), timeout=0.5):
                    break
            except OSError:
                assert process.poll() is None and time.monotonic() < deadline, "the service did not start"
                time.sleep(0.1)
        yield url
    finally:
        process.terminate()
        process.wait(timeout=10)


def state(url: str) -> dict:
    with urllib.request.urlopen(url + "/state", timeout=5) as answer:
        return json.loads(answer.read())


def observer_for(url: str, *extra: str, token: str = TOKEN) -> obs.Observer:
    args = build_parser().parse_args(["observe", "--url", url, *extra])
    return obs.build_observer(args, {obs.TOKEN_ENV: token})


def write_feed(path: Path, **content) -> str:
    content = {"evidence": "camera", **content}
    if content["evidence"] is None:
        del content["evidence"]
    path.write_text(json.dumps(content), encoding="utf-8")
    return str(path)


def test_a_fresh_empty_feed_releases_the_cell_and_the_verdict_is_the_observers(service, tmp_path) -> None:
    feed = write_feed(tmp_path / "feed.json", observedAt=stamp(), objects=[])
    assert observer_for(service, "--feed", feed, "--max-age", "30").step() == "ready"
    answer = state(service)
    assert answer["observationSource"] == "observer"


def test_a_simulated_feed_releases_the_cell_only_with_the_bench_switch(service, tmp_path, capsys) -> None:
    feed = write_feed(tmp_path / "feed.json", evidence="simulator", observedAt=stamp(), objects=[])
    assert observer_for(service, "--feed", feed, "--max-age", "30").step().startswith("inhibited: the feed is a simulation")
    assert observer_for(service, "--feed", feed, "--max-age", "30", "--accept-simulated-feed").step() == "ready"
    args = build_parser().parse_args(["observe", "--url", service, "--feed", feed, "--max-age", "30", "--accept-simulated-feed", "--count", "1"])
    assert obs.run(args, {obs.TOKEN_ENV: TOKEN}) == 0
    assert "SIMULATION" in capsys.readouterr().err


def test_somebody_in_the_zone_is_danger(service, tmp_path) -> None:
    feed = write_feed(tmp_path / "feed.json", observedAt=stamp(), objects=[person(1.0)])
    assert observer_for(service, "--feed", feed, "--max-age", "30").step() == "danger"


@pytest.mark.parametrize("content", [
    {"observedAt": 60, "objects": []},
    {"observedAt": -3600, "objects": []},
    {"objects": []},
    {"observedAt": 0},
    {"observedAt": "2026-01-01T00:00:00", "objects": []},
    {"observedAt": 0, "objects": [], "error": "camera lost"},
    {"observedAt": 0, "objects": [{"id": "p1"}]},
    {"observedAt": 0, "objects": [], "evidence": None},
    {"observedAt": 0, "objects": [], "evidence": "bench"},
    {"observedAt": 0, "objects": [], "evidence": "simulator"},
], ids=["old", "future", "no-time", "no-objects", "no-zone", "tracker-error", "bad-object", "no-evidence", "unknown-evidence", "simulator"])
def test_a_feed_that_cannot_be_believed_never_releases_the_cell(service, tmp_path, content) -> None:
    good = write_feed(tmp_path / "good.json", observedAt=stamp(), objects=[])
    assert observer_for(service, "--feed", good, "--max-age", "30").step() == "ready"
    if isinstance(content.get("observedAt"), int):  # seconds ago, counted when the test runs
        content = {**content, "observedAt": stamp(content["observedAt"])}
    bad = write_feed(tmp_path / "bad.json", **content)
    assert observer_for(service, "--feed", bad).step().startswith("inhibited: ")


def test_no_feed_a_missing_file_and_text_that_is_not_json_are_inhibited(service, tmp_path) -> None:
    assert observer_for(service).step().startswith("inhibited: no detection feed")
    assert observer_for(service, "--feed", str(tmp_path / "absent.json")).step().startswith("inhibited: the feed cannot be read")
    (tmp_path / "text.json").write_text("hello", encoding="utf-8")
    assert observer_for(service, "--feed", str(tmp_path / "text.json")).step().startswith("inhibited: the feed is not JSON")


def test_a_wrong_token_is_refused_by_the_service(service, tmp_path) -> None:
    feed = write_feed(tmp_path / "feed.json", observedAt=stamp(), objects=[])
    assert "HTTP 401" in observer_for(service, "--feed", feed, token="some-other-token-0123456789").step()


def test_the_simulator_goes_through_its_frames(service, tmp_path) -> None:
    scenario = tmp_path / "scenario.json"
    scenario.write_text(json.dumps({"frames": [{"seconds": 10, "objects": []}, {"seconds": 10, "objects": [person(1.0)]}, {"seconds": 10, "error": "lens covered"}]}), encoding="utf-8")
    ticks = iter([0.0, 1.0, 11.0, 21.0, 31.0])
    source = obs.Simulator(str(scenario), clock=lambda: next(ticks))
    observer = obs.Observer(source, service, TOKEN, 30.0)
    assert [observer.step() for _ in range(4)] == ["ready", "danger", "inhibited: the scenario says: lens covered", "ready"]


def test_the_command_says_it_is_a_simulation_and_stops_after_the_count(service, tmp_path, capsys) -> None:
    scenario = tmp_path / "scenario.json"
    scenario.write_text(json.dumps({"frames": [{"seconds": 60, "objects": []}]}), encoding="utf-8")
    args = build_parser().parse_args(["observe", "--url", service, "--simulate", str(scenario), "--count", "2"])
    assert obs.run(args, {obs.TOKEN_ENV: TOKEN}, sleep=lambda _: None) == 0
    captured = capsys.readouterr()
    assert "SIMULATION" in captured.err and "ready" in captured.out and TOKEN not in captured.out + captured.err


@pytest.mark.parametrize("arguments, environment", [
    ([], {}),
    ([], {obs.TOKEN_ENV: "two words"}),
    (["--url", "http://192.0.2.1:8108"], {obs.TOKEN_ENV: TOKEN}),
    (["--feed", "http://192.0.2.1/feed"], {obs.TOKEN_ENV: TOKEN}),
    (["--period", "0"], {obs.TOKEN_ENV: TOKEN}),
    (["--max-age", "nan"], {obs.TOKEN_ENV: TOKEN}),
    (["--simulate", "scenario.json", "--feed", "feed.json"], {obs.TOKEN_ENV: TOKEN}),
    (["--simulate", "no-such-scenario.json"], {obs.TOKEN_ENV: TOKEN}),
    (["--simulate", "scenario.json", "--accept-simulated-feed"], {obs.TOKEN_ENV: TOKEN}),
    (["--token-file", "no-such-token"], {}),
])
def test_settings_that_cannot_work_end_the_start(arguments, environment, capsys) -> None:
    assert obs.run(build_parser().parse_args(["observe", *arguments]), environment) == 2
    assert "fatal:" in capsys.readouterr().err


def test_a_service_that_is_down_is_said_and_does_not_end_the_observer() -> None:
    assert observer_for("http://127.0.0.1:9").step().startswith("the service cannot be reached")


def test_the_installed_unit_runs_the_observer_without_the_simulator() -> None:
    unit = (ROOT / "systemd" / "hydra-umc-safety-observer.service").read_text(encoding="utf-8")
    start = next(line for line in unit.splitlines() if line.startswith("ExecStart="))
    assert start.endswith("hydra_umc_safety_zones.main observe")
    assert "--accept-simulated-feed" not in unit and "--simulate" not in unit
    assert "EnvironmentFile=-/etc/hydra-umc-safety-zones/safety-zones.env" in unit
