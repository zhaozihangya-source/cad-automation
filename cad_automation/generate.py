"""Generate simple parametric CAD models from JSON specs.

Run with a Python environment that has CadQuery installed, for example:
    conda run -n cq-cli python -m cad_automation.generate --spec examples/cad_specs/l_bracket.json
"""

from __future__ import annotations

import argparse
import json
import os
from dataclasses import dataclass
from pathlib import Path
from typing import Any

# Keep ezdxf/font caches inside the workspace when Codex runs with a restricted
# home directory. Users can still override this before launching the command.
os.environ.setdefault("XDG_CACHE_HOME", str(Path.cwd() / ".cache"))

import cadquery as cq
from cadquery import exporters


SUPPORTED_FORMATS = ("step", "stl", "svg", "dxf")


class SpecError(ValueError):
    """Raised when a CAD spec is missing required values or is invalid."""


@dataclass(frozen=True)
class ExportResult:
    path: Path
    format: str


def _number(data: dict[str, Any], key: str, default: float | None = None) -> float:
    value = data.get(key, default)
    if value is None:
        raise SpecError(f"Missing required numeric field: {key}")
    if not isinstance(value, int | float):
        raise SpecError(f"Field {key!r} must be a number, got {type(value).__name__}")
    if value <= 0:
        raise SpecError(f"Field {key!r} must be positive, got {value}")
    return float(value)


def _point_list(value: Any, key: str) -> list[tuple[float, float]]:
    if value is None:
        return []
    if not isinstance(value, list):
        raise SpecError(f"Field {key!r} must be a list of [x, y] points")

    points: list[tuple[float, float]] = []
    for index, point in enumerate(value):
        if (
            not isinstance(point, list | tuple)
            or len(point) != 2
            or not all(isinstance(coord, int | float) for coord in point)
        ):
            raise SpecError(f"Point {index} in {key!r} must be [x, y]")
        points.append((float(point[0]), float(point[1])))
    return points


def _apply_edge_finish(part: cq.Workplane, spec: dict[str, Any]) -> cq.Workplane:
    fillet = spec.get("fillet_radius")
    chamfer = spec.get("chamfer")
    if fillet is not None and chamfer is not None:
        raise SpecError("Use either fillet_radius or chamfer, not both")
    if fillet is not None:
        radius = _number(spec, "fillet_radius")
        return part.edges().fillet(radius)
    if chamfer is not None:
        amount = _number(spec, "chamfer")
        return part.edges().chamfer(amount)
    return part


def make_box(spec: dict[str, Any]) -> cq.Workplane:
    length = _number(spec, "length")
    width = _number(spec, "width")
    height = _number(spec, "height")
    part = cq.Workplane("XY").box(length, width, height)
    return _apply_edge_finish(part, spec)


def make_plate(spec: dict[str, Any]) -> cq.Workplane:
    length = _number(spec, "length")
    width = _number(spec, "width")
    thickness = _number(spec, "thickness")
    hole_diameter = spec.get("hole_diameter")
    holes = _point_list(spec.get("holes"), "holes")

    part = cq.Workplane("XY").box(length, width, thickness)
    if holes:
        if hole_diameter is None:
            raise SpecError("hole_diameter is required when holes are provided")
        part = part.faces(">Z").workplane().pushPoints(holes).hole(float(hole_diameter))

    return _apply_edge_finish(part, spec)


def make_l_bracket(spec: dict[str, Any]) -> cq.Workplane:
    width = _number(spec, "width")
    depth = _number(spec, "depth")
    height = _number(spec, "height")
    base_thickness = _number(spec, "base_thickness")
    wall_thickness = _number(spec, "wall_thickness")

    if base_thickness >= height:
        raise SpecError("base_thickness must be smaller than height")
    if wall_thickness >= depth:
        raise SpecError("wall_thickness must be smaller than depth")

    base = cq.Workplane("XY").box(width, depth, base_thickness).translate(
        (0, 0, base_thickness / 2)
    )
    vertical = cq.Workplane("XY").box(width, wall_thickness, height).translate(
        (0, depth / 2 - wall_thickness / 2, base_thickness + height / 2)
    )
    part = base.union(vertical)

    hole_diameter = spec.get("hole_diameter")
    base_holes = _point_list(spec.get("base_holes"), "base_holes")
    wall_holes = _point_list(spec.get("wall_holes"), "wall_holes")
    if base_holes or wall_holes:
        if hole_diameter is None:
            raise SpecError("hole_diameter is required when holes are provided")
        diameter = float(hole_diameter)
        if base_holes:
            part = part.faces(">Z").workplane().pushPoints(base_holes).hole(
                diameter, base_thickness + 1
            )
        if wall_holes:
            part = part.faces(">Y").workplane(centerOption="CenterOfMass").pushPoints(
                wall_holes
            ).hole(diameter, wall_thickness + 1)

    return _apply_edge_finish(part, spec)


BUILDERS = {
    "box": make_box,
    "plate": make_plate,
    "l_bracket": make_l_bracket,
}


def load_spec(path: Path) -> dict[str, Any]:
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except json.JSONDecodeError as exc:
        raise SpecError(f"Invalid JSON in {path}: {exc}") from exc
    if not isinstance(data, dict):
        raise SpecError("Spec root must be a JSON object")
    return data


def build_model(spec: dict[str, Any]) -> cq.Workplane:
    kind = spec.get("kind")
    if kind not in BUILDERS:
        allowed = ", ".join(sorted(BUILDERS))
        raise SpecError(f"Unknown kind {kind!r}; expected one of: {allowed}")
    return BUILDERS[kind](spec)


def _export_dxf_projection(model: cq.Workplane, path: Path) -> None:
    """Export the highest planar face as a simple DXF profile."""
    top_face = model.faces(">Z").val()
    exporters.export(top_face, str(path))


def export_model(
    model: cq.Workplane,
    output_stem: Path,
    formats: list[str],
) -> list[ExportResult]:
    output_stem.parent.mkdir(parents=True, exist_ok=True)
    results: list[ExportResult] = []

    for format_name in formats:
        normalized = format_name.lower().lstrip(".")
        if normalized not in SUPPORTED_FORMATS:
            allowed = ", ".join(SUPPORTED_FORMATS)
            raise SpecError(f"Unsupported export format {format_name!r}; use: {allowed}")

        path = output_stem.with_suffix(f".{normalized}")
        if normalized == "dxf":
            _export_dxf_projection(model, path)
        else:
            exporters.export(model, str(path))
        results.append(ExportResult(path=path, format=normalized))

    return results


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="Generate CAD files from a parametric JSON spec."
    )
    parser.add_argument("--spec", required=True, type=Path, help="JSON CAD spec path.")
    parser.add_argument(
        "--out",
        type=Path,
        help="Output stem, without extension. Defaults to output/cad/<spec-name>.",
    )
    parser.add_argument(
        "--formats",
        nargs="+",
        default=["step", "stl", "svg", "dxf"],
        help=f"Export formats. Supported: {', '.join(SUPPORTED_FORMATS)}.",
    )
    return parser.parse_args()


def main() -> int:
    args = parse_args()
    spec = load_spec(args.spec)
    model = build_model(spec)
    output_stem = args.out or Path("output/cad") / args.spec.stem
    exports = export_model(model, output_stem, args.formats)
    for result in exports:
        print(f"{result.format}: {result.path}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
