"""J.A.R.V.I.S. 2.6.0 — Cinematic Armor Engine Verification Suite.

Verifies the 2.6 milestone priorities:
1. Modern GLSL 330 Core shader architecture (Cook-Torrance PBR, studio IBL reflections,
   PCF shadow mapping, ACES tone mapping, nanotech wave morph) with zero legacy glBegin/glEnd.
2. Real glTF 2.0 PBR metallic-roughness materials and embedded PNG textures decoded on all 51 .glb assets.
3. High-detail, anatomically consistent sculpted armor models (>7,000 total triangles, smooth normals, UVs).
4. Smooth staggered ease-out-back kinematic armor assembly (`step_smooth_assembly`).
5. Honest Windows GPU validation harness (`check_windows_gpu_glsl_pbr`) that never fakes GPU pass on Linux.
"""

from __future__ import annotations

import unittest
from pathlib import Path

from jarvis.core.armor_assembly import (
    ArmorAssemblyEngine,
    AssemblyState,
    PbrMaterialData,
    WorkshopMode,
)
from scripts.validate_windows_release import check_windows_gpu_glsl_pbr, detect_windows_platform


class TestCinematicArmorEngine26(unittest.TestCase):
    def test_01_high_detail_anatomical_glb_pbr_materials_and_textures(self) -> None:
        engine = ArmorAssemblyEngine()
        comps = engine.list_components()
        self.assertEqual(len(comps), 51)
        total_tris = 0
        for comp in comps:
            self.assertIsNotNone(comp.mesh, f"Missing mesh for {comp.component_id}")
            mesh = comp.mesh
            self.assertEqual(mesh.source, "GLTF_ASSET")
            self.assertIsNotNone(mesh.normals)
            self.assertIsNotNone(mesh.uvs)
            self.assertEqual(len(mesh.normals), len(mesh.vertices))
            self.assertEqual(len(mesh.uvs), len(mesh.vertices))
            self.assertIsInstance(mesh.material, PbrMaterialData)
            mat = mesh.material
            self.assertIsNotNone(mat.base_color_texture_rgba, f"Missing baseColorTexture on {comp.component_id}")
            self.assertIsNotNone(mat.metallic_roughness_texture_rgba, f"Missing MR texture on {comp.component_id}")
            self.assertEqual(mat.base_color_texture_rgba.shape[2], 4)
            self.assertEqual(mat.metallic_roughness_texture_rgba.shape[2], 4)
            total_tris += len(mesh.faces)
        # Anatomically sculpted meshes should have substantially higher detail than basic boxes
        self.assertGreater(total_tris, 7000)

    def test_02_modern_glsl_330_shaders_without_legacy_immediate_mode(self) -> None:
        gpu_src = (Path(__file__).resolve().parent.parent / "jarvis" / "ui" / "gpu_viewport.py").read_text(encoding="utf-8")
        # Zero legacy immediate-mode OpenGL calls in the modern shader renderer
        self.assertNotIn("glBegin(", gpu_src)
        self.assertNotIn("glEnd(", gpu_src)
        self.assertNotIn("glLightfv(", gpu_src)
        self.assertNotIn("glMaterialfv(", gpu_src)

        # Verify GLSL 330 Core Cook-Torrance PBR, IBL reflection, PCF shadow, ACES, and nanotech morph
        for token in (
            "#version 330 core",
            "DistributionGGX",
            "GeometrySmith",
            "FresnelSchlickRoughness",
            "sampleStarkStudioEnv",
            "computeShadow",
            "u_shadow_map",
            "u_base_color_tex",
            "u_mr_tex",
            "u_solid_morph",
            "u_nanotech_wave_y",
            "glGenVertexArrays",
            "glDrawElements",
        ):
            self.assertIn(token, gpu_src, f"Missing modern shader pipeline token: {token}")

    def test_03_smooth_staggered_kinematic_armor_assembly(self) -> None:
        engine = ArmorAssemblyEngine()
        engine.reset_assembly()
        self.assertEqual(engine.attached_count(), 0)
        engine.set_mode(WorkshopMode.AUTOMATIC_ASSEMBLY)

        # Step smoothly frame-by-frame; torso core attaches first, then cascades through all 51 parts
        steps = 0
        while engine.mode == WorkshopMode.AUTOMATIC_ASSEMBLY and steps < 400:
            engine.step_smooth_assembly(dt=0.08)
            steps += 1
        self.assertEqual(engine.mode, WorkshopMode.COMPLETED_ARMOR)
        self.assertEqual(engine.attached_count(), 51)
        self.assertGreater(steps, 10)  # Smooth multi-frame animation, not instant teleport

    def test_04_windows_gpu_validation_honest_on_non_windows(self) -> None:
        plat = detect_windows_platform()
        if not plat.is_windows:
            status, detail = check_windows_gpu_glsl_pbr(plat)
            self.assertEqual(status, "NOT TESTED")
            self.assertIn("Windows", detail)


if __name__ == "__main__":
    unittest.main()
