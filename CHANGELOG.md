# Changelog

## [Unreleased]

## [0.3.2] - Optional stop latch and stricter checks

### Fixed

- A separation distance over the 10 m the zones can grow is `not_evaluated`, not `evaluated_safe`.
- A copy of the sources alone, as installed on a device, reports its version from the project manifest.
- Repeated rows and a repeated paragraph in the house alarm document, and a step of the bench tests, are corrected.
- **A late or crossed check no longer replaces a stop:** a `READY` of an earlier `/check` that ends after a newer stop is not applied, and the word of the cell state file is computed and written as one step.
- **Stopping and expiring reach the bridges:** SIGTERM closes the service in order (`SAFE_STOP`, heartbeat first), and the expiry of a stateful verdict is written to the cell state file and published.
- **Fault events:** the first verdict of a run is published (a `READY` clears what an earlier run left), a lost `cleared` is sent again, there is a last will, and at most 20 messages wait while the broker is down (zone occupancy goes with quality of service 0).
- **Droid bridge:** a lost broker reads as `unknown`, and a bridge that comes back without a new state no longer holds for ever. A silence of the house alarm restarts the wait.
- **Inputs:** a size of a detection under another name (`radius`, `radius_m`, `diameter`), a misspelled option of the zones file and a repeated key are refused; zone ids that the occupancy could not publish stop the start (at most 256 zones).
- A signature with letters outside ASCII, a key file with a byte order mark or in UTF-16, an HTTP answer that is not HTTP, a bad `SAFETY_ZONES_STATE_MAX_AGE_S` and a robot name with a final line break are handled.
- The `serve` example of the README files starts, and the texts that still said there was no CAN transport, self filter or firmware stop are corrected.
- `check` grows the zones for the speed limit of `motionLimit`, as the service does.
- The container image has the CAN, MQTT and Ed25519 extras, and its health check no longer fails when a server identity key protects `/stats`.

### Added

- Optional latch of the stop: `serve --stop-latch` keeps `SAFE_STOP` after a danger until `POST /rearm`. Off by default.
- Optional `zoneOccupancy.publishUnknown` says `known: false` when the occupancy is not known. Off by default.
- `GET /stats` says `estopTransport` (`can` or `none`).
- More tests of `serve` as a whole, SIGTERM, simultaneous checks, a broker that is down and the age of the cell state word.
- `/check` answers `estopTransport` (`can` or `none`), `GET /state` lists the holds in force, and `serve` warns when `total_stop_time_s` is below the blind time of the chain (3.3 s).
- The documents say what is stopped and what is only refused, that a warning zone stops too and that the service is ready again by itself.

## [0.3.1] - Self filter, safe CAN heartbeat and service fixes

### Fixed

- **The self filter no longer hides a detection without a size:** a person next to the arm reported as a bare point could be dropped as the robot itself. A detection needs a `radiusM` above zero to be taken for a link, and `self_filter_margin_m` may be 0.1 m at most (behaviour change: a zones file with a larger margin is refused).
- **The safe CAN heartbeat now starts with the factory setting:** `serve` read the observer token after it had decided whether to send the heartbeat, so with `--stateful` and `--observer-token` set nothing was sent unless the protection `heartbeat_needs_observer` was switched off.
- **The installed service may open a CAN bus:** the unit did not allow the `AF_CAN` address family, so `--can-estop-config` with `socketcan` ended the start. Not tried on a real bus.

- READMEs: the safety note says which real machines motion commands have moved (a 3D printer and a pick and place machine, not a CNC or a laser).

### Added

- A screenshot of the command line in the README, in the eight languages, from a real run with made-up sample data.
- More tests of the observer feed, its settings and the fault events, with no network and no broker: every refusal of an address, a feed answer, a scenario, a token and a period, and the broker settings and the publisher without a client or without paho.

### Changed

- The README files in the eight languages state the current number of automated tests, 1636.
- The lock of the shared tools records the current text of `tools/status_lights.py` and `tools/universal_readme_check.py`.
- The name and e-mail of the author are now in the file headers.

## [0.3.0] - The observer asks its feed where the data comes from and no scheduled workflows

- **The shared project tool and validator are refreshed:** `doctor` counts a CHANGELOG note written right under the version heading, and the ecosystem release check reports a clear problem when `repositories` is not a list.
- **The README is regenerated from its source:** the iOS app is listed as SwiftUI in the related repositories, in the eight languages.

- **The shared tool lock no longer names the removed workflow:** `tools/shared_tools.lock.json` drops `dashboard-dispatch.yml`, which is not part of the repository any more.

- **No workflow runs on a timer any more:** the scheduled triggers (and the notice sent to the central dashboard, where there was one) are removed, so GitHub Actions only works on the software of this repository when it changes or when a person starts it.

- **The observer asks the feed where its data comes from, and does not release a cell with a simulation (behaviour change):** the feed must declare `"evidence": "camera"` or `"simulator"` (the `CellPositions` contract of the SDK); without it the cell stays `INHIBITED`. A `simulator` feed, such as the simulated people positions of HYDRA-UMC-VISION-NODE, is believed only with `observe --accept-simulated-feed`, for benches; the installed unit never passes it. Tested in simulation only; positions from a camera replace no physical stop and this is not a certified safety function.

## [0.2.9] - The observer program, a heartbeat that believes only the observer and hardening

- **The observer is now a program of this service (`observe`):** with the stateful mode on out of the box, nothing sent the heartbeats it waits for, so an installed cell could never be released. `observe` reads a feed of what a tracker sees (a file or an address of this machine), takes the observer token from the environment file and sends the heartbeats and checks; `hydra-umc-safety-observer.service` runs it. Without a feed, or with one that is old, broken or says it failed, the cell stays `INHIBITED` and `GET /state` says why. `--simulate` replays a scenario for benches only. No real tracker or camera has been used. See `docs/OBSERVER.md`.
- **The safe heartbeat believes only the observer (behaviour change):** with a service that is not stateful, whoever could call `POST /check` could send an empty list of detections and keep the heartbeat alive with the camera dead. It is now sent only with `--stateful` and `--observer-token`; `"heartbeat_needs_observer": false` in the CAN configuration restores the old behaviour. `GET /state` says `observationSource`.
- **A verdict dated in the future no longer keeps the heartbeat:** up to a whole second ahead was accepted; the limit is `state_future_tolerance_ms`, 500 by default.

### Security

- **A web page can no longer use this service through the browser of its own machine:** with no token configured, a page opened on the same computer could point its domain at 127.0.0.1 (DNS rebinding) and read from and post to the API. While the service listens on loopback with no token, a request whose `Host` or `Origin` header does not name this machine now gets `421`; `HYDRA_UMC_SAFETY_ZONES_ALLOWED_HOSTS` lists other names to accept (comma separated). A service with a token is not affected.

- **The safe heartbeat on `0x004` is sent by default with the `hydra` protocol too (`legacy_heartbeat` is now `true`):** with CAN configured, the service showed no sign of life on the bus, so a service that crashed, froze or lost its observer changed nothing. It is sent only while the last verdict is `READY` and fresh. `"legacy_heartbeat": false` switches it off and the start says so with a warning. The brain acts on it only in a firmware built to watch it; not tried on a real bus.
- **The safe heartbeat of the older frames goes out on identifier `0x004` by default (`heartbeat_id`):** that is where the safety-zones filter of the HYDRA-UMC brain listens, and `0x002` now carries the announcement of the silence of the master. A configuration file that sets `heartbeat_id` keeps its value, so one that says 2 has to be changed to 4. CAN stays off as shipped; not tried on a real bus.

- **Every number of the zones file, of a check and of the settings is checked without an overflow for an integer of any size:** the same check for a finite number, made in fifteen modules, raised an overflow error for an integer too large for a float (and `observation.maxAgeSeconds` converted it unchecked). A test tries a huge integer in every number of the zones, the detections, the robot body, the observation and the stateful and vision settings.

- **An integer too large for a float in a check is refused as an invalid request:** `toolVelocityMps`, `motionLimitMmS` and the other numbers of a request or of the zones file raised an overflow error when the check for a finite number was made, so the caller got an internal error (a refusal that said nothing about its cause) instead of a clear message. They are now refused as an invalid safety configuration, still without an all-clear.

- **A `stateful` block that is not an object, or whose `enabled` is not true or false, is refused at the start:** `"stateful": "yes"` and `"enabled": "yes"` used to leave the stateful mode (the heartbeat of the observer and the age of the verdict) off without a word. The start now stops with exit code 2 and says which setting is wrong. Tests cover every refusal of `serve` (zones file, signatures, age of the state, address without a token, observer token, holds, CAN file, every settings block, a taken port, signing keys).

## [0.2.8]

- **The limit of the tool speed of a motion request grows the zones, off by default (`motionLimit.enabled`):** `motion_limit.py` reads the optional `motionLimitMmS` of `POST /check` (the limit of the speed of the tool center point that the server applied, above 0 and at most 250 mm/s) and grows the zones by the larger of that limit and `toolVelocityMps`. A limit that is not known is never safe: with the option on and no limit the ceiling of 250 mm/s is used, never zero, and a value that is zero, negative, text, a boolean or above the ceiling refuses the whole check. With the option off the verdict is the one of every earlier version and a request that sends the field is refused. The speed is an order, not a measurement; nothing here has run on a robot.
- **A reader of what a vision node sees in front of its camera, off by default (`visionPresence`):** `vision_presence.py` reads `GET /detections` of a vision node (the `VisibleDetections` contract of the SDK: label, confidence and age, no positions) and gives one reading, `seen` (a watched label, by default a person, in view with enough confidence and not too old), `clear` or `unknown`. A node that cannot be reached, a route that is off at the node (404), a redirect, a slow or oversized answer and an answer that does not match the contract are `unknown`, never `clear`. The block is off unless it says `enabled: true`, and nothing in the verdict calls it yet: what a person in view or an unknown reading should do to the verdict is left to the owner.

- **The arm is not detected as an intruder, off by default (`geometry.robot_body.self_filter`, `self_filter_margin_m`):** with a robot body in the request, a detection whose whole sphere lies inside the capsule of one link is the robot seen by its own camera and is left out of the intrusion check; anything that sticks out of a link, or is only near it, is kept, and the body itself is still compared with the zones. Eight new tests in `tests/test_robot_body.py`; nothing was tried with a real camera or robot.

- **The README says that a real stop requester exists:** the default still records and sends nothing; an optional CAN configuration, off by default and never run on a real bus, sends the stop frame.

- **`GET /state` no longer serves an old verdict:** a verdict that no check renewed for `--state-max-age-seconds` (default 5, `0` keeps the old behaviour; the stateful mode uses its `state_ttl_s`) is answered as INHIBITED, and a check that is refused or fails leaves INHIBITED behind instead of the earlier READY.
- **The safe stop of the house alarm and of a droid can be requested on the bus, off by default:** `armorAlarm.requestStop` and `droidEstop.requestStop` (both need `safeStop`) send the E-STOP request with a reason of its own, also while nobody calls `/check`. Not tried on a real bus.
- **Token and password files saved with a byte order mark are read:** a file written by an editor of Windows as "UTF-8 with BOM" kept the mark in front of the secret, so the credential was refused or could not be sent in a header. The mark is dropped now; a file in another encoding (UTF-16) is refused with a clear message. The same holds for the identity key file of the server (shared module of the SDK).

## [0.2.7] - Observer tokens, holds ended by who made them and an occupancy that never claims what it did not look at

- **Observers can have a token of their own, and a hold is ended by who made it:** with `--observer-token` (off by default) `POST /check` and `/heartbeat` accept only that token or an administrator of the server, so a holder of the shared token cannot send what the service judges; observers then need the new token. A hold of an account can now be released only by that account or an administrator (the token of the service counts as one), and holding it again does not take it over. Tested over HTTP on loopback.
- **The preparation of the configuration folder, which runs as root, no longer follows a link:** copying the zones file of an earlier layout skips a link in place of the old file or of its signature, treats a link at the destination as "already there", and creates the new file with a mode that cannot open a name that already exists. The droid emergency stop module now says what it does: a bridge whose session is not open is not a cut, so it does not hold the cell. `tests/test_config_access.py` covers it.

- **The zone occupancy is not published as "every zone free" by a verdict that did not look:** a verdict reached before the breaches were worked out (an expired calibration, an observer that is off, silent or failing, a robot body that was refused, a stop that came from the alarm or from a droid) carries an empty list of breaches, and the publisher took that for an empty cell and told the vehicles that every zone was free with a fresh time. It now publishes only when the verdict is `READY` or names at least one breach; otherwise nothing is published and a reader treats the occupancy as unknown. `tests/test_zone_occupancy.py` covers it.

- **The README states the URTC bootloader check correctly and points to its own honesty check:** the shared safety notice no longer says that the URTC bootloaders behind the relay take a shared-key HMAC-SHA256 (the main board verifies an Ed25519 record and an expansion board installs only an image the main board confirmed), and the status lines no longer send the reader to a check "above" that is further down. README and its seven translations regenerated.
- **The state of the cell reaches the bridges through a file that this service writes (`cellState`, off by default):** the bridges of the laser, the CNC and the 3D printer read the first word of a state file and take a missing, unknown or old one as `SAFE_STOP`, but nothing wrote it. With `cellState.enabled` in the zones file the service writes `READY`, `INHIBITED`, `FAULT` or `SAFE_STOP` (the path, the refresh, the age a verdict may have and the age the bridges accept are in the file): `READY` only while the last verdict is `READY` and recent and no hold is in force, `INHIBITED` before the first verdict, when verdicts stop coming or when the zones do not come from a file, `SAFE_STOP` at a clean stop, and the file stops being refreshed (so it goes stale) when the service dies. The file is replaced atomically through a temporary file created with `O_EXCL | O_NOFOLLOW`, a folder anybody can write to is refused, and a failed write removes the file instead of leaving an older `READY`. `docs/CELL_STATE.md` describes it; `tests/test_cell_state_file.py` (20 tests) reads the file the way the bridges do, including a person walking into a zone of the running service. Not tried with a real bridge.


## [0.2.6]

- **`prepare-config` makes the directory of the service enterable by its account whichever way systemd created it:** if systemd creates `/etc/hydra-umc-safety-zones` owned by root with no group, the service account could not enter it and `check-access` would refuse. `prepare-config` (run as root) now sets that directory, and only that one, to mode 0750 owned by root with the group of the service, before the migration; a directory that is already right is left untouched, a missing one is created, and any account but root only creates a missing directory. The shared `/etc/hydra-umc` is refused. Four tests cover a missing directory, one made root:root, one already right and a run without the right to change owners.

- **The zones file lives in a directory of the service, so the service account can always reach it:** the unit asks systemd for `ConfigurationDirectory=hydra-umc-safety-zones` (`/etc/hydra-umc-safety-zones`, mode `0750`) and starts `serve` with `--zones-file /etc/hydra-umc-safety-zones/zones.json`; the shared `/etc/hydra-umc` directory, which the account of this service cannot enter, is no longer used and its permissions are not changed. The `Dockerfile` already used this directory. A file of the earlier place is copied once, as root, by the new `prepare-config` command (group of the service, mode `0640`, signature included; it never overwrites and never deletes), and a missing or unreadable file still makes `serve` refuse to start with code `2`.
- **`check-access` tells an installer, before it stops the running service, whether the account can read the zones file; a refusal to start now names the reason:** `check-access --zones-file FILE` exits `0` or `2`, and the unit runs it as its second `ExecStartPre`. A `serve` that cannot open its zones file names the directory it cannot enter, the file it cannot read, or that the file does not exist. `tests/test_config_access.py` covers the layout of the unit, the copy, the repeat and the refusals.
- **The examples of the key and credential files in the documentation sit in the directory of the service.**

- Build version synchronized with `hydra-umc.project.json` and the repository-native version source.

## [0.2.5]

- **The SDK pin and the shared tools are up to date:** the SDK dependency names the newest release tag, and the shared tools are the canonical copies again.
- **The reading of the droid emergency stop can be switched on and off while the service runs (`droidEstop.stateFile`, `GET` and `POST /settings/droid-estop`):** with a state file configured, an administrator (and nobody else) switches the reading with `{enabled, confirm: true}`; the change is all or nothing (the broker link starts or stops, what was heard is forgotten when it is switched off, the choice is written to the file, and if either step fails the earlier state is put back and the answer is a 502), it is audited with who made it, and at start-up the file wins over the zones file. Without a state file nothing changes and the route answers 404. Tested through the service with the token of the service, with the identity of the server in the three roles, with a link that fails and with a file that cannot be written; nothing was tried with a real broker or droid.

- **The emergency stop of a droid is an input of the safety state of a cell (`src/hydra_umc_safety_zones/droid_estop.py`, `docs/DROID_ESTOP.md`, `droidEstop.enabled` in the zones file, off by default):** the service reads `hydra/bridges/droids/state` and `availability` of the droid bridge over the same MQTT link as the alarm, and a cut session, a lost link, a corrupt message, an `offline` bridge or (with `maxAgeS`) a silent one INHIBITS a verdict that would be READY, shows it in `droidEstop` and on `GET /droid-estop`, and lifts only when the bridge says the session is clear for `hysteresisS` seconds. It never stops a machine that runs: the safe heartbeat goes on when the only cause is the droid (`droidInhibitOnly`), a DANGER stays a DANGER, and SAFE_STOP of the cell happens only when `safeStop` is switched on. The broker must be on this machine or declared internal. Tested with built messages, a simulated clock and a fake client; the switch in Studio and the Suite, and the bridge publishing its state on every cut, are not done, and nothing was tried with a real droid.

- **`body-from-fk` checks the `JointPoses` object against its contract when it reads it:** besides the version and the frame, the object must be closed (only `schema_version`, `frame`, `poses`, `checked` and `note`), the frame must be `base`, there must be 1 to 256 poses, every pose must be closed with a joint name of at most 128 characters, a position and a quaternion of finite numbers whose length is 1 within 1e-5, and `checked` and `note` must be of the right type. A bare array printed by `fk --json` keeps the lenient reading it had. 24 new tests in `tests/test_fk_input_contract.py`, with a seeded walk over random unit quaternions.
- **`body-from-fk` reads the `JointPoses` object of the physics replica as well as the bare array:** the output of `hydra-umc-physics-replica fk --envelope` (`schema_version`, `frame`, `poses`) is accepted and gives the same body as the array. A `schema_version` other than `1.0`, a missing or empty `frame`, or an object without a list of poses is refused, so positions in another frame are never taken for the frame of the body. 8 new tests.
- **The shared tools and the CI jobs have time limits:** the project tool, the validators and the build test pass a timeout to every child process (`HYDRA_UMC_GIT_TIMEOUT_S`, 120 s by default, and `HYDRA_UMC_COMMAND_TIMEOUT_S`, 3600 s by default; a value that is not a positive number means the default), and the baseline and notify jobs of the workflows carry `timeout-minutes`, so a stuck step ends with a message instead of holding a runner.
- **A simulation bench for the safety decision:** `tests/test_simulation_bench.py` runs the real decision and the real stateful monitor against a simulated cell with people walking through it on seeded paths and an observer that drops out, is late, fails or returns, in simulated time; the bench keeps its own picture of where the person is and requires the state it demands, and never READY when the observer, the calibration or the heartbeat cannot be trusted. The workflow "Simulation bench" runs it on every change and `docs/SIMULATION.md` describes it. The manifest now declares the evidence level `simulator`.
- **The coverage of the tests is measured on every change:** the workflow "Coverage floor" runs the whole suite under line and branch coverage and fails when it falls under 92 %.
- **The metrics text is tested at its edges:** `tests/test_service_metrics_edges.py` checks the labels, the escaping and the health of the service when a check fails.

- **The container and the systemd unit start with the zones file that `serve` now requires:** the `Dockerfile` sets `SAFETY_ZONES_FILE=/etc/hydra-umc-safety-zones/zones.json` (a deployment mounts its zones file there and gives `SAFETY_ZONES_TOKEN`; without them the container refuses to start and says why) and carries the example zones file as `/etc/hydra-umc-safety-zones/zones.example.json`; the unit runs `serve --zones-file /etc/hydra-umc/safety-zones.zones.json` and reads an optional `/etc/hydra-umc/safety-zones.env` for the token. Nothing is switched to a less strict default.
- **`serve` starts only with the zones fixed on this machine, and an address reachable from the network needs a credential:** until now a `serve` without `--zones-file` let whoever reached the port bring the zones and the calibration, and so obtain a signed `READY` over empty zones. It now stops with exit status 2 unless `--zones-file` is given; `--allow-request-zones` (or `SAFETY_ZONES_ALLOW_REQUEST_ZONES=1`) is the setting for tests and is announced as a warning. An address other than loopback also needs `--token` or `--identity-key-file`. With `--zones-key-file` (off by default) the service also demands a signature of the zones file, `<zones file>.sig` or `--zones-signature-file`, made by the new `sign-zones` command (HMAC-SHA256 over the exact bytes of the file, never overwrites): a missing, changed or wrongly signed file stops the start and no key is printed. A container started with `--addr 0.0.0.0` and no zones file or token now refuses to start and says why. `zones_signature.py`, `tests/test_serve_authority.py` (16 tests); the tests of other options of `serve` pass `--allow-request-zones`.
- **README: the platform statement:** a note says that where the README speaks of the CM5 it means the pilot bench that runs today, and that the target platform of HYDRA-UMC, an NVIDIA Jetson Orin NX 16 GB, is a design that has not been built or tested.
- **The stop request now speaks the emergency-stop frame of HYDRA-UMC on identifier 0x001:** a danger verdict sends a TRIP (reason safety zone, source CM5, an epoch that goes up with each new stop and its own sequence number on every frame, complement bytes) instead of the older frame with a check byte. ALIVE and RELEASE belong to the kinematic brain, so the service sends no heartbeat on 0x001. The older frames on identifiers 1 and 2 and their safe heartbeat stay as a secondary path with `"protocol": "legacy"` in the CAN file, and `"legacy_heartbeat": true` keeps that heartbeat beside the new frame. New settings `protocol`, `episode_gap_ms` and `legacy_heartbeat`; with `hydra` the stop identifier must be 1. Described in `docs/CAN_ESTOP.md` and `docs/BENCH_TESTS.md`. 25 tests (1141 -> 1166). Not tried on a real bus.

All notable changes to this project are documented here.

- Build version synchronized with `hydra-umc.project.json` and the repository-native version source.

## [0.2.4] - 34 more tests for the CAN link: `tests/test_can_estop_edges.py` checks the frame codec (the check byte against the standard vector, a seeded walk of frames, every length, the version, the kind and any changed byte), the opening of a bus with the library missin

- **34 more tests for the CAN link:** `tests/test_can_estop_edges.py` checks the frame codec (the check byte against the standard vector, a seeded walk of frames, every length, the version, the kind and any changed byte), the opening of a bus with the library missing or failing, the stop frames (first zone named, count capped, one sequence per stop, a bus that fails every time is an error and one lost frame of several is not), the heartbeat (a check that raises is not safe, a failed send is counted, one thread) and `state_is_safe` for every shape of verdict (the age is inclusive in both directions, the house alarm alone keeps the heartbeat). Line coverage of `can_estop.py` goes from 91 % to 100 % and of the whole package from 95 % to 96 %.
- **26 more tests for the start-up of the service and the reading of the ARMOR alarm:** `tests/test_serve_inprocess.py` (15) runs `serve` in the test process with the serving loop replaced by an immediate Ctrl-C, so every line of the start-up is tied to the thing it describes (a request that decides the zones, the hash of the zones file, the token never printed, the decision log, the stateful mode, holds recorded only, tool arms, signed verdicts, a taken port) and the helpers that read the optional blocks of the zones file are checked on their own; `tests/test_armor_alarm_transport_edges.py` (11) covers the MQTT side of the alarm reading (the library missing, the client the library makes, a user without a password, TLS, the asynchronous connect, every shape of a connection result, a stop with nothing to stop). Line coverage of `main.py` goes from 70 % to 88 %, of `armor_alarm_mqtt.py` from 84 % to 100 %, and of the whole package from 93 % to 95 %.
- **75 tests for the gaps the coverage showed:** `tests/test_server_identity_edges.py` (60) covers every reason a token of the SERVER is refused (malformed, wrong algorithm, wrong or changed signature, no or non-finite expiry, expired, not valid yet, issued in the future, no user, unknown role), the key files, the choice of key by flag or environment, the decision of `accepts` for each method and role, the signed probe token and the probe command against a real local service; `tests/test_serve_fatal_paths.py` (15) covers each way `serve` refuses to start (state key, Ed25519 key, identity key, the optional blocks of the zones file, the CAN configuration, a zones file that is not JSON, a port that is taken) with exit code 2, a message that names the option and no secret in it.
- **The service keeps the arm state of the URTC tools (off by default, `--tool-arms`):** `POST /tool-arms` records whether one tool of one robot is armed and `GET /tool-arms` lists the reports with their age; a report older than the limit is marked stale and is not counted as armed, and nothing is ever requested from the reports. The contract is in `docs/TOOL_ARMS.md`.
- **The service asks the camera streamers to keep their frames at a safe stop (off by default, `recordTrigger` in the zones file):** when a verdict becomes `SAFE_STOP` it sends `POST <camera>/record/trigger` with a printable-ASCII reason to every configured camera, once per stop, from a thread of its own so that a silent camera costs the verdict nothing; the bearer token comes from a file and a target outside this machine needs `internal: true`. `record_trigger.py`, `docs/RECORD_TRIGGER.md`, `tests/test_record_trigger.py` (a stand-in streamer and the running service; not tried with a real streamer and camera).
- **The service publishes the occupied zones (off by default, `zoneOccupancy` in the zones file):** the zones named by the breaches of each verdict go to `hydra/safety/zones/occupied` as `{"occupied": [...], "observed_at": ms}`, the format the zone interlock of the AMR bridge reads. The message is not retained, goes out at once when the set changes and is repeated every `refreshS` seconds; a verdict whose breaches cannot be read publishes nothing, never "free". It only observes and never changes a verdict. `zone_occupancy.py`, `docs/ZONE_OCCUPANCY.md`, `tests/test_zone_occupancy.py` (fake MQTT client and the running service; not tried with a real broker and a vehicle).

## [0.2.3] - The service publishes fault-event/1 when its safety state changes (off by default, faultEvents in the zones file): a verdict that is no longer READY raises the fault safetystate (INHIBITED is a warning, FAULT an error,... (and 3 more changes)

- **The service publishes `fault-event/1` when its safety state changes (off by default, `faultEvents` in the zones file):** a verdict that is no longer READY raises the fault `safety_state` (`INHIBITED` is a warning, `FAULT` an error, `SAFE_STOP` critical, with the reason as text) and the next READY clears it, on `hydra/faults/safety-zones` of the broker where HYDRA-UMC-SERVER reads `hydra/faults/#`. Only a change is published, at most once per `minIntervalS`; the message is retained and sent with quality of service 1; the broker, topic, source, code, robot and credentials (files) are configuration values. It only observes: a broker that is down or a publish that fails never changes or delays a verdict. 12 tests. See `docs/FAULT_EVENTS.md`.

- **The test of the stateful flag gives a fresh proof of life:** the heartbeat of `test_serve_stateful_flag_turns_the_heartbeat_route_on_and_the_default_leaves_it_off` was stamped before two services started, so a slow start made it older than the allowed two seconds; it is now stamped when it is sent.

- **`POST /hold` and `GET /holds` let a service that has the identity of the server hold one robot (off by default):** `--hold` starts the routes (without it they answer `404`), they never answer without a credential, and a hold is only recorded and listed. Only with `--hold-actuate` (which needs the CAN stop requester) does a hold also hand a stop request to the requester. Described in `docs/HOLD.md`. 8 tests.

- **The build test of the repository compiles only on CI or when allowed:** for the stacks that compile (`rust`, `go`, `android`, `flutter`, `firmware-c`), `tools/build_test.py` prints `BUILD_TEST=SKIPPED` with exit status 2 on a plain PC, never a pass; `ALLOW_LOCAL_BUILD=1` allows it and a CI runner always may. The `python` and `node` stacks are not locked.

## [0.2.2] - The identity of HYDRA-UMC-SERVER, off by default (serve --identity-key-file FILE, or HYDRAUMCSAFETYZONESIDENTITYKEYFILE): the service verifies the signed token (HS256 JWT with exp, username and role) that the server issues at... (and 3 more changes)

- **The identity of HYDRA-UMC-SERVER, off by default (`serve --identity-key-file FILE`, or `HYDRA_UMC_SAFETY_ZONES_IDENTITY_KEY_FILE`):** the service verifies the signed token (HS256 JWT with `exp`, `username` and `role`) that the server issues at login and accepts it next to its own token. A viewer may read but not change, and a request with no credential is refused even on loopback, `GET /health` and `GET /stats` included: nothing is open. An address that is not loopback no longer needs a token of the service. The key is the signing key of the server, read from a file that only the group of the service may read, at least 32 characters; without the switch nothing changes. `server_identity.py` is the canonical copy of the SDK, and `python -m hydra_umc_safety_zones.server_identity probe --port PORT` is the probe of a container, which signs a short-lived token of its own with the same key file.

- **`separation_required` stays off by default, with a test:** a zones file that does not set it keeps its verdict (a zone without K, T and C is reported as not evaluated and does not inhibit); `"separation_required": true` is the stricter choice for a cell whose risk assessment gives the figures.

- **The manifest declares the uniform `GET /health` route:** `service.health_path` is `/health` now. The route stays closed (404) until the service switch opens it, and the health checks of the server and of the family ask `/stats` after a 404 on `/health`.

- **`GET /state` lists the zones that are breached:** next to the verdict it carries `breaches` (at most 20 entries, each with `zone_id`, `level` and `object_id`, no positions), `breachCount` and `estopRequestCount`, so a panel can show which zone an object is in and whether a stop was asked. The signed `sdkSafetyState` is not changed. 1 new test.

## [0.2.1] - The separation distance of a zone is evaluated from the approach speed, the stopping time and the intrusion margin that the operator sets, a zone without them is reported as not evaluated, and the health route is available behind a switch that is closed by default

- **Property-based tests of the safety decision and of the signature of the safety state:** `tests/test_property_safety.py` (seeded generated cases, no new dependency; the Ed25519 cases are skipped where `cryptography` is not installed) checks that a verdict whose state, source, counter, signature, key id or algorithm was changed, or that lost a field, is never read as signed (`INHIBITED`), that the age limit is exact in both directions, that an older counter is a replay and the counter of a signer only goes up, that `READY` needs a valid calibration, a healthy, active and fresh observer, no breach and, when the zones file requires it, an evaluated separation distance (a zone without K, T and C releases nothing), and that the translation to the SDK state is conservative. The text under the signature, which other repositories rebuild, is now pinned by a hand-written known answer. A local mutation run killed 106 of 115 mutants of `signing.py` and 63 of 65 of `safety_state.py`, and the tests it pointed to were added; the method and the figures are in `docs/TESTING_STRATEGY.md`. The mutation run is not part of the CI.
- **A uniform `GET /health`, closed by default:** `serve --health-open` (or `HYDRA_UMC_SAFETY_ZONES_HEALTH_OPEN=1`) makes the service answer `GET /health` with `{"status": "ok", "service": ..., "version": ...}`, the same body in every service of the family, so a watchdog reads the health of any of them the same way. Without the switch the route answers `404` like a route that does not exist. A caller that is not on loopback must present the bearer token of the service (a service started without a token never answers one). The body carries no path, configuration or secret; the health path the manifest declares does not change.

- **The separation distance has no default figures and says when it was not evaluated:** the approach speed K, the total stopping time T and the intrusion margin C of `S = K*T + C` (indicative, not a certification) can be given per zone (`separation` in the zone) or for the whole machine, and have no built-in value. A zone without all three is `not_evaluated` with the empty figures named; the answers of `POST /check` and `GET /state` carry an optional `separation` field (`evaluated_safe`, `evaluated_unsafe` or `not_evaluated`, per zone and overall) and the signed state is unchanged. `"separation_required": true` makes a verdict that would be READY INHIBITED while any zone is not evaluated (off by default, so existing zones files keep their verdicts). Each zone grows by its own S. An empty figure in the file is no longer an error, a wrong one is. New `docs/SEPARATION.md` and `docs/zones.separation.example.json` (every figure empty); 18 new tests.
- **Bench test script:** `docs/BENCH_TESTS.md` lists the checks of the CAN emergency-stop request and the safe heartbeat that need a real bus and firmware, all marked not executed.

## [0.2.0] - An ARMOR alarm inhibits the starts of a cell, the alarm state must be signed by ARMOR and the safe heartbeat of the CAN bus is not cut by an alarm of the house alone

- **The state of the alarm of A.R.M.O.R. has to be signed, and a message that is not never changes the answer:** the new `armorAlarm.requireSignature` (true by default whenever the reading is on) refuses, counts (`unsigned`, `invalid`, `replay`, `skew`, `key`, `malformed`, shown in `armorAlarm.signature`) and audits a state with no signature, a wrong one, a `seq` that does not go up for that panel or one far from this machine's clock (`armorAlarm.signatureMaxSkewS`, 300 s, 0 to not check); it does not refresh the liveness of the panel and it can never lift an inhibition, so a panel heard only through refused messages is `unknown` and inhibits. The key of the installation is read from a file outside the repository (`armorAlarm.signatureKeyFile`, needed while the signature is required) and is never printed or logged; a missing or unusable key refuses everything. A broker that is not on this machine no longer needs `broker.internal` while the signature is required. With `requireSignature` false the old behaviour stays. The canonical bytes and the signatures are checked against the vectors shared with A.R.M.O.R.
- **The alarm of A.R.M.O.R. inhibits new starts and is shown, and never stops a machine that runs (optional, off by default):** `"armorAlarm": {"enabled": true}` in the zones file reads `armor/alarm/+/state` from an MQTT broker (`pip install "hydra-umc-safety-zones[mqtt]"`, credentials from files, a broker that is not on this machine refused unless declared internal) and turns each message into an SDK `SafetyState` with a table that is a setting. A sounding alarm, a panel that is silent for `maxAgeS` (no news is "unknown", shown, not "no alarm"), and a corrupt, replayed or contradictory message turn a READY verdict into INHIBITED; the inhibition is lifted only when the panel says "no alarm" and `hysteresisS` goes by. The answer of `POST /check` carries `armorAlarm`, `GET /armor-alarm` shows it with the audit lines, and the safe heartbeat on CAN keeps going while the only cause of the INHIBITED is the house alarm. `SAFE_STOP` needs the `safeStop` switch (off by default) and a table that asks for it; otherwise it is read as INHIBITED. The messages of the panel carry no signature, so the broker must be the internal one. 61 tests with built messages, a simulated clock and a fake broker; not tried with a real alarm. See `docs/ARMOR_ALARM.md`.
- **`GET /metrics` in the text format of Prometheus:** the version, the uptime, the responses by class of status (2xx to 5xx) and the health, the aggregate of the checks of the service; only numbers about the service, never a path, an address, a token or a body. Behind the bearer token when the service has one. The code is the canonical `service_metrics.py` of HYDRA-UMC-SDK, copied byte for byte. 4 tests against a real server.

## [0.1.9] - Signed verdicts with HMAC or Ed25519 as options and the E-STOP request with a safe heartbeat over CAN, both off by default

- **Ed25519 as an option for the signed verdicts (HMAC stays the default):** `serve --state-signing-alg ed25519 --state-key-file KEY.pem` signs with an Ed25519 private key that is kept outside the repository and never printed; the signature is `{"alg": "Ed25519", "key_id", "counter", "sig"}` over the same message. `state-keygen --private-out FILE --public-out FILE` creates the pair (it never overwrites a file; the private key is owner-only). A consumer holds only the public key; `signing.verify` and `effective_state` take `expected_alg`, `public_key` and `allow_repeat` (a consumer that polls the last verdict reads the same one again, and only an older counter is a replay), so a verdict signed with the other algorithm, with none, altered, old or replayed is `INHIBITED`. Needs the `cryptography` package (`pip install cryptography`).
- **Signed verdicts (optional):** `serve --state-key-file FILE` (a shared key of at least 32 characters; `--state-key-id` names it) adds `sdkSafetyStateSignature` to every verdict of `POST /check` and to `GET /state`: an HMAC-SHA256 over the whole `sdkSafetyState`, a counter that only goes up (never below the clock in milliseconds) and the key id. `signing.verify` and `signing.effective_state` are what a consumer calls: anything unsigned, forged, older than its limit or replayed is read as `INHIBITED`. Off by default, because a consumer has to verify before the service starts to sign.
- **The E-STOP request and a safe heartbeat over CAN (optional):** `serve --can-estop-config FILE` (python-can, `pip install python-can`) sends the stop request of a danger verdict as a CAN frame (`CanEStopRequester`) and a heartbeat only while the last verdict is READY and fresh (`HeartbeatSender`), so a service that froze, lost its observer or turned INHIBITED stops the machine by going silent. A send that fails is reported as `estopTransportError` and never hides the verdict. The identifiers, the period and the rest are in the configuration file. Tried with a simulated bus only; the frame has to be agreed with the firmware. See `docs/CAN_ESTOP.md`.
## [0.1.8] - The robot body as capsules placed by forward kinematics and a body-from-fk command

- **Robot body as capsules (optional):** a zones file that declares `"geometry": {"robot_body": true}` (or an object with `enabled`, `required`, `resolution_m`, `margin_m`, `max_segments`, `max_pieces_per_segment`) lets `POST /check` take a `robotBody` (and `check --body FILE`): the two ends of each segment of the robot, as forward kinematics placed them, with a radius that the installation declares for each (there is no default), optionally with the frame that maps the poses to the frame of the zones. The service builds the capsules, compares them with the zones with the same velocity and separation margins as a detected object, and reports a segment in a breach as `robot:<id>`. It always over-estimates: each segment is cut into spheres that contain it, and the harness with a fixed seed checks that a zone around any point of the capsule is always a breach. Off by default: a request that carries a body is then refused with `400` and `INHIBITED` (CLI: exit 3), never ignored; a malformed body refuses the whole request; `required` makes a request without a body `INHIBITED`. Requests without a body, and every verdict before, are unchanged (pinned by new characterization tests).
- **`body-from-fk` command:** turns the JSON of `hydra-umc-physics-replica fk --json` and a file that names the segments and declares their radii into the robot body; it reads two files and runs nothing. See `docs/ROBOT_BODY.md` for the model, the assumptions, the chain with PHYSICS-REPLICA and the limits. Not tried with a real robot and not a certified safety function.

## [0.1.7] - Oriented boxes, cylinders and capsules, a stateful mode with heartbeats and a verdict that now uses the separation model

- **Oriented boxes, cylinders and capsules (optional):** a zones file that declares `"geometry": {"shapes": true}` may use zones of shape `obb`, `cylinder` or `capsule` next to the boxes. The shapes are off by default: without the switch a zone that names one makes the whole file invalid, and box files behave exactly as before. Every shape over-estimates and never under-estimates (distances reduced by one nanometre, margins grow shapes outward, `"mode": "bounding"` replaces each shape by the box that contains it); the velocity and separation margins and the `obstacles` export work with them. A mesh harness checks the rule on 75 seeded random shapes. See `docs/GEOMETRY.md` for the model, the assumptions and what it does not cover. Not tried with a real robot.
- **Stateful mode (optional):** `serve --stateful` (or `SAFETY_ZONES_STATEFUL=1`, or `"stateful": {"enabled": true}` in the zones file) adds `POST /heartbeat`, where the observer proves it is alive: the service stamps each heartbeat with its own clock, a heartbeat counts only for `heartbeat_ttl_s`, and a `POST /check` then reads its observation from it (a request that brings its own is refused), so the observer can no longer vouch for its own freshness. `GET /events` pushes the state as Server-Sent Events on every change and publishes INHIBITED by itself when a verdict or the heartbeat expires. The tuning values are in the `stateful` object of the zones file. Off by default: the two routes do not exist and `POST /check` is unchanged. In memory only, nothing is published to MQTT, not tried with a real observer. See `docs/STATEFUL.md`.
- **Fix: the verdict now uses the separation model.** `evaluate_safety` grew the zones by the tool-velocity margin only, while the list of breaches also used the ISO 13855 separation model, so with a model configured an object inside the model's margin but outside the linear one read as READY. The verdict and the breaches now agree. Files without a `separation` object are not affected.
- A zone that names an unknown `shape` is now refused (a stray `shape` key on a box used to be ignored).

## [0.1.6] - An obstacles command, a state route, an optional decision log and the universal README

- **`obstacles` command:** exports the zones as sphere obstacles in the scenario format of a path planner. Each box is cut into cubes (`--cell`, default 0.5 m) covered by their circumscribed spheres, so the spheres always contain the whole zone; `--level` picks danger, warning or all, `--tool-velocity` and the separation model grow the zones as `check` does, and more than 5000 spheres is refused. 11 new tests.

- **`GET /state`:** returns the latest verdict of `POST /check` as the SDK SafetyState with the time it was reached (`404` before the first one; same bearer token as `POST /check`). Kept in memory only. It lets a consumer such as the visual servoing service ask for the state instead of trusting a caller. 3 new tests.

- **Optional decision log:** `serve --decision-log FILE` (or `SAFETY_ZONES_DECISION_LOG`; `-` for standard error) writes one JSON line per `POST /check` verdict with the time, the state, the reason, the hash of the configuration and the number of breaches and stop requests. Off unless given; a log that cannot be written never changes the verdict.
- **README in the universal layout:** the README and its seven translations follow the layout that the four families share (22 sections in a fixed order), with an architecture picture and a repository-structure picture drawn from `docs/architecture.json` and `docs/structure.json`; the CI validator checks both pictures and the file tree.

- **The layout of the README is checked in the CI:** the validator runs `tools/universal_readme_check.py` and lists, as a warning, what differs from the universal layout of the README.

## [0.1.5] - Optional ISO 13855 / ISO 13857 separation model and the licence declared in the package metadata is GPL-3.0-or-later,

- **Optional ISO 13855 / ISO 13857 separation model.** A zones file may declare `separation` with the approach speed K, the total stopping time T and the intrusion distance C (and optionally the tool deceleration). The zones then grow by `K*T + C` plus the distance the tool still travels while the machine stops, capped at 10 m; every figure is the installation's own and nothing is assumed. The linear velocity margin stays as the conservative floor, so the model only ever grows a zone; with a model the zones grow even when no velocity is sent. Off unless declared.
- The manifest declares the health route of the service (`/stats`), so the service registry, the ecosystem status of the server and the watchdog know where to probe it.
- Building no longer changes the version; raising it is the explicit `bump` command (`python tools/hydra_project_tool.py bump`). The build scripts only report the version they built, and CI fails if a build script runs a bump.
- The build and run scripts use the Python of the `.venv` directly instead of an activate script, and create the venv with the `py` launcher when there is one; CI fails if a script activates a venv.
- The banner follows the animated style of the ecosystem banners, with the name, the kind and the technologies of the project.
- **The licence declared in the package metadata is GPL-3.0-or-later,** like the headers of the code and the rest of the ecosystem (it said GPL-3.0-only).
- Added `tools/hydra_project_tool.py`: the same `validate`, `test`, `version`, `status` and `bump` commands in every repository. The checks run with `HYDRA_UMC_CI=1` and fail if the version changes; only `bump` changes it.
- 42 new tests (228 in total, branch coverage of the package from 89 % to 94 %) for the paths that must never read as all clear: a body over the limit, a `Content-Length` that is not a size, a crash inside the evaluation (the answer is `inhibited` with a fault, never `ready`), a flood of idle connections (the 33rd is turned away with 503 and the slots come back), every malformed shape of the zones, detections, calibration, tool-velocity and observation inputs, and the `serve` command started for real with a zones file (fixed zones, configuration hash in every verdict, bearer token, a request that brings its own zones is refused).

## [0.1.4]

- Maturity is functional: nothing here has been verified on real hardware yet.
- The READMEs say, in the eight languages, what is planned and what has only been tested against fakes, emulators or fixtures, and carry a short safety and security status note.

## [0.1.3] - Bad input can no longer read as a clear cell

- **An observation that never expires is refused.** `maxAgeSeconds` of `NaN` or `Infinity` passed the check (`NaN <= 0` is false) and then `age > NaN` was never true, so a request with an observation from 25 years ago and no objects was answered `READY`. `maxAgeSeconds` must be finite and positive, and `NaN`, `Infinity` and `-Infinity` are refused anywhere in every JSON input, the API body and the files alike.
- **A time without a time zone is refused.** It used to raise while being compared with the clock: over HTTP the connection closed with no state, and the CLI died with a traceback and exit status 1, which means `WARNING`. Any other failure inside the check now answers `500` with state `inhibited` and SDK state `FAULT`.
- **The CLI fails closed.** A zones, detections or observation file that is missing, is not JSON, lacks a field or has a bad value is `INHIBITED` with exit status 3, never a traceback with status 1. The exit-code table no longer lists "an exception" under `WARNING`.
- **Authoring mistakes are errors.** A coordinate that is a boolean or a string, a zone or object id that is empty, not a string or used twice, a `level` that is not lower case and an empty `zones` list were accepted. Zero-thickness zones are still accepted: they can be a deliberate plane.
- **The server can hold its own rules.** `serve --zones-file PATH` fixes the zones and the calibration on the server (a request that sends its own is refused and every answer carries `configSha256`), `--max-observation-age-seconds` and `--max-calibration-age-days` cap what a request may claim, and `--token` makes `POST /check` demand a bearer token. Without them the caller still decides the zones, and the startup line says so.
- **A silent client cannot hold the service.** A connection that announces a body and sends nothing is dropped after 10 s, oversized bodies are drained in blocks of 64 KiB instead of one 16 MiB read, and at most 32 connections are served at once.
- **Clock tolerance.** An observation up to 0.25 s ahead of this machine's clock, and a calibration dated one day ahead (a local date written east of UTC), no longer inhibit the cell.
- **An object inside several danger zones** produces one stop request that names all of them (`zone_ids`). **An observer that reports an error** is published as SDK state `FAULT`, distinct from a stale or missing one (`INHIBITED`). `check --tool-velocity` matches the API's `toolVelocityMps`. The Docker image has a health check.
- Documentation: the README example says its dates are only examples, the ISO 13849-1 badge says aspirational and the latency badge (nothing measures it) is gone, the README says the firmware has no E-STOP frame yet, the velocity-envelope bullet is in every language, `docs/CLI_REFERENCE.md` and `CONTRIBUTING.md` describe what exists. 186 tests, including a seeded test that no bad observation produces `READY`.

## [0.1.2] - A NaN can no longer switch a zone off, and objects have an extent

- `Point3D` refuses non-finite coordinates: a NaN zone corner made `contains()` always false (a zone that never trips), and a NaN object position was never inside any zone.
- `velocity_margin_m()` and `AABB.expanded()` refuse a NaN or infinite speed or margin: `min(nan * gain, max)` is NaN and built a box of NaN around every zone when a Python caller passed the speed straight to `evaluate_safety` or `scale_zones_for_velocity`.
- A `DetectedObject` now has an optional `radius_m` (JSON `radiusM`, default 0, finite and not negative): the object is a sphere and breaches every zone it touches (`AABB.intersects_sphere`, inclusive like `contains()`), so a person whose centre is outside a zone but whose arm reaches into it is a breach. A radius of 0 is exactly the old behaviour.
- 24 new tests (155 in total), including the real HTTP edge; the 7 READMEs say so, plus a Portuguese README.

## [0.1.1] - Calibration author recorded

- **Who ran the calibration is now recorded.** A zone set's `calibration`
  accepts an optional `calibrated_by` name (non-empty when given; existing
  files without it keep loading). When a calibration is too old and the cell
  is inhibited, the reason now names who ran it next to the version and
  source. The README examples show the field.

## [0.1.0] - real, bounded velocity-proportional safety envelopes

First real implementation of a dynamic safety envelope: `POST /check`
accepts an optional `toolVelocityMps` field (the real head/tool speed in
meters/second). When supplied and non-zero, every zone's own static volume
grows by a margin linear in that speed (`AABB.expanded()`), capped at a
fixed maximum (`zones.py`'s `VELOCITY_MARGIN_MAX_M`) so a single bad or
extreme reading can never grow a zone without bound. The static volume is
the unconditional floor - `expanded()` itself refuses a negative margin,
and an omitted or zero `toolVelocityMps` leaves every zone byte-for-byte
identical to the pre-existing static behavior. `evaluate_safety()` gained
a matching optional `tool_velocity_mps` parameter (default `None`,
preserving every existing call site unchanged), and `api.py`'s own breach
list now recomputes against the same scaled zones the state decision
itself used, so the reported breaches always match the reported state.
New real unit/HTTP tests cover both the unchanged-static path and the
velocity-scaled path.

## [0.0.9] - Explicit observer health now gated before any breach logic runs

Real gap found while reviewing the software-improvements backlog:
`evaluate_safety()` trusted `objects` unconditionally as long as
calibration was fresh - an empty `objects` tuple was indistinguishable
from a real, active observer confirming the cell clear. A detector
process crashed, a camera unplugged, or a fresh boot with no observation
received yet all silently read as `READY`, exactly like a genuinely
confirmed-clear zone.

New `observation.py` module (mirrors `calibration.py`'s own established
shape): `ObservationStatus` (`active`, `observed_at`, `max_age_seconds`,
`error`), `parse_observation_status()`, `observation_age_seconds()`,
`is_observation_stale()` - never-observed, stale, or future-timestamped
(clock skew) all fail safe as stale, same convention
`is_calibration_expired()` already uses.

`evaluate_safety()` gained an `observation: ObservationStatus | None`
parameter, checked right after calibration and before any breach logic:
no observation status at all, an observer reporting `active: false`, an
observer reporting an internal `error`, or a stale observation all now
resolve to `INHIBITED` with a specific, real reason naming the actual
cause (age in seconds, the reported error text, etc.) instead of falling
through to the breach check. A real, active, fresh observer confirming
zero objects still resolves to `READY` - this closes the unsafe gap
without turning a genuinely confirmed-clear zone into a permanent false
alarm.

Wired through `--observation PATH` (optional; omitting it always
resolves to `INHIBITED`, never a silent `READY`) on the CLI's `check`
subcommand, and an optional `"observation"` key on `serve`'s `POST
/check` body. Also fixed a real pre-existing bug found while wiring this
in: `main.py`'s `_run_check()` only ever caught `ConfigError`, so a
malformed calibration block crashed the CLI with an uncaught traceback
instead of the graceful `INHIBITED` result `api.py`'s own broader
`except` clause already gave the HTTP surface - now both catch
`ConfigError`/`CalibrationError`/`ObservationError` alike.

## [0.0.8] - F05: real HYDRA-UMC-SDK SafetyState now emitted alongside this module's own internal one

Real gap found on code review: HYDRA-UMC-SDK's own formal contract
(`contracts/json-schema/v1/safety-state.schema.json`) requires `state`
to be exactly one of `READY`/`INHIBITED`/`FAULT`/`SAFE_STOP`, but this
repo's own internal `SafetyState` enum uses a completely different,
lowercase vocabulary (`ready`/`warning`/`danger`/`inhibited`) with a
different member set. Nothing in this repo ever emitted the
SDK-conformant shape - a consumer that wired the real feed
`HYDRA-UMC-VISUAL-SERVOING-API`'s own `authorization.py` already
anticipated in its own docstring would have compared lowercase
`"ready"` against that module's uppercase `"READY"` and never
authorized a single correction, even in a genuinely safe cell.

New `to_sdk_safety_state(evaluation)` in `safety_state.py` maps this
module's own real evaluation to the SDK's real shape (`schema_version`/
`state`/`source`/`timestamp_utc`) - `READY`/`INHIBITED` map directly,
`DANGER` maps to `SAFE_STOP` (this module's own live E-STOP-request
condition), and `WARNING` maps conservatively to `INHIBITED` (a
vision-driven correction is a more sensitive consumer than this
module's own physical-cell model, which doesn't e-stop for a warning
breach). `POST /check`'s response now carries this as a new
`sdkSafetyState` field alongside the existing `state` field, which stays
unchanged for every existing consumer. See
`HYDRA-UMC-VISUAL-SERVOING-API`'s own CHANGELOG for the other real half
of this integration, and its own `tests/test_safety_zones_integration.py`
for a real end-to-end test proving the full chain (this repo's own real
HTTP server, feeding VISUAL-SERVOING-API's own real authorization
check) - not just each side trusting the other's own unit tests.

## [0.0.7] - reject bool/fraction max_age_days before it reaches a real calibration

- `parse_calibration`'s old `int(data["max_age_days"])`
  accepted values that were never really a strict positive integer -
  `bool` is a subclass of `int` in Python (`int(True) == 1`), and
  `int()` on a `float` silently truncates (`int(1.5) == 1`) instead of
  raising. A `max_age_days: true` or `max_age_days: 1.5` calibration
  file was silently accepted as `max_age_days=1`. Fixed with an explicit
  `isinstance` check rejecting both cases before `ZoneCalibration`'s own
  `> 0` check ever sees them; zero and negative values were already
  rejected there. 6 new regression tests (`True`/`False`/`1.5`/`0`/`-5`,
  plus a real valid calibration still parsing and expiring correctly).
  `pytest tests/ -q`: 64/64 passing.
- **`api.py`'s `_read_json_body()` now caps request bodies** (`MAX_BODY_BYTES`,
  1 MiB) - found on code review: this
  endpoint used to read `Content-Length` bytes with no upper bound before
  parsing, so a malformed or oversized header let a caller force unbounded
  memory buffering. An over-limit request is drained (up to `DRAIN_CAP_BYTES`)
  before the clean 400 is sent, avoiding a real `ConnectionAbortedError` race
  where the client's own send() is still in flight when the handler closes
  the connection - same root cause and same fix already shipped for this
  exact gap in HYDRA-UMC-ANOMALY-DETECTOR. New end-to-end regression test
  against a live server, not just the helper function in isolation.
- **`config.py` / `main.py`** - zone and detection coordinates now require
  finite numeric `x`, `y` and `z` values. A malformed `NaN`/infinite point
  causes the command to report `INHIBITED` (exit 3), rather than evaluating
  an untrustworthy boundary and risking a false ready state.
- Added configuration and CLI regression tests for this fail-safe path.
- **`.github/workflows/ci.yml`** - the real `tests/` pytest suite is now
  actually installed and run in CI. The baseline workflow's Python
  handling previously only compile-checked (`py_compile`) every `.py`
  file and validated the manifest/docs - it never ran `pytest`, so a
  regression in `tests/` could be merged without CI ever failing.
  CI-only fix, no runtime code changed, no version bump.

## [0.0.6]

- **New real `Dockerfile`**, closing the real gap HYDRA-UMC-VISION-NODE's
  own `docker-compose.yml` named ("still skeleton-stage... no Dockerfile
  of their own"). Same `--addr`/`--port` CLI the real CM5 systemd unit
  (`systemd/hydra-umc-safety-zones.service`) already runs, bound to
  `0.0.0.0` instead of `127.0.0.1` (the container's own network
  namespace is the real isolation boundary here, not the loopback
  bind), non-root. Not build-tested (no Docker runtime on this dev
  machine) - every path/flag matches the one already verified live on
  the real CM5.

## [0.0.5] - Real v0: JSON/HTTP server mode, plus CM5 deployment

- **`config.py`** - `load_zones`/`load_zone_set`/`load_detections` split
  into a real file-reading wrapper plus a new `parse_zones`/
  `parse_zone_set`/`parse_detections` that accepts already-loaded JSON
  directly - the file-path form only ever made sense for the CLI,
  running on the same machine as the file. Behavior-preserving: the 3
  existing functions keep their exact signature and semantics.
- **`api.py`** (new) - `POST /check` reaches the exact same
  `evaluate_safety()`/`check_breaches()`/`request_estop_for()` functions
  the CLI's own `check` subcommand already runs, with `zones`/
  `detections` in the JSON body via the new `parse_*` functions above.
  Never asserts an E-STOP itself, only ever requests one
  (`NullEStopRequester`, same as the CLI) - a real transport still has to
  be wired to actually assert it. Real gap this closes: this project's
  own zone-breach/E-STOP-request logic was only ever reachable as a
  one-shot CLI.
- **`main.py`** - new `serve` subcommand (`--addr`/`--port`, default
  `127.0.0.1:8108`).
- **`systemd/hydra-umc-safety-zones.service`** (new) - loopback-only unit
  for `HYDRA-UMC-OS/provisioning/install_safety_zones.sh` (new, that
  repo), same stdlib "copy src/ + PYTHONPATH" shape as
  `install_datalake.sh`.
- 9 new tests (`tests/test_api.py`, real end-to-end HTTP, reusing this
  repo's own `tests/test_cli.py` fixture shapes) - 57 total.

## [0.0.4] - established: real calibration-freshness enforcement, fail-safe by default
- `calibration.py` - real `ZoneCalibration` (version, source, `calibrated_at`, `max_age_days`) and `parse_calibration()`, raising `CalibrationError` on any missing/malformed field. `calibration_age_days()`/`is_calibration_expired()` treat a calibration older than its own `max_age_days`, or dated in the future (clock skew/bad data), as invalid - `max_age_days` itself is inclusive (a calibration exactly that many days old is still trusted, one day older is not).
- `zones.py` - new `ZoneSet` (zones + an optional `ZoneCalibration`); `calibration=None` represents a zones file that never declared one at all, treated identically to an expired one downstream.
- `config.py` - new `load_zone_set()`, parsing the same file `load_zones()` does plus an optional top-level `"calibration"` object. A missing `"calibration"` key loads successfully with `calibration=None` - deliberately not a load error, since the point of `ZoneSet` is to let the caller fail safe on missing calibration, not fail to load at all.
- `safety_state.py` - new `SafetyState` (READY/WARNING/DANGER/INHIBITED) and `evaluate_safety()`: the single real fail-safe decision this project's E-STOP orchestration depends on. Calibration is checked FIRST, before any breach logic runs - a missing or expired calibration always resolves to INHIBITED with a human-readable reason, even when the (untrusted) geometry would otherwise report a real-looking Danger breach.
- `main.py`'s `check` subcommand now loads a `ZoneSet` and reports the real `SafetyState`; new exit code 3 for INHIBITED, distinct from 0 (Ready)/1 (Warning)/2 (Danger).
- 23 new real tests: calibration parsing (valid, every missing/empty required field, bad date, bad `max_age_days`), the exact boundary of `max_age_days` (valid at exactly N days, expired at N+1), a future-dated calibration, `evaluate_safety()` for all four states including "expired calibration wins over a real danger breach", `load_zone_set()` with and without a `"calibration"` key, and 2 new CLI end-to-end cases proving a missing/expired calibration inhibits regardless of object position - 44/44 passing.
- Real verification beyond the test suite: ran `check` against a real zones file with no calibration key and an object nowhere near any zone - confirmed `SAFETY STATE: INHIBITED`, exit 3, not the `READY` a position-only check would have reported. Ran it again with a valid same-day calibration and an object inside the danger zone - confirmed `SAFETY STATE: DANGER`, real E-STOP request printed, exit 2, matching pre-existing behavior unchanged.
- Manifest maturity promoted `functional` -> `established` after the project's vital-improvement gate: versioned geometry, boundary validation, and fail-safe inhibition whenever calibration is missing, malformed, future-dated, or expired.

## [0.0.3] - Real v0 zone-breach checking and E-STOP requesting
- `geometry.py` - real `Point3D`/`AABB` primitives, inclusive-boundary containment check, hardware-independent by design.
- `zones.py` - real `ZoneLevel` (WARNING/DANGER) and `Zone` definitions.
- `breach.py` - `check_breaches()`: real breach detection between detected objects and zones; `worst_level_per_object()` collapses multi-zone breaches to the single worst outcome per object.
- `estop.py` - the code-level enforcement of the detect-vs-enforce boundary: `EStopRequest`/`EStopRequester` (a `Protocol`) plus `NullEStopRequester`, a real, honest requester that records requests without transmitting anything - there is no real CAN transport in this repository yet, and this module exists specifically to keep that boundary sharp rather than blur it. `request_estop_for()` requests a stop for every object whose worst breach is DANGER; WARNING-only breaches never reach the request path.
- `config.py` - real JSON loading for zones and detected-object positions.
- `main.py` - new `check --zones PATH --detections PATH` subcommand: exit 0 (no breach), 1 (Warning-only), 2 (Danger, E-STOP requested). Bare invocation is unchanged.
- 21 new real tests (`tests/`) - AABB containment (including boundary and corner-order normalization), breach detection across single/multiple zones and objects, E-STOP requesting for every level combination, JSON config round-trips, and a real end-to-end CLI round-trip for all three exit-code paths.
- Real verification beyond the test suite: ran `check` against real JSON fixtures for the no-breach, Warning-only and Danger cases, confirming the printed report and exit code for each.

- `build.sh` called `bump_manifest_version.py` (no `--sync`) as its very first line, before also calling `bump_version.py` later - the same double-bump pattern found in HYDRA-UMC-SYNTHETIC-DATA-GEN's build.sh. Rewritten to bump the native version first, then sync the manifest, matching the rest of the ecosystem's build scripts.

## [0.0.2]

Polish pass: copyright headers normalized across `main.py`, `__init__.py`,
`bump_version.py` and `build.sh`/`build.bat`/`run.sh`/`run.bat`; "why"
comments added, including the detect-vs-enforce boundary between this
service and the firmware's own E-STOP hardware; this `CHANGELOG.md`
added; README (5 languages) expanded with an Advanced Technical
Information section, a detailed Build & Run walkthrough with
troubleshooting, a dateless "Current Status & Next Steps" section
replacing the previous dated roadmap, and a full Related Projects
section. No behavior change - the bump is this verification build.

## [0.0.1]

Real build verification. `build.sh`/`build.bat` run end-to-end for real:
version bump, `.venv` creation, editable install, `python -m compileall`
clean across `src/`. `run.sh`/`run.bat` executed the entry point for real,
printing name + version + role. No business-logic change - the bump is the
recorded event.

## [0.0.0]

Initial skeleton: `pyproject.toml` (package metadata, no runtime
dependencies yet), `src/hydra_umc_safety_zones/` (`__init__.py` +
`main.py` entry point reading its version from installed package
metadata), `bump_version.py` (version bump),
`build.sh`/`build.bat` (venv + editable install + compile-check) and
`run.sh`/`run.bat`.
