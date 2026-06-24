use std::{
    path::{Path, PathBuf},
    process::Command,
};

use clap::{Parser, Subcommand};
use knife_cli::{
    default_plugins_root, error::KnifeError, load_manifest, resolve_plugin_dir, runner,
    windows_registry,
};

#[derive(Debug, Parser)]
#[command(author, version, about = "Knife CLI: ejecutor mínimo del MVP técnico", long_about = None)]
struct Cli {
    #[command(subcommand)]
    command: Commands,
}

#[derive(Debug, Subcommand)]
enum Commands {
    /// Ejecuta un plugin contra un archivo específico.
    Run {
        /// ID del plugin, normalmente igual al nombre de su carpeta.
        plugin_id: String,
        /// Ruta absoluta o relativa del archivo de entrada.
        file_path: PathBuf,
        /// Directorio raíz de plugins; por defecto usa KNIFE_PLUGINS_DIR o ./plugins.
        #[arg(long, env = "KNIFE_PLUGINS_DIR")]
        plugins_root: Option<PathBuf>,
    },
    /// Comandos específicos para integración con Windows.
    Windows {
        #[command(subcommand)]
        command: WindowsCommands,
    },
}

#[derive(Debug, Subcommand)]
enum WindowsCommands {
    /// Registra la entrada del menú contextual para un plugin.
    Register {
        plugin_id: String,
        #[arg(long, env = "KNIFE_PLUGINS_DIR")]
        plugins_root: Option<PathBuf>,
        #[arg(long)]
        cli_path: Option<PathBuf>,
    },
    /// Elimina la entrada del menú contextual para un plugin.
    Unregister {
        plugin_id: String,
        #[arg(long, env = "KNIFE_PLUGINS_DIR")]
        plugins_root: Option<PathBuf>,
    },
}

fn main() {
    if let Err(error) = run() {
        eprintln!("knife-cli error: {error}");
        std::process::exit(1);
    }
}

fn run() -> Result<(), KnifeError> {
    let cli = Cli::parse();

    match cli.command {
        Commands::Run {
            plugin_id,
            file_path,
            plugins_root,
        } => {
            if !file_path.exists() {
                return Err(KnifeError::InputFileNotFound(file_path));
            }

            let plugins_root = match plugins_root {
                Some(path) => path,
                None => default_plugins_root()?,
            };

            let plugin_dir = resolve_plugin_dir(&plugins_root, &plugin_id)?;
            let manifest = load_manifest(&plugin_dir)?;

            if manifest.id != plugin_id {
                return Err(KnifeError::InvalidManifest(format!(
                    "el manifest declara id '{}' pero se pidió ejecutar '{}'",
                    manifest.id, plugin_id
                )));
            }

            if try_launch_hub_overlay(&plugin_id, &file_path, &plugins_root)? {
                return Ok(());
            }

            runner::run_plugin(&plugin_dir, &manifest, &file_path)?;
            Ok(())
        }
        Commands::Windows { command } => run_windows(command),
    }
}

fn try_launch_hub_overlay(
    plugin_id: &str,
    file_path: &Path,
    plugins_root: &Path,
) -> Result<bool, KnifeError> {
    if std::env::var_os("KNIFE_DISABLE_HUB_OVERLAY").is_some() {
        return Ok(false);
    }

    let current_exe = std::env::current_exe()?;
    let hub_exe = current_exe.with_file_name(if cfg!(windows) {
        "knife-hub.exe"
    } else {
        "knife-hub"
    });

    if !hub_exe.exists() {
        return Ok(false);
    }

    let mut command = Command::new(&hub_exe);
    command.arg("--overlay-run").arg(plugin_id).arg(file_path);
    command.env("KNIFE_PLUGINS_DIR", plugins_root);

    #[cfg(windows)]
    {
        use std::os::windows::process::CommandExt;
        const CREATE_NO_WINDOW: u32 = 0x0800_0000;
        command.creation_flags(CREATE_NO_WINDOW);
    }

    command.spawn()?;
    Ok(true)
}

fn run_windows(command: WindowsCommands) -> Result<(), KnifeError> {
    match command {
        WindowsCommands::Register {
            plugin_id,
            plugins_root,
            cli_path,
        } => {
            let plugins_root = plugins_root.unwrap_or(default_plugins_root()?);
            let plugin_dir = resolve_plugin_dir(&plugins_root, &plugin_id)?;
            let manifest = load_manifest(&plugin_dir)?;
            let cli_path = windows_registry::resolve_cli_path(cli_path)?;
            let entries = windows_registry::register_context_menu(&manifest, &cli_path)?;

            for entry in entries {
                println!("REGISTERED {} => {}", entry.key_path, entry.command);
            }
            Ok(())
        }
        WindowsCommands::Unregister {
            plugin_id,
            plugins_root,
        } => {
            let plugins_root = plugins_root.unwrap_or(default_plugins_root()?);
            let plugin_dir = resolve_plugin_dir(&plugins_root, &plugin_id)?;
            let manifest = load_manifest(&plugin_dir)?;
            let paths = windows_registry::unregister_context_menu(&manifest)?;

            for path in paths {
                println!("UNREGISTERED {}", path);
            }
            Ok(())
        }
    }
}
