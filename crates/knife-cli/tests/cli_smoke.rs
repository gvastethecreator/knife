use std::{fs, path::Path};

use tempfile::tempdir;

fn copy_dir_recursive(source: &Path, target: &Path) {
    fs::create_dir_all(target).expect("target dir");

    for entry in fs::read_dir(source).expect("read dir") {
        let entry = entry.expect("dir entry");
        let file_type = entry.file_type().expect("file type");
        let destination = target.join(entry.file_name());

        if file_type.is_dir() {
            copy_dir_recursive(&entry.path(), &destination);
        } else {
            fs::copy(entry.path(), destination).expect("copy file");
        }
    }
}

#[test]
fn cli_runs_python_fixture_and_writes_output() {
    let workspace = tempdir().expect("tempdir");
    let plugins_root = workspace.path().join("plugins");
    let plugin_source = Path::new(env!("CARGO_MANIFEST_DIR"))
        .join("..")
        .join("..")
        .join("plugins")
        .join("com.knife.echo");
    let plugin_target = plugins_root.join("com.knife.echo");

    copy_dir_recursive(&plugin_source, &plugin_target);

    let input_file = workspace.path().join("demo.txt");
    fs::write(&input_file, "knife smoke test").expect("write input file");

    let binary = env!("CARGO_BIN_EXE_knife-cli");
    let status = std::process::Command::new(binary)
        .env("KNIFE_DISABLE_HUB_OVERLAY", "1")
        .arg("run")
        .arg("com.knife.echo")
        .arg(&input_file)
        .arg("--plugins-root")
        .arg(&plugins_root)
        .status()
        .expect("run knife-cli");

    assert!(status.success(), "knife-cli should succeed");
    assert!(workspace.path().join("demo_knife.json").exists());
}
