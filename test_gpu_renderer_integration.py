"""Modern OpenGL 3.3 Core GLSL PBR Renderer Integration Tests for J.A.R.V.I.S. 2.6.0.

Verifies the real `CinematicPbrShaderPipeline`, `GpuOpenGLArmorCanvas`, `Armor3DViewportWidget`,
and `GlbPreview3DWidget` implementations using a deterministic recording OpenGL 3.3 Core mock
driver (`_MockGL33`) + headless Qt shim:
1. Mounted GPU canvas inside `Armor3DViewportWidget`, GLSL 330 Core shader compilation/linking,
   all 51 `.glb` anatomical PBR armor meshes uploaded to VAO/VBO/EBO + PNG textures, FBO shadow-map
   pass, and honest active-backend reporting (`GPU_GLSL_PBR_ACTIVE` ONLY after shaders compile/link
   AND `paintGL()` completes a real frame).
2. Smooth Nanotech & Hologram-to-Solid morph (`u_solid_morph`, `u_nanotech_wave_y`) and camera
   orbit/pan/zoom directly driving OpenGL 3.3 shader uniforms.
3. Real 3D `.glb` store previews (`GlbPreview3DWidget`) and spawned store `.glb` items rendered
   through the GLSL PBR shader pipeline.
4. Automatic CPU `QPainter` fallback when GLSL shader compilation fails or `paintGL()` raises.
5. Full preservation of Mouse dragging, Hand tracking picking (`_projected_centers`), and Hybrid
   interaction when the GPU shader canvas is mounted and active.
"""

from __future__ import annotations

import importlib
import sys
import unittest
from unittest.mock import patch

from jarvis.core.armor_assembly import ArmorAssemblyEngine, AssemblyState
from jarvis.core.armory_store import StarkArmoryStore
from jarvis.core.interaction_controller import HologramInteractionController, InputSource
from tests.test_final_interaction_engine import _build_qt_shim


class _MockGL33:
    """Deterministic OpenGL 3.3 Core mock driver that records shaders, VAOs, textures, FBOs, uniforms, and draw calls."""

    GL_DEPTH_TEST = 0x0B71
    GL_LEQUAL = 0x0203
    GL_BLEND = 0x0BE2
    GL_SRC_ALPHA = 0x0302
    GL_ONE_MINUS_SRC_ALPHA = 0x0303
    GL_COLOR_BUFFER_BIT = 0x4000
    GL_DEPTH_BUFFER_BIT = 0x0100
    GL_TRIANGLES = 0x0004
    GL_TRUE = 1
    GL_FALSE = 0
    GL_FLOAT = 0x1406
    GL_UNSIGNED_INT = 0x1405
    GL_UNSIGNED_BYTE = 0x1401
    GL_ARRAY_BUFFER = 0x8892
    GL_ELEMENT_ARRAY_BUFFER = 0x8893
    GL_STATIC_DRAW = 0x88E4
    GL_VERTEX_SHADER = 0x8B31
    GL_FRAGMENT_SHADER = 0x8B30
    GL_COMPILE_STATUS = 0x8B81
    GL_LINK_STATUS = 0x8B82
    GL_TEXTURE_2D = 0x0DE1
    GL_TEXTURE0 = 0x84C0
    GL_TEXTURE1 = 0x84C1
    GL_TEXTURE2 = 0x84C2
    GL_RGBA = 0x1908
    GL_DEPTH_COMPONENT = 0x1902
    GL_TEXTURE_MIN_FILTER = 0x2801
    GL_TEXTURE_MAG_FILTER = 0x2800
    GL_LINEAR = 0x2601
    GL_NEAREST = 0x2600
    GL_FRAMEBUFFER = 0x8D40
    GL_DEPTH_ATTACHMENT = 0x8D00
    GL_RENDERER = 0x1F01
    GL_VERSION = 0x1F02

    def __init__(self, fail_on: str = "") -> None:
        self.fail_on = fail_on
        self._next_id = 1
        self.enabled: set[int] = set()
        self.shader_sources: list[str] = []
        self.programs_linked: int = 0
        self.vaos_generated: int = 0
        self.buffers_uploaded: int = 0
        self.textures_uploaded: int = 0
        self.fbos_generated: int = 0
        self.viewport: tuple[int, int, int, int] | None = None
        self.depth_mask_calls: list[int] = []
        self.uniform_1f: dict[str, list[float]] = {}
        self.uniform_3f: dict[str, list[tuple[float, float, float]]] = {}
        self.uniform_4f: dict[str, list[tuple[float, float, float, float]]] = {}
        self.uniform_1i: dict[str, list[int]] = {}
        self.uniform_mat4: dict[str, int] = {}
        self.draw_elements_calls: int = 0
        self.draw_elements_indices: int = 0
        self._loc_to_name: dict[int, str] = {}
        self._name_to_loc: dict[str, int] = {}

    def _alloc(self) -> int:
        val = self._next_id
        self._next_id += 1
        return val

    def reset_frame_metrics(self) -> None:
        self.depth_mask_calls.clear()
        self.uniform_1f.clear()
        self.uniform_3f.clear()
        self.uniform_4f.clear()
        self.uniform_1i.clear()
        self.uniform_mat4.clear()
        self.draw_elements_calls = 0
        self.draw_elements_indices = 0

    def glEnable(self, cap: int) -> None:
        if self.fail_on == "init":
            raise RuntimeError("No OpenGL 3.3 Core context available")
        self.enabled.add(cap)

    def glDepthFunc(self, _func: int) -> None:
        pass

    def glDepthMask(self, flag: int) -> None:
        self.depth_mask_calls.append(flag)

    def glBlendFunc(self, _s: int, _d: int) -> None:
        pass

    def glClearColor(self, _r: float, _g: float, _b: float, _a: float) -> None:
        pass

    def glGetString(self, name: int) -> bytes:
        if name == self.GL_RENDERER:
            return b"Mock Stark NVIDIA RTX 4090 OpenGL 4.6"
        if name == self.GL_VERSION:
            return b"4.6.0 Core Profile (Mock)"
        return b""

    def glCreateShader(self, _stype: int) -> int:
        return self._alloc()

    def glShaderSource(self, _shader: int, src: str) -> None:
        self.shader_sources.append(src)

    def glCompileShader(self, _shader: int) -> None:
        pass

    def glGetShaderiv(self, _shader: int, pname: int) -> int:
        if pname == self.GL_COMPILE_STATUS and self.fail_on == "shader":
            return 0
        return 1

    def glGetShaderInfoLog(self, _shader: int) -> bytes:
        return b"Simulated GLSL compile failure"

    def glCreateProgram(self) -> int:
        return self._alloc()

    def glAttachShader(self, _prog: int, _shader: int) -> None:
        pass

    def glLinkProgram(self, _prog: int) -> None:
        self.programs_linked += 1

    def glGetProgramiv(self, _prog: int, _pname: int) -> int:
        return 1

    def glDeleteShader(self, _shader: int) -> None:
        pass

    def glUseProgram(self, _prog: int) -> None:
        pass

    def glGetUniformLocation(self, _prog: int, name: str) -> int:
        if name not in self._name_to_loc:
            loc = self._alloc()
            self._name_to_loc[name] = loc
            self._loc_to_name[loc] = name
        return self._name_to_loc[name]

    def glUniform1f(self, loc: int, val: float) -> None:
        name = self._loc_to_name.get(loc, str(loc))
        self.uniform_1f.setdefault(name, []).append(float(val))

    def glUniform1i(self, loc: int, val: int) -> None:
        name = self._loc_to_name.get(loc, str(loc))
        self.uniform_1i.setdefault(name, []).append(int(val))

    def glUniform3f(self, loc: int, x: float, y: float, z: float) -> None:
        name = self._loc_to_name.get(loc, str(loc))
        self.uniform_3f.setdefault(name, []).append((float(x), float(y), float(z)))

    def glUniform4f(self, loc: int, x: float, y: float, z: float, w: float) -> None:
        name = self._loc_to_name.get(loc, str(loc))
        self.uniform_4f.setdefault(name, []).append((float(x), float(y), float(z), float(w)))

    def glUniformMatrix4fv(self, loc: int, _count: int, _transpose: int, _mat) -> None:
        name = self._loc_to_name.get(loc, str(loc))
        self.uniform_mat4[name] = self.uniform_mat4.get(name, 0) + 1

    def glGenVertexArrays(self, _n: int) -> int:
        self.vaos_generated += 1
        return self._alloc()

    def glBindVertexArray(self, _vao: int) -> None:
        pass

    def glGenBuffers(self, _n: int) -> int:
        return self._alloc()

    def glBindBuffer(self, _target: int, _buf: int) -> None:
        pass

    def glBufferData(self, _target: int, _size: int, _data, _usage: int) -> None:
        self.buffers_uploaded += 1

    def glEnableVertexAttribArray(self, _idx: int) -> None:
        pass

    def glVertexAttribPointer(self, *_args) -> None:
        pass

    def glGenFramebuffers(self, _n: int) -> int:
        self.fbos_generated += 1
        return self._alloc()

    def glBindFramebuffer(self, _target: int, _fbo: int) -> None:
        pass

    def glFramebufferTexture2D(self, *_args) -> None:
        pass

    def glGenTextures(self, _n: int) -> int:
        return self._alloc()

    def glActiveTexture(self, _unit: int) -> None:
        pass

    def glBindTexture(self, _target: int, _tex: int) -> None:
        pass

    def glTexImage2D(self, *_args) -> None:
        self.textures_uploaded += 1

    def glTexParameteri(self, *_args) -> None:
        pass

    def glViewport(self, x: int, y: int, w: int, h: int) -> None:
        self.viewport = (x, y, w, h)

    def glClear(self, _mask: int) -> None:
        if self.fail_on == "paint":
            raise RuntimeError("GPU driver context lost during paintGL")

    def glDrawElements(self, _mode: int, count: int, _type: int, _offset) -> None:
        self.draw_elements_calls += 1
        self.draw_elements_indices += int(count)


def _load_ui_modules_with_shim():
    shim = _build_qt_shim()
    qt_core = shim["PySide6.QtCore"]
    if not hasattr(qt_core.Qt, "WA_TransparentForMouseEvents"):
        qt_core.Qt.WA_TransparentForMouseEvents = 51
    qwidget = shim["PySide6.QtWidgets"].QWidget
    if not hasattr(qwidget, "lower"):
        qwidget.lower = lambda self: None  # type: ignore[attr-defined]
    if not hasattr(qwidget, "setVisible"):
        qwidget.setVisible = lambda self, v: setattr(self, "_visible", bool(v))  # type: ignore[attr-defined]
    if not hasattr(qwidget, "setGeometry"):
        def _set_geo(self, x, y, w, h):
            self._x, self._y, self._w, self._h = x, y, w, h
        qwidget.setGeometry = _set_geo  # type: ignore[attr-defined]
    if not hasattr(qwidget, "resizeEvent"):
        qwidget.resizeEvent = lambda self, _e: None  # type: ignore[attr-defined]
    if not hasattr(qwidget, "show"):
        qwidget.show = lambda self: setattr(self, "_visible", True)  # type: ignore[attr-defined]

    def _set_attr(self, attr, on=True):
        if not hasattr(self, "_attrs"):
            self._attrs = {}
        self._attrs[attr] = bool(on)
    qwidget.setAttribute = _set_attr  # type: ignore[attr-defined]

    polygon_counter = {"count": 0}

    class _QColor:
        def __init__(self, *args) -> None:
            self._r, self._g, self._b, self._a = 128, 128, 128, 255
            if len(args) == 1 and isinstance(args[0], _QColor):
                self._r, self._g, self._b, self._a = args[0]._r, args[0]._g, args[0]._b, args[0]._a
            elif len(args) == 1 and isinstance(args[0], str):
                s = args[0].lstrip("#")
                if len(s) >= 6:
                    self._r, self._g, self._b = int(s[0:2], 16), int(s[2:4], 16), int(s[4:6], 16)
            elif len(args) >= 3:
                self._r, self._g, self._b = int(args[0]), int(args[1]), int(args[2])
                if len(args) >= 4:
                    self._a = int(args[3])

        def setAlpha(self, a: int) -> None:
            self._a = int(a)

        def red(self) -> int:
            return self._r

        def green(self) -> int:
            return self._g

        def blue(self) -> int:
            return self._b

        def alpha(self) -> int:
            return self._a

    class _QPen:
        def __init__(self, *args, **kwargs) -> None:
            pass

        def setStyle(self, *args) -> None:
            pass

    class _QBrush:
        def __init__(self, *args, **kwargs) -> None:
            pass

    class _QFont:
        Bold = 75
        Normal = 50

        def __init__(self, *args, **kwargs) -> None:
            pass

    class _QPolygonF:
        def __init__(self, pts=None) -> None:
            self.pts = list(pts) if pts else []

    class _QGradient:
        def __init__(self, *args, **kwargs) -> None:
            pass

        def setColorAt(self, *args) -> None:
            pass

    class _QPainter:
        Antialiasing = 1

        def __init__(self, _widget=None) -> None:
            pass

        def setRenderHint(self, *args) -> None:
            pass

        def fillRect(self, *args) -> None:
            pass

        def setPen(self, *args) -> None:
            pass

        def setBrush(self, *args) -> None:
            pass

        def setFont(self, *args) -> None:
            pass

        def drawPolygon(self, *args, **kwargs) -> None:
            polygon_counter["count"] += 1

        def drawLine(self, *args) -> None:
            pass

        def drawEllipse(self, *args) -> None:
            pass

        def drawRect(self, *args) -> None:
            pass

        def drawRoundedRect(self, *args) -> None:
            pass

        def drawText(self, *args) -> None:
            pass

        def save(self) -> None:
            pass

        def restore(self) -> None:
            pass

        def end(self) -> None:
            pass

    qt_gui = shim["PySide6.QtGui"]
    qt_gui.QColor = _QColor
    qt_gui.QPen = _QPen
    qt_gui.QBrush = _QBrush
    qt_gui.QFont = _QFont
    qt_gui.QPolygonF = _QPolygonF
    qt_gui.QLinearGradient = _QGradient
    qt_gui.QRadialGradient = _QGradient
    qt_gui.QPainter = _QPainter
    return shim, polygon_counter


class TestGpuRendererIntegration(unittest.TestCase):
    """End-to-end integration tests for the mounted OpenGL 3.3 Core GLSL PBR renderer and CPU fallback."""

    def test_01_mounted_glsl_pbr_canvas_all_51_glb_and_accurate_backend_reporting(self) -> None:
        shim, poly_counter = _load_ui_modules_with_shim()
        with patch.dict(sys.modules, shim):
            for mod_name in ("jarvis.ui.gpu_viewport", "jarvis.ui.hologram_experience"):
                sys.modules.pop(mod_name, None)
            holo_mod = importlib.import_module("jarvis.ui.hologram_experience")

            engine = ArmorAssemblyEngine()
            interaction = HologramInteractionController()
            store = StarkArmoryStore()
            mock_gl = _MockGL33()

            viewport = holo_mod.Armor3DViewportWidget(
                engine=engine,
                interaction=interaction,
                armory_store=store,
                gl_module=mock_gl,
            )

            # 1. Mounted canvas exists, but BEFORE initializeGL + paintGL it MUST NOT claim GPU active
            self.assertIsNotNone(viewport._gpu_canvas)
            self.assertFalse(viewport.is_gpu_rendering_active)
            self.assertEqual(viewport.renderer_backend, "CPU_QPAINTER_FALLBACK")

            # 2. Initialize OpenGL 3.3 Core GLSL shaders + Shadow FBO -> READY (still not ACTIVE until a frame renders)
            viewport._gpu_canvas.initializeGL()
            self.assertEqual(viewport._gpu_canvas.active_backend, "GPU_GLSL_PBR_READY")
            self.assertFalse(viewport.is_gpu_rendering_active)
            self.assertEqual(viewport.renderer_backend, "CPU_QPAINTER_FALLBACK")
            self.assertEqual(mock_gl.programs_linked, 2)  # PBR program + Shadow program
            self.assertEqual(mock_gl.fbos_generated, 1)   # Directional shadow map FBO
            self.assertIn(_MockGL33.GL_DEPTH_TEST, mock_gl.enabled)
            self.assertIn("Mock Stark NVIDIA RTX", viewport._gpu_canvas.renderer_device_name)

            # 3. Resize + Paint first real shader frame -> NOW flips to GPU_GLSL_PBR_ACTIVE
            viewport._gpu_canvas.resizeGL(1200, 700)
            viewport._gpu_canvas.paintGL()
            self.assertTrue(viewport.is_gpu_rendering_active)
            self.assertEqual(viewport.renderer_backend, "GPU_GLSL_PBR_ACTIVE")
            self.assertEqual(viewport._gpu_canvas.frames_rendered, 1)

            # 4. All 51 high-detail .glb armor meshes uploaded to VAO/VBO/EBO + 102 embedded PBR PNG textures
            self.assertEqual(viewport.last_gpu_components_drawn, 51)
            self.assertGreater(viewport.last_gpu_triangles_drawn, 7000)
            self.assertEqual(viewport._gpu_canvas.pipeline.vaos_created, 51)
            self.assertEqual(viewport._gpu_canvas.pipeline.textures_uploaded, 102)  # 51 baseColor + 51 metallicRoughness
            self.assertEqual(viewport._gpu_canvas.pipeline.shadow_passes, 1)
            self.assertEqual(mock_gl.uniform_1i.get("u_has_shadow_map"), [1])
            self.assertEqual(mock_gl.uniform_1i.get("u_has_base_tex", []).count(1), 51)
            self.assertEqual(mock_gl.uniform_1i.get("u_has_mr_tex", []).count(1), 51)

            # 5. paintEvent skips CPU 3D mesh rasterization when GPU is active, while keeping _projected_centers
            poly_counter["count"] = 0
            viewport.paintEvent(None)
            self.assertEqual(poly_counter["count"], 0)
            self.assertEqual(len(viewport._projected_centers), 51)

    def test_02_nanotech_morph_and_camera_controls_in_glsl_pbr(self) -> None:
        shim, _ = _load_ui_modules_with_shim()
        with patch.dict(sys.modules, shim):
            for mod_name in ("jarvis.ui.gpu_viewport", "jarvis.ui.hologram_experience"):
                sys.modules.pop(mod_name, None)
            holo_mod = importlib.import_module("jarvis.ui.hologram_experience")

            engine = ArmorAssemblyEngine()
            for c in engine.list_components():
                c.state = AssemblyState.ATTACHED
            interaction = HologramInteractionController()
            mock_gl = _MockGL33()

            viewport = holo_mod.Armor3DViewportWidget(engine=engine, interaction=interaction, gl_module=mock_gl)
            viewport._gpu_canvas.initializeGL()
            viewport._gpu_canvas.resizeGL(1000, 640)

            # Frame A: REAL_SUIT (u_solid_morph == 1.0) -> opaque depth writes only
            viewport.set_render_mode("REAL_SUIT")
            viewport.solid_morph = 1.0
            mock_gl.reset_frame_metrics()
            viewport._gpu_canvas.paintGL()
            self.assertAlmostEqual(mock_gl.uniform_1f["u_solid_morph"][0], 1.0, places=3)
            self.assertIn(_MockGL33.GL_TRUE, mock_gl.depth_mask_calls)
            self.assertNotIn(_MockGL33.GL_FALSE, mock_gl.depth_mask_calls)

            # Frame B: Smooth nanotech morph toward HOLOGRAM -> mid-morph then 0.0
            viewport.set_render_mode("HOLOGRAM")
            for _ in range(5):
                viewport.advance_animation()
            mock_gl.reset_frame_metrics()
            viewport._gpu_canvas.paintGL()
            mid_morph = mock_gl.uniform_1f["u_solid_morph"][0]
            self.assertGreater(mid_morph, 0.0)
            self.assertLess(mid_morph, 1.0)
            self.assertIn("u_nanotech_wave_y", mock_gl.uniform_1f)
            self.assertIn(_MockGL33.GL_FALSE, mock_gl.depth_mask_calls)

            # Camera controls update u_cam_pos & u_view
            engine.camera_yaw = 45.0
            engine.camera_pitch = 15.0
            engine.camera_zoom = 1.4
            viewport.apply_pan_delta(50.0, -30.0)
            mock_gl.reset_frame_metrics()
            viewport._gpu_canvas.paintGL()
            cam_pos = mock_gl.uniform_3f["u_cam_pos"][0]
            self.assertNotAlmostEqual(cam_pos[0], 0.0, places=2)
            self.assertGreaterEqual(mock_gl.uniform_mat4.get("u_view", 0), 1)

    def test_03_store_glb_previews_and_spawned_items_in_glsl_pbr(self) -> None:
        shim, _ = _load_ui_modules_with_shim()
        with patch.dict(sys.modules, shim):
            for mod_name in ("jarvis.ui.gpu_viewport", "jarvis.ui.hologram_experience"):
                sys.modules.pop(mod_name, None)
            gpu_mod = importlib.import_module("jarvis.ui.gpu_viewport")
            holo_mod = importlib.import_module("jarvis.ui.hologram_experience")

            store = StarkArmoryStore()
            first_item = store.list_items()[0]
            mesh = store.load_item_glb_mesh(first_item.item_id)
            self.assertIsNotNone(mesh)

            # 1. GlbPreview3DWidget mounted GLSL PBR canvas renders real store .glb mesh
            preview_gl = _MockGL33()
            preview = gpu_mod.GlbPreview3DWidget(gl_module=preview_gl)
            preview.set_preview(mesh, first_item.name, first_item.glb_model_ref, first_item.accent_color)
            self.assertEqual(preview.active_backend, "CPU_QPAINTER_FALLBACK")
            preview._gpu_preview.initializeGL()
            preview._gpu_preview.resizeGL(240, 110)
            preview._gpu_preview.paintGL()
            self.assertEqual(preview.active_backend, "GPU_GLSL_PBR_ACTIVE")
            self.assertGreater(preview_gl.draw_elements_indices, 0)

            # 2. Spawned 3D store .glb item renders inside main Armor3DViewportWidget GPU scene
            engine = ArmorAssemblyEngine()
            interaction = HologramInteractionController()
            scene_gl = _MockGL33()
            viewport = holo_mod.Armor3DViewportWidget(
                engine=engine,
                interaction=interaction,
                armory_store=store,
                gl_module=scene_gl,
            )
            viewport._gpu_canvas.initializeGL()
            viewport._gpu_canvas.resizeGL(1100, 680)
            viewport._gpu_canvas.paintGL()
            base_tris = viewport.last_gpu_triangles_drawn

            store.spawn_for_grab(first_item.item_id)
            viewport._gpu_canvas.paintGL()
            self.assertGreater(viewport.last_gpu_triangles_drawn, base_tris)

    def test_04_automatic_cpu_fallback_on_shader_compile_and_runtime_failure(self) -> None:
        shim, poly_counter = _load_ui_modules_with_shim()
        with patch.dict(sys.modules, shim):
            for mod_name in ("jarvis.ui.gpu_viewport", "jarvis.ui.hologram_experience"):
                sys.modules.pop(mod_name, None)
            holo_mod = importlib.import_module("jarvis.ui.hologram_experience")

            engine = ArmorAssemblyEngine()
            interaction = HologramInteractionController()

            # Case A: GLSL shader compile failure -> automatic CPU fallback, GPU canvas hidden
            shader_fail_gl = _MockGL33(fail_on="shader")
            vp_a = holo_mod.Armor3DViewportWidget(engine=engine, interaction=interaction, gl_module=shader_fail_gl)
            vp_a._gpu_canvas.initializeGL()
            self.assertFalse(vp_a.is_gpu_rendering_active)
            self.assertEqual(vp_a.renderer_backend, "CPU_QPAINTER_FALLBACK")
            self.assertIn("GLSL shader compilation failed", vp_a._gpu_canvas.fallback_reason)
            self.assertFalse(vp_a._gpu_canvas._visible)
            poly_counter["count"] = 0
            vp_a.paintEvent(None)
            self.assertGreater(poly_counter["count"], 100)

            # Case B: GPU runs 1 frame cleanly, then runtime paintGL error triggers automatic fallback
            runtime_gl = _MockGL33()
            vp_b = holo_mod.Armor3DViewportWidget(engine=engine, interaction=interaction, gl_module=runtime_gl)
            vp_b._gpu_canvas.initializeGL()
            vp_b._gpu_canvas.resizeGL(960, 600)
            vp_b._gpu_canvas.paintGL()
            self.assertEqual(vp_b.renderer_backend, "GPU_GLSL_PBR_ACTIVE")

            runtime_gl.fail_on = "paint"
            vp_b._gpu_canvas.paintGL()
            self.assertFalse(vp_b.is_gpu_rendering_active)
            self.assertEqual(vp_b.renderer_backend, "CPU_QPAINTER_FALLBACK")
            self.assertIn("paintGL failed", vp_b._gpu_canvas.fallback_reason)
            self.assertFalse(vp_b._gpu_canvas._visible)

    def test_05_hybrid_hand_and_mouse_interaction_preserved_with_glsl_canvas(self) -> None:
        shim, _ = _load_ui_modules_with_shim()
        with patch.dict(sys.modules, shim):
            for mod_name in ("jarvis.ui.gpu_viewport", "jarvis.ui.hologram_experience"):
                sys.modules.pop(mod_name, None)
            holo_mod = importlib.import_module("jarvis.ui.hologram_experience")
            qt_core = shim["PySide6.QtCore"]

            engine = ArmorAssemblyEngine()
            interaction = HologramInteractionController()
            mock_gl = _MockGL33()
            viewport = holo_mod.Armor3DViewportWidget(engine=engine, interaction=interaction, gl_module=mock_gl)
            viewport._gpu_canvas.initializeGL()
            viewport._gpu_canvas.resizeGL(1180, 620)
            viewport._gpu_canvas.paintGL()
            viewport.paintEvent(None)

            self.assertTrue(viewport._gpu_canvas._attrs.get(qt_core.Qt.WA_TransparentForMouseEvents, False))
            self.assertTrue(interaction.acquire_interaction(InputSource.MOUSE, "panel", "panel_armory"))
            self.assertTrue(interaction.acquire_interaction(InputSource.HAND, "component", "head_helmet"))
            self.assertEqual(interaction.get_object_owner("panel", "panel_armory"), InputSource.MOUSE)
            self.assertEqual(interaction.get_object_owner("component", "head_helmet"), InputSource.HAND)
            self.assertIn("head_helmet", viewport._projected_centers)


if __name__ == "__main__":
    unittest.main()
