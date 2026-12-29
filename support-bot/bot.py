#!/usr/bin/env python3
"""
Solana DEX Routing Engine - Telegram Support Bot
Provides automated FAQ, on-chain 299 USDC license verification, and operator ticketing.

Prerequisites:
  pip install requests python-dotenv

Environment variables:
  TELEGRAM_BOT_TOKEN : Token from @BotFather
  ADMIN_CHAT_ID      : Telegram user or group ID of the operator (to receive tickets)
  SOLANA_RPC_URL     : Solana Mainnet JSON-RPC endpoint (default: https://api.mainnet-beta.solana.com)
"""

import hashlib
import json
import os
import sys
import time
from typing import Optional
import requests
from dotenv import load_dotenv

load_dotenv()

BOT_TOKEN = os.getenv("TELEGRAM_BOT_TOKEN", "").strip()
ADMIN_CHAT_ID = os.getenv("ADMIN_CHAT_ID", "").strip()
SOLANA_RPC_URL = os.getenv("SOLANA_RPC_URL", "https://api.mainnet-beta.solana.com").strip()

PROGRAM_ID = "Epkj9d6m2kvFmdAtCugaae6zdecfJxi1bbPnSwd4e1Dy"
LICENSE_PREFIX = b"rbe-license-v1"
BASE58_ALPHABET = "123456789ABCDEFGHJKLMNPQRSTUVWXYZabcdefghijkmnopqrstuvwxyz"
FIELD_PRIME = (1 << 255) - 19
EDWARDS_D = (-121665 * pow(121666, FIELD_PRIME - 2, FIELD_PRIME)) % FIELD_PRIME

TELEGRAM_API = f"https://api.telegram.org/bot{BOT_TOKEN}"

# State tracker for users submitting addresses or tickets
user_states = {}


# --- Base58 & Solana Crypto Math ---

def b58decode(v: str) -> Optional[bytes]:
    if not (32 <= len(v) <= 44):
        return None
    val = 0
    for c in v:
        idx = BASE58_ALPHABET.find(c)
        if idx < 0:
            return None
        val = val * 58 + idx
    hex_str = hex(val)[2:]
    if len(hex_str) % 2:
        hex_str = "0" + hex_str
    raw = bytes.fromhex(hex_str)
    pad = 0
    for c in v:
        if c == '1':
            pad += 1
        else:
            break
    res = b'\x00' * pad + raw
    if len(res) == 32:
        return res
    return None

def b58encode(b: bytes) -> str:
    val = int.from_bytes(b, "big")
    out = ""
    while val > 0:
        val, mod = divmod(val, 58)
        out = BASE58_ALPHABET[mod] + out
    pad = 0
    for byte in b:
        if byte == 0:
            pad += 1
        else:
            break
    return '1' * pad + out

def is_on_curve(b: bytes) -> bool:
    y = int.from_bytes(b, "little") & ((1 << 255) - 1)
    y2 = (y * y) % FIELD_PRIME
    u = (y2 - 1) % FIELD_PRIME
    v = (EDWARDS_D * y2 + 1) % FIELD_PRIME
    inv_v = pow(v, FIELD_PRIME - 2, FIELD_PRIME)
    x2 = (u * inv_v) % FIELD_PRIME
    if x2 == 0:
        return True
    return pow(x2, (FIELD_PRIME - 1) // 2, FIELD_PRIME) == 1

def find_program_address(seeds: list[bytes], program_bytes: bytes) -> tuple[str, int]:
    for bump in range(255, -1, -1):
        m = hashlib.sha256()
        for s in seeds:
            m.update(s)
        m.update(bytes([bump]))
        m.update(program_bytes)
        m.update(b"ProgramDerivedAddress")
        candidate = m.digest()
        if not is_on_curve(candidate):
            return b58encode(candidate), bump
    raise ValueError("No valid PDA bump found")

def get_license_pda(wallet_address: str) -> Optional[tuple[str, int]]:
    wallet_bytes = b58decode(wallet_address)
    program_bytes = b58decode(PROGRAM_ID)
    if not wallet_bytes or not program_bytes:
        return None
    return find_program_address([LICENSE_PREFIX, wallet_bytes], program_bytes)


# --- Solana RPC Verification ---

def check_solana_license(wallet_address: str) -> dict:
    pda_info = get_license_pda(wallet_address)
    if not pda_info:
        return {"status": "error", "message": "Invalid Solana wallet address format."}
    
    pda_address, bump = pda_info
    payload = {
        "jsonrpc": "2.0",
        "id": 1,
        "method": "getAccountInfo",
        "params": [
            pda_address,
            {"encoding": "base64", "commitment": "finalized"}
        ]
    }
    try:
        r = requests.post(SOLANA_RPC_URL, json=payload, timeout=8)
        data = r.json()
        account = data.get("result", {}).get("value")
        if account is None:
            return {
                "status": "not_found",
                "wallet": wallet_address,
                "pda": pda_address,
                "message": "No active license PDA found on Solana Mainnet for this wallet."
            }
        
        owner = account.get("owner")
        if owner == PROGRAM_ID:
            return {
                "status": "active",
                "wallet": wallet_address,
                "pda": pda_address,
                "lamports": account.get("lamports", 0),
                "message": "License is ACTIVE on Solana Mainnet (Perpetual Tier 1)."
            }
        else:
            return {
                "status": "unverified",
                "wallet": wallet_address,
                "pda": pda_address,
                "message": f"Account exists but owner is {owner} instead of licensing program."
            }
    except Exception as e:
        return {"status": "error", "message": f"RPC query failed: {str(e)}"}


# --- Telegram API Helpers ---

def call_tg(method: str, payload: dict) -> dict:
    url = f"{TELEGRAM_API}/{method}"
    try:
        r = requests.post(url, json=payload, timeout=10)
        return r.json()
    except Exception as e:
        print(f"Telegram API Error: {e}", file=sys.stderr)
        return {}

def send_message(chat_id: int, text: str, reply_markup: Optional[dict] = None) -> dict:
    payload = {
        "chat_id": chat_id,
        "text": text,
        "parse_mode": "HTML",
        "disable_web_page_preview": True
    }
    if reply_markup:
        payload["reply_markup"] = reply_markup
    return call_tg("sendMessage", payload)


# --- Keyboard Menus ---

def main_menu_keyboard() -> dict:
    return {
        "inline_keyboard": [
            [
                {"text": "🔍 Verify License Status", "callback_data": "menu_verify"},
                {"text": "📘 Quick Setup & FAQ", "callback_data": "menu_faq"}
            ],
            [
                {"text": "⚡ Low-Latency Hosting", "callback_data": "menu_hardware"},
                {"text": "🌐 Official Links", "callback_data": "menu_links"}
            ],
            [
                {"text": "🛡️ Security Rules", "callback_data": "menu_security"},
                {"text": "💬 Contact Tech Support", "callback_data": "menu_ticket"}
            ]
        ]
    }

def back_to_menu_keyboard() -> dict:
    return {
        "inline_keyboard": [
            [{"text": "« Back to Main Menu", "callback_data": "menu_back"}]
        ]
    }


# --- Handlers ---

def handle_start(chat_id: int, username: str):
    user_states.pop(chat_id, None)
    text = (
        f"👋 <b>Welcome to Solana DEX Routing Engine Support!</b>\n\n"
        f"This bot provides official assistance for license holders, operators, and evaluators.\n\n"
        f"• <b>License Price:</b> 299 USDC (Perpetual, 0% trade fees)\n"
        f"• <b>Program ID:</b> <code>{PROGRAM_ID}</code>\n"
        f"• <b>Verified Memo Tx:</b> <code>2cpNd9jj...</code>\n\n"
        f"Choose an option below:"
    )
    send_message(chat_id, text, reply_markup=main_menu_keyboard())

def handle_callback(chat_id: int, message_id: int, data: str, username: str):
    if data == "menu_back":
        handle_start(chat_id, username)
        return

    if data == "menu_verify":
        user_states[chat_id] = "awaiting_wallet"
        text = (
            "🔍 <b>Check License Status</b>\n\n"
            "Please send your <b>Public Solana Wallet Address</b> (Base58, 32-44 characters).\n\n"
            "⚠️ <i>Reminder: NEVER send private keys or seed phrases!</i>"
        )
        send_message(chat_id, text, reply_markup=back_to_menu_keyboard())

    elif data == "menu_faq":
        text = (
            "📘 <b>Quick Setup & Integration FAQ</b>\n\n"
            "<b>1. How to run pre-purchase quote simulation?</b>\n"
            "Download the free demo on Linux/WSL2:\n"
            "<code>sha256sum -c demo.tar.gz.sha256 &amp;&amp; tar -xzf demo.tar.gz\n"
            "python3 scripts/check-market.py --format demo</code>\n\n"
            "<b>2. Where do I get Yellowstone Geyser gRPC access?</b>\n"
            "Connect any standard Yellowstone Geyser gRPC endpoint. In <code>engine.toml</code>, set:\n"
            "<code>stream_endpoint = \"https://grpc.provider.com:443\"</code>\n"
            "<code>stream_token = \"x-token-from-provider\"</code>\n\n"
            "<b>3. What Jito tip is recommended?</b>\n"
            "Tip ceilings are configured by the operator in <code>signer.toml</code> (e.g. <code>max_tip_lamports</code>). Adjust limits based on current network congestion and your risk model."
        )
        send_message(chat_id, text, reply_markup=back_to_menu_keyboard())

    elif data == "menu_hardware":
        text = (
            "⚡ <b>Recommended Infrastructure Specifications</b>\n\n"
            "To achieve minimal execution latency (&lt;2ms) with European Block Engines and Solana validators, host your execution nodes close to validator infrastructure (e.g. European datacenters).\n\n"
            "🖥️ <b>1. High-Performance Compute:</b>\n"
            "• Dedicated modern CPU (AMD EPYC / Ryzen or high-clock Intel Xeon)\n"
            "• High-speed NVMe storage with low I/O latency\n"
            "• Low-jitter network peering to major Solana RPC providers and block engines\n\n"
            "📡 <b>2. Solana RPC & Yellowstone Geyser gRPC:</b>\n"
            "• Yellowstone gRPC protocol support for sub-slot account streaming\n"
            "• Dedicated or unmetered bandwidth for continuous pool updates\n\n"
            "⚙️ <b>Minimum Host Specs:</b> Clean Ubuntu 24.04 x86_64, 4+ dedicated vCPU, 16GB RAM, 50GB NVMe."
        )
        send_message(chat_id, text, reply_markup=back_to_menu_keyboard())

    elif data == "menu_links":
        text = (
            "🌐 <b>Official Verified Resources</b>\n\n"
            "• <b>GitHub Repository & Releases:</b>\n"
            "https://github.com/fly-go-fly/solana-dex-routing-engine\n"
            "https://github.com/fly-go-fly/solana-dex-routing-engine/releases\n\n"
            "• <b>Storefront & Buyer Download:</b>\n"
            "https://checkout.perpdexf.online\n\n"
            "• <b>Solana Mainnet Publisher Proof:</b>\n"
            "https://solscan.io/tx/2cpNd9jjf4QEMoUcFngaC172QHDKNjuxLwsbU1KHGGaC54x2VyGrE2CnmPp33JGpBEfyrf7SmL5o4v2TQtABgQKc\n\n"
            "• <b>License Payment Profile:</b>\n"
            "Amount: <code>299 USDC</code> | Merchant: <code>DNyBUb8k...</code>"
        )
        send_message(chat_id, text, reply_markup=back_to_menu_keyboard())

    elif data == "menu_security":
        text = (
            "🛡️ <b>Security Architecture & Policy Enforcement</b>\n\n"
            "• <b>VirusTotal Clean Report (0/70 Clean):</b>\n"
            "Every public release asset and evaluation binary is submitted to VirusTotal and scanned by 70+ top antivirus engines (Kaspersky, CrowdStrike, Microsoft Defender, Sophos, ESET).\n"
            "👉 <a href=\"https://www.virustotal.com/gui/file/060e6c30ff776f7728ad958cdde80e11ca52fc7507a855c3ab244268a99b68c7\">View Official VirusTotal Clean Report</a>\n\n"
            "• <b>Automated GitHub Security CI/CD:</b>\n"
            "All commits and releases run through ClamAV antivirus, Trivy vulnerability audits, and secret scanning directly on GitHub Actions runners.\n\n"
            "• <b>Key Isolation (Zero-Trust):</b>\n"
            "The core engine binary is decoupled from private keys and operates without keypair configuration. It outputs raw unsigned instructions over a local Unix socket.\n\n"
            "• <b>Open-Source Policy Enforcer:</b>\n"
            "The open-source client signer enforces an explicit Instruction Whitelist before signing. Unexpected top-level transfers, approvals, or unapproved program calls trigger an immediate rejection.\n\n"
            "• <b>Zero Telemetry:</b>\n"
            "The engine connects only to your configured RPC, gRPC, and Jito endpoints.\n\n"
            "• <b>Custody Rule:</b> Team members will <b>NEVER</b> ask for private keys, seed phrases, or server SSH passwords."
        )
        send_message(chat_id, text, reply_markup=back_to_menu_keyboard())

    elif data == "menu_ticket":
        user_states[chat_id] = "awaiting_ticket"
        text = (
            "💬 <b>Contact Tech Support</b>\n\n"
            "Please describe your question or issue in detail (include OS version, error codes, or transaction signature).\n\n"
            "Your message will be forwarded directly to the engineering team."
        )
        send_message(chat_id, text, reply_markup=back_to_menu_keyboard())

def handle_text(chat_id: int, text: str, username: str, user_id: int):
    state = user_states.get(chat_id)

    if state == "awaiting_wallet":
        cleaned = text.strip()
        send_message(chat_id, f"⏳ Querying Solana Mainnet for wallet:\n<code>{cleaned}</code>…")
        result = check_solana_license(cleaned)
        
        if result["status"] == "active":
            reply = (
                f"✅ <b>License Verified ACTIVE!</b>\n\n"
                f"• <b>Wallet:</b> <code>{result['wallet']}</code>\n"
                f"• <b>License PDA:</b> <code>{result['pda']}</code>\n"
                f"• <b>Status:</b> Perpetual Tier 1 (0% trade fee)\n\n"
                f"You can download the full release package at:\n"
                f"👉 https://checkout.perpdexf.online\n"
                f"<i>(Connect this wallet in your browser and sign the challenge)</i>"
            )
        elif result["status"] == "not_found":
            reply = (
                f"ℹ️ <b>License Not Found</b>\n\n"
                f"• <b>Wallet:</b> <code>{result['wallet']}</code>\n"
                f"• <b>Derived PDA:</b> <code>{result['pda']}</code>\n\n"
                f"If you recently purchased, please allow 30 seconds for slot finalization.\n"
                f"To purchase a lifetime license (299 USDC):\n"
                f"👉 https://checkout.perpdexf.online/checkout"
            )
        else:
            reply = f"⚠️ <b>Verification Notice:</b>\n{result['message']}"

        user_states.pop(chat_id, None)
        send_message(chat_id, reply, reply_markup=main_menu_keyboard())

    elif state == "awaiting_ticket":
        user_states.pop(chat_id, None)
        # Notify user
        send_message(chat_id, "✅ <b>Ticket received!</b> Our team will review your message shortly.", reply_markup=main_menu_keyboard())
        
        # Forward to admin
        if ADMIN_CHAT_ID:
            admin_text = (
                f"📩 <b>New Support Ticket</b>\n\n"
                f"• <b>From:</b> @{username} (ID: <code>{user_id}</code>)\n"
                f"• <b>Message:</b>\n{text}"
            )
            send_message(int(ADMIN_CHAT_ID), admin_text)
        else:
            print(f"[TICKET] @{username}: {text}")

    else:
        # Default fallback
        handle_start(chat_id, username)


# --- Polling Loop ---

def run_bot():
    if not BOT_TOKEN:
        print("ERROR: TELEGRAM_BOT_TOKEN environment variable is not set.", file=sys.stderr)
        sys.exit(1)

    print("Solana DEX Routing Engine Support Bot started. Polling updates...")
    offset = 0

    while True:
        try:
            r = requests.get(f"{TELEGRAM_API}/getUpdates", params={"offset": offset, "timeout": 20}, timeout=25)
            data = r.json()
            if not data.get("ok"):
                time.sleep(2)
                continue

            for item in data.get("result", []):
                offset = item["update_id"] + 1

                if "callback_query" in item:
                    cb = item["callback_query"]
                    chat_id = cb["message"]["chat"]["id"]
                    msg_id = cb["message"]["message_id"]
                    cb_data = cb.get("data", "")
                    uname = cb.get("from", {}).get("username", "anonymous")
                    call_tg("answerCallbackQuery", {"callback_query_id": cb["id"]})
                    handle_callback(chat_id, msg_id, cb_data, uname)

                elif "message" in item:
                    msg = item["message"]
                    chat_id = msg["chat"]["id"]
                    user_id = msg.get("from", {}).get("id", chat_id)
                    uname = msg.get("from", {}).get("username", "user")
                    text = msg.get("text", "")

                    if text.startswith("/start"):
                        handle_start(chat_id, uname)
                    elif text:
                        handle_text(chat_id, text, uname, user_id)

        except requests.exceptions.RequestException:
            time.sleep(3)
        except Exception as e:
            print(f"Exception in loop: {e}", file=sys.stderr)
            time.sleep(2)

if __name__ == "__main__":
    run_bot()
