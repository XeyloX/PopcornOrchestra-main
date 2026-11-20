"""Reproducible visual variation and optional per-kernel appearance overrides."""

from __future__ import annotations

from dataclasses import dataclass
import json
import math
from pathlib import Path
import random
from typing import Any


@dataclass(frozen=True, slots=True)
class KernelVisual:
    scale: tuple[float, float, float]
    color: tuple[float, float, float, float]
    shape_seed: int
    shape_variation: float


@dataclass(frozen=True, slots=True)
class PopcornVisual:
    seed: int
    lobe_count: int


@dataclass(frozen=True, slots=True)
class KernelVisualOverride:
    scale: tuple[float, float, float] | None = None
    color: tuple[float, float, float, float] | None = None
    shape_seed: int | None = None
    shape_variation: float | None = None


@dataclass(frozen=True, slots=True)
class PopcornVisualOverride:
    seed: int | None = None
    lobe_count: int | None = None


@dataclass(frozen=True, slots=True)
class VisualPreset:
    seed: int
    kernel_latitude_segments: int
    kernel_longitude_segments: int
    kernel_base_scale: tuple[float, float, float]
    kernel_size_variation: float
    kernel_shape_variation: float
    kernel_base_color: tuple[float, float, float, float]
    kernel_color_variation: float
    popcorn_min_lobes: int
    popcorn_max_lobes: int
    popcorn_lobe_scale_variation: float
    popcorn_position_jitter: float
    popcorn_color_variation: float
    kernel_overrides: dict[int, KernelVisualOverride]
    popcorn_overrides: dict[int, PopcornVisualOverride]

    def kernel_visual(self, index: int, seed_offset: int = 0) -> KernelVisual:
        rng = random.Random(self.seed + seed_offset + 1_000_003 * index)
        size = rng.uniform(
            1.0 - self.kernel_size_variation,
            1.0 + self.kernel_size_variation,
        )
        scale = tuple(
            base * size * rng.uniform(0.96, 1.04)
            for base in self.kernel_base_scale
        )
        color = tuple(
            min(1.0, max(0.0, base + rng.uniform(
                -self.kernel_color_variation,
                self.kernel_color_variation,
            )))
            for base in self.kernel_base_color[:3]
        ) + (self.kernel_base_color[3],)
        appearance = KernelVisual(
            scale=scale,
            color=color,
            shape_seed=rng.getrandbits(32),
            shape_variation=self.kernel_shape_variation,
        )

        override = self.kernel_overrides.get(index)
        if override is None:
            return appearance
        return KernelVisual(
            scale=override.scale if override.scale is not None else appearance.scale,
            color=override.color if override.color is not None else appearance.color,
            shape_seed=(
                override.shape_seed
                if override.shape_seed is not None
                else appearance.shape_seed
            ),
            shape_variation=(
                override.shape_variation
                if override.shape_variation is not None
                else appearance.shape_variation
            ),
        )

    def popcorn_visual(self, index: int, seed_offset: int = 0) -> PopcornVisual:
        rng = random.Random(self.seed + seed_offset + 2_000_033 * index + 17)
        appearance = PopcornVisual(
            seed=rng.getrandbits(32),
            lobe_count=rng.randint(self.popcorn_min_lobes, self.popcorn_max_lobes),
        )
        override = self.popcorn_overrides.get(index)
        if override is None:
            return appearance
        return PopcornVisual(
            seed=override.seed if override.seed is not None else appearance.seed,
            lobe_count=(
                override.lobe_count
                if override.lobe_count is not None
                else appearance.lobe_count
            ),
        )


def _mapping(value: Any, label: str) -> dict[str, Any]:
    if not isinstance(value, dict):
        raise ValueError(f"{label} must be a JSON object")
    return value


def _number(value: Any, label: str, *, minimum: float, maximum: float) -> float:
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        raise ValueError(f"{label} must be a number")
    result = float(value)
    if not math.isfinite(result) or not minimum <= result <= maximum:
        raise ValueError(f"{label} must be between {minimum} and {maximum}")
    return result


def _integer(value: Any, label: str, *, minimum: int, maximum: int) -> int:
    if isinstance(value, bool) or not isinstance(value, int):
        raise ValueError(f"{label} must be an integer")
    if not minimum <= value <= maximum:
        raise ValueError(f"{label} must be between {minimum} and {maximum}")
    return value


def _vector(
    value: Any,
    label: str,
    length: int,
    *,
    minimum: float,
    maximum: float,
) -> tuple[float, ...]:
    if not isinstance(value, list) or len(value) != length:
        raise ValueError(f"{label} must contain exactly {length} numbers")
    return tuple(
        _number(component, f"{label}[{index}]", minimum=minimum, maximum=maximum)
        for index, component in enumerate(value)
    )


def load_visual_preset(path: Path) -> VisualPreset:
    """Load visual defaults and per-index overrides from a JSON preset."""

    data = _mapping(json.loads(path.read_text(encoding="utf-8-sig")), "preset")
    kernel = _mapping(data.get("kernel", {}), "kernel")
    popcorn = _mapping(data.get("popcorn", {}), "popcorn")

    seed = _integer(data.get("seed", 42_042), "seed", minimum=0, maximum=2**32 - 1)
    kernel_latitude_segments = _integer(
        kernel.get("latitude_segments", 24),
        "kernel.latitude_segments",
        minimum=8,
        maximum=128,
    )
    kernel_longitude_segments = _integer(
        kernel.get("longitude_segments", 40),
        "kernel.longitude_segments",
        minimum=12,
        maximum=256,
    )
    kernel_base_scale = _vector(
        kernel.get("base_scale", [0.145, 0.108, 0.086]),
        "kernel.base_scale",
        3,
        minimum=0.001,
        maximum=1.0,
    )
    kernel_size_variation = _number(
        kernel.get("size_variation", 0.12),
        "kernel.size_variation",
        minimum=0.0,
        maximum=0.8,
    )
    kernel_shape_variation = _number(
        kernel.get("shape_variation", 0.12),
        "kernel.shape_variation",
        minimum=0.0,
        maximum=0.4,
    )
    kernel_base_color = _vector(
        kernel.get("base_color", [0.78, 0.53, 0.25, 1.0]),
        "kernel.base_color",
        4,
        minimum=0.0,
        maximum=1.0,
    )
    kernel_color_variation = _number(
        kernel.get("color_variation", 0.06),
        "kernel.color_variation",
        minimum=0.0,
        maximum=0.5,
    )

    popcorn_min_lobes = _integer(
        popcorn.get("min_lobes", 6),
        "popcorn.min_lobes",
        minimum=4,
        maximum=16,
    )
    popcorn_max_lobes = _integer(
        popcorn.get("max_lobes", 9),
        "popcorn.max_lobes",
        minimum=4,
        maximum=16,
    )
    if popcorn_min_lobes > popcorn_max_lobes:
        raise ValueError("popcorn.min_lobes must not exceed popcorn.max_lobes")

    kernel_overrides: dict[int, KernelVisualOverride] = {}
    popcorn_overrides: dict[int, PopcornVisualOverride] = {}
    overrides = _mapping(data.get("overrides", {}), "overrides")
    for raw_index, raw_override in overrides.items():
        try:
            index = int(raw_index)
        except (TypeError, ValueError) as error:
            raise ValueError(f"override key {raw_index!r} must be a non-negative kernel index") from error
        if index < 0 or str(index) != raw_index:
            raise ValueError(f"override key {raw_index!r} must be a non-negative integer string")

        override = _mapping(raw_override, f"overrides.{raw_index}")
        if "kernel" in override:
            values = _mapping(override["kernel"], f"overrides.{raw_index}.kernel")
            kernel_overrides[index] = KernelVisualOverride(
                scale=(
                    _vector(values["scale"], f"overrides.{raw_index}.kernel.scale", 3, minimum=0.001, maximum=1.0)
                    if "scale" in values
                    else None
                ),
                color=(
                    _vector(values["color"], f"overrides.{raw_index}.kernel.color", 4, minimum=0.0, maximum=1.0)
                    if "color" in values
                    else None
                ),
                shape_seed=(
                    _integer(values["shape_seed"], f"overrides.{raw_index}.kernel.shape_seed", minimum=0, maximum=2**32 - 1)
                    if "shape_seed" in values
                    else None
                ),
                shape_variation=(
                    _number(values["shape_variation"], f"overrides.{raw_index}.kernel.shape_variation", minimum=0.0, maximum=0.4)
                    if "shape_variation" in values
                    else None
                ),
            )

        if "popcorn" in override:
            values = _mapping(override["popcorn"], f"overrides.{raw_index}.popcorn")
            popcorn_overrides[index] = PopcornVisualOverride(
                seed=(
                    _integer(values["seed"], f"overrides.{raw_index}.popcorn.seed", minimum=0, maximum=2**32 - 1)
                    if "seed" in values
                    else None
                ),
                lobe_count=(
                    _integer(values["lobe_count"], f"overrides.{raw_index}.popcorn.lobe_count", minimum=4, maximum=16)
                    if "lobe_count" in values
                    else None
                ),
            )

    return VisualPreset(
        seed=seed,
        kernel_latitude_segments=kernel_latitude_segments,
        kernel_longitude_segments=kernel_longitude_segments,
        kernel_base_scale=kernel_base_scale,
        kernel_size_variation=kernel_size_variation,
        kernel_shape_variation=kernel_shape_variation,
        kernel_base_color=kernel_base_color,
        kernel_color_variation=kernel_color_variation,
        popcorn_min_lobes=popcorn_min_lobes,
        popcorn_max_lobes=popcorn_max_lobes,
        popcorn_lobe_scale_variation=_number(
            popcorn.get("lobe_scale_variation", 0.18),
            "popcorn.lobe_scale_variation",
            minimum=0.0,
            maximum=0.6,
        ),
        popcorn_position_jitter=_number(
            popcorn.get("position_jitter", 0.025),
            "popcorn.position_jitter",
            minimum=0.0,
            maximum=0.15,
        ),
        popcorn_color_variation=_number(
            popcorn.get("color_variation", 0.06),
            "popcorn.color_variation",
            minimum=0.0,
            maximum=0.4,
        ),
        kernel_overrides=kernel_overrides,
        popcorn_overrides=popcorn_overrides,
    )
