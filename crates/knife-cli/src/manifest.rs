use std::{fs, path::Path};

use serde::Deserialize;

use crate::error::{KnifeError, Result};

#[derive(Debug, Clone, Deserialize, PartialEq, Eq)]
pub struct PluginManifest {
    pub id: String,
    pub name: String,
    pub version: String,
    pub author: Option<String>,
    pub description: Option<String>,
    pub context_menu: ContextMenu,
    pub environment: Environment,
    pub run: RunSection,
    pub gui: Option<GuiSection>,
}

#[derive(Debug, Clone, Deserialize, PartialEq, Eq)]
pub struct ContextMenu {
    pub target: Vec<String>,
    pub label: String,
    pub icon: Option<String>,
}

#[derive(Debug, Clone, Deserialize, PartialEq, Eq)]
pub struct Environment {
    #[serde(rename = "type")]
    pub environment_type: String,
    pub setup_command: Option<String>,
}

#[derive(Debug, Clone, Deserialize, PartialEq, Eq)]
pub struct RunSection {
    pub command: String,
}

#[derive(Debug, Clone, Deserialize, PartialEq, Eq)]
pub struct GuiSection {
    pub command: String,
}

impl PluginManifest {
    pub fn load_from_path(path: &Path) -> Result<Self> {
        let content = fs::read_to_string(path)?;
        let manifest: Self = serde_json::from_str(&content)?;
        manifest.validate()?;
        Ok(manifest)
    }

    pub fn validate(&self) -> Result<()> {
        if self.id.trim().is_empty() {
            return Err(KnifeError::InvalidManifest("'id' es obligatorio".into()));
        }

        if self.name.trim().is_empty() {
            return Err(KnifeError::InvalidManifest("'name' es obligatorio".into()));
        }

        if self.version.trim().is_empty() {
            return Err(KnifeError::InvalidManifest(
                "'version' es obligatorio".into(),
            ));
        }

        if self.context_menu.label.trim().is_empty() {
            return Err(KnifeError::InvalidManifest(
                "'context_menu.label' es obligatorio".into(),
            ));
        }

        if self.context_menu.target.is_empty() {
            return Err(KnifeError::InvalidManifest(
                "'context_menu.target' debe tener al menos un valor".into(),
            ));
        }

        if self.environment.environment_type.trim().is_empty() {
            return Err(KnifeError::InvalidManifest(
                "'environment.type' es obligatorio".into(),
            ));
        }

        if self.run.command.trim().is_empty() {
            return Err(KnifeError::InvalidManifest(
                "'run.command' es obligatorio".into(),
            ));
        }

        Ok(())
    }
}

#[cfg(test)]
mod tests {
    use super::PluginManifest;

    #[test]
    fn parses_valid_manifest() {
        let manifest = serde_json::from_str::<PluginManifest>(
            r#"{
                "id": "com.knife.echo",
                "name": "Echo",
                "version": "0.1.0",
                "context_menu": {
                    "target": ["text/plain"],
                    "label": "Echo"
                },
                "environment": {
                    "type": "python"
                },
                "run": {
                    "command": "python main.py \"{{file_path}}\""
                }
            }"#,
        )
        .expect("manifest should parse");

        manifest.validate().expect("manifest should validate");
        assert_eq!(manifest.id, "com.knife.echo");
    }

    #[test]
    fn rejects_empty_targets() {
        let manifest = PluginManifest {
            id: "com.knife.echo".into(),
            name: "Echo".into(),
            version: "0.1.0".into(),
            author: None,
            description: None,
            context_menu: super::ContextMenu {
                target: vec![],
                label: "Echo".into(),
                icon: None,
            },
            environment: super::Environment {
                environment_type: "python".into(),
                setup_command: None,
            },
            run: super::RunSection {
                command: "python main.py".into(),
            },
            gui: None,
        };

        assert!(manifest.validate().is_err());
    }
}
