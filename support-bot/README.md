# Solana DEX Routing Engine — Support Bot

An automated Telegram bot providing 24/7 technical assistance, automated on-chain 299 USDC license verification, and operator ticketing.

## Features
1. **🔍 Automated On-Chain License Verification:**
   - Buyers can input their public Solana wallet.
   - Derives the exact Program Derived Address (PDA) for licensing program `Epkj9d6m2kvFmdAtCugaae6zdecfJxi1bbPnSwd4e1Dy`.
   - Checks on-chain status in real time via Solana Mainnet JSON-RPC.
2. **📘 Technical FAQ & Guides:**
   - Pre-purchase quote simulation steps (`scripts/check-market.py`).
   - Yellowstone Geyser gRPC setup with `x-token`.
   - Jito Block Engine tip settings and hardware requirements.
3. **💬 Operator Ticketing:**
   - Forwards questions from buyers directly to the operator's Telegram account (`ADMIN_CHAT_ID`).
4. **🛡️ Security Shield:**
   - Built-in zero-trust alerts warning users never to share private keys or seed phrases.

---

## Quick Setup

### 1. Install Dependencies
```bash
pip install -r requirements.txt
```

### 2. Configure Environment (`.env`)
Create a `.env` file in the `support-bot/` directory:
```env
TELEGRAM_BOT_TOKEN="your_bot_token_from_botfather"
ADMIN_CHAT_ID="your_telegram_user_or_group_id"
SOLANA_RPC_URL="https://api.mainnet-beta.solana.com"
```

### 3. Run the Bot
```bash
python3 bot.py
```

### 4. Run as a Background Service (systemd)
```ini
[Unit]
Description=Solana DEX Routing Engine Telegram Support Bot
After=network.target

[Service]
Type=simple
User=ubuntu
WorkingDirectory=/opt/solana-dex-routing-engine/support-bot
ExecStart=/usr/bin/python3 bot.py
Restart=always
RestartSec=5
EnvironmentFile=/opt/solana-dex-routing-engine/support-bot/.env

[Install]
WantedBy=multi-user.target
```
