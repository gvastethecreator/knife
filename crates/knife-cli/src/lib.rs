pub mod error;
pub mod manifest;
pub mod runner;
pub mod sandbox;
pub mod windows_registry;

use std::{
    env,
    path::{Path, PathBuf},
};

use error::{KnifeError, Result};
use manifest::PluginManifest;

pub fn default_plugins_root() -> Result<PathBuf> {
    if let Some(path) = env::var_os("KNIFE_PLUGINS_DIR") {
        return Ok(PathBuf::from(path));
    }

    Ok(env::current_dir()?.join("plugins"))
}

pub fn resolve_plugin_dir(plugins_root: &Path, plugin_id: &str) -> Result<PathBuf> {
    if !plugins_root.exists() {
        return Err(KnifeError::PluginsRootNotFound(plugins_root.to_path_buf()));
    }

    let plugin_dir = plugins_root.join(plugin_id);
    if !plugin_dir.exists() {
        return Err(KnifeError::PluginNotFound {
            plugin_id: plugin_id.to_string(),
            plugin_dir: plugin_dir.display().to_string(),
        });
    }

    Ok(plugin_dir)
}

pub fn load_manifest(plugin_dir: &Path) -> Result<PluginManifest> {
    PluginManifest::load_from_path(&plugin_dir.join("manifest.json"))
}
