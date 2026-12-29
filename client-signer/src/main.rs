mod policy;

use std::fs;
use std::os::unix::net::UnixListener;
use std::path::Path;
use anyhow::{Context, Result};
use log::{error, info, warn};
use policy::PolicyEnforcer;
use serde::Deserialize;
use solana_client::rpc_client::RpcClient;
use solana_sdk::message::VersionedMessage;
use solana_sdk::signature::{read_keypair_file, Keypair, Signer};
use solana_sdk::transaction::VersionedTransaction;

#[derive(Debug, Deserialize)]
pub struct SignerConfig {
    pub keypair_path: String,
    pub ipc_socket_path: String,
    pub rpc_url: String,
    pub jito_block_engine_url: Option<String>,
    pub max_tip_lamports: u64,
    pub allowed_router_programs: Vec<String>,
    pub allowed_tip_accounts: Vec<String>,
}

#[tokio::main]
async fn main() -> Result<()> {
    env_logger::Builder::from_env(env_logger::Env::default().default_filter_or("info")).init();

    info!("Starting Solana DEX Isolated Client Signer & Policy Enforcer...");

    let config_path = std::env::var("SIGNER_CONFIG").unwrap_or_else(|_| "signer.toml".to_string());
    let config_data = fs::read_to_string(&config_path)
        .with_context(|| format!("Failed to read config file at {}", config_path))?;
    let config: SignerConfig = toml::from_str(&config_data)
        .with_context(|| "Failed to parse signer configuration TOML")?;

    info!("Loading operator keypair from: {}", config.keypair_path);
    let keypair = read_keypair_file(&config.keypair_path)
        .map_err(|e| anyhow::anyhow!("Failed to read keypair file: {}", e))?;
    info!("Signer Public Key: {}", keypair.pubkey());

    let policy = PolicyEnforcer::new(
        &config.allowed_router_programs,
        &config.allowed_tip_accounts,
        config.max_tip_lamports,
    )?;

    let socket_path = Path::new(&config.ipc_socket_path);
    if socket_path.exists() {
        fs::remove_file(socket_path)?;
    }

    if let Some(parent) = socket_path.parent() {
        fs::create_dir_all(parent)?;
    }

    // Security & OS Isolation Notice:
    // Socket file access permissions are governed by the hosting OS environment
    // (e.g. process umask, systemd SocketMode=0660 / RuntimeDirectoryMode=0750,
    // or service account group ownership).
    let listener = UnixListener::bind(socket_path)
        .with_context(|| format!("Failed to bind Unix domain socket at {}", config.ipc_socket_path))?;
    info!("Listening for candidate swap packets on: {}", config.ipc_socket_path);

    let rpc_client = RpcClient::new(config.rpc_url.clone());

    for stream in listener.incoming() {
        match stream {
            Ok(mut sock) => {
                let mut buffer = Vec::new();
                use std::io::Read;
                if let Err(e) = sock.read_to_end(&mut buffer) {
                    warn!("Failed to read packet payload from socket: {}", e);
                    continue;
                }

                if buffer.is_empty() {
                    continue;
                }

                // Decode candidate message assembled by the closed-source engine
                let message: VersionedMessage = match bincode::deserialize(&buffer) {
                    Ok(msg) => msg,
                    Err(e) => {
                        error!("Malformed transaction message received: {}", e);
                        continue;
                    }
                };

                // CRITICAL SECURITY ENFORCEMENT: Verify against instruction whitelist
                match policy.verify_message(&message) {
                    Ok(()) => {
                        info!("Packet passed security policy checks. Signing transaction...");
                        let tx = VersionedTransaction::try_new(message, &[&keypair])
                            .expect("Failed to sign transaction");

                        info!("Dispatching signed transaction to network...");
                        match rpc_client.send_transaction(&tx) {
                            Ok(sig) => info!("Transaction submitted successfully: {}", sig),
                            Err(e) => error!("Failed to broadcast transaction: {}", e),
                        }
                    }
                    Err(violation) => {
                        error!("🚨 SECURITY ALERT: REJECTED TRANSACTION PACKET!");
                        error!("Reason: {}", violation);
                        error!("Candidate transaction contained unauthorized instructions. Keypair was NOT used.");
                    }
                }
            }
            Err(e) => {
                error!("Socket connection error: {}", e);
            }
        }
    }

    Ok(())
}
