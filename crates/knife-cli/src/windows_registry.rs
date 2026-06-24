use std::path::{Path, PathBuf};

use crate::{error::Result, manifest::PluginManifest};

#[derive(Debug, Clone)]
pub struct RegistryEntryInfo {
    pub key_path: String,
    pub command: String,
    pub label: String,
}

pub fn build_command(cli_path: &Path, plugin_id: &str) -> String {
    format!("\"{}\" run {} \"%1\"", cli_path.display(), plugin_id)
}

pub fn sanitize_plugin_id(plugin_id: &str) -> String {
    plugin_id
        .chars()
        .map(|character| {
            if character.is_ascii_alphanumeric() {
                character
            } else {
                '_'
            }
        })
        .collect()
}

pub fn registry_paths_for_manifest(manifest: &PluginManifest) -> Vec<String> {
    let suffix = sanitize_plugin_id(&manifest.id);
    let mut unique_scopes = Vec::<&str>::new();

    for target in &manifest.context_menu.target {
        let scope = if target.starts_with("image/") {
            r"Software\Classes\SystemFileAssociations\image\shell"
        } else if target.starts_with("audio/") {
            r"Software\Classes\SystemFileAssociations\audio\shell"
        } else if target.starts_with("video/") {
            r"Software\Classes\SystemFileAssociations\video\shell"
        } else {
            r"Software\Classes\*\shell"
        };

        if !unique_scopes.contains(&scope) {
            unique_scopes.push(scope);
        }
    }

    unique_scopes
        .into_iter()
        .map(|scope| format!(r"{}\Knife_{}", scope, suffix))
        .collect()
}

pub fn preview_registry_entries(
    manifest: &PluginManifest,
    cli_path: &Path,
) -> Vec<RegistryEntryInfo> {
    let command = build_command(cli_path, &manifest.id);
    registry_paths_for_manifest(manifest)
        .into_iter()
        .map(|key_path| RegistryEntryInfo {
            key_path,
            command: command.clone(),
            label: manifest.context_menu.label.clone(),
        })
        .collect()
}

#[cfg(windows)]
pub fn is_context_menu_registered(manifest: &PluginManifest) -> bool {
    use winreg::{RegKey, enums::HKEY_CURRENT_USER};

    let hkcu = RegKey::predef(HKEY_CURRENT_USER);
    registry_paths_for_manifest(manifest)
        .iter()
        .any(|path| hkcu.open_subkey(path).is_ok())
}

#[cfg(not(windows))]
pub fn is_context_menu_registered(_manifest: &PluginManifest) -> bool {
    false
}

#[cfg(windows)]
pub fn register_context_menu(
    manifest: &PluginManifest,
    cli_path: &Path,
) -> Result<Vec<RegistryEntryInfo>> {
    use winreg::{RegKey, enums::HKEY_CURRENT_USER};

    let hkcu = RegKey::predef(HKEY_CURRENT_USER);
    let entries = preview_registry_entries(manifest, cli_path);

    for entry in &entries {
        let (key, _) = hkcu.create_subkey(&entry.key_path)?;
        key.set_value("", &entry.label)?;
        let (command_key, _) = key.create_subkey("command")?;
        command_key.set_value("", &entry.command)?;
    }

    Ok(entries)
}

#[cfg(not(windows))]
pub fn register_context_menu(
    _manifest: &PluginManifest,
    _cli_path: &Path,
) -> Result<Vec<RegistryEntryInfo>> {
    use crate::error::KnifeError;

    Err(KnifeError::WindowsOnlyOperation)
}

#[cfg(windows)]
pub fn unregister_context_menu(manifest: &PluginManifest) -> Result<Vec<String>> {
    use winreg::{RegKey, enums::HKEY_CURRENT_USER};

    let hkcu = RegKey::predef(HKEY_CURRENT_USER);
    let paths = registry_paths_for_manifest(manifest);

    for path in &paths {
        let _ = hkcu.delete_subkey_all(path);
    }

    Ok(paths)
}

#[cfg(not(windows))]
pub fn unregister_context_menu(_manifest: &PluginManifest) -> Result<Vec<String>> {
    use crate::error::KnifeError;

    Err(KnifeError::WindowsOnlyOperation)
}

pub fn resolve_cli_path(cli_path: Option<PathBuf>) -> Result<PathBuf> {
    match cli_path {
        Some(path) => Ok(path),
        None => Ok(std::env::current_exe()?),
    }
}

#[cfg(test)]
mod tests {
    use std::path::Path;

    use crate::manifest::{ContextMenu, Environment, PluginManifest, RunSection};

    use super::{
        build_command, preview_registry_entries, registry_paths_for_manifest, sanitize_plugin_id,
    };

    fn demo_manifest() -> PluginManifest {
        PluginManifest {
            id: "com.knife.extract-audio".into(),
            name: "Extraer Audio".into(),
            version: "0.1.0".into(),
            author: None,
            description: None,
            context_menu: ContextMenu {
                target: vec!["video/mp4".into(), "audio/wav".into()],
                label: "🎧 Knife: Extraer Audio".into(),
                icon: None,
            },
            environment: Environment {
                environment_type: "system".into(),
                setup_command: None,
            },
            run: RunSection {
                command: "ffmpeg -i {{file_path}}".into(),
            },
            gui: None,
        }
    }

    #[test]
    fn sanitizes_plugin_id_for_registry_keys() {
        assert_eq!(
            sanitize_plugin_id("com.knife.extract-audio"),
            "com_knife_extract_audio"
        );
    }

    #[test]
    fn builds_registry_entries_for_media_types() {
        let entries = registry_paths_for_manifest(&demo_manifest());
        assert_eq!(entries.len(), 2);
        assert!(
            entries
                .iter()
                .any(|value| value.contains("SystemFileAssociations\\video\\shell"))
        );
        assert!(
            entries
                .iter()
                .any(|value| value.contains("SystemFileAssociations\\audio\\shell"))
        );
    }

    #[test]
    fn previews_registry_command() {
        let manifest = demo_manifest();
        let entries = preview_registry_entries(&manifest, Path::new(r"C:\Knife\knife-cli.exe"));

        assert!(
            entries[0]
                .command
                .contains(r#""C:\Knife\knife-cli.exe" run com.knife.extract-audio "%1""#)
        );
        assert_eq!(entries[0].label, manifest.context_menu.label);
        assert!(
            build_command(Path::new(r"C:\Knife\knife-cli.exe"), &manifest.id)
                .contains("run com.knife.extract-audio")
        );
    }
}
