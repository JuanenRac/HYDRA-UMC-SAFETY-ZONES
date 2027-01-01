# E-STOP request over CAN

`serve --can-estop-config can_estop.json` sends the stop request of a danger verdict on a CAN bus. This service still only REQUESTS a stop: the board that receives the frame decides what to do with
it and is the one that cuts power. Not tried on a real bus; it is tested with a simulated bus (python-can `virtual`, or a stand-in).

## The frame of the stack (default, `"protocol": "hydra"`)

The emergency stop of the whole stack is the frame that HYDRA-UMC defines on identifier **0x001** (standard 11-bit identifier, 8 data bytes). This service sends it as a node that asks for a stop:

| Byte | Field | Value sent |
|---|---|---|
| 0 | `kind` | `0x01` TRIP |
| 1 | `detail` | `0x04` safety zone |
| 2 | `source` | `0x10` the CM5 bridge |
| 3 | `epoch` | counts stops, modulo 256; goes up by one when a request comes more than `episode_gap_ms` after the previous one |
| 4-5 | `sequence` | little-endian, +1 on every frame this service sends, modulo 65536 |
| 6 | `kind` complement | `0x01 XOR 0xFF` |
| 7 | `detail` complement | `0x04 XOR 0xFF` |

* Only a TRIP is sent. ALIVE and RELEASE belong to the kinematic brain alone (a frame that claims them from another source is taken as a TRIP by every node), so **no heartbeat goes out on 0x001**: the
  liveness of the stack is the brain's. The frame carries no zone name; the answer of `POST /check` and the decision log still name the zones.
* A node latches on any TRIP whatever the epoch or the sequence, so a difference between this epoch and the one of the brain never delays a stop.
* Every one of the `repeat` frames of a request takes its own sequence number (the nodes ignore a sender that repeats one).
* A stop request that cannot be sent (the bus is off, python-can is missing) is never reported as sent: the answer carries `estopTransportError`, `estopRequests` stays empty and the state is still `SAFE_STOP`.
* The service refuses to start if the configuration is wrong or the bus cannot be opened. With this protocol `estop_id` must be 1 and `extended_id` false.

## The older frames (secondary path, `"protocol": "legacy"`)

The frames of earlier versions stay available: identifiers `estop_id` and `heartbeat_id` (1 and 4 by default; `0x004` is the identifier the safety-zones filter of the HYDRA-UMC brain listens on, `0x002` is its silence announcement), a check byte (CRC-8, polynomial `0x07`) and a safe heartbeat. With `"protocol": "hydra"` the
heartbeat of this path is also sent on `heartbeat_id`, so that a brain that watches it notices a service that stopped; `"legacy_heartbeat": false` switches it off.

## The configuration file

```json
{
  "enabled": true,
  "interface": "socketcan",
  "channel": "can0",
  "bitrate": 500000,
  "extended_id": false,
  "estop_id": 1,
  "heartbeat_id": 4,
  "heartbeat_period_ms": 100,
  "state_max_age_ms": 1000,
  "repeat": 3,
  "protocol": "hydra",
  "episode_gap_ms": 1000,
  "legacy_heartbeat": true
}
```

Every field is optional (the values above are the defaults, except `enabled`, which is `false`); an unknown field or a wrong value stops the start. `estop_id` must be lower than
`heartbeat_id` (the lowest identifier wins arbitration, so the stop comes first), `protocol` is `hydra` (the default) or `legacy`, `episode_gap_ms` (50 to 60000) is the silence after which a request starts a new stop, `legacy_heartbeat` sends the safe heartbeat with the `hydra` protocol too (`true` by default), `repeat` is how many times a stop frame is sent in a row (a bus may drop one) and `state_max_age_ms`
is the oldest verdict that still counts as healthy. `interface: "virtual"` is python-can's simulator. python-can is an optional dependency (`pip install python-can`).
On a CM5 it is the package `python3-can`, which the installer of HYDRA-UMC-OS asks for, and the unit allows the `AF_CAN` address family that SocketCAN needs.

## The bytes of the older frames

Both have 8 data bytes.

| Byte | Stop request | Safe heartbeat |
|---|---|---|
| 0 | `0x01` | `0x02` |
| 1 | version, `1` | version, `1` |
| 2-3 | sequence, little-endian, wraps at 65535 | sequence |
| 4-5 | 16-bit FNV-1a of the first danger zone that was breached | `0` |
| 6 | number of danger zones breached (at most 255) | `0` |
| 7 | CRC-8 (polynomial `0x07`) of bytes 0 to 6 | CRC-8 |

## What makes the older path fail safe

* The heartbeat goes out every `heartbeat_period_ms` ONLY while the last verdict of `POST /check` is `READY` and not older than `state_max_age_ms`. A service that crashed, froze,
  lost its observer or turned `INHIBITED` or `SAFE_STOP` stops sending it, and the board that stops seeing it must stop the machine: the stop needs no frame to be sent.
* A stop request that cannot be sent (the bus is off, python-can is missing) is never reported as sent: the answer carries `estopTransportError`, `estopRequests` stays empty and the
  state is still `SAFE_STOP`.
* The service refuses to start if the configuration is wrong or the bus cannot be opened.

The board must (1) stop on a valid stop frame, (2) stop when no valid heartbeat arrives within a few periods, and (3) ignore a frame whose check byte or version is wrong. The firmware of HYDRA-UMC has its side of the
stop; none of it has been tried with this service on a real bus.

## What is stopped and what is only refused

| Route | With a person in a danger zone |
|---|---|
| Safe heartbeat (CAN, or the SPI bridge of HYDRA-UMC) | the heartbeat ends and the brain of HYDRA-UMC stops and latches |
| Stop frame (`--can-estop-config`) | sent on the bus |
| Without `--can-estop-config` | the request is only recorded; `/check` answers `"estopTransport": "none"` |
| CNC, laser and printer bridges (cell state file) | a job is not started or resumed; a running job is not stopped by this file |

A warning zone gives `INHIBITED`: the safe heartbeat ends as well, so the brain stops. No speed reduction exists: draw warning zones with that in mind.

After the zone is empty the verdict is `READY` again with no delay and no acknowledgement. The latched stop that a person has to release is the one of the HYDRA-UMC brain; the AMR bridge and the permissions read from the cell file open again by themselves.

## Who the heartbeat believes

The safe heartbeat is sent only for verdicts that rest on the observer's own reports: the service runs `--stateful` and has an `--observer-token`
(`GET /state` then says `"observationSource": "observer"`). Otherwise the caller of `POST /check` brings its own detections and its own proof that the
view is fresh, and an empty list would keep the machine running with the camera dead. A service set up any other way sends no heartbeat and says so
when it starts; `"heartbeat_needs_observer": false` in the CAN configuration restores the earlier behaviour.

A verdict dated more than `state_future_tolerance_ms` (500 by default) ahead of the clock does not count either.
