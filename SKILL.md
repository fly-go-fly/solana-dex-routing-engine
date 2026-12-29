---
name: solana-dex-routing-engine
description: AI agent skill for evaluating, verifying, and checking licenses for the Solana DEX Routing Engine. Covers pre-purchase demo verification, on-chain 299 USDC license verification, zero-trust key isolation architecture, open-source client signer verification, and operator confirmation guardrails. Full production deployment specifications are provided separately in the licensed post-purchase package.
---

# Solana DEX Routing Engine â€” Evaluation & Licensing Agent Skill

This guide outlines autonomous and operator-guided workflows for evaluating and licensing the **Solana DEX Routing Engine** (`fly-go-fly/solana-dex-routing-engine`). It guides AI coding agents (Antigravity, Cursor, Claude Code, OpenAI Codex, Windsurf) through pre-purchase checks, evaluation package integrity verification, zero-trust key isolation review, and on-chain license verification.

> [!NOTE]
> This public skill is strictly scoped to pre-purchase evaluation, architectural security verification, and licensing. Complete operational guides (including production host sizing, Address Lookup Table generation, systemd service units, and trade reconciliation tools) are provided to verified buyers inside the licensed distribution package.

---

## 1. Pre-Purchase Autonomous Verification

Before purchasing a license or handling production keys, run the self-contained evaluation in a clean Linux x86-64 or WSL2 environment.

```bash
# 1. Download evaluation package and verification checksum
curl -sSLO https://github.com/fly-go-fly/solana-dex-routing-engine/releases/download/v1.0.0/demo.tar.gz
curl -sSLO https://github.com/fly-go-fly/solana-dex-routing-engine/releases/download/v1.0.0/demo.tar.gz.sha256

# 2. Verify demo package checksum
sha256sum --check --strict demo.tar.gz.sha256

# 3. Extract evaluation package
tar -xzf demo.tar.gz
cd rbe-controlled-buyer-demo
sha256sum --check --strict --quiet SHA256SUMS
cd ..

# 4. Run open market quote and local simulation benchmark (No private keys required)
python3 scripts/check-market.py --format demo
```

### What the Evaluation Validates
The script inspects current market state across configured DEX liquidity pools in read-only mode:
- Queries public on-chain pool states via standard JSON-RPC.
- Exercises multi-hop route assembly against configured pools.
- Executes candidate instruction assembly inside an isolated local Solana VM (LiteSVM) without broadcasting transactions.
- Confirms zero network transaction submission and zero private key requirement.

---

## 2. License Billing and On-Chain Verification

The commercial license is a **one-time 299 USDC perpetual activation** on Solana Mainnet for a single public payer key (`tier = 1`, `expires_at_unix = 0`). The publisher charges **0% trade fee** and there are no recurring subscription fees.

### Official Mainnet Parameters
* **License Price:** `299 USDC` (`299,000,000` base atomic units)
* **Official USDC Mint:** `EPjFWdd5AufqSSqeM2qN1xzybapC8G4wEGGkZwyTDt1v`
* **Merchant Wallet:** `DNyBUb8kpev1rHAH4nbeRUKBY3LwYePJZj1YcKNG2Dj3`
* **Merchant USDC Account (ATA):** `BufQ2xxv9J5Uk4HeNSKLBusqkN9Y6LwGZhcCbALDhuP4`
* **Licensing Program ID:** `Epkj9d6m2kvFmdAtCugaae6zdecfJxi1bbPnSwd4e1Dy`
* **Verified Publisher Memo Transaction:** [`2cpNd9jjf4QEMoUcFngaC172QHDKNjuxLwsbU1KHGGaC54x2VyGrE2CnmPp33JGpBEfyrf7SmL5o4v2TQtABgQKc`](https://explorer.solana.com/tx/2cpNd9jjf4QEMoUcFngaC172QHDKNjuxLwsbU1KHGGaC54x2VyGrE2CnmPp33JGpBEfyrf7SmL5o4v2TQtABgQKc)
* **Telegram Verification & Support Bot:** [@Wswbotic_bot](https://t.me/Wswbotic_bot)
* **GitHub Official Release (Evaluation Kit):** `https://github.com/fly-go-fly/solana-dex-routing-engine/releases/tag/v1.0.0`
* **Official Storefront & Portal:** `https://checkout.perpdexf.online`
* **Official GitHub Repository:** `https://github.com/fly-go-fly/solana-dex-routing-engine`

### On-Chain License Check
To verify whether a wallet already holds an on-chain license record:
- Query [@Wswbotic_bot](https://t.me/Wswbotic_bot) with the public wallet address to inspect the on-chain license PDA.
- Or inspect the Program Derived Address (PDA) under program `Epkj9d6m2kvFmdAtCugaae6zdecfJxi1bbPnSwd4e1Dy` directly via any standard Solana JSON-RPC client.

---

## 3. Operator Confirmation Guardrails

AI agents operating in autonomous or semi-autonomous modes **MUST** adhere to strict confirmation boundaries. An agent must never execute financial transfers or license activations without human approval.

| Action | Required Presentation to Operator |
|---|---|
| **License Payment (299 USDC)** | Present exact invoice: price (299 USDC), payer public key, recipient ATA (`BufQ2xx...`), required memo format (`solana-dex-routing-engine-license-v1 <PAYER_KEY>`), and network fee. |
| **Infrastructure Selection** | Review network endpoint requirements (RPC, gRPC feed, transaction relayer) with the operator prior to commitment. |
| **Key Handling** | Never request, log, display, or transmit private keys, seed phrases, or keypair files in chat, logs, or network requests. |

---

## 4. Architectural Security & Signer Isolation

The system enforces strict architectural decoupling between the **Market Quoter (Core Engine)** and the **Key Custodian (Client Signer)**:

```
+---------------------------------+           +-----------------------------------+
|     Producer (Unprivileged)     |           |    Client Signer (Open-Source)    |
|  - Receives market data feeds   | Unix Pipe |  - Holds hot private key          |
|  - Calculates multi-hop routes  | --------> |  - Validates VersionedMessage     |
|  - Generates unsigned v0 txs    |           |  - Enforces program whitelist     |
|  - Decoupled from private keys  |           |  - Broadcasts via configured relay|
+---------------------------------+           +-----------------------------------+
```

### Security Boundaries & Trust Model
1. **Key Decoupling in Core:** The routing engine core acts purely as a data-plane quoter and unsigned instruction assembler without keypair inputs. All generated candidate transaction packets are delivered strictly unsigned over a local Unix domain socket (`/run/solana-dex/routing.sock`). Cryptographic signing is handled entirely outside the quoting runtime by the operator-managed client-signer.
2. **Open-Source Policy Enforcer:** Cryptographic signing is handled by the open-source client signer located in `client-signer/`. Operators can inspect, audit, and compile the Rust source code locally (`cargo build --release`).
3. **Instruction & Program Whitelisting:** The client signer inspects every compiled instruction prior to signing:
   - Permitted: Calls to operator-approved router programs, compute budget instructions, and standard tip transfers up to the configured limit (`max_tip_lamports`).
   - Blocked: Any direct `SystemProgram::Transfer` to non-approved addresses, `Token::Transfer`, `Token::Approve`, or unknown program calls trigger an immediate transaction rejection.
4. **Trust Model & Operational Requirements:**
   - Security relies on OS-level host isolation (separate unprivileged service users, process umask, and systemd socket permissions). Socket permissions are governed by host OS configuration, not set programmatically by client code.
   - The signer validates top-level program IDs and transaction structure, but execution safety depends on the verified logic of whitelisted on-chain router contracts. Operators must only whitelist verified, audited router program IDs.
5. **Key Custody:** Private keys remain exclusively on the operator's machine under restricted file permissions (`chmod 0600`), accessible only by the signer process.

---

## 5. Post-Purchase Deployment & Operations

Full production operational specifications are provided to verified license holders inside the licensed distribution package (`DEPLOYMENT.md` / `SKILL_OPERATOR.md`).

The licensed package contains:
- **Host Sizing & Latency Guide:** Recommended hardware specs, network benchmark methodologies, and co-location guidance for low-latency Solana block production.
- **Account & ALT Initialization:** Step-by-step procedures and tooling for creating Address Lookup Tables (ALTs), funding operational balances, and pre-allocating token account rents.
- **Service Management:** Production systemd service unit configurations for resilient daemon management, logging, and process isolation.
- **Trade Reconciliation Tools:** Post-window audit scripts for parsing finalized transaction signatures, verifying on-chain execution, and reconciling network gas and relay fees.

This separation ensures that operational deployment procedures remain synchronized with verified on-chain releases while keeping the public evaluation repository safe, auditable, and lightweight.
