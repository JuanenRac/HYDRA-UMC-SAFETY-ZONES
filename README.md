<!-- =============================================================================
HYDRA-UMC-SAFETY-ZONES - Safety zones and E-STOP requests for the Vision AI Node
Copyright (C) JuanenRac (Electro Hobby 3D) <electrohobby3d@gmail.com>
GPL-3.0-or-later - see LICENSE
============================================================================= -->

<p align="center">
  <img src="images/HYDRA_UMC_BANNER.svg" alt="HYDRA-UMC-SAFETY-ZONES banner" width="100%">
</p>

# 🛑 HYDRA-UMC-SAFETY-ZONES

<p align="center">🇺🇸 <b>English</b> | <a href="README_spa.md">🇪🇸 Español</a> | <a href="README_fra.md">🇫🇷 Français</a> | <a href="README_ita.md">🇮🇹 Italiano</a> | <a href="README_deu.md">🇩🇪 Deutsch</a> | <a href="README_zho.md">🇨🇳 简体中文</a> | <a href="README_jpn.md">🇯🇵 日本語</a> | <a href="README_por.md">🇵🇹 Português</a></p>

### 🚨 Zone-Breach and E-STOP-Request Logic (v0: no detector, no physical E-STOP yet)

<p align="center">
  <img src="https://img.shields.io/badge/License-GPL%203.0--or--later-blue.svg" alt="GPL 3.0 or later">
  <img src="https://img.shields.io/badge/Safety-ISO%2013849--1%20aspirational-red.svg" alt="Safety">
  <img src="https://img.shields.io/badge/Stage-Functional%20v0-yellow.svg" alt="Stage">
  <img src="https://img.shields.io/badge/Tests-1636%20passing-2ea44f.svg" alt="Tests">
  <img src="https://img.shields.io/badge/Version-0.3.0-0f6cbd.svg" alt="Version">
  <img src="https://img.shields.io/badge/Maturity-functional-0F6CBD.svg" alt="Maturity">
</p>

---

> **Safety and security status:** this ecosystem is not a certified safety system. There is no hardware E-STOP path, no firmware-enforced limits or interlocks; motion commands have moved real machines only on a 3D printer and a pick and place machine (not on a CNC or a laser), and no stop here is a safety function; firmware images are checked with CRC-32 and an Ed25519 signature, and a release build refuses the published development keys (the URTC bootloaders behind the relay no longer take a shared key: the main board verifies an Ed25519 record against a table of public keys, and an expansion board installs an image only when the main board has confirmed that exact image to it); TLS and mutual TLS are optional and off by default; no custom board has been populated or tested yet. Read the [security baseline](https://github.com/JuanenRac/HYDRA-UMC-DOCS/blob/main/docs/SECURITY_BASELINE.md) and the [threat model](https://github.com/JuanenRac/HYDRA-UMC-DOCS/blob/main/docs/THREAT_MODEL.md) before relying on any statement here for the safety of a person.

---

## 📋 At a glance

| | |
|---|---|
| Version | `0.3.0` |
| Maturity | Functional |
| Tests | 1636 (`python -m pytest -q tests`) |
| Stack | Python / 3D vision / Hailo-8 |
| Target | The Raspberry Pi CM5 of a HYDRA-UMC cell |
| On real hardware | Simulated only: tested against emulators, fakes or simulators; no run on real hardware is recorded for this version |

**Jump to:** [Overview](#-overview) · [Architecture](#-architecture) · [Security & Safety](#-security--safety) · [Interfaces](#-interfaces) · [Configuration](#-configuration) · [Quick start](#-quick-start) · [Testing](#-testing) · [Troubleshooting](#-troubleshooting) · [Repository Structure](#-repository-structure) · [Related Projects](#-related-projects)

## 🚦 Project status

Each line is one part of this repository and the light says how far it is today. It is written from what the repository can show (tests, builds, runs), not from what is planned.

🟢 Done and verified · 🟡 Works, with known limits · 🟠 Partly done or not verified yet · 🔴 Not done or not working

| Area | State | What it means here |
|---|---|---|
| Software | 🟡 | Works for its main purpose; the honesty check of this README lists what is still missing |
| Tests | 🟢 | 1636 automated tests, run on every change |
| Real hardware | 🟠 | Simulated only: tested against emulators, fakes or simulators; no run on real hardware is recorded for this version |
| Interface and protocols | 🟡 | The routes or messages it offers are documented and tested with a client; not every client has used them yet |
| Integration | 🟠 | Its messages and routes are checked against the shared contracts of the SDK; it has not run together with the real equipment |
| Security | 🟡 | Access control, input limits or signatures are implemented and tested on a computer; nobody outside the project has reviewed them |
| Deployment | 🟡 | Installed as a service on the CM5 test bench with its installer and unit; restarted on every update |
| Operation | 🟡 | Exposes /metrics in the Prometheus text format with a health summary; it is not wired to a monitoring dashboard yet |
| Updates | 🟡 | Updated through HYDRA-UMC-UPDATER (signed trains, backups and rollback tested on a computer) |
| Stop and safety | 🟠 | The stop path and its limits are implemented and tested against simulators; they have never run on a real machine, and this is not a certified safety system |
| Documentation | 🟢 | README in eight languages, checked against the manifest on every change |

## 🎯 Overview

**HYDRA-UMC-SAFETY-ZONES** is intended to be the critical safety subsystem of the Vision AI Node family. Its intended job is projecting virtual 3D bounding volumes around the robots and monitoring the workspace for human intrusions or foreign objects, using high-speed spatial segmentation from the Hailo-8 NPU (planned: no such pipeline exists yet) to detect breaches in defined "Warning" and "Danger" zones.

This is one of the 4 children of **[HYDRA-UMC-VISION-NODE](https://github.com/JuanenRac/HYDRA-UMC-VISION-NODE)**, the family's integration parent, and its perception input is built on models compiled by its sibling **[HYDRA-UMC-DETECTION-HEF](https://github.com/JuanenRac/HYDRA-UMC-DETECTION-HEF)**.

### Key Points

* 🚦 **Multi-Level Zones (v0):** real `Zone`/`ZoneLevel` (Warning/Danger) definitions over axis-aligned 3D volumes, and real breach checking (`check_breaches`) between a zone set and a set of detected object positions.
* 🛑 **E-STOP requesting (v0, not asserting):** every object whose worst breach is Danger produces a real `EStopRequest`, handed to an `EStopRequester` - see the design boundary below for why nothing here ever asserts the physical stop itself.
* 🔒 **Calibration-freshness enforcement (v0):** every zone set carries an optional `calibration` (version, source, calibrated-on date, max age in days). `evaluate_safety()` checks it **before** running any breach logic - a zone set with no calibration at all, one older than its own declared `max_age_days`, or one dated in the future, always resolves to `INHIBITED`, never falls through to a silent `READY` just because no detected object happens to be near a zone.
* 👁️ **Observer-health enforcement (v0):** `evaluate_safety()` also takes an optional `observation` status (active/inactive, last-observed time, own error) - see [`docs/CLI_REFERENCE.md`](docs/CLI_REFERENCE.md). No observer evidence at all, a disabled observer, an observer-reported error, or a stale observation all resolve to `INHIBITED` before any breach logic runs, exactly like a missing calibration - a crashed detector or a fresh boot must never silently read as "confirmed clear" just because no objects were reported.
* 🎥 **Positions from the cameras, in simulation only (behaviour change in `observe`):** the feed must say where its data comes from (`evidence`: `camera` or `simulator`); without it, or with a simulated feed and no `--accept-simulated-feed` (benches only), the cell stays INHIBITED. HYDRA-UMC-VISION-NODE has a simulated producer of people positions, off by default: see [`docs/OBSERVER.md`](docs/OBSERVER.md). No real camera has been used; it is not a certified safety function and replaces no physical stop.
* 🧮 **Finite-coordinate fail-safe (v0):** `config.py` rejects any `NaN`/`Infinity`/`-Infinity` `x`/`y`/`z` in a zones or detections file *before* `evaluate_safety()` ever runs, resolving straight to `INHIBITED` (exit `3`) instead of evaluating a boundary against a coordinate that cannot represent a real point.
* 🧱 **No NaN switches a zone off, in the library as at the edge:** `Point3D` refuses non-finite coordinates (a NaN zone corner made `contains()` always false: a zone that never trips), `AABB.expanded()` and `velocity_margin_m()` refuse a NaN or infinite margin or speed (a NaN speed built a box of NaN around every zone), and a `DetectedObject` cannot have a NaN position. *(implemented)*
* 🧍 **Objects have an extent:** `DetectedObject.radius_m` (JSON `radiusM`, default 0) makes an object a sphere: it breaches every zone the sphere touches, so a person whose centre is outside a zone but whose arm reaches into it is a breach (`AABB.intersects_sphere`, inclusive like `contains()`; radius 0 is exactly the old point behaviour). *(implemented)*
* 🌐 **JSON/HTTP API (v0.0.7):** the `serve` subcommand exposes `check`'s exact same `evaluate_safety()`/`check_breaches()`/`request_estop_for()` logic over a plain stdlib `http.server` (`POST /check`, `GET /stats`) for callers that aren't the CLI itself - loopback-only by default, matching the `systemd/hydra-umc-safety-zones.service` unit. See [`docs/CLI_REFERENCE.md`](docs/CLI_REFERENCE.md) for every real command, flag and exit code.
* 📏 **Velocity-proportional safety envelopes (v0.1.0, first bounded version):** `POST /check` accepts an optional `toolVelocityMps` (real head/tool speed, meters/second) - every zone's static volume then grows by a margin linear in that speed (`AABB.expanded()`), capped at a fixed maximum. The configured static volume is always the unconditional floor: an omitted or zero velocity leaves every zone byte-for-byte unchanged, and the scaling can only ever grow a zone, never shrink one.
* 📐 **Optional ISO 13855 / ISO 13857 separation model:** a zones file may declare `"separation": {"approach_speed_mps": K, "total_stop_time_s": T, "intrusion_distance_m": C}` (plus an optional `tool_deceleration_mps2`). The zones then grow by `S = K·T + C` plus the distance the tool still travels while the machine stops (`v·T`, and `v²/2a` when the deceleration is given), capped at 10 m. Every figure comes from the cell's own risk assessment; nothing is assumed. The linear margin stays as the conservative floor, so the model can only grow a zone, and with a model the zones grow even when no velocity is sent. K, T and C have no default and can be given per zone: a zone without them is reported as `not_evaluated` (never computed with an invented figure) next to `evaluated_safe` and `evaluated_unsafe`, in `POST /check` and `GET /state`, and `separation_required` makes that INHIBITED; `S = K·T + C` is indicative, not a certification. *(implemented, off unless declared)*
* 🔐 **The server can hold its own rules (v0):** `serve --zones-file PATH` fixes the zones and the calibration on the server (a request that sends its own zones is refused and every verdict carries the file's `configSha256`); `--max-observation-age-seconds` and `--max-calibration-age-days` cap how long a request may claim its evidence stays valid; `--token` / `SAFETY_ZONES_TOKEN` makes `POST /check` demand a bearer token; a client that announces a body and sends nothing is dropped after 10 s. Without `--zones-file`, whoever can reach the port decides the zones, so keep it on loopback or behind a token. NaN and Infinity are refused in every JSON input, a time without a time zone is refused, a cell with no zones is not accepted, and anything the CLI cannot read is `INHIBITED` (exit `3`), never exit `1`. *(implemented)*
* 📐 **Dynamic Occlusion (planned):** automatically masking the robot's own structure out of safety triggers, so the robot does not "detect itself" as an intrusion.
* 🔍 **Foreign Object Detection (planned):** identifying tools or debris left in the workspace.
* 🎥 **Real 3D occupancy mapping from Hailo-8 (planned):** v0's `check` subcommand takes detected-object positions from a JSON file precisely because the real Hailo-8 spatial segmentation pipeline that would produce them doesn't exist yet in this environment - see "Honesty check" below.
* 🧩 **Why it exists as its own project:** safety logic has a different verification bar than the rest of perception - isolating it in its own service means it can be tested, audited, and eventually certified (see the ISO 13849-1 badge above, aspirational at this stage) independently of camera pipeline or model-compilation changes elsewhere in the family.
* 🔏 **Signed verdicts and a CAN E-STOP request (both optional):** with `--state-key-file` every verdict carries `sdkSafetyStateSignature` (HMAC-SHA256 over the state, a counter that only goes up and the key id), and `effective_state` reads anything unsigned, forged, old or replayed as `INHIBITED`; with `--can-estop-config` a danger verdict sends a TRIP on identifier 0x001 of a CAN bus with python-can, the emergency-stop frame that HYDRA-UMC defines for the whole stack (reason: safety zone; with an epoch and a sequence number). The older frames of this service, with a check byte and a heartbeat that goes out only while the last verdict is READY, stay as a secondary path with `"protocol": "legacy"`. Tried with a simulated bus only.
* 🔑 **Ed25519 as an option for the signed verdicts (off by default, HMAC stays the default):** `serve --state-signing-alg ed25519 --state-key-file KEY.pem` signs with a private key that is kept outside the repository and never printed (`state-keygen` creates the pair without overwriting anything), so a consumer holds only the public key and cannot sign; `signing.verify` takes `expected_alg`, so a verdict signed with the other algorithm, with none, altered, old or replayed is `INHIBITED`. Needs the `cryptography` package.
* 🩺 **A uniform `GET /health`, closed by default:** `serve --health-open` (or `HYDRA_UMC_SAFETY_ZONES_HEALTH_OPEN=1`) makes the service answer `GET /health` with `{"status": "ok", "service": ..., "version": ...}`, the same body in every service of the family; without the switch the route answers `404` like a route that does not exist. A caller that is not on loopback must present the bearer token of the service, and the body carries no path, configuration or secret.
* 🪪 **The identity of HYDRA-UMC-SERVER, off by default:** `serve --identity-key-file FILE` (or `HYDRA_UMC_SAFETY_ZONES_IDENTITY_KEY_FILE=FILE`) makes the service accept the signed token that the server issues at login, next to its own token: a viewer may read but not change, and a request with no credential is refused even on loopback. Without the switch nothing changes.

**A critical design boundary, already decided and now enforced in code:** this project only ever **detects and requests** an E-STOP - it never asserts the physical stop signal itself. By default the requester is `NullEStopRequester` (`estop.py`), which records what it would have sent without transmitting anything; an optional CAN configuration (`--can-estop-config`, off by default) uses a requester that sends the stop frame instead, never run on a real bus. Actually cutting motor power over CAN is [HYDRA-UMC](https://github.com/JuanenRac/HYDRA-UMC)'s (the firmware's) responsibility, on hardware built for that role. Keeping the boundary there means a bug in this Python service can fail to *request* a stop, but can never *prevent* the firmware from enforcing one independently. The firmware side of that frame is written and tested on a PC only: this defence in depth has never run on a board.

**Honesty check - what actually runs today:** the real entry point (`src/hydra_umc_safety_zones/main.py`) still prints identity/version/role on a bare call, but now also has a real `check --zones PATH --detections PATH [--observation PATH]` subcommand: it loads a zone set (zones + optional calibration metadata), detected-object positions, and an optional observation status from JSON, checks calibration freshness first, then observer health (no observation status, a disabled/errored/stale observer all fail safe the same way a missing calibration does), then runs real breach checking, requests E-STOPs for every Danger breach, and exits 0 (Ready) / 1 (Warning) / 2 (Danger, E-STOP requested) / 3 (Inhibited - calibration missing/expired, or observer missing/disabled/stale/errored) depending on the outcome. What is genuinely not real yet: the Hailo-8 spatial segmentation that would produce those detected-object positions on real hardware, self-occlusion masking, the real observer process whose liveness `--observation` reports, and any real CAN transport for the E-STOP request. See [`CHANGELOG.md`](CHANGELOG.md) for exactly what has shipped so far, and "Roadmap & Known limits" below for what remains open.

## 🧩 Role in HYDRA-UMC

**HYDRA-UMC-SAFETY-ZONES** is the safety subsystem of the Vision AI Node family: it checks the positions of detected objects against Warning and Danger volumes around the robots and answers READY, WARNING, DANGER or INHIBITED. It only ever requests an emergency stop; the physical stop stays in the hardware of the controller.

> **Platform:** where this README says CM5, it means the pilot bench that runs today; the target platform of HYDRA-UMC is an NVIDIA Jetson Orin NX 16 GB, a design that has not been built or tested.

## 🏛️ Architecture

<p align="center">
  <img src="images/architecture.svg" alt="HYDRA-UMC-SAFETY-ZONES architecture" width="100%">
</p>

<details>
<summary>Text version of the diagram (Mermaid)</summary>

```mermaid
flowchart TB
    DET["Object Detection (Hailo-8) - planned"] --> SEG["Spatial Segmentation - planned"]
    SEG --> MAP["3D Occupancy Map - planned"]
    MAP --> CAL{"Calibration Fresh? - real v0"}
    CAL -- No --> INHIBIT["INHIBITED - real v0 (fail-safe)"]
    CAL -- Yes --> OBS{"Observer Active & Fresh? - real v0"}
    OBS -- No --> INHIBIT
    OBS -- Yes --> ZONE{"Zone Check - real v0"}
    ZONE -- Warning --> SLOW["Velocity Scaling Command - planned"]
    ZONE -- Danger --> STOP["CAN E-STOP Request - real v0 (request only)"]
    SLOW --> CAN["HYDRA CAN Bus - planned"]
    STOP --> CAN
```

</details>

### INTENDED SAFETY LOGIC FLOW

The diagram below is the target data flow this project is being built towards. `CAL` (calibration check), `OBS` (observer-health check), `ZONE` (Zone Check) and the Warning/Danger split after it are real today, driven by `evaluate_safety()` (which wraps `check_breaches()`/`request_estop_for()`), given detected-object positions from a JSON file. Everything upstream of `CAL`/`OBS`/`ZONE` (the real Hailo-8 pipeline, and the real observer process whose liveness `OBS` checks) and downstream of `STOP` (the real CAN transport) is still future work.

### ADVANCED TECHNICAL INFORMATION

### The detect-vs-enforce boundary, and why it matters here specifically

Of everything in this README, this is the one design decision that is not just an implementation detail: this service is meant to *decide* that a stop is needed and *request* it over CAN, but the actual, physical motor-power cut happens on hardware inside [HYDRA-UMC](https://github.com/JuanenRac/HYDRA-UMC) built and certified for that role. This is a deliberate defense-in-depth choice - a software bug here (a crash, a hang, a bad frame) degrades to "no new stop requests get sent", not to "the robot's existing safety hardware stops working".

### Why no `hardware/`, `firmware/`, `os/` or `models/` here

CM5 + Hailo-8 is off-the-shelf hardware with no board of its own to design, so - like the rest of the Vision AI Node family - no `hardware/`/`firmware/` folder exists here. `os/` (the shared HydraOS image) and `models/` (the compiled `.hef` files actually served to the NPU) live only in the integration parent, [HYDRA-UMC-VISION-NODE](https://github.com/JuanenRac/HYDRA-UMC-VISION-NODE), since it owns the CM5 host image and the Hailo-8 device handle.

### Design decisions already made

* **Version read from installed package metadata, not hardcoded** - `main.py` calls `importlib.metadata.version("hydra-umc-safety-zones")` instead of a second `__version__` string, so `bump_version.py` only ever has one place to edit.

* **AABB zones, not meshes or convex hulls** - the simplest volume that still lets `check_breaches()` be exact and fast; a real perimeter is very often close to a box in practice, and a richer shape can be added later behind the same `Zone`/`AABB.contains()` interface without touching `breach.py` or `estop.py`.
* **Zone-boundary containment is inclusive, not exclusive** - `AABB.contains()` treats a point exactly on the edge as inside. For a safety perimeter, that is the conservative direction to be wrong in: it can only cause an earlier breach report, never a missed one.
* **`NullEStopRequester` is the requester unless a CAN configuration is given** - the default records and sends nothing; the CAN requesters of `can_estop.py` and `hydra_estop.py` are optional, off by default and never run on a real bus (see "A critical design boundary" above).
* **Zones and detections are plain JSON, not YAML** - `pyproject.toml`'s dependency list is still `[]`; `json` is stdlib, `pyyaml` is real future work once there is an actual zone-authoring tool worth serializing for.
* **Calibration is checked before any breach logic runs, never after** - `evaluate_safety()` returns `INHIBITED` the moment calibration is missing or expired, before `check_breaches()` is even called. This is deliberate: a stale calibration means the zone geometry itself cannot be trusted, so the outcome of running breach checks against it would be meaningless either way - checking calibration first also means an expired calibration always wins over what would otherwise look like a real Danger breach, not the other way around.
* **A missing `"calibration"` key loads successfully, it just means `INHIBITED`** - `load_zone_set()` never raises just because a zones file predates this feature or was hand-written without calibration metadata; it fails safe by design at evaluation time instead of failing to load at all.
* **`--observation`/`"observation"` is optional at the interface level, not at the safety level** - a caller that never passes it gets an honest `INHIBITED` every time, never a crash and never a silent `READY`; this keeps the parsing layer backward-compatible for callers not yet updated while still closing the real gap where an empty `objects` list was indistinguishable from a real, active observer confirming the cell clear.

## 🖼️ Screenshots

Captured on a test bench with made-up sample data and no real installation behind them.

<p align="center">
  <img src="images/screenshots/check.png" alt="Zone check" width="100%">
</p>

<p align="center"><em>`check` with an object inside the danger zone, and the same check refused because the zones have no calibration.</em></p>

## 🔒 Security & Safety

| Threat | Defence | Where |
|---|---|---|
| A stale or missing calibration keeps a zone silently quiet | `evaluate_safety()` checks the calibration before any breach logic and answers INHIBITED when it is missing or too old | `calibration.py`, `safety_state.py` |
| An observer that is off or silent makes an empty scene look safe | Without evidence that an observer is active and recent the answer is INHIBITED, never READY | `observation.py` |
| A NaN or infinite number makes a zone that never trips | `Point3D` and the JSON loader refuse non-finite numbers; the command line then ends with exit code 3 and INHIBITED | `geometry.py`, `config.py` |
| A caller loosening the perimeter by sending its own zones | With `--zones-file` the server holds the zones itself and refuses a request that brings its own; a Bearer token (`SAFETY_ZONES_TOKEN`) is compared in constant time, bodies stop at 1 MiB and 32 connections are served at once | `api.py`, `main.py` |

**What it never does:** assert the physical stop, or report READY on a guess.

## 🔌 Interfaces

`serve --decision-log FILE` (or `SAFETY_ZONES_DECISION_LOG`; `-` for standard error) writes one JSON line per `POST /check` verdict with the time, the state, the reason, the hash of the configuration and the number of breaches and stop requests. It is off unless given, and a log that cannot be written never changes the verdict.

`GET /state` (same token as `POST /check`) returns the latest verdict as the SDK SafetyState with the time it was reached, or `404` before the first one; a consumer such as the visual servoing service reads it instead of trusting what a caller says. It is kept in memory only.

**Zone shapes (optional).** A zones file with `"geometry": {"shapes": true}` may use zones of shape `obb` (oriented box), `cylinder` (vertical) and `capsule` next to the boxes. They are off by default: a file that names one without the switch is refused, and box files behave exactly as before. Every shape over-estimates the zone and never under-estimates it, and `"mode": "bounding"` replaces each shape by the box that contains it. Nothing here has been tried with a real robot, and it does not know where the robot is, so a capsule on a link of an arm is a fixed zone. See `docs/GEOMETRY.md`.

**Stateful mode (optional).** `serve --stateful` (or `SAFETY_ZONES_STATEFUL=1`, or `"stateful": {"enabled": true}` in the zones file) adds `POST /heartbeat`, where the observer proves it is alive: each heartbeat counts for a few seconds on the clock of the service, whatever time the observer wrote, and a request may then no longer bring its own observation. `GET /events` pushes the state as Server-Sent Events when it changes and publishes INHIBITED by itself when a verdict or the heartbeat expires; a consumer must treat silence as not safe. It lives in memory only, publishes nothing to MQTT and has not been tried with a real observer. Off by default, the two routes do not exist. See `docs/STATEFUL.md`.

**Robot body (optional).** With `"geometry": {"robot_body": true}` in the zones file, `POST /check` (and `check --body FILE`) accepts a `robotBody`: the two ends of each segment of the robot, as forward kinematics placed them, and a radius that the installation declares for each segment (there is no default). The service builds the capsules in the frame of the zones and compares them with the zones, with the same velocity and separation margins as a detected object, always over-estimating: each segment is cut into spheres that contain it, and a harness with a fixed seed checks that a zone around any point of the capsule is a breach. It is off by default: a request that carries a body is then refused with `400` and INHIBITED (never ignored), a malformed body refuses the whole request, and `required` makes a request without a body INHIBITED. `body-from-fk` turns the output of `hydra-umc-physics-replica fk --json` plus a file that names the segments into the body; this service never runs that program. Nothing here has been tried with a real robot and it is not a certified safety function. See `docs/ROBOT_BODY.md`.

**Alarm of A.R.M.O.R. (optional).** `"armorAlarm": {"enabled": true}` in the zones file makes the service read `armor/alarm/<node_id>/state` from an MQTT broker (`pip install "hydra-umc-safety-zones[mqtt]"`) and turn each message into an SDK SafetyState with a table you set. A sounding alarm, a panel that has gone silent and a corrupt message **inhibit new starts** (the verdict is INHIBITED, shown in `armorAlarm` and on `GET /armor-alarm`) and never stop a machine that is running, not even the safe heartbeat; the inhibition is lifted only when the panel says there is no alarm and a configurable time goes by. SAFE_STOP is possible only with `safeStop` switched on, and it is off by default. The state must be signed by A.R.M.O.R. (`requireSignature`, on by default, with the key in a file outside the repository): an unsigned or wrongly signed state is refused, counted and audited, and can never lift an inhibition. Off by default; not tried with a real alarm. See `docs/ARMOR_ALARM.md`.

**The state file of the cell (optional).** A zones file with `"cellState": {"enabled": true}` makes the service write the file that the bridges of the laser, the CNC and the 3D printer read as the state of the cell (`[cell_state] source = "file"`): `READY` only while the last verdict is `READY` and recent and no hold is in force, `INHIBITED` before the first verdict or when verdicts stop coming, `SAFE_STOP` at a clean stop, and a file that is no longer refreshed (the service died) is read as `SAFE_STOP` by the bridges. It is off by default; the path and the ages are in the zones file. See `docs/CELL_STATE.md`. Not tried with a real bridge.

## ⚙️ Configuration

The HTTP service is configured with flags; two of them can also come from the environment.

| Variable | Default | What it sets |
|---|---|---|
| `--addr` | `127.0.0.1` | address the API binds to |
| `--port` | `8108` | port of the API |
| `--zones-file` / `SAFETY_ZONES_FILE` | none | zones and calibration that the server holds fixed (the unit reads `/etc/hydra-umc-safety-zones/zones.json`) |
| `--token` / `SAFETY_ZONES_TOKEN` | none | Bearer token that POST /check requires |
| `--max-observation-age-seconds` | none | ceiling for the age a request may declare for its observation |
| `--max-calibration-age-days` | none | ceiling for the calibration's maximum age in days |

## 🚀 Quick start

Requires Python 3.10 or newer.

```bash
./build.sh  # Linux, macOS (build.bat on Windows)
./run.sh
./run.sh check --zones zones.json --detections detections.json --observation observation.json
./run.sh serve --zones-file zones.json --port 8108
```

## 🧪 Testing

1636 automated tests run with `python -m pytest -q tests`. They need no hardware and nothing outside this machine.

The CI runs `HYDRA_UMC_CI=1 python tools/ci_validate.py`, which checks the manifest, the documents, the eight READMEs and the pictures.

## 🏗️ Build & Release

### Prerequisites

* **Python 3.10 or newer** on your `PATH` (the scripts try `python3` then fall back to `python`).
* No safety/vision runtime dependency is required yet - **zero third-party runtime dependencies** at this stage (`dependencies = []` in `pyproject.toml`); `pytest` is a dev-only extra used solely for the real test suite.
* A few tens of MB of disk space for a local virtual environment under `.venv/`.

### Step by step

```bash
# Linux / macOS
./build.sh
```

1. **Version check** - reads and prints the project version; building never changes it (only `python tools/hydra_project_tool.py bump` raises it).
2. **Virtual environment** - creates `.venv/` if missing; reuses it otherwise.
3. **Editable install (with dev extras)** - `pip install -e ".[dev]"` so `src/` edits take effect immediately, pulls in `pytest`, and registers the `hydra-umc-safety-zones` console entry point.
4. **Compile-check** - `python -m compileall -q src` byte-compiles every file under `src/`, catching syntax errors ecosystem-wide.
5. **Real test suite** - `pytest tests/` runs all 1636 tests.

`set -euo pipefail` stops the script at the first failing step; the window stays open (`Press Enter to close...`) if it was double-clicked instead of run from an already-open terminal.

```bash
./run.sh
```

Locates the interpreter inside `.venv` (handling both the POSIX and Windows `.venv` layouts) and runs `python -m hydra_umc_safety_zones.main`, forwarding any arguments.

Bare invocation prints name + version + role:

```text
HYDRA-UMC-SAFETY-ZONES v0.3.0
Real-time 3D intrusion detection and E-STOP orchestration for robotic safe-working areas.
```

The real `check` subcommand needs a zones file and a detections file, both plain JSON, plus an optional observation-status file. `calibration` is optional in the zones file, and `--observation` is optional on the command line - see below for what happens without either:

```json
// zones.json
{
  "calibration": {"version": "cal-1", "source": "manual", "calibrated_at": "2024-01-15", "max_age_days": 30, "calibrated_by": "A. Operator"},
  "zones": [
    {"id": "warn1", "level": "warning", "min": {"x": 0, "y": 0, "z": 0}, "max": {"x": 5, "y": 5, "z": 5}},
    {"id": "danger1", "level": "danger", "min": {"x": 0, "y": 0, "z": 0}, "max": {"x": 1, "y": 1, "z": 1}}
  ]
}
```

```json
// detections.json
{"objects": [{"id": "op1", "position": {"x": 0.5, "y": 0.5, "z": 0.5}}]}
```

```json
// observation.json - real evidence the detections above actually came
// from an active, recently-updated observer
{"active": true, "observedAt": "2024-01-15T12:00:00Z", "maxAgeSeconds": 5}
```

The dates in these examples are only examples: `calibrated_at` must be recent enough for `max_age_days`, and `observedAt` must be within `maxAgeSeconds` of now (with a time zone, such as a trailing `Z`); with the dates shown, the result today is `INHIBITED`, not the `DANGER` below.

```bash
./run.sh check --zones zones.json --detections detections.json --observation observation.json
```

```text
SAFETY STATE: DANGER - object(s) ['op1'] breached a danger zone
BREACH: object 'op1' inside warning zone 'warn1'
BREACH: object 'op1' inside danger zone 'danger1'
E-STOP REQUESTED: object 'op1' breached danger zone 'danger1' (not asserted - see estop.py)
```

Exits `2` (Danger, E-STOP requested), `1` (Warning-only breach), `0` (no breach, calibration valid, observer active and fresh), or `3` (**Inhibited** - calibration missing/expired, or no/disabled/stale/errored observer, checked before any breach logic runs). Real example of the fail-safe path - the same `detections.json` above, but `zones.json` with no `"calibration"` key at all:

```bash
./run.sh check --zones zones_no_calibration.json --detections detections.json --observation observation.json
```

```text
SAFETY STATE: INHIBITED - no calibration metadata present - zone geometry cannot be trusted
```

Exit `3` - note there is no `BREACH`/`E-STOP` output at all, even though `op1` is inside both zones: an untrusted zone set never reaches the breach-checking step. Omitting `--observation` entirely fails safe the same way, even with a fresh calibration and no object near a zone:

```bash
./run.sh check --zones zones.json --detections detections_clear.json
```

```text
SAFETY STATE: INHIBITED - no observation status provided - cannot confirm the supplied detections reflect a real, active observer
```

```bat
:: Windows - identical steps, batch syntax
build.bat
run.bat
run.bat check --zones zones.json --detections detections.json --observation observation.json
```

The same `check` logic is also reachable over HTTP, for callers that
aren't the CLI itself - `zones`/`detections`/`observation` travel in the
JSON body instead of a file path:

```bash
./run.sh serve --addr 127.0.0.1 --port 8108
# in another terminal:
curl -s -X POST http://127.0.0.1:8108/check -d '{"zones": {...}, "detections": {...}, "observation": {...}}'
```

See [`docs/CLI_REFERENCE.md`](docs/CLI_REFERENCE.md) for the full command/flag/exit-code reference, including every real state (`READY`/`WARNING`/`DANGER`/`INHIBITED`) captured from an actual run.

### Troubleshooting

* **`python`/`python3` not found** - install Python 3.10+ and ensure it is on `PATH`.
* **`compileall` fails** - a real syntax error was introduced under `src/`; the build stops without touching the install, on purpose.
* **"No `.venv` found" from `run.sh`/`run.bat`** - run `build.sh`/`build.bat` at least once first.
* **Stale editable install** - delete `.venv/` and rebuild; rarely needed.
* **`check` exits non-zero** - that is real, working behavior, not a failure: `1` means a Warning-only breach was found, `2` means a Danger breach requested an E-STOP, `3` means the zone set's calibration is missing/expired or the observer status is missing/disabled/stale/errored (fail-safe, checked before breach logic ever runs). Only a Python traceback or a malformed-JSON error is an actual bug.

## 🩺 Troubleshooting

| You see | Because | Do |
|---|---|---|
| `SAFETY STATE: INHIBITED` + exit code 3 | The calibration or the observation is missing or too old, or a number in the files is not finite | Read the message, refresh the calibration or the observation file, and run `check` again |
| HTTP 401 | A token is set on the server and the request has none or a wrong one | Send `Authorization: Bearer <token>` |

## 📂 Repository Structure

<p align="center">
  <img src="images/repository-structure.svg" alt="Repository structure of HYDRA-UMC-SAFETY-ZONES" width="100%">
</p>

<details>
<summary>Text version of the tree</summary>

```text
HYDRA-UMC-SAFETY-ZONES/
├── src/hydra_umc_safety_zones/   source code
│   ├── __init__.py               Package description and version
│   ├── geometry.py               Real Point3D/AABB primitives
│   ├── zones.py                  Real ZoneLevel/Zone/ZoneSet definitions
│   ├── shapes.py                 Oriented boxes, cylinders and capsules
│   ├── robot_body.py             The robot body as capsules, over-estimated
│   ├── fk_input.py               Robot body from the output of fk --json
│   ├── breach.py                 Real zone-breach checking
│   ├── calibration.py            Real calibration-freshness tracking
│   ├── observation.py            Real observer-health tracking - mirrors calibration.py
│   ├── separation_eval.py        Separation distance per zone: evaluated safe, unsafe or not evaluated
│   ├── safety_state.py           Real fail-safe decision: READY/WARNING/DANGER/INHIBITED
│   ├── estop.py                  Real E-STOP requesting (never asserting)
│   ├── config.py                 Real JSON loading for zones/detections/observation
│   ├── config_access.py          Zones file location and access check
│   ├── api.py                    Plain JSON/HTTP surface (stdlib http.server) over the real `check` logic
│   ├── stateful.py               Heartbeats and pushed state (optional)
│   ├── armor_alarm.py            House alarm of A.R.M.O.R. inhibits starts (optional)
│   ├── armor_alarm_mqtt.py       MQTT link that feeds the alarm reading (optional)
│   ├── signing.py                HMAC signature of the safety state (optional)
│   ├── can_estop.py              Older E-STOP frames over CAN (secondary)
│   ├── hydra_estop.py            E-STOP TRIP on id 0x001 (CAN, optional)
│   └── main.py                   Entry point + real `check` subcommand
├── tests/                        Real tests: geometry, breach, calibration, observation, safety_state, estop, config, api, CLI
├── docs/                         Documentation and safety standards
├── images/                       README banner and screenshots
├── systemd/                      service unit
├── tools/                        project tools and CI checks
├── .github/                      CI workflow and issue templates
├── pyproject.toml                package metadata
├── bump_version.py               explicit version bump
├── bump_manifest_version.py      Syncs hydra-umc.project.json's version to the native one (--sync)
├── build.sh / build.bat          venv + editable install (dev extras) + compile-check + tests
├── run.sh / run.bat              Runs the entry point from the local venv (forwards args)
├── CHANGELOG.md                  what changed in each version
├── Dockerfile                    container image
├── build-test.sh                 non-mutating build check
├── hydra-umc.project.json        manifest: version, maturity, family
└── test.sh                       runs the tests
```

</details>

## 🗺️ Roadmap & Known limits

**Known limits today**

**What works today:** real Warning/Danger zone definitions and breach checking (`geometry.py`/`zones.py`/`breach.py`), real calibration-freshness enforcement that fails safe to `INHIBITED` before any breach logic runs (`calibration.py`/`safety_state.py`), a real E-STOP *requesting* pipeline that respects the detect-vs-enforce boundary by construction (`estop.py`), a real `check` CLI subcommand over JSON zone/detection files, and 1636 passing tests - see [`CHANGELOG.md`](CHANGELOG.md) for the full real build/run output.

**What is still open, in no particular order and with no committed timeline:**

* Real 3D occupancy mapping from Hailo-8 spatial segmentation, to actually produce the detected-object positions `check` currently expects as a JSON input.
* Dynamic self-occlusion masking of the robot's own structure.
* A real CAN transport implementing `EStopRequester` towards [HYDRA-UMC](https://github.com/JuanenRac/HYDRA-UMC) - `estop.py` already defines the interface a real implementation would need to satisfy.
* Any real safety certification work (the ISO 13849-1 badge above states an aspiration, not a completed certification).

## 🌍 Languages

This README and the documents of the repository exist in eight languages: English, Spanish, German, French, Italian, Japanese, Chinese and Portuguese (Portugal). They are written together and checked in the CI so that the eight files have the same sections and the same links. This repository has no screen or message catalogue of its own, so there are no interface strings to translate.

## 🔗 Related Projects

This project is part of the HYDRA-UMC robotics ecosystem by the same author (JuanenRac / Electro Hobby 3D). Worth knowing about, since a request might actually be about one of these rather than this repository.

**Parent Project**
- **[HYDRA-UMC-VISION-NODE](https://github.com/JuanenRac/HYDRA-UMC-VISION-NODE)** — integration hub for the Hailo-8 vision pipeline, with a real per-stage hardware-readiness check; the parent this repo is one specific stage or consumer of, within its own perception pipeline.

**Sibling Projects** — the other stages/consumers of HYDRA-UMC-VISION-NODE's own Hailo-8 perception pipeline
- **[HYDRA-UMC-VISION-STREAMER](https://github.com/JuanenRac/HYDRA-UMC-VISION-STREAMER)** — real GStreamer pipeline + MediaMTX config generator with a real HailoRT integration boundary.
- **[HYDRA-UMC-DETECTION-HEF](https://github.com/JuanenRac/HYDRA-UMC-DETECTION-HEF)** — real compiled-model registry with Hailo-architecture/checksum safe-load verification.
- **[HYDRA-UMC-VISUAL-SERVOING-API](https://github.com/JuanenRac/HYDRA-UMC-VISUAL-SERVOING-API)** — Position-Based Visual Servoing correction law with authorisation gated on the zone state; no camera pose estimation yet.

**Directly Related**
- **[HYDRA-UMC](https://github.com/JuanenRac/HYDRA-UMC)** — the robot-arm motherboard design: NVIDIA Jetson Orin NX host + dual-core STM32H757 (the CM5 stays as the pilot bench), meant to orchestrate up to 8 tool arms over CAN-OTA/SPI-OTA (firmware at an early stage; no populated board yet); this project can request an E-STOP, but the firmware has no E-STOP path yet.

**Also Part of the Ecosystem**

*Core Hardware & Platform*
- **[HYDRA-UMC-OS](https://github.com/JuanenRac/HYDRA-UMC-OS)** — reproducible Raspberry Pi OS product layer for the CM5: read-only agent, validated config/profiles, WiFi first-contact provisioning.
- **[HYDRA-UMC-SDK](https://github.com/JuanenRac/HYDRA-UMC-SDK)** — the shared JSON-Schema contract and software job-gate boundary every bridge validates its commands against (not a certified safety function).
- **[HYDRA-UMC-CONNECTOR-HUB](https://github.com/JuanenRac/HYDRA-UMC-CONNECTOR-HUB)** — declarative adapter-manifest registry and validator for external-machine connectors; extends the SDK's own contract idea to external machines without replacing the industrial-gateway projects.

*Core Backend & Clients*
- **[HYDRA-UMC-SERVER](https://github.com/JuanenRac/HYDRA-UMC-SERVER)** — the real headless backend (REST/WebSocket) every control client actually talks to.
- **[HYDRA-UMC-STUDIO](https://github.com/JuanenRac/HYDRA-UMC-STUDIO)** — web control dashboard with real-time multi-robot 3D visualization.
- **[HYDRA-UMC-SUITE](https://github.com/JuanenRac/HYDRA-UMC-SUITE)** — desktop (PySide6) swarm command center for multiple servers at once, packaged as a standalone executable.
- **[HYDRA-UMC-ANDROID-CONTROL](https://github.com/JuanenRac/HYDRA-UMC-ANDROID-CONTROL)** — native Android control app with biometric login and a paired Wear OS companion.
- **[HYDRA-UMC-IOS-CONTROL](https://github.com/JuanenRac/HYDRA-UMC-IOS-CONTROL)** — iOS/iPadOS control app (SwiftUI) with real-time WebSocket sync.
- **[HYDRA-UMC-DSI](https://github.com/JuanenRac/HYDRA-UMC-DSI)** — native touch UI for the onboard 7" DSI touchscreen, embedded on the CM5 itself.
- **[HYDRA-UMC-EDITOR-URDF](https://github.com/JuanenRac/HYDRA-UMC-EDITOR-URDF)** — desktop graphical URDF creator/editor that pushes finished models into STUDIO's own catalog.
- **[HYDRA-UMC-EDITOR-STL](https://github.com/JuanenRac/HYDRA-UMC-EDITOR-STL)** — desktop STL model editor, transforming/replacing/removing/adding real parts in the same model catalog HYDRA-UMC-EDITOR-URDF also edits.
- **[HYDRA-UMC-BRIDGE-AMR](https://github.com/JuanenRac/HYDRA-UMC-BRIDGE-AMR)** — coordination boundary for AGV/AMR fleets via a VDA 5050 MQTT publisher (tested against an emulated fleet only).
- **[HYDRA-UMC-BRIDGE-CNC](https://github.com/JuanenRac/HYDRA-UMC-BRIDGE-CNC)** — high-level CNC-cell coordinator with GRBL status/control-byte access (tested against an emulator only).
- **[HYDRA-UMC-BRIDGE-DROIDS](https://github.com/JuanenRac/HYDRA-UMC-BRIDGE-DROIDS)** — coordination boundary for legged/humanoid droids, with a Boston Dynamics Spot command sender (tested against an emulator only).
- **[HYDRA-UMC-BRIDGE-LASER](https://github.com/JuanenRac/HYDRA-UMC-BRIDGE-LASER)** — laser-cell coordinator reading 3 key/enclosure/interlock GPIO signals (tested against a fake chip only; it cannot arm or fire a laser).
- **[HYDRA-UMC-BRIDGE-OPENPNP](https://github.com/JuanenRac/HYDRA-UMC-BRIDGE-OPENPNP)** — safe high-level board-flow coordinator for OpenPnP pick-and-place.
- **[HYDRA-UMC-BRIDGE-PRINTER3D](https://github.com/JuanenRac/HYDRA-UMC-BRIDGE-PRINTER3D)** — safe coordination boundary for Moonraker/Klipper 3D printers, with real gated job commands.
- **[HYDRA-UMC-BRIDGE-ROS2](https://github.com/JuanenRac/HYDRA-UMC-BRIDGE-ROS2)** — coordinator with a lazily imported rclpy ROS 2 transport (not yet run against a ROS 2 installation).
- **[HYDRA-UMC-BRIDGE-UAV](https://github.com/JuanenRac/HYDRA-UMC-BRIDGE-UAV)** — coordination boundary for camera-equipped UAVs, with a MAVLink command sender (tested against an emulator only).

*URTC Tool Platform*
- **[URTC](https://github.com/JuanenRac/URTC)** — firmware for the physical Universal Robot Tool Controller PCB, 25+ tool profiles over CAN bus.
- **[URTC-FLASHER](https://github.com/JuanenRac/URTC-FLASHER)** — desktop GUI flashing tool for URTC boards, CAN-OTA plus full-chip SWD/JTAG.
- **[URTC-TESTER](https://github.com/JuanenRac/URTC-TESTER)** — desktop live CAN-bus diagnostic tool for URTC boards, one panel per tool profile.
- **[URTC-WEB-STUDIO](https://github.com/JuanenRac/URTC-WEB-STUDIO)** — browser-based alternative to URTC-TESTER via the Web Serial API, no local install needed.
- **[URTC-GATEWAY](https://github.com/JuanenRac/URTC-GATEWAY)** — gateway in front of the URTC CAN bus: an allowed list of identifiers, a rate limit and a session key; software tested on a computer, not yet on a real bus.

*Cognitive AI Node (Hailo-10)*
- **[HYDRA-UMC-COGNITIVE-NODE](https://github.com/JuanenRac/HYDRA-UMC-COGNITIVE-NODE)** — integration hub for the Hailo-10 cognitive pipeline (LLM/VLA/voice orchestration).
- **[HYDRA-UMC-VLA-ENGINE](https://github.com/JuanenRac/HYDRA-UMC-VLA-ENGINE)** — real action-token encoding/decoding and trajectory generation for a Vision-Language-Action model.
- **[HYDRA-UMC-VOICE-UI](https://github.com/JuanenRac/HYDRA-UMC-VOICE-UI)** — real voice front-end (VAD + intent parser) with a bounded, confirmation-gated Watch relay.
- **[HYDRA-UMC-SEMANTIC-PLANNER](https://github.com/JuanenRac/HYDRA-UMC-SEMANTIC-PLANNER)** — real rule-based task decomposition and semantic error recovery over MCU error codes.
- **[HYDRA-UMC-DOCS-QA](https://github.com/JuanenRac/HYDRA-UMC-DOCS-QA)** — real stdlib-only TF-IDF document search over this ecosystem's own Markdown docs.
- **[HYDRA-UMC-LOCAL-TECHNICIAN](https://github.com/JuanenRac/HYDRA-UMC-LOCAL-TECHNICIAN)** — local, policy-gated AI maintenance technician for the ecosystem itself - observes, diagnoses and proposes fixes; the two highest risk levels are deliberately not implemented yet.

*Orchestration & Swarm*
- **[HYDRA-UMC-ORCHESTRATOR](https://github.com/JuanenRac/HYDRA-UMC-ORCHESTRATOR)** — integration hub with a real gRPC/Protobuf health-report contract and mission state machine.
- **[HYDRA-UMC-JOB-DISPATCHER](https://github.com/JuanenRac/HYDRA-UMC-JOB-DISPATCHER)** — real priority-based job queue with deduplication, over a real HTTP API.
- **[HYDRA-UMC-NODE-HEALING](https://github.com/JuanenRac/HYDRA-UMC-NODE-HEALING)** — real gRPC-based fleet health watchdog with retry/backoff and identity-mismatch detection.
- **[HYDRA-UMC-PATH-PLANNER-3D](https://github.com/JuanenRac/HYDRA-UMC-PATH-PLANNER-3D)** — real RRT-based 3D path planner with real obstacle/workspace collision validation.
- **[HYDRA-UMC-SWARM-SYNC](https://github.com/JuanenRac/HYDRA-UMC-SWARM-SYNC)** — real CRDT LWW-Element-Map state sync, property-tested for multi-cell convergence.

*Digital Twin & Simulation*
- **[HYDRA-UMC-TWIN](https://github.com/JuanenRac/HYDRA-UMC-TWIN)** — integration hub for the digital-twin engine, with a real version-compatibility sync contract.
- **[HYDRA-UMC-HIL-BRIDGE](https://github.com/JuanenRac/HYDRA-UMC-HIL-BRIDGE)** — hardware-in-the-loop router with a software collision interlock between simulation and real hardware (tested without real hardware).
- **[HYDRA-UMC-PHYSICS-REPLICA](https://github.com/JuanenRac/HYDRA-UMC-PHYSICS-REPLICA)** — real forward kinematics and joint-limit validation over a real URDF subset.
- **[HYDRA-UMC-SYNTHETIC-DATA-GEN](https://github.com/JuanenRac/HYDRA-UMC-SYNTHETIC-DATA-GEN)** — real procedural 2D scene generator with YOLO/COCO annotation export.

*Data & Analytics*
- **[HYDRA-UMC-DATALAKE](https://github.com/JuanenRac/HYDRA-UMC-DATALAKE)** — real sqlite3-backed time-series store with a real ingest/query HTTP API.
- **[HYDRA-UMC-ANOMALY-DETECTOR](https://github.com/JuanenRac/HYDRA-UMC-ANOMALY-DETECTOR)** — real FFT + statistical baseline anomaly detector with drift monitoring.
- **[HYDRA-UMC-PRODUCTION-REPORTS](https://github.com/JuanenRac/HYDRA-UMC-PRODUCTION-REPORTS)** — real OEE/availability calculation over DATALAKE history, with reproducible CSV export.
- **[HYDRA-UMC-TELEMETRY-COLLECTOR](https://github.com/JuanenRac/HYDRA-UMC-TELEMETRY-COLLECTOR)** — real CAN/WebSocket ingestion pipeline into DATALAKE, with sequence deduplication.

*Industrial Gateway*
- **[HYDRA-UMC-GATEWAY-INDUSTRIAL](https://github.com/JuanenRac/HYDRA-UMC-GATEWAY-INDUSTRIAL)** — integration hub relaying to industrial protocols, with a real command allowlist/backpressure layer.
- **[HYDRA-UMC-OPCUA-SERVER](https://github.com/JuanenRac/HYDRA-UMC-OPCUA-SERVER)** — real OPC-UA address space, verified with a real binary-protocol client session.
- **[HYDRA-UMC-MQTT-BROKER](https://github.com/JuanenRac/HYDRA-UMC-MQTT-BROKER)** — real MQTT broker with optional per-client authentication and topic ACLs.
- **[HYDRA-UMC-MTCONNECT-ADAPTER](https://github.com/JuanenRac/HYDRA-UMC-MTCONNECT-ADAPTER)** — real MTConnect `/probe` and `/current` XML endpoints with degraded-mode output.

*Complementary Tools & Ecosystem Operations*
- **[HYDRA-UMC-DASHBOARD-AI](https://github.com/JuanenRac/HYDRA-UMC-DASHBOARD-AI)** — Smart Summaries and Anomaly Highlighting panels over DATALAKE/ANOMALY-DETECTOR, with an honest statistical fallback.
- **[HYDRA-UMC-TOOL-CLI](https://github.com/JuanenRac/HYDRA-UMC-TOOL-CLI)** — fleet CLI with a real, stable exit-code contract, a genuine live client of HYDRA-UMC-SERVER's own API.
- **[HYDRA-UMC-WATCH](https://github.com/JuanenRac/HYDRA-UMC-WATCH)** — WearOS companion app with haptic alert patterns and a paired-phone voice relay (not yet run on a physical watch).
- **[URTC-SMART-RACK](https://github.com/JuanenRac/URTC-SMART-RACK)** — firmware for a board-mounting rack with real tool-ID decoding and Smart Idle pre-heating logic.
- **[URTC-VISION-TOOL](https://github.com/JuanenRac/URTC-VISION-TOOL)** — firmware plus a real Python vision companion for a thermal/RGB inspection tool head.
- **[HYDRA-UMC-UPDATER](https://github.com/JuanenRac/HYDRA-UMC-UPDATER)** — administrative desktop tool that discovers, clones and updates every repo in this ecosystem.
- **[HYDRA-UMC-OS-REBUILDER](https://github.com/JuanenRac/HYDRA-UMC-OS-REBUILDER)** — Windows/Linux desktop tool that builds a ready-to-flash CM5 image pre-loaded with the ecosystem's most current versions, with Raspberry-Pi-Imager-style first-boot Wi-Fi/user/SSH configuration.
- **[HYDRA-UMC-OPS-AGENT](https://github.com/JuanenRac/HYDRA-UMC-OPS-AGENT)** — maintenance-incident coordinator: a low-privilege edge role collects a sanitized inventory/health snapshot, a control-plane role renders it read-only and asks an AI provider to suggest a diagnosis - never applies a patch or deploys anything.
- **[HYDRA-UMC-DEV-SERVER](https://github.com/JuanenRac/HYDRA-UMC-DEV-SERVER)** — reproducible development host (Raspberry Pi 5 / CM5) that stores the ecosystem's source and runs bounded build/test tasks under a durable queue; a dedicated dev role, explicitly not an operational CM5.

## 📚 Documentation

Where to read more:

* [Security baseline of the ecosystem](https://github.com/JuanenRac/HYDRA-UMC-DOCS/blob/main/docs/SECURITY_BASELINE.md)
* [Threat model of the ecosystem](https://github.com/JuanenRac/HYDRA-UMC-DOCS/blob/main/docs/THREAT_MODEL.md)
* [Changelog of this repository](CHANGELOG.md)
* [License of this repository](LICENSE.md)

## 🤝 Contributing & Community

* Before a pull request run `HYDRA_UMC_CI=1 py -3 tools/ci_validate.py` (or `HYDRA_UMC_CI=1 python3 tools/ci_validate.py`): it must print `CI_VALIDATION=PASS`. Do not run `build.sh` or `build.bat` for this check; building is not a check.
* The eight READMEs are written from one source in HYDRA-UMC-DOCS; do not edit them by hand. Change the source and write them again with `tools/make_readmes.py`.
* Do not state in a README what has not run: say "simulated" or "not tried on hardware" where that is the truth.
* See [CONTRIBUTING.md](CONTRIBUTING.md), the [code of conduct](CODE_OF_CONDUCT.md), [SECURITY.md](SECURITY.md) and [SUPPORT.md](SUPPORT.md).

## 👤 AUTHOR

**JuanenRac (Electro Hobby 3D)** · electrohobby3d@gmail.com

## 📜 LICENSE

GPL-3.0-or-later - [LICENSE](LICENSE).
