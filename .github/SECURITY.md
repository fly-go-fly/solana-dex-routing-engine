# Security Policy

## Critical Rules for Users & Support

> [!CAUTION]
> **NEVER SHARE PRIVATE KEYS OR SEED PHRASES.**  
> The authors and official support of Solana DEX Routing Engine will **NEVER** ask for:
> * Your private key files (`*.json`, `id.json`, `live-keypair.json`).
> * Your recovery seed phrase.
> * Your private license key tokens (`license.token`).

## Supported Scope
- All commercial licenses are registered on-chain via the Solana licensing program PDA:  
  `Epkj9d6m2kvFmdAtCugaae6zdecfJxi1bbPnSwd4e1Dy`.
- You only need to provide your **Public Key** to verify an active license.

## Malware & Drainer Protection Attestation
1. **VirusTotal Multi-Engine Audit (0/70 Clean):**
   Public release assets and binaries are verified by 70+ antivirus engines.
   - Live Audit Link: [VirusTotal Permanent Scan Report](https://www.virustotal.com/gui/file/060e6c30ff776f7728ad958cdde80e11ca52fc7507a855c3ab244268a99b68c7)
   - Canonical SHA256: `060e6c30ff776f7728ad958cdde80e11ca52fc7507a855c3ab244268a99b68c7`
2. **Automated Security & Antivirus Audit Suite:**
   Release assets are verified by an automated security pipeline ([`scripts/security-audit.sh`](../scripts/security-audit.sh)) with SHA256 integrity sealing, ClamAV antivirus engines, and drainer protection whitelist verification.
3. **Decoupled Key Custody & Policy Enforcement:**
   The execution engine binary is configured without keypairs or signing capability. Cryptographic signing is delegated to the open-source client signer, which verifies compiled top-level instruction program IDs against an operator-defined whitelist and enforces tip caps. Candidate packets attempting direct unauthorized system transfers, unapproved program calls, or excessive tips are rejected prior to signing. Safety of permitted program interactions depends on the audited logic of those whitelisted contracts.

## Reporting Vulnerabilities
If you discover a potential vulnerability in the open CPI router or client signing service, please report it via GitHub Issues or contact the verified maintainer directly.
