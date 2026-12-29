#!/usr/bin/env python3
"""
Solana DEX Routing Engine - Evaluation & Market Quote Benchmark
Reads public on-chain liquidity pools and evaluates local cycle simulation without private keys.
"""

import argparse
import json
import os
from pathlib import Path
import subprocess
import sys

ROOT = Path(__file__).resolve().parents[1]
BIN = ROOT / "bin/native"
PUBLIC_RPC = "https://api.mainnet-beta.solana.com"
QUOTE_FLAGS = (
    "--input-lamports", "10000000",
    "--base-fee-lamports", "5000",
    "--priority-fee-lamports", "0",
    "--tip-lamports", "15000",
    "--min-net-lamports", "5000",
)


def run(binary, *, network=False, binary_dir=None):
    env = {"PATH": os.defpath, "LANG": "C.UTF-8"}
    if network:
        env["ARB_PROBE_RPC_URL"] = os.getenv("SOLANA_RPC_URL", PUBLIC_RPC)
        env.update({
            name: value for name, value in os.environ.items()
            if name.lower() in {"https_proxy", "http_proxy", "all_proxy", "no_proxy",
                                "ssl_cert_file", "ssl_cert_dir"}
        })
    candidate_paths = []
    if binary_dir:
        candidate_paths.extend([
            binary_dir / binary,
            binary_dir / "bin/native" / binary,
        ])
    candidate_paths.extend([
        ROOT / "bin/native" / binary,
        ROOT / "rbe-controlled-buyer-demo/bin/native" / binary,
        Path.cwd() / "bin/native" / binary,
        Path.cwd() / "rbe-controlled-buyer-demo/bin/native" / binary,
    ])
    target_bin = next((p for p in candidate_paths if p.is_file()), None)
    if not target_bin:
        return None

    cmd = [str(target_bin), *(QUOTE_FLAGS if network else ())]
    try:
        process = subprocess.run(
            cmd,
            cwd=ROOT,
            env=env,
            stdin=subprocess.DEVNULL,
            stdout=subprocess.PIPE,
            stderr=subprocess.DEVNULL,
            timeout=75 if network else 15,
            check=False,
        )
        if process.returncode not in (0, 2) or len(process.stdout) > 8192:
            return None
        data = json.loads(process.stdout)
        return data if isinstance(data, dict) else None
    except (OSError, ValueError, RecursionError, subprocess.TimeoutExpired):
        return None


def bounded_int(value, lower=0, upper=2**64 - 1):
    return type(value) is int and lower <= value <= upper


def quote_summary(data):
    if not data or data.get("schema") != "rbe.market-summary.v1" or data.get("status") not in (
            "complete", "no_complete_quotes"):
        return None
    slot, age = data.get("slot"), data.get("bank_age_seconds")
    pools, requested = data.get("pools_available"), data.get("pools_requested")
    by_legs = data.get("quoted_by_legs")
    if (not bounded_int(slot, 1) or type(age) not in (int, float) or not 0 <= age <= 90
            or not bounded_int(pools, 0, 4) or requested != 4 or not isinstance(by_legs, dict)
            or set(by_legs) != {"2", "3"} or not bounded_int(by_legs["2"], 0, 2)
            or not bounded_int(by_legs["3"], 0, 4) or data.get("submitted") != 0):
        return None
    return slot, pools, requested, by_legs["2"], by_legs["3"]


def local_summary(data):
    if not data or not bounded_int(data.get("assembly"), 0, 2):
        return None
    built, passed = data["assembly"], data.get("simulation")
    if passed is not None and (built != 2 or not bounded_int(passed, 0, built)):
        return None
    return built, passed


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--format", choices=["demo", "json"], default="demo")
    parser.add_argument("--binary-dir", type=Path, default=None, help="Directory containing native binaries")
    args = parser.parse_args()

    quote = quote_summary(run("buyer_quote", network=True, binary_dir=args.binary_dir))
    local = local_summary(run("buyer_packet_demo", binary_dir=args.binary_dir))

    is_success = quote is not None and min(quote[3:]) > 0 and local == (2, 2)

    if args.format == "json":
        print(json.dumps({
            "success": is_success,
            "quote": quote is not None,
            "simulation": local == (2, 2) if local else False,
            "transactions_submitted": 0
        }, indent=2))
        return 0 if is_success else 2

    print("========================================================")
    print("Solana DEX Routing Engine | Offline Market Quoter Demo")
    print("========================================================")
    if quote is None:
        print("Fresh Mainnet quotes: unavailable (public RPC rate limit or network timeout)")
    else:
        slot, pools, requested, two, three = quote
        print(f"Mainnet pools read: {pools}/{requested} | Two-swap routes: {two} | Three-swap routes: {three}")
        print(f"Finalized quote snapshot slot: {slot}")
        print(f"Explorer URL: https://explorer.solana.com/block/{slot}")

    if local is None:
        print("Controlled route assembly: unavailable | Local unsigned simulation: unavailable")
    else:
        built, passed = local
        simulation = "unavailable" if passed is None else f"{passed}/{built} passed"
        print(f"Controlled route assembly: {built}/2 built | Local unsigned simulation: {simulation}")

    print("--------------------------------------------------------")
    print("Transactions submitted: 0 (Read-only simulation mode)")
    print("Private keys required: NONE")
    print("========================================================")
    return 0 if is_success else 2


if __name__ == "__main__":
    sys.exit(main())
