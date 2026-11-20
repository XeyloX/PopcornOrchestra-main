"""Interactive batch popcorn machine: Panda3D rendering + Bullet motion."""

from __future__ import annotations

from collections import deque
from collections.abc import Iterable
from dataclasses import dataclass
import math
from numbers import Real
from pathlib import Path
import random
import sys

# Allow this file to run directly without requiring PYTHONPATH to be set.
if __package__ in (None, ""):
    sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from direct.gui.OnscreenText import OnscreenText
from direct.showbase.ShowBase import ShowBase
from panda3d.bullet import (
    BulletCylinderShape,
    BulletPlaneShape,
    BulletRigidBodyNode,
    BulletSphereShape,
    BulletTriangleMesh,
    BulletTriangleMeshShape,
    BulletWorld,
    ZUp,
)
from panda3d.core import (
    AmbientLight,
    BitMask32,
    CardMaker,
    ClockObject,
    DirectionalLight,
    Geom,
    GeomNode,
    GeomTriangles,
    GeomVertexData,
    GeomVertexFormat,
    GeomVertexWriter,
    Material,
    NodePath,
    PandaNode,
    PNMImage,
    PointLight,
    Point3,
    Texture,
    TextNode,
    TransparencyAttrib,
    TransformState,
    Vec3,
    Vec4,
    WindowProperties,
)

from popcorn_orchestra.physics.expansion import ExpansionParameters, advance_expansion
from popcorn_orchestra.physics.model import advance_kernel
from popcorn_orchestra.physics.population import KernelInstance, generate_kernels
from popcorn_orchestra.visuals import KernelVisual, PopcornVisual, load_visual_preset


@dataclass(slots=True)
class KernelActor:
    """Visual and Bullet representation paired with one kernel model."""

    sample: KernelInstance
    body_np: object
    visual_np: object
    popped: bool = False
    pop_visual_age_s: float = 0.0


class PopcornMachine(ShowBase):
    """A 100-kernel interactive machine driven by the existing v1 model."""

    KERNEL_COUNT = 100
    MAX_KERNEL_COUNT = 200
    HEATER_COUNT = 5
    HEAT_MAP_RESOLUTION = 96
    HEATER_POSITIONS = (
        (0.0, 0.0),
        (1.65, 0.0),
        (-1.65, 0.0),
        (0.0, 1.65),
        (0.0, -1.65),
    )
    HEATER_HEAT_SPREAD = 0.75
    HEATER_STRENGTH_STEP = 0.10
    HEATER_TEMPERATURE_STEP_C = 10.0
    HEATER_TEMPERATURE_MIN_C = 150.0
    HEATER_TEMPERATURE_MAX_C = 400.0
    HEATER_OFF_TEMPERATURE_C = 25.0
    MACHINE_BASE_RADIUS = 3.48
    PAN_RADIUS = 2.96
    POT_WALL_HEIGHT = 1.20
    POT_INNER_RADIUS = 2.84
    POT_OUTER_RADIUS = 2.92
    KERNEL_COLLISION_RADIUS = 0.11
    POPPED_COLLISION_RADIUS = 0.25
    VISUAL_EXPANSION_SECONDS = 0.22
    CAMERA_PAN_SPEED = 6.0
    CAMERA_VERTICAL_SPEED = 6.0
    CAMERA_ROTATION_SPEED = 75.0
    CAMERA_XY_LIMIT = 12.0
    CAMERA_MIN_HEIGHT = 2.0
    CAMERA_MAX_HEIGHT = 12.0
    CAMERA_MIN_PAN_DISTANCE = 4.2
    CAMERA_PITCH_LIMIT = 80.0
    MOUSE_SHOT_INTERVAL_S = 0.45
    MOUSE_PLACE_INTERVAL_S = 0.22
    MOUSE_KERNEL_SHOT_SPEED = 24.0
    POT_FLOOR_Z = 0.0

    def __init__(self) -> None:
        super().__init__()
        self.disableMouse()

        properties = WindowProperties()
        properties.setTitle("Popcorn Orchestra | Interactive Popcorn Machine")
        properties.setSize(1280, 850)
        self.win.requestProperties(properties)
        self.setBackgroundColor(0.025, 0.035, 0.055, 1)

        self.world = BulletWorld()
        self.world.setGravity(Vec3(0, 0, -9.81))
        self.clock = ClockObject.getGlobalClock()

        self.seed = 42
        self.heat_temperature_c = 190.0
        self._heater_strengths = [1.0] * self.HEATER_COUNT
        self.selected_heater_index = 0
        self.heater_rings: list[NodePath] = []
        self.heater_indicators: list[NodePath] = []
        self._heat_map_weights: list[tuple[float, ...]] = []
        self.heat_map_texture: Texture | None = None
        self.heat_map_visual: NodePath | None = None
        self.time_scale = 1.0
        self.paused = False
        self.simulation_time_s = 0.0
        self.actors: list[KernelActor] = []
        self.pop_events: deque[float] = deque()
        self.expansion_parameters = ExpansionParameters()
        self._hud_timer = 0.0
        self._color_timer = 0.0
        self._camera_keys: set[str] = set()
        self._camera_tracks_pot = True
        self._camera_heading = 0.0
        self._camera_pitch = 0.0
        self._mouse_shooting = False
        self._mouse_placing = False
        self._mouse_shot_timer = 0.0
        self._mouse_place_timer = 0.0
        self._interaction_spawn_counter = 0
        self.visual_preset = load_visual_preset(Path(__file__).with_name("visuals.json"))
        self.kernel_visuals: dict[int, KernelVisual] = {}
        self.popcorn_visuals: dict[int, PopcornVisual] = {}

        self.sphere_template = NodePath(
            self._make_uv_sphere_geometry(
                "smooth-sphere-template",
                self.visual_preset.kernel_latitude_segments,
                self.visual_preset.kernel_longitude_segments,
            )
        )
        self.sphere_template.setTextureOff(1)
        self.surface_material = Material()
        self.surface_material.setSpecular(Vec4(0.10, 0.08, 0.05, 1))
        self.surface_material.setShininess(12)
        self.pan_material = Material()
        self.pan_material.setAmbient(Vec4(0.18, 0.21, 0.24, 1))
        self.pan_material.setDiffuse(Vec4(0.46, 0.50, 0.54, 1))
        self.pan_material.setSpecular(Vec4(0.56, 0.60, 0.64, 1))
        self.pan_material.setShininess(42)
        self.pot_material = Material()
        self.pot_material.setAmbient(Vec4(0.22, 0.24, 0.27, 1))
        self.pot_material.setDiffuse(Vec4(0.72, 0.75, 0.78, 1))
        self.pot_material.setSpecular(Vec4(0.67, 0.71, 0.75, 1))
        self.pot_material.setShininess(56)

        self._setup_lighting()
        self._create_machine()
        self._create_floor()
        self._setup_camera()
        self._setup_hud()
        self._bind_controls()
        self._spawn_batch(self.seed)

        self.taskMgr.add(self._update_camera, "update-popcorn-camera")
        self.taskMgr.add(self._update_simulation, "update-popcorn-machine")

    @property
    def heater_strengths(self) -> tuple[float, ...]:
        """Current normalized power for heaters [center, +X, -X, +Y, -Y]."""

        return tuple(self._heater_strengths)

    def set_heater_strength(self, index: int, strength: float) -> None:
        """Set one heater's live power from 0.0 (off) to 1.0 (full)."""

        if isinstance(index, bool) or not isinstance(index, int):
            raise TypeError("heater index must be an integer")
        if not 0 <= index < self.HEATER_COUNT:
            raise ValueError(f"heater index must be between 0 and {self.HEATER_COUNT - 1}")
        value = self._normalize_heater_strength(strength)
        self._heater_strengths[index] = value
        self._refresh_heater_visuals()
        if hasattr(self, "status_text"):
            self._update_hud()

    def set_heater_strengths(self, strengths: Iterable[float]) -> None:
        """Atomically set live heater powers in center, +X, -X, +Y, -Y order."""

        values = tuple(self._normalize_heater_strength(value) for value in strengths)
        if len(values) != self.HEATER_COUNT:
            raise ValueError(f"exactly {self.HEATER_COUNT} heater strengths are required")
        self._heater_strengths[:] = values
        self._refresh_heater_visuals()
        if hasattr(self, "status_text"):
            self._update_hud()

    @staticmethod
    def _normalize_heater_strength(strength: object) -> float:
        if isinstance(strength, bool) or not isinstance(strength, Real):
            raise TypeError("heater strength must be a real number from 0.0 to 1.0")
        value = float(strength)
        if not math.isfinite(value) or not 0.0 <= value <= 1.0:
            raise ValueError("heater strength must be between 0.0 and 1.0")
        return value

    def get_local_heat_temperature_c(self, x: float, y: float) -> float:
        """Return the effective heating temperature at a world-space XY position."""

        if (
            isinstance(x, bool)
            or isinstance(y, bool)
            or not isinstance(x, Real)
            or not isinstance(y, Real)
        ):
            raise TypeError("heat query coordinates must be real numbers")
        x_value, y_value = float(x), float(y)
        if not math.isfinite(x_value) or not math.isfinite(y_value):
            raise ValueError("heat query coordinates must be finite")

        local_strength = self._local_heater_strength(x_value, y_value)
        return self.HEATER_OFF_TEMPERATURE_C + local_strength * (
            self.heat_temperature_c - self.HEATER_OFF_TEMPERATURE_C
        )

    def _local_heater_strength(self, x: float, y: float) -> float:
        weights = self._local_heater_weights(x, y)
        return max(
            strength * weight
            for strength, weight in zip(self._heater_strengths, weights)
        )

    def _local_heater_weights(self, x: float, y: float) -> tuple[float, ...]:
        distances = tuple(
            math.hypot(x - heater_x, y - heater_y)
            for heater_x, heater_y in self.HEATER_POSITIONS
        )
        nearest_distance = min(distances)
        weights: list[float] = []
        variance = 2.0 * self.HEATER_HEAT_SPREAD**2
        for distance in distances:
            if distance == nearest_distance:
                weight = 1.0
            else:
                exponent = -(
                    (distance - nearest_distance) * (distance + nearest_distance)
                    / variance
                )
                weight = 0.0 if exponent < -745.0 else math.exp(exponent)
            weights.append(weight)
        return tuple(weights)

    def _precompute_heat_map_weights(self) -> None:
        resolution = self.HEAT_MAP_RESOLUTION
        self._heat_map_weights = []
        for pixel_y in range(resolution):
            world_y = (
                1.0 - pixel_y / (resolution - 1) * 2.0
            ) * self.POT_INNER_RADIUS
            for pixel_x in range(resolution):
                world_x = (
                    pixel_x / (resolution - 1) * 2.0 - 1.0
                ) * self.POT_INNER_RADIUS
                self._heat_map_weights.append(
                    self._local_heater_weights(world_x, world_y)
                )

    def _refresh_heater_visuals(self) -> None:
        for index, ring in enumerate(self.heater_rings):
            strength = self._heater_strengths[index]
            selected_highlight = 0.07 if index == self.selected_heater_index else 0.0
            ring.setColor(
                min(1.0, 0.12 + 0.88 * strength),
                min(1.0, 0.035 + 0.20 * strength + selected_highlight),
                0.025 + 0.045 * strength,
                1.0,
            )
        for index, indicator in enumerate(self.heater_indicators):
            strength = self._heater_strengths[index]
            indicator.setColor(
                0.06 + 0.94 * strength,
                0.025 + 0.19 * strength,
                0.018 + 0.055 * strength,
                1.0,
            )
        if self.heat_map_texture is not None:
            self._refresh_heat_map_texture()

    def _select_heater(self, index: int) -> None:
        self.selected_heater_index = index
        self._refresh_heater_visuals()
        self._update_hud(force=True)

    def _adjust_selected_heater(self, amount: float) -> None:
        self._adjust_heater(self.selected_heater_index, amount)

    def _adjust_heater(self, index: int, amount: float) -> None:
        strength = min(1.0, max(0.0, self._heater_strengths[index] + amount))
        self.set_heater_strength(
            index,
            strength,
        
        )
        for i, (x, y) in enumerate(self.HEATER_POSITIONS):
            print(
                f"Heater {i + 1}: "
                f"Power: {self._heater_strengths[i]:.0%} | "
                f"Temperature: {self.get_local_heat_temperature_c(x, y):.1f} C"
            )
        

    def _setup_lighting(self) -> None:
        ambient = AmbientLight("machine-ambient")
        ambient.setColor(Vec4(0.36, 0.39, 0.46, 1))
        self.render.setLight(self.render.attachNewNode(ambient))

        key = DirectionalLight("machine-key")
        key.setColor(Vec4(1.0, 0.91, 0.77, 1))
        key.setSpecularColor(Vec4(0.38, 0.34, 0.27, 1))
        key.getLens().setFilmSize(8, 8)
        key.getLens().setNearFar(1, 12)
        key.setShadowCaster(True, 1024, 1024)
        key_np = self.render.attachNewNode(key)
        key_np.setPos(1.2, -2.0, 4.2)
        key_np.lookAt(0, 0, -0.2)
        self._shadow_camera_mask = BitMask32.bit(30)
        key.setCameraMask(self._shadow_camera_mask)
        main_camera_mask = (
            BitMask32.allOn()
            & ~self._shadow_camera_mask
            & ~PandaNode.getOverallBit()
        )
        self.cam.node().setCameraMask(main_camera_mask)
        self.render.setLight(key_np)

        source_position = key_np.getPos(self.render)
        practical = PointLight("warm-practical-light")
        practical.setColor(Vec4(1.0, 0.73, 0.43, 1))
        practical.setSpecularColor(Vec4(0.45, 0.31, 0.16, 1))
        practical.setAttenuation(Vec3(1, 0, 0.012))
        practical_np = self.render.attachNewNode(practical)
        practical_np.setPos(source_position)
        self.render.setLight(practical_np)

        self._create_lamp_fixture(source_position)

        fill = DirectionalLight("machine-fill")
        fill.setColor(Vec4(0.18, 0.23, 0.32, 1))
        fill.setDirection(Vec3(4, 2, -3))
        self.render.setLight(self.render.attachNewNode(fill))
        self.render.setShaderAuto()

    def _create_lamp_fixture(self, position: Vec3) -> None:
        """Create a smooth, compact fixture around the visible warm light."""

        x, y, z = position
        stem = self._make_cylinder(
            "lamp-stem",
            0.035,
            0.72,
            (0.16, 0.19, 0.23, 1),
            segments=24,
        )
        stem.setPos(x, y, z + 0.68)

        shade = self._make_uv_sphere(
            "lamp-reflector",
            (0.48, 0.48, 0.14),
            (0.22, 0.25, 0.29, 1),
            latitude_segments=20,
            longitude_segments=40,
        )
        shade.setPos(x, y, z + 0.34)

        bezel = self._make_torus(
            "lamp-bezel",
            0.29,
            0.035,
            (0.47, 0.34, 0.20, 1),
            major_segments=48,
            tube_segments=12,
        )
        bezel.setPos(x, y, z + 0.19)

        bulb = self._make_uv_sphere(
            "visible-warm-bulb",
            (0.18, 0.18, 0.24),
            (1.0, 0.79, 0.42, 1),
            latitude_segments=28,
            longitude_segments=48,
        )
        bulb.setPos(x, y, z)
        bulb.setLightOff(1)
        bulb.setShaderOff(1)

        core = self._make_uv_sphere(
            "bulb-hot-core",
            (0.105, 0.105, 0.145),
            (1.0, 0.94, 0.72, 1),
            latitude_segments=20,
            longitude_segments=32,
        )
        core.setPos(x, y, z - 0.015)
        core.setLightOff(1)
        core.setShaderOff(1)

    def _make_uv_sphere(
        self,
        name: str,
        scale: tuple[float, float, float],
        color: tuple[float, float, float, float],
        latitude_segments: int,
        longitude_segments: int,
    ):
        """Build a smooth sphere mesh with radial normals."""

        visual = self.render.attachNewNode(
            self._make_uv_sphere_geometry(name, latitude_segments, longitude_segments)
        )
        visual.setScale(*scale)
        visual.setColor(*color)
        visual.setTwoSided(True)
        self._apply_surface_material(visual)
        return visual

    @staticmethod
    def _make_uv_sphere_geometry(
        name: str,
        latitude_segments: int,
        longitude_segments: int,
        shape_seed: int | None = None,
        shape_variation: float = 0.0,
    ) -> GeomNode:
        data = GeomVertexData(name, GeomVertexFormat.getV3n3(), Geom.UHStatic)
        vertex_writer = GeomVertexWriter(data, "vertex")
        normal_writer = GeomVertexWriter(data, "normal")
        shape_rng = random.Random(shape_seed)
        taper = shape_rng.uniform(-1.0, 1.0)
        lobe_strength = shape_rng.uniform(-1.0, 1.0)
        bend = shape_rng.uniform(-1.0, 1.0)
        phase = shape_rng.uniform(0.0, 2.0 * math.pi)

        for latitude in range(latitude_segments + 1):
            phi = math.pi * latitude / latitude_segments
            ring_radius = math.sin(phi)
            normal_z = math.cos(phi)
            for longitude in range(longitude_segments + 1):
                theta = 2.0 * math.pi * longitude / longitude_segments
                radial_detail = (
                    taper * normal_z
                    + lobe_strength * math.sin(3.0 * theta + phase) * ring_radius**2
                )
                deformed_radius = ring_radius * (
                    1.0 + shape_variation * radial_detail
                )
                x = deformed_radius * math.cos(theta)
                y = deformed_radius * math.sin(theta)
                z = normal_z + shape_variation * 0.22 * bend * ring_radius**2 * math.sin(
                    theta + phase
                )
                vertex_writer.addData3(x, y, z)
                normal_x = ring_radius * math.cos(theta)
                normal_y = ring_radius * math.sin(theta)
                normal_writer.addData3(normal_x, normal_y, normal_z)

        triangles = GeomTriangles(Geom.UHStatic)
        row_size = longitude_segments + 1
        for latitude in range(latitude_segments):
            for longitude in range(longitude_segments):
                a = latitude * row_size + longitude
                b = a + row_size
                triangles.addVertices(a, b, a + 1)
                triangles.addVertices(a + 1, b, b + 1)
        triangles.closePrimitive()

        geometry = Geom(data)
        geometry.addPrimitive(triangles)
        node = GeomNode(name)
        node.addGeom(geometry)
        return node

    def _apply_surface_material(self, visual) -> None:
        visual.setMaterial(self.surface_material, 1)

    def _make_cylinder(
        self,
        name: str,
        radius: float,
        height: float,
        color: tuple[float, float, float, float],
        segments: int = 64,
    ):
        """Build a simple two-sided cylinder mesh for the machine housing."""

        data = GeomVertexData(name, GeomVertexFormat.getV3n3(), Geom.UHStatic)
        writer = GeomVertexWriter(data, "vertex")
        normal_writer = GeomVertexWriter(data, "normal")

        for index in range(segments):
            angle = 2.0 * math.pi * index / segments
            x = radius * math.cos(angle)
            y = radius * math.sin(angle)
            writer.addData3(x, y, -height / 2.0)
            normal_writer.addData3(math.cos(angle), math.sin(angle), 0)
            writer.addData3(x, y, height / 2.0)
            normal_writer.addData3(math.cos(angle), math.sin(angle), 0)

        bottom_center = 2 * segments
        writer.addData3(0, 0, -height / 2.0)
        normal_writer.addData3(0, 0, -1)
        bottom_ring = bottom_center + 1
        for index in range(segments):
            angle = 2.0 * math.pi * index / segments
            writer.addData3(radius * math.cos(angle), radius * math.sin(angle), -height / 2.0)
            normal_writer.addData3(0, 0, -1)

        top_center = bottom_ring + segments
        writer.addData3(0, 0, height / 2.0)
        normal_writer.addData3(0, 0, 1)
        top_ring = top_center + 1
        for index in range(segments):
            angle = 2.0 * math.pi * index / segments
            writer.addData3(radius * math.cos(angle), radius * math.sin(angle), height / 2.0)
            normal_writer.addData3(0, 0, 1)

        triangles = GeomTriangles(Geom.UHStatic)
        for index in range(segments):
            nxt = (index + 1) % segments
            b0, t0 = 2 * index, 2 * index + 1
            b1, t1 = 2 * nxt, 2 * nxt + 1
            triangles.addVertices(b0, b1, t1)
            triangles.addVertices(b0, t1, t0)
            triangles.addVertices(bottom_center, bottom_ring + nxt, bottom_ring + index)
            triangles.addVertices(top_center, top_ring + index, top_ring + nxt)
        triangles.closePrimitive()

        geometry = Geom(data)
        geometry.addPrimitive(triangles)
        node = GeomNode(name)
        node.addGeom(geometry)
        visual = self.render.attachNewNode(node)
        visual.setColor(*color)
        self._apply_surface_material(visual)
        visual.setTwoSided(True)
        return visual

    def _make_torus(
        self,
        name: str,
        major_radius: float,
        tube_radius: float,
        color: tuple[float, float, float, float],
        major_segments: int = 64,
        tube_segments: int = 10,
    ):
        """Build a small torus mesh for the pan rim and glowing heater."""

        data = GeomVertexData(name, GeomVertexFormat.getV3n3(), Geom.UHStatic)
        writer = GeomVertexWriter(data, "vertex")
        normal_writer = GeomVertexWriter(data, "normal")

        for major in range(major_segments):
            u = 2.0 * math.pi * major / major_segments
            for tube in range(tube_segments):
                v = 2.0 * math.pi * tube / tube_segments
                ring = major_radius + tube_radius * math.cos(v)
                writer.addData3(
                    ring * math.cos(u),
                    ring * math.sin(u),
                    tube_radius * math.sin(v),
                )
                normal_writer.addData3(
                    math.cos(v) * math.cos(u),
                    math.cos(v) * math.sin(u),
                    math.sin(v),
                )

        triangles = GeomTriangles(Geom.UHStatic)
        for major in range(major_segments):
            next_major = (major + 1) % major_segments
            for tube in range(tube_segments):
                next_tube = (tube + 1) % tube_segments
                a = major * tube_segments + tube
                b = next_major * tube_segments + tube
                c = major * tube_segments + next_tube
                d = next_major * tube_segments + next_tube
                triangles.addVertices(a, b, d)
                triangles.addVertices(a, d, c)
        triangles.closePrimitive()

        geometry = Geom(data)
        geometry.addPrimitive(triangles)
        node = GeomNode(name)
        node.addGeom(geometry)
        visual = self.render.attachNewNode(node)
        visual.setColor(*color)
        self._apply_surface_material(visual)
        visual.setTwoSided(True)
        return visual

    @staticmethod
    def _make_pot_wall_geometry(
        name: str,
        inner_radius: float,
        outer_radius: float,
        height: float,
        segments: int = 128,
    ) -> GeomNode:
        data = GeomVertexData(name, GeomVertexFormat.getV3n3t2(), Geom.UHStatic)
        vertex_writer = GeomVertexWriter(data, "vertex")
        normal_writer = GeomVertexWriter(data, "normal")
        texcoord_writer = GeomVertexWriter(data, "texcoord")
        triangles = GeomTriangles(Geom.UHStatic)
        row_size = segments + 1
        top_outer_radius = outer_radius + 0.10
        top_inner_radius = inner_radius + 0.10

        def add_vertex(
            radius: float,
            angle: float,
            z: float,
            normal: Vec3,
            u: float,
            v: float,
        ) -> None:
            vertex_writer.addData3(
                radius * math.cos(angle),
                radius * math.sin(angle),
                z,
            )
            normal_writer.addData3(normal.x, normal.y, normal.z)
            texcoord_writer.addData2(u, v)

        for is_inner in (False, True):
            surface_start = data.getNumRows()
            bottom_radius = inner_radius if is_inner else outer_radius
            top_radius = top_inner_radius if is_inner else top_outer_radius
            radial_slope = (top_radius - bottom_radius) / height
            for row, (radius, z) in enumerate(((bottom_radius, 0.0), (top_radius, height))):
                for segment in range(row_size):
                    angle = 2.0 * math.pi * segment / segments
                    sign = -1.0 if is_inner else 1.0
                    normal = Vec3(
                        sign * math.cos(angle),
                        sign * math.sin(angle),
                        sign * -radial_slope,
                    )
                    normal.normalize()
                    add_vertex(radius, angle, z, normal, segment / segments, row)

            for segment in range(segments):
                bottom = surface_start + segment
                next_bottom = bottom + 1
                top = surface_start + row_size + segment
                next_top = top + 1
                if is_inner:
                    triangles.addVertices(bottom, next_top, next_bottom)
                    triangles.addVertices(bottom, top, next_top)
                else:
                    triangles.addVertices(bottom, next_bottom, next_top)
                    triangles.addVertices(bottom, next_top, top)

        for is_top in (False, True):
            cap_start = data.getNumRows()
            z = height if is_top else 0.0
            normal = Vec3(0, 0, 1 if is_top else -1)
            cap_outer_radius = top_outer_radius if is_top else outer_radius
            cap_inner_radius = top_inner_radius if is_top else inner_radius
            for segment in range(row_size):
                angle = 2.0 * math.pi * segment / segments
                add_vertex(cap_outer_radius, angle, z, normal, segment / segments, 0.0)
                add_vertex(cap_inner_radius, angle, z, normal, segment / segments, 1.0)

            for segment in range(segments):
                outer = cap_start + 2 * segment
                inner = outer + 1
                next_outer = outer + 2
                next_inner = outer + 3
                if is_top:
                    triangles.addVertices(outer, next_outer, next_inner)
                    triangles.addVertices(outer, next_inner, inner)
                else:
                    triangles.addVertices(outer, next_inner, next_outer)
                    triangles.addVertices(outer, inner, next_inner)

        triangles.closePrimitive()
        geometry = Geom(data)
        geometry.addPrimitive(triangles)
        node = GeomNode(name)
        node.addGeom(geometry)
        return node

    @staticmethod
    def _make_brushed_metal_texture() -> Texture:
        image = PNMImage(256, 128, 3)
        rng = random.Random(314_159)
        strands = [rng.uniform(-0.035, 0.035) for _ in range(image.getXSize())]
        for x in range(image.getXSize()):
            for y in range(image.getYSize()):
                grain = rng.uniform(-0.012, 0.012)
                band = 0.012 * math.sin(2.0 * math.pi * y / 19.0)
                value = min(0.92, max(0.58, 0.78 + strands[x] + grain + band))
                image.setXel(x, y, value * 0.99, value, min(1.0, value * 1.015))

        texture = Texture("satin-brushed-stainless")
        texture.load(image)
        texture.setWrapU(Texture.WMRepeat)
        texture.setWrapV(Texture.WMClamp)
        texture.setMinfilter(Texture.FTLinear)
        texture.setMagfilter(Texture.FTLinear)
        return texture

    @staticmethod
    def _make_pot_floor_heat_map_geometry(
        name: str,
        radius: float,
        segments: int = 128,
    ) -> GeomNode:
        data = GeomVertexData(name, GeomVertexFormat.getV3n3t2(), Geom.UHStatic)
        vertex_writer = GeomVertexWriter(data, "vertex")
        normal_writer = GeomVertexWriter(data, "normal")
        texcoord_writer = GeomVertexWriter(data, "texcoord")
        vertex_writer.addData3(0, 0, 0.008)
        normal_writer.addData3(0, 0, 1)
        texcoord_writer.addData2(0.5, 0.5)

        for segment in range(segments):
            angle = 2.0 * math.pi * segment / segments
            x = math.cos(angle)
            y = math.sin(angle)
            vertex_writer.addData3(radius * x, radius * y, 0.008)
            normal_writer.addData3(0, 0, 1)
            texcoord_writer.addData2(0.5 + 0.5 * x, 0.5 - 0.5 * y)

        triangles = GeomTriangles(Geom.UHStatic)
        for segment in range(segments):
            triangles.addVertices(0, segment + 1, (segment + 1) % segments + 1)
        triangles.closePrimitive()

        geometry = Geom(data)
        geometry.addPrimitive(triangles)
        node = GeomNode(name)
        node.addGeom(geometry)
        return node

    def _refresh_heat_map_texture(self) -> None:
        if self.heat_map_texture is None:
            return

        resolution = self.HEAT_MAP_RESOLUTION
        image = PNMImage(resolution, resolution, 4)
        temperature_range = (
            self.HEATER_TEMPERATURE_MAX_C - self.HEATER_OFF_TEMPERATURE_C
        )
        for pixel_y in range(resolution):
            world_y = (
                pixel_y / (resolution - 1) * 2.0 - 1.0
            ) * self.POT_INNER_RADIUS
            for pixel_x in range(resolution):
                world_x = (
                    pixel_x / (resolution - 1) * 2.0 - 1.0
                ) * self.POT_INNER_RADIUS
                strength = self._local_heater_strength(world_x, world_y)
                temperature_c = self.HEATER_OFF_TEMPERATURE_C + strength * (
                    self.heat_temperature_c - self.HEATER_OFF_TEMPERATURE_C
                )
                intensity = min(
                    1.0,
                    max(
                        0.0,
                        (temperature_c - self.HEATER_OFF_TEMPERATURE_C)
                        / temperature_range,
                    ),
                )
                cool_weight = 1.0 - intensity
                red = 0.10 * cool_weight + 1.0 * intensity
                green = 0.24 * cool_weight + 0.28 * intensity
                blue = 0.42 * cool_weight + 0.035 * intensity
                alpha = 0.08 + 0.38 * intensity
                image.setXelA(pixel_x, pixel_y, red, green, blue, alpha)

        self.heat_map_texture.load(image)

    def _create_machine(self) -> None:
        # The pot floor is a solid collision disk; its thin side shell closes the rim.
        pan_body = BulletRigidBodyNode("heated-pan")
        pan_body.addShape(BulletCylinderShape(self.PAN_RADIUS, 0.22, ZUp))
        pan_body.setFriction(0.95)
        pan_body.setRestitution(0.04)
        pan_np = self.render.attachNewNode(pan_body)
        pan_np.setPos(0, 0, -0.11)
        self.world.attachRigidBody(pan_body)

        pan_visual = self._make_cylinder(
            "dark-metal-pan",
            self.PAN_RADIUS,
            0.22,
            (0.31, 0.35, 0.39, 1),
        )
        pan_visual.setPos(0, 0, -0.11)
        pan_visual.hide(self._shadow_camera_mask)
        pan_visual.setColor(0.30, 0.34, 0.38, 1)
        pan_visual.setMaterial(self.pan_material, 1)

        self.heat_map_texture = Texture("live-pot-heater-map")
        self.heat_map_texture.setWrapU(Texture.WMClamp)
        self.heat_map_texture.setWrapV(Texture.WMClamp)
        self.heat_map_texture.setMinfilter(Texture.FTLinear)
        self.heat_map_texture.setMagfilter(Texture.FTLinear)
        self.heat_map_visual = self.render.attachNewNode(
            self._make_pot_floor_heat_map_geometry(
                "live-pot-heater-map-surface",
                self.POT_INNER_RADIUS - 0.015,
            )
        )
        self.heat_map_visual.setTexture(self.heat_map_texture, 1)
        self.heat_map_visual.setTransparency(TransparencyAttrib.MAlpha)
        self.heat_map_visual.setLightOff(1)
        self.heat_map_visual.setDepthWrite(False)

        pot_wall = self._make_pot_wall_geometry(
            "stainless-pot-wall",
            self.POT_INNER_RADIUS,
            self.POT_OUTER_RADIUS,
            self.POT_WALL_HEIGHT,
        )
        pot_visual = self.render.attachNewNode(pot_wall)
        pot_visual.setTexture(self._make_brushed_metal_texture(), 1)
        pot_visual.setMaterial(self.pot_material, 1)
        pot_visual.setColor(0.78, 0.81, 0.84, 1)
        pot_visual.setTwoSided(True)

        wall_mesh = BulletTriangleMesh()
        wall_mesh.addGeom(pot_wall.getGeom(0), False, TransformState.makeIdentity())
        wall_body = BulletRigidBodyNode("pot-side-walls")
        wall_body.addShape(BulletTriangleMeshShape(wall_mesh, False))
        wall_body.setFriction(0.88)
        wall_body.setRestitution(0.025)
        self.render.attachNewNode(wall_body)
        self.world.attachRigidBody(wall_body)

        pot_rim = self._make_torus(
            "rolled-stainless-pot-rim",
            self.POT_OUTER_RADIUS + 0.045,
            0.047,
            (0.57, 0.62, 0.67, 1),
            major_segments=128,
            tube_segments=12,
        )
        pot_rim.setPos(0, 0, self.POT_WALL_HEIGHT)
        pot_rim.setMaterial(self.pot_material, 1)

        pot_foot = self._make_torus(
            "reinforced-pot-foot",
            self.POT_OUTER_RADIUS - 0.035,
            0.07,
            (0.24, 0.29, 0.34, 1),
            major_segments=128,
            tube_segments=12,
        )
        pot_foot.setPos(0, 0, 0.045)
        pot_foot.setMaterial(self.pan_material, 1)

        self._make_cylinder(
            "machine-base",
            self.MACHINE_BASE_RADIUS,
            0.55,
            (0.055, 0.075, 0.105, 1),
        ).setPos(0, 0, -0.55)

        for index in range(self.HEATER_COUNT):
            x = (index - (self.HEATER_COUNT - 1) / 2.0) * 0.8
            y = -math.sqrt(self.MACHINE_BASE_RADIUS**2 - x**2) - 0.045
            indicator = self.sphere_template.copyTo(self.render)
            indicator.setName(f"heater-power-indicator-{index + 1}")
            indicator.setScale(0.065)
            indicator.setPos(x, y, -0.55)
            indicator.setLightOff(1)
            self.heater_indicators.append(indicator)

        for index, (x, y) in enumerate(self.HEATER_POSITIONS):
            ring = self._make_torus(
                f"heating-zone-{index + 1}",
                0.47,
                0.055,
                (0.65, 0.16, 0.035, 1),
                major_segments=64,
                tube_segments=12,
            )
            ring.setPos(x, y, -0.235)
            ring.setLightOff(1)
            self.heater_rings.append(ring)
        self._refresh_heater_visuals()

    def _create_floor(self) -> None:
        floor_body = BulletRigidBodyNode("floor")
        floor_body.addShape(BulletPlaneShape(Vec3(0, 0, 1), 0))
        floor_np = self.render.attachNewNode(floor_body)
        floor_np.setZ(-0.85)
        self.world.attachRigidBody(floor_body)

        maker = CardMaker("floor-visual")
        maker.setFrame(-30, 30, -30, 30)
        floor_visual = self.render.attachNewNode(maker.generate())
        floor_visual.setP(-90)
        floor_visual.setZ(-0.86)
        floor_visual.setColor(0.045, 0.06, 0.085, 1)

    def _setup_camera(self) -> None:
        self.camera.setPos(7.4, -9.6, 8.0)
        self.camera.lookAt(0, 0, 0.42)
        self._camera_heading = self.camera.getH(self.render)
        self._camera_pitch = self.camera.getP(self.render)
        self.camLens.setFov(48)
        self.camLens.setNearFar(0.1, 150)

    def _setup_hud(self) -> None:
        self.title_text = OnscreenText(
            text="POPCORN ORCHESTRA  /  INTERACTIVE MACHINE",
            parent=self.a2dTopLeft,
            pos=(0.055, -0.065),
            scale=0.047,
            fg=(0.96, 0.97, 1, 1),
            align=TextNode.ALeft,
            mayChange=False,
        )
        self.stats_text = OnscreenText(
            text="Generating kernels...",
            parent=self.a2dTopLeft,
            pos=(0.055, -0.125),
            scale=0.031,
            fg=(0.77, 0.84, 0.93, 1),
            align=TextNode.ALeft,
            mayChange=True,
        )
        self.status_text = OnscreenText(
            text="",
            parent=self.a2dTopRight,
            pos=(-0.055, -0.07),
            scale=0.030,
            fg=(1.0, 0.69, 0.35, 1),
            align=TextNode.ARight,
            mayChange=True,
        )
        self.controls_text = OnscreenText(
            text=(
                "T/Y/U/I/O: HEATERS 1-5 UP   G/H/J/K/L: HEATERS 1-5 DOWN (10%)\n"
                "-/= SETPOINT +/-10 C   [/] SPEED   Q/E SELECTED PAD   1-5 SELECT\n"
                "WASD MOVE   SHIFT/CTRL UP/DOWN   ARROWS LOOK   RIGHT HOLD SHOOT KERNELS\n"
                "LEFT HOLD PLACE   SPACE PAUSE   R RESET"
            ),
            parent=self.a2dBottomLeft,
            pos=(0.055, 0.17),
            scale=0.019,
            fg=(0.73, 0.79, 0.87, 1),
            align=TextNode.ALeft,
            mayChange=False,
        )

    def _bind_controls(self) -> None:
        self.accept("space", self._toggle_pause)
        self.accept("r", self._reset_batch)
        self.accept("-", self._adjust_heat, [-self.HEATER_TEMPERATURE_STEP_C])
        self.accept("=", self._adjust_heat, [self.HEATER_TEMPERATURE_STEP_C])
        self.accept("[", self._adjust_speed, [-1.0])
        self.accept("]", self._adjust_speed, [1.0])
        self.accept("q", self._adjust_selected_heater, [-self.HEATER_STRENGTH_STEP])
        self.accept("e", self._adjust_selected_heater, [self.HEATER_STRENGTH_STEP])
        for index, key in enumerate(("t", "y", "u", "i", "o")):
            self.accept(
                key,
                self._adjust_heater,
                [index, self.HEATER_STRENGTH_STEP],
            )
        for index, key in enumerate(("g", "h", "j", "k", "l")):
            self.accept(
                key,
                self._adjust_heater,
                [index, -self.HEATER_STRENGTH_STEP],
            )
        self.accept("escape", self.userExit)
        self.accept("mouse3", self._start_mouse_shooting)
        self.accept("mouse3-up", self._stop_mouse_shooting)
        self.accept("mouse1", self._start_mouse_placing)
        self.accept("mouse1-up", self._stop_mouse_placing)
        for index in range(self.HEATER_COUNT):
            self.accept(str(index + 1), self._select_heater, [index])
        for key in (
            "w",
            "a",
            "s",
            "d",
            "shift",
            "control",
            "arrow_up",
            "arrow_down",
            "arrow_left",
            "arrow_right",
        ):
            self.accept(key, self._set_camera_key, [key, True])
            self.accept(f"{key}-up", self._set_camera_key, [key, False])

    def _start_mouse_placing(self) -> None:
        self._mouse_placing = True
        self._mouse_place_timer = self.MOUSE_PLACE_INTERVAL_S

    def _stop_mouse_placing(self) -> None:
        self._mouse_placing = False
        self._mouse_place_timer = 0.0

    def _start_mouse_shooting(self) -> None:
        self._mouse_shooting = True
        self._mouse_shot_timer = self.MOUSE_SHOT_INTERVAL_S

    def _stop_mouse_shooting(self) -> None:
        self._mouse_shooting = False
        self._mouse_shot_timer = 0.0

    def _cursor_world_ray(self) -> tuple[Point3, Vec3] | None:
        if not self.mouseWatcherNode.hasMouse():
            return None

        mouse = self.mouseWatcherNode.getMouse()
        near_point = Point3()
        far_point = Point3()
        if not self.camLens.extrude(mouse, near_point, far_point):
            return None

        camera_to_render = self.camera.getMat(self.render)
        near_world = camera_to_render.xformPoint(near_point)
        far_world = camera_to_render.xformPoint(far_point)
        direction = far_world - near_world
        if direction.lengthSquared() == 0.0:
            return None
        direction.normalize()
        return near_world, direction

    def _cursor_pot_position(self) -> Vec3 | None:
        cursor_ray = self._cursor_world_ray()
        if cursor_ray is None:
            return None
        ray_origin, ray_direction = cursor_ray
        if abs(ray_direction.z) < 1e-8:
            return None

        distance = (self.POT_FLOOR_Z - ray_origin.z) / ray_direction.z
        if distance < 0.0:
            return None
        position = ray_origin + ray_direction * distance
        usable_radius = self.POT_INNER_RADIUS - self.KERNEL_COLLISION_RADIUS
        if position.x * position.x + position.y * position.y > usable_radius**2:
            return None
        return Vec3(
            position.x,
            position.y,
            self.POT_FLOOR_Z + self.KERNEL_COLLISION_RADIUS + 0.025,
        )

    def _shoot_kernel_from_camera(self) -> None:
        if len(self.actors) >= self.MAX_KERNEL_COUNT:
            return
        cursor_ray = self._cursor_world_ray()
        if cursor_ray is None:
            return
        _, direction = cursor_ray
        position = self.camera.getPos(self.render) + direction * 0.65
        self._spawn_interaction_kernel(
            position,
            direction * self.MOUSE_KERNEL_SHOT_SPEED,
        )

    def _update_mouse_spawning(self, dt_s: float) -> None:
        if self._mouse_shooting:
            self._mouse_shot_timer += dt_s
            if self._mouse_shot_timer >= self.MOUSE_SHOT_INTERVAL_S:
                self._mouse_shot_timer = 0.0
                self._shoot_kernel_from_camera()
        else:
            self._mouse_shot_timer = 0.0

        if self._mouse_placing and not self._mouse_shooting:
            self._mouse_place_timer += dt_s
            if self._mouse_place_timer >= self.MOUSE_PLACE_INTERVAL_S:
                self._mouse_place_timer = 0.0
                position = self._cursor_pot_position()
                if position is not None:
                    self._spawn_interaction_kernel(position)
        else:
            self._mouse_place_timer = 0.0

    def _set_camera_key(self, key: str, is_down: bool) -> None:
        if key.startswith("arrow") and is_down and self._camera_tracks_pot:
            self._camera_tracks_pot = False
            self._camera_heading = self.camera.getH(self.render)
            self._camera_pitch = self.camera.getP(self.render)

        if is_down:
            self._camera_keys.add(key)
        else:
            self._camera_keys.discard(key)

    def _update_camera(self, task):
        dt_s = min(self.clock.getDt(), 0.05)
        if dt_s <= 0.0:
            return task.cont

        self._update_mouse_spawning(dt_s)

        if "arrow_left" in self._camera_keys:
            self._camera_heading += self.CAMERA_ROTATION_SPEED * dt_s
        if "arrow_right" in self._camera_keys:
            self._camera_heading -= self.CAMERA_ROTATION_SPEED * dt_s
        if "arrow_up" in self._camera_keys:
            self._camera_pitch = min(
                self.CAMERA_PITCH_LIMIT,
                self._camera_pitch + self.CAMERA_ROTATION_SPEED * dt_s,
            )
        if "arrow_down" in self._camera_keys:
            self._camera_pitch = max(
                -self.CAMERA_PITCH_LIMIT,
                self._camera_pitch - self.CAMERA_ROTATION_SPEED * dt_s,
            )

        position = self.camera.getPos(self.render)
        if self._camera_keys & {"w", "a", "s", "d"}:
            heading_radians = math.radians(
                self.camera.getH(self.render)
                if self._camera_tracks_pot
                else self._camera_heading
            )
            forward_x = -math.sin(heading_radians)
            forward_y = math.cos(heading_radians)
            right_x = forward_y
            right_y = -forward_x

            move_x = (
                forward_x * ("w" in self._camera_keys)
                - forward_x * ("s" in self._camera_keys)
                + right_x * ("d" in self._camera_keys)
                - right_x * ("a" in self._camera_keys)
            )
            move_y = (
                forward_y * ("w" in self._camera_keys)
                - forward_y * ("s" in self._camera_keys)
                + right_y * ("d" in self._camera_keys)
                - right_y * ("a" in self._camera_keys)
            )
        else:
            move_x = 0.0
            move_y = 0.0

        move_z = int("shift" in self._camera_keys) - int("control" in self._camera_keys)
        move_length = math.sqrt(move_x**2 + move_y**2 + move_z**2)
        if move_length > 0.0:
            position.x += move_x / move_length * self.CAMERA_PAN_SPEED * dt_s
            position.y += move_y / move_length * self.CAMERA_PAN_SPEED * dt_s
            position.z += move_z / move_length * self.CAMERA_VERTICAL_SPEED * dt_s

        position.x = min(self.CAMERA_XY_LIMIT, max(-self.CAMERA_XY_LIMIT, position.x))
        position.y = min(self.CAMERA_XY_LIMIT, max(-self.CAMERA_XY_LIMIT, position.y))
        position.z = min(self.CAMERA_MAX_HEIGHT, max(self.CAMERA_MIN_HEIGHT, position.z))

        pan_distance = math.hypot(position.x, position.y)
        if pan_distance < self.CAMERA_MIN_PAN_DISTANCE:
            if pan_distance == 0.0:
                position.x = self.CAMERA_MIN_PAN_DISTANCE
            else:
                scale = self.CAMERA_MIN_PAN_DISTANCE / pan_distance
                position.x *= scale
                position.y *= scale

        self.camera.setPos(self.render, position)
        if self._camera_tracks_pot:
            self.camera.lookAt(0, 0, 0.42)
            self._camera_heading = self.camera.getH(self.render)
            self._camera_pitch = self.camera.getP(self.render)
        else:
            self.camera.setHpr(
                self.render,
                self._camera_heading,
                self._camera_pitch,
                0,
            )
        return task.cont

    def _sample_positions(self, count: int, seed: int) -> list[tuple[float, float]]:
        rng = random.Random(seed + 10_000)
        positions: list[tuple[float, float]] = []
        minimum_spacing = 0.255
        for _ in range(count):
            for _attempt in range(2_000):
                radius = 2.62 * math.sqrt(rng.random())
                angle = rng.uniform(0.0, 2.0 * math.pi)
                candidate = (radius * math.cos(angle), radius * math.sin(angle))
                if all(
                    (candidate[0] - x) ** 2 + (candidate[1] - y) ** 2
                    >= minimum_spacing**2
                    for x, y in positions
                ):
                    positions.append(candidate)
                    break
            else:
                raise RuntimeError("could not place the requested kernels without overlap")
        return positions

    def _spawn_batch(self, seed: int) -> None:
        samples = generate_kernels(count=self.KERNEL_COUNT, seed=seed)
        positions = self._sample_positions(len(samples), seed)
        visual_rng = random.Random(seed + 20_000)
        self.kernel_visuals.clear()
        self.popcorn_visuals.clear()

        for index, (sample, (x, y)) in enumerate(zip(samples, positions)):
            appearance = self.visual_preset.kernel_visual(
                index,
                seed_offset=seed,
            )
            self.kernel_visuals[index] = appearance
            body = BulletRigidBodyNode(f"kernel-{index:03d}")
            body.addShape(BulletSphereShape(self.KERNEL_COLLISION_RADIUS))
            body.setMass(0.018)
            body.setFriction(0.92)
            body.setRestitution(0.035)
            body.setLinearDamping(0.58)
            body.setAngularDamping(0.88)

            body_np = self.render.attachNewNode(body)
            body_np.setPos(x, y, self.KERNEL_COLLISION_RADIUS + 0.025)
            body_np.setHpr(
                visual_rng.uniform(0, 360),
                visual_rng.uniform(-25, 25),
                visual_rng.uniform(-25, 25),
            )
            self.world.attachRigidBody(body)

            visual_np = self.render.attachNewNode(
                self._make_uv_sphere_geometry(
                    f"kernel-visual-{index:03d}",
                    self.visual_preset.kernel_latitude_segments,
                    self.visual_preset.kernel_longitude_segments,
                    shape_seed=appearance.shape_seed,
                    shape_variation=appearance.shape_variation,
                )
            )
            visual_np.reparentTo(body_np)
            visual_np.setScale(*appearance.scale)
            visual_np.setColor(*appearance.color)
            visual_np.setTextureOff(1)
            self._apply_surface_material(visual_np)

            self.actors.append(
                KernelActor(sample=sample, body_np=body_np, visual_np=visual_np)
            )

        self.seed = seed
        self.simulation_time_s = 0.0
        self.pop_events.clear()
        self.paused = False
        self._update_hud(force=True)

    def _spawn_interaction_kernel(
        self,
        position: Vec3,
        velocity: Vec3 | None = None,
    ) -> bool:
        if len(self.actors) >= self.MAX_KERNEL_COUNT:
            return False

        index = len(self.actors)
        spawn_seed = self.seed * 1_000_003 + self._interaction_spawn_counter
        self._interaction_spawn_counter += 1
        sample = generate_kernels(count=1, seed=spawn_seed)[0]
        appearance = self.visual_preset.kernel_visual(index, seed_offset=spawn_seed)
        self.kernel_visuals[index] = appearance
        body = BulletRigidBodyNode(f"interaction-kernel-{index:03d}")
        body.addShape(BulletSphereShape(self.KERNEL_COLLISION_RADIUS))
        body.setMass(0.018)
        body.setFriction(0.92)
        body.setRestitution(0.035)
        body.setLinearDamping(0.58)
        body.setAngularDamping(0.88)

        body_np = self.render.attachNewNode(body)
        body_np.setPos(position)
        body_np.setHpr(
            (spawn_seed * 17) % 360,
            ((spawn_seed * 31) % 50) - 25,
            ((spawn_seed * 47) % 50) - 25,
        )
        self.world.attachRigidBody(body)
        if velocity is not None:
            body.setLinearVelocity(velocity)

        visual_np = self.render.attachNewNode(
            self._make_uv_sphere_geometry(
                f"kernel-visual-{index:03d}",
                self.visual_preset.kernel_latitude_segments,
                self.visual_preset.kernel_longitude_segments,
                shape_seed=appearance.shape_seed,
                shape_variation=appearance.shape_variation,
            )
        )
        visual_np.reparentTo(body_np)
        visual_np.setScale(*appearance.scale)
        visual_np.setColor(*appearance.color)
        visual_np.setTextureOff(1)
        self._apply_surface_material(visual_np)
        self.actors.append(
            KernelActor(sample=sample, body_np=body_np, visual_np=visual_np)
        )
        self._update_hud(force=True)
        return True

    def _reset_batch(self) -> None:
        for actor in self.actors:
            self.world.removeRigidBody(actor.body_np.node())
            actor.body_np.removeNode()
        self.actors.clear()
        self._interaction_spawn_counter = 0
        self._stop_mouse_placing()
        self._stop_mouse_shooting()
        self.seed += 1
        self._spawn_batch(self.seed)

    def _create_popcorn_visual(
        self,
        parent,
        index: int,
        appearance: PopcornVisual,
    ):
        root = parent.attachNewNode(f"popcorn-visual-{index:03d}")
        mesh = self._make_popcorn_geometry(
            f"popcorn-flake-{index:03d}",
            appearance.seed,
            appearance.lobe_count,
        )
        visual = root.attachNewNode(mesh)
        visual.setTextureOff(1)
        self._apply_surface_material(visual)
        root.setScale(1.0)
        return root

    def _make_popcorn_geometry(
        self,
        name: str,
        seed: int,
        lobe_count: int,
    ) -> GeomNode:
        """Create a single continuous, softly folded mesh for a popped kernel."""

        latitude_segments = 28
        longitude_segments = 40
        row_size = longitude_segments + 1
        rng = random.Random(seed)
        golden_angle = math.pi * (3.0 - math.sqrt(5.0))
        angle_jitter = min(
            0.7,
            self.visual_preset.popcorn_position_jitter * 16.8,
        )
        lobe_size_variation = self.visual_preset.popcorn_lobe_scale_variation
        lobes: list[tuple[Vec3, float, float]] = []
        for lobe_index in range(lobe_count):
            vertical = 1.0 - 2.0 * (lobe_index + 0.5) / lobe_count
            ring_radius = math.sqrt(max(0.0, 1.0 - vertical**2))
            angle = lobe_index * golden_angle + rng.uniform(
                -angle_jitter,
                angle_jitter,
            )
            direction = Vec3(
                ring_radius * math.cos(angle),
                ring_radius * math.sin(angle),
                vertical,
            )
            direction.normalize()
            strength = rng.uniform(
                1.0 - lobe_size_variation,
                1.0 + lobe_size_variation,
            )
            width = 0.13 * rng.uniform(
                1.0 - lobe_size_variation,
                1.0 + lobe_size_variation,
            )
            lobes.append((direction, strength, width))

        color_rng = random.Random(seed ^ 0x5EED5EED)
        tint = color_rng.uniform(
            1.0 - self.visual_preset.popcorn_color_variation,
            1.0 + self.visual_preset.popcorn_color_variation,
        )
        phase = color_rng.uniform(0.0, 2.0 * math.pi)
        vertex_format = GeomVertexFormat.getV3n3c4()
        data = GeomVertexData(name, vertex_format, Geom.UHStatic)
        vertex_writer = GeomVertexWriter(data, "vertex")
        normal_writer = GeomVertexWriter(data, "normal")
        color_writer = GeomVertexWriter(data, "color")
        positions: list[Vec3] = []
        normals = [Vec3(0, 0, 0) for _ in range((latitude_segments + 1) * row_size)]

        for latitude in range(latitude_segments + 1):
            phi = math.pi * latitude / latitude_segments
            ring_radius = math.sin(phi)
            normal_z = math.cos(phi)
            for longitude in range(longitude_segments + 1):
                theta = 2.0 * math.pi * longitude / longitude_segments
                direction = Vec3(
                    ring_radius * math.cos(theta),
                    ring_radius * math.sin(theta),
                    normal_z,
                )
                bump_power_sum = 0.0
                for lobe_direction, strength, width in lobes:
                    alignment = max(-1.0, min(1.0, direction.dot(lobe_direction)))
                    bump = strength * math.exp((alignment - 1.0) / width)
                    bump_power_sum += bump**6
                lobe_field = bump_power_sum ** (1.0 / 6.0)
                fold = 0.012 * math.sin(
                    7.0 * theta + phase + 1.7 * math.sin(5.0 * phi - phase)
                ) * min(1.0, lobe_field + 0.25)
                radius = 0.145 + 0.105 * lobe_field + fold
                point = direction * radius
                positions.append(point)
                vertex_writer.addData3(point.x, point.y, point.z)

                warmth = max(0.0, min(1.0, 0.82 + 0.18 * lobe_field))
                grain = color_rng.uniform(-0.018, 0.018)
                color_writer.addData4(
                    min(1.0, (0.99 + grain) * tint * warmth),
                    min(1.0, (0.85 + grain) * tint * warmth),
                    min(1.0, (0.61 + grain) * tint * warmth),
                    1.0,
                )

        triangles = GeomTriangles(Geom.UHStatic)
        for latitude in range(latitude_segments):
            for longitude in range(longitude_segments):
                a = latitude * row_size + longitude
                b = a + row_size
                c = a + 1
                d = b + 1
                triangles.addVertices(a, b, c)
                triangles.addVertices(c, b, d)

                first = positions[a]
                second = positions[b]
                third = positions[c]
                face_normal = (second - first).cross(third - first)
                normals[a] += face_normal
                normals[b] += face_normal
                normals[c] += face_normal

                first = positions[c]
                second = positions[b]
                third = positions[d]
                face_normal = (second - first).cross(third - first)
                normals[c] += face_normal
                normals[b] += face_normal
                normals[d] += face_normal
        triangles.closePrimitive()

        for latitude in range(latitude_segments + 1):
            first = latitude * row_size
            last = first + longitude_segments
            seam_normal = normals[first] + normals[last]
            normals[first] = Vec3(seam_normal)
            normals[last] = Vec3(seam_normal)
        for pole in (0, latitude_segments):
            start = pole * row_size
            pole_normal = Vec3(0, 0, 0)
            for longitude in range(longitude_segments):
                pole_normal += normals[start + longitude]
            for longitude in range(row_size):
                normals[start + longitude] = Vec3(pole_normal)

        for normal in normals:
            if normal.lengthSquared() == 0:
                normal = Vec3(0, 0, 1)
            else:
                normal.normalize()
            normal_writer.addData3(normal.x, normal.y, normal.z)

        geometry = Geom(data)
        geometry.addPrimitive(triangles)
        node = GeomNode(name)
        node.addGeom(geometry)
        return node

    def _pop_kernel(self, actor: KernelActor, index: int) -> None:
        old_body = actor.body_np.node()
        position = actor.body_np.getPos(self.render)
        orientation = actor.body_np.getQuat(self.render)
        linear_velocity = old_body.getLinearVelocity()
        angular_velocity = old_body.getAngularVelocity()
        mass = old_body.getMass()

        self.world.removeRigidBody(old_body)
        actor.body_np.removeNode()

        popped_body = BulletRigidBodyNode("popped-kernel")
        popped_body.addShape(BulletSphereShape(self.POPPED_COLLISION_RADIUS))
        popped_body.setMass(mass)
        popped_body.setFriction(0.88)
        popped_body.setRestitution(0.08)
        popped_body.setLinearDamping(0.48)
        popped_body.setAngularDamping(0.75)

        popped_np = self.render.attachNewNode(popped_body)
        popped_np.setPos(position)
        popped_np.setQuat(orientation)
        self.world.attachRigidBody(popped_body)
        popped_body.setLinearVelocity(linear_velocity)
        popped_body.setAngularVelocity(angular_velocity)

        actor.body_np = popped_np
        appearance = self.visual_preset.popcorn_visual(index, seed_offset=self.seed)
        self.popcorn_visuals[index] = appearance
        actor.visual_np = self._create_popcorn_visual(
            popped_np,
            index,
            appearance,
        )
        actor.popped = True
        actor.pop_visual_age_s = 0.0
        self.pop_events.append(self.simulation_time_s)

    def _toggle_pause(self) -> None:
        self.paused = not self.paused
        self._update_hud(force=True)

    def _adjust_heat(self, amount: float) -> None:
        self.heat_temperature_c = min(
            self.HEATER_TEMPERATURE_MAX_C,
            max(
                self.HEATER_TEMPERATURE_MIN_C,
                self.heat_temperature_c + amount,
            ),
        )
        self._refresh_heat_map_texture()
        self._update_hud(force=True)

    def _adjust_speed(self, amount: float) -> None:
        self.time_scale = min(10.0, max(1.0, self.time_scale + amount))
        self._update_hud(force=True)

    def _update_kernel_colors(self) -> None:
        for index, actor in enumerate(self.actors):
            if actor.popped:
                continue
            temperature_c = actor.sample.state.temperature_k - 273.15
            progress = min(1.0, max(0.0, (temperature_c - 25.0) / 160.0))
            base_color = self.kernel_visuals[index].color
            color = (
                min(1.0, base_color[0] + 0.20 * progress),
                max(0.0, base_color[1] - 0.24 * progress),
                max(0.0, base_color[2] - 0.12 * progress),
                base_color[3],
            )
            actor.visual_np.setColor(*color)

    def _update_hud(self, force: bool = False) -> None:
        if not force and self._hud_timer < 0.15:
            return
        self._hud_timer = 0.0

        if not self.actors:
            return
        popped = sum(actor.popped for actor in self.actors)
        average_temperature = sum(
            actor.sample.state.temperature_k - 273.15 for actor in self.actors
        ) / len(self.actors)

        while self.pop_events and self.pop_events[0] < self.simulation_time_s - 10.0:
            self.pop_events.popleft()
        window_s = min(10.0, max(1.0, self.simulation_time_s))
        pop_rate_per_minute = len(self.pop_events) / window_s * 60.0
        pad_levels = " ".join(
            f"{'*' if index == self.selected_heater_index else ''}"
            f"{index + 1}:{strength * 100:.0f}%"
            for index, strength in enumerate(self._heater_strengths)
        )

        self.stats_text.setText(
            f"KERNELS  {len(self.actors)}     POPPED  {popped}     INTACT  {len(self.actors) - popped}\n"
            f"SIM TIME  {self.simulation_time_s:5.1f} s     AVG KERNEL TEMP  {average_temperature:5.1f} C"
            f"     POP RATE  {pop_rate_per_minute:4.1f}/min"
        )
        state = "PAUSED" if self.paused else "RUNNING"
        self.status_text.setText(
            f"HEAT SETPOINT  {self.heat_temperature_c:.0f} C\n"
            f"HEATERS  {pad_levels}\n"
            f"SIM SPEED  {self.time_scale:.0f}x     {state}\n"
            f"BATCH SEED  {self.seed}"
        )

    def _update_simulation(self, task):
        dt_real = min(self.clock.getDt(), 0.05)

        if not self.paused:
            dt_sim = dt_real * self.time_scale
            self.simulation_time_s += dt_sim

            for index, actor in enumerate(self.actors):
                if not actor.popped:
                    position = actor.body_np.getPos(self.render)
                    ruptured = advance_kernel(
                        state=actor.sample.state,
                        parameters=actor.sample.parameters,
                        environment_temperature_c=self.get_local_heat_temperature_c(
                            position.x,
                            position.y,
                        ),
                        dt_s=dt_sim,
                    )
                    if ruptured:
                        self._pop_kernel(actor, index)
                elif not actor.sample.state.expansion_complete:
                    advance_expansion(
                        actor.sample.state,
                        self.expansion_parameters,
                        dt_s=dt_sim,
                    )

                if actor.popped and actor.pop_visual_age_s < self.VISUAL_EXPANSION_SECONDS:
                    actor.pop_visual_age_s += dt_real
                    visual_progress = min(
                        1.0,
                        actor.pop_visual_age_s / self.VISUAL_EXPANSION_SECONDS,
                    )
                    actor.visual_np.setScale(visual_progress)

            self.world.doPhysics(dt_real, 8, 1.0 / 120.0)

            self._color_timer += dt_real
            if self._color_timer >= 0.10:
                self._color_timer = 0.0
                self._update_kernel_colors()

        self._hud_timer += dt_real
        self._update_hud()
        return task.cont


def main() -> None:
    PopcornMachine().run()


if __name__ == "__main__":
    main()
