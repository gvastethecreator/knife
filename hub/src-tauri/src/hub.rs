use std::{
    fs, io,
    path::{Path, PathBuf},
    process::Command,
    sync::Mutex,
    time::Duration,
};

use knife_cli::{
    error::KnifeError,
    load_manifest,
    manifest::PluginManifest,
    runner::{self, PluginEvent},
    sandbox::{self, VirtualEnv},
    windows_registry,
};
use serde::Serialize;
use tauri::{AppHandle, Emitter, Manager, PhysicalPosition, Size, WebviewWindow};
use tempfile::tempdir;
use thiserror::Error;
use walkdir::WalkDir;
use zip::ZipArchive;

const OVERLAY_WINDOW_LABEL: &str = "overlay";
const MAIN_WINDOW_LABEL: &str = "main";

#[derive(Debug)]
pub struct AppState {
    repo_root: PathBuf,
    plugins_root: PathBuf,
    cli_path: PathBuf,
    install_lock: Mutex<()>,
    overlay_launch: Option<OverlayLaunch>,
}

impl AppState {
    pub fn new() -> Self {
        let overlay_launch = OverlayLaunch::from_args(std::env::args_os().skip(1).collect());
        let repo_root = PathBuf::from(env!("CARGO_MANIFEST_DIR"))
            .join("..")
            .join("..")
            .canonicalize()
            .unwrap_or_else(|_| PathBuf::from(env!("CARGO_MANIFEST_DIR")));
        let plugins_root = std::env::var_os("KNIFE_PLUGINS_DIR")
            .map(PathBuf::from)
            .unwrap_or_else(|| repo_root.join("plugins"));
        let cli_path = repo_root
            .join("target")
            .join("debug")
            .join(if cfg!(windows) {
                "knife-cli.exe"
            } else {
                "knife-cli"
            });

        Self {
            repo_root,
            plugins_root,
            cli_path,
            install_lock: Mutex::new(()),
            overlay_launch,
        }
    }

    pub fn overlay_launch(&self) -> Option<OverlayLaunch> {
        self.overlay_launch.clone()
    }
}

#[derive(Debug, Clone)]
pub struct OverlayLaunch {
    plugin_id: String,
    file_path: PathBuf,
}

impl OverlayLaunch {
    fn from_args(args: Vec<std::ffi::OsString>) -> Option<Self> {
        let mut iter = args.into_iter();
        let mode = iter.next()?;
        if mode != std::ffi::OsStr::new("--overlay-run") {
            return None;
        }

        let plugin_id = iter.next()?.to_string_lossy().to_string();
        let file_path = PathBuf::from(iter.next()?);

        Some(Self {
            plugin_id,
            file_path,
        })
    }
}

#[derive(Debug, Error)]
enum HubError {
    #[error("plugin no encontrado: {0}")]
    PluginMissing(String),
    #[error("la fuente no existe: {0}")]
    SourceMissing(String),
    #[error("el plugin ya existe: {0}")]
    PluginAlreadyExists(String),
    #[error("no se encontró manifest.json dentro del plugin o del ZIP")]
    ManifestNotFound,
    #[error("no se encontró knife-cli en {0}")]
    CliMissing(String),
    #[error("falló la operación del Hub: {0}")]
    Generic(String),
    #[error(transparent)]
    Io(#[from] io::Error),
    #[error(transparent)]
    Json(#[from] serde_json::Error),
    #[error(transparent)]
    Knife(#[from] KnifeError),
    #[error(transparent)]
    Zip(#[from] zip::result::ZipError),
}

type HubResult<T> = Result<T, HubError>;

#[derive(Debug, Serialize)]
#[serde(rename_all = "camelCase")]
pub struct PluginSummary {
    id: String,
    name: String,
    version: String,
    description: Option<String>,
    environment_type: String,
    environment_state: String,
    registered: bool,
    context_menu_label: String,
    targets: Vec<String>,
    path: String,
    has_gui: bool,
    last_run_at: Option<String>,
    last_output_path: Option<String>,
    last_error: Option<String>,
}

#[derive(Debug, Serialize)]
#[serde(rename_all = "camelCase")]
pub struct OperationResult {
    title: String,
    message: String,
    details: Vec<String>,
}

#[derive(Debug, Serialize)]
#[serde(rename_all = "camelCase")]
pub struct HubContext {
    plugins_root: String,
    cli_path: String,
    plugin_count: usize,
}

#[derive(Debug, Clone, Serialize)]
#[serde(rename_all = "camelCase")]
pub struct OverlayPayload {
    phase: String,
    plugin_id: String,
    file_path: String,
    progress: u8,
    status: String,
    detail: Option<String>,
    output_path: Option<String>,
}

#[tauri::command]
pub fn close_overlay(app: AppHandle) -> Result<(), String> {
    if let Some(window) = app.get_webview_window(OVERLAY_WINDOW_LABEL) {
        window.hide().map_err(|error| error.to_string())?;
    }
    app.exit(0);
    Ok(())
}

pub fn configure_windows(app: &tauri::App) -> Result<(), String> {
    let state = app.state::<AppState>();
    let main = app
        .get_webview_window(MAIN_WINDOW_LABEL)
        .ok_or_else(|| "no se encontró la ventana principal".to_string())?;
    let overlay = app
        .get_webview_window(OVERLAY_WINDOW_LABEL)
        .ok_or_else(|| "no se encontró la ventana overlay".to_string())?;

    if state.overlay_launch().is_some() {
        main.hide().map_err(|error| error.to_string())?;
        place_overlay_window(&overlay).map_err(|error| error.to_string())?;
        overlay.show().map_err(|error| error.to_string())?;
    } else {
        overlay.hide().map_err(|error| error.to_string())?;
        main.show().map_err(|error| error.to_string())?;
        main.set_focus().map_err(|error| error.to_string())?;
    }

    Ok(())
}

pub fn launch_overlay_if_requested(app: AppHandle) {
    let Some(request) = app.state::<AppState>().overlay_launch() else {
        return;
    };

    tauri::async_runtime::spawn(async move {
        tauri::async_runtime::spawn_blocking(move || {
            std::thread::sleep(Duration::from_millis(250));
            run_overlay_execution(app, request);
        });
    });
}

#[tauri::command]
pub fn get_hub_context(state: tauri::State<'_, AppState>) -> Result<HubContext, String> {
    let plugin_count = installed_plugin_dirs(&state.plugins_root)
        .map_err(|error| error.to_string())?
        .len();

    Ok(HubContext {
        plugins_root: state.plugins_root.display().to_string(),
        cli_path: state.cli_path.display().to_string(),
        plugin_count,
    })
}

#[tauri::command]
pub fn list_installed_plugins(
    state: tauri::State<'_, AppState>,
) -> Result<Vec<PluginSummary>, String> {
    let mut plugins = Vec::new();

    for plugin_dir in
        installed_plugin_dirs(&state.plugins_root).map_err(|error| error.to_string())?
    {
        let manifest = load_manifest(&plugin_dir).map_err(|error| error.to_string())?;
        plugins.push(summary_from_manifest(&plugin_dir, manifest));
    }

    plugins.sort_by(|a, b| a.name.cmp(&b.name));
    Ok(plugins)
}

#[tauri::command]
pub fn install_plugin(
    source_path: String,
    state: tauri::State<'_, AppState>,
) -> Result<OperationResult, String> {
    let _guard = state
        .install_lock
        .lock()
        .map_err(|error| error.to_string())?;
    install_plugin_impl(&state, Path::new(&source_path)).map_err(|error| error.to_string())
}

#[tauri::command]
pub fn uninstall_plugin(
    plugin_id: String,
    state: tauri::State<'_, AppState>,
) -> Result<OperationResult, String> {
    let _guard = state
        .install_lock
        .lock()
        .map_err(|error| error.to_string())?;
    uninstall_plugin_impl(&state, &plugin_id).map_err(|error| error.to_string())
}

#[tauri::command]
pub fn register_plugin_context_menu(
    plugin_id: String,
    state: tauri::State<'_, AppState>,
) -> Result<OperationResult, String> {
    let plugin_dir = state.plugins_root.join(&plugin_id);
    let manifest = load_manifest(&plugin_dir).map_err(|error| error.to_string())?;
    ensure_cli_exists(&state.cli_path).map_err(|error| error.to_string())?;
    let entries = windows_registry::register_context_menu(&manifest, &state.cli_path)
        .map_err(|error| error.to_string())?;

    Ok(OperationResult {
        title: format!("Registro actualizado · {}", manifest.name),
        message: "El menú contextual fue registrado correctamente.".into(),
        details: entries
            .into_iter()
            .map(|entry| format!("{} => {}", entry.key_path, entry.command))
            .collect(),
    })
}

#[tauri::command]
pub fn unregister_plugin_context_menu(
    plugin_id: String,
    state: tauri::State<'_, AppState>,
) -> Result<OperationResult, String> {
    let plugin_dir = state.plugins_root.join(&plugin_id);
    let manifest = load_manifest(&plugin_dir).map_err(|error| error.to_string())?;
    let removed =
        windows_registry::unregister_context_menu(&manifest).map_err(|error| error.to_string())?;

    Ok(OperationResult {
        title: format!("Menú eliminado · {}", manifest.name),
        message: "Se limpiaron las entradas del registro para este plugin.".into(),
        details: removed,
    })
}

#[tauri::command]
pub fn launch_plugin_gui(
    plugin_id: String,
    state: tauri::State<'_, AppState>,
) -> Result<OperationResult, String> {
    let plugin_dir = state.plugins_root.join(&plugin_id);
    if !plugin_dir.exists() {
        return Err(HubError::PluginMissing(plugin_id).to_string());
    }

    let manifest = load_manifest(&plugin_dir).map_err(|error| error.to_string())?;
    let gui_venv =
        prepare_gui_environment(&plugin_dir, &manifest).map_err(|error| error.to_string())?;

    let launch_bat = plugin_dir.join("launch_gui.bat");
    let launch_py = plugin_dir.join("gui.py");
    let shared_runner = state
        .repo_root
        .join("plugins")
        .join("_shared")
        .join("tool_plugin_app.py");

    if launch_bat.exists() {
        let mut command = Command::new("cmd");
        command.args(["/C", "start", "", &launch_bat.display().to_string()]);
        apply_gui_environment(&mut command, &plugin_dir, gui_venv.as_ref())
            .map_err(|error| error.to_string())?;
        command
            .spawn()
            .map_err(|error| HubError::Io(error).to_string())?;
    } else if launch_py.exists() {
        spawn_python_gui(&plugin_dir, &launch_py, gui_venv.as_ref())
            .map_err(|error| error.to_string())?;
    } else if shared_runner.exists() {
        let mut command = python_command(gui_venv.as_ref()).map_err(|error| error.to_string())?;
        command
            .arg(shared_runner)
            .arg("--plugin-dir")
            .arg(&plugin_dir);
        apply_gui_environment(&mut command, &plugin_dir, gui_venv.as_ref())
            .map_err(|error| error.to_string())?;
        command
            .spawn()
            .map_err(|error| HubError::Io(error).to_string())?;
    } else {
        return Err(
            HubError::Generic("El plugin no tiene GUI disponible todavía.".into()).to_string(),
        );
    }

    Ok(OperationResult {
        title: format!("GUI lanzada · {}", plugin_id),
        message: "Se abrió la interfaz del plugin en una ventana o navegador local.".into(),
        details: vec![plugin_dir.display().to_string()],
    })
}

#[tauri::command]
pub fn run_plugin_from_path(
    plugin_id: String,
    file_path: String,
    state: tauri::State<'_, AppState>,
) -> Result<OperationResult, String> {
    let plugin_dir = state.plugins_root.join(&plugin_id);
    if !plugin_dir.exists() {
        return Err(HubError::PluginMissing(plugin_id).to_string());
    }

    let input_path = PathBuf::from(&file_path);
    if !input_path.exists() {
        return Err(HubError::SourceMissing(file_path).to_string());
    }

    let manifest = load_manifest(&plugin_dir).map_err(|error| error.to_string())?;
    let mut details = Vec::new();
    let mut output_path: Option<String> = None;

    runner::run_plugin_with_observer(&plugin_dir, &manifest, &input_path, |event| match event {
        PluginEvent::Progress(value) => details.push(format!("Progreso: {value}%")),
        PluginEvent::Status(status) => details.push(format!("Estado: {status}")),
        PluginEvent::Success(path) => {
            output_path = Some(path.clone());
            details.push(format!("Salida: {path}"));
        }
        PluginEvent::Error(message) => details.push(format!("Error: {message}")),
        PluginEvent::Stdout(line) => details.push(format!("stdout: {line}")),
        PluginEvent::Stderr(line) => details.push(format!("stderr: {line}")),
    })
    .map_err(|error| error.to_string())?;

    Ok(OperationResult {
        title: format!("Ejecucion completada · {}", manifest.name),
        message: output_path
            .as_ref()
            .map(|path| format!("Resultado disponible en {path}"))
            .unwrap_or_else(|| "El plugin termino correctamente.".into()),
        details,
    })
}

fn prepare_gui_environment(
    plugin_dir: &Path,
    manifest: &PluginManifest,
) -> HubResult<Option<VirtualEnv>> {
    let has_requirements = plugin_dir.join("requirements.txt").exists();
    let needs_python_env = manifest.environment.environment_type == "python" || has_requirements;

    if !needs_python_env {
        return Ok(None);
    }

    let venv = sandbox::ensure_venv(plugin_dir)?;

    if let Some(setup_command) = resolve_gui_setup_command(plugin_dir, manifest) {
        if !sandbox::setup_is_current(plugin_dir, &setup_command, &venv)? {
            let mut command = if cfg!(windows) {
                let mut cmd = Command::new("cmd");
                cmd.arg("/C").arg(&setup_command);
                cmd
            } else {
                let mut cmd = Command::new("sh");
                cmd.arg("-lc").arg(&setup_command);
                cmd
            };

            apply_gui_environment(&mut command, plugin_dir, Some(&venv))?;
            let status = command.status()?;
            if !status.success() {
                return Err(HubError::Generic(format!(
                    "falló la preparación del entorno GUI para '{}' con código {:?}",
                    manifest.name,
                    status.code()
                )));
            }

            sandbox::record_setup_complete(plugin_dir, &setup_command, &venv)?;
        }
    }

    Ok(Some(venv))
}

fn resolve_gui_setup_command(plugin_dir: &Path, manifest: &PluginManifest) -> Option<String> {
    manifest
        .environment
        .setup_command
        .as_deref()
        .filter(|value| !value.trim().is_empty())
        .map(str::to_string)
        .or_else(|| {
            plugin_dir
                .join("requirements.txt")
                .exists()
                .then_some("pip install -r requirements.txt".to_string())
        })
}

fn apply_gui_environment(
    command: &mut Command,
    plugin_dir: &Path,
    venv: Option<&VirtualEnv>,
) -> HubResult<()> {
    command.current_dir(plugin_dir);
    command.env("KNIFE_PLUGIN_DIR", plugin_dir);

    if let Some(venv) = venv {
        command.env("VIRTUAL_ENV", &venv.root_dir);
        command.env("PATH", sandbox::prefixed_path(&venv.scripts_dir)?);
        command.env("KNIFE_VENV_PYTHON", venv.python_path());
        command.env("KNIFE_VENV_PIP", venv.pip_path());
    }

    Ok(())
}

fn python_command(venv: Option<&VirtualEnv>) -> HubResult<Command> {
    if let Some(venv) = venv {
        return Ok(Command::new(venv.python_path()));
    }

    let launcher = sandbox::detect_python()?;
    let mut command = Command::new(&launcher.program);
    command.args(&launcher.args);
    Ok(command)
}

fn spawn_python_gui(
    plugin_dir: &Path,
    script_path: &Path,
    venv: Option<&VirtualEnv>,
) -> HubResult<()> {
    let mut command = python_command(venv)?;
    command.arg(script_path);
    apply_gui_environment(&mut command, plugin_dir, venv)?;
    command.spawn()?;
    Ok(())
}

fn run_overlay_execution(app: AppHandle, request: OverlayLaunch) {
    let state = app.state::<AppState>();
    let plugin_dir = state.plugins_root.join(&request.plugin_id);

    emit_overlay(
        &app,
        OverlayPayload {
            phase: "starting".into(),
            plugin_id: request.plugin_id.clone(),
            file_path: request.file_path.display().to_string(),
            progress: 4,
            status: "Preparando ejecución…".into(),
            detail: Some(plugin_dir.display().to_string()),
            output_path: None,
        },
    );

    let result = (|| -> Result<(), String> {
        let manifest = load_manifest(&plugin_dir).map_err(|error| error.to_string())?;
        let mut progress = 8u8;
        let mut status = format!("Ejecutando {}", manifest.name);

        emit_overlay(
            &app,
            OverlayPayload {
                phase: "running".into(),
                plugin_id: request.plugin_id.clone(),
                file_path: request.file_path.display().to_string(),
                progress,
                status: status.clone(),
                detail: manifest.description.clone(),
                output_path: None,
            },
        );

        let mut success_output: Option<String> = None;
        runner::run_plugin_with_observer(&plugin_dir, &manifest, &request.file_path, |event| {
            let should_emit_follow_up =
                !matches!(&event, PluginEvent::Success(_) | PluginEvent::Error(_));

            match event {
                PluginEvent::Progress(value) => progress = value.max(progress),
                PluginEvent::Status(next_status) => status = next_status,
                PluginEvent::Success(path) => {
                    progress = 100;
                    success_output = Some(path.clone());
                    status = "Proceso completado".into();
                    emit_overlay(
                        &app,
                        OverlayPayload {
                            phase: "success".into(),
                            plugin_id: request.plugin_id.clone(),
                            file_path: request.file_path.display().to_string(),
                            progress,
                            status: "Listo".into(),
                            detail: Some("El plugin terminó correctamente.".into()),
                            output_path: Some(path),
                        },
                    );
                }
                PluginEvent::Error(message) => emit_overlay(
                    &app,
                    OverlayPayload {
                        phase: "error".into(),
                        plugin_id: request.plugin_id.clone(),
                        file_path: request.file_path.display().to_string(),
                        progress,
                        status: "Error ejecutando plugin".into(),
                        detail: Some(message),
                        output_path: None,
                    },
                ),
                PluginEvent::Stdout(line) | PluginEvent::Stderr(line) => emit_overlay(
                    &app,
                    OverlayPayload {
                        phase: "running".into(),
                        plugin_id: request.plugin_id.clone(),
                        file_path: request.file_path.display().to_string(),
                        progress,
                        status: status.clone(),
                        detail: Some(line),
                        output_path: success_output.clone(),
                    },
                ),
            }

            if should_emit_follow_up {
                emit_overlay(
                    &app,
                    OverlayPayload {
                        phase: "running".into(),
                        plugin_id: request.plugin_id.clone(),
                        file_path: request.file_path.display().to_string(),
                        progress,
                        status: status.clone(),
                        detail: None,
                        output_path: success_output.clone(),
                    },
                );
            }
        })
        .map_err(|error| error.to_string())?;

        if success_output.is_none() {
            emit_overlay(
                &app,
                OverlayPayload {
                    phase: "success".into(),
                    plugin_id: request.plugin_id.clone(),
                    file_path: request.file_path.display().to_string(),
                    progress: 100,
                    status: "Listo".into(),
                    detail: Some("El plugin terminó correctamente.".into()),
                    output_path: None,
                },
            );
        }

        Ok(())
    })();

    if let Err(error) = result {
        emit_overlay(
            &app,
            OverlayPayload {
                phase: "error".into(),
                plugin_id: request.plugin_id,
                file_path: request.file_path.display().to_string(),
                progress: 100,
                status: "Falló la ejecución".into(),
                detail: Some(error),
                output_path: None,
            },
        );
    }
}

fn emit_overlay(app: &AppHandle, payload: OverlayPayload) {
    if let Some(window) = app.get_webview_window(OVERLAY_WINDOW_LABEL) {
        let _ = window.emit("knife://overlay", payload);
    }
}

fn place_overlay_window(window: &WebviewWindow) -> tauri::Result<()> {
    let width = 420.0;
    let height = 160.0;
    window.set_size(Size::Logical(tauri::LogicalSize::new(width, height)))?;

    if let Some(monitor) = window.current_monitor()? {
        let screen = monitor.size();
        let origin = monitor.position();
        let margin_x = 24;
        let margin_y = 48;
        let x = origin.x + screen.width as i32 - width as i32 - margin_x;
        let y = origin.y + screen.height as i32 - height as i32 - margin_y;
        window.set_position(PhysicalPosition::new(x, y))?;
    }

    Ok(())
}

fn install_plugin_impl(state: &AppState, source_path: &Path) -> HubResult<OperationResult> {
    if !source_path.exists() {
        return Err(HubError::SourceMissing(source_path.display().to_string()));
    }

    let temp = tempdir()?;
    let extracted_root = if source_path.is_dir() {
        source_path.to_path_buf()
    } else {
        extract_zip(source_path, temp.path())?
    };

    let manifest_path = find_manifest_path(&extracted_root)?.ok_or(HubError::ManifestNotFound)?;
    let plugin_dir = manifest_path
        .parent()
        .ok_or(HubError::ManifestNotFound)?
        .to_path_buf();
    let manifest = load_manifest(&plugin_dir)?;
    let install_dir = state.plugins_root.join(&manifest.id);

    if install_dir.exists() {
        return Err(HubError::PluginAlreadyExists(manifest.id));
    }

    copy_dir_recursive(&plugin_dir, &install_dir)?;
    let mut details = vec![format!("Plugin copiado a {}", install_dir.display())];

    if state.cli_path.exists() {
        if let Ok(entries) = windows_registry::register_context_menu(&manifest, &state.cli_path) {
            details.extend(
                entries
                    .into_iter()
                    .map(|entry| format!("Registrado {}", entry.key_path)),
            );
        }
    }

    Ok(OperationResult {
        title: format!("Plugin instalado · {}", manifest.name),
        message: "El plugin quedó disponible en el Hub y en la carpeta plugins.".into(),
        details,
    })
}

fn uninstall_plugin_impl(state: &AppState, plugin_id: &str) -> HubResult<OperationResult> {
    let plugin_dir = state.plugins_root.join(plugin_id);
    if !plugin_dir.exists() {
        return Err(HubError::PluginMissing(plugin_id.into()));
    }

    let manifest = load_manifest(&plugin_dir)?;
    let mut details = Vec::new();

    if let Ok(paths) = windows_registry::unregister_context_menu(&manifest) {
        details.extend(
            paths
                .into_iter()
                .map(|path| format!("Registro limpiado: {}", path)),
        );
    }

    fs::remove_dir_all(&plugin_dir)?;
    details.push(format!("Directorio eliminado: {}", plugin_dir.display()));

    Ok(OperationResult {
        title: format!("Plugin eliminado · {}", manifest.name),
        message: "El plugin se desinstaló y se limpiaron sus rastros principales.".into(),
        details,
    })
}

fn installed_plugin_dirs(plugins_root: &Path) -> HubResult<Vec<PathBuf>> {
    let mut dirs = Vec::new();
    for entry in fs::read_dir(plugins_root)? {
        let entry = entry?;
        let path = entry.path();
        if !entry.file_type()?.is_dir() {
            continue;
        }
        if path
            .file_name()
            .and_then(|value| value.to_str())
            .map(|value| value.starts_with('_'))
            .unwrap_or(false)
        {
            continue;
        }
        if path.join("manifest.json").exists() {
            dirs.push(path);
        }
    }
    Ok(dirs)
}

fn summary_from_manifest(plugin_dir: &Path, manifest: PluginManifest) -> PluginSummary {
    let registered = windows_registry::is_context_menu_registered(&manifest);
    let environment_state = environment_state_for_plugin(plugin_dir, &manifest);

    PluginSummary {
        id: manifest.id,
        name: manifest.name,
        version: manifest.version,
        description: manifest.description,
        environment_type: manifest.environment.environment_type,
        environment_state,
        registered,
        context_menu_label: manifest.context_menu.label,
        targets: manifest.context_menu.target,
        path: plugin_dir.display().to_string(),
        has_gui: plugin_dir.join("launch_gui.bat").exists() || plugin_dir.join("gui.py").exists(),
        last_run_at: None,
        last_output_path: None,
        last_error: None,
    }
}

fn environment_state_for_plugin(plugin_dir: &Path, manifest: &PluginManifest) -> String {
    if manifest.environment.environment_type == "system" {
        return "ready".into();
    }

    if manifest.environment.environment_type != "python" {
        return "unknown".into();
    }

    let venv_root = sandbox::venv_dir(plugin_dir);
    let scripts_dir = if cfg!(windows) {
        venv_root.join("Scripts")
    } else {
        venv_root.join("bin")
    };
    let venv = VirtualEnv {
        root_dir: venv_root,
        scripts_dir,
    };

    if !venv.python_path().exists() {
        return "missing".into();
    }

    if let Some(setup_command) = resolve_gui_setup_command(plugin_dir, manifest) {
        match sandbox::setup_is_current(plugin_dir, &setup_command, &venv) {
            Ok(true) => {}
            Ok(false) | Err(_) => return "setupPending".into(),
        }
    }

    "ready".into()
}

fn ensure_cli_exists(cli_path: &Path) -> HubResult<()> {
    if cli_path.exists() {
        Ok(())
    } else {
        Err(HubError::CliMissing(cli_path.display().to_string()))
    }
}

fn extract_zip(source_path: &Path, destination: &Path) -> HubResult<PathBuf> {
    let file = fs::File::open(source_path)?;
    let mut archive = ZipArchive::new(file)?;
    for index in 0..archive.len() {
        let mut zipped = archive.by_index(index)?;
        let outpath = destination.join(zipped.mangled_name());
        if zipped.name().ends_with('/') {
            fs::create_dir_all(&outpath)?;
        } else {
            if let Some(parent) = outpath.parent() {
                fs::create_dir_all(parent)?;
            }
            let mut outfile = fs::File::create(&outpath)?;
            io::copy(&mut zipped, &mut outfile)?;
        }
    }
    Ok(destination.to_path_buf())
}

fn find_manifest_path(root: &Path) -> HubResult<Option<PathBuf>> {
    for entry in WalkDir::new(root).min_depth(1).max_depth(4) {
        let entry = entry.map_err(|error| HubError::Generic(error.to_string()))?;
        if entry.file_type().is_file() && entry.file_name() == "manifest.json" {
            return Ok(Some(entry.path().to_path_buf()));
        }
    }
    Ok(None)
}

fn copy_dir_recursive(source: &Path, target: &Path) -> HubResult<()> {
    fs::create_dir_all(target)?;
    for entry in WalkDir::new(source) {
        let entry = entry.map_err(|error| HubError::Generic(error.to_string()))?;
        let path = entry.path();
        let relative = path
            .strip_prefix(source)
            .map_err(|error| HubError::Generic(error.to_string()))?;
        if relative.as_os_str().is_empty() {
            continue;
        }
        if should_ignore(relative) {
            continue;
        }

        let destination = target.join(relative);
        if entry.file_type().is_dir() {
            fs::create_dir_all(&destination)?;
        } else {
            if let Some(parent) = destination.parent() {
                fs::create_dir_all(parent)?;
            }
            fs::copy(path, &destination)?;
        }
    }
    Ok(())
}

fn should_ignore(relative: &Path) -> bool {
    relative.components().any(|component| {
        let value = component.as_os_str().to_string_lossy();
        matches!(
            value.as_ref(),
            ".venv" | "__pycache__" | ".git" | "target" | "node_modules"
        )
    })
}

#[cfg(test)]
mod tests {
    use super::{environment_state_for_plugin, prepare_gui_environment, resolve_gui_setup_command};
    use knife_cli::manifest::{ContextMenu, Environment, PluginManifest, RunSection};
    use tempfile::tempdir;

    fn demo_manifest(environment_type: &str, setup_command: Option<&str>) -> PluginManifest {
        PluginManifest {
            id: "com.knife.demo-gui".into(),
            name: "Demo GUI".into(),
            version: "0.1.0".into(),
            author: None,
            description: Some("Fixture para probar el launcher GUI".into()),
            context_menu: ContextMenu {
                target: vec!["application/octet-stream".into()],
                label: "Demo GUI".into(),
                icon: None,
            },
            environment: Environment {
                environment_type: environment_type.into(),
                setup_command: setup_command.map(str::to_string),
            },
            run: RunSection {
                command: "python main.py \"{{file_path}}\"".into(),
            },
            gui: None,
        }
    }

    #[test]
    fn falls_back_to_requirements_for_gui_setup() {
        let dir = tempdir().expect("tempdir");
        std::fs::write(dir.path().join("requirements.txt"), "gradio\n").expect("requirements");

        let manifest = demo_manifest("system", None);
        let setup = resolve_gui_setup_command(dir.path(), &manifest);

        assert_eq!(setup.as_deref(), Some("pip install -r requirements.txt"));
    }

    #[test]
    fn prefers_manifest_setup_command_for_gui_setup() {
        let dir = tempdir().expect("tempdir");
        std::fs::write(dir.path().join("requirements.txt"), "gradio\n").expect("requirements");

        let manifest = demo_manifest("python", Some("python -c \"print('ready')\""));
        let setup = resolve_gui_setup_command(dir.path(), &manifest);

        assert_eq!(setup.as_deref(), Some("python -c \"print('ready')\""));
    }

    #[test]
    fn prepare_gui_environment_creates_venv_and_marker() {
        let dir = tempdir().expect("tempdir");
        let manifest = demo_manifest("python", Some("python -c \"print('gui-ready')\""));

        let venv = prepare_gui_environment(dir.path(), &manifest)
            .expect("gui environment should be prepared")
            .expect("python plugins should return a venv");

        assert!(venv.python_path().exists(), "venv python should exist");
        assert!(
            venv.setup_marker().exists(),
            "setup marker should be created"
        );
    }

    #[test]
    fn reports_setup_pending_after_requirements_change() {
        let dir = tempdir().expect("tempdir");
        let manifest = demo_manifest("python", Some("pip install -r requirements.txt"));
        let venv_root = dir.path().join(".venv");
        let scripts_dir = if cfg!(windows) {
            venv_root.join("Scripts")
        } else {
            venv_root.join("bin")
        };
        std::fs::create_dir_all(&scripts_dir).expect("scripts dir");
        std::fs::write(
            scripts_dir.join(if cfg!(windows) {
                "python.exe"
            } else {
                "python"
            }),
            b"fixture",
        )
        .expect("python fixture");
        std::fs::write(dir.path().join("requirements.txt"), "pillow==12.3.0\n")
            .expect("requirements");
        let venv = knife_cli::sandbox::VirtualEnv {
            root_dir: venv_root,
            scripts_dir,
        };
        knife_cli::sandbox::record_setup_complete(
            dir.path(),
            "pip install -r requirements.txt",
            &venv,
        )
        .expect("record setup");

        assert_eq!(environment_state_for_plugin(dir.path(), &manifest), "ready");
        std::fs::write(dir.path().join("requirements.txt"), "pillow==12.3.1\n")
            .expect("changed requirements");
        assert_eq!(
            environment_state_for_plugin(dir.path(), &manifest),
            "setupPending"
        );
    }
}
