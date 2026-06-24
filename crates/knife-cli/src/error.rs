use std::path::PathBuf;

use thiserror::Error;

#[derive(Debug, Error)]
pub enum KnifeError {
    #[error("no se encontró el directorio de plugins en {0}")]
    PluginsRootNotFound(PathBuf),

    #[error("no se encontró el plugin '{plugin_id}' en {plugin_dir}")]
    PluginNotFound {
        plugin_id: String,
        plugin_dir: String,
    },

    #[error("no se encontró el archivo de entrada en {0}")]
    InputFileNotFound(PathBuf),

    #[error("manifest inválido: {0}")]
    InvalidManifest(String),

    #[error("faltan placeholders soportados o quedaron variables sin resolver en el comando: {0}")]
    UnresolvedTemplate(String),

    #[error("no se encontró una instalación válida de Python en PATH")]
    PythonNotFound,

    #[error("esta operación solo está soportada en Windows")]
    WindowsOnlyOperation,

    #[error("falló el comando para {context} con código {code:?}")]
    CommandFailed { context: String, code: Option<i32> },

    #[error(transparent)]
    Io(#[from] std::io::Error),

    #[error(transparent)]
    Json(#[from] serde_json::Error),
}

pub type Result<T> = std::result::Result<T, KnifeError>;
