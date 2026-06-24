use std::{
    fs,
    io::{BufRead, BufReader},
    path::{Path, PathBuf},
    process::{Command, ExitStatus, Stdio},
    sync::mpsc,
    thread,
};

use crate::{
    error::{KnifeError, Result},
    manifest::PluginManifest,
    sandbox::{VirtualEnv, ensure_venv, prefixed_path},
};

#[derive(Debug, Clone)]
pub struct TemplateContext {
    pub file_path: PathBuf,
    pub plugin_dir: PathBuf,
    pub output_dir: PathBuf,
    pub file_name: String,
    pub file_stem: String,
}

#[derive(Debug, Clone)]
pub enum PluginEvent {
    Progress(u8),
    Status(String),
    Success(String),
    Error(String),
    Stdout(String),
    Stderr(String),
}

pub fn run_plugin(
    plugin_dir: &Path,
    manifest: &PluginManifest,
    file_path: &Path,
) -> Result<ExitStatus> {
    run_plugin_with_observer(plugin_dir, manifest, file_path, |_event| {})
}

pub fn run_plugin_with_observer<F>(
    plugin_dir: &Path,
    manifest: &PluginManifest,
    file_path: &Path,
    mut observer: F,
) -> Result<ExitStatus>
where
    F: FnMut(PluginEvent),
{
    let input_file = file_path.canonicalize()?;
    let output_dir = input_file
        .parent()
        .ok_or_else(|| {
            KnifeError::InvalidManifest("el archivo de entrada no tiene directorio padre".into())
        })?
        .to_path_buf();

    let template_context = TemplateContext {
        file_path: input_file,
        plugin_dir: plugin_dir.to_path_buf(),
        output_dir,
        file_name: file_path
            .file_name()
            .map(|value| value.to_string_lossy().to_string())
            .ok_or_else(|| {
                KnifeError::InvalidManifest("el archivo de entrada no tiene nombre válido".into())
            })?,
        file_stem: file_path
            .file_stem()
            .map(|value| value.to_string_lossy().to_string())
            .ok_or_else(|| {
                KnifeError::InvalidManifest("el archivo de entrada no tiene stem válido".into())
            })?,
    };

    let venv = match manifest.environment.environment_type.as_str() {
        "python" => Some(ensure_venv(plugin_dir)?),
        "system" => None,
        other => {
            return Err(KnifeError::InvalidManifest(format!(
                "environment.type '{other}' todavía no está soportado"
            )));
        }
    };

    maybe_run_setup(plugin_dir, manifest, venv.as_ref())?;
    let rendered_command = render_command(&manifest.run.command, &template_context)?;
    run_direct_command(
        plugin_dir,
        &rendered_command,
        &template_context,
        venv.as_ref(),
        "ejecutar plugin",
        Some(&mut observer),
    )
}

pub fn render_command(template: &str, context: &TemplateContext) -> Result<String> {
    let rendered = template
        .replace("{{file_path}}", &context.file_path.to_string_lossy())
        .replace("{{plugin_dir}}", &context.plugin_dir.to_string_lossy())
        .replace("{{output_dir}}", &context.output_dir.to_string_lossy())
        .replace("{{file_name}}", &context.file_name)
        .replace("{{file_stem}}", &context.file_stem);

    if rendered.contains("{{") || rendered.contains("}}") {
        return Err(KnifeError::UnresolvedTemplate(rendered));
    }

    Ok(rendered)
}

fn maybe_run_setup(
    plugin_dir: &Path,
    manifest: &PluginManifest,
    venv: Option<&VirtualEnv>,
) -> Result<()> {
    let Some(setup_command) = manifest.environment.setup_command.as_deref() else {
        return Ok(());
    };

    if setup_command.trim().is_empty() {
        return Ok(());
    }

    let Some(venv) = venv else {
        return Ok(());
    };

    let marker = venv.setup_marker();
    if marker.exists() {
        return Ok(());
    }

    if let Some(parent) = marker.parent() {
        fs::create_dir_all(parent)?;
    }

    let status = run_shell_command(
        plugin_dir,
        setup_command,
        &TemplateContext {
            file_path: plugin_dir.to_path_buf(),
            plugin_dir: plugin_dir.to_path_buf(),
            output_dir: plugin_dir.to_path_buf(),
            file_name: plugin_dir
                .file_name()
                .map(|value| value.to_string_lossy().to_string())
                .unwrap_or_else(|| "plugin".into()),
            file_stem: plugin_dir
                .file_name()
                .map(|value| value.to_string_lossy().to_string())
                .unwrap_or_else(|| "plugin".into()),
        },
        Some(venv),
        "instalar dependencias del plugin",
        None,
    )?;

    if !status.success() {
        return Err(KnifeError::CommandFailed {
            context: "instalar dependencias del plugin".into(),
            code: status.code(),
        });
    }

    fs::write(marker, setup_command.as_bytes())?;
    Ok(())
}

fn run_shell_command(
    working_dir: &Path,
    command: &str,
    context: &TemplateContext,
    venv: Option<&VirtualEnv>,
    action_label: &str,
    observer: Option<&mut dyn FnMut(PluginEvent)>,
) -> Result<ExitStatus> {
    let mut process = if cfg!(windows) {
        let mut cmd = Command::new("cmd");
        cmd.arg("/C").arg(command);
        cmd
    } else {
        let mut cmd = Command::new("sh");
        cmd.arg("-lc").arg(command);
        cmd
    };

    process.current_dir(working_dir);
    process.env("KNIFE_FILE_PATH", &context.file_path);
    process.env("KNIFE_PLUGIN_DIR", &context.plugin_dir);
    process.env("KNIFE_OUTPUT_DIR", &context.output_dir);
    process.env("KNIFE_FILE_NAME", &context.file_name);
    process.env("KNIFE_FILE_STEM", &context.file_stem);

    if let Some(venv) = venv {
        process.env("VIRTUAL_ENV", &venv.root_dir);
        process.env("PATH", prefixed_path(&venv.scripts_dir)?);
        process.env("KNIFE_VENV_PYTHON", venv.python_path());
        process.env("KNIFE_VENV_PIP", venv.pip_path());
    }

    execute_process(process, action_label, observer)
}

fn run_direct_command(
    working_dir: &Path,
    command: &str,
    context: &TemplateContext,
    venv: Option<&VirtualEnv>,
    action_label: &str,
    observer: Option<&mut dyn FnMut(PluginEvent)>,
) -> Result<ExitStatus> {
    let command_parts = split_command(command)?;
    let (program, arguments) = command_parts
        .split_first()
        .ok_or_else(|| KnifeError::InvalidManifest("el comando renderizado quedó vacío".into()))?;

    let mut process = if program.eq_ignore_ascii_case("python") {
        if let Some(venv) = venv {
            Command::new(venv.python_path())
        } else {
            Command::new(program)
        }
    } else {
        Command::new(program)
    };

    process.args(arguments);
    process.current_dir(working_dir);
    process.env("KNIFE_FILE_PATH", &context.file_path);
    process.env("KNIFE_PLUGIN_DIR", &context.plugin_dir);
    process.env("KNIFE_OUTPUT_DIR", &context.output_dir);
    process.env("KNIFE_FILE_NAME", &context.file_name);
    process.env("KNIFE_FILE_STEM", &context.file_stem);

    if let Some(venv) = venv {
        process.env("VIRTUAL_ENV", &venv.root_dir);
        process.env("PATH", prefixed_path(&venv.scripts_dir)?);
        process.env("KNIFE_VENV_PYTHON", venv.python_path());
        process.env("KNIFE_VENV_PIP", venv.pip_path());
    }

    execute_process(process, action_label, observer)
}

fn execute_process(
    mut process: Command,
    action_label: &str,
    mut observer: Option<&mut dyn FnMut(PluginEvent)>,
) -> Result<ExitStatus> {
    process.stdout(Stdio::piped());
    process.stderr(Stdio::piped());

    let mut child = process.spawn()?;
    let stdout = child.stdout.take();
    let stderr = child.stderr.take();
    let (tx, rx) = mpsc::channel();

    if let Some(stdout) = stdout {
        let tx = tx.clone();
        thread::spawn(move || {
            let reader = BufReader::new(stdout);
            for line in reader.lines() {
                match line {
                    Ok(line) => {
                        let _ = tx.send((false, line));
                    }
                    Err(error) => {
                        let _ =
                            tx.send((true, format!("[knife-cli] error leyendo stdout: {error}")));
                        break;
                    }
                }
            }
        });
    }

    if let Some(stderr) = stderr {
        let tx = tx.clone();
        thread::spawn(move || {
            let reader = BufReader::new(stderr);
            for line in reader.lines() {
                match line {
                    Ok(line) => {
                        let _ = tx.send((true, line));
                    }
                    Err(error) => {
                        let _ =
                            tx.send((true, format!("[knife-cli] error leyendo stderr: {error}")));
                        break;
                    }
                }
            }
        });
    }

    drop(tx);

    for (is_stderr, line) in rx {
        if is_stderr {
            eprintln!("{line}");
        } else {
            println!("{line}");
        }

        if let Some(event) = parse_plugin_event(&line, is_stderr)
            && let Some(ref mut emit) = observer
        {
            emit(event);
        }
    }

    let status = child.wait()?;
    if !status.success() {
        if let Some(ref mut emit) = observer {
            emit(PluginEvent::Error(format!(
                "El proceso terminó con código {:?}",
                status.code()
            )));
        }
        return Err(KnifeError::CommandFailed {
            context: action_label.into(),
            code: status.code(),
        });
    }

    Ok(status)
}

fn parse_plugin_event(line: &str, is_stderr: bool) -> Option<PluginEvent> {
    let trimmed = line.trim();
    if let Some(value) = trimmed.strip_prefix("KNIFE_PROGRESS:") {
        let progress = value.trim().parse::<u8>().ok()?.min(100);
        return Some(PluginEvent::Progress(progress));
    }
    if let Some(value) = trimmed.strip_prefix("KNIFE_STATUS:") {
        return Some(PluginEvent::Status(value.trim().to_string()));
    }
    if let Some(value) = trimmed.strip_prefix("KNIFE_SUCCESS:") {
        return Some(PluginEvent::Success(value.trim().to_string()));
    }
    if let Some(value) = trimmed.strip_prefix("KNIFE_ERROR:") {
        return Some(PluginEvent::Error(value.trim().to_string()));
    }

    if is_stderr {
        Some(PluginEvent::Stderr(trimmed.to_string()))
    } else if !trimmed.is_empty() {
        Some(PluginEvent::Stdout(trimmed.to_string()))
    } else {
        None
    }
}

fn split_command(command: &str) -> Result<Vec<String>> {
    let mut parts = Vec::new();
    let mut current = String::new();
    let mut in_quotes = false;

    for character in command.chars() {
        match character {
            '"' => in_quotes = !in_quotes,
            ' ' | '\t' if !in_quotes => {
                if !current.is_empty() {
                    parts.push(std::mem::take(&mut current));
                }
            }
            _ => current.push(character),
        }
    }

    if in_quotes {
        return Err(KnifeError::InvalidManifest(
            "el comando del plugin tiene comillas desbalanceadas".into(),
        ));
    }

    if !current.is_empty() {
        parts.push(current);
    }

    if parts.is_empty() {
        return Err(KnifeError::InvalidManifest(
            "el comando del plugin no puede estar vacío".into(),
        ));
    }

    Ok(parts)
}

#[cfg(test)]
mod tests {
    use std::path::PathBuf;

    use super::{TemplateContext, render_command, split_command};

    #[test]
    fn expands_supported_placeholders() {
        let context = TemplateContext {
            file_path: PathBuf::from(r"C:\input files\demo.txt"),
            plugin_dir: PathBuf::from(r"D:\plugins\echo"),
            output_dir: PathBuf::from(r"C:\input files"),
            file_name: "demo.txt".into(),
            file_stem: "demo".into(),
        };

        let rendered = render_command(
            r#"python main.py "{{file_path}}" --plugin "{{plugin_dir}}" --out "{{output_dir}}" --stem "{{file_stem}}""#,
            &context,
        )
        .expect("template should render");

        assert!(rendered.contains(r#"C:\input files\demo.txt"#));
        assert!(rendered.contains(r#"D:\plugins\echo"#));
        assert!(rendered.contains(r#"C:\input files"#));
        assert!(rendered.contains(r#"demo"#));
    }

    #[test]
    fn rejects_unknown_placeholders() {
        let context = TemplateContext {
            file_path: PathBuf::from("input.txt"),
            plugin_dir: PathBuf::from("plugin"),
            output_dir: PathBuf::from("."),
            file_name: "input.txt".into(),
            file_stem: "input".into(),
        };

        assert!(render_command("python main.py {{unknown}}", &context).is_err());
    }

    #[test]
    fn splits_quoted_command_arguments() {
        let parts = split_command(r#"python main.py "C:\demo path\file.txt" --flag"#)
            .expect("command should split");

        assert_eq!(parts[0], "python");
        assert_eq!(parts[1], "main.py");
        assert_eq!(parts[2], r"C:\demo path\file.txt");
        assert_eq!(parts[3], "--flag");
    }
}
