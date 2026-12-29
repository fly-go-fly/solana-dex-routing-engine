# Solana DEX Isolated Client Signer (Open-Source)

The **Client Signer** is an open-source, operator-controlled security boundary and transaction signer designed for the Solana DEX Routing Engine.

## Security Architecture & Zero-Trust Key Custody

In high-performance MEV and arbitrage routing, separating market calculation from transaction signing is the industry standard for private key security:

1. **Closed-Source Routing Engine:** Analyzes pool order books, calculates triangular multi-hop routes, and outputs raw, **unsigned candidate transaction packets** over a local Unix domain socket (`/run/solana-dex/routing.sock`).
2. **Open-Source Client Signer:** Holds the operator's hot keypair, receives the candidate packet, and runs an **Instruction Whitelist Verification**:
   - ✅ **Permitted Instructions:** Calls to authorized router program IDs, compute budget updates, and Jito tip transfers below `max_tip_lamports`.
   - 🛑 **Strictly Blocked:** Any unexpected token transfer, account approval, authority delegation, or interaction with unknown programs triggers an immediate packet drop. The transaction is **never signed**.

```
┌─────────────────────────────────┐                 ┌─────────────────────────────────┐
│     Routing Engine (Closed)     │   Unix Socket   │     Client Signer (Open)        │
│  - Reads Geyser gRPC & pools    │ ──────────────> │  - Holds hot private key        │
│  - Calculates optimal cycles    │ Unsigned Packet │  - Enforces Whitelist Policy    │
│  - NO access to private keys    │                 │  - Signs & broadcasts to Jito   │
└─────────────────────────────────┘                 └─────────────────────────────────┘
```

## Building & Running

### Requirements
* Rust 1.75+ and Cargo
* Linux (Ubuntu 22.04 / 24.04 or Debian)

### Build from Source
```bash
cd client-signer
cargo build --release
```

The compiled binary will be located at `target/release/solana-dex-client-signer`.

### Configuration
Copy `config.example.toml` to `signer.toml` and configure your wallet and whitelist:
```bash
cp config.example.toml signer.toml
# Edit signer.toml with your favorite editor
```

### Execution
Run the signer under a dedicated unprivileged user (e.g. `solana-signer`):
```bash
SIGNER_CONFIG=signer.toml ./target/release/solana-dex-client-signer
```
