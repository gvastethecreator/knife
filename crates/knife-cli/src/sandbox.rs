use std::{
    env, fs,
    path::{Path, PathBuf},
    process::Command,
};

use crate::error::{KnifeError, Result};

const VENV_DIR_NAME: &str = ".venv";
const SETUP_MARKER_DIR: &str = ".knife";
const SETUP_MARKER_FILE: &str = "setup-complete";
const SETUP_STATE_VERSION: &[u8] = b"knife-setup-state-v1\n";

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

pub fn setup_is_current(plugin_dir: &Path, setup_command: &str, venv: &VirtualEnv) -> Result<bool> {
    let expected = setup_state(plugin_dir, setup_command)?;
    match fs::read(venv.setup_marker()) {
        Ok(current) => Ok(current == expected),
        Err(error) if error.kind() == std::io::ErrorKind::NotFound => Ok(false),
        Err(error) => Err(error.into()),
    }
}

pub fn record_setup_complete(
    plugin_dir: &Path,
    setup_command: &str,
    venv: &VirtualEnv,
) -> Result<()> {
    let marker = venv.setup_marker();
    if let Some(parent) = marker.parent() {
        fs::create_dir_all(parent)?;
    }

    fs::write(marker, setup_state(plugin_dir, setup_command)?)?;
    Ok(())
}

fn setup_state(plugin_dir: &Path, setup_command: &str) -> Result<Vec<u8>> {
    let requirements_path = plugin_dir.join("requirements.txt");
    let requirements = match fs::read(requirements_path) {
        Ok(contents) => Some(contents),
        Err(error) if error.kind() == std::io::ErrorKind::NotFound => None,
        Err(error) => return Err(error.into()),
    };

    let mut state = Vec::new();
    state.extend_from_slice(SETUP_STATE_VERSION);
    append_state_field(&mut state, b"command", setup_command.as_bytes());
    match requirements {
        Some(contents) => append_state_field(&mut state, b"requirements", &contents),
        None => state.extend_from_slice(b"requirements:missing\n"),
    }
    Ok(state)
}

fn append_state_field(state: &mut Vec<u8>, label: &[u8], value: &[u8]) {
    state.extend_from_slice(label);
    state.push(b':');
    state.extend_from_slice(value.len().to_string().as_bytes());
    state.push(b'\n');
    state.extend_from_slice(value);
    state.push(b'\n');
}

pub fn detect_python() -> Result<PythonLauncher> {
    let candidates = [
        ("python", Vec::<&str>::new()),
        ("py", vec!["-3"]),
        ("py", Vec::<&str>::new()),
    ];

    for (program, args) in candidates {
        let status = Command::new(program).args(&args).arg("--version").status();
        if let Ok(status) = status
            && status.success()
        {
            return Ok(PythonLauncher {
                program: program.to_string(),
                args: args.into_iter().map(str::to_string).collect(),
            });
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
    env::join_paths(paths).map_err(|error| {
        KnifeError::InvalidManifest(format!(
            "no se pudo construir PATH para el entorno: {error}"
        ))
    })
}

#[cfg(test)]
mod tests {
    use std::fs;

    use tempfile::tempdir;

    use super::{
        SETUP_MARKER_DIR, SETUP_MARKER_FILE, VirtualEnv, prefixed_path, record_setup_complete,
        setup_is_current, venv_dir,
    };

    fn test_venv(plugin_dir: &std::path::Path) -> VirtualEnv {
        VirtualEnv {
            root_dir: plugin_dir.join(".venv"),
            scripts_dir: plugin_dir.join("Scripts"),
        }
    }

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
        let venv = test_venv(dir.path());

        assert_eq!(
            venv.setup_marker(),
            dir.path().join(SETUP_MARKER_DIR).join(SETUP_MARKER_FILE)
        );
    }

    #[test]
    fn requirements_change_invalidates_setup_state() {
        let dir = tempdir().expect("tempdir");
        let venv = test_venv(dir.path());
        let command = "pip install -r requirements.txt";
        fs::write(dir.path().join("requirements.txt"), "pillow==12.3.0\n").expect("requirements");

        record_setup_complete(dir.path(), command, &venv).expect("record setup");
        assert!(setup_is_current(dir.path(), command, &venv).expect("current setup"));

        fs::write(dir.path().join("requirements.txt"), "pillow==12.3.1\n")
            .expect("changed requirements");
        assert!(!setup_is_current(dir.path(), command, &venv).expect("stale setup"));
    }

    #[test]
    fn command_change_and_legacy_marker_invalidate_setup_state() {
        let dir = tempdir().expect("tempdir");
        let venv = test_venv(dir.path());
        let old_command = "pip install -r requirements.txt";
        let new_command = "pip install --upgrade -r requirements.txt";
        fs::create_dir_all(venv.setup_marker().parent().expect("marker parent"))
            .expect("metadata dir");
        fs::write(venv.setup_marker(), old_command).expect("legacy marker");

        assert!(!setup_is_current(dir.path(), old_command, &venv).expect("legacy setup"));
        record_setup_complete(dir.path(), old_command, &venv).expect("record setup");
        assert!(!setup_is_current(dir.path(), new_command, &venv).expect("changed command"));
    }
}
