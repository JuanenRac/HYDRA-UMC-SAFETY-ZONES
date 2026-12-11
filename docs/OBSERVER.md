# The observer

In the stateful mode (`docs/STATEFUL.md`) the cell is released only while an observer proves that it is looking. `observe` is that program:

```
hydra-umc-safety-zones observe --feed http://127.0.0.1:9100/cell
```

It reads the observer token from `SAFETY_ZONES_OBSERVER_TOKEN` (or `--token-file`), and every `0.3` seconds sends `POST /heartbeat` and `POST /check`.

**It has not been tried with a real tracker or camera.** No program of this ecosystem produces positions of people in the frame of the zones from a real
camera yet. HYDRA-UMC-VISION-NODE has a producer that does it **in simulation** (`GET /cell-people`, off by default); see "Positions from the cameras" below.

Positions from a camera do not replace a physical emergency stop, a light curtain or a safety scanner, and nothing here is a certified safety function.

## The feed

A file, or an address of this machine (or https), that answers:

```json
{"schema_version": "1.0", "evidence": "camera", "observedAt": "2026-01-01T12:00:00.000Z", "calibration_version": "cam1-cal-1",
 "objects": [{"id": "p1", "position": {"x": 1.0, "y": 0.5, "z": 0.0}, "radiusM": 0.3}]}
```

Positions are in meters, in the frame of the zones. A tracker that cannot see answers `{"schema_version": "1.0", "evidence": "camera", "error": "<what failed>"}`.
This is the `CellPositions` contract of HYDRA-UMC-SDK.

`evidence` is required: `camera` for a real tracker, `simulator` for a simulated one. A feed without it is not believed. A `simulator` feed is believed
only when `observe` is started by hand with `--accept-simulated-feed` (benches only; there is no environment variable for it and the installed unit never
passes it).

## It fails closed

No feed configured, a feed that cannot be read, that is older than the maximum age, dated in the future, malformed, that does not declare its `evidence` or
that is a simulation without the bench switch: the observation is sent as failed and
the verdict is INHIBITED, with the reason in `GET /state`. A missing `objects` list is an error, never an empty cell. If the observer stops, the heartbeat
expires and the service answers INHIBITED by itself.

## Settings

| option | variable | default |
|--------|----------|---------|
| `--url` | `SAFETY_ZONES_OBSERVER_URL` | `http://127.0.0.1:8108` |
| `--feed` | `SAFETY_ZONES_OBSERVER_FEED` | none (the cell stays INHIBITED) |
| `--accept-simulated-feed` | none (command line only) | off |
| `--token-file` | `SAFETY_ZONES_OBSERVER_TOKEN` (the value) | none (the program does not start) |
| `--period` | `SAFETY_ZONES_OBSERVER_PERIOD_S` | `0.3` |
| `--max-age` | `SAFETY_ZONES_OBSERVER_MAX_AGE_S` | `1.0` |

## On the machine

The installer of HYDRA-UMC-OS installs `hydra-umc-safety-observer.service` next to the service. Put `SAFETY_ZONES_OBSERVER_FEED=...` in
`/etc/hydra-umc-safety-zones/safety-zones.env` and run `sudo systemctl enable --now hydra-umc-safety-zones hydra-umc-safety-observer`.

## Positions from the cameras (simulation)

HYDRA-UMC-VISION-NODE can answer where the people are, from the detections of a camera that looks down on the cell (`loopback.cellPeople` of its
simulation file). It answers an error, so the cell stays INHIBITED, when the camera gives no picture or an old one, has no calibration or an expired one,
does not see its reference marks (covered, dark or moved), or is not sure whether something is a person. To try the whole chain on one computer, with both
repositories next to each other:

```
python tools/cell_people_sim.py check          (in HYDRA-UMC-VISION-NODE)
```

To try it by hand: start the simulated camera with `python tools/cell_people_sim.py serve --scenario empty`, then
`hydra-umc-safety-zones observe --feed http://127.0.0.1:8094/cell-people --accept-simulated-feed`. The positions say `"evidence": "simulator"`.
No real camera or person detector has been used.

## Simulator (bench only)

`--simulate scenario.json` replays frames instead of reading a feed, so the whole chain (observer, service, SPI bridge) can be tried with no camera:

```json
{"frames": [{"seconds": 5, "objects": []}, {"seconds": 3, "objects": [{"id": "p1", "position": {"x": 0.5, "y": 0.5, "z": 0.5}, "radiusM": 0.3}]}, {"seconds": 2, "error": "lens covered"}]}
```

It releases the cell because a file says it is empty. Never use it on a machine that can move. The installed unit never passes it.
