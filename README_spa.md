<!-- =============================================================================
HYDRA-UMC-SAFETY-ZONES - Safety zones and E-STOP requests for the Vision AI Node
Copyright (C) JuanenRac (Electro Hobby 3D) <electrohobby3d@gmail.com>
GPL-3.0-or-later - see LICENSE
============================================================================= -->

<p align="center">
  <img src="images/HYDRA_UMC_BANNER.svg" alt="HYDRA-UMC-SAFETY-ZONES banner" width="100%">
</p>

# 🛑 HYDRA-UMC-SAFETY-ZONES

<p align="center"><a href="README.md">🇺🇸 English</a> | 🇪🇸 <b>Español</b> | <a href="README_fra.md">🇫🇷 Français</a> | <a href="README_ita.md">🇮🇹 Italiano</a> | <a href="README_deu.md">🇩🇪 Deutsch</a> | <a href="README_zho.md">🇨🇳 简体中文</a> | <a href="README_jpn.md">🇯🇵 日本語</a> | <a href="README_por.md">🇵🇹 Português</a></p>

### 🚨 Lógica de invasión de zona y solicitud de E-STOP (v0: sin detector ni E-STOP físico todavía)

<p align="center">
  <img src="https://img.shields.io/badge/License-GPL%203.0--or--later-blue.svg" alt="GPL 3.0 or later">
  <img src="https://img.shields.io/badge/Safety-ISO%2013849--1%20aspirational-red.svg" alt="Safety">
  <img src="https://img.shields.io/badge/Stage-Functional%20v0-yellow.svg" alt="Stage">
  <img src="https://img.shields.io/badge/Tests-1448%20passing-2ea44f.svg" alt="Tests">
  <img src="https://img.shields.io/badge/Version-0.3.0-0f6cbd.svg" alt="Version">
  <img src="https://img.shields.io/badge/Maturity-functional-0F6CBD.svg" alt="Maturity">
</p>

---

> **Estado de seguridad física y de ciberseguridad:** este ecosistema no es un sistema de seguridad certificado. Todavía no existe una ruta de E-STOP por hardware, ni límites ni enclavamientos aplicados por el firmware; los comandos de movimiento solo han movido máquinas reales en una impresora 3D y en una máquina de pick and place (no en una CNC ni en un láser), y ninguna parada de aquí es una función de seguridad; las imágenes de firmware se comprueban con CRC-32 y una firma Ed25519, y una compilación de versión rechaza las claves de desarrollo publicadas (los cargadores de URTC detrás del relé ya no usan una clave compartida: la placa principal verifica un registro Ed25519 contra una tabla de claves públicas, y una placa de expansión instala una imagen solo cuando la placa principal le ha confirmado esa imagen exacta); TLS y TLS mutuo son opcionales y están desactivados por defecto; aún no se ha poblado ni probado ninguna placa propia. Lee la [línea base de seguridad](https://github.com/JuanenRac/HYDRA-UMC-DOCS/blob/main/docs/SECURITY_BASELINE.md) y el [modelo de amenazas](https://github.com/JuanenRac/HYDRA-UMC-DOCS/blob/main/docs/THREAT_MODEL.md) antes de fiarte de cualquier afirmación de aquí para la seguridad de una persona.

---

## 📋 De un vistazo

| | |
|---|---|
| Versión | `0.3.0` |
| Madurez | Funcional |
| Tests | 1448 (`python -m pytest -q tests`) |
| Tecnología | Python / 3D vision / Hailo-8 |
| Destino | La Raspberry Pi CM5 de una celda HYDRA-UMC |
| En hardware real | Solo simulado: probado con emuladores, dobles de prueba o simuladores; no consta ninguna ejecución en hardware real para esta versión |

**Ir a:** [Resumen](#-resumen) · [Arquitectura](#-arquitectura) · [Seguridad y protección](#-seguridad-y-protección) · [Interfaces](#-interfaces) · [Configuración](#-configuración) · [Inicio rápido](#-inicio-rápido) · [Pruebas](#-pruebas) · [Resolución de problemas](#-resolución-de-problemas) · [Estructura del repositorio](#-estructura-del-repositorio) · [Proyectos relacionados](#-proyectos-relacionados)

## 🚦 Estado del proyecto

Cada línea es una parte de este repositorio y la luz dice hasta dónde llega hoy. Se escribe con lo que el repositorio puede demostrar (pruebas, compilaciones, ejecuciones), no con lo previsto.

🟢 Hecho y verificado · 🟡 Funciona, con límites conocidos · 🟠 Hecho a medias o sin verificar · 🔴 Sin hacer o sin funcionar

| Área | Estado | Qué significa aquí |
|---|---|---|
| Software | 🟡 | Funciona para su propósito principal; la comprobación de honestidad de este README lista lo que aún falta |
| Pruebas | 🟢 | 1448 pruebas automáticas, ejecutadas en cada cambio |
| Hardware real | 🟠 | Solo simulado: probado con emuladores, dobles de prueba o simuladores; no consta ninguna ejecución en hardware real para esta versión |
| Interfaz y protocolos | 🟡 | Las rutas o los mensajes que ofrece están documentados y probados con un cliente; aún no los han usado todos los clientes |
| Integración | 🟠 | Sus mensajes y rutas se comprueban contra los contratos compartidos del SDK; no ha funcionado junto con el equipo real |
| Seguridad | 🟡 | El control de acceso, los límites de entrada o las firmas están implementados y probados en un ordenador; nadie ajeno al proyecto los ha revisado |
| Despliegue | 🟡 | Instalado como servicio en el banco de pruebas de la CM5 con su instalador y su unidad; se reinicia en cada actualización |
| Operación | 🟡 | Expone /metrics en el formato de texto de Prometheus con un resumen de salud; todavía no está conectado a un panel de supervisión |
| Actualizaciones | 🟡 | Se actualiza con HYDRA-UMC-UPDATER (trenes firmados, copias de seguridad y reversión probadas en un ordenador) |
| Parada y seguridad | 🟠 | El camino de parada y sus límites están implementados y probados con simuladores; nunca han funcionado en una máquina real, y esto no es un sistema de seguridad certificado |
| Documentación | 🟢 | README en ocho idiomas, comprobado contra el manifiesto en cada cambio |

## 🎯 Resumen

**HYDRA-UMC-SAFETY-ZONES** está pensado para ser el subsistema de seguridad crítico de la familia Vision AI Node. Su trabajo previsto es proyectar volúmenes 3D virtuales alrededor de los robots y monitorizar el espacio de trabajo en busca de intrusiones humanas u objetos extraños, usando segmentación espacial de alta velocidad de la NPU Hailo-8 (prevista: esa canalización todavía no existe) para detectar brechas en zonas "Warning" y "Danger" definidas.

Este es uno de los 4 hijos de **[HYDRA-UMC-VISION-NODE](https://github.com/JuanenRac/HYDRA-UMC-VISION-NODE)**, el padre de integración de la familia, y su entrada de percepción se construye sobre modelos compilados por su hermano **[HYDRA-UMC-DETECTION-HEF](https://github.com/JuanenRac/HYDRA-UMC-DETECTION-HEF)**.

### Puntos Clave

* 🚦 **Zonas Multinivel (v0):** definiciones reales de `Zone`/`ZoneLevel` (Warning/Danger) sobre volúmenes 3D alineados con los ejes, y comprobación real de brechas (`check_breaches`) entre un conjunto de zonas y un conjunto de posiciones de objetos detectados.
* 🛑 **Solicitud de E-STOP (v0, no lo dispara):** todo objeto cuya peor brecha sea Danger produce un `EStopRequest` real, entregado a un `EStopRequester` - ver el límite de diseño abajo para el porqué de que nada aquí dispare jamás la parada física por sí mismo.
* 🔒 **Aplicación de frescura de calibración (v0):** todo conjunto de zonas lleva una `calibration` opcional (versión, fuente, fecha de calibración, edad máxima en días). `evaluate_safety()` la comprueba **antes** de ejecutar cualquier lógica de brechas - un conjunto de zonas sin ninguna calibración, uno más viejo que su propio `max_age_days` declarado, o uno fechado en el futuro, siempre resuelve a `INHIBITED`, nunca cae en un `READY` silencioso solo porque ningún objeto detectado está cerca de una zona.
* 👁️ **Aplicación de salud del observador (v0):** `evaluate_safety()` también acepta un estado `observation` opcional (activo/inactivo, última hora de observación, error propio) - ver [`docs/CLI_REFERENCE.md`](docs/CLI_REFERENCE.md). Ninguna evidencia de observación en absoluto, un observador desactivado, un error informado por el observador, o una observación caducada, todos resuelven a `INHIBITED` antes de que se ejecute cualquier lógica de brechas - exactamente igual que una calibración ausente: un detector caído o un arranque reciente nunca deben leerse silenciosamente como "confirmado despejado" solo porque no se informó ningún objeto.
* 🎥 **Posiciones desde las cámaras, solo en simulación (cambio de comportamiento en `observe`):** la fuente debe decir de dónde salen sus datos (`evidence`: `camera` o `simulator`); sin ello, o con una fuente simulada sin `--accept-simulated-feed` (solo bancos de pruebas), la celda queda inhibida. HYDRA-UMC-VISION-NODE tiene un productor simulado de posiciones de personas, apagado por defecto: ver [`docs/OBSERVER.md`](docs/OBSERVER.md). No se ha usado ninguna cámara real; no es una función de seguridad certificada y no sustituye a ninguna parada física.
* 🧮 **Salvaguarda de coordenadas finitas (v0):** `config.py` rechaza cualquier `x`/`y`/`z` `NaN`/`Infinity`/`-Infinity` en un fichero de zonas o detecciones *antes* de que `evaluate_safety()` se ejecute, resolviendo directo a `INHIBITED` (salida `3`) en vez de evaluar un límite con una coordenada que no puede representar un punto real.
* 🧱 **Ningún NaN apaga una zona, ni en la librería ni en el borde:** `Point3D` rechaza coordenadas no finitas (una esquina NaN hacía que `contains()` fuese siempre falso: una zona que nunca salta), `AABB.expanded()` y `velocity_margin_m()` rechazan un margen o una velocidad NaN o infinitos (una velocidad NaN construía una caja de NaN alrededor de cada zona) y un `DetectedObject` no puede tener una posición NaN. *(implementado)*
* 🧍 **Los objetos tienen extensión:** `DetectedObject.radius_m` (JSON `radiusM`, por defecto 0) convierte un objeto en una esfera: infringe toda zona que la esfera toque, así que una persona cuyo centro está fuera de una zona pero cuyo brazo entra en ella es una infracción (`AABB.intersects_sphere`, inclusivo como `contains()`; radio 0 es exactamente el comportamiento puntual de antes). *(implementado)*
* 🌐 **API JSON/HTTP (v0.0.7):** el subcomando `serve` expone la misma lógica exacta de `check` (`evaluate_safety()`/`check_breaches()`/`request_estop_for()`) sobre un `http.server` de la stdlib (`POST /check`, `GET /stats`) para clientes que no son la CLI - solo loopback por defecto, igual que la unidad `systemd/hydra-umc-safety-zones.service`. Ver [`docs/CLI_REFERENCE.md`](docs/CLI_REFERENCE.md) para cada comando, flag y código de salida real.
* 📏 **Envolventes de seguridad proporcionales a la velocidad (v0.1.0, primera versión acotada):** `POST /check` acepta un `toolVelocityMps` opcional (velocidad real del cabezal/herramienta, metros/segundo) - el volumen estático de cada zona crece entonces con un margen lineal en esa velocidad (`AABB.expanded()`), limitado a un máximo fijo. El volumen estático configurado es siempre el suelo incondicional: una velocidad omitida o cero deja cada zona byte a byte sin cambios, y el escalado solo puede agrandar una zona, nunca reducirla.
* 📐 **Modelo opcional de distancia de separación ISO 13855 / ISO 13857:** un fichero de zonas puede declarar `"separation": {"approach_speed_mps": K, "total_stop_time_s": T, "intrusion_distance_m": C}` (y, opcionalmente, `tool_deceleration_mps2`). Las zonas crecen entonces `S = K·T + C` más la distancia que la herramienta aún recorre mientras la máquina se detiene (`v·T`, y `v²/2a` si se da la deceleración), con tope de 10 m. Cada cifra sale de la evaluación de riesgos de la propia célula; no se supone nada. El margen lineal queda como suelo conservador, así que el modelo solo puede agrandar una zona, y con un modelo las zonas crecen aunque no se envíe velocidad. K, T y C no tienen valor por defecto y se pueden dar por zona: una zona sin ellos se declara `not_evaluated` (nunca se calcula con una cifra inventada) junto a `evaluated_safe` y `evaluated_unsafe`, en `POST /check` y `GET /state`, y `separation_required` lo convierte en INHIBITED; `S = K·T + C` es orientativa, no una certificación. *(implementado, desactivado salvo que se declare)*
* 🔐 **El servidor puede tener sus propias reglas (v0):** `serve --zones-file PATH` fija las zonas y la calibración en el servidor (una petición que envía sus propias zonas se rechaza y cada veredicto lleva el `configSha256` del fichero); `--max-observation-age-seconds` y `--max-calibration-age-days` limitan cuánto tiempo puede afirmar una petición que su evidencia sigue siendo válida; `--token` / `SAFETY_ZONES_TOKEN` hace que `POST /check` exija un token bearer; un cliente que anuncia un cuerpo y no envía nada se descarta a los 10 s. Sin `--zones-file`, quien alcance el puerto decide las zonas, así que mantenlo en loopback o tras un token. NaN e Infinity se rechazan en toda entrada JSON, se rechaza una hora sin zona horaria, no se acepta una celda sin zonas, y todo lo que la CLI no pueda leer es `INHIBITED` (salida `3`), nunca salida `1`. *(implementado)*
* 📐 **Oclusión Dinámica (previsto):** enmascarar automáticamente la propia estructura del robot de los disparos de seguridad, para que el robot no se "detecte a sí mismo" como intrusión.
* 🔍 **Detección de Objetos Extraños (previsto):** identificar herramientas o residuos dejados en el espacio de trabajo.
* 🎥 **Mapeo real de ocupación 3D desde Hailo-8 (previsto):** el subcomando `check` de v0 toma posiciones de objetos detectados desde un fichero JSON precisamente porque el pipeline real de segmentación espacial de Hailo-8 que las produciría todavía no existe en este entorno - ver "Comprobación de honestidad" abajo.
* 🧩 **Por qué existe como proyecto separado:** la lógica de seguridad tiene una barra de verificación distinta al resto de la percepción - aislarla en su propio servicio permite probarla, auditarla y eventualmente certificarla (ver el badge ISO 13849-1 arriba, aspiracional en esta etapa) de forma independiente de cambios en el pipeline de cámara o la compilación de modelos en otras partes de la familia.
* 🔏 **Veredictos firmados y una petición de paro por CAN (ambos opcionales):** con `--state-key-file` cada veredicto lleva `sdkSafetyStateSignature` (HMAC-SHA256 sobre el estado, un contador que solo sube y el id de clave), y `effective_state` lee como `INHIBITED` todo lo que no esté firmado, sea falso, antiguo o repetido; con `--can-estop-config` un veredicto de peligro envía un TRIP con el identificador 0x001 de un bus CAN con python-can, la trama de paro que HYDRA-UMC define para toda la pila (motivo: zona de seguridad; con época y número de secuencia). Las tramas anteriores de este servicio, con un byte de control y un latido que sale solo mientras el último veredicto es READY, quedan como vía secundaria con `"protocol": "legacy"`. Probado solo con un bus simulado.
* 🔑 **Ed25519 como opción para los veredictos firmados (apagado por defecto, HMAC sigue siendo el defecto):** `serve --state-signing-alg ed25519 --state-key-file KEY.pem` firma con una clave privada guardada fuera del repositorio y nunca impresa (`state-keygen` crea el par sin sobrescribir nada), de modo que el consumidor solo tiene la clave pública y no puede firmar; `signing.verify` admite `expected_alg`, así que un veredicto firmado con el otro algoritmo, sin firma, alterado, antiguo o repetido es `INHIBITED`. Necesita el paquete `cryptography`.
* 🩺 **Un `GET /health` uniforme, cerrado por defecto:** `serve --health-open` (o `HYDRA_UMC_SAFETY_ZONES_HEALTH_OPEN=1`) hace que el servicio responda a `GET /health` con `{"status": "ok", "service": ..., "version": ...}`, el mismo cuerpo en todos los servicios de la familia; sin el interruptor la ruta responde `404` como una ruta que no existe. Quien no esté en loopback debe presentar el token bearer del servicio, y el cuerpo no contiene rutas, configuración ni secretos.
* 🪪 **La identidad de HYDRA-UMC-SERVER, desactivada por defecto:** `serve --identity-key-file FICHERO` (o `HYDRA_UMC_SAFETY_ZONES_IDENTITY_KEY_FILE=FICHERO`) hace que el servicio acepte el token firmado que el servidor emite al iniciar sesión, junto a su propio token: un visor puede leer pero no cambiar, y una petición sin credencial se rechaza incluso en loopback. Sin el interruptor no cambia nada.

**Un límite de diseño crítico, ya decidido y ahora reforzado en código:** este proyecto solo **detecta y solicita** un E-STOP - nunca dispara la señal física de parada él mismo. Por defecto el requester es `NullEStopRequester` (`estop.py`), que registra lo que habría enviado sin transmitir nada; una configuración CAN opcional (`--can-estop-config`, apagada por defecto) usa en su lugar un requester que envía la trama de parada, nunca probado en un bus real. Cortar la energía real del motor por CAN es responsabilidad de [HYDRA-UMC](https://github.com/JuanenRac/HYDRA-UMC) (el firmware), en hardware construido para ese rol. Mantener el límite ahí significa que un fallo en este servicio Python puede fallar en *solicitar* una parada, pero nunca puede *impedir* que el firmware la aplique de forma independiente. El lado del firmware de esa trama está escrito y probado solo en un PC: esta defensa en profundidad nunca ha corrido en una placa.

**Comprobación de honestidad - qué funciona hoy de verdad:** el entry point real (`src/hydra_umc_safety_zones/main.py`) sigue imprimiendo identidad/versión/rol en una llamada sin argumentos, pero ahora también tiene un subcomando real `check --zones RUTA --detections RUTA [--observation RUTA]`: carga un conjunto de zonas (zonas + metadatos de calibración opcionales), posiciones de objetos detectados y un estado de observación opcional desde JSON, comprueba primero la frescura de la calibración, luego la salud del observador (ningún estado de observación en absoluto, un observador desactivado/con error/caducado resuelven todos a `INHIBITED` exactamente igual que una calibración ausente), luego ejecuta comprobación real de brechas, solicita E-STOPs para cada brecha Danger, y sale con 0 (Ready) / 1 (Warning) / 2 (Danger, E-STOP solicitado) / 3 (Inhibited - calibración ausente/caducada, u observador ausente/desactivado/caducado/con error) según el resultado. Lo que de verdad todavía no es real: la segmentación espacial de Hailo-8 que produciría esas posiciones de objetos detectados en hardware real, el enmascarado de auto-oclusión, el proceso observador real cuya vitalidad informa `--observation`, y cualquier transporte CAN real para la solicitud de E-STOP. Ver [`CHANGELOG.md`](CHANGELOG.md) para lo entregado exactamente hasta ahora, y "Estado Actual y Próximos Pasos" más abajo para lo que sigue abierto.

## 🧩 Papel en HYDRA-UMC

**HYDRA-UMC-SAFETY-ZONES** es el subsistema de seguridad de la familia Vision AI Node: comprueba las posiciones de los objetos detectados contra volúmenes de aviso y de peligro alrededor de los robots y responde READY, WARNING, DANGER o INHIBITED. Solo solicita una parada de emergencia; la parada física sigue estando en el hardware del controlador.

> **Plataforma:** donde este README dice CM5, se refiere al banco piloto que funciona hoy; la plataforma objetivo de HYDRA-UMC es una NVIDIA Jetson Orin NX de 16 GB, un diseño que no se ha construido ni probado.

## 🏛️ Arquitectura

<p align="center">
  <img src="images/architecture.svg" alt="HYDRA-UMC-SAFETY-ZONES architecture" width="100%">
</p>

<details>
<summary>Versión en texto del diagrama (Mermaid)</summary>

```mermaid
flowchart TB
    DET["Detección de Objetos (Hailo-8) - previsto"] --> SEG["Segmentación Espacial - previsto"]
    SEG --> MAP["Mapa de Ocupación 3D - previsto"]
    MAP --> CAL{"¿Calibración Fresca? - real v0"}
    CAL -- No --> INHIBIT["INHIBITED - real v0 (fallo seguro)"]
    CAL -- Sí --> OBS{"¿Observador Activo y Fresco? - real v0"}
    OBS -- No --> INHIBIT
    OBS -- Sí --> ZONE{"Comprobación de Zona - real v0"}
    ZONE -- Warning --> SLOW["Comando de Reducción de Velocidad - previsto"]
    ZONE -- Danger --> STOP["Solicitud CAN de E-STOP - real v0 (solo solicitud)"]
    SLOW --> CAN["Bus CAN de HYDRA - previsto"]
    STOP --> CAN
```

</details>

### FLUJO DE LÓGICA DE SEGURIDAD PREVISTO

El diagrama de abajo es el flujo de datos objetivo hacia el que se construye este proyecto. `CAL` (comprobación de calibración), `OBS` (comprobación de salud del observador), `ZONE` (Comprobación de Zona) y el reparto Warning/Danger que sigue son reales hoy, impulsados por `evaluate_safety()` (que envuelve a `check_breaches()`/`request_estop_for()`), dadas posiciones de objetos detectados desde un fichero JSON. Todo lo anterior a `CAL`/`OBS`/`ZONE` (el pipeline real de Hailo-8, y el proceso observador real cuya vitalidad comprueba `OBS`) y posterior a `STOP` (el transporte CAN real) sigue siendo trabajo futuro.

### INFORMACIÓN TÉCNICA AVANZADA

### El límite detectar-vs-aplicar, y por qué importa aquí especialmente

De todo lo que hay en este README, esta es la única decisión de diseño que no es solo un detalle de implementación: este servicio está pensado para *decidir* que hace falta una parada y *solicitarla* por CAN, pero el corte físico y real de energía del motor ocurre en hardware dentro de [HYDRA-UMC](https://github.com/JuanenRac/HYDRA-UMC) construido y certificado para ese rol. Es una decisión deliberada de defensa en profundidad - un fallo de software aquí (un crash, un cuelgue, un fotograma malo) degrada a "no se envían nuevas solicitudes de parada", no a "el hardware de seguridad existente del robot deja de funcionar".

### Por qué no hay `hardware/`, `firmware/`, `os/` ni `models/` aquí

CM5 + Hailo-8 es hardware ya existente sin placa propia que diseñar, así que - como el resto de la familia Vision AI Node - no existe carpeta `hardware/`/`firmware/` aquí. `os/` (la imagen HydraOS compartida) y `models/` (los `.hef` compilados realmente servidos a la NPU) viven solo en el padre de integración, [HYDRA-UMC-VISION-NODE](https://github.com/JuanenRac/HYDRA-UMC-VISION-NODE), porque es el que posee la imagen del host CM5 y el handle del dispositivo Hailo-8.

### Decisiones de diseño ya tomadas

* **La versión se lee de los metadatos del paquete instalado, no está fija en el código** - `main.py` llama a `importlib.metadata.version("hydra-umc-safety-zones")` en vez de una segunda cadena `__version__`, así `bump_version.py` solo tiene un lugar que editar.
* **El bump cuentakilómetros solo toca `PATCH`/`MINOR` automáticamente** - `bump_version.py` acarrea `PATCH` a `MINOR` al pasar de 9 y `MINOR` a `MAJOR` al pasar de 9, pero nunca incrementa `MAJOR` por sí mismo; misma convención que `HYDRA-UMC-EDITOR-URDF/bump_version.py` y `HYDRA-UMC-SUITE/bump_version.py`.
* **Zonas AABB, no mallas ni envolventes convexas** - el volumen más simple que aún permite que `check_breaches()` sea exacto y rápido; un perímetro real muy a menudo se parece a una caja en la práctica, y una forma más rica se puede añadir más adelante detrás de la misma interfaz `Zone`/`AABB.contains()` sin tocar `breach.py` ni `estop.py`.
* **El contenedor de la frontera de zona es inclusivo, no exclusivo** - `AABB.contains()` trata un punto exactamente en el borde como dentro. Para un perímetro de seguridad, esa es la dirección conservadora en la que equivocarse: solo puede causar un reporte de brecha más temprano, nunca uno perdido.
* **`NullEStopRequester` es el requester mientras no se dé una configuración CAN** - por defecto registra y no envía nada; los requesters CAN de `can_estop.py` y `hydra_estop.py` son opcionales, apagados por defecto y nunca probados en un bus real (ver «Un límite de diseño crítico» arriba).
* **Zonas y detecciones son JSON plano, no YAML** - la lista de dependencias de `pyproject.toml` sigue siendo `[]`; `json` es de la librería estándar, `pyyaml` es trabajo futuro real una vez exista una herramienta de autoría de zonas que merezca la pena serializar.
* **La calibración se comprueba antes de ejecutar cualquier lógica de brechas, nunca después** - `evaluate_safety()` devuelve `INHIBITED` en el momento en que la calibración está ausente o caducada, antes de siquiera llamar a `check_breaches()`. Esto es deliberado: una calibración caducada significa que la propia geometría de zona no es de fiar, así que el resultado de ejecutar comprobaciones de brecha contra ella sería igualmente sin sentido - comprobar la calibración primero también significa que una calibración caducada siempre gana sobre lo que de otro modo parecería una brecha Danger real, no al revés.
* **Una clave `"calibration"` ausente carga con éxito, solo significa `INHIBITED`** - `load_zone_set()` nunca lanza un error solo porque un fichero de zonas sea anterior a esta funcionalidad o se haya escrito a mano sin metadatos de calibración; falla de forma segura por diseño en el momento de evaluar, no al cargar.
* **`--observation`/`"observation"` es opcional a nivel de interfaz, no a nivel de seguridad** - un llamante que nunca lo pasa obtiene un `INHIBITED` honesto cada vez, nunca un fallo y nunca un `READY` silencioso; esto mantiene la capa de parsing retrocompatible para llamantes aún no actualizados, mientras cierra la brecha real donde una lista `objects` vacía era indistinguible de un observador real y activo confirmando la celda despejada.

## 🖼️ Capturas de pantalla

Capturadas en un banco de pruebas con datos de ejemplo inventados y sin ninguna instalación real detrás.

<p align="center">
  <img src="images/screenshots/check.png" alt="Comprobación de zonas" width="100%">
</p>

<p align="center"><em>`check` con un objeto dentro de la zona de peligro, y la misma comprobación rechazada porque las zonas no tienen calibración.</em></p>

## 🔒 Seguridad y protección

| Amenaza | Defensa | Dónde |
|---|---|---|
| Una calibración caducada o ausente deja una zona callada sin avisar | `evaluate_safety()` comprueba la calibración antes de cualquier lógica de invasión y responde INHIBITED si falta o es demasiado antigua | `calibration.py`, `safety_state.py` |
| Un observador apagado o mudo hace que una escena vacía parezca segura | Sin prueba de que un observador esté activo y reciente la respuesta es INHIBITED, nunca READY | `observation.py` |
| Un NaN o un número infinito crea una zona que nunca salta | `Point3D` y el cargador de JSON rechazan números no finitos; la línea de comandos termina con código de salida 3 e INHIBITED | `geometry.py`, `config.py` |
| Un cliente que afloja el perímetro enviando sus propias zonas | Con `--zones-file` el servidor guarda las zonas y rechaza una petición que traiga las suyas; un token Bearer (`SAFETY_ZONES_TOKEN`) se compara en tiempo constante, los cuerpos se cortan a 1 MiB y se atienden 32 conexiones a la vez | `api.py`, `main.py` |

**Lo que nunca hace:** activar la parada física ni dar READY por suposición.

## 🔌 Interfaces

`serve --decision-log FICHERO` (o `SAFETY_ZONES_DECISION_LOG`; `-` para la salida de error) escribe una línea JSON por cada veredicto de `POST /check` con la hora, el estado, el motivo, el hash de la configuración y el número de infracciones y peticiones de parada. Está apagado salvo que se indique, y un registro que no se pueda escribir nunca cambia el veredicto.

`GET /state` (el mismo token que `POST /check`) devuelve el último veredicto como SafetyState del SDK con la hora en que se dio, o `404` antes del primero; un consumidor como el servicio de visual servoing lo lee en lugar de fiarse de lo que diga quien llama. Se guarda solo en memoria.

**Formas de zona (opcional).** Un fichero de zonas con `"geometry": {"shapes": true}` puede usar zonas de forma `obb` (caja orientada), `cylinder` (vertical) y `capsule` junto a las cajas. Están desactivadas por defecto: un fichero que nombra una sin el interruptor se rechaza, y los ficheros de cajas se comportan exactamente como antes. Cada forma sobreestima la zona y nunca la subestima, y `"mode": "bounding"` sustituye cada forma por la caja que la contiene. Nada de esto se ha probado con un robot real, y no sabe dónde está el robot, así que una cápsula sobre un eslabón de un brazo es una zona fija. Véase `docs/GEOMETRY.md`.

**Modo con estado (opcional).** `serve --stateful` (o `SAFETY_ZONES_STATEFUL=1`, o `"stateful": {"enabled": true}` en el fichero de zonas) añade `POST /heartbeat`, donde el observador demuestra que está vivo: cada latido cuenta unos segundos según el reloj del servicio, sea cual sea la hora que escriba el observador, y una petición ya no puede traer su propia observación. `GET /events` envía el estado como Server-Sent Events cuando cambia y publica INHIBITED por sí mismo cuando caduca un veredicto o el latido; un consumidor debe tratar el silencio como no seguro. Vive solo en memoria, no publica nada en MQTT y no se ha probado con un observador real. Desactivado por defecto, las dos rutas no existen. Véase `docs/STATEFUL.md`.

**Cuerpo del robot (opcional).** Con `"geometry": {"robot_body": true}` en el fichero de zonas, `POST /check` (y `check --body FICHERO`) acepta un `robotBody`: los dos extremos de cada segmento del robot, tal como los colocó la cinemática directa, y un radio que la instalación declara para cada segmento (no hay valor por defecto). El servicio construye las cápsulas en el sistema de referencia de las zonas y las compara con las zonas, con los mismos márgenes de velocidad y de separación que un objeto detectado, sobreestimando siempre: cada segmento se trocea en esferas que lo contienen y un arnés con semilla fija comprueba que una zona alrededor de cualquier punto de la cápsula es una invasión. Está apagado por defecto: entonces una petición que trae un cuerpo se rechaza con `400` e INHIBITED (nunca se ignora), un cuerpo mal formado rechaza toda la petición y `required` hace que una petición sin cuerpo sea INHIBITED. `body-from-fk` convierte la salida de `hydra-umc-physics-replica fk --json` y un fichero que nombra los segmentos en el cuerpo; este servicio nunca ejecuta ese programa. Nada de esto se ha probado con un robot real y no es una función de seguridad certificada. Véase `docs/ROBOT_BODY.md`.

**Alarma de A.R.M.O.R. (opcional).** `"armorAlarm": {"enabled": true}` en el fichero de zonas hace que el servicio lea `armor/alarm/<node_id>/state` de un broker MQTT (`pip install "hydra-umc-safety-zones[mqtt]"`) y convierta cada mensaje en un SafetyState del SDK con una tabla que fijas tú. Una alarma sonando, un panel que ha dejado de hablar y un mensaje corrupto **inhiben los arranques nuevos** (el veredicto es INHIBITED, se muestra en `armorAlarm` y en `GET /armor-alarm`) y nunca paran una máquina en marcha, ni siquiera el latido seguro; la inhibición solo se levanta cuando el panel dice que no hay alarma y pasa un tiempo configurable. SAFE_STOP solo es posible con `safeStop` activado, y viene apagado. El estado debe ir firmado por A.R.M.O.R. (`requireSignature`, activo por defecto, con la clave en un fichero fuera del repositorio): un estado sin firma o con firma incorrecta se rechaza, se cuenta y se audita, y nunca puede levantar una inhibición. Apagado por defecto; no se ha probado con una alarma real. Véase `docs/ARMOR_ALARM.md`.

**El fichero de estado de la celda (opcional).** Un fichero de zonas con `"cellState": {"enabled": true}` hace que el servicio escriba el fichero que los bridges del láser, del CNC y de la impresora 3D leen como estado de la celda (`[cell_state] source = "file"`): `READY` solo mientras el último veredicto es `READY` y reciente y no hay ninguna retención en vigor, `INHIBITED` antes del primer veredicto o cuando dejan de llegar veredictos, `SAFE_STOP` en una parada limpia, y un fichero que ya no se refresca (el servicio murió) los bridges lo leen como `SAFE_STOP`. Está desactivado por defecto; la ruta y las edades están en el fichero de zonas. Véase `docs/CELL_STATE.md`. No probado con un bridge real.

## ⚙️ Configuración

El servicio HTTP se configura con opciones; dos de ellas pueden venir también del entorno.

| Variable | Por defecto | Qué fija |
|---|---|---|
| `--addr` | `127.0.0.1` | dirección en la que escucha la API |
| `--port` | `8108` | puerto de la API |
| `--zones-file` / `SAFETY_ZONES_FILE` | ninguno | zonas y calibración que el servidor mantiene fijas (la unidad lee `/etc/hydra-umc-safety-zones/zones.json`) |
| `--token` / `SAFETY_ZONES_TOKEN` | ninguno | token Bearer que exige POST /check |
| `--max-observation-age-seconds` | ninguno | tope para la antigüedad que una petición puede declarar para su observación |
| `--max-calibration-age-days` | ninguno | tope para la antigüedad máxima de la calibración en días |

## 🚀 Inicio rápido

Requiere Python 3.10 o superior.

```bash
./build.sh  # Linux, macOS (build.bat on Windows)
./run.sh
./run.sh check --zones zones.json --detections detections.json --observation observation.json
./run.sh serve --zones-file zones.json --port 8108
```

## 🧪 Pruebas

1448 pruebas automáticas se ejecutan con `python -m pytest -q tests`. No necesitan hardware ni nada fuera de esta máquina.

El CI ejecuta `HYDRA_UMC_CI=1 python tools/ci_validate.py`, que comprueba el manifiesto, los documentos, los ocho README y las imágenes.

## 🏗️ Compilación y publicación

### Requisitos previos

* **Python 3.10 o superior** en el `PATH` (los scripts prueban `python3` y luego `python`).
* No hace falta todavía ninguna dependencia de runtime de seguridad/visión - **cero dependencias de terceros en tiempo de ejecución** en esta etapa (`dependencies = []` en `pyproject.toml`); `pytest` es un extra solo de desarrollo usado exclusivamente para la suite de tests real.
* Unas pocas decenas de MB de espacio en disco para un entorno virtual local en `.venv/`.

### Paso a paso

```bash
# Linux / macOS
./build.sh
```

1. **Lectura de la versión** - lee e imprime la versión del proyecto; compilar nunca la cambia (solo `python tools/hydra_project_tool.py bump` la sube).
2. **Entorno virtual** - crea `.venv/` si falta; lo reutiliza si ya existe.
3. **Instalación editable (con extras dev)** - `pip install -e ".[dev]"` para que los cambios en `src/` tengan efecto inmediato, instala `pytest`, y registra el entry point de consola `hydra-umc-safety-zones`.
4. **Compile-check** - `python -m compileall -q src` compila a bytecode cada archivo bajo `src/`.
5. **Suite de tests real** - `pytest tests/` ejecuta los 1448 tests.

`set -euo pipefail` detiene el script en el primer paso que falle; la ventana se queda abierta (`Press Enter to close...`) si se ejecutó con doble clic en vez de desde una terminal ya abierta.

```bash
./run.sh
```

Localiza el intérprete dentro de `.venv` y ejecuta `python -m hydra_umc_safety_zones.main`, reenviando cualquier argumento.

La invocación sin argumentos imprime nombre + versión + rol:

```text
HYDRA-UMC-SAFETY-ZONES v0.3.0
Real-time 3D intrusion detection and E-STOP orchestration for robotic safe-working areas.
```

El subcomando real `check` necesita un fichero de zonas y uno de detecciones, ambos JSON plano, más un fichero de estado de observación opcional. `calibration` es opcional en el fichero de zonas, y `--observation` es opcional en la línea de comandos - ver abajo qué pasa sin ellos:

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
// observation.json - evidencia real de que las detecciones de arriba
// realmente vinieron de un observador activo y actualizado recientemente
{"active": true, "observedAt": "2024-01-15T12:00:00Z", "maxAgeSeconds": 5}
```

Las fechas de estos ejemplos son solo ejemplos: `calibrated_at` debe ser lo bastante reciente para `max_age_days`, y `observedAt` debe estar dentro de `maxAgeSeconds` respecto a ahora (con zona horaria, por ejemplo una `Z` final); con las fechas mostradas, hoy el resultado es `INHIBITED`, no el `DANGER` de abajo.

```bash
./run.sh check --zones zones.json --detections detections.json --observation observation.json
```

```text
SAFETY STATE: DANGER - object(s) ['op1'] breached a danger zone
BREACH: object 'op1' inside warning zone 'warn1'
BREACH: object 'op1' inside danger zone 'danger1'
E-STOP REQUESTED: object 'op1' breached danger zone 'danger1' (not asserted - see estop.py)
```

Sale con `2` (Danger, E-STOP solicitado), `1` (brecha solo Warning), `0` (sin brecha, calibración válida, observador activo y fresco), o `3` (**Inhibited** - calibración ausente/caducada, u observador ausente/desactivado/caducado/con error, comprobado antes de cualquier lógica de brechas). Ejemplo real del camino de fallo seguro - las mismas `detections.json` de arriba, pero `zones.json` sin ninguna clave `"calibration"`:

```bash
./run.sh check --zones zones_no_calibration.json --detections detections.json --observation observation.json
```

```text
SAFETY STATE: INHIBITED - no calibration metadata present - zone geometry cannot be trusted
```

Sale con `3` - fíjate en que no hay salida `BREACH`/`E-STOP` en absoluto, aunque `op1` esté dentro de ambas zonas: un conjunto de zonas no fiable nunca llega al paso de comprobación de brechas. Omitir `--observation` por completo falla igual de seguro, incluso con calibración fresca y ningún objeto cerca de una zona:

```bash
./run.sh check --zones zones.json --detections detections_clear.json
```

```text
SAFETY STATE: INHIBITED - no observation status provided - cannot confirm the supplied detections reflect a real, active observer
```

```bat
:: Windows - mismos pasos, sintaxis batch
build.bat
run.bat
run.bat check --zones zones.json --detections detections.json --observation observation.json
```

La misma lógica de `check` también es accesible por HTTP, para clientes que no son la CLI - `zones`/`detections`/`observation` viajan en el cuerpo JSON en vez de una ruta de fichero:

```bash
./run.sh serve --addr 127.0.0.1 --port 8108
# en otra terminal:
curl -s -X POST http://127.0.0.1:8108/check -d '{"zones": {...}, "detections": {...}, "observation": {...}}'
```

Ver [`docs/CLI_REFERENCE.md`](docs/CLI_REFERENCE.md) para la referencia completa de comandos, flags y códigos de salida, incluyendo cada estado real (`READY`/`WARNING`/`DANGER`/`INHIBITED`) capturado de una ejecución real.

### Solución de problemas

* **No se encuentra `python`/`python3`** - instala Python 3.10+ y asegúrate de que está en el `PATH`.
* **`compileall` falla** - se introdujo un error de sintaxis real bajo `src/`; el build se detiene sin tocar la instalación, a propósito.
* **"No `.venv` found" en `run.sh`/`run.bat`** - ejecuta `build.sh`/`build.bat` al menos una vez antes.
* **Instalación editable desactualizada** - borra `.venv/` y reconstruye; rara vez hace falta.
* **`check` sale con código distinto de cero** - eso es comportamiento real y correcto, no un fallo: `1` significa que se encontró una brecha solo Warning, `2` significa que una brecha Danger solicitó un E-STOP, `3` significa que la calibración del conjunto de zonas está ausente/caducada o el estado del observador está ausente/desactivado/caducado/con error (fallo seguro, comprobado antes de que se ejecute cualquier lógica de brechas). Solo un traceback de Python o un error de JSON malformado es un fallo de verdad.

## 🩺 Resolución de problemas

| Ves | Porque | Haz |
|---|---|---|
| `SAFETY STATE: INHIBITED` + exit code 3 | Falta la calibración o la observación, o es demasiado antigua, o un número de los ficheros no es finito | Lee el mensaje, renueva la calibración o el fichero de observación y vuelve a ejecutar `check` |
| HTTP 401 | El servidor tiene un token y la petición no lo trae o es erróneo | Envía `Authorization: Bearer <token>` |

## 📂 Estructura del repositorio

<p align="center">
  <img src="images/repository-structure.svg" alt="Repository structure of HYDRA-UMC-SAFETY-ZONES" width="100%">
</p>

<details>
<summary>Versión en texto del árbol</summary>

```text
HYDRA-UMC-SAFETY-ZONES/
├── src/hydra_umc_safety_zones/   código fuente
│   ├── __init__.py               Descripción y versión del paquete
│   ├── geometry.py               Primitivas reales Point3D/AABB
│   ├── zones.py                  Definiciones reales ZoneLevel/Zone/ZoneSet
│   ├── shapes.py                 Cajas orientadas, cilindros y cápsulas
│   ├── robot_body.py             El cuerpo del robot como cápsulas, sobreestimado
│   ├── fk_input.py               Cuerpo del robot a partir de la salida de fk --json
│   ├── breach.py                 Comprobación real de brechas de zona
│   ├── calibration.py            Seguimiento real de frescura de calibración
│   ├── observation.py            Seguimiento real de salud del observador - refleja calibration.py
│   ├── separation_eval.py        Distancia de separación por zona: evaluada segura, insegura o no evaluada
│   ├── safety_state.py           Decisión real de fallo seguro: READY/WARNING/DANGER/INHIBITED
│   ├── estop.py                  Solicitud real de E-STOP (nunca lo dispara)
│   ├── config.py                 Carga real de JSON para zonas/detecciones/observación
│   ├── config_access.py          Ubicación del fichero de zonas y comprobación de acceso
│   ├── api.py                    Superficie JSON/HTTP plana (http.server de stdlib) sobre la lógica real de `check`
│   ├── stateful.py               Latidos y estado enviado (opcional)
│   ├── armor_alarm.py            La alarma de A.R.M.O.R. inhibe arranques (opcional)
│   ├── armor_alarm_mqtt.py       Enlace MQTT que alimenta la lectura de la alarma (opcional)
│   ├── signing.py                Firma HMAC del estado de seguridad (opcional)
│   ├── can_estop.py              Tramas de paro anteriores por CAN (secundaria)
│   ├── hydra_estop.py            TRIP de paro en id 0x001 (CAN, opcional)
│   └── main.py                   Entry point + subcomando real `check`
├── tests/                        Tests reales: geometría, brechas, calibración, observación, safety_state, estop, config, api, CLI
├── docs/                         Documentación y estándares de seguridad
├── images/                       Banner y capturas del README
├── systemd/                      unidad de servicio
├── tools/                        herramientas del proyecto y comprobaciones del CI
├── .github/                      flujo de CI y plantillas de incidencias
├── pyproject.toml                Metadatos del paquete, dependencias, versión cuentakilómetros
├── bump_version.py               Incremento de versión tipo cuentakilómetros (solo lo ejecuta el comando `bump` explícito)
├── bump_manifest_version.py      Sincroniza la versión de hydra-umc.project.json con la nativa (--sync)
├── build.sh / build.bat          venv + instalación editable (extras dev) + compile-check + tests
├── run.sh / run.bat              Ejecuta el entry point desde el venv local (reenvía argumentos)
├── CHANGELOG.md                  Historial versión a versión (esquema cuentakilómetros, sin fechas)
├── Dockerfile                    imagen de contenedor
├── build-test.sh                 comprobación de compilación sin cambios
├── hydra-umc.project.json        manifiesto: versión, madurez, familia
└── test.sh                       ejecuta las pruebas
```

</details>

## 🗺️ Hoja de ruta y límites conocidos

**Límites conocidos hoy**

**Qué funciona hoy:** definiciones reales de zonas Warning/Danger y comprobación de brechas (`geometry.py`/`zones.py`/`breach.py`), aplicación real de frescura de calibración que falla de forma segura a `INHIBITED` antes de ejecutar cualquier lógica de brechas (`calibration.py`/`safety_state.py`), un pipeline real de *solicitud* de E-STOP que respeta el límite detectar-vs-aplicar por construcción (`estop.py`), un subcomando CLI real `check` sobre ficheros JSON de zonas/detecciones, y 1448 tests pasando - ver [`CHANGELOG.md`](CHANGELOG.md) para la salida completa real de build/run.

**Qué sigue abierto, sin orden particular y sin calendario comprometido:**

* Mapeo real de ocupación 3D a partir de la segmentación espacial de Hailo-8, para producir de verdad las posiciones de objetos detectados que `check` hoy espera como entrada JSON.
* Enmascarado dinámico de auto-oclusión de la propia estructura del robot.
* Un transporte CAN real que implemente `EStopRequester` hacia [HYDRA-UMC](https://github.com/JuanenRac/HYDRA-UMC) - `estop.py` ya define la interfaz que una implementación real necesitaría cumplir.
* Cualquier trabajo real de certificación de seguridad (el badge ISO 13849-1 de arriba expresa una aspiración, no una certificación completada).

## 🌍 Idiomas

Este README y los documentos del repositorio existen en ocho idiomas: inglés, español, alemán, francés, italiano, japonés, chino y portugués (Portugal). Se escriben a la vez y el CI comprueba que los ocho ficheros tengan las mismas secciones y los mismos enlaces. Este repositorio no tiene pantalla ni catálogo de mensajes propios, así que no hay cadenas de interfaz que traducir.

## 🔗 Proyectos relacionados

Este proyecto es parte del ecosistema de robótica HYDRA-UMC del mismo autor (JuanenRac / Electro Hobby 3D). Vale la pena conocerlo, ya que una petición podría en realidad ser sobre alguno de estos en vez de sobre este repositorio.

**Proyecto Padre**
- **[HYDRA-UMC-VISION-NODE](https://github.com/JuanenRac/HYDRA-UMC-VISION-NODE)** — nodo de integración para el pipeline de visión Hailo-8, con una comprobación real de disponibilidad de hardware por etapa; el padre del que este repositorio es una etapa o consumidor específico, dentro de su propio pipeline de percepción.

**Proyectos Hermanos** — las demás etapas/consumidores del propio pipeline de percepción Hailo-8 de HYDRA-UMC-VISION-NODE
- **[HYDRA-UMC-VISION-STREAMER](https://github.com/JuanenRac/HYDRA-UMC-VISION-STREAMER)** — generador real de pipeline GStreamer + config MediaMTX, con una frontera de integración HailoRT real.
- **[HYDRA-UMC-DETECTION-HEF](https://github.com/JuanenRac/HYDRA-UMC-DETECTION-HEF)** — registro real de modelos compilados con verificación de carga segura por arquitectura Hailo/checksum.
- **[HYDRA-UMC-VISUAL-SERVOING-API](https://github.com/JuanenRac/HYDRA-UMC-VISUAL-SERVOING-API)** — ley de corrección Position-Based Visual Servoing con autorización condicionada al estado de zona; todavía sin estimación de pose por cámara.

**Directamente Relacionados**
- **[HYDRA-UMC](https://github.com/JuanenRac/HYDRA-UMC)** — el diseño de la placa madre del brazo robótico: host NVIDIA Jetson Orin NX + STM32H757 de doble núcleo (la CM5 queda como banco piloto), pensado para coordinar hasta 8 brazos herramienta por CAN-OTA/SPI-OTA (firmware en fase temprana; todavía no hay ninguna placa poblada); este proyecto puede solicitar un E-STOP, pero el firmware todavía no tiene ruta de E-STOP.

**También Forma Parte del Ecosistema**

*Hardware y Plataforma Base*
- **[HYDRA-UMC-OS](https://github.com/JuanenRac/HYDRA-UMC-OS)** — capa de producto reproducible sobre Raspberry Pi OS para el CM5: agente de solo lectura, config/perfiles validados, aprovisionamiento WiFi de primer contacto.
- **[HYDRA-UMC-SDK](https://github.com/JuanenRac/HYDRA-UMC-SDK)** — el contrato JSON-Schema compartido y la barrera de software de puerta de trabajos contra la que cada bridge valida sus comandos (no es una función de seguridad certificada).
- **[HYDRA-UMC-CONNECTOR-HUB](https://github.com/JuanenRac/HYDRA-UMC-CONNECTOR-HUB)** — registro declarativo y validador de manifiestos de adaptador para conectores de máquinas externas; extiende la propia idea de contrato del SDK a máquinas externas sin sustituir a los proyectos de pasarela industrial.

*Backend Central y Clientes*
- **[HYDRA-UMC-SERVER](https://github.com/JuanenRac/HYDRA-UMC-SERVER)** — el backend headless real (REST/WebSocket) con el que habla de verdad cada cliente de control.
- **[HYDRA-UMC-STUDIO](https://github.com/JuanenRac/HYDRA-UMC-STUDIO)** — panel de control web con visualización 3D multi-robot en tiempo real.
- **[HYDRA-UMC-SUITE](https://github.com/JuanenRac/HYDRA-UMC-SUITE)** — centro de mando de enjambre de escritorio (PySide6) para varios servidores a la vez, empaquetado como ejecutable independiente.
- **[HYDRA-UMC-ANDROID-CONTROL](https://github.com/JuanenRac/HYDRA-UMC-ANDROID-CONTROL)** — app nativa de control para Android con inicio de sesión biométrico y un compañero Wear OS emparejado.
- **[HYDRA-UMC-IOS-CONTROL](https://github.com/JuanenRac/HYDRA-UMC-IOS-CONTROL)** — app de control para iOS/iPadOS (SwiftUI) con sincronización en tiempo real por WebSocket.
- **[HYDRA-UMC-DSI](https://github.com/JuanenRac/HYDRA-UMC-DSI)** — interfaz táctil nativa para la pantalla táctil DSI de 7" a bordo, embebida en el propio CM5.
- **[HYDRA-UMC-EDITOR-URDF](https://github.com/JuanenRac/HYDRA-UMC-EDITOR-URDF)** — creador/editor gráfico de URDF de escritorio que envía los modelos terminados al propio catálogo de STUDIO.
- **[HYDRA-UMC-EDITOR-STL](https://github.com/JuanenRac/HYDRA-UMC-EDITOR-STL)** — editor de escritorio de modelos STL, que transforma/reemplaza/quita/añade piezas reales en el mismo catálogo de modelos que también edita HYDRA-UMC-EDITOR-URDF.
- **[HYDRA-UMC-BRIDGE-AMR](https://github.com/JuanenRac/HYDRA-UMC-BRIDGE-AMR)** — barrera de coordinación para flotas AGV/AMR mediante un publicador MQTT VDA 5050 (probado solo contra una flota emulada).
- **[HYDRA-UMC-BRIDGE-CNC](https://github.com/JuanenRac/HYDRA-UMC-BRIDGE-CNC)** — coordinador de alto nivel para celdas CNC con acceso a estado/bytes de control GRBL (probado solo contra un emulador).
- **[HYDRA-UMC-BRIDGE-DROIDS](https://github.com/JuanenRac/HYDRA-UMC-BRIDGE-DROIDS)** — barrera de coordinación para droides con patas/humanoides, con un emisor de comandos para Boston Dynamics Spot (probado solo contra un emulador).
- **[HYDRA-UMC-BRIDGE-LASER](https://github.com/JuanenRac/HYDRA-UMC-BRIDGE-LASER)** — coordinador de celdas láser que lee 3 señales GPIO de llave/carcasa/enclavamiento (probado solo contra un chip simulado; no puede armar ni disparar un láser).
- **[HYDRA-UMC-BRIDGE-OPENPNP](https://github.com/JuanenRac/HYDRA-UMC-BRIDGE-OPENPNP)** — coordinador de alto nivel seguro para el flujo de placas de pick-and-place OpenPnP.
- **[HYDRA-UMC-BRIDGE-PRINTER3D](https://github.com/JuanenRac/HYDRA-UMC-BRIDGE-PRINTER3D)** — barrera de coordinación segura para impresoras 3D Moonraker/Klipper, con comandos de trabajo reales y controlados.
- **[HYDRA-UMC-BRIDGE-ROS2](https://github.com/JuanenRac/HYDRA-UMC-BRIDGE-ROS2)** — coordinador con un transporte ROS 2 rclpy importado de forma perezosa (todavía no ejecutado contra una instalación de ROS 2).
- **[HYDRA-UMC-BRIDGE-UAV](https://github.com/JuanenRac/HYDRA-UMC-BRIDGE-UAV)** — barrera de coordinación para UAV equipados con cámara, con un emisor de comandos MAVLink (probado solo contra un emulador).

*Plataforma de Herramientas URTC*
- **[URTC](https://github.com/JuanenRac/URTC)** — firmware para la placa física del Universal Robot Tool Controller, más de 25 perfiles de herramienta por bus CAN.
- **[URTC-FLASHER](https://github.com/JuanenRac/URTC-FLASHER)** — herramienta de escritorio con GUI para flashear placas URTC, CAN-OTA más SWD/JTAG de chip completo.
- **[URTC-TESTER](https://github.com/JuanenRac/URTC-TESTER)** — herramienta de escritorio de diagnóstico CAN-bus en vivo para placas URTC, un panel por perfil de herramienta.
- **[URTC-WEB-STUDIO](https://github.com/JuanenRac/URTC-WEB-STUDIO)** — alternativa basada en navegador a URTC-TESTER mediante la Web Serial API, sin instalación local.
- **[URTC-GATEWAY](https://github.com/JuanenRac/URTC-GATEWAY)** — pasarela delante del bus CAN de URTC: lista de identificadores permitidos, límite de tasa y clave de sesión; software probado en ordenador, aún no en un bus real.

*Nodo IA Cognitivo (Hailo-10)*
- **[HYDRA-UMC-COGNITIVE-NODE](https://github.com/JuanenRac/HYDRA-UMC-COGNITIVE-NODE)** — nodo de integración para el pipeline cognitivo Hailo-10 (orquestación de LLM/VLA/voz).
- **[HYDRA-UMC-VLA-ENGINE](https://github.com/JuanenRac/HYDRA-UMC-VLA-ENGINE)** — codificación/decodificación real de tokens de acción y generación de trayectoria para un modelo Vision-Language-Action.
- **[HYDRA-UMC-VOICE-UI](https://github.com/JuanenRac/HYDRA-UMC-VOICE-UI)** — front-end de voz real (VAD + analizador de intención) con un relé a Watch acotado y con confirmación.
- **[HYDRA-UMC-SEMANTIC-PLANNER](https://github.com/JuanenRac/HYDRA-UMC-SEMANTIC-PLANNER)** — descomposición real de tareas basada en reglas y recuperación semántica de errores sobre códigos de error del MCU.
- **[HYDRA-UMC-DOCS-QA](https://github.com/JuanenRac/HYDRA-UMC-DOCS-QA)** — búsqueda real de documentos TF-IDF (solo librería estándar) sobre los propios documentos Markdown de este ecosistema.
- **[HYDRA-UMC-LOCAL-TECHNICIAN](https://github.com/JuanenRac/HYDRA-UMC-LOCAL-TECHNICIAN)** — técnico de mantenimiento con IA local y con puertas de política para el propio ecosistema - observa, diagnostica y propone arreglos; los dos niveles de riesgo más altos están deliberadamente sin implementar todavía.

*Orquestación y Enjambre*
- **[HYDRA-UMC-ORCHESTRATOR](https://github.com/JuanenRac/HYDRA-UMC-ORCHESTRATOR)** — nodo de integración con un contrato real de informe de salud gRPC/Protobuf y una máquina de estados de misión.
- **[HYDRA-UMC-JOB-DISPATCHER](https://github.com/JuanenRac/HYDRA-UMC-JOB-DISPATCHER)** — cola de trabajos real basada en prioridad con deduplicación, sobre una API HTTP real.
- **[HYDRA-UMC-NODE-HEALING](https://github.com/JuanenRac/HYDRA-UMC-NODE-HEALING)** — watchdog de salud de flota real basado en gRPC, con reintento/backoff y detección de discrepancia de identidad.
- **[HYDRA-UMC-PATH-PLANNER-3D](https://github.com/JuanenRac/HYDRA-UMC-PATH-PLANNER-3D)** — planificador de rutas 3D real basado en RRT, con validación real de colisión de obstáculos/espacio de trabajo.
- **[HYDRA-UMC-SWARM-SYNC](https://github.com/JuanenRac/HYDRA-UMC-SWARM-SYNC)** — sincronización de estado real mediante CRDT LWW-Element-Map, con pruebas de propiedades para convergencia multi-celda.

*Gemelo Digital y Simulación*
- **[HYDRA-UMC-TWIN](https://github.com/JuanenRac/HYDRA-UMC-TWIN)** — nodo de integración para el motor de gemelo digital, con un contrato real de sincronización por compatibilidad de versión.
- **[HYDRA-UMC-HIL-BRIDGE](https://github.com/JuanenRac/HYDRA-UMC-HIL-BRIDGE)** — enrutador hardware-in-the-loop con un enclavamiento de software por colisión entre simulación y hardware real (probado sin hardware real).
- **[HYDRA-UMC-PHYSICS-REPLICA](https://github.com/JuanenRac/HYDRA-UMC-PHYSICS-REPLICA)** — cinemática directa real y validación de límites articulares sobre un subconjunto real de URDF.
- **[HYDRA-UMC-SYNTHETIC-DATA-GEN](https://github.com/JuanenRac/HYDRA-UMC-SYNTHETIC-DATA-GEN)** — generador real de escenas 2D procedurales con exportación de anotaciones YOLO/COCO.

*Datos y Analítica*
- **[HYDRA-UMC-DATALAKE](https://github.com/JuanenRac/HYDRA-UMC-DATALAKE)** — almacén de series temporales real respaldado por sqlite3, con una API HTTP real de ingesta/consulta.
- **[HYDRA-UMC-ANOMALY-DETECTOR](https://github.com/JuanenRac/HYDRA-UMC-ANOMALY-DETECTOR)** — detector de anomalías real basado en FFT + línea base estadística, con monitorización de deriva.
- **[HYDRA-UMC-PRODUCTION-REPORTS](https://github.com/JuanenRac/HYDRA-UMC-PRODUCTION-REPORTS)** — cálculo real de OEE/disponibilidad sobre el histórico de DATALAKE, con exportación CSV reproducible.
- **[HYDRA-UMC-TELEMETRY-COLLECTOR](https://github.com/JuanenRac/HYDRA-UMC-TELEMETRY-COLLECTOR)** — pipeline real de ingesta CAN/WebSocket hacia DATALAKE, con deduplicación por secuencia.

*Pasarela Industrial*
- **[HYDRA-UMC-GATEWAY-INDUSTRIAL](https://github.com/JuanenRac/HYDRA-UMC-GATEWAY-INDUSTRIAL)** — nodo de integración que retransmite a protocolos industriales, con una capa real de lista blanca de comandos/contrapresión.
- **[HYDRA-UMC-OPCUA-SERVER](https://github.com/JuanenRac/HYDRA-UMC-OPCUA-SERVER)** — espacio de direcciones OPC-UA real, verificado con una sesión de cliente real del protocolo binario.
- **[HYDRA-UMC-MQTT-BROKER](https://github.com/JuanenRac/HYDRA-UMC-MQTT-BROKER)** — broker MQTT real con autenticación por cliente opcional y ACL de tópicos.
- **[HYDRA-UMC-MTCONNECT-ADAPTER](https://github.com/JuanenRac/HYDRA-UMC-MTCONNECT-ADAPTER)** — endpoints XML reales `/probe` y `/current` de MTConnect, con salida en modo degradado.

*Herramientas Complementarias y Operaciones del Ecosistema*
- **[HYDRA-UMC-DASHBOARD-AI](https://github.com/JuanenRac/HYDRA-UMC-DASHBOARD-AI)** — paneles de Resúmenes Inteligentes y Resaltado de Anomalías sobre DATALAKE/ANOMALY-DETECTOR, con un respaldo estadístico honesto.
- **[HYDRA-UMC-TOOL-CLI](https://github.com/JuanenRac/HYDRA-UMC-TOOL-CLI)** — CLI de flota con un contrato real y estable de códigos de salida, cliente real y en vivo de la propia API de HYDRA-UMC-SERVER.
- **[HYDRA-UMC-WATCH](https://github.com/JuanenRac/HYDRA-UMC-WATCH)** — app compañera de WearOS con patrones de alerta háptica y un relé de voz al teléfono emparejado (todavía no ejecutada en un reloj físico).
- **[URTC-SMART-RACK](https://github.com/JuanenRac/URTC-SMART-RACK)** — firmware para un rack de montaje de placas con decodificación real de ID de herramienta y lógica de precalentamiento Smart Idle.
- **[URTC-VISION-TOOL](https://github.com/JuanenRac/URTC-VISION-TOOL)** — firmware más un compañero de visión real en Python para un cabezal de inspección térmica/RGB.
- **[HYDRA-UMC-UPDATER](https://github.com/JuanenRac/HYDRA-UMC-UPDATER)** — herramienta administrativa de escritorio que descubre, clona y actualiza cada repositorio de este ecosistema.
- **[HYDRA-UMC-OS-REBUILDER](https://github.com/JuanenRac/HYDRA-UMC-OS-REBUILDER)** — herramienta de escritorio Windows/Linux que construye una imagen de la CM5 lista para grabar, precargada con las versiones más actuales del ecosistema, con configuración de primer arranque de Wi-Fi/usuario/SSH al estilo de Raspberry Pi Imager.
- **[HYDRA-UMC-OPS-AGENT](https://github.com/JuanenRac/HYDRA-UMC-OPS-AGENT)** — coordinador de incidencias de mantenimiento: un rol edge de bajo privilegio recopila un snapshot de inventario/salud saneado, un rol control-plane lo renderiza de solo lectura y pide a un proveedor de IA que sugiera un diagnóstico - nunca aplica un parche ni despliega nada.
- **[HYDRA-UMC-DEV-SERVER](https://github.com/JuanenRac/HYDRA-UMC-DEV-SERVER)** — host de desarrollo reproducible (Raspberry Pi 5 / CM5) que almacena el código del ecosistema y ejecuta tareas acotadas de compilación/pruebas bajo una cola duradera; un rol de desarrollo dedicado, explícitamente distinto de un CM5 operativo.

## 📚 Documentación

Dónde leer más:

* [Base de seguridad del ecosistema](https://github.com/JuanenRac/HYDRA-UMC-DOCS/blob/main/docs/SECURITY_BASELINE.md)
* [Modelo de amenazas del ecosistema](https://github.com/JuanenRac/HYDRA-UMC-DOCS/blob/main/docs/THREAT_MODEL.md)
* [Historial de cambios de este repositorio](CHANGELOG.md)
* [Licencia de este repositorio](LICENSE.md)

## 🤝 Contribuir y comunidad

* Antes de un pull request ejecuta `HYDRA_UMC_CI=1 py -3 tools/ci_validate.py` (o `HYDRA_UMC_CI=1 python3 tools/ci_validate.py`): debe imprimir `CI_VALIDATION=PASS`. No ejecutes `build.sh` ni `build.bat` para esta comprobación; compilar no es comprobar.
* Los ocho README se escriben desde una sola fuente en HYDRA-UMC-DOCS; no los edites a mano. Cambia la fuente y vuelve a escribirlos con `tools/make_readmes.py`.
* No afirmes en un README lo que no se ha ejecutado: di «simulado» o «sin probar en hardware» cuando esa sea la verdad.
* Mira [CONTRIBUTING.md](CONTRIBUTING.md), el [código de conducta](CODE_OF_CONDUCT.md), [SECURITY.md](SECURITY.md) y [SUPPORT.md](SUPPORT.md).

## 👤 AUTOR

**JuanenRac (Electro Hobby 3D)** · electrohobby3d@gmail.com

## 📜 LICENCIA

GPL-3.0-or-later - [LICENSE](LICENSE).
