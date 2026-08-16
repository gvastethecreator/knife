from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True)
class ModelSpec:
    key: str
    label: str
    backend: str
    description: str
    requires_hf_token: bool = False
    optional_dependency: str | None = None


MODEL_SPECS: dict[str, ModelSpec] = {
    "bria_fibo_edit_rmbg": ModelSpec(
        key="bria_fibo_edit_rmbg",
        label="BRIA Fibo-Edit-RMBG",
        backend="fibo_edit_rmbg",
        description="High-quality alpha matte using BriaFiboEditPipeline. Requires accepting the license on Hugging Face.",
        requires_hf_token=True,
    ),
    "bria_rmbg_2_0": ModelSpec(
        key="bria_rmbg_2_0",
        label="BRIA RMBG-2.0",
        backend="bria_rmbg_2_0",
        description="BRIA segmentation model based on BiRefNet. Requires accepting the license on Hugging Face.",
        requires_hf_token=True,
    ),
    "ben2": ModelSpec(
        key="ben2",
        label="BEN2",
        backend="ben2",
        description="Background Erase Network 2 with optional foreground refinement.",
        optional_dependency="ben2",
    ),
}


def choices() -> list[tuple[str, str]]:
    return [(spec.label, spec.key) for spec in MODEL_SPECS.values()]


def labels_map() -> dict[str, str]:
    return {spec.key: spec.label for spec in MODEL_SPECS.values()}
