# Solana DEX Routing Engine

[![License: Commercial / 299 USDC](https://img.shields.io/badge/License-Commercial%20%7C%20299%20USDC-2775CA?logo=solana&logoColor=white)](#licensing--commercial-access)
[![Client Signer: Open Source (Rust)](https://img.shields.io/badge/Client%20Signer-Open%20Source%20(Rust)-orange?logo=rust&logoColor=white)](client-signer/)
[![Evaluation Script: Open Source (Python)](https://img.shields.io/badge/Evaluation%20Script-Open%20Source%20(Python)-blue?logo=python&logoColor=white)](scripts/check-market.py)
[![Solana Mainnet](https://img.shields.io/badge/Network-Solana%20Mainnet-14F195?logo=solana&logoColor=white)](https://explorer.solana.com/tx/2cpNd9jjf4QEMoUcFngaC172QHDKNjuxLwsbU1KHGGaC54x2VyGrE2CnmPp33JGpBEfyrf7SmL5o4v2TQtABgQKc)
[![AI Agent Skill](https://img.shields.io/badge/AI%20Agent%20Skill-SKILL.md-blueviolet)](SKILL.md)

A high-performance, low-level Rust execution engine for calculating, quoting, and routing atomic multi-hop swap cycles across decentralized exchanges on Solana.

> **Finalized Publisher Record on Solana Mainnet:**  
> Verified transaction: [`2cpNd9jjf4QEMoUcFngaC172QHDKNjuxLwsbU1KHGGaC54x2VyGrE2CnmPp33JGpBEfyrf7SmL5o4v2TQtABgQKc`](https://explorer.solana.com/tx/2cpNd9jjf4QEMoUcFngaC172QHDKNjuxLwsbU1KHGGaC54x2VyGrE2CnmPp33JGpBEfyrf7SmL5o4v2TQtABgQKc) (Slot `487137974`).  
> Binds this repository (`fly-go-fly/solana-dex-routing-engine`) to merchant wallet `DNyBUb8kpev1rHAH4nbeRUKBY3LwYePJZj1YcKNG2Dj3`, merchant USDC ATA `BufQ2xxv9J5Uk4HeNSKLBusqkN9Y6LwGZhcCbALDhuP4`, and licensing program `Epkj9d6m2kvFmdAtCugaae6zdecfJxi1bbPnSwd4e1Dy`.

<div align="center">
  <br />
  <img src="assets/terminal-demo.svg" alt="Solana DEX Routing Engine Terminal Benchmark" width="100%" />
  <p align="center"><em>Figure 1: Illustrative execution sample of the offline benchmark at reference slot 310842190. Live runtime output depends on current Solana cluster state and public RPC latency.</em></p>
  <br />
</div>

---

## Architecture Overview

The engine is engineered around modularity and zero-trust key isolation:

```mermaid
flowchart TD
    subgraph DataPlane ["Data Plane (In-Memory Engine)"]
        RPC["Solana RPC / gRPC Stream"] --> Quoter["Fast In-Memory Quoter"]
        Pools["Configured DEX & AMM Pools"] --> Quoter
        Quoter --> RouteCalc["Optimal Cycle Calculator"]
    end

    subgraph SecurityBoundary ["Security Isolation"]
        RouteCalc -->|"Unsigned Packet"| Signer["Isolated Client Signer"]
        Signer -->|"Signed Transaction"| BundleSender["Transaction Sender (Relay / Direct)"]
    end

    subgraph Settlement ["On-Chain Settlement (Solana Mainnet)"]
        BundleSender --> Router["Atomic CPI Router"]
        Router --> TokenAccounts["SPL Token Accounts"]
        LicProg["License Program (Epkj9d...e1Dy)"] -.->|"Verifies Wallet PDA"| Router
    end
```

### Key Highlights

* **Isolated Signer Security Model:** The core routing and quoting binaries do not manage or store private keys. Transaction assembly produces strictly unsigned transaction payloads, which are validated and signed exclusively by the open-source client signer according to operator-defined program whitelists.
* **Optimized In-Memory Curve Math:** Dedicated SIMD-accelerated math kernels for constant-product (CPMM / AMM v4), concentrated liquidity (CLMM / Whirlpools), dynamic discretized bins (DLMM), and bonding curves.
* **Protocol-Agnostic Execution:** Supports multi-hop atomic cycles (WSOL &rarr; Token A &rarr; Token B &rarr; WSOL) across operator-configured liquidity pools. Route planning, pool discovery, and target AMM algorithms are fully customizable.
* **Policy-Enforced Signing:** Open-source signer inspects every compiled instruction against an operator whitelist before appending cryptographic signatures. Unexpected transfers or unapproved program interactions trigger an immediate transaction rejection.
* **On-Chain Cryptographic Licensing:** Commercial licenses are registered directly on Solana Mainnet via program PDA verification (`Epkj9d6m2kvFmdAtCugaae6zdecfJxi1bbPnSwd4e1Dy`), ensuring tamper-proof proof-of-purchase.
* **AI Agent Ready:** Full [SKILL.md](SKILL.md) specification included for pre-purchase evaluation, checksum verification, and on-chain license verification via AI coding assistants (Antigravity, Cursor, Claude Code, Codex, Windsurf).
* **Zero Bloat / No Cloud Dependency:** Pure self-hosted Linux x86-64 executable with low CPU/memory footprint.

---

## Supported DEX Protocols & Liquidity Models

The routing engine features native, in-memory math kernels for curve evaluation across leading Solana DEX protocols:

| Protocol | Version / Type | Math Kernel | In-Memory Account State Model |
| :--- | :--- | :--- | :--- |
| **Raydium** | AMM v4 (`675kPX9...`) | Constant Product ($x \cdot y = k$) | OpenOrders + Pool Reserves |
| **Raydium** | CPMM (`CPMMoo8...`) | Constant Product w/ Trading Fee | State Account + Vault Balances |
| **Raydium** | CLMM (`CAMMCzo...`) | Concentrated Liquidity (Ticks) | Bitmap + Active Tick Array |
| **Orca** | Whirlpools (`whirLbMi...`) | Concentrated Liquidity ($L \cdot \sqrt{P}$) | TickArray + Position State |
| **Meteora** | DLMM (`LBUZKhR...`) | Dynamic Discretized Bins | Active Bin Arrays + Reserve Balances |
| **Pump.fun** | Bonding Curve (`6EF8rrect...`) | Virtual Token / Virtual SOL Curve | BondingCurve State |

> [!NOTE]
> Quoting throughput and round-trip execution latency depend on host hardware specifications (CPU frequency, memory bandwidth), host OS scheduling, network distance to RPC/gRPC providers, and cluster slot congestion.

---

## IPC Wire Protocol Specification

For modular integration with custom signing pipelines or trading bots, the closed routing core communicates with the open-source client signer over a local Unix domain socket:

* **Socket Transport:** Unix Domain Socket stream (`/run/solana-dex/routing.sock`)
* **Serialization Format:** Bincode / Raw Solana `VersionedMessage` wire payload
* **Packet Structure:**
  ```rust
  #[derive(Serialize, Deserialize, Debug)]
  pub struct CandidateSwapPacket {
      /// Protocol version identifier
      pub version: u8,
      /// Unique candidate cycle identifier (UUIDv4)
      pub cycle_id: [u8; 16],
      /// Serialized Solana VersionedMessage ready for signature verification
      pub raw_message: Vec<u8>,
      /// Pre-calculated expected profit metrics (lamports)
      pub expected_gross_profit: u64,
      pub jito_tip_lamports: u64,
      /// Target expiration slot
      pub valid_until_slot: u64,
  }
  ```
* **Security Contract:** The engine delivers strictly unsigned transaction messages. The open-source client signer validates instruction program IDs and enforces Jito tip limits against operator policy before attaching any cryptographic signature. Instructions calling approved router programs delegate execution to that program's on-chain bytecode.

---

## Key Custody & Security Architecture

The product implements a strict two-tier architecture separating proprietary computational IP from operator key custody:

```
+----------------------------------------------+                 +----------------------------------------------+
|       Routing Engine Core (Closed IP)        |   Unix Socket   |     Isolated Client Signer (Open-Source)     |
|  - In-memory orderbook & pool parser         | --------------> |  - Holds operator trading keypair            |
|  - In-memory cyclic routing quoter           | Unsigned Packet |  - Enforces strict Instruction Whitelist     |
|  - Assembles raw unsigned VersionedMessage   |  (IPC / Socket) |  - Signs & broadcasts to configured relay    |
|  - Decoupled from private keys               |                 |  - Full Rust source in client-signer/        |
+----------------------------------------------+                 +----------------------------------------------+
```

### 1. Key Decoupling in Core Engine
The pre-compiled routing engine binary acts purely as a data-plane quoter and instruction assembler. It is configured without keypairs in `engine.toml`, handling no signing authority, and outputs raw unsigned candidate transaction packets over a local Unix domain socket (`/run/solana-dex/routing.sock`).

### 2. Open-Source Policy Enforcer (`client-signer/`)
All cryptographic signing and transaction dispatch are handled by the open-source client signer provided in [`client-signer/`](client-signer/). Operators can inspect the full Rust source code and compile it locally.
* **Instruction Whitelisting:** Prior to signing any transaction, the signer validates compiled instruction program IDs against an operator-defined policy:
  * Allowed: Calls to operator-approved router programs, compute budget instructions, and tip payments to approved accounts up to `max_tip_lamports`.
  * Blocked: Any unexpected top-level token transfer, token approval, authority delegation, or interaction with unapproved programs triggers an immediate packet drop.
* **Trust Model & OS-Level Isolation:** Key custody is protected by OS-level process isolation and Unix socket permissions separating the unprivileged computational core from the signer. Unix domain socket file access permissions are not set programmatically by `main.rs` or `ipc.rs`; they are governed by the hosting OS environment (e.g. systemd `SocketMode=0660` / `RuntimeDirectoryMode=0750`, process umask, or dedicated group ownership). Transaction execution delegates on-chain execution to permitted router programs; operators must verify and audit any router program IDs whitelisted in `signer.toml`.

### 3. Open Evaluation Tooling (`scripts/check-market.py`)
The evaluation and benchmark runner is committed as an open-source Python script in [`scripts/check-market.py`](scripts/check-market.py). Operators can review its source code directly on GitHub to verify that it performs purely read-only RPC queries and local simulations without touching disk credentials or environment variables.

### 4. Integrity & Audit Attestation
* **VirusTotal Multi-Engine Report:** Public evaluation binaries and release archives are scanned across 70+ security engines with zero detections ([VirusTotal Clean Report](https://www.virustotal.com/gui/file/060e6c30ff776f7728ad958cdde80e11ca52fc7507a855c3ab244268a99b68c7)).
* **Local Verification:** Detailed SHA-256 hashes, security policies, and vulnerability reporting procedures are maintained in [SECURITY.md](.github/SECURITY.md).

---

## Free Offline Demo & Simulation

A standalone evaluation kit is available to benchmark quoting throughput and verify local simulation before purchasing a license.

### Requirements

* Linux x86-64 (Ubuntu 22.04 / 24.04 or WSL2)
* Python 3.11+
* Free access to any public Solana Mainnet RPC endpoint

### Download & Run

Download the standalone evaluation package and checksum:
* **Direct from GitHub Releases:**
  * [Download `demo.tar.gz`](https://github.com/fly-go-fly/solana-dex-routing-engine/releases/download/v1.0.0/demo.tar.gz)
  * [Download `demo.tar.gz.sha256`](https://github.com/fly-go-fly/solana-dex-routing-engine/releases/download/v1.0.0/demo.tar.gz.sha256)
* **Storefront Mirror:**
  * [Download `demo.tar.gz` (Mirror)](https://checkout.perpdexf.online/demo.tar.gz) · [`demo.tar.gz.sha256`](https://checkout.perpdexf.online/demo.tar.gz.sha256)

Run this verification and benchmark command directly from the root of the cloned repository:

```bash
# 1. Download evaluation package and verification checksum
curl -sSLO https://github.com/fly-go-fly/solana-dex-routing-engine/releases/download/v1.0.0/demo.tar.gz
curl -sSLO https://github.com/fly-go-fly/solana-dex-routing-engine/releases/download/v1.0.0/demo.tar.gz.sha256

# 2. Verify archive integrity
sha256sum --check --strict demo.tar.gz.sha256

# 3. Extract evaluation binaries into working directory
tar -xzf demo.tar.gz

# 4. Run open evaluation script directly from repository root
python3 scripts/check-market.py --format demo
```

### What the Demo Validates

1. **Live Mainnet Quoting:** Connects to a recent finalized Solana slot, indexes active pool states, and calculates real-time 2-hop and 3-hop swap cycles against live market depth.
2. **Local VM Simulation:** Assembles two test swap packets against fixed local fixtures and executes them inside an embedded Solana VM (LiteSVM/Solders). This benchmarks local instruction assembly and compute-unit consumption without broadcasting transactions.

> [!NOTE]
> The demo submits zero transactions, requires no wallet connection, and consumes no on-chain fees.

---

## Configuration Reference

The system provides decoupled sample configuration templates separating the data-plane engine from operator key custody:

### 1. Engine Core Configuration (`engine.example.toml`)
Configures the routing, quoter, and network data-plane. **Contains zero private keys.**

```toml
dry_run = true
license_key = "YOUR_LICENSE_KEY_OR_PUBLIC_KEY"

[network]
rpc_url_env = "SOLANA_ARB_RPC_URL"
stream_provider = "yellowstone_grpc"
stream_key_env = "SOLANA_ARB_STREAM_TOKEN"
stream_endpoint_env = "SOLANA_ARB_STREAM_ENDPOINT"

# Network refresh intervals: operators must configure intervals matching provider SLA and rate limits:
# index_refresh_seconds = <REQUIRED_INDEX_REFRESH_SECONDS>
# blockhash_refresh_ms = <REQUIRED_BLOCKHASH_POLL_INTERVAL_MS>
# bank_refresh_ms = <REQUIRED_BANK_CACHE_REFRESH_MS>

[ipc]
# Local Unix domain socket for passing unsigned candidate swap packets to client-signer
socket_path = "/run/solana-dex/routing.sock"

[execution]
# Operator public wallet address (Base58) used for on-chain ATA calculation and route derivation
payer_pubkey = "YOUR_PUBLIC_WALLET_ADDRESS"
alt = "YOUR_ADDRESS_LOOKUP_TABLE_PUBKEY"
additional_alts = []

# Operational risk policies (reserves, sizing, and loss boundaries):
# Operators MUST specify these values in accordance with their capital allocation and risk model.
# native_reserve_lamports = <REQUIRED_MIN_SOL_RESERVE_IN_LAMPORTS>

[fees]
# Fee and tip policies:
# Operators configure transaction priority fees and maximum tip limits according to cluster congestion.
# priority_micro_lamports = <REQUIRED_COMPUTE_UNIT_PRICE_MICRO_LAMPORTS>
# max_tip_lamports = <REQUIRED_MAX_TIP_CEILING_LAMPORTS>

[sender]
provider = "jito_bundle"
```

### 2. Client Signer Configuration (`signer.example.toml`)
Used exclusively by the open-source client signer in [`client-signer/`](client-signer/). **Holds operator keypair and enforces instruction whitelist.**

```toml
# Operator trading wallet keypair (JSON array format, chmod 0600)
keypair_path = "/etc/solana-signer/live-keypair.json"

# Local Unix Domain Socket matching engine.toml
ipc_socket_path = "/run/solana-dex/routing.sock"

# Solana Mainnet RPC endpoint for broadcast and state verification
rpc_url = "https://your-mainnet-rpc.example.com"

# Optional: Jito Block Engine HTTPS endpoint for private bundle submission
jito_block_engine_url = "https://your-jito-block-engine.example.com"

# Maximum allowable Jito tip per atomic arbitrage cycle (in lamports).
# Mandatory protective ceiling: the signer refuses to sign any transaction exceeding this cap.
# Values <= 0 are rejected by the policy enforcer.
max_tip_lamports = 0  # REQUIRED: Specify positive cap in lamports before running

# Strict Instruction Whitelist: Only calls to approved router programs are permitted.
allowed_router_programs = [
    "Epkj9d6m2kvFmdAtCugaae6zdecfJxi1bbPnSwd4e1Dy"
]

# Strict Whitelist of approved Jito tip recipient accounts
allowed_tip_accounts = [
    "96gYZGLnJYVFmbjzopPSU6QiEV5fGqZNyN9nmNhvrZU5",
    "HFqU5x63VTqvQss8hp11i4wVV8bD44PvwucfZ2bU7gRe",
    "Cw8CFyM9FkoMi7K7Crf6HNQqf4uEMzpKw6QNghXLvLkY",
    "ADaUMid9yfUytqMBgopwjb2DTLSokTSzL1zt6iGPaS49",
    "DfXygSm4jCyNCybVYYK6DwvWqjKee8pbDmJGcLWNDXjh",
    "ADuUkR4vqLUMWXxW9gh6D6L8pMSawimctcNZ5pGwDcEt",
    "DttWaMuVvTiduZRnguLF7jNxTgiMBZ1hyAumKUiL2KRL",
    "3AVi9Tg9Uo68tJfuvoKvqKNWKkC5wPdSSdeBnizKZ6jT"
]
```

> [!NOTE]
> Production deployment specifications (systemd daemon units, automated Address Lookup Table creation tooling, and post-session transaction reconciliation reports) are provided in the licensed distribution package.

---

## Licensing & Commercial Access

The full commercial engine is licensed perpetually per Solana wallet on Mainnet.

* **Price:** `299 USDC` (one-time activation for one wallet).
* **Payment Flow:** Atomic transaction on Solana Mainnet that transfers the fee and initializes a license PDA account owned by program `Epkj9d6m2kvFmdAtCugaae6zdecfJxi1bbPnSwd4e1Dy`.
* **Download & Updates:** Once activated on-chain, access the full distribution package anytime by signing a gasless off-chain challenge with your licensed wallet.

### Storefront & Checkout

* [Start License Checkout](https://checkout.perpdexf.online/checkout)
* [Buyer Archive Portal](https://checkout.perpdexf.online/)
* [Finalized Publisher Memo in Solana Explorer](https://explorer.solana.com/tx/2cpNd9jjf4QEMoUcFngaC172QHDKNjuxLwsbU1KHGGaC54x2VyGrE2CnmPp33JGpBEfyrf7SmL5o4v2TQtABgQKc) (Solscan: [`2cpNd9jj...`](https://solscan.io/tx/2cpNd9jjf4QEMoUcFngaC172QHDKNjuxLwsbU1KHGGaC54x2VyGrE2CnmPp33JGpBEfyrf7SmL5o4v2TQtABgQKc))
* **Telegram Support & License Verification Bot:** [@Wswbotic_bot](https://t.me/Wswbotic_bot) (Check on-chain activation, lookup documentation, or submit tickets)

---

## Disclaimer & Risk Notice

The Solana DEX Routing Engine is low-level execution infrastructure. It provides quoting, route optimization, and atomic transaction bundling tools. It **does not** constitute financial advice, investment strategies, or automated profit promises. Users are entirely responsible for their own RPC infrastructure, Jito relay connections, pool selection, capital allocation, and risk management parameters.
