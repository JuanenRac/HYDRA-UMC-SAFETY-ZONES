<!-- =============================================================================
HYDRA-UMC-SAFETY-ZONES - Safety zones and E-STOP requests for the Vision AI Node
Copyright (C) JuanenRac (Electro Hobby 3D) <electrohobby3d@gmail.com>
GPL-3.0-or-later - see LICENSE
============================================================================= -->

<p align="center">
  <img src="images/HYDRA_UMC_BANNER.svg" alt="HYDRA-UMC-SAFETY-ZONES banner" width="100%">
</p>

# 🛑 HYDRA-UMC-SAFETY-ZONES

<p align="center"><a href="README.md">🇺🇸 English</a> | <a href="README_spa.md">🇪🇸 Español</a> | <a href="README_fra.md">🇫🇷 Français</a> | <a href="README_ita.md">🇮🇹 Italiano</a> | 🇩🇪 <b>Deutsch</b> | <a href="README_zho.md">🇨🇳 简体中文</a> | <a href="README_jpn.md">🇯🇵 日本語</a> | <a href="README_por.md">🇵🇹 Português</a></p>

### 🚨 Logik für Zonenverletzung und E-STOP-Anforderung (v0: noch kein Detektor, noch kein physischer E-STOP)

<p align="center">
  <img src="https://img.shields.io/badge/License-GPL%203.0--or--later-blue.svg" alt="GPL 3.0 or later">
  <img src="https://img.shields.io/badge/Safety-ISO%2013849--1%20aspirational-red.svg" alt="Safety">
  <img src="https://img.shields.io/badge/Stage-Functional%20v0-yellow.svg" alt="Stage">
  <img src="https://img.shields.io/badge/Tests-1636%20passing-2ea44f.svg" alt="Tests">
  <img src="https://img.shields.io/badge/Version-0.3.0-0f6cbd.svg" alt="Version">
  <img src="https://img.shields.io/badge/Maturity-functional-0F6CBD.svg" alt="Maturity">
</p>

---

> **Stand von Sicherheit (Safety) und Security:** Dieses Ökosystem ist kein zertifiziertes Sicherheitssystem. Es gibt noch keinen Hardware-E-STOP-Pfad, keine von der Firmware durchgesetzten Grenzen oder Verriegelungen; Bewegungsbefehle haben echte Maschinen nur an einem 3D-Drucker und einem Bestückungsautomaten bewegt (nicht an einer CNC oder einem Laser), und kein Stopp hier ist eine Sicherheitsfunktion; Firmware-Images werden mit CRC-32 und einer Ed25519-Signatur geprüft, und ein Release-Build verweigert die veröffentlichten Entwicklungsschlüssel (die URTC-Bootloader hinter dem Relais verwenden keinen gemeinsamen Schlüssel mehr: die Hauptplatine prüft einen Ed25519-Eintrag gegen eine Tabelle öffentlicher Schlüssel, und eine Erweiterungsplatine installiert ein Abbild nur, wenn die Hauptplatine ihr genau dieses Abbild bestätigt hat); TLS und gegenseitiges TLS sind optional und standardmäßig aus; noch keine eigene Platine wurde bestückt oder getestet. Lesen Sie die [Sicherheitsbasis](https://github.com/JuanenRac/HYDRA-UMC-DOCS/blob/main/docs/SECURITY_BASELINE.md) und das [Bedrohungsmodell](https://github.com/JuanenRac/HYDRA-UMC-DOCS/blob/main/docs/THREAT_MODEL.md), bevor Sie sich für die Sicherheit einer Person auf eine Aussage hier verlassen.

---

## 📋 Auf einen Blick

| | |
|---|---|
| Version | `0.3.0` |
| Reifegrad | Funktionsfähig |
| Tests | 1636 (`python -m pytest -q tests`) |
| Technik | Python / 3D vision / Hailo-8 |
| Ziel | Der Raspberry Pi CM5 einer HYDRA-UMC-Zelle |
| Auf echter Hardware | Nur simuliert: gegen Emulatoren, Attrappen oder Simulatoren getestet; für diese Version ist kein Lauf auf echter Hardware vermerkt |

**Springe zu:** [Überblick](#-überblick) · [Architektur](#-architektur) · [Sicherheit und Schutz](#-sicherheit-und-schutz) · [Schnittstellen](#-schnittstellen) · [Konfiguration](#-konfiguration) · [Schnellstart](#-schnellstart) · [Tests](#-tests) · [Fehlerbehebung](#-fehlerbehebung) · [Struktur des Repositorys](#-struktur-des-repositorys) · [Verwandte Projekte](#-verwandte-projekte)

## 🚦 Projektstatus

Jede Zeile ist ein Teil dieses Repositorys, und die Ampel sagt, wie weit er heute ist. Sie beruht auf dem, was das Repository zeigen kann (Tests, Builds, Läufe), nicht auf dem, was geplant ist.

🟢 Fertig und überprüft · 🟡 Funktioniert, mit bekannten Grenzen · 🟠 Teilweise fertig oder noch nicht überprüft · 🔴 Nicht gemacht oder funktioniert nicht

| Bereich | Stand | Was das hier bedeutet |
|---|---|---|
| Software | 🟡 | Funktioniert für seinen Hauptzweck; die Ehrlichkeitsprüfung in diesem README nennt, was noch fehlt |
| Tests | 🟢 | 1636 automatische Tests, bei jeder Änderung ausgeführt |
| Echte Hardware | 🟠 | Nur simuliert: gegen Emulatoren, Attrappen oder Simulatoren getestet; für diese Version ist kein Lauf auf echter Hardware vermerkt |
| Schnittstelle und Protokolle | 🟡 | Die angebotenen Routen oder Nachrichten sind dokumentiert und mit einem Client getestet; noch nicht jeder Client hat sie benutzt |
| Integration | 🟠 | Seine Nachrichten und Routen werden gegen die gemeinsamen Verträge des SDK geprüft; es lief noch nicht zusammen mit der echten Ausrüstung |
| Sicherheit | 🟡 | Zugriffskontrolle, Eingabegrenzen oder Signaturen sind umgesetzt und auf einem Rechner getestet; niemand außerhalb des Projekts hat sie geprüft |
| Bereitstellung | 🟡 | Als Dienst auf dem CM5-Prüfstand mit Installer und Unit installiert; bei jeder Aktualisierung neu gestartet |
| Betrieb | 🟡 | Stellt /metrics im Prometheus-Textformat mit einer Gesundheitsübersicht bereit; noch nicht an ein Überwachungs-Dashboard angeschlossen |
| Aktualisierungen | 🟡 | Wird über HYDRA-UMC-UPDATER aktualisiert (signierte Züge, Sicherungen und Rücknahme auf einem Rechner getestet) |
| Stopp und Sicherheit | 🟠 | Der Stoppweg und seine Grenzen sind umgesetzt und gegen Simulatoren getestet; sie liefen nie an einer echten Maschine, und dies ist kein zertifiziertes Sicherheitssystem |
| Dokumentation | 🟢 | README in acht Sprachen, bei jeder Änderung gegen das Manifest geprüft |

## 🎯 Überblick

**HYDRA-UMC-SAFETY-ZONES** soll das kritische Sicherheitssubsystem der Vision-AI-Node-Familie werden. Seine vorgesehene Aufgabe ist es, virtuelle 3D-Begrenzungsvolumen um die Roboter zu projizieren und den Arbeitsbereich auf menschliches Eindringen oder Fremdobjekte zu überwachen, unter Nutzung der hochschnellen räumlichen Segmentierung der Hailo-8-NPU (geplant: diese Pipeline existiert noch nicht), um Verletzungen definierter "Warning"- und "Danger"-Zonen zu erkennen.

Dies ist eines der 4 Kind-Projekte von **[HYDRA-UMC-VISION-NODE](https://github.com/JuanenRac/HYDRA-UMC-VISION-NODE)**, dem Integrations-Elternteil der Familie, und seine Wahrnehmungseingabe baut auf Modellen auf, die von seinem Geschwister **[HYDRA-UMC-DETECTION-HEF](https://github.com/JuanenRac/HYDRA-UMC-DETECTION-HEF)** kompiliert werden.

### Kernpunkte

* 🚦 **Mehrstufige Zonen (v0):** echte `Zone`/`ZoneLevel`-Definitionen (Warning/Danger) über achsenparallele 3D-Volumen, und echte Verletzungsprüfung (`check_breaches`) zwischen einer Zonenmenge und einer Menge erkannter Objektpositionen.
* 🛑 **E-STOP-Anforderung (v0, keine Auslösung):** jedes Objekt, dessen schlimmste Verletzung Danger ist, erzeugt eine echte `EStopRequest`, übergeben an einen `EStopRequester` - siehe die Design-Grenze unten für das Warum, dass hier nichts jemals selbst den physischen Stopp auslöst.
* 🔒 **Durchsetzung der Kalibrierungsfrische (v0):** jede Zonenmenge trägt eine optionale `calibration` (Version, Quelle, Kalibrierungsdatum, maximales Alter in Tagen). `evaluate_safety()` prüft sie **bevor** irgendeine Verletzungslogik ausgeführt wird - eine Zonenmenge ohne jegliche Kalibrierung, eine, die älter als ihr eigenes deklariertes `max_age_days` ist, oder eine mit einem Datum in der Zukunft, löst sich immer zu `INHIBITED` auf, fällt nie stillschweigend auf `READY` zurück, nur weil kein erkanntes Objekt in der Nähe einer Zone ist.
* 👁️ **Durchsetzung der Beobachter-Gesundheit (v0):** `evaluate_safety()` akzeptiert auch einen optionalen `observation`-Status (aktiv/inaktiv, letzte Beobachtungszeit, eigener Fehler) - siehe [`docs/CLI_REFERENCE.md`](docs/CLI_REFERENCE.md). Fehlende Beobachtungs-Evidenz, ein deaktivierter Beobachter, ein vom Beobachter gemeldeter Fehler oder eine veraltete Beobachtung lösen sich alle zu `INHIBITED` auf, bevor irgendeine Verletzungslogik läuft - genau wie bei fehlender Kalibrierung: ein abgestürzter Detektor oder ein frischer Neustart dürfen niemals stillschweigend als "bestätigt frei" gelesen werden, nur weil keine Objekte gemeldet wurden.
* 🎥 **Positionen aus den Kameras, nur in der Simulation (Verhaltensänderung in `observe`):** die Quelle muss sagen, woher ihre Daten stammen (`evidence`: `camera` oder `simulator`); ohne diese Angabe, oder mit einer simulierten Quelle ohne `--accept-simulated-feed` (nur Prüfstände), bleibt die Zelle gesperrt. HYDRA-UMC-VISION-NODE hat einen simulierten Erzeuger von Personenpositionen, standardmäßig aus: siehe [`docs/OBSERVER.md`](docs/OBSERVER.md). Es wurde keine echte Kamera verwendet; das ist keine zertifizierte Sicherheitsfunktion und ersetzt keinen physischen Stopp.
* 🧮 **Absicherung durch endliche Koordinaten (v0):** `config.py` weist jedes `NaN`/`Infinity`/`-Infinity` in `x`/`y`/`z` einer Zonen- oder Detektionsdatei zurück, *bevor* `evaluate_safety()` überhaupt läuft, und löst direkt zu `INHIBITED` (Exit `3`) auf, statt eine Grenze gegen eine Koordinate zu prüfen, die keinen echten Punkt darstellen kann.
* 🧱 **Kein NaN schaltet eine Zone ab, weder in der Bibliothek noch am Rand:** `Point3D` weist nicht endliche Koordinaten zurück (eine NaN-Ecke machte `contains()` immer falsch: eine Zone, die nie auslöst), `AABB.expanded()` und `velocity_margin_m()` weisen einen NaN- oder unendlichen Rand bzw. eine solche Geschwindigkeit zurück (eine NaN-Geschwindigkeit baute um jede Zone eine Box aus NaN), und ein `DetectedObject` kann keine NaN-Position haben. *(implementiert)*
* 🧍 **Objekte haben eine Ausdehnung:** `DetectedObject.radius_m` (JSON `radiusM`, Standard 0) macht ein Objekt zu einer Kugel: Es verletzt jede Zone, die die Kugel berührt, sodass eine Person, deren Mittelpunkt außerhalb einer Zone liegt, deren Arm aber hineinreicht, eine Verletzung ist (`AABB.intersects_sphere`, inklusiv wie `contains()`; Radius 0 ist genau das frühere Punktverhalten). *(implementiert)*
* 🌐 **JSON/HTTP-API (v0.0.7):** der Subbefehl `serve` stellt exakt dieselbe `check`-Logik (`evaluate_safety()`/`check_breaches()`/`request_estop_for()`) über einen stdlib-`http.server` bereit (`POST /check`, `GET /stats`) für Aufrufer, die nicht die CLI sind - standardmäßig nur Loopback, passend zur `systemd/hydra-umc-safety-zones.service`-Unit. Siehe [`docs/CLI_REFERENCE.md`](docs/CLI_REFERENCE.md) für jeden echten Befehl, jedes Flag und jeden Exit-Code.
* 📏 **Geschwindigkeitsproportionale Sicherheitshüllen (v0.1.0, erste begrenzte Version):** `POST /check` akzeptiert ein optionales `toolVelocityMps` (reale Kopf-/Werkzeuggeschwindigkeit, Meter/Sekunde) - das statische Volumen jeder Zone wächst dann um einen in dieser Geschwindigkeit linearen Spielraum (`AABB.expanded()`), begrenzt auf ein festes Maximum. Das konfigurierte statische Volumen ist immer die unbedingte Untergrenze: Eine fehlende oder null Geschwindigkeit lässt jede Zone Byte für Byte unverändert, und die Skalierung kann eine Zone nur vergrößern, nie verkleinern.
* 📐 **Optionales Sicherheitsabstandsmodell nach ISO 13855 / ISO 13857:** Eine Zonendatei kann `"separation": {"approach_speed_mps": K, "total_stop_time_s": T, "intrusion_distance_m": C}` (und optional `tool_deceleration_mps2`) deklarieren. Die Zonen wachsen dann um `S = K·T + C` plus die Strecke, die das Werkzeug beim Anhalten der Maschine noch zurücklegt (`v·T`, und `v²/2a`, wenn die Verzögerung angegeben ist), begrenzt auf 10 m. Jede Zahl stammt aus der Risikobeurteilung der Zelle; nichts wird angenommen. Der lineare Rand bleibt als konservative Untergrenze, das Modell kann eine Zone also nur vergrößern, und mit einem Modell wachsen die Zonen auch ohne gesendete Geschwindigkeit. K, T und C haben keinen Standardwert und können je Zone angegeben werden: Eine Zone ohne sie wird als `not_evaluated` gemeldet (nie mit einem erfundenen Wert gerechnet), neben `evaluated_safe` und `evaluated_unsafe`, in `POST /check` und `GET /state`, und `separation_required` macht daraus INHIBITED; `S = K·T + C` ist ein Richtwert, keine Zertifizierung. *(implementiert, aus, solange nicht deklariert)*
* 🔐 **Der Server kann eigene Regeln halten (v0):** `serve --zones-file PATH` legt Zonen und Kalibrierung auf dem Server fest (eine Anfrage mit eigenen Zonen wird abgelehnt, und jedes Urteil trägt den `configSha256` der Datei); `--max-observation-age-seconds` und `--max-calibration-age-days` begrenzen, wie lange eine Anfrage ihre Belege als gültig ausgeben darf; `--token` / `SAFETY_ZONES_TOKEN` lässt `POST /check` ein Bearer-Token verlangen; ein Client, der einen Body ankündigt und nichts sendet, wird nach 10 s fallen gelassen. Ohne `--zones-file` bestimmt jeder, der den Port erreicht, die Zonen; halte ihn also auf Loopback oder hinter einem Token. NaN und Infinity werden in jeder JSON-Eingabe abgelehnt, eine Zeit ohne Zeitzone wird abgelehnt, eine Zelle ohne Zonen wird nicht akzeptiert, und alles, was die CLI nicht lesen kann, ist `INHIBITED` (Exit `3`), nie Exit `1`. *(implementiert)*
* 📐 **Dynamische Verdeckung (geplant):** automatisches Ausblenden der eigenen Struktur des Roboters aus Sicherheitsauslösern, damit der Roboter sich nicht selbst als Eindringling "erkennt".
* 🔍 **Fremdobjekterkennung (geplant):** Identifizierung von im Arbeitsbereich zurückgelassenen Werkzeugen oder Trümmern.
* 🎥 **Echte 3D-Belegungskartierung von Hailo-8 (geplant):** der `check`-Subbefehl von v0 nimmt erkannte Objektpositionen aus einer JSON-Datei, gerade weil die echte Hailo-8-Segmentierungs-Pipeline, die sie erzeugen würde, in dieser Umgebung noch nicht existiert - siehe "Ehrlichkeitscheck" unten.
* 🧩 **Warum als eigenes Projekt:** Sicherheitslogik hat eine andere Verifikationsschwelle als der Rest der Wahrnehmung - sie in einem eigenen Dienst zu isolieren erlaubt es, sie unabhängig von Änderungen an der Kamera-Pipeline oder der Modellkompilierung anderswo in der Familie zu testen, zu prüfen und letztlich zu zertifizieren (siehe das ISO-13849-1-Badge oben, in dieser Phase noch angestrebt).
* 🔏 **Signierte Urteile und eine CAN-NOT-HALT-Anforderung (beides optional):** mit `--state-key-file` trägt jedes Urteil `sdkSafetyStateSignature` (HMAC-SHA256 über den Zustand, einen nur steigenden Zähler und die Schlüssel-ID), und `effective_state` liest alles Unsignierte, Gefälschte, Alte oder Wiederholte als `INHIBITED`; mit `--can-estop-config` sendet ein Gefahrenurteil einen TRIP auf der Kennung 0x001 eines CAN-Busses mit python-can, den Not-Halt-Frame, den HYDRA-UMC für den ganzen Stapel festlegt (Grund: Sicherheitszone; mit Epoche und Sequenznummer). Die älteren Frames dieses Dienstes mit Prüfbyte und einem Heartbeat, der nur hinausgeht, solange das letzte Urteil READY ist, bleiben mit `"protocol": "legacy"` als zweiter Weg. Nur mit einem simulierten Bus erprobt.
* 🔑 **Ed25519 als Option für die signierten Urteile (standardmäßig aus, HMAC bleibt der Standard):** `serve --state-signing-alg ed25519 --state-key-file KEY.pem` signiert mit einem privaten Schlüssel, der außerhalb des Repositorys liegt und nie ausgegeben wird (`state-keygen` erzeugt das Paar, ohne etwas zu überschreiben); ein Verbraucher hält nur den öffentlichen Schlüssel und kann nicht signieren; `signing.verify` nimmt `expected_alg`, sodass ein mit dem anderen Algorithmus, nicht signiertes, verändertes, altes oder wiederholtes Urteil `INHIBITED` ist. Braucht das Paket `cryptography`.
* 🩺 **Ein einheitliches `GET /health`, standardmäßig geschlossen:** `serve --health-open` (oder `HYDRA_UMC_SAFETY_ZONES_HEALTH_OPEN=1`) lässt den Dienst auf `GET /health` mit `{"status": "ok", "service": ..., "version": ...}` antworten, derselbe Inhalt in jedem Dienst der Familie; ohne den Schalter antwortet die Route mit `404` wie eine nicht vorhandene Route. Ein Aufrufer außerhalb von Loopback muss das Bearer-Token des Dienstes vorlegen, und der Inhalt enthält keinen Pfad, keine Konfiguration und kein Geheimnis.
* 🪪 **Die Identität von HYDRA-UMC-SERVER, standardmäßig aus:** `serve --identity-key-file DATEI` (oder `HYDRA_UMC_SAFETY_ZONES_IDENTITY_KEY_FILE=DATEI`) lässt den Dienst das signierte Token akzeptieren, das der Server bei der Anmeldung ausstellt, neben dem eigenen Token: Ein Betrachter darf lesen, aber nichts ändern, und eine Anfrage ohne Berechtigungsnachweis wird selbst auf Loopback abgelehnt. Ohne den Schalter ändert sich nichts.

**Eine kritische, bereits getroffene und nun im Code durchgesetzte Design-Grenze:** Dieses Projekt **erkennt und fordert** einen E-STOP nur **an** - es löst nie selbst das physische Stoppsignal aus. Standardmäßig ist der Requester `NullEStopRequester` (`estop.py`), der aufzeichnet, was er gesendet hätte, ohne etwas zu übertragen; eine optionale CAN-Konfiguration (`--can-estop-config`, standardmäßig aus) verwendet stattdessen einen Requester, der den Stopp-Frame sendet, nie auf einem echten Bus erprobt. Das tatsächliche Kappen der Motorleistung über CAN ist Aufgabe von [HYDRA-UMC](https://github.com/JuanenRac/HYDRA-UMC) (der Firmware), auf für diese Rolle gebauter Hardware. Diese Grenze dort zu halten bedeutet, dass ein Fehler in diesem Python-Dienst dazu führen kann, dass ein Stopp nicht *angefordert* wird, aber nie *verhindern* kann, dass die Firmware ihn unabhängig durchsetzt. Die Firmware-Seite dieses Frames ist geschrieben und nur am PC getestet: Diese gestaffelte Absicherung ist nie auf einer Platine gelaufen.

**Ehrlichkeitscheck - was heute wirklich läuft:** Der reale Einstiegspunkt (`src/hydra_umc_safety_zones/main.py`) gibt bei einem argumentlosen Aufruf weiterhin Identität/Version/Rolle aus, hat jetzt aber auch einen echten `check --zones PFAD --detections PFAD [--observation PFAD]`-Subbefehl: Er lädt eine Zonenmenge (Zonen + optionale Kalibrierungsmetadaten), erkannte Objektpositionen und einen optionalen Beobachtungsstatus aus JSON, prüft zuerst die Kalibrierungsfrische, dann die Beobachter-Gesundheit (fehlender Beobachtungsstatus, ein deaktivierter/fehlerhafter/veralteter Beobachter lösen sich genauso zu `INHIBITED` auf wie eine fehlende Kalibrierung), führt dann eine echte Verletzungsprüfung durch, fordert E-STOPs für jede Danger-Verletzung an und beendet sich mit 0 (Ready) / 1 (Warning) / 2 (Danger, E-STOP angefordert) / 3 (Inhibited - Kalibrierung fehlt/abgelaufen, oder Beobachter fehlt/deaktiviert/veraltet/fehlerhaft) je nach Ergebnis. Was wirklich noch nicht real ist: die Hailo-8-Segmentierung, die diese erkannten Objektpositionen auf echter Hardware erzeugen würde, die Selbstverdeckungsmaskierung, der reale Beobachterprozess, dessen Lebendigkeit `--observation` meldet, und jeglicher echter CAN-Transport für die E-STOP-Anforderung. Siehe [`CHANGELOG.md`](CHANGELOG.md) für genau das, was bisher geliefert wurde, und "Aktueller Status & Nächste Schritte" unten für das, was noch offen ist.

## 🧩 Rolle in HYDRA-UMC

**HYDRA-UMC-SAFETY-ZONES** ist das Sicherheitssubsystem der Vision-AI-Node-Familie: Es prüft die Positionen erkannter Objekte gegen Warn- und Gefahrenvolumen um die Roboter und antwortet mit READY, WARNING, DANGER oder INHIBITED. Es fordert einen Not-Halt nur an; der physische Halt bleibt in der Hardware der Steuerung.

> **Plattform:** Wo dieses README CM5 sagt, ist der Pilotprüfstand gemeint, der heute läuft; die Zielplattform von HYDRA-UMC ist ein NVIDIA Jetson Orin NX 16 GB, ein Entwurf, der weder gebaut noch getestet wurde.

## 🏛️ Architektur

<p align="center">
  <img src="images/architecture.svg" alt="HYDRA-UMC-SAFETY-ZONES architecture" width="100%">
</p>

<details>
<summary>Textversion des Diagramms (Mermaid)</summary>

```mermaid
flowchart TB
    DET["Objekterkennung (Hailo-8) - geplant"] --> SEG["Räumliche Segmentierung - geplant"]
    SEG --> MAP["3D-Belegungskarte - geplant"]
    MAP --> CAL{"Kalibrierung frisch? - real v0"}
    CAL -- Nein --> INHIBIT["INHIBITED - real v0 (Fail-Safe)"]
    CAL -- Ja --> OBS{"Beobachter aktiv & frisch? - real v0"}
    OBS -- Nein --> INHIBIT
    OBS -- Ja --> ZONE{"Zonenprüfung - real v0"}
    ZONE -- Warning --> SLOW["Geschwindigkeitsreduktions-Befehl - geplant"]
    ZONE -- Danger --> STOP["CAN-E-STOP-Anforderung - real v0 (nur Anforderung)"]
    SLOW --> CAN["HYDRA-CAN-Bus - geplant"]
    STOP --> CAN
```

</details>

### GEPLANTER SICHERHEITSLOGIK-ABLAUF

Das Diagramm unten ist der Ziel-Datenfluss, auf den dieses Projekt hinarbeitet. `CAL` (Kalibrierungsprüfung), `OBS` (Beobachter-Gesundheitsprüfung), `ZONE` (Zonenprüfung) und die anschließende Warning/Danger-Aufteilung sind heute real, angetrieben von `evaluate_safety()` (das `check_breaches()`/`request_estop_for()` umschließt), ausgehend von erkannten Objektpositionen aus einer JSON-Datei. Alles vor `CAL`/`OBS`/`ZONE` (die echte Hailo-8-Pipeline, und der echte Beobachterprozess, dessen Lebendigkeit `OBS` prüft) und nach `STOP` (der echte CAN-Transport) bleibt zukünftige Arbeit.

### ERWEITERTE TECHNISCHE INFORMATIONEN

### Die Grenze zwischen Erkennen und Durchsetzen, und warum sie hier besonders wichtig ist

Von allem in diesem README ist dies die einzige Designentscheidung, die nicht nur ein Implementierungsdetail ist: Dieser Dienst soll *entscheiden*, dass ein Stopp nötig ist, und ihn über CAN *anfordern*, aber das tatsächliche, physische Kappen der Motorleistung geschieht auf Hardware innerhalb von [HYDRA-UMC](https://github.com/JuanenRac/HYDRA-UMC), die für diese Rolle gebaut und zertifiziert ist. Dies ist eine bewusste Defense-in-Depth-Entscheidung - ein Softwarefehler hier (ein Absturz, ein Hänger, ein schlechter Frame) degradiert zu "es werden keine neuen Stopp-Anfragen gesendet", nicht zu "die vorhandene Sicherheitshardware des Roboters funktioniert nicht mehr".

### Warum es hier kein `hardware/`, `firmware/`, `os/` oder `models/` gibt

CM5 + Hailo-8 ist handelsübliche Hardware ohne eigenes zu entwerfendes Board, daher existiert - wie im Rest der Vision-AI-Node-Familie - hier kein `hardware/`/`firmware/`-Ordner. `os/` (das gemeinsame HydraOS-Abbild) und `models/` (die zur Laufzeit tatsächlich an die NPU ausgelieferten kompilierten `.hef`-Dateien) leben nur im Integrations-Elternteil, [HYDRA-UMC-VISION-NODE](https://github.com/JuanenRac/HYDRA-UMC-VISION-NODE), da diesem das CM5-Host-Abbild und das Hailo-8-Gerätehandle gehören.

### Bereits getroffene Designentscheidungen

* **Die Version wird aus den Metadaten des installierten Pakets gelesen, nicht fest codiert** - `main.py` ruft `importlib.metadata.version("hydra-umc-safety-zones")` statt einer zweiten `__version__`-Zeichenkette auf, sodass `bump_version.py` nur eine Stelle zu bearbeiten hat.

* **AABB-Zonen, keine Meshes oder konvexen Hüllen** - das einfachste Volumen, das `check_breaches()` trotzdem exakt und schnell bleiben lässt; ein echter Perimeter ähnelt in der Praxis sehr oft einer Box, und eine reichhaltigere Form kann später hinter derselben `Zone`/`AABB.contains()`-Schnittstelle ergänzt werden, ohne `breach.py` oder `estop.py` anzufassen.
* **Die Zonengrenzen-Eingrenzung ist inklusiv, nicht exklusiv** - `AABB.contains()` behandelt einen Punkt genau am Rand als innen liegend. Für einen Sicherheitsperimeter ist das die konservative Richtung, in die man sich irren sollte: es kann nur zu einer früheren Verletzungsmeldung führen, nie zu einer verpassten.
* **`NullEStopRequester` ist der Requester, solange keine CAN-Konfiguration angegeben ist** - standardmäßig zeichnet er auf und sendet nichts; die CAN-Requester in `can_estop.py` und `hydra_estop.py` sind optional, standardmäßig aus und nie auf einem echten Bus erprobt (siehe die Design-Grenze oben).
* **Zonen und Erkennungen sind einfaches JSON, kein YAML** - die Abhängigkeitsliste von `pyproject.toml` bleibt `[]`; `json` gehört zur Standardbibliothek, `pyyaml` ist echte zukünftige Arbeit, sobald es ein echtes Zonen-Autorenwerkzeug gibt, das eine Serialisierung wert ist.
* **Die Kalibrierung wird vor jeglicher Verletzungslogik geprüft, nie danach** - `evaluate_safety()` gibt `INHIBITED` zurück, sobald die Kalibrierung fehlt oder abgelaufen ist, noch bevor `check_breaches()` überhaupt aufgerufen wird. Das ist beabsichtigt: eine abgelaufene Kalibrierung bedeutet, dass der Zonengeometrie selbst nicht zu trauen ist, also wäre das Ergebnis einer Verletzungsprüfung dagegen ohnehin bedeutungslos - die Kalibrierung zuerst zu prüfen bedeutet auch, dass eine abgelaufene Kalibrierung immer über das gewinnt, was sonst wie eine echte Danger-Verletzung aussähe, nicht umgekehrt.
* **Eine fehlende `"calibration"`-Schlüssel lädt erfolgreich, es bedeutet nur `INHIBITED`** - `load_zone_set()` löst nie einen Fehler aus, nur weil eine Zonendatei älter als dieses Feature ist oder von Hand ohne Kalibrierungsmetadaten geschrieben wurde; sie schlägt per Design zum Zeitpunkt der Auswertung sicher fehl, nicht beim Laden.
* **`--observation`/`"observation"` ist auf Schnittstellenebene optional, nicht auf Sicherheitsebene** - ein Aufrufer, der es nie übergibt, erhält jedes Mal ein ehrliches `INHIBITED`, nie einen Absturz und nie ein stillschweigendes `READY`; das hält die Parsing-Schicht rückwärtskompatibel für noch nicht aktualisierte Aufrufer und schließt gleichzeitig die echte Lücke, in der eine leere `objects`-Liste nicht von einem echten, aktiven Beobachter zu unterscheiden war, der die Zelle als frei bestätigt.

## 🖼️ Screenshots

Aufgenommen auf einem Prüfstand mit erfundenen Beispieldaten und ohne eine echte Anlage dahinter.

<p align="center">
  <img src="images/screenshots/check.png" alt="Zonenprüfung" width="100%">
</p>

<p align="center"><em>`check` mit einem Objekt in der Gefahrenzone, und dieselbe Prüfung abgelehnt, weil die Zonen keine Kalibrierung haben.</em></p>

## 🔒 Sicherheit und Schutz

| Bedrohung | Abwehr | Wo |
|---|---|---|
| Eine veraltete oder fehlende Kalibrierung lässt eine Zone stumm | `evaluate_safety()` prüft die Kalibrierung vor jeder Verletzungslogik und antwortet INHIBITED, wenn sie fehlt oder zu alt ist | `calibration.py`, `safety_state.py` |
| Ein ausgeschalteter oder stummer Beobachter lässt eine leere Szene sicher aussehen | Ohne Nachweis eines aktiven, aktuellen Beobachters lautet die Antwort INHIBITED, nie READY | `observation.py` |
| Eine NaN- oder Unendlich-Zahl ergibt eine Zone, die nie auslöst | `Point3D` und der JSON-Lader lehnen nicht endliche Zahlen ab; die Kommandozeile endet mit Exit-Code 3 und INHIBITED | `geometry.py`, `config.py` |
| Ein Aufrufer, der den Schutzbereich durch eigene Zonen lockert | Mit `--zones-file` hält der Server die Zonen selbst und lehnt eine Anfrage mit eigenen Zonen ab; ein Bearer-Token (`SAFETY_ZONES_TOKEN`) wird in konstanter Zeit verglichen, Bodys enden bei 1 MiB und 32 Verbindungen werden gleichzeitig bedient | `api.py`, `main.py` |

**Was er nie tut:** den physischen Halt auslösen oder aus einer Vermutung READY melden.

## 🔌 Schnittstellen

`serve --decision-log DATEI` (oder `SAFETY_ZONES_DECISION_LOG`; `-` für die Standardfehlerausgabe) schreibt pro Urteil von `POST /check` eine JSON-Zeile mit Zeit, Zustand, Grund, Hash der Konfiguration sowie Anzahl der Verletzungen und Stopp-Anforderungen. Es ist nur aktiv, wenn es angegeben wird, und ein Protokoll, das nicht geschrieben werden kann, ändert nie das Urteil.

`GET /state` (gleiches Token wie `POST /check`) liefert das jüngste Urteil als SDK-SafetyState mit dem Zeitpunkt, zu dem es gefällt wurde, oder `404` vor dem ersten; ein Verbraucher wie der Visual-Servoing-Dienst liest es, statt dem zu glauben, was ein Aufrufer sagt. Es wird nur im Speicher gehalten.

**Zonenformen (optional).** Eine Zonendatei mit `"geometry": {"shapes": true}` darf neben den Quadern Zonen der Form `obb` (orientierter Quader), `cylinder` (senkrecht) und `capsule` verwenden. Sie sind standardmäßig aus: Eine Datei, die eine ohne den Schalter nennt, wird abgelehnt, und Quaderdateien verhalten sich genau wie zuvor. Jede Form überschätzt die Zone und unterschätzt sie nie, und `"mode": "bounding"` ersetzt jede Form durch den Quader, der sie enthält. Nichts davon wurde mit einem echten Roboter erprobt, und es weiß nicht, wo der Roboter ist; eine Kapsel auf einem Armglied ist also eine feste Zone. Siehe `docs/GEOMETRY.md`.

**Zustandsbehafteter Modus (optional).** `serve --stateful` (oder `SAFETY_ZONES_STATEFUL=1`, oder `"stateful": {"enabled": true}` in der Zonendatei) fügt `POST /heartbeat` hinzu, womit der Beobachter beweist, dass er lebt: Jeder Heartbeat zählt einige Sekunden nach der Uhr des Dienstes, gleich welche Zeit der Beobachter schreibt, und eine Anfrage darf keine eigene Beobachtung mehr mitbringen. `GET /events` überträgt den Zustand als Server-Sent Events bei jeder Änderung und veröffentlicht von selbst INHIBITED, wenn ein Urteil oder der Heartbeat abläuft; ein Verbraucher muss Stille als nicht sicher werten. Es lebt nur im Speicher, veröffentlicht nichts über MQTT und wurde mit keinem echten Beobachter erprobt. Standardmäßig aus, die beiden Routen existieren dann nicht. Siehe `docs/STATEFUL.md`.

**Roboterkörper (optional).** Mit `"geometry": {"robot_body": true}` in der Zonendatei akzeptiert `POST /check` (und `check --body DATEI`) einen `robotBody`: die beiden Enden jedes Roboter-Segments, so wie die Vorwärtskinematik sie gesetzt hat, und einen Radius, den die Anlage für jedes Segment festlegt (es gibt keinen Standardwert). Der Dienst baut die Kapseln im Bezugssystem der Zonen und vergleicht sie mit den Zonen, mit denselben Geschwindigkeits- und Trennabstandsmargen wie ein erkanntes Objekt und immer überschätzend: Jedes Segment wird in Kugeln zerlegt, die es enthalten, und ein Prüfstand mit festem Startwert stellt sicher, dass eine Zone um einen beliebigen Punkt der Kapsel eine Verletzung ist. Standardmäßig ist die Funktion aus: Eine Anfrage mit Körper wird dann mit `400` und INHIBITED abgelehnt (nie ignoriert), ein fehlerhafter Körper lehnt die ganze Anfrage ab, und `required` macht eine Anfrage ohne Körper zu INHIBITED. `body-from-fk` macht aus der Ausgabe von `hydra-umc-physics-replica fk --json` und einer Datei, die die Segmente benennt, den Körper; dieser Dienst führt jenes Programm nie aus. Nichts davon wurde mit einem echten Roboter erprobt, und es ist keine zertifizierte Sicherheitsfunktion. Siehe `docs/ROBOT_BODY.md`.

**Alarm von A.R.M.O.R. (optional).** `"armorAlarm": {"enabled": true}` in der Zonendatei lässt den Dienst `armor/alarm/<node_id>/state` von einem MQTT-Broker lesen (`pip install "hydra-umc-safety-zones[mqtt]"`) und jede Nachricht mit einer frei einstellbaren Tabelle in einen SDK-SafetyState umwandeln. Ein ertönender Alarm, eine verstummte Zentrale und eine beschädigte Nachricht **sperren neue Starts** (das Urteil ist INHIBITED, sichtbar in `armorAlarm` und auf `GET /armor-alarm`) und halten nie eine laufende Maschine an, auch nicht den sicheren Heartbeat; die Sperre wird erst aufgehoben, wenn die Zentrale „kein Alarm“ meldet und eine einstellbare Zeit vergeht. SAFE_STOP ist nur mit eingeschaltetem `safeStop` möglich und standardmäßig aus. Der Zustand muss von A.R.M.O.R. signiert sein (`requireSignature`, standardmäßig an, mit dem Schlüssel in einer Datei außerhalb des Repositorys): ein nicht oder falsch signierter Zustand wird abgelehnt, gezählt und protokolliert und kann eine Sperre nie aufheben. Standardmäßig aus; mit keinem echten Alarm erprobt. Siehe `docs/ARMOR_ALARM.md`.

**Die Zustandsdatei der Zelle (optional).** Eine Zonendatei mit `"cellState": {"enabled": true}` lässt den Dienst die Datei schreiben, die die Bridges für Laser, CNC und 3D-Drucker als Zellenzustand lesen (`[cell_state] source = "file"`): `READY` nur, solange das letzte Urteil `READY` und aktuell ist und kein Halt gilt, `INHIBITED` vor dem ersten Urteil oder wenn keine Urteile mehr kommen, `SAFE_STOP` bei einem sauberen Halt, und eine Datei, die nicht mehr aufgefrischt wird (der Dienst ist gestorben), lesen die Bridges als `SAFE_STOP`. Standardmäßig aus; Pfad und Alterswerte stehen in der Zonendatei. Siehe `docs/CELL_STATE.md`. Nicht mit einem echten Bridge erprobt.

## ⚙️ Konfiguration

Der HTTP-Dienst wird mit Optionen konfiguriert; zwei davon können auch aus der Umgebung kommen.

| Variable | Standard | Was sie festlegt |
|---|---|---|
| `--addr` | `127.0.0.1` | Adresse, an die sich die API bindet |
| `--port` | `8108` | Port der API |
| `--zones-file` / `SAFETY_ZONES_FILE` | keine | Zonen und Kalibrierung, die der Server fest hält (die Unit liest `/etc/hydra-umc-safety-zones/zones.json`) |
| `--token` / `SAFETY_ZONES_TOKEN` | keiner | Bearer-Token, den POST /check verlangt |
| `--max-observation-age-seconds` | keiner | Obergrenze für das Alter, das eine Anfrage für ihre Beobachtung angeben darf |
| `--max-calibration-age-days` | keiner | Obergrenze für das Höchstalter der Kalibrierung in Tagen |

## 🚀 Schnellstart

Benötigt Python 3.10 oder neuer.

```bash
./build.sh  # Linux, macOS (build.bat on Windows)
./run.sh
./run.sh check --zones zones.json --detections detections.json --observation observation.json
./run.sh serve --zones-file zones.json --port 8108
```

## 🧪 Tests

1636 automatische Tests laufen mit `python -m pytest -q tests`. Sie brauchen weder Hardware noch etwas außerhalb dieses Rechners.

Die CI führt `HYDRA_UMC_CI=1 python tools/ci_validate.py` aus; das prüft das Manifest, die Dokumente, die acht READMEs und die Bilder.

## 🏗️ Build und Veröffentlichung

### Voraussetzungen

* **Python 3.10 oder neuer** im `PATH` (die Skripte probieren `python3`, dann `python`).
* Keine Sicherheits-/Vision-Laufzeitabhängigkeit ist bisher erforderlich - **null Drittanbieter-Laufzeitabhängigkeiten** in dieser Phase (`dependencies = []` in `pyproject.toml`); `pytest` ist ein reines Dev-Extra, das ausschließlich für die echte Testsuite verwendet wird.
* Einige Dutzend MB Festplattenplatz für eine lokale virtuelle Umgebung unter `.venv/`.

### Schritt für Schritt

```bash
# Linux / macOS
./build.sh
```

1. **Versionsprüfung** - liest und zeigt die Projektversion an; Bauen ändert sie nie (nur `python tools/hydra_project_tool.py bump` erhöht sie).
2. **Virtuelle Umgebung** - erstellt `.venv/`, falls nicht vorhanden; verwendet es sonst weiter.
3. **Editierbare Installation (mit Dev-Extras)** - `pip install -e ".[dev]"`, sodass Änderungen unter `src/` sofort wirken, installiert `pytest` und registriert den Konsolen-Einstiegspunkt `hydra-umc-safety-zones`.
4. **Compile-Check** - `python -m compileall -q src` kompiliert jede Datei unter `src/` zu Bytecode.
5. **Echte Testsuite** - `pytest tests/` führt alle 1636 Tests aus.

`set -euo pipefail` stoppt das Skript beim ersten fehlschlagenden Schritt; das Fenster bleibt geöffnet (`Press Enter to close...`), wenn es per Doppelklick statt aus einem bereits geöffneten Terminal gestartet wurde.

```bash
./run.sh
```

Sucht den Interpreter innerhalb von `.venv` und führt `python -m hydra_umc_safety_zones.main` aus, wobei alle Argumente weitergeleitet werden.

Der argumentlose Aufruf gibt Name + Version + Rolle aus:

```text
HYDRA-UMC-SAFETY-ZONES v0.3.0
Real-time 3D intrusion detection and E-STOP orchestration for robotic safe-working areas.
```

Der echte `check`-Subbefehl braucht eine Zonen- und eine Erkennungsdatei, beide einfaches JSON, sowie optional eine Beobachtungsstatus-Datei. `calibration` ist in der Zonendatei optional, und `--observation` ist auf der Kommandozeile optional - siehe unten, was ohne sie passiert:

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
// observation.json - echte Evidenz, dass die obigen Erkennungen wirklich von
// einem aktiven, kürzlich aktualisierten Beobachter stammen
{"active": true, "observedAt": "2024-01-15T12:00:00Z", "maxAgeSeconds": 5}
```

Die Daten in diesen Beispielen sind nur Beispiele: `calibrated_at` muss für `max_age_days` aktuell genug sein, und `observedAt` muss innerhalb von `maxAgeSeconds` vor jetzt liegen (mit Zeitzone, etwa einem abschließenden `Z`); mit den gezeigten Daten ist das Ergebnis heute `INHIBITED`, nicht das unten gezeigte `DANGER`.

```bash
./run.sh check --zones zones.json --detections detections.json --observation observation.json
```

```text
SAFETY STATE: DANGER - object(s) ['op1'] breached a danger zone
BREACH: object 'op1' inside warning zone 'warn1'
BREACH: object 'op1' inside danger zone 'danger1'
E-STOP REQUESTED: object 'op1' breached danger zone 'danger1' (not asserted - see estop.py)
```

Beendet sich mit `2` (Danger, E-STOP angefordert), `1` (nur Warning-Verletzung), `0` (keine Verletzung, Kalibrierung gültig, Beobachter aktiv und frisch) oder `3` (**Inhibited** - Kalibrierung fehlt/abgelaufen, oder Beobachter fehlt/deaktiviert/veraltet/fehlerhaft, geprüft vor jeglicher Verletzungslogik). Echtes Beispiel des Fail-Safe-Pfads - dieselbe `detections.json` von oben, aber `zones.json` ohne jeglichen `"calibration"`-Schlüssel:

```bash
./run.sh check --zones zones_no_calibration.json --detections detections.json --observation observation.json
```

```text
SAFETY STATE: INHIBITED - no calibration metadata present - zone geometry cannot be trusted
```

Beendet sich mit `3` - beachte, dass es überhaupt keine `BREACH`/`E-STOP`-Ausgabe gibt, obwohl `op1` innerhalb beider Zonen liegt: eine nicht vertrauenswürdige Zonenmenge erreicht den Verletzungsprüfungsschritt nie. Das vollständige Weglassen von `--observation` schlägt genauso sicher fehl, selbst mit frischer Kalibrierung und keinem Objekt in der Nähe einer Zone:

```bash
./run.sh check --zones zones.json --detections detections_clear.json
```

```text
SAFETY STATE: INHIBITED - no observation status provided - cannot confirm the supplied detections reflect a real, active observer
```

```bat
:: Windows - gleiche Schritte, Batch-Syntax
build.bat
run.bat
run.bat check --zones zones.json --detections detections.json --observation observation.json
```

Dieselbe `check`-Logik ist auch über HTTP erreichbar, für Aufrufer, die nicht die CLI sind - `zones`/`detections`/`observation` reisen im JSON-Body statt als Dateipfad:

```bash
./run.sh serve --addr 127.0.0.1 --port 8108
# in einem anderen Terminal:
curl -s -X POST http://127.0.0.1:8108/check -d '{"zones": {...}, "detections": {...}, "observation": {...}}'
```

Siehe [`docs/CLI_REFERENCE.md`](docs/CLI_REFERENCE.md) für die vollständige Befehls-/Flag-/Exit-Code-Referenz, einschließlich jedes echten Zustands (`READY`/`WARNING`/`DANGER`/`INHIBITED`) aus einem echten Lauf.

### Fehlerbehebung

* **`python`/`python3` nicht gefunden** - Python 3.10+ installieren und sicherstellen, dass es im `PATH` liegt.
* **`compileall` schlägt fehl** - ein echter Syntaxfehler wurde unter `src/` eingeführt; der Build stoppt absichtlich, ohne die Installation anzufassen.
* **"No `.venv` found" von `run.sh`/`run.bat`** - `build.sh`/`build.bat` vorher mindestens einmal ausführen.
* **Veraltete editierbare Installation** - `.venv/` löschen und neu bauen; selten nötig.
* **`check` beendet sich mit einem Code ungleich null** - das ist echtes, korrektes Verhalten, kein Fehlschlag: `1` bedeutet, dass eine reine Warning-Verletzung gefunden wurde, `2` bedeutet, dass eine Danger-Verletzung einen E-STOP angefordert hat, `3` bedeutet, dass die Kalibrierung der Zonenmenge fehlt/abgelaufen ist oder der Beobachterstatus fehlt/deaktiviert/veraltet/fehlerhaft ist (Fail-Safe, geprüft bevor jegliche Verletzungslogik ausgeführt wird). Nur ein Python-Traceback oder ein Fehler durch fehlerhaftes JSON ist ein echter Bug.

## 🩺 Fehlerbehebung

| Du siehst | Weil | Tu |
|---|---|---|
| `SAFETY STATE: INHIBITED` + exit code 3 | Kalibrierung oder Beobachtung fehlt oder ist zu alt, oder eine Zahl in den Dateien ist nicht endlich | Meldung lesen, Kalibrierung oder Beobachtungsdatei erneuern und `check` erneut ausführen |
| HTTP 401 | Auf dem Server ist ein Token gesetzt und die Anfrage hat keins oder ein falsches | `Authorization: Bearer <token>` senden |

## 📂 Struktur des Repositorys

<p align="center">
  <img src="images/repository-structure.svg" alt="Repository structure of HYDRA-UMC-SAFETY-ZONES" width="100%">
</p>

<details>
<summary>Textversion des Baums</summary>

```text
HYDRA-UMC-SAFETY-ZONES/
├── src/hydra_umc_safety_zones/   Quellcode
│   ├── __init__.py               Paketbeschreibung und Version
│   ├── geometry.py               Echte Point3D/AABB-Primitive
│   ├── zones.py                  Echte ZoneLevel/Zone/ZoneSet-Definitionen
│   ├── shapes.py                 Orientierte Quader, Zylinder und Kapseln
│   ├── robot_body.py             Der Roboterkörper als Kapseln, überschätzt
│   ├── fk_input.py               Roboterkörper aus der Ausgabe von fk --json
│   ├── breach.py                 Echte Zonenverletzungsprüfung
│   ├── calibration.py            Echte Verfolgung der Kalibrierungsfrische
│   ├── observation.py            Echte Beobachter-Gesundheitsverfolgung - spiegelt calibration.py
│   ├── separation_eval.py        Sicherheitsabstand je Zone: bewertet sicher, unsicher oder nicht bewertet
│   ├── safety_state.py           Echte Fail-Safe-Entscheidung: READY/WARNING/DANGER/INHIBITED
│   ├── estop.py                  Echte E-STOP-Anforderung (nie Auslösung)
│   ├── config.py                 Echtes JSON-Laden für Zonen/Erkennungen/Beobachtung
│   ├── config_access.py          Ort der Zonendatei und Zugriffsprüfung
│   ├── api.py                    Einfache JSON/HTTP-Oberfläche (stdlib http.server) über die echte `check`-Logik
│   ├── stateful.py               Heartbeats und gepushter Zustand (optional)
│   ├── armor_alarm.py            Alarm von A.R.M.O.R. sperrt Starts (optional)
│   ├── armor_alarm_mqtt.py       MQTT-Anbindung für das Lesen des Alarms (optional)
│   ├── signing.py                HMAC-Signatur des Sicherheitszustands (optional)
│   ├── can_estop.py              Ältere Not-Halt-Frames über CAN (zweiter Weg)
│   ├── hydra_estop.py            Not-Halt-TRIP auf Kennung 0x001 (CAN, optional)
│   └── main.py                   Einstiegspunkt + echter `check`-Subbefehl
├── tests/                        Echte Tests: Geometrie, Verletzungen, Kalibrierung, Beobachtung, safety_state, estop, Config, api, CLI
├── docs/                         Dokumentation und Sicherheitsnormen
├── images/                       README-Banner und Screenshots
├── systemd/                      Dienst-Unit
├── tools/                        Projektwerkzeuge und CI-Prüfungen
├── .github/                      CI-Workflow und Issue-Vorlagen
├── pyproject.toml                Paketmetadaten
├── bump_version.py               ausdrückliche Versionserhöhung
├── bump_manifest_version.py      Synchronisiert die Version von hydra-umc.project.json mit der nativen (--sync)
├── build.sh / build.bat          venv + editierbare Installation (Dev-Extras) + Compile-Check + Tests
├── run.sh / run.bat              Führt den Einstiegspunkt aus dem lokalen venv aus (leitet Argumente weiter)
├── CHANGELOG.md                  was sich in jeder Version geändert hat
├── Dockerfile                    Container-Image
├── build-test.sh                 Build-Prüfung ohne Änderungen
├── hydra-umc.project.json        Manifest: Version, Reifegrad, Familie
└── test.sh                       führt die Tests aus
```

</details>

## 🗺️ Roadmap und bekannte Grenzen

**Bekannte Grenzen heute**

**Was heute funktioniert:** echte Warning-/Danger-Zonendefinitionen und echte Verletzungsprüfung (`geometry.py`/`zones.py`/`breach.py`), echte Durchsetzung der Kalibrierungsfrische, die vor jeglicher Verletzungslogik sicher zu `INHIBITED` fehlschlägt (`calibration.py`/`safety_state.py`), eine echte E-STOP-*Anforderungs*-Pipeline, die die Erkennen-vs-Durchsetzen-Grenze konstruktionsbedingt respektiert (`estop.py`), ein echter CLI-Subbefehl `check` über JSON-Zonen-/Erkennungsdateien und 1636 bestandene Tests - siehe [`CHANGELOG.md`](CHANGELOG.md) für die vollständige echte Build-/Run-Ausgabe.

**Was noch offen ist, ohne bestimmte Reihenfolge und ohne verbindlichen Zeitplan:**

* Die echte 3D-Belegungskartierung aus der räumlichen Segmentierung von Hailo-8, um die erkannten Objektpositionen, die `check` heute als JSON-Eingabe erwartet, tatsächlich zu erzeugen.
* Die dynamische Selbstverdeckungsmaskierung der eigenen Roboterstruktur.
* Ein echter CAN-Transport, der `EStopRequester` implementiert, an [HYDRA-UMC](https://github.com/JuanenRac/HYDRA-UMC) - `estop.py` definiert bereits die Schnittstelle, die eine echte Implementierung erfüllen müsste.
* Jegliche echte Sicherheitszertifizierungsarbeit (das ISO-13849-1-Badge oben drückt eine Absicht aus, keine abgeschlossene Zertifizierung).

## 🌍 Sprachen

Diese README und die Dokumente des Repositorys gibt es in acht Sprachen: Englisch, Spanisch, Deutsch, Französisch, Italienisch, Japanisch, Chinesisch und Portugiesisch (Portugal). Sie entstehen gemeinsam, und die CI prüft, dass die acht Dateien dieselben Abschnitte und dieselben Links haben. Dieses Repository hat weder eine eigene Oberfläche noch einen eigenen Meldungskatalog, es gibt also keine Oberflächentexte zu übersetzen.

## 🔗 Verwandte Projekte

Dieses Projekt ist Teil des HYDRA-UMC-Robotik-Ökosystems desselben Autors (JuanenRac / Electro Hobby 3D). Gut zu wissen, da eine Anfrage eigentlich eines dieser Projekte betreffen könnte statt dieses Repositorys.

**Übergeordnetes Projekt**
- **[HYDRA-UMC-VISION-NODE](https://github.com/JuanenRac/HYDRA-UMC-VISION-NODE)** — Integrationsknoten für die Hailo-8-Vision-Pipeline, mit einer echten stufenweisen Hardware-Bereitschaftsprüfung; das übergeordnete Projekt, dessen spezifische Stufe bzw. Verbraucher dieses Repository innerhalb seiner eigenen Wahrnehmungs-Pipeline ist.

**Geschwisterprojekte** — die übrigen Stufen/Verbraucher der eigenen Hailo-8-Wahrnehmungs-Pipeline von HYDRA-UMC-VISION-NODE
- **[HYDRA-UMC-VISION-STREAMER](https://github.com/JuanenRac/HYDRA-UMC-VISION-STREAMER)** — echter GStreamer-Pipeline- + MediaMTX-Konfigurationsgenerator mit einer echten HailoRT-Integrationsschranke.
- **[HYDRA-UMC-DETECTION-HEF](https://github.com/JuanenRac/HYDRA-UMC-DETECTION-HEF)** — echte Registry für kompilierte Modelle mit Hailo-Architektur-/Prüfsummen-Safe-Load-Verifizierung.
- **[HYDRA-UMC-VISUAL-SERVOING-API](https://github.com/JuanenRac/HYDRA-UMC-VISUAL-SERVOING-API)** — Position-Based-Visual-Servoing-Korrekturgesetz mit Freigabe abhängig vom Zonenstatus; noch keine Posenschätzung per Kamera.

**Direkt verwandt**
- **[HYDRA-UMC](https://github.com/JuanenRac/HYDRA-UMC)** — der Entwurf des Motherboards des Roboterarms: NVIDIA-Jetson-Orin-NX-Host + Dual-Core-STM32H757 (die CM5 bleibt der Pilot-Prüfstand), gedacht zur Koordination von bis zu 8 Werkzeugarmen über CAN-OTA/SPI-OTA (Firmware in einer frühen Phase; noch keine bestückte Platine); dieses Projekt kann einen E-STOP anfordern, aber die Firmware hat noch keinen E-STOP-Pfad.

**Ebenfalls Teil des Ökosystems**

*Kern-Hardware & Plattform*
- **[HYDRA-UMC-OS](https://github.com/JuanenRac/HYDRA-UMC-OS)** — reproduzierbare Raspberry-Pi-OS-Produktschicht für den CM5: schreibgeschützter Agent, validierte Konfiguration/Profile, WiFi-Ersteinrichtung.
- **[HYDRA-UMC-SDK](https://github.com/JuanenRac/HYDRA-UMC-SDK)** — der gemeinsame JSON-Schema-Vertrag und die Software-Auftragsschranke, gegen die jede Bridge ihre Befehle validiert (keine zertifizierte Sicherheitsfunktion).
- **[HYDRA-UMC-CONNECTOR-HUB](https://github.com/JuanenRac/HYDRA-UMC-CONNECTOR-HUB)** — deklaratives Adapter-Manifest-Register und Validator für Konnektoren externer Maschinen; erweitert die eigene Vertragsidee des SDK auf externe Maschinen, ohne die Industrie-Gateway-Projekte zu ersetzen.

*Kern-Backend & Clients*
- **[HYDRA-UMC-SERVER](https://github.com/JuanenRac/HYDRA-UMC-SERVER)** — das reale Headless-Backend (REST/WebSocket), mit dem jeder Steuerungsclient tatsächlich spricht.
- **[HYDRA-UMC-STUDIO](https://github.com/JuanenRac/HYDRA-UMC-STUDIO)** — Web-Steuerungs-Dashboard mit Echtzeit-3D-Visualisierung mehrerer Roboter.
- **[HYDRA-UMC-SUITE](https://github.com/JuanenRac/HYDRA-UMC-SUITE)** — Desktop-Schwarmleitstand (PySide6) für mehrere Server gleichzeitig, verpackt als eigenständige ausführbare Datei.
- **[HYDRA-UMC-ANDROID-CONTROL](https://github.com/JuanenRac/HYDRA-UMC-ANDROID-CONTROL)** — native Android-Steuerungs-App mit biometrischem Login und einer gekoppelten Wear-OS-Begleit-App.
- **[HYDRA-UMC-IOS-CONTROL](https://github.com/JuanenRac/HYDRA-UMC-IOS-CONTROL)** — iOS/iPadOS-Steuerungs-App (SwiftUI) mit Echtzeit-WebSocket-Synchronisierung.
- **[HYDRA-UMC-DSI](https://github.com/JuanenRac/HYDRA-UMC-DSI)** — native Touch-UI für das eingebaute 7"-DSI-Touchscreen, direkt auf dem CM5 eingebettet.
- **[HYDRA-UMC-EDITOR-URDF](https://github.com/JuanenRac/HYDRA-UMC-EDITOR-URDF)** — grafischer Desktop-URDF-Ersteller/-Editor, der fertige Modelle in STUDIOs eigenen Katalog überträgt.
- **[HYDRA-UMC-EDITOR-STL](https://github.com/JuanenRac/HYDRA-UMC-EDITOR-STL)** — Desktop-STL-Modelleditor, der echte Teile im selben Modellkatalog transformiert/ersetzt/entfernt/hinzufügt, den auch HYDRA-UMC-EDITOR-URDF bearbeitet.
- **[HYDRA-UMC-BRIDGE-AMR](https://github.com/JuanenRac/HYDRA-UMC-BRIDGE-AMR)** — Koordinationsschranke für AGV-/AMR-Flotten über einen VDA-5050-MQTT-Publisher (nur gegen eine emulierte Flotte getestet).
- **[HYDRA-UMC-BRIDGE-CNC](https://github.com/JuanenRac/HYDRA-UMC-BRIDGE-CNC)** — High-Level-Koordinator für CNC-Zellen mit GRBL-Status-/Steuerbyte-Zugriff (nur gegen einen Emulator getestet).
- **[HYDRA-UMC-BRIDGE-DROIDS](https://github.com/JuanenRac/HYDRA-UMC-BRIDGE-DROIDS)** — Koordinationsschranke für laufende/humanoide Droiden, mit einem Boston-Dynamics-Spot-Befehlssender (nur gegen einen Emulator getestet).
- **[HYDRA-UMC-BRIDGE-LASER](https://github.com/JuanenRac/HYDRA-UMC-BRIDGE-LASER)** — Koordinator für Laserzellen, liest 3 Schlüssel-/Gehäuse-/Verriegelungs-GPIO-Signale (nur gegen einen simulierten Chip getestet; kann keinen Laser scharfschalten oder auslösen).
- **[HYDRA-UMC-BRIDGE-OPENPNP](https://github.com/JuanenRac/HYDRA-UMC-BRIDGE-OPENPNP)** — sicherer High-Level-Koordinator für den Leiterplattenfluss von OpenPnP Pick-and-Place.
- **[HYDRA-UMC-BRIDGE-PRINTER3D](https://github.com/JuanenRac/HYDRA-UMC-BRIDGE-PRINTER3D)** — sichere Koordinationsschranke für Moonraker/Klipper-3D-Drucker, mit echten gesicherten Job-Befehlen.
- **[HYDRA-UMC-BRIDGE-ROS2](https://github.com/JuanenRac/HYDRA-UMC-BRIDGE-ROS2)** — Koordinator mit einem träge importierten rclpy-ROS-2-Transport (noch nicht gegen eine ROS-2-Installation ausgeführt).
- **[HYDRA-UMC-BRIDGE-UAV](https://github.com/JuanenRac/HYDRA-UMC-BRIDGE-UAV)** — Koordinationsschranke für kameraausgestattete UAVs, mit einem MAVLink-Befehlssender (nur gegen einen Emulator getestet).

*URTC-Werkzeugplattform*
- **[URTC](https://github.com/JuanenRac/URTC)** — Firmware für die physische Universal-Robot-Tool-Controller-Platine, 25+ Werkzeugprofile über CAN-Bus.
- **[URTC-FLASHER](https://github.com/JuanenRac/URTC-FLASHER)** — Desktop-GUI-Flash-Tool für URTC-Platinen, CAN-OTA plus Full-Chip-SWD/JTAG.
- **[URTC-TESTER](https://github.com/JuanenRac/URTC-TESTER)** — Desktop-Live-CAN-Bus-Diagnosetool für URTC-Platinen, ein Panel pro Werkzeugprofil.
- **[URTC-WEB-STUDIO](https://github.com/JuanenRac/URTC-WEB-STUDIO)** — browserbasierte Alternative zu URTC-TESTER über die Web-Serial-API, ohne lokale Installation.
- **[URTC-GATEWAY](https://github.com/JuanenRac/URTC-GATEWAY)** — Gateway vor dem CAN-Bus von URTC: Liste erlaubter Kennungen, Ratenbegrenzung und Sitzungsschlüssel; Software auf dem Computer getestet, noch nicht an einem echten Bus.

*Kognitiver KI-Knoten (Hailo-10)*
- **[HYDRA-UMC-COGNITIVE-NODE](https://github.com/JuanenRac/HYDRA-UMC-COGNITIVE-NODE)** — Integrationsknoten für die Hailo-10-Cognitive-Pipeline (LLM-/VLA-/Sprach-Orchestrierung).
- **[HYDRA-UMC-VLA-ENGINE](https://github.com/JuanenRac/HYDRA-UMC-VLA-ENGINE)** — echte Aktions-Token-Kodierung/-Dekodierung und Trajektoriengenerierung für ein Vision-Language-Action-Modell.
- **[HYDRA-UMC-VOICE-UI](https://github.com/JuanenRac/HYDRA-UMC-VOICE-UI)** — echtes Sprach-Frontend (VAD + Intent-Parser) mit einem begrenzten, bestätigungsgesicherten Watch-Relay.
- **[HYDRA-UMC-SEMANTIC-PLANNER](https://github.com/JuanenRac/HYDRA-UMC-SEMANTIC-PLANNER)** — echte regelbasierte Aufgabenzerlegung und semantische Fehlerbehebung über MCU-Fehlercodes.
- **[HYDRA-UMC-DOCS-QA](https://github.com/JuanenRac/HYDRA-UMC-DOCS-QA)** — echte, nur auf der Standardbibliothek basierende TF-IDF-Dokumentensuche über die eigenen Markdown-Dokumente dieses Ökosystems.
- **[HYDRA-UMC-LOCAL-TECHNICIAN](https://github.com/JuanenRac/HYDRA-UMC-LOCAL-TECHNICIAN)** — lokaler, richtlinien-gesteuerter KI-Wartungstechniker für das Ökosystem selbst - beobachtet, diagnostiziert und schlägt Korrekturen vor; die zwei höchsten Risikostufen sind absichtlich noch nicht implementiert.

*Orchestrierung & Schwarm*
- **[HYDRA-UMC-ORCHESTRATOR](https://github.com/JuanenRac/HYDRA-UMC-ORCHESTRATOR)** — Integrationsknoten mit einem echten gRPC/Protobuf-Health-Report-Vertrag und einer Missions-Zustandsmaschine.
- **[HYDRA-UMC-JOB-DISPATCHER](https://github.com/JuanenRac/HYDRA-UMC-JOB-DISPATCHER)** — echte prioritätsbasierte Job-Queue mit Deduplizierung, über eine echte HTTP-API.
- **[HYDRA-UMC-NODE-HEALING](https://github.com/JuanenRac/HYDRA-UMC-NODE-HEALING)** — echter gRPC-basierter Flotten-Health-Watchdog mit Retry/Backoff und Identitäts-Mismatch-Erkennung.
- **[HYDRA-UMC-PATH-PLANNER-3D](https://github.com/JuanenRac/HYDRA-UMC-PATH-PLANNER-3D)** — echter RRT-basierter 3D-Pfadplaner mit echter Hindernis-/Arbeitsraum-Kollisionsvalidierung.
- **[HYDRA-UMC-SWARM-SYNC](https://github.com/JuanenRac/HYDRA-UMC-SWARM-SYNC)** — echte CRDT-LWW-Element-Map-Zustandssynchronisation, eigenschaftsgetestet auf Multi-Zellen-Konvergenz.

*Digitaler Zwilling & Simulation*
- **[HYDRA-UMC-TWIN](https://github.com/JuanenRac/HYDRA-UMC-TWIN)** — Integrationsknoten für die Digital-Twin-Engine, mit einem echten Versionskompatibilitäts-Sync-Vertrag.
- **[HYDRA-UMC-HIL-BRIDGE](https://github.com/JuanenRac/HYDRA-UMC-HIL-BRIDGE)** — Hardware-in-the-Loop-Router mit einer Software-Kollisionsverriegelung zwischen Simulation und echter Hardware (ohne echte Hardware getestet).
- **[HYDRA-UMC-PHYSICS-REPLICA](https://github.com/JuanenRac/HYDRA-UMC-PHYSICS-REPLICA)** — echte Vorwärtskinematik und Gelenkgrenzenvalidierung über eine echte URDF-Teilmenge.
- **[HYDRA-UMC-SYNTHETIC-DATA-GEN](https://github.com/JuanenRac/HYDRA-UMC-SYNTHETIC-DATA-GEN)** — echter prozeduraler 2D-Szenengenerator mit YOLO/COCO-Annotationsexport.

*Daten & Analytik*
- **[HYDRA-UMC-DATALAKE](https://github.com/JuanenRac/HYDRA-UMC-DATALAKE)** — echter sqlite3-gestützter Zeitreihenspeicher mit einer echten Ingest-/Abfrage-HTTP-API.
- **[HYDRA-UMC-ANOMALY-DETECTOR](https://github.com/JuanenRac/HYDRA-UMC-ANOMALY-DETECTOR)** — echter FFT- + statistischer Basislinien-Anomaliedetektor mit Drift-Überwachung.
- **[HYDRA-UMC-PRODUCTION-REPORTS](https://github.com/JuanenRac/HYDRA-UMC-PRODUCTION-REPORTS)** — echte OEE-/Verfügbarkeitsberechnung über den DATALAKE-Verlauf, mit reproduzierbarem CSV-Export.
- **[HYDRA-UMC-TELEMETRY-COLLECTOR](https://github.com/JuanenRac/HYDRA-UMC-TELEMETRY-COLLECTOR)** — echte CAN/WebSocket-Ingestion-Pipeline in DATALAKE, mit Sequenz-Deduplizierung.

*Industrie-Gateway*
- **[HYDRA-UMC-GATEWAY-INDUSTRIAL](https://github.com/JuanenRac/HYDRA-UMC-GATEWAY-INDUSTRIAL)** — Integrationsknoten, der zu Industrieprotokollen weiterleitet, mit einer echten Befehls-Allowlist-/Backpressure-Schicht.
- **[HYDRA-UMC-OPCUA-SERVER](https://github.com/JuanenRac/HYDRA-UMC-OPCUA-SERVER)** — echter OPC-UA-Adressraum, verifiziert mit einer echten Binärprotokoll-Client-Session.
- **[HYDRA-UMC-MQTT-BROKER](https://github.com/JuanenRac/HYDRA-UMC-MQTT-BROKER)** — echter MQTT-Broker mit optionaler Pro-Client-Authentifizierung und Topic-ACLs.
- **[HYDRA-UMC-MTCONNECT-ADAPTER](https://github.com/JuanenRac/HYDRA-UMC-MTCONNECT-ADAPTER)** — echte MTConnect-`/probe`- und `/current`-XML-Endpunkte mit Degraded-Mode-Ausgabe.

*Ergänzende Tools & Ökosystembetrieb*
- **[HYDRA-UMC-DASHBOARD-AI](https://github.com/JuanenRac/HYDRA-UMC-DASHBOARD-AI)** — Smart-Summaries- und Anomaly-Highlighting-Panels über DATALAKE/ANOMALY-DETECTOR, mit einem ehrlichen statistischen Fallback.
- **[HYDRA-UMC-TOOL-CLI](https://github.com/JuanenRac/HYDRA-UMC-TOOL-CLI)** — Flotten-CLI mit einem echten, stabilen Exit-Code-Vertrag, ein echter Live-Client der eigenen API von HYDRA-UMC-SERVER.
- **[HYDRA-UMC-WATCH](https://github.com/JuanenRac/HYDRA-UMC-WATCH)** — WearOS-Begleit-App mit haptischen Alarmmustern und einem Sprach-Relay zum gekoppelten Telefon (noch nicht auf einer physischen Uhr ausgeführt).
- **[URTC-SMART-RACK](https://github.com/JuanenRac/URTC-SMART-RACK)** — Firmware für ein Platinenmontagegestell mit echter Werkzeug-ID-Dekodierung und Smart-Idle-Vorheizlogik.
- **[URTC-VISION-TOOL](https://github.com/JuanenRac/URTC-VISION-TOOL)** — Firmware plus ein echter Python-Vision-Begleiter für einen Thermal-/RGB-Inspektionswerkzeugkopf.
- **[HYDRA-UMC-UPDATER](https://github.com/JuanenRac/HYDRA-UMC-UPDATER)** — administratives Desktop-Tool, das jedes Repository in diesem Ökosystem entdeckt, klont und aktualisiert.
- **[HYDRA-UMC-OS-REBUILDER](https://github.com/JuanenRac/HYDRA-UMC-OS-REBUILDER)** — Windows/Linux-Desktop-Tool, das ein flashbereites CM5-Image baut, vorgeladen mit den aktuellsten Versionen des Ökosystems, mit Ersteinrichtungs-Konfiguration für WLAN/Benutzer/SSH im Stil von Raspberry Pi Imager.
- **[HYDRA-UMC-OPS-AGENT](https://github.com/JuanenRac/HYDRA-UMC-OPS-AGENT)** — Wartungsvorfall-Koordinator: eine Edge-Rolle mit niedrigem Privileg sammelt einen bereinigten Inventar-/Gesundheits-Snapshot, eine Control-Plane-Rolle rendert ihn schreibgeschützt und bittet einen KI-Anbieter um einen Diagnosevorschlag - wendet nie einen Patch an und stellt nie etwas bereit.
- **[HYDRA-UMC-DEV-SERVER](https://github.com/JuanenRac/HYDRA-UMC-DEV-SERVER)** — reproduzierbarer Entwicklungshost (Raspberry Pi 5 / CM5), der den Quellcode des Ökosystems vorhält und begrenzte Build-/Test-Aufgaben über eine dauerhafte Warteschlange ausführt; eine dedizierte Entwicklerrolle, ausdrücklich kein operativer CM5.

## 📚 Dokumentation

Hier steht mehr:

* [Sicherheitsgrundlage des Ökosystems](https://github.com/JuanenRac/HYDRA-UMC-DOCS/blob/main/docs/SECURITY_BASELINE.md)
* [Bedrohungsmodell des Ökosystems](https://github.com/JuanenRac/HYDRA-UMC-DOCS/blob/main/docs/THREAT_MODEL.md)
* [Änderungsprotokoll dieses Repositorys](CHANGELOG.md)
* [Lizenz dieses Repositorys](LICENSE.md)

## 🤝 Mitwirken und Community

* Führe vor einem Pull Request `HYDRA_UMC_CI=1 py -3 tools/ci_validate.py` (oder `HYDRA_UMC_CI=1 python3 tools/ci_validate.py`) aus: Es muss `CI_VALIDATION=PASS` ausgeben. Führe dafür nicht `build.sh` oder `build.bat` aus; Bauen ist keine Prüfung.
* Die acht READMEs entstehen aus einer einzigen Quelle in HYDRA-UMC-DOCS; bearbeite sie nicht von Hand. Ändere die Quelle und schreibe sie mit `tools/make_readmes.py` neu.
* Behaupte in einer README nichts, was nicht gelaufen ist: Schreibe „simuliert“ oder „nicht auf Hardware erprobt“, wo das stimmt.
* Siehe [CONTRIBUTING.md](CONTRIBUTING.md), den [Verhaltenskodex](CODE_OF_CONDUCT.md), [SECURITY.md](SECURITY.md) und [SUPPORT.md](SUPPORT.md).

## 👤 AUTOR

**JuanenRac (Electro Hobby 3D)** · electrohobby3d@gmail.com

## 📜 LIZENZ

GPL-3.0-or-later - [LICENSE](LICENSE).
