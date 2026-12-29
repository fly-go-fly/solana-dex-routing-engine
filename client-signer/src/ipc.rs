use anyhow::{Context, Result};
use log::{info, warn};
use std::fs;
use std::os::unix::net::{UnixListener, UnixStream};
use std::path::{Path, PathBuf};

pub struct IpcSocketListener {
    socket_path: PathBuf,
    listener: UnixListener,
}

impl IpcSocketListener {
    pub fn bind<P: AsRef<Path>>(path: P) -> Result<Self> {
        let socket_path = path.as_ref().to_path_buf();
        if socket_path.exists() {
            fs::remove_file(&socket_path)
                .with_context(|| format!("Failed to unlink stale socket at {:?}", socket_path))?;
        }

        if let Some(parent) = socket_path.parent() {
            fs::create_dir_all(parent)
                .with_context(|| format!("Failed to create parent directory for socket at {:?}", parent))?;
        }

        // Security & OS Isolation Notice:
        // Socket permissions are governed by the host operating system environment
        // (e.g., process umask, systemd SocketMode=0660, or service user/group permissions).
        let listener = UnixListener::bind(&socket_path)
            .with_context(|| format!("Failed to bind Unix domain socket at {:?}", socket_path))?;

        info!("Bound IPC Unix Domain Socket successfully at: {:?}", socket_path);
        Ok(Self {
            socket_path,
            listener,
        })
    }

    pub fn accept(&self) -> Result<UnixStream> {
        let (stream, _) = self.listener.accept()?;
        Ok(stream)
    }
}

impl Drop for IpcSocketListener {
    fn drop(&mut self) {
        if self.socket_path.exists() {
            if let Err(e) = fs::remove_file(&self.socket_path) {
                warn!("Failed to cleanup socket file {:?}: {}", self.socket_path, e);
            }
        }
    }
}
