# The observer

In the stateful mode (`docs/STATEFUL.md`) the cell is released only while an observer proves that it is looking. `observe` is that program:

```
hydra-umc-safety-zones observe --feed http://127.0.0.1:9100/cell
```

It reads the observer token from `SAFETY_ZONES_OBSERVER_TOKEN` (or `--token-file`), and every `0.3` seconds sends `POST /heartbeat` and `POST /check`.

**It has not been tried with a real tracker or camera.** No program of this ecosystem produces positions of people in the frame of the zones from a real
camera yet; the feed is where such a tracker plugs in.

## The feed

A file, or an address of this machine (or https), that answers:

```json
{"observedAt": "2026-01-01T12:00:00.000Z", "objects": [{"id": "p1", "position": {"x": 1.0, "y": 0.5, "z": 0.0}, "radiusM": 0.3}]}
```

Positions are in meters, in the frame of the zones. A tracker that cannot see adds `"error": "<what failed>"`.

## It fails closed

No feed configured, a feed that cannot be read, that is older than the maximum age, dated in the future or malformed: the observation is sent as failed and
the verdict is INHIBITED, with the reason in `GET /state`. A missing `objects` list is an error, never an empty cell. If the observer stops, the heartbeat
expires and the service answers INHIBITED by itself.

## Settings

| option | variable | default |
|--------|----------|---------|
| `--url` | `SAFETY_ZONES_OBSERVER_URL` | `http://127.0.0.1:8108` |
| `--feed` | `SAFETY_ZONES_OBSERVER_FEED` | none (the cell stays INHIBITED) |
| `--token-file` | `SAFETY_ZONES_OBSERVER_TOKEN` (the value) | none (the program does not start) |
| `--period` | `SAFETY_ZONES_OBSERVER_PERIOD_S` | `0.3` |
| `--max-age` | `SAFETY_ZONES_OBSERVER_MAX_AGE_S` | `1.0` |

## On the machine

The installer of HYDRA-UMC-OS installs `hydra-umc-safety-observer.service` next to the service. Put `SAFETY_ZONES_OBSERVER_FEED=...` in
`/etc/hydra-umc-safety-zones/safety-zones.env` and run `sudo systemctl enable --now hydra-umc-safety-zones hydra-umc-safety-observer`.

## Simulator (bench only)

`--simulate scenario.json` replays frames instead of reading a feed, so the whole chain (observer, service, SPI bridge) can be tried with no camera:

```json
{"frames": [{"seconds": 5, "objects": []}, {"seconds": 3, "objects": [{"id": "p1", "position": {"x": 0.5, "y": 0.5, "z": 0.5}, "radiusM": 0.3}]}, {"seconds": 2, "error": "lens covered"}]}
```

It releases the cell because a file says it is empty. Never use it on a machine that can move. The installed unit never passes it.
