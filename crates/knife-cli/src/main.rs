use std::path::PathBuf;

use clap::{Parser, Subcommand};
use knife_cli::{default_plugins_root, error::KnifeError, load_manifest, resolve_plugin_dir, runner};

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
        /// Directorio raíz de plugins; por defecto usa KNIFE_PLUGINS_DIR o ./plugins-examples.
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

            runner::run_plugin(&plugin_dir, &manifest, &file_path)?;
            Ok(())
        }
    }
}
