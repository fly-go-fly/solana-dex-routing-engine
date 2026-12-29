use std::collections::HashSet;
use std::str::FromStr;
use solana_sdk::pubkey::Pubkey;
use solana_sdk::instruction::CompiledInstruction;
use solana_sdk::message::VersionedMessage;

pub const COMPUTE_BUDGET_PROGRAM_ID: &str = "ComputeBudget111111111111111111111111111111";
pub const SYSTEM_PROGRAM_ID: &str = "11111111111111111111111111111111";

#[derive(Debug, Clone)]
pub struct PolicyEnforcer {
    pub allowed_router_programs: HashSet<Pubkey>,
    pub allowed_tip_accounts: HashSet<Pubkey>,
    pub max_tip_lamports: u64,
}

impl PolicyEnforcer {
    pub fn new(
        router_programs: &[String],
        tip_accounts: &[String],
        max_tip_lamports: u64,
    ) -> anyhow::Result<Self> {
        if max_tip_lamports == 0 {
            anyhow::bail!("Security policy error: max_tip_lamports must be configured to a positive non-zero cap");
        }
        if router_programs.is_empty() {
            anyhow::bail!("Security policy error: allowed_router_programs cannot be empty");
        }

        let mut allowed_router_programs = HashSet::new();
        for p in router_programs {
            allowed_router_programs.insert(Pubkey::from_str(p)?);
        }

        let mut allowed_tip_accounts = HashSet::new();
        for t in tip_accounts {
            allowed_tip_accounts.insert(Pubkey::from_str(t)?);
        }

        Ok(Self {
            allowed_router_programs,
            allowed_tip_accounts,
            max_tip_lamports,
        })
    }

    /// Strictly verifies that every instruction in the candidate message conforms to the whitelist.
    /// Rejects unauthorized transfers, approvals, authority delegations, or calls to unknown programs.
    pub fn verify_message(&self, message: &VersionedMessage) -> Result<(), String> {
        let account_keys = message.static_account_keys();
        let compute_budget_pk = Pubkey::from_str(COMPUTE_BUDGET_PROGRAM_ID).unwrap();
        let system_program_pk = Pubkey::from_str(SYSTEM_PROGRAM_ID).unwrap();

        for (idx, ix) in message.instructions().iter().enumerate() {
            let program_id = account_keys
                .get(ix.program_id_index as usize)
                .ok_or_else(|| format!("Instruction {} has invalid program_id_index", idx))?;

            // 1. Allow Compute Budget instructions (SetComputeUnitPrice, SetComputeUnitLimit)
            if program_id == &compute_budget_pk {
                continue;
            }

            // 2. Allow verified Router Program instructions
            if self.allowed_router_programs.contains(program_id) {
                continue;
            }

            // 3. Allow Jito Tip Transfers ONLY if destination is an approved tip account and within budget
            if program_id == &system_program_pk {
                self.verify_system_instruction(ix, account_keys, idx)?;
                continue;
            }

            // Any other program call (e.g. SPL Token transfer/approve or unknown programs) is strictly blocked
            return Err(format!(
                "SECURITY POLICY VIOLATION: Instruction {} targets unauthorized program {}",
                idx, program_id
            ));
        }

        Ok(())
    }

    fn verify_system_instruction(
        &self,
        ix: &CompiledInstruction,
        account_keys: &[Pubkey],
        idx: usize,
    ) -> Result<(), String> {
        // System Program Transfer instruction has type 2 (u32 little-endian) followed by lamports (u64)
        if ix.data.len() >= 12 && ix.data[0..4] == [2, 0, 0, 0] {
            let dest_idx = *ix.accounts.get(1).ok_or_else(|| {
                format!("Instruction {}: Missing destination account for tip transfer", idx)
            })?;
            let dest_pubkey = account_keys.get(dest_idx as usize).ok_or_else(|| {
                format!("Instruction {}: Destination account index out of bounds", idx)
            })?;

            if !self.allowed_tip_accounts.contains(dest_pubkey) {
                return Err(format!(
                    "SECURITY POLICY VIOLATION: System transfer to unapproved destination: {}",
                    dest_pubkey
                ));
            }

            let lamports = u64::from_le_bytes(
                ix.data[4..12]
                    .try_into()
                    .map_err(|_| "Malformed lamports field")?,
            );
            if lamports > self.max_tip_lamports {
                return Err(format!(
                    "SECURITY POLICY VIOLATION: Tip amount {} exceeds configured maximum {}",
                    lamports, self.max_tip_lamports
                ));
            }

            return Ok(());
        }

        Err(format!(
            "SECURITY POLICY VIOLATION: Unauthorized system instruction type at index {}",
            idx
        ))
    }
}
