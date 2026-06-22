"""Generate a complex 120 sqm apartment concept model.

The model is intentionally opinionated because the request has no input
parameters. It creates a 12 m x 10 m large-flat concept with walls, doors,
windows, room floor finishes, furniture, kitchen fixtures, bathrooms, balcony,
and a 2D plan DXF.
"""

from __future__ import annotations

import argparse
import itertools
import os
from dataclasses import dataclass
from pathlib import Path
from typing import Iterable

os.environ.setdefault("XDG_CACHE_HOME", str(Path.cwd() / ".cache"))

import cadquery as cq
from cadquery import exporters


W = 12_000.0
D = 10_000.0
SLAB = 160.0
WALL_H = 2_850.0
OUTER_T = 220.0
INNER_T = 120.0


COLORS = {
    "slab": cq.Color(0.70, 0.70, 0.68),
    "wall": cq.Color(0.86, 0.86, 0.82),
    "floor_living": cq.Color(0.76, 0.68, 0.52),
    "floor_bed": cq.Color(0.66, 0.55, 0.43),
    "floor_wet": cq.Color(0.55, 0.66, 0.72),
    "floor_balcony": cq.Color(0.50, 0.52, 0.48),
    "wood": cq.Color(0.45, 0.25, 0.12),
    "fabric": cq.Color(0.23, 0.36, 0.52),
    "bed": cq.Color(0.82, 0.86, 0.90),
    "counter": cq.Color(0.18, 0.18, 0.18),
    "appliance": cq.Color(0.72, 0.74, 0.74),
    "glass": cq.Color(0.42, 0.76, 0.95, 0.45),
    "plant": cq.Color(0.16, 0.42, 0.18),
    "metal": cq.Color(0.45, 0.45, 0.48),
    "white": cq.Color(0.95, 0.95, 0.92),
    "water": cq.Color(0.26, 0.54, 0.84),
}


@dataclass(frozen=True)
class Room:
    name: str
    x1: float
    y1: float
    x2: float
    y2: float
    floor_key: str


@dataclass(frozen=True)
class Primitive:
    kind: str
    name: str
    x: float
    y: float
    z: float
    dx: float = 0
    dy: float = 0
    dz: float = 0
    radius: float = 0
    height: float = 0
    color_key: str = "wall"
    angle: float = 0


ROOMS = [
    Room("客餐厅", 220, 4_200, 6_000, 9_200, "floor_living"),
    Room("阳台", 220, 9_200, 8_200, 9_780, "floor_balcony"),
    Room("厨房", 8_200, 6_200, 11_780, 9_780, "floor_wet"),
    Room("主卧", 220, 220, 4_200, 4_200, "floor_bed"),
    Room("衣帽间", 4_200, 220, 5_800, 2_100, "floor_bed"),
    Room("主卫", 4_200, 2_100, 5_800, 4_200, "floor_wet"),
    Room("次卧", 5_800, 220, 8_800, 3_800, "floor_bed"),
    Room("儿童房/书房", 8_800, 220, 11_780, 3_800, "floor_bed"),
    Room("走廊玄关", 5_800, 3_800, 8_800, 6_200, "floor_living"),
    Room("公卫", 8_800, 3_800, 10_400, 5_800, "floor_wet"),
    Room("洗衣储物", 10_400, 3_800, 11_780, 5_800, "floor_wet"),
    Room("餐厨过渡", 6_000, 4_200, 8_200, 7_200, "floor_living"),
]


class ApartmentBuilder:
    def __init__(self) -> None:
        self.assy = cq.Assembly(name="120sqm_apartment")
        self._counter = itertools.count(1)
        self.primitives: list[Primitive] = []

    def add(self, obj: cq.Workplane, name: str, color_key: str) -> None:
        unique = f"{next(self._counter):03d}_{name}"
        self.assy.add(obj, name=unique, color=COLORS[color_key])

    def box(
        self,
        name: str,
        x: float,
        y: float,
        z: float,
        dx: float,
        dy: float,
        dz: float,
        color_key: str,
        angle: float = 0,
    ) -> cq.Workplane:
        obj = cq.Workplane("XY").box(dx, dy, dz).translate((x, y, z + dz / 2))
        if angle:
            obj = obj.rotate((x, y, z), (x, y, z + 1), angle)
        self.add(obj, name, color_key)
        self.primitives.append(
            Primitive(
                kind="box",
                name=name,
                x=x,
                y=y,
                z=z,
                dx=dx,
                dy=dy,
                dz=dz,
                color_key=color_key,
                angle=angle,
            )
        )
        return obj

    def cylinder(
        self,
        name: str,
        x: float,
        y: float,
        z: float,
        radius: float,
        height: float,
        color_key: str,
    ) -> cq.Workplane:
        obj = cq.Workplane("XY").circle(radius).extrude(height).translate((x, y, z))
        self.add(obj, name, color_key)
        self.primitives.append(
            Primitive(
                kind="cylinder",
                name=name,
                x=x,
                y=y,
                z=z,
                radius=radius,
                height=height,
                color_key=color_key,
            )
        )
        return obj

    def wall_h(self, x1: float, x2: float, y: float, t: float = INNER_T) -> None:
        self.box("wall_h", (x1 + x2) / 2, y, SLAB, x2 - x1, t, WALL_H, "wall")

    def wall_v(self, x: float, y1: float, y2: float, t: float = INNER_T) -> None:
        self.box("wall_v", x, (y1 + y2) / 2, SLAB, t, y2 - y1, WALL_H, "wall")


def add_architecture(b: ApartmentBuilder) -> None:
    b.box("foundation_slab", W / 2, D / 2, 0, W, D, SLAB, "slab")
    for room in ROOMS:
        b.box(
            f"floor_{room.name}",
            (room.x1 + room.x2) / 2,
            (room.y1 + room.y2) / 2,
            SLAB,
            room.x2 - room.x1,
            room.y2 - room.y1,
            35,
            room.floor_key,
        )

    # Exterior walls with entrance and balcony/window breaks represented by glazing.
    b.wall_h(0, 5_650, 0, OUTER_T)
    b.wall_h(6_950, W, 0, OUTER_T)
    b.wall_h(0, 260, D, OUTER_T)
    b.wall_h(11_740, W, D, OUTER_T)
    b.wall_v(0, 0, D, OUTER_T)
    b.wall_v(W, 0, D, OUTER_T)

    # Main partitions. Gaps are intentional door openings.
    for y1, y2 in [(0, 1_850), (2_650, 4_200)]:
        b.wall_v(4_200, y1, y2)
    for y1, y2 in [(0, 1_750), (2_350, 4_200)]:
        b.wall_v(5_800, y1, y2)
    b.wall_h(0, 3_300, 4_200)
    b.wall_h(4_050, 5_800, 4_200)
    b.wall_h(5_800, 7_200, 3_800)
    b.wall_h(8_000, 12_000, 3_800)
    b.wall_v(8_800, 0, 2_900)
    b.wall_v(8_800, 3_650, 6_200)
    b.wall_v(10_400, 3_800, 5_800)
    b.wall_h(8_800, 12_000, 5_800)
    b.wall_h(5_800, 7_600, 6_200)
    b.wall_h(8_400, 12_000, 6_200)
    b.wall_v(8_200, 6_200, D)
    b.wall_h(5_900, 8_200, 7_200)
    b.wall_v(6_000, 4_200, 9_200)

    # Balcony railing and large glazing.
    b.box("balcony_glass_railing", 4_200, 9_820, SLAB + 80, 7_700, 45, 1_050, "glass")
    b.box("living_sliding_glass", 3_300, 9_185, SLAB + 60, 4_400, 45, 2_300, "glass")
    b.box("kitchen_window", 10_050, 9_820, SLAB + 800, 2_800, 45, 1_300, "glass")
    b.box("master_window", 1_800, 110, SLAB + 750, 2_400, 45, 1_250, "glass")
    b.box("bedroom_window", 7_300, 110, SLAB + 750, 1_800, 45, 1_250, "glass")
    b.box("study_window", 10_300, 110, SLAB + 750, 1_800, 45, 1_250, "glass")

    # Doors as wood slabs, some opened at angle.
    b.box("entry_door", 6_300, 85, SLAB + 20, 1_050, 55, 2_200, "wood", angle=18)
    for x, y, angle in [
        (3_650, 4_190, -55),
        (5_800, 2_250, 45),
        (7_600, 3_800, -48),
        (8_800, 3_250, 52),
        (9_500, 5_800, 42),
        (10_900, 5_800, -42),
    ]:
        b.box("interior_door", x, y, SLAB + 20, 820, 45, 2_100, "wood", angle=angle)


def add_living_and_dining(b: ApartmentBuilder) -> None:
    # Living zone: L sofa, TV wall, coffee table, rug, plants.
    b.box("living_rug", 2_500, 6_300, SLAB + 36, 2_900, 2_100, 18, "fabric")
    b.box("sofa_long", 1_950, 6_950, SLAB + 55, 2_700, 850, 520, "fabric")
    b.box("sofa_chaise", 840, 5_850, SLAB + 55, 900, 2_050, 520, "fabric")
    b.box("coffee_table", 2_650, 6_120, SLAB + 60, 1_150, 620, 260, "wood")
    b.box("tv_wall_panel", 5_800, 6_900, SLAB + 320, 90, 2_450, 1_420, "wood")
    b.box("tv_screen", 5_735, 6_900, SLAB + 900, 45, 1_520, 760, "counter")
    for x, y in [(520, 8_850), (5_500, 8_700), (520, 4_650)]:
        b.cylinder("plant_pot", x, y, SLAB + 35, 135, 260, "wood")
        b.cylinder("plant", x, y, SLAB + 295, 230, 580, "plant")

    # Dining for six.
    b.box("dining_table", 7_030, 5_800, SLAB + 55, 1_900, 950, 90, "wood")
    for x in [6_400, 7_030, 7_660]:
        for y, angle in [(5_110, 0), (6_490, 180)]:
            b.box("dining_chair_seat", x, y, SLAB + 50, 430, 430, 70, "wood", angle=angle)
            b.box("dining_chair_back", x, y + (190 if angle == 0 else -190), SLAB + 240, 430, 55, 440, "wood")
    b.cylinder("pendant_light_1", 6_700, 5_800, SLAB + 2_520, 95, 180, "metal")
    b.cylinder("pendant_light_2", 7_360, 5_800, SLAB + 2_520, 95, 180, "metal")


def add_kitchen(b: ApartmentBuilder) -> None:
    # L-shaped kitchen and island.
    b.box("kitchen_back_counter", 10_100, 9_420, SLAB + 60, 3_300, 560, 850, "counter")
    b.box("kitchen_right_counter", 11_480, 7_750, SLAB + 60, 560, 2_700, 850, "counter")
    b.box("kitchen_island", 9_250, 7_300, SLAB + 60, 1_700, 850, 900, "counter")
    b.box("fridge", 8_620, 9_320, SLAB + 60, 760, 720, 1_950, "appliance")
    b.box("oven", 10_850, 9_410, SLAB + 210, 620, 120, 460, "appliance")
    b.box("sink_basin", 9_760, 9_220, SLAB + 900, 680, 360, 70, "water")
    b.cylinder("cooktop_burner_1", 10_580, 9_080, SLAB + 920, 120, 18, "metal")
    b.cylinder("cooktop_burner_2", 10_900, 9_080, SLAB + 920, 120, 18, "metal")
    for x in [9_050, 9_450, 9_850]:
        b.box("bar_stool_seat", x, 6_640, SLAB + 520, 360, 360, 65, "wood")
        b.cylinder("bar_stool_leg", x, 6_640, SLAB + 70, 45, 450, "metal")
    b.box("upper_cabinets", 10_250, 9_700, SLAB + 1_700, 3_000, 300, 700, "wood")


def add_bedrooms(b: ApartmentBuilder) -> None:
    # Master suite.
    b.box("master_bed_base", 2_050, 1_600, SLAB + 50, 1_900, 2_050, 320, "wood")
    b.box("master_mattress", 2_050, 1_600, SLAB + 390, 1_780, 1_930, 240, "bed")
    b.box("master_headboard", 2_050, 560, SLAB + 320, 2_150, 140, 980, "wood")
    for x in [840, 3_260]:
        b.box("master_nightstand", x, 720, SLAB + 60, 420, 420, 430, "wood")
    b.box("master_wardrobe", 4_990, 1_100, SLAB + 60, 1_360, 480, 2_200, "wood")
    b.box("walkin_shelf", 4_460, 1_860, SLAB + 80, 430, 1_500, 1_950, "wood")
    b.box("walkin_shelf", 5_500, 1_020, SLAB + 80, 430, 1_260, 1_950, "wood")

    # Bedroom 2.
    b.box("bedroom2_bed", 7_050, 1_450, SLAB + 70, 1_450, 2_000, 470, "bed")
    b.box("bedroom2_desk", 6_600, 3_360, SLAB + 60, 1_120, 520, 760, "wood")
    b.box("bedroom2_wardrobe", 8_470, 1_900, SLAB + 80, 520, 1_600, 2_150, "wood")

    # Child/study room.
    b.box("study_bed", 10_250, 1_200, SLAB + 70, 1_250, 1_900, 450, "bed")
    b.box("study_long_desk", 10_250, 3_300, SLAB + 60, 2_000, 520, 760, "wood")
    b.box("study_bookshelf", 11_480, 2_200, SLAB + 80, 430, 1_800, 2_200, "wood")
    for x in [9_700, 10_250, 10_800]:
        b.box("book", x, 2_960, SLAB + 1_680, 110, 240, 210, "fabric")


def add_bath_and_service(b: ApartmentBuilder) -> None:
    # Bathrooms: vanity, toilet, shower/tub, glass.
    for prefix, ox, oy in [
        ("master_bath", 4_300, 2_190),
        ("public_bath", 8_900, 3_900),
    ]:
        b.box(f"{prefix}_vanity", ox + 380, oy + 1_520, SLAB + 50, 720, 420, 780, "white")
        b.box(f"{prefix}_basin", ox + 380, oy + 1_520, SLAB + 850, 520, 300, 65, "water")
        b.cylinder(f"{prefix}_toilet", ox + 1_130, oy + 520, SLAB + 50, 230, 360, "white")
        b.box(f"{prefix}_toilet_tank", ox + 1_130, oy + 260, SLAB + 350, 520, 110, 520, "white")
        b.box(f"{prefix}_shower_floor", ox + 420, oy + 460, SLAB + 45, 780, 780, 50, "water")
        b.box(f"{prefix}_shower_glass", ox + 820, oy + 460, SLAB + 80, 38, 780, 1_900, "glass")
    b.box("laundry_washer", 10_820, 4_350, SLAB + 60, 620, 620, 880, "appliance")
    b.box("laundry_dryer", 11_440, 4_350, SLAB + 60, 620, 620, 880, "appliance")
    b.box("storage_cabinet", 11_450, 5_320, SLAB + 80, 520, 740, 2_150, "wood")
    b.box("entry_shoe_cabinet", 6_760, 560, SLAB + 80, 1_500, 360, 1_250, "wood")
    b.box("entry_bench", 5_360, 560, SLAB + 60, 900, 360, 430, "wood")


def add_balcony(b: ApartmentBuilder) -> None:
    b.box("balcony_deck", 4_200, 9_510, SLAB + 48, 7_500, 430, 55, "floor_balcony")
    b.cylinder("balcony_table", 7_300, 9_520, SLAB + 70, 320, 650, "wood")
    for x in [6_760, 7_840]:
        b.box("balcony_chair", x, 9_450, SLAB + 60, 420, 420, 450, "wood")
    for x in [1_000, 1_650, 2_300, 9_100, 9_750, 10_400]:
        b.box("balcony_planter", x, 9_650, SLAB + 60, 520, 230, 260, "wood")
        b.cylinder("balcony_plant", x, 9_650, SLAB + 320, 180, 500, "plant")


def build_scene() -> ApartmentBuilder:
    builder = ApartmentBuilder()
    add_architecture(builder)
    add_living_and_dining(builder)
    add_kitchen(builder)
    add_bedrooms(builder)
    add_bath_and_service(builder)
    add_balcony(builder)
    return builder


def build_apartment() -> cq.Assembly:
    builder = build_scene()
    return builder.assy


def add_plan_box(msp, x1: float, y1: float, x2: float, y2: float, layer: str) -> None:
    msp.add_lwpolyline([(x1, y1), (x2, y1), (x2, y2), (x1, y2)], close=True, dxfattribs={"layer": layer})


def write_plan_dxf(path: Path) -> Path:
    import ezdxf

    path.parent.mkdir(parents=True, exist_ok=True)
    doc = ezdxf.new("R2010")
    doc.units = ezdxf.units.MM
    doc.header["$INSUNITS"] = 4
    for layer, color in [
        ("ROOMS", 3),
        ("WALLS", 7),
        ("FURNITURE", 5),
        ("TEXT", 2),
        ("WINDOWS", 4),
        ("DIMENSIONS", 1),
    ]:
        doc.layers.add(layer, color=color)
    msp = doc.modelspace()

    add_plan_box(msp, 0, 0, W, D, "WALLS")
    for room in ROOMS:
        add_plan_box(msp, room.x1, room.y1, room.x2, room.y2, "ROOMS")
        text = msp.add_text(room.name, dxfattribs={"layer": "TEXT", "height": 210})
        text.dxf.insert = ((room.x1 + room.x2) / 2 - 360, (room.y1 + room.y2) / 2)

    # Furniture plan markers.
    for x1, y1, x2, y2 in [
        (1_100, 5_800, 3_300, 7_400),
        (6_080, 5_320, 7_980, 6_280),
        (1_100, 650, 3_000, 2_650),
        (6_320, 650, 7_780, 2_650),
        (9_650, 650, 10_900, 2_550),
        (9_000, 8_900, 11_500, 9_760),
        (8_400, 6_850, 10_100, 7_760),
    ]:
        add_plan_box(msp, x1, y1, x2, y2, "FURNITURE")

    for x1, y1, x2, y2 in [
        (1_000, 90, 3_000, 90),
        (6_600, 90, 8_000, 90),
        (9_650, 90, 11_050, 90),
        (1_200, 9_880, 7_700, 9_880),
        (8_800, 9_880, 11_200, 9_880),
    ]:
        msp.add_line((x1, y1), (x2, y2), dxfattribs={"layer": "WINDOWS"})

    msp.add_line((0, -550), (W, -550), dxfattribs={"layer": "DIMENSIONS"})
    msp.add_text("12000 mm", dxfattribs={"layer": "DIMENSIONS", "height": 180}).dxf.insert = (5_350, -900)
    msp.add_line((-550, 0), (-550, D), dxfattribs={"layer": "DIMENSIONS"})
    msp.add_text("10000 mm", dxfattribs={"layer": "DIMENSIONS", "height": 180}).dxf.insert = (-1_400, 4_900)
    doc.saveas(path)
    return path


def _rotate_xy(x: float, y: float, cx: float, cy: float, angle: float) -> tuple[float, float]:
    if not angle:
        return x, y
    import math

    rad = math.radians(angle)
    dx = x - cx
    dy = y - cy
    return (
        cx + dx * math.cos(rad) - dy * math.sin(rad),
        cy + dx * math.sin(rad) + dy * math.cos(rad),
    )


def _add_3d_face(msp, points: list[tuple[float, float, float]], layer: str) -> None:
    while len(points) < 4:
        points.append(points[-1])
    msp.add_3dface(points[:4], dxfattribs={"layer": layer})


def _add_box_3d(msp, primitive: Primitive, layer: str) -> None:
    x0, x1 = primitive.x - primitive.dx / 2, primitive.x + primitive.dx / 2
    y0, y1 = primitive.y - primitive.dy / 2, primitive.y + primitive.dy / 2
    z0, z1 = primitive.z, primitive.z + primitive.dz
    raw = {
        "000": (x0, y0, z0),
        "100": (x1, y0, z0),
        "110": (x1, y1, z0),
        "010": (x0, y1, z0),
        "001": (x0, y0, z1),
        "101": (x1, y0, z1),
        "111": (x1, y1, z1),
        "011": (x0, y1, z1),
    }
    pts = {}
    for key, (x, y, z) in raw.items():
        rx, ry = _rotate_xy(x, y, primitive.x, primitive.y, primitive.angle)
        pts[key] = (rx, ry, z)
    for face in [
        ["000", "100", "110", "010"],
        ["001", "101", "111", "011"],
        ["000", "100", "101", "001"],
        ["100", "110", "111", "101"],
        ["110", "010", "011", "111"],
        ["010", "000", "001", "011"],
    ]:
        _add_3d_face(msp, [pts[key] for key in face], layer)


def _add_cylinder_3d(msp, primitive: Primitive, layer: str, segments: int = 16) -> None:
    import math

    bottom = []
    top = []
    for index in range(segments):
        angle = 2 * math.pi * index / segments
        x = primitive.x + primitive.radius * math.cos(angle)
        y = primitive.y + primitive.radius * math.sin(angle)
        bottom.append((x, y, primitive.z))
        top.append((x, y, primitive.z + primitive.height))
    for index in range(segments):
        nxt = (index + 1) % segments
        _add_3d_face(msp, [bottom[index], bottom[nxt], top[nxt], top[index]], layer)
    for index in range(1, segments - 1):
        _add_3d_face(msp, [bottom[0], bottom[index], bottom[index + 1]], layer)
        _add_3d_face(msp, [top[0], top[index], top[index + 1]], layer)


def write_3d_dxf(path: Path) -> Path:
    import ezdxf

    builder = build_scene()
    path.parent.mkdir(parents=True, exist_ok=True)
    doc = ezdxf.new("R2010")
    doc.units = ezdxf.units.MM
    doc.header["$INSUNITS"] = 4
    layer_colors = {
        "3D_SLAB": 8,
        "3D_WALL": 7,
        "3D_FLOOR": 3,
        "3D_FURNITURE": 5,
        "3D_GLASS": 4,
        "3D_PLANT": 94,
        "3D_FIXTURE": 2,
    }
    for layer, color in layer_colors.items():
        doc.layers.add(layer, color=color)
    msp = doc.modelspace()
    layer_by_color = {
        "slab": "3D_SLAB",
        "wall": "3D_WALL",
        "floor_living": "3D_FLOOR",
        "floor_bed": "3D_FLOOR",
        "floor_wet": "3D_FLOOR",
        "floor_balcony": "3D_FLOOR",
        "glass": "3D_GLASS",
        "plant": "3D_PLANT",
        "white": "3D_FIXTURE",
        "water": "3D_FIXTURE",
        "appliance": "3D_FIXTURE",
        "metal": "3D_FIXTURE",
    }
    for primitive in builder.primitives:
        layer = layer_by_color.get(primitive.color_key, "3D_FURNITURE")
        if primitive.kind == "box":
            _add_box_3d(msp, primitive, layer)
        elif primitive.kind == "cylinder":
            _add_cylinder_3d(msp, primitive, layer)
    label = msp.add_text(
        "120 SQM APARTMENT 3D DXF - generated by CAD automation",
        dxfattribs={"layer": "3D_FURNITURE", "height": 260},
    )
    label.dxf.insert = (250, -650, 0)
    doc.saveas(path)
    return path


def write_summary(path: Path) -> Path:
    path.parent.mkdir(parents=True, exist_ok=True)
    total_area = W * D / 1_000_000
    room_lines = [
        f"- {room.name}: {(room.x2 - room.x1) * (room.y2 - room.y1) / 1_000_000:.1f} sqm"
        for room in ROOMS
    ]
    path.write_text(
        "# 120 sqm Apartment Concept\n\n"
        f"Assumed shell: {W / 1000:.1f} m x {D / 1000:.1f} m = {total_area:.1f} sqm.\n\n"
        "Program: three bedrooms, two bathrooms, open living/dining, kitchen, entry, laundry/storage, balcony.\n\n"
        "Room allocation:\n"
        + "\n".join(room_lines)
        + "\n\nOutputs are concept CAD artifacts for testing automation, not construction documents.\n",
        encoding="utf-8",
    )
    return path


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Generate a complex 120 sqm apartment CAD concept.")
    parser.add_argument(
        "--out",
        type=Path,
        default=Path("output/apartment_120sqm/apartment_120sqm"),
        help="Output stem without extension.",
    )
    parser.add_argument(
        "--formats",
        nargs="+",
        default=["step", "stl", "svg", "dxf", "3d-dxf", "summary"],
        choices=["step", "stl", "svg", "dxf", "3d-dxf", "summary"],
        help="Output formats.",
    )
    return parser.parse_args()


def main() -> int:
    args = parse_args()
    args.out.parent.mkdir(parents=True, exist_ok=True)
    assembly: cq.Assembly | None = None
    outputs: list[Path] = []

    if "step" in args.formats or "stl" in args.formats or "svg" in args.formats:
        assembly = build_apartment()
    if "step" in args.formats:
        path = args.out.with_suffix(".step")
        assert assembly is not None
        assembly.save(str(path))
        outputs.append(path)
    if "stl" in args.formats:
        path = args.out.with_suffix(".stl")
        assert assembly is not None
        exporters.export(assembly.toCompound(), str(path))
        outputs.append(path)
    if "svg" in args.formats:
        path = args.out.with_name(f"{args.out.name}_preview").with_suffix(".svg")
        assert assembly is not None
        exporters.export(assembly.toCompound(), str(path))
        outputs.append(path)
    if "dxf" in args.formats:
        outputs.append(write_plan_dxf(args.out.with_suffix(".dxf")))
    if "3d-dxf" in args.formats:
        outputs.append(write_3d_dxf(args.out.with_name(f"{args.out.name}_3d").with_suffix(".dxf")))
    if "summary" in args.formats:
        outputs.append(write_summary(args.out.with_suffix(".md")))

    for path in outputs:
        print(path)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
