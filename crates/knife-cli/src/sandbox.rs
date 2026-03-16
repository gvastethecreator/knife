use std::{
    env, fs,
    path::{Path, PathBuf},
    process::Command,
};

use crate::error::{KnifeError, Result};

const VENV_DIR_NAME: &str = ".venv";
const SETUP_MARKER_DIR: &str = ".knife";
const SETUP_MARKER_FILE: &str = "setup-complete";

#[derive(Debug, Clone)]
pub struct PythonLauncher {
    pub program: String,
    pub args: Vec<String>,
}

#[derive(Debug, Clone)]
pub struct VirtualEnv {
    pub root_dir: PathBuf,
    pub scripts_dir: PathBuf,
}

impl VirtualEnv {
    pub fn python_path(&self) -> PathBuf {
        if cfg!(windows) {
            self.scripts_dir.join("python.exe")
        } else {
            self.scripts_dir.join("python")
        }
    }

    pub fn pip_path(&self) -> PathBuf {
        if cfg!(windows) {
            self.scripts_dir.join("pip.exe")
        } else {
            self.scripts_dir.join("pip")
        }
    }

    pub fn setup_marker(&self) -> PathBuf {
        self.root_dir
            .parent()
            .unwrap_or(&self.root_dir)
            .join(SETUP_MARKER_DIR)
            .join(SETUP_MARKER_FILE)
    }
}

pub fn venv_dir(plugin_dir: &Path) -> PathBuf {
    plugin_dir.join(VENV_DIR_NAME)
}

pub fn detect_python() -> Result<PythonLauncher> {
    let candidates = [
        ("python", Vec::<&str>::new()),
        ("py", vec!["-3"]),
        ("py", Vec::<&str>::new()),
    ];

    for (program, args) in candidates {
        let status = Command::new(program).args(&args).arg("--version").status();
        if let Ok(status) = status {
            if status.success() {
                return Ok(PythonLauncher {
                    program: program.to_string(),
                    args: args.into_iter().map(str::to_string).collect(),
                });
            }
        }
    }

    Err(KnifeError::PythonNotFound)
}

pub fn ensure_venv(plugin_dir: &Path) -> Result<VirtualEnv> {
    let venv_root = venv_dir(plugin_dir);
    let scripts_dir = if cfg!(windows) {
        venv_root.join("Scripts")
    } else {
        venv_root.join("bin")
    };

    let venv = VirtualEnv {
        root_dir: venv_root.clone(),
        scripts_dir,
    };

    if venv.python_path().exists() {
        return Ok(venv);
    }

    fs::create_dir_all(plugin_dir)?;
    let launcher = detect_python()?;
    let status = Command::new(&launcher.program)
        .args(&launcher.args)
        .arg("-m")
        .arg("venv")
        .arg(&venv_root)
        .status()?;

    if !status.success() {
        return Err(KnifeError::CommandFailed {
            context: "crear el entorno virtual".into(),
            code: status.code(),
        });
    }

    Ok(venv)
}

pub fn prefixed_path(bin_dir: &Path) -> Result<std::ffi::OsString> {
    let existing = env::var_os("PATH").unwrap_or_default();
    let mut paths = vec![bin_dir.to_path_buf()];
    paths.extend(env::split_paths(&existing));
    Ok(env::join_paths(paths).map_err(|error| {
        KnifeError::InvalidManifest(format!("no se pudo construir PATH para el entorno: {error}"))
    })?)
}

#[cfg(test)]
mod tests {
    use std::fs;

    use tempfile::tempdir;

    use super::{SETUP_MARKER_DIR, SETUP_MARKER_FILE, VirtualEnv, prefixed_path, venv_dir};

    #[test]
    fn builds_venv_path_consistently() {
        let dir = tempdir().expect("tempdir");
        assert_eq!(venv_dir(dir.path()), dir.path().join(".venv"));
    }

    #[test]
    fn prefixes_path_with_virtualenv_scripts() {
        let dir = tempdir().expect("tempdir");
        let scripts = dir.path().join("Scripts");
        fs::create_dir_all(&scripts).expect("create scripts dir");

        let path = prefixed_path(&scripts).expect("path should build");
        let text = path.to_string_lossy();

        assert!(text.contains(scripts.to_string_lossy().as_ref()));
    }

    #[test]
    fn setup_marker_is_created_under_plugin_metadata_dir() {
        let dir = tempdir().expect("tempdir");
        let venv = VirtualEnv {
            root_dir: dir.path().join(".venv"),
            scripts_dir: dir.path().join("Scripts"),
        };

        assert_eq!(
            venv.setup_marker(),
            dir.path().join(SETUP_MARKER_DIR).join(SETUP_MARKER_FILE)
        );
    }
}
