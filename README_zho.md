<!-- =============================================================================
HYDRA-UMC-SAFETY-ZONES - Safety zones and E-STOP requests for the Vision AI Node
Copyright (C) JuanenRac (Electro Hobby 3D) <electrohobby3d@gmail.com>
GPL-3.0-or-later - see LICENSE
============================================================================= -->

<p align="center">
  <img src="images/HYDRA_UMC_BANNER.svg" alt="HYDRA-UMC-SAFETY-ZONES banner" width="100%">
</p>

# 🛑 HYDRA-UMC-SAFETY-ZONES

<p align="center"><a href="README.md">🇺🇸 English</a> | <a href="README_spa.md">🇪🇸 Español</a> | <a href="README_fra.md">🇫🇷 Français</a> | <a href="README_ita.md">🇮🇹 Italiano</a> | <a href="README_deu.md">🇩🇪 Deutsch</a> | 🇨🇳 <b>简体中文</b> | <a href="README_jpn.md">🇯🇵 日本語</a> | <a href="README_por.md">🇵🇹 Português</a></p>

### 🚨 区域入侵与 E-STOP 请求逻辑(v0:尚无检测器,也尚无物理 E-STOP)

<p align="center">
  <img src="https://img.shields.io/badge/License-GPL%203.0--or--later-blue.svg" alt="GPL 3.0 or later">
  <img src="https://img.shields.io/badge/Safety-ISO%2013849--1%20aspirational-red.svg" alt="Safety">
  <img src="https://img.shields.io/badge/Stage-Functional%20v0-yellow.svg" alt="Stage">
  <img src="https://img.shields.io/badge/Tests-1448%20passing-2ea44f.svg" alt="Tests">
  <img src="https://img.shields.io/badge/Version-0.3.0-0f6cbd.svg" alt="Version">
  <img src="https://img.shields.io/badge/Maturity-functional-0F6CBD.svg" alt="Maturity">
</p>

---

> **安全与安防现状:**本生态系统不是经认证的安全系统。目前尚无硬件 E-STOP 通路,没有由固件强制执行的限位或联锁;运动指令仅在一台 3D 打印机和一台贴片机上驱动过真实机器(未在 CNC 或激光机上),这里的任何停止都不是安全功能;固件映像使用 CRC-32 和 Ed25519 签名校验,发布构建会拒绝已公开的开发密钥(中继之后的 URTC 引导程序不再使用共享密钥:主板用公钥表校验 Ed25519 记录,扩展板只有在主板确认了该确切映像之后才会安装它);TLS 与双向 TLS 均为可选项,默认关闭;自制电路板尚未组装或测试。在依赖此处任何说法来保障人身安全之前,请先阅读[安全基线](https://github.com/JuanenRac/HYDRA-UMC-DOCS/blob/main/docs/SECURITY_BASELINE.md)和[威胁模型](https://github.com/JuanenRac/HYDRA-UMC-DOCS/blob/main/docs/THREAT_MODEL.md)。

---

## 📋 速览

| | |
|---|---|
| 版本 | `0.3.0` |
| 成熟度 | 可用 |
| 测试 | 1448 (`python -m pytest -q tests`) |
| 技术栈 | Python / 3D vision / Hailo-8 |
| 目标 | HYDRA-UMC 工作单元的 Raspberry Pi CM5 |
| 真实硬件 | 仅模拟：使用模拟器、替身或仿真测试；此版本没有在真实硬件上运行的记录 |

**跳转：** [概述](#-概述) · [架构](#-架构) · [安全与防护](#-安全与防护) · [接口](#-接口) · [配置](#-配置) · [快速开始](#-快速开始) · [测试](#-测试) · [故障排除](#-故障排除) · [仓库结构](#-仓库结构) · [相关项目](#-相关项目)

## 🚦 项目状态

每一行是本仓库的一个部分，灯号表示它今天做到了哪一步。内容依据仓库能够展示的证据（测试、构建、运行），而不是计划。

🟢 已完成并验证 · 🟡 可用，有已知限制 · 🟠 部分完成或尚未验证 · 🔴 未完成或不可用

| 领域 | 状态 | 在这里的含义 |
|---|---|---|
| 软件 | 🟡 | 主要用途可用；本 README 中的诚实性检查列出了仍然缺少的内容 |
| 测试 | 🟢 | 1448 项自动测试，每次变更都会运行 |
| 真实硬件 | 🟠 | 仅模拟：使用模拟器、替身或仿真测试；此版本没有在真实硬件上运行的记录 |
| 接口与协议 | 🟡 | 提供的路由或消息已有文档，并用客户端测试过；尚未被所有客户端使用 |
| 集成 | 🟠 | 其消息和路由已对照 SDK 的共享契约检查；尚未与真实设备一起运行 |
| 安全性 | 🟡 | 访问控制、输入限制或签名已实现并在计算机上测试；项目之外无人审查过 |
| 部署 | 🟡 | 作为服务安装在 CM5 测试台上，带有安装脚本和单元；每次更新都会重启 |
| 运维 | 🟡 | 以 Prometheus 文本格式提供 /metrics 和健康摘要；尚未接入监控面板 |
| 更新 | 🟡 | 通过 HYDRA-UMC-UPDATER 更新（签名的发布列车、备份和回滚已在计算机上测试） |
| 停止与安全 | 🟠 | 停止路径及其限制已实现并用模拟器测试；从未在真实机器上运行，这也不是经过认证的安全系统 |
| 文档 | 🟢 | 八种语言的 README，每次变更都会与清单核对 |

## 🎯 概述

**HYDRA-UMC-SAFETY-ZONES** 旨在成为 Vision AI Node 系列的关键安全子系统。
其预期任务是在机器人周围投射虚拟 3D 边界体积，并利用 Hailo-8 NPU 提供的高速
空间分割能力(计划中，该流水线尚不存在)监控工作空间，检测在预设的"警告"和"危险"区域内是否发生人员
或异物入侵。

这是集成父项目 **[HYDRA-UMC-VISION-NODE](https://github.com/JuanenRac/HYDRA-UMC-VISION-NODE)** 4 个子项目之一，其感知输入建立在同族兄弟项目
**[HYDRA-UMC-DETECTION-HEF](https://github.com/JuanenRac/HYDRA-UMC-DETECTION-HEF)** 所编译的模型之上。

### 关键要点

* 🚦 **多级区域（v0）：** 真实的 `Zone`/`ZoneLevel`（警告/危险）定义，作用于轴对齐的 3D 体积，以及区域集合与检测对象位置集合之间的真实越界检查（`check_breaches`）。
* 🛑 **E-STOP 请求（v0，不执行）：** 任何最严重越界为"危险"级别的对象都会生成一个真实的 `EStopRequest`，交给 `EStopRequester`——具体为何本项目中的任何部分都从不自行执行物理停止，见下方的设计边界。
* 🔒 **校准新鲜度强制检查（v0）：** 每个区域集合都携带一个可选的 `calibration`（版本、来源、校准日期、最大有效天数）。`evaluate_safety()` 会在执行任何越界逻辑**之前**先检查它——完全没有校准信息的区域集合、比自身声明的 `max_age_days` 更旧的校准、或日期在未来的校准，始终会解析为 `INHIBITED`，绝不会仅因为没有检测对象靠近某个区域就悄悄退回到 `READY`。
* 👁️ **观测者健康强制检查(v0):** `evaluate_safety()` 还接受一个可选的 `observation` 状态(活动/非活动、最后观测时间、自身错误)——见 [`docs/CLI_REFERENCE.md`](docs/CLI_REFERENCE.md)。完全没有观测证据、观测者被禁用、观测者报告了内部错误,或观测已过期,都会在任何越界逻辑运行之前解析为 `INHIBITED`——与校准缺失完全一样:崩溃的检测器或刚启动的系统绝不能因为没有报告任何对象就被悄悄读作"确认已清空"。
* 🎥 **来自摄像头的位置,仅限模拟(`observe` 行为变更):** 数据源必须说明数据来自何处(`evidence`:`camera` 或 `simulator`);未说明,或使用模拟数据源而没有 `--accept-simulated-feed`(仅限测试台)时,单元保持禁止状态。HYDRA-UMC-VISION-NODE 提供一个模拟的人员位置生成器,默认关闭:见 [`docs/OBSERVER.md`](docs/OBSERVER.md)。未使用任何真实摄像头;这不是经过认证的安全功能,不能替代任何物理急停。
* 🧮 **有限坐标故障保护(v0):** `config.py` 会在 `evaluate_safety()` 运行前拒绝区域或检测文件中任何 `NaN`/`Infinity`/`-Infinity` 的 `x`/`y`/`z` 值,直接解析为 `INHIBITED`(退出码 `3`),而不是用一个无法代表真实点的坐标去评估边界。
* 🧱 **NaN 不会让分区失效（库内和输入边界都一样）：** `Point3D` 拒绝非有限坐标（NaN 的分区角点会让 `contains()` 永远为假：一个永远不会触发的分区），`AABB.expanded()` 和 `velocity_margin_m()` 拒绝 NaN 或无穷大的裕量与速度（NaN 速度会在每个分区周围构造出一个 NaN 的盒子），`DetectedObject` 不能有 NaN 位置。*（已实现）*
* 🧍 **物体有范围：** `DetectedObject.radius_m`（JSON `radiusM`，默认 0）把物体变成球体：它会侵入球体触及的每个分区，因此中心在分区外但手臂伸入分区的人也算侵入（`AABB.intersects_sphere`，与 `contains()` 一样包含边界；半径 0 与原来的点行为完全一致）。*（已实现）*
* 🌐 **JSON/HTTP API(v0.0.7):** `serve` 子命令通过 stdlib 的 `http.server`(`POST /check`、`GET /stats`)对外暴露与 `check` 完全相同的逻辑(`evaluate_safety()`/`check_breaches()`/`request_estop_for()`),供非 CLI 调用方使用。默认仅限本地回环,与 `systemd/hydra-umc-safety-zones.service` 单元一致。完整的真实命令、参数和退出码请见 [`docs/CLI_REFERENCE.md`](docs/CLI_REFERENCE.md)。
* 📏 **与速度成比例的安全包络（v0.1.0，首个有上限的版本）：** `POST /check` 接受可选的 `toolVelocityMps`（实际的机头/工具速度，米/秒）——每个区域的静态体积随后按与该速度成线性关系的余量增大，并以固定最大值为上限。配置的静态体积始终是无条件的下限：省略或为零的速度会让每个区域逐字节保持不变，缩放只会扩大区域，绝不会缩小。
* 📐 **可选的 ISO 13855 / ISO 13857 安全距离模型：** 区域文件可以声明 `"separation": {"approach_speed_mps": K, "total_stop_time_s": T, "intrusion_distance_m": C}`（以及可选的 `tool_deceleration_mps2`）。区域随即按 `S = K·T + C` 加上机器停止期间工具仍会移动的距离（`v·T`，给出减速度时还有 `v²/2a`）扩大，上限 10 米。每个数值都来自该单元自身的风险评估，不做任何假设。线性余量仍作为保守的下限，因此模型只会扩大区域；启用模型后，即使不发送速度，区域也会扩大。 K、T、C 没有默认值，可按区域给出：缺少它们的区域会被报告为 `not_evaluated`（绝不使用编造的数值计算），与 `evaluated_safe`、`evaluated_unsafe` 一起出现在 `POST /check` 和 `GET /state` 中；`separation_required` 会使其变为 INHIBITED；`S = K·T + C` 仅供参考，不是认证。*(已实现，未声明则关闭)*
* 🔐 **服务器可以持有自己的规则（v0）：** `serve --zones-file PATH` 在服务器上固定区域和校准（自带区域的请求会被拒绝，每个判定都带有该文件的 `configSha256`）；`--max-observation-age-seconds` 和 `--max-calibration-age-days` 限制请求可声称其证据有效的时长；`--token` / `SAFETY_ZONES_TOKEN` 使 `POST /check` 要求 bearer 令牌；声明了请求体却什么也不发的客户端会在 10 秒后被丢弃。没有 `--zones-file` 时，能访问该端口的人就能决定区域，因此请将其保持在 loopback 或置于令牌之后。所有 JSON 输入都拒绝 NaN 和 Infinity，拒绝不带时区的时间，不接受没有区域的单元，CLI 无法读取的任何内容都是 `INHIBITED`（退出码 `3`），绝不是退出码 `1`。*（已实现）*
* 📐 **动态遮挡（计划中）：** 自动将机器人自身结构从安全触发中屏蔽，使机器人不会将"自身"检测为入侵。
* 🔍 **异物检测（计划中）：** 识别遗留在工作空间中的工具或碎屑。
* 🎥 **基于 Hailo-8 的真实 3D 占用地图（计划中）：** v0 的 `check` 子命令从 JSON 文件读取检测对象位置，正是因为真正会产生这些位置的 Hailo-8 空间分割流水线在本环境中尚不存在——详见下方"诚实说明"。
* 🧩 **为何作为独立项目存在：** 安全逻辑相较于感知系统的其他部分有着不同的验证标准——将其隔离为独立服务，意味着可以独立于系列内其他摄像头流水线或模型编译方面的变更，对其进行测试、审计并最终认证（见上方 ISO 13849-1 徽章，目前仅为目标，尚未实现）。
* 🔏 **签名判定与 CAN 急停请求（均为可选）：** 使用 `--state-key-file` 时，每个判定都带有 `sdkSafetyStateSignature`（对状态、只增不减的计数器和密钥 ID 做 HMAC-SHA256），`effective_state` 会把未签名、伪造、过期或重放的内容一律视为 `INHIBITED`；使用 `--can-estop-config` 时，危险判定会通过 python-can 在 CAN 总线的标识符 0x001 上发送 TRIP，这是 HYDRA-UMC 为整个堆栈定义的紧急停止帧（原因：安全区；带纪元和序列号）。本服务带校验字节的旧帧，以及仅在最近一次判定为 READY 时才发出的心跳，通过 `"protocol": "legacy"` 作为次要路径保留。只在模拟总线上试过。
* 🔑 **Ed25519 作为签名判定的可选方案（默认关闭，默认仍为 HMAC）：** `serve --state-signing-alg ed25519 --state-key-file KEY.pem` 使用存放在仓库之外、绝不输出的私钥签名（`state-keygen` 生成密钥对且不会覆盖任何文件），因此使用方只持有公钥，无法签名；`signing.verify` 接受 `expected_alg`，所以用另一种算法签名、未签名、被篡改、过期或重放的判定都是 `INHIBITED`。需要 `cryptography` 包。
* 🩺 **统一的 `GET /health`，默认关闭：** `serve --health-open`（或 `HYDRA_UMC_SAFETY_ZONES_HEALTH_OPEN=1`）使服务以 `{"status": "ok", "service": ..., "version": ...}` 响应 `GET /health`，家族中每个服务的响应体相同；没有该开关时，该路由像不存在的路由一样返回 `404`。非回环地址的调用方必须出示服务的 bearer 令牌，响应体不含路径、配置或密钥。
* 🪪 **HYDRA-UMC-SERVER 的身份（默认关闭）：** `serve --identity-key-file 文件`（或 `HYDRA_UMC_SAFETY_ZONES_IDENTITY_KEY_FILE=文件`）会让服务在自己的令牌之外，也接受服务器在登录时签发的已签名令牌：查看者只能读取而不能更改，没有凭据的请求即使在环回地址上也会被拒绝。不开启该开关时一切照旧。

**一项已确定、且现已在代码中落实的关键设计边界：** 本项目**仅负责检测和请求** E-STOP——它自身
从不发出物理停止信号。默认的请求者是 `estop.py` 中的 `NullEStopRequester`，它只记录本应发送的内容而不发送任何东西；可选的 CAN 配置（`--can-estop-config`，默认关闭）则改用会发送停止帧的请求者，尚未在真实总线上运行过。真正通过 CAN 切断电机电源是 [HYDRA-UMC](https://github.com/JuanenRac/HYDRA-UMC)（固件）的职责，运行在为此角色专门构建的硬件上。将边界保持在此处意味着，本
Python 服务中的一个漏洞可能导致*未能请求*停止，但绝不可能*阻止*固件独立
执行停止。 固件一侧的该帧已编写，但只在 PC 上测试过：这种纵深防御从未在板卡上运行。

**诚实说明——今天实际运行的内容：** 无参数调用时，真正的入口点
（`src/hydra_umc_safety_zones/main.py`）仍会打印项目名称、已安装的版本号
及角色说明，但现在还新增了一个真实的 `check --zones 路径 --detections 路径 [--observation 路径]`
子命令：从 JSON 加载区域集合（区域 + 可选的校准元数据）、检测对象位置，以及
可选的观测状态，先检查校准新鲜度，再检查观测者健康状况（完全没有
观测状态、观测者被禁用/出错/过期，都会像校准缺失一样解析为 `INHIBITED`），
再执行真实的越界检查，为每个"危险"越界请求 E-STOP，
并根据结果以 0（Ready）/ 1（Warning）/ 2（Danger，已请求 E-STOP）/
3（Inhibited——校准缺失/已过期，或观测者缺失/被禁用/已过期/出错）退出。
真正尚未实现的内容：
在真实硬件上产生这些检测对象位置的 Hailo-8 空间分割、自身遮挡屏蔽、
`--observation` 所报告其存活状态的真实观测者进程，以及
用于 E-STOP 请求的任何真实 CAN 传输。具体已交付内容请
参见 [`CHANGELOG.md`](CHANGELOG.md)，尚待完成的内容请参见下方"当前状态
与后续步骤"章节。

## 🧩 在 HYDRA-UMC 中的角色

**HYDRA-UMC-SAFETY-ZONES** 是 Vision AI Node 系列的安全子系统：它把检测到的物体位置与机器人周围的警告和危险体积进行比对，并返回 READY、WARNING、DANGER 或 INHIBITED。它只会请求紧急停止；物理停止仍在控制器的硬件中完成。

> **平台：** 本 README 中的 CM5 指的是目前正在运行的试验台；HYDRA-UMC 的目标平台是 NVIDIA Jetson Orin NX 16 GB，这是尚未制造或测试的设计。

## 🏛️ 架构

<p align="center">
  <img src="images/architecture.svg" alt="HYDRA-UMC-SAFETY-ZONES architecture" width="100%">
</p>

<details>
<summary>图表的文本版本（Mermaid）</summary>

```mermaid
flowchart TB
    DET["Object Detection (Hailo-8) - 计划中"] --> SEG["Spatial Segmentation - 计划中"]
    SEG --> MAP["3D Occupancy Map - 计划中"]
    MAP --> CAL{"Calibration Fresh? - 真实 v0"}
    CAL -- No --> INHIBIT["INHIBITED - 真实 v0（故障安全）"]
    CAL -- Yes --> OBS{"Observer Active & Fresh? - 真实 v0"}
    OBS -- No --> INHIBIT
    OBS -- Yes --> ZONE{"Zone Check - 真实 v0"}
    ZONE -- Warning --> SLOW["Velocity Scaling Command - 计划中"]
    ZONE -- Danger --> STOP["CAN E-STOP Request - 真实 v0（仅请求）"]
    SLOW --> CAN["HYDRA CAN Bus - 计划中"]
    STOP --> CAN
```

</details>

### 目标安全逻辑流程

下图是本项目正朝其构建的目标数据流。给定从 JSON 文件读取的检测对象位置，
图中的 `CAL`（校准检查）、`OBS`（观测者健康检查）、`ZONE`（区域检查）及其后的警告/危险分流，由
`evaluate_safety()`（包装了 `check_breaches()`/`request_estop_for()`）驱动，
今天已是真实的。`CAL`/`OBS`/`ZONE` 之前的一切（真实的 Hailo-8 流水线，以及 `OBS` 检查其存活状态的真实观测者进程）和 `STOP`
之后的一切（真实的 CAN 传输）仍是未来工作。

### 高级技术信息

### 检测与执行的边界，以及为何在此尤为重要

在本 README 的所有内容中，这是唯一不仅仅是实现细节的设计决策：本服务的
职责是*判断*是否需要停止并通过 CAN *请求*停止，而真正的、物理层面的电机
断电发生在 [HYDRA-UMC](https://github.com/JuanenRac/HYDRA-UMC) 内部专为该
角色构建并认证的硬件上。这是一项深思熟虑的纵深防御选择——本服务中的软件
缺陷（崩溃、挂起、损坏的帧）最坏情况下退化为"不再发送新的停止请求"，而
不会退化为"机器人现有的安全硬件停止工作"。

### 为何这里没有 `hardware/`、`firmware/`、`os/` 或 `models/`

CM5 + Hailo-8 是现成硬件，没有需要自行设计的板卡，因此——与 Vision AI
Node 系列的其他项目一样——这里不存在 `hardware/`/`firmware/` 文件夹。
`os/`（共享的 HydraOS 镜像）和 `models/`（实际提供给 NPU 的已编译 `.hef`
文件）仅存在于集成父项目 [HYDRA-UMC-VISION-NODE](https://github.com/JuanenRac/HYDRA-UMC-VISION-NODE) 中，因为它持有 CM5 主机镜像和 Hailo-8 设备句柄。

### 已做出的设计决策

* **版本从已安装的包元数据读取，而非硬编码** —— `main.py` 调用 `importlib.metadata.version("hydra-umc-safety-zones")`，而非第二个 `__version__` 字符串，因此 `bump_version.py` 永远只有一处需要修改。

* **使用 AABB 区域，而非网格或凸包** —— 这是仍能让 `check_breaches()` 保持精确且快速的最简单体积；现实中的真实边界很多时候就近似于一个盒子，更丰富的形状可以在以后添加到相同的 `Zone`/`AABB.contains()` 接口之后，而无需改动 `breach.py` 或 `estop.py`。
* **区域边界的包含判定是包含式而非排除式的** —— `AABB.contains()` 将恰好位于边界上的点视为区域内部。对于安全边界而言，这是应当出错的保守方向：它只会导致越界报告更早出现，而绝不会漏报。
* **除非给出 CAN 配置，请求者就是 `NullEStopRequester`** —— 默认只记录、不发送任何内容；`can_estop.py` 和 `hydra_estop.py` 中的 CAN 请求者是可选的，默认关闭，从未在真实总线上运行（见上方的设计边界）。
* **区域与检测数据使用纯 JSON，而非 YAML** —— `pyproject.toml` 的依赖列表仍为 `[]`；`json` 属于标准库，`pyyaml` 是真正的未来工作，等到出现值得为其序列化的真实区域编辑工具时再引入。
* **校准检查在任何越界逻辑之前执行，绝不在之后** —— `evaluate_safety()` 会在校准缺失或过期的那一刻立即返回 `INHIBITED`，甚至在调用 `check_breaches()` 之前。这是刻意为之：过期的校准意味着区域几何本身已不可信，因此针对它运行越界检查的结果同样毫无意义——先检查校准也意味着过期的校准始终会胜过看起来像真实"危险"越界的结果，而不是反过来。
* **缺少 `"calibration"` 键仍可成功加载，只是意味着 `INHIBITED`** —— `load_zone_set()` 绝不会仅因为某个区域文件早于此功能存在、或是手写而没有校准元数据就抛出错误；它按设计在评估阶段安全失败，而不是在加载阶段失败。
* **`--observation`/`"observation"` 仅在接口层面是可选的，在安全层面并非如此** —— 从不传递它的调用方每次都会得到一个诚实的 `INHIBITED`，绝不会崩溃，也绝不会悄悄得到 `READY`；这在为尚未更新的调用方保持解析层向后兼容的同时，关闭了空 `objects` 列表与真实、活动的观测者确认单元已清空这两种情况无法区分的真实漏洞。

## 🖼️ 屏幕截图

在测试台上使用虚构的示例数据截取，背后没有真实的安装。

<p align="center">
  <img src="images/screenshots/check.png" alt="区域检查" width="100%">
</p>

<p align="center"><em>`check`：物体位于危险区内；以及因区域缺少标定而被拒绝的同一检查。</em></p>

## 🔒 安全与防护

| 威胁 | 防御 | 位置 |
|---|---|---|
| 过期或缺失的校准让某个区域悄悄失效 | `evaluate_safety()` 在任何侵入判断之前先检查校准，缺失或过旧时返回 INHIBITED | `calibration.py`, `safety_state.py` |
| 观察端关闭或无响应会让空场景看起来安全 | 没有观察端处于活动且新鲜的证据时，答案是 INHIBITED，绝不是 READY | `observation.py` |
| NaN 或无穷大的数字会使区域永远不触发 | `Point3D` 和 JSON 加载器拒绝非有限数；命令行以退出码 3 和 INHIBITED 结束 | `geometry.py`, `config.py` |
| 调用方发送自己的区域来放宽边界 | 使用 `--zones-file` 时由服务器自己持有区域，拒绝带着自己区域的请求；Bearer 令牌（`SAFETY_ZONES_TOKEN`）按恒定时间比较，请求体上限 1 MiB，同时服务 32 个连接 | `api.py`, `main.py` |

**它绝不做的事：** 触发物理停止，或凭猜测报告 READY。

## 🔌 接口

`serve --decision-log 文件`（或 `SAFETY_ZONES_DECISION_LOG`；`-` 表示标准错误）会为每个 `POST /check` 裁决写一行 JSON，包含时间、状态、原因、配置的哈希以及违规和停止请求的数量。除非指定否则关闭，无法写入的日志绝不会改变裁决。

`GET /state`（与 `POST /check` 相同的令牌）以带有判定时间的 SDK SafetyState 形式返回最新判定，首次判定之前返回 `404`；视觉伺服等使用方读取它，而不是相信调用方的说法。它只保存在内存中。

**区域形状（可选）。** 区域文件中写入 `"geometry": {"shapes": true}` 后，除盒子外还可以使用 `obb`（有向盒）、`cylinder`（垂直圆柱）和 `capsule`（胶囊体）形状的区域。它们默认关闭：未打开开关就使用这些形状的文件会被拒绝，只含盒子的文件与以前完全一样。每种形状都会高估区域而绝不低估，`"mode": "bounding"` 会把每个形状换成包住它的盒子。这些都没有在真实机器人上试过，并且它不知道机器人在哪里，所以机械臂连杆上的胶囊体只是一个固定区域。参见 `docs/GEOMETRY.md`。

**有状态模式（可选）。** `serve --stateful`（或 `SAFETY_ZONES_STATEFUL=1`，或区域文件中的 `"stateful": {"enabled": true}`）增加 `POST /heartbeat`，由观察端证明自己还活着：每次心跳按服务自己的时钟有效几秒，无论观察端写了什么时间，请求也不能再自带观察数据。`GET /events` 在状态变化时以 Server-Sent Events 推送状态，并在裁决或心跳过期时由服务自己发布 INHIBITED；使用方必须把沉默视为不安全。它只存在于内存中，不向 MQTT 发布任何内容，也没有在真实的观察端上试过。默认关闭，这两个路由并不存在。参见 `docs/STATEFUL.md`。

**机器人本体（可选）。** 在区域文件中写入 `"geometry": {"robot_body": true}` 后，`POST /check`（以及 `check --body 文件`）接受 `robotBody`：由正运动学确定的机器人每个线段的两个端点，以及安装方为每个线段声明的半径（没有默认值）。服务在区域的坐标系中构建胶囊体，并以与检测物体相同的速度裕量和分离裕量与区域比较，始终偏保守：每个线段被切分为能包住它的球体，固定种子的测试台会检查胶囊体内任意一点周围的区域都会被判定为越界。默认关闭：此时携带本体的请求会以 `400` 和 INHIBITED 被拒绝（绝不会被忽略），格式错误的本体会使整个请求被拒绝，`required` 会使没有本体的请求变为 INHIBITED。`body-from-fk` 把 `hydra-umc-physics-replica fk --json` 的输出和一个命名线段的文件转换为本体；本服务从不运行该程序。这一切都没有在真实机器人上试过，也不是经认证的安全功能。参见 `docs/ROBOT_BODY.md`。

**A.R.M.O.R. 警报（可选）。** 在区域文件中写入 `"armorAlarm": {"enabled": true}`，服务会从 MQTT 代理读取 `armor/alarm/<node_id>/state`（`pip install "hydra-umc-safety-zones[mqtt]"`），并按你设定的表把每条消息转换为 SDK 的 SafetyState。警报鸣响、面板沉默和损坏的消息会**禁止新的启动**（判定为 INHIBITED，显示在 `armorAlarm` 和 `GET /armor-alarm` 中），但绝不会停止正在运行的机器，安全心跳也不受影响；只有面板报告无警报并且经过可配置的时间后，禁止才会解除。只有开启 `safeStop` 才可能出现 SAFE_STOP，默认关闭。状态必须由 A.R.M.O.R. 签名（`requireSignature`，默认开启，密钥放在仓库之外的文件中）：未签名或签名错误的状态会被拒绝、计数并审计，永远不能解除禁止。默认关闭；未用真实警报试过。参见 `docs/ARMOR_ALARM.md`。

**单元状态文件（可选）。** 区域文件中写入 `"cellState": {"enabled": true}` 后，服务会写出激光、数控和 3D 打印机的 bridge 当作单元状态来读取的文件（`[cell_state] source = "file"`）：只有最近一次裁决为 `READY` 且足够新、并且没有任何保持（hold）时才写 `READY`，第一次裁决之前或裁决不再到来时写 `INHIBITED`，正常停止时写 `SAFE_STOP`，文件不再刷新（服务已终止）时 bridge 将其读作 `SAFE_STOP`。默认关闭；路径和时限都在区域文件中。参见 `docs/CELL_STATE.md`。尚未用真实 bridge 试验。

## ⚙️ 配置

HTTP 服务通过选项配置；其中两项也可以来自环境变量。

| 变量 | 默认值 | 设置内容 |
|---|---|---|
| `--addr` | `127.0.0.1` | API 绑定的地址 |
| `--port` | `8108` | API 端口 |
| `--zones-file` / `SAFETY_ZONES_FILE` | 无 | 服务器固定持有的区域和校准（单元读取 `/etc/hydra-umc-safety-zones/zones.json`） |
| `--token` / `SAFETY_ZONES_TOKEN` | 无 | POST /check 所需的 Bearer 令牌 |
| `--max-observation-age-seconds` | 无 | 请求可为其观察声明的时效上限 |
| `--max-calibration-age-days` | 无 | 校准最长有效天数的上限 |

## 🚀 快速开始

需要 Python 3.10 或更高版本。

```bash
./build.sh  # Linux, macOS (build.bat on Windows)
./run.sh
./run.sh check --zones zones.json --detections detections.json --observation observation.json
./run.sh serve --zones-file zones.json --port 8108
```

## 🧪 测试

运行 `python -m pytest -q tests` 会执行 1448 个自动测试。 不需要硬件，也不需要这台机器以外的任何东西。

CI 运行 `HYDRA_UMC_CI=1 python tools/ci_validate.py`，检查清单、文档、八个 README 和图片。

## 🏗️ 构建与发布

### 前提条件

* `PATH` 中存在 **Python 3.10 或更新版本**（脚本先尝试 `python3`，再回退到 `python`）。
* 目前不需要任何安全/视觉运行时依赖——此阶段**没有任何第三方运行时依赖**（`pyproject.toml` 中 `dependencies = []`）；`pytest` 只是一个开发附加依赖，仅用于真实的测试套件。
* 本地虚拟环境（`.venv/` 下）需要数十 MB 磁盘空间。

### 逐步说明

```bash
# Linux / macOS
./build.sh
```

1. **版本读取** —— 读取并显示项目版本；构建绝不会更改它（只有 `python tools/hydra_project_tool.py bump` 才会提升）。
2. **虚拟环境** —— 若 `.venv/` 不存在则创建；否则复用。
3. **可编辑安装（含 dev 附加依赖）** —— `pip install -e ".[dev]"`，使 `src/` 下的修改立即生效，安装 `pytest`，并注册 `hydra-umc-safety-zones` 控制台入口点。
4. **编译检查** —— `python -m compileall -q src` 对 `src/` 下每个文件进行字节码编译，在整个生态系统范围内捕获语法错误。
5. **真实测试套件** —— `pytest tests/` 运行全部 1448 个测试。

`set -euo pipefail` 会在第一个失败步骤处停止脚本；如果是通过双击而非从已
打开的终端运行的，窗口会保持打开（`Press Enter to close...`）。

```bash
./run.sh
```

在 `.venv` 内定位解释器（同时处理 POSIX 和 Windows 的 `.venv` 目录结构），
运行 `python -m hydra_umc_safety_zones.main`，并转发任何参数。

无参数调用会打印名称 + 版本 + 角色：

```text
HYDRA-UMC-SAFETY-ZONES v0.3.0
Real-time 3D intrusion detection and E-STOP orchestration for robotic safe-working areas.
```

真实的 `check` 子命令需要一个区域文件和一个检测文件，均为纯 JSON，外加一个
可选的观测状态文件。`calibration` 在区域文件中是可选的，命令行的 `--observation`
也是可选的——没有它们会发生什么见下文：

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
// observation.json - 真实证据，证明上面的检测确实来自一个活动的、
// 最近更新过的观测者
{"active": true, "observedAt": "2024-01-15T12:00:00Z", "maxAgeSeconds": 5}
```

这些示例中的日期只是示例：`calibrated_at` 必须足够新以满足 `max_age_days`，`observedAt` 必须在距现在 `maxAgeSeconds` 之内（并带有时区，例如结尾的 `Z`）；按所示日期，今天的结果是 `INHIBITED`，而不是下面的 `DANGER`。

```bash
./run.sh check --zones zones.json --detections detections.json --observation observation.json
```

```text
SAFETY STATE: DANGER - object(s) ['op1'] breached a danger zone
BREACH: object 'op1' inside warning zone 'warn1'
BREACH: object 'op1' inside danger zone 'danger1'
E-STOP REQUESTED: object 'op1' breached danger zone 'danger1' (not asserted - see estop.py)
```

退出码为 `2`（危险，已请求 E-STOP）、`1`（仅警告级越界）、`0`（无越界，校准
有效，观测者活动且新鲜）或 `3`（**Inhibited**——校准缺失/已过期，或观测者
缺失/被禁用/已过期/出错，在任何越界逻辑之前检查）。
以下是故障安全路径的真实示例——使用上面同样的 `detections.json`，但
`zones.json` 完全没有 `"calibration"` 键：

```bash
./run.sh check --zones zones_no_calibration.json --detections detections.json --observation observation.json
```

```text
SAFETY STATE: INHIBITED - no calibration metadata present - zone geometry cannot be trusted
```

退出码为 `3`——注意完全没有 `BREACH`/`E-STOP` 输出，即使 `op1` 同时位于两个
区域内：不可信的区域集合永远不会到达越界检查这一步。完全省略 `--observation`
也会同样安全地失败，即使校准新鲜且没有对象靠近任何区域：

```bash
./run.sh check --zones zones.json --detections detections_clear.json
```

```text
SAFETY STATE: INHIBITED - no observation status provided - cannot confirm the supplied detections reflect a real, active observer
```

```bat
:: Windows - 步骤相同，批处理语法
build.bat
run.bat
run.bat check --zones zones.json --detections detections.json --observation observation.json
```

同样的 `check` 逻辑也可以通过 HTTP 访问,供非 CLI 调用方使用——`zones`/`detections`/`observation` 通过 JSON 请求体传递,而不是文件路径:

```bash
./run.sh serve --addr 127.0.0.1 --port 8108
# 在另一个终端:
curl -s -X POST http://127.0.0.1:8108/check -d '{"zones": {...}, "detections": {...}, "observation": {...}}'
```

完整的命令、参数和退出码参考(包含从真实运行中采集的每个真实状态 `READY`/`WARNING`/`DANGER`/`INHIBITED`)请见 [`docs/CLI_REFERENCE.md`](docs/CLI_REFERENCE.md)。

### 故障排查

* **找不到 `python`/`python3`** —— 安装 Python 3.10+ 并确保其在 `PATH` 中。
* **`compileall` 失败** —— 意味着 `src/` 下确实引入了语法错误；构建会故意在不触及安装的情况下停止。
* **`run.sh`/`run.bat` 提示"未找到 `.venv`"** —— 先至少运行一次 `build.sh`/`build.bat`。
* **可编辑安装过期** —— 删除 `.venv/` 并重新构建；很少需要这样做。
* **`check` 以非零退出码结束** —— 这是真实且正确的行为，而非失败：`1` 表示发现了仅警告级越界，`2` 表示发现了危险级越界并已请求 E-STOP，`3` 表示区域集合的校准缺失/已过期，或观测者状态缺失/被禁用/已过期/出错（故障安全，在任何越界逻辑执行之前检查）。只有 Python 回溯或 JSON 格式错误才是真正的 bug。

## 🩺 故障排除

| 你看到 | 原因 | 处理 |
|---|---|---|
| `SAFETY STATE: INHIBITED` + exit code 3 | 校准或观察缺失或过旧，或文件中的数字不是有限数 | 阅读提示，更新校准或观察文件，然后重新运行 `check` |
| HTTP 401 | 服务器设置了令牌，而请求没带或带错了 | 发送 `Authorization: Bearer <token>` |

## 📂 仓库结构

<p align="center">
  <img src="images/repository-structure.svg" alt="Repository structure of HYDRA-UMC-SAFETY-ZONES" width="100%">
</p>

<details>
<summary>目录树的文本版本</summary>

```text
HYDRA-UMC-SAFETY-ZONES/
├── src/hydra_umc_safety_zones/   源代码
│   ├── __init__.py               包说明与版本
│   ├── geometry.py               真实的 Point3D/AABB 基础类型
│   ├── zones.py                  真实的 ZoneLevel/Zone/ZoneSet 定义
│   ├── shapes.py                 有向盒、圆柱和胶囊体
│   ├── robot_body.py             以胶囊体表示机器人本体（偏保守）
│   ├── fk_input.py               由 fk --json 的输出生成机器人本体
│   ├── breach.py                 真实的区域越界检查
│   ├── calibration.py            真实的校准新鲜度跟踪
│   ├── observation.py            真实的观测者健康跟踪 - 镜像 calibration.py
│   ├── separation_eval.py        按区域的分离距离：已评估安全、已评估不安全或未评估
│   ├── safety_state.py           真实的故障安全决策：READY/WARNING/DANGER/INHIBITED
│   ├── estop.py                  真实的 E-STOP 请求（从不执行）
│   ├── config.py                 真实的区域/检测/观测 JSON 加载
│   ├── config_access.py          区域文件位置与访问检查
│   ├── api.py                    简洁的 JSON/HTTP 接口(基于 stdlib http.server),桥接真实的 `check` 逻辑
│   ├── stateful.py               心跳与推送状态（可选）
│   ├── armor_alarm.py            A.R.M.O.R.警报禁止启动（可选）
│   ├── armor_alarm_mqtt.py       为警报读取提供数据的MQTT链路（可选）
│   ├── signing.py                安全状态的 HMAC 签名（可选）
│   ├── can_estop.py              通过 CAN 的旧急停帧（次要）
│   ├── hydra_estop.py            标识符 0x001 的急停 TRIP（CAN，可选）
│   └── main.py                   入口点 + 真实的 `check` 子命令
├── tests/                        真实测试：几何、越界、校准、观测、safety_state、estop、配置、api、CLI
├── docs/                         文档与安全标准
├── images/                       README 横幅和截图
├── systemd/                      服务单元
├── tools/                        项目工具和 CI 检查
├── .github/                      CI 工作流和 Issue 模板
├── pyproject.toml                包的元数据
├── bump_version.py               显式提升版本
├── bump_manifest_version.py      将 hydra-umc.project.json 的版本与原生版本同步(--sync)
├── build.sh / build.bat          venv + 可编辑安装（含 dev 附加依赖） + 编译检查 + 测试
├── run.sh / run.bat              从本地 venv 运行入口点（转发参数）
├── CHANGELOG.md                  每个版本的变更
├── Dockerfile                    容器镜像
├── build-test.sh                 不修改内容的构建检查
├── hydra-umc.project.json        清单：版本、成熟度、系列
└── test.sh                       运行测试
```

</details>

## 🗺️ 路线图与已知限制

**当前已知限制**

**今天已实现的内容：** 真实的警告/危险区域定义与真实的越界检查
（`geometry.py`/`zones.py`/`breach.py`）、在任何越界逻辑之前就安全故障切换
到 `INHIBITED` 的真实校准新鲜度强制检查（`calibration.py`/`safety_state.py`）、
一个在设计上就恪守检测与执行边界的真实 E-STOP*请求*流水线（`estop.py`）、
一个基于区域/检测 JSON 文件的真实 `check` CLI 子命令，以及 1448 个通过的
测试——完整的真实构建/运行输出见 [`CHANGELOG.md`](CHANGELOG.md)。

**仍待完成的内容（顺序不分先后，无既定时间表）：**

* 基于 Hailo-8 空间分割的真实 3D 占用地图，用于真正产生 `check` 目前作为
  JSON 输入所期望的检测对象位置。
* 机器人自身结构的动态自遮挡屏蔽。
* 面向 [HYDRA-UMC](https://github.com/JuanenRac/HYDRA-UMC) 的、实现
  `EStopRequester` 的真实 CAN 传输——`estop.py` 已经定义了真实实现需要满足
  的接口。
* 任何真正的安全认证工作（上方 ISO 13849-1 徽章表达的是目标，而非已完成的认证）。

## 🌍 语言

本 README 和仓库文档提供八种语言：英语、西班牙语、德语、法语、意大利语、日语、中文和葡萄牙语（葡萄牙）。它们同时编写，并由 CI 检查八个文件拥有相同的章节和相同的链接。 本仓库没有自己的界面或消息目录，因此没有需要翻译的界面文字。

## 🔗 相关项目

本项目是同一作者(JuanenRac / Electro Hobby 3D)打造的 HYDRA-UMC 机器人生态系统的一部分。值得了解,因为某个请求实际上可能是关于这些项目之一,而非本仓库本身。

**父项目**
- **[HYDRA-UMC-VISION-NODE](https://github.com/JuanenRac/HYDRA-UMC-VISION-NODE)** — 面向 Hailo-8 视觉流水线的集成中枢,具备逐阶段的真实硬件就绪检测;本仓库是其自身感知流水线中一个具体阶段或消费者所属的父项目。

**兄弟项目** —— HYDRA-UMC-VISION-NODE 自身 Hailo-8 感知流水线中的其他阶段/消费者
- **[HYDRA-UMC-VISION-STREAMER](https://github.com/JuanenRac/HYDRA-UMC-VISION-STREAMER)** — 具备真实 HailoRT 集成边界的真实 GStreamer 流水线 + MediaMTX 配置生成器。
- **[HYDRA-UMC-DETECTION-HEF](https://github.com/JuanenRac/HYDRA-UMC-DETECTION-HEF)** — 具备 Hailo 架构/校验和安全加载验证的真实编译模型注册表。
- **[HYDRA-UMC-VISUAL-SERVOING-API](https://github.com/JuanenRac/HYDRA-UMC-VISUAL-SERVOING-API)** — 以区域状态为授权条件的 Position-Based Visual Servoing 修正律;尚无摄像头位姿估计。

**直接相关**
- **[HYDRA-UMC](https://github.com/JuanenRac/HYDRA-UMC)** — 机器人手臂主板设计——NVIDIA Jetson Orin NX 主机 + 双核 STM32H757(CM5 保留为试验台),目标是通过 CAN-OTA/SPI-OTA 协调最多 8 条工具臂(固件处于早期阶段,尚无已组装的电路板);本项目可以请求 E-STOP,但固件目前还没有 E-STOP 通路。

**生态系统中的其他项目**

*核心硬件与平台*
- **[HYDRA-UMC-OS](https://github.com/JuanenRac/HYDRA-UMC-OS)** — 面向 CM5 的可复现 Raspberry Pi OS 产品层——只读代理、经过验证的配置/配置文件、WiFi 首次配网。
- **[HYDRA-UMC-SDK](https://github.com/JuanenRac/HYDRA-UMC-SDK)** — 每个桥接都据此校验自身指令的共享 JSON-Schema 契约与软件作业门限边界(并非经认证的安全功能)。
- **[HYDRA-UMC-CONNECTOR-HUB](https://github.com/JuanenRac/HYDRA-UMC-CONNECTOR-HUB)** — 面向外部机器连接器的声明式适配器清单注册与校验工具；把 SDK 自身的契约理念扩展到外部机器，而不取代工业网关类项目。

*核心后端与客户端*
- **[HYDRA-UMC-SERVER](https://github.com/JuanenRac/HYDRA-UMC-SERVER)** — 每个控制客户端真正通信的真实无头后端(REST/WebSocket)。
- **[HYDRA-UMC-STUDIO](https://github.com/JuanenRac/HYDRA-UMC-STUDIO)** — 具有实时多机器人 3D 可视化的网页控制面板。
- **[HYDRA-UMC-SUITE](https://github.com/JuanenRac/HYDRA-UMC-SUITE)** — 面向多台服务器的桌面(PySide6)集群指挥中心，打包为独立可执行文件。
- **[HYDRA-UMC-ANDROID-CONTROL](https://github.com/JuanenRac/HYDRA-UMC-ANDROID-CONTROL)** — 具有生物识别登录和配对 Wear OS 伴侣应用的原生 Android 控制应用。
- **[HYDRA-UMC-IOS-CONTROL](https://github.com/JuanenRac/HYDRA-UMC-IOS-CONTROL)** — 具有实时 WebSocket 同步的 iOS/iPadOS 控制应用(SwiftUI)。
- **[HYDRA-UMC-DSI](https://github.com/JuanenRac/HYDRA-UMC-DSI)** — 面向机载 7 英寸 DSI 触摸屏的原生触控界面，直接嵌入 CM5 本体。
- **[HYDRA-UMC-EDITOR-URDF](https://github.com/JuanenRac/HYDRA-UMC-EDITOR-URDF)** — 将完成的模型推送到 STUDIO 自身目录的桌面版图形化 URDF 创建/编辑工具。
- **[HYDRA-UMC-EDITOR-STL](https://github.com/JuanenRac/HYDRA-UMC-EDITOR-STL)** — 桌面 STL 模型编辑器，在 HYDRA-UMC-EDITOR-URDF 编辑的同一模型目录中变换/替换/移除/添加真实部件。
- **[HYDRA-UMC-BRIDGE-AMR](https://github.com/JuanenRac/HYDRA-UMC-BRIDGE-AMR)** — 通过 VDA 5050 MQTT 发布者为 AGV/AMR 车队提供的协调边界(仅针对仿真车队测试)。
- **[HYDRA-UMC-BRIDGE-CNC](https://github.com/JuanenRac/HYDRA-UMC-BRIDGE-CNC)** — 具备 GRBL 状态/控制字节访问能力的高层 CNC 单元协调器(仅针对模拟器测试)。
- **[HYDRA-UMC-BRIDGE-DROIDS](https://github.com/JuanenRac/HYDRA-UMC-BRIDGE-DROIDS)** — 面向足式/人形机器人的协调边界,带有 Boston Dynamics Spot 指令发送器(仅针对模拟器测试)。
- **[HYDRA-UMC-BRIDGE-LASER](https://github.com/JuanenRac/HYDRA-UMC-BRIDGE-LASER)** — 读取 3 路钥匙/外壳/联锁 GPIO 信号的激光单元协调器(仅针对模拟芯片测试;无法使激光器上膛或发射)。
- **[HYDRA-UMC-BRIDGE-OPENPNP](https://github.com/JuanenRac/HYDRA-UMC-BRIDGE-OPENPNP)** — 面向 OpenPnP 贴片机板级流程的安全高层协调器。
- **[HYDRA-UMC-BRIDGE-PRINTER3D](https://github.com/JuanenRac/HYDRA-UMC-BRIDGE-PRINTER3D)** — 面向 Moonraker/Klipper 3D 打印机的安全协调边界，具备真实的受控作业指令。
- **[HYDRA-UMC-BRIDGE-ROS2](https://github.com/JuanenRac/HYDRA-UMC-BRIDGE-ROS2)** — 带有惰性导入 rclpy ROS 2 传输层的协调器(尚未在 ROS 2 环境中运行)。
- **[HYDRA-UMC-BRIDGE-UAV](https://github.com/JuanenRac/HYDRA-UMC-BRIDGE-UAV)** — 面向搭载摄像头的无人机的协调边界,带有 MAVLink 指令发送器(仅针对模拟器测试)。

*URTC 工具平台*
- **[URTC](https://github.com/JuanenRac/URTC)** — 面向实体 Universal Robot Tool Controller 板卡的固件，通过 CAN 总线支持 25 种以上工具配置。
- **[URTC-FLASHER](https://github.com/JuanenRac/URTC-FLASHER)** — 面向 URTC 板卡的桌面图形烧录工具，支持 CAN-OTA 以及全芯片 SWD/JTAG。
- **[URTC-TESTER](https://github.com/JuanenRac/URTC-TESTER)** — 面向 URTC 板卡的桌面实时 CAN 总线诊断工具，每种工具配置对应一个面板。
- **[URTC-WEB-STUDIO](https://github.com/JuanenRac/URTC-WEB-STUDIO)** — 通过 Web Serial API 实现的浏览器版 URTC-TESTER 替代方案，无需本地安装。
- **[URTC-GATEWAY](https://github.com/JuanenRac/URTC-GATEWAY)** — URTC CAN 总线前的网关：允许的标识符列表、速率限制和会话密钥；软件已在计算机上测试，尚未在真实总线上测试。

*认知 AI 节点(Hailo-10)*
- **[HYDRA-UMC-COGNITIVE-NODE](https://github.com/JuanenRac/HYDRA-UMC-COGNITIVE-NODE)** — 面向 Hailo-10 认知流水线(LLM/VLA/语音编排)的集成中枢。
- **[HYDRA-UMC-VLA-ENGINE](https://github.com/JuanenRac/HYDRA-UMC-VLA-ENGINE)** — 面向 Vision-Language-Action 模型的真实动作 token 编解码与轨迹生成。
- **[HYDRA-UMC-VOICE-UI](https://github.com/JuanenRac/HYDRA-UMC-VOICE-UI)** — 具备受限、需确认的 Watch 中继的真实语音前端(VAD + 意图解析)。
- **[HYDRA-UMC-SEMANTIC-PLANNER](https://github.com/JuanenRac/HYDRA-UMC-SEMANTIC-PLANNER)** — 基于真实规则的任务分解，以及针对 MCU 错误码的语义化错误恢复。
- **[HYDRA-UMC-DOCS-QA](https://github.com/JuanenRac/HYDRA-UMC-DOCS-QA)** — 面向本生态系统自身 Markdown 文档的真实纯标准库 TF-IDF 文档检索。
- **[HYDRA-UMC-LOCAL-TECHNICIAN](https://github.com/JuanenRac/HYDRA-UMC-LOCAL-TECHNICIAN)** — 面向生态系统自身的本地、按策略门控的 AI 维护技师——观察、诊断并提出修复建议;两个最高风险等级目前特意尚未实现。

*编排与集群*
- **[HYDRA-UMC-ORCHESTRATOR](https://github.com/JuanenRac/HYDRA-UMC-ORCHESTRATOR)** — 具备真实 gRPC/Protobuf 健康报告契约与任务状态机的集成中枢。
- **[HYDRA-UMC-JOB-DISPATCHER](https://github.com/JuanenRac/HYDRA-UMC-JOB-DISPATCHER)** — 基于真实 HTTP API 的真实优先级任务队列，支持去重。
- **[HYDRA-UMC-NODE-HEALING](https://github.com/JuanenRac/HYDRA-UMC-NODE-HEALING)** — 具备重试/退避与身份不匹配检测的真实基于 gRPC 的车队健康看门狗。
- **[HYDRA-UMC-PATH-PLANNER-3D](https://github.com/JuanenRac/HYDRA-UMC-PATH-PLANNER-3D)** — 具备真实障碍物/工作空间碰撞校验的真实基于 RRT 的三维路径规划器。
- **[HYDRA-UMC-SWARM-SYNC](https://github.com/JuanenRac/HYDRA-UMC-SWARM-SYNC)** — 经过多单元收敛属性测试的真实 CRDT LWW-Element-Map 状态同步。

*数字孪生与仿真*
- **[HYDRA-UMC-TWIN](https://github.com/JuanenRac/HYDRA-UMC-TWIN)** — 面向数字孪生引擎的集成中枢，具备真实的版本兼容性同步契约。
- **[HYDRA-UMC-HIL-BRIDGE](https://github.com/JuanenRac/HYDRA-UMC-HIL-BRIDGE)** — 在仿真与真实硬件之间带有软件碰撞联锁的硬件在环路由器(未在真实硬件上测试)。
- **[HYDRA-UMC-PHYSICS-REPLICA](https://github.com/JuanenRac/HYDRA-UMC-PHYSICS-REPLICA)** — 面向真实 URDF 子集的真实正向运动学与关节限位校验。
- **[HYDRA-UMC-SYNTHETIC-DATA-GEN](https://github.com/JuanenRac/HYDRA-UMC-SYNTHETIC-DATA-GEN)** — 具备 YOLO/COCO 标注导出功能的真实程序化 2D 场景生成器。

*数据与分析*
- **[HYDRA-UMC-DATALAKE](https://github.com/JuanenRac/HYDRA-UMC-DATALAKE)** — 具备真实数据摄入/查询 HTTP API 的真实 sqlite3 时序数据存储。
- **[HYDRA-UMC-ANOMALY-DETECTOR](https://github.com/JuanenRac/HYDRA-UMC-ANOMALY-DETECTOR)** — 具备漂移监测能力的真实 FFT + 统计基线异常检测器。
- **[HYDRA-UMC-PRODUCTION-REPORTS](https://github.com/JuanenRac/HYDRA-UMC-PRODUCTION-REPORTS)** — 基于 DATALAKE 历史数据的真实 OEE/可用率计算，支持可复现的 CSV 导出。
- **[HYDRA-UMC-TELEMETRY-COLLECTOR](https://github.com/JuanenRac/HYDRA-UMC-TELEMETRY-COLLECTOR)** — 面向 DATALAKE 的真实 CAN/WebSocket 数据摄入管道，支持序列去重。

*工业网关*
- **[HYDRA-UMC-GATEWAY-INDUSTRIAL](https://github.com/JuanenRac/HYDRA-UMC-GATEWAY-INDUSTRIAL)** — 中继至工业协议的集成中枢，具备真实的指令白名单/背压控制层。
- **[HYDRA-UMC-OPCUA-SERVER](https://github.com/JuanenRac/HYDRA-UMC-OPCUA-SERVER)** — 经真实二进制协议客户端会话验证的真实 OPC-UA 地址空间。
- **[HYDRA-UMC-MQTT-BROKER](https://github.com/JuanenRac/HYDRA-UMC-MQTT-BROKER)** — 具备可选按客户端认证与主题 ACL 的真实 MQTT 代理。
- **[HYDRA-UMC-MTCONNECT-ADAPTER](https://github.com/JuanenRac/HYDRA-UMC-MTCONNECT-ADAPTER)** — 具备降级模式输出的真实 MTConnect `/probe` 与 `/current` XML 端点。

*辅助工具与生态系统运维*
- **[HYDRA-UMC-DASHBOARD-AI](https://github.com/JuanenRac/HYDRA-UMC-DASHBOARD-AI)** — 基于 DATALAKE/ANOMALY-DETECTOR 的智能摘要与异常高亮面板，具备诚实的统计回退机制。
- **[HYDRA-UMC-TOOL-CLI](https://github.com/JuanenRac/HYDRA-UMC-TOOL-CLI)** — 具备真实、稳定退出码契约的车队 CLI，是 HYDRA-UMC-SERVER 自身 API 的真实在线客户端。
- **[HYDRA-UMC-WATCH](https://github.com/JuanenRac/HYDRA-UMC-WATCH)** — 带有触觉提醒模式与配对手机语音中继的 WearOS 伴侣应用(尚未在实体手表上运行)。
- **[URTC-SMART-RACK](https://github.com/JuanenRac/URTC-SMART-RACK)** — 面向板卡安装机架的固件，具备真实的工具 ID 解码与 Smart Idle 预热逻辑。
- **[URTC-VISION-TOOL](https://github.com/JuanenRac/URTC-VISION-TOOL)** — 面向热成像/RGB 检测工具头的固件及真实 Python 视觉伴侣程序。
- **[HYDRA-UMC-UPDATER](https://github.com/JuanenRac/HYDRA-UMC-UPDATER)** — 发现、克隆并更新本生态系统中每个仓库的管理类桌面工具。
- **[HYDRA-UMC-OS-REBUILDER](https://github.com/JuanenRac/HYDRA-UMC-OS-REBUILDER)** —— 构建即刻可烧录、预装生态系统最新版本的 CM5 镜像的 Windows/Linux 桌面工具,具备类似 Raspberry Pi Imager 风格的首次启动 Wi-Fi/用户/SSH 配置。
- **[HYDRA-UMC-OPS-AGENT](https://github.com/JuanenRac/HYDRA-UMC-OPS-AGENT)** — 维护事件协调器：一个低权限的边缘角色采集经过脱敏的库存/健康快照，一个控制面角色以只读方式渲染它，并请求某个 AI 提供方给出诊断建议——从不应用补丁，也从不部署任何内容。
- **[HYDRA-UMC-DEV-SERVER](https://github.com/JuanenRac/HYDRA-UMC-DEV-SERVER)** — 可复现的开发主机（Raspberry Pi 5 / CM5），保存整个生态系统的源代码，并在持久队列下运行有界的构建/测试任务；这是专用的开发角色，明确区别于运行中的 CM5。

## 📚 文档

更多阅读：

* [生态系统的安全基线](https://github.com/JuanenRac/HYDRA-UMC-DOCS/blob/main/docs/SECURITY_BASELINE.md)
* [生态系统的威胁模型](https://github.com/JuanenRac/HYDRA-UMC-DOCS/blob/main/docs/THREAT_MODEL.md)
* [本仓库的更新日志](CHANGELOG.md)
* [本仓库的许可证](LICENSE.md)

## 🤝 参与贡献与社区

* 提交 pull request 之前，请运行 `HYDRA_UMC_CI=1 py -3 tools/ci_validate.py`（或 `HYDRA_UMC_CI=1 python3 tools/ci_validate.py`）：它必须输出 `CI_VALIDATION=PASS`。此检查不要运行 `build.sh` 或 `build.bat`；构建不是检查。
* 八个 README 由 HYDRA-UMC-DOCS 中的同一个源生成；请勿手工编辑。修改源文件，再用 `tools/make_readmes.py` 重新生成。
* 不要在 README 中声称尚未运行过的内容：属实时请写“仅模拟”或“尚未在硬件上试过”。
* 请参阅 [CONTRIBUTING.md](CONTRIBUTING.md)、[行为准则](CODE_OF_CONDUCT.md)、[SECURITY.md](SECURITY.md) 和 [SUPPORT.md](SUPPORT.md)。

## 👤 作者

**JuanenRac (Electro Hobby 3D)** · electrohobby3d@gmail.com

## 📜 许可证

GPL-3.0-or-later - [LICENSE](LICENSE).
