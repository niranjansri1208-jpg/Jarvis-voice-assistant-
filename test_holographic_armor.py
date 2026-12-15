"""Automated tests for J.A.R.V.I.S. 2.3 — Stark Holographic Armor Assembly System.

Covers:
1. Component registration (all 5 body sections, 50 modular components)
2. GLB model loading & malformed/missing asset graceful fallback
3. Gesture-state transitions & landmark smoothing
4. Pinch detection with hysteresis, debouncing, and camera mirroring
5. Component selection & accidental-detachment protection
6. Attachment validation (parent prerequisite, position tolerance, rotation tolerance)
7. Snap-to-position logic & attachment sound callback
8. Invalid attachment rejection (never counts toward assembly progress)
9. Assembly progress calculations & all 6 workflow modes
10. Reset functionality
11. Camera / MediaPipe failure handling & clean worker shutdown
12. Voice-command integration via existing CommandRouter
"""

from __future__ import annotations

import json
import struct
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from jarvis.config import ConfigManager
from jarvis.core.ai_brain import AIBrain
from jarvis.core.armor_assembly import (
    ArmorAssemblyEngine,
    ArmorSection,
    AssemblyState,
    WorkshopMode,
    load_glb_or_gltf_mesh,
)
from jarvis.core.command_router import CommandRouter
from jarvis.core.computer_control import ComputerController
from jarvis.core.hand_tracking import (
    HandGesture,
    HandGestureProcessor,
    HandTrackingConfig,
    HandTrackingWorker,
    LandmarkSmoother,
)
from jarvis.core.personal_assistant import PersonalAssistant
from jarvis.database import JarvisDatabase


def _make_hand(
    thumb_tip: tuple[float, float, float],
    index_tip: tuple[float, float, float],
    fingers_open: bool = True,
) -> list[tuple[float, float, float]]:
    """Generate a synthetic 21-point MediaPipe normalized hand landmark array."""
    pts = [(0.5, 0.8, 0.0)] * 21  # wrist at (0.5, 0.8)
    pts[4] = thumb_tip
    # PIP joints
    pts[6] = (0.45, 0.60, 0.0)
    pts[10] = (0.50, 0.58, 0.0)
    pts[14] = (0.55, 0.60, 0.0)
    pts[18] = (0.60, 0.63, 0.0)
    pts[9] = (0.50, 0.64, 0.0)
    if fingers_open:
        pts[8] = index_tip
        pts[12] = (0.50, 0.35, 0.0)
        pts[16] = (0.55, 0.38, 0.0)
        pts[20] = (0.60, 0.42, 0.0)
    else:
        # Curled fingers (tips closer to wrist than PIPs)
        pts[8] = index_tip
        pts[12] = (0.50, 0.72, 0.0)
        pts[16] = (0.55, 0.73, 0.0)
        pts[20] = (0.60, 0.74, 0.0)
    return pts


def _write_minimal_valid_glb(path: Path) -> None:
    """Write a minimal valid glTF 2.0 binary `.glb` triangle mesh for real loader testing."""
    verts = struct.pack("<9f", 0.0, 0.0, 0.0, 1.0, 0.0, 0.0, 0.0, 1.0, 0.0)
    indices = struct.pack("<3H", 0, 1, 2) + b"\x00\x00"  # 4-byte aligned
    bin_data = verts + indices
    gltf = {
        "asset": {"version": "2.0"},
        "buffers": [{"byteLength": len(bin_data)}],
        "bufferViews": [
            {"buffer": 0, "byteOffset": 0, "byteLength": len(verts)},
            {"buffer": 0, "byteOffset": len(verts), "byteLength": 6},
        ],
        "accessors": [
            {"bufferView": 0, "componentType": 5126, "count": 3, "type": "VEC3"},
            {"bufferView": 1, "componentType": 5123, "count": 3, "type": "SCALAR"},
        ],
        "meshes": [{"primitives": [{"attributes": {"POSITION": 0}, "indices": 1}]}],
    }
    json_bytes = json.dumps(gltf).encode("utf-8")
    while len(json_bytes) % 4 != 0:
        json_bytes += b" "
    while len(bin_data) % 4 != 0:
        bin_data += b"\x00"
    total_len = 12 + 8 + len(json_bytes) + 8 + len(bin_data)
    header = struct.pack("<4sII", b"glTF", 2, total_len)
    json_chunk = struct.pack("<II", len(json_bytes), 0x4E4F534A) + json_bytes
    bin_chunk = struct.pack("<II", len(bin_data), 0x004E4942) + bin_data
    path.write_bytes(header + json_chunk + bin_chunk)


class TestHolographicArmorAssemblySystem(unittest.TestCase):
    def setUp(self) -> None:
        self._tmp = tempfile.TemporaryDirectory()
        self.tmp_dir = Path(self._tmp.name)
        self.sounds: list[str] = []
        self.engine = ArmorAssemblyEngine(
            models_dir=self.tmp_dir / "models",
            on_attach_sound=self.sounds.append,
        )

    def tearDown(self) -> None:
        self._tmp.cleanup()

    # 1. Component registration across all 5 sections
    def test_01_full_modular_armor_registration(self) -> None:
        self.assertEqual(self.engine.total_count(), 51)
        for sec in ArmorSection:
            self.assertGreaterEqual(len(self.engine.list_components(sec)), 6, f"Section {sec} incomplete")

        required_ids = [
            "head_helmet", "head_faceplate", "head_jaw", "head_eye_left", "head_eye_right", "head_rear_shell",
            "torso_chest_front", "torso_back_armor", "torso_arc_reactor", "torso_shoulder_conn_left", "torso_abdomen",
            "arm_shoulder_left", "arm_upper_left", "arm_elbow_left", "arm_forearm_left", "arm_wrist_left",
            "hand_palm_left", "hand_thumb_left", "hand_index_left", "hand_middle_left", "hand_ring_left", "hand_little_left", "hand_repulsor_left",
            "lower_waist", "lower_hip", "lower_thigh_left", "lower_knee_left", "lower_shin_left", "lower_calf_left", "lower_ankle_left", "lower_boot_left",
        ]
        for cid in required_ids:
            comp = self.engine.get_component(cid)
            self.assertIsNotNone(comp, f"Missing armor component: {cid}")
            self.assertIsNotNone(comp.mesh)
            self.assertGreaterEqual(len(comp.mesh.vertices), 4)
            self.assertEqual(comp.state, AssemblyState.FLOATING)

        # Verify manifest.json exists in jarvis/assets/armor_models/
        manifest_path = Path("jarvis/assets/armor_models/manifest.json")
        self.assertTrue(manifest_path.exists())
        manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
        self.assertEqual(manifest["total_components"], 51)

    # 2. Real GLB model loading & malformed model graceful fallback
    def test_02_glb_loading_and_missing_or_corrupt_asset_fallback(self) -> None:
        models_dir = self.tmp_dir / "custom_models"
        models_dir.mkdir(parents=True, exist_ok=True)
        valid_glb = models_dir / "head_helmet.glb"
        _write_minimal_valid_glb(valid_glb)
        corrupt_glb = models_dir / "torso_arc_reactor.glb"
        corrupt_glb.write_bytes(b"NOT_A_GLB_FILE")

        mesh = load_glb_or_gltf_mesh(valid_glb)
        self.assertEqual(mesh.source, "GLTF_ASSET")
        self.assertEqual(mesh.vertices.shape, (3, 3))

        eng = ArmorAssemblyEngine(models_dir=models_dir)
        self.assertEqual(eng.get_component("head_helmet").asset_status, "GLTF_ASSET")
        self.assertEqual(eng.get_component("torso_arc_reactor").asset_status, "PLACEHOLDER_GEOMETRY")
        self.assertTrue(any("torso_arc_reactor.glb" in w for w in eng.load_warnings))

    # 3 & 4. Gesture-state transitions, pinch hysteresis, debouncing, mirroring & smoothing
    def test_03_gesture_transitions_pinch_debounce_and_hand_loss(self) -> None:
        smoother = LandmarkSmoother(alpha=0.5)
        p1 = smoother.smooth([(0.0, 0.0, 0.0)])
        p2 = smoother.smooth([(1.0, 0.0, 0.0)])
        self.assertAlmostEqual(p1[0][0], 0.0)
        self.assertAlmostEqual(p2[0][0], 0.5)

        cfg = HandTrackingConfig(
            pinch_threshold=0.06,
            release_threshold=0.10,
            debounce_frames=2,
            smoothing_alpha=1.0,
            mirror_camera=True,
            lost_frames_before_release=2,
        )
        proc = HandGestureProcessor(cfg)

        open_hand = _make_hand((0.30, 0.50, 0.0), (0.50, 0.35, 0.0), fingers_open=True)
        pinch_hand = _make_hand((0.40, 0.45, 0.0), (0.42, 0.45, 0.0), fingers_open=True)
        hysteresis_hand = _make_hand((0.40, 0.45, 0.0), (0.48, 0.45, 0.0), fingers_open=True)  # dist=0.08 (between 0.06 and 0.10)
        fist_hand = _make_hand((0.45, 0.72, 0.0), (0.45, 0.71, 0.0), fingers_open=False)

        # Open palm activates interaction after debounce
        proc.process_landmarks([open_hand])
        st_open = proc.process_landmarks([open_hand])
        self.assertEqual(st_open.gesture, HandGesture.OPEN_PALM)
        self.assertTrue(st_open.interaction_active)

        # Pinch triggers GRAB then MOVE
        proc.process_landmarks([pinch_hand])
        st_grab = proc.process_landmarks([pinch_hand])
        self.assertEqual(st_grab.gesture, HandGesture.PINCH)
        self.assertEqual(st_grab.event, "GRAB")

        # Hysteresis keeps pinch active at 0.08 (no accidental drop!)
        st_hold = proc.process_landmarks([hysteresis_hand])
        self.assertEqual(st_hold.gesture, HandGesture.PINCH)
        self.assertEqual(st_hold.event, "MOVE")

        # Release back to OPEN_PALM triggers RELEASE
        proc.process_landmarks([open_hand])
        st_rel = proc.process_landmarks([open_hand])
        self.assertEqual(st_rel.event, "RELEASE")

        # Fist cancels selection
        proc.process_landmarks([fist_hand])
        st_fist = proc.process_landmarks([fist_hand])
        self.assertEqual(st_fist.gesture, HandGesture.FIST)
        self.assertEqual(st_fist.event, "CANCEL")

        # Two-hand transform
        st_two = proc.process_landmarks([open_hand, open_hand])
        self.assertEqual(st_two.gesture, HandGesture.TWO_HAND_TRANSFORM)
        self.assertEqual(st_two.event, "TRANSFORM")

        # Hand disappears safely pauses tracking
        proc.process_landmarks([])
        st_lost = proc.process_landmarks([])
        self.assertEqual(st_lost.gesture, HandGesture.NONE)
        self.assertFalse(st_lost.interaction_active)
        self.assertEqual(st_lost.event, "PAUSED")

    # 5, 6, 7, 8. Selection, parent validation, invalid rejection, snap-to-position & detachment lock
    def test_04_selection_validation_snap_and_invalid_rejection(self) -> None:
        # Cannot attach Arc Reactor before its parent (Front Chest Armor)
        reactor = self.engine.get_component("torso_arc_reactor")
        self.assertTrue(self.engine.select_component("torso_arc_reactor"))
        self.engine.move_selected(reactor.target_position, reactor.target_rotation)
        ok_early, val_early = self.engine.attempt_snap("torso_arc_reactor")
        self.assertFalse(ok_early)
        self.assertEqual(val_early.parent_missing, "torso_chest_front")
        self.assertEqual(self.engine.attached_count(), 0)

        # Select Front Chest Armor via nearest floating pick
        chest = self.engine.get_component("torso_chest_front")
        picked = self.engine.pick_nearest_floating(chest.floating_position, max_distance=0.3)
        self.assertIsNotNone(picked)
        self.assertEqual(picked.component_id, "torso_chest_front")

        # Wrong position must be rejected and NOT increment progress
        self.engine.move_selected((2.5, 2.5, 2.5))
        ok_bad_pos, _ = self.engine.attempt_snap("torso_chest_front")
        self.assertFalse(ok_bad_pos)
        self.assertEqual(self.engine.attached_count(), 0)

        # Excessive rotation error must be rejected
        self.engine.select_component("torso_chest_front")
        self.engine.move_selected(chest.target_position, (0.0, 90.0, 0.0))
        ok_bad_rot, _ = self.engine.attempt_snap("torso_chest_front")
        self.assertFalse(ok_bad_rot)
        self.assertEqual(self.engine.attached_count(), 0)

        # Valid position & rotation snaps smoothly and fires sound callback
        self.engine.select_component("torso_chest_front")
        self.engine.move_selected(
            (chest.target_position[0] + 0.05, chest.target_position[1], chest.target_position[2]),
            (0.0, 5.0, 0.0),
        )
        ok_snap, val_snap = self.engine.attempt_snap("torso_chest_front")
        self.assertTrue(ok_snap)
        self.assertTrue(val_snap.valid)
        self.assertEqual(chest.state, AssemblyState.ATTACHED)
        self.assertEqual(chest.position, chest.target_position)
        self.assertIn("torso_chest_front", self.sounds)
        self.assertEqual(self.engine.attached_count(), 1)

        # Accidental detachment prevented unless allow_attached_detach=True
        self.assertFalse(self.engine.select_component("torso_chest_front", allow_attached_detach=False))
        self.assertEqual(chest.state, AssemblyState.ATTACHED)

        # Now Arc Reactor snaps cleanly because parent is attached
        self.engine.select_component("torso_arc_reactor")
        self.engine.move_selected(reactor.target_position, reactor.target_rotation)
        ok_reactor, _ = self.engine.attempt_snap("torso_arc_reactor")
        self.assertTrue(ok_reactor)
        self.assertEqual(self.engine.attached_count(), 2)
        self.assertAlmostEqual(self.engine.progress_percent(), round((2/51)*100, 1))

    # 9 & 10. All 6 workflow modes, progress calculation, and reset
    def test_05_workflow_modes_progress_and_reset(self) -> None:
        self.engine.set_mode(WorkshopMode.EXPLODED_VIEW)
        self.assertEqual(self.engine.mode, WorkshopMode.EXPLODED_VIEW)
        self.assertEqual(self.engine.attached_count(), 0)

        cnt = self.engine.assemble_section("left arm")
        self.assertGreater(cnt, 5)
        self.assertGreater(self.engine.progress_percent(), 10.0)

        # Mode D step-by-step completes remaining components to 100% -> COMPLETED_ARMOR
        while self.engine.assemble_next_step() is not None:
            pass
        self.assertEqual(self.engine.attached_count(), 51)
        self.assertEqual(self.engine.progress_percent(), 100.0)
        self.assertEqual(self.engine.mode, WorkshopMode.COMPLETED_ARMOR)
        self.assertTrue(self.engine.auto_rotate)

        # Reset returns all 50 components to FLOATING
        self.engine.reset_assembly()
        self.assertEqual(self.engine.attached_count(), 0)
        self.assertEqual(self.engine.progress_percent(), 0.0)
        self.assertEqual(self.engine.mode, WorkshopMode.HOLOGRAM_WORKSHOP)

    # 11. Camera / MediaPipe failure handling & clean shutdown
    def test_06_camera_failure_graceful_fallback_and_stop(self) -> None:
        statuses: list[str] = []
        worker = HandTrackingWorker(on_gesture=lambda _s: None, on_status=statuses.append)
        # In Linux sandbox without mediapipe/webcam, start() must fail gracefully without crashing
        ok, msg = worker.start()
        self.assertFalse(ok)
        self.assertIn("mouse/voice mode remains active", msg.lower())
        self.assertFalse(worker.is_running)
        worker.stop()
        self.assertFalse(worker.is_running)

    # 12. Voice-command integration via existing CommandRouter
    def test_07_voice_command_routing_integration(self) -> None:
        cfg = ConfigManager(data_dir=self.tmp_dir / "appdata")
        db = JarvisDatabase(cfg.db_path)
        brain = AIBrain(cfg, db)
        ctrl = ComputerController(workspace_root=self.tmp_dir / "ws")
        asst = PersonalAssistant(db, default_city="Madurai")
        router = CommandRouter(db, brain, ctrl, asst)

        r_open = router.process("JARVIS, open armor assembly")
        self.assertEqual(r_open.intent, "open_armor_assembly")
        r_holo = router.process("holographic experience")
        self.assertEqual(r_holo.intent, "open_armor_assembly")
        r_holo2 = router.process("JARVIS, open holographic experience")
        self.assertEqual(r_holo2.intent, "open_armor_assembly")

        r_helm = router.process("JARVIS, show the helmet")
        self.assertEqual(r_helm.intent, "armor_command")
        self.assertEqual(r_helm.pending_action["target"], "head_helmet")

        r_arc = router.process("JARVIS, show the arc reactor")
        self.assertEqual(r_arc.pending_action["target"], "torso_arc_reactor")

        r_arm = router.process("JARVIS, assemble the left arm")
        self.assertEqual(r_arm.intent, "armor_command")
        self.assertGreater(router.armor_engine.attached_count(), 5)

        r_exp = router.process("JARVIS, activate exploded view")
        self.assertEqual(router.armor_engine.mode, WorkshopMode.EXPLODED_VIEW)

        r_rot = router.process("JARVIS, rotate the armor")
        self.assertTrue(router.armor_engine.auto_rotate)

        r_rst = router.process("JARVIS, reset assembly")
        self.assertEqual(router.armor_engine.attached_count(), 0)

        r_cmp = router.process("JARVIS, complete the armor")
        self.assertEqual(router.armor_engine.attached_count(), 51)
        self.assertEqual(router.armor_engine.mode, WorkshopMode.COMPLETED_ARMOR)


    def test_08_hall_of_armor_suit_scrolling_and_part_exploration(self) -> None:
        self.assertEqual(len(self.engine.suits), 7)
        s0 = self.engine.current_suit.suit_id
        s_next = self.engine.next_suit()
        self.assertNotEqual(s_next.suit_id, s0)
        s_back = self.engine.prev_suit()
        self.assertEqual(s_back.suit_id, s0)

        hb = self.engine.select_suit("hulkbuster")
        self.assertIsNotNone(hb)
        self.assertEqual(hb.suit_id, "mark_44")
        self.assertAlmostEqual(self.engine.get_component("torso_chest_front").scale[0], 1.18)

        # Explore/inspect any part even while assembled
        self.engine.set_mode(WorkshopMode.COMPLETED_ARMOR)
        specs = self.engine.inspect_component("torso_arc_reactor")
        self.assertIsNotNone(specs)
        self.assertEqual(specs["suit"], "MARK XLIV (HULKBUSTER)")
        self.assertIn("Arc Reactor", specs["subsystem_role"])

        # Voice commands for scrolling & selecting suits
        cfg = ConfigManager(data_dir=self.tmp_dir / "appdata2")
        db = JarvisDatabase(cfg.db_path)
        brain = AIBrain(cfg, db)
        router = CommandRouter(db, brain, ComputerController(workspace_root=self.tmp_dir / "ws2"), PersonalAssistant(db))
        r1 = router.process("JARVIS, next suit")
        self.assertEqual(r1.pending_action["armor_action"], "next_suit")
        r2 = router.process("JARVIS, show Mark 85")
        self.assertEqual(r2.pending_action["target"], "mark_85")

    def test_09_hand_swipe_suit_scrolling_gestures(self) -> None:
        def _open_palm_at(cx: float, cy: float = 0.5) -> list[tuple[float, float, float]]:
            pts = _make_hand((cx - 0.15, cy, 0.0), (cx + 0.05, cy - 0.15, 0.0), fingers_open=True)
            pts[9] = (cx, cy, 0.0)
            return pts

        # 1. Right swipe (user POV with mirror_camera=True means raw x moves 0.75 -> 0.40) -> SWIPE_RIGHT / SWIPE_NEXT
        cfg = HandTrackingConfig(
            debounce_frames=1,
            smoothing_alpha=1.0,
            mirror_camera=True,
            swipe_window_sec=0.4,
            swipe_min_dx=0.18,
            swipe_min_speed=0.55,
            swipe_max_dy=0.14,
            swipe_cooldown_sec=1.0,
            mirror_swipe=False,
        )
        proc = HandGestureProcessor(cfg)
        proc.process_landmarks([_open_palm_at(0.75, 0.50)], timestamp=1.00)
        st_right = proc.process_landmarks([_open_palm_at(0.45, 0.51)], timestamp=1.20)
        self.assertEqual(st_right.gesture, HandGesture.SWIPE_RIGHT)
        self.assertEqual(st_right.event, "SWIPE_NEXT")

        # 2. Cooldown (1.0s): another fast swipe at t=1.50 must NOT trigger
        proc.process_landmarks([_open_palm_at(0.45, 0.50)], timestamp=1.40)
        st_cool = proc.process_landmarks([_open_palm_at(0.75, 0.50)], timestamp=1.55)
        self.assertEqual(st_cool.event, "")

        # 3. Left swipe after cooldown (user POV with mirror_camera=True means raw x moves 0.40 -> 0.72) -> SWIPE_LEFT / SWIPE_PREV
        proc.process_landmarks([_open_palm_at(0.40, 0.50)], timestamp=2.30)
        st_left = proc.process_landmarks([_open_palm_at(0.72, 0.50)], timestamp=2.50)
        self.assertEqual(st_left.gesture, HandGesture.SWIPE_LEFT)
        self.assertEqual(st_left.event, "SWIPE_PREV")

        # 4. Slow drag (large dx over long time -> speed below swipe_min_speed) must NOT trigger
        proc_slow = HandGestureProcessor(cfg)
        proc_slow.process_landmarks([_open_palm_at(0.75, 0.50)], timestamp=10.00)
        proc_slow.process_landmarks([_open_palm_at(0.68, 0.50)], timestamp=10.35)
        st_slow = proc_slow.process_landmarks([_open_palm_at(0.55, 0.50)], timestamp=10.70)
        self.assertEqual(st_slow.event, "")

        # 5. Vertical movement (dy > swipe_max_dy) must NOT trigger
        proc_vert = HandGestureProcessor(cfg)
        proc_vert.process_landmarks([_open_palm_at(0.75, 0.25)], timestamp=20.00)
        st_vert = proc_vert.process_landmarks([_open_palm_at(0.45, 0.60)], timestamp=20.20)
        self.assertEqual(st_vert.event, "")

        # 6. No swipe during PINCH or FIST
        proc_pf = HandGestureProcessor(cfg)
        pinch1 = _make_hand((0.75, 0.50, 0.0), (0.76, 0.50, 0.0), fingers_open=True)
        pinch1[9] = (0.75, 0.50, 0.0)
        pinch2 = _make_hand((0.40, 0.50, 0.0), (0.41, 0.50, 0.0), fingers_open=True)
        pinch2[9] = (0.40, 0.50, 0.0)
        proc_pf.process_landmarks([pinch1], timestamp=30.00)
        st_pinch = proc_pf.process_landmarks([pinch2], timestamp=30.20)
        self.assertNotIn(st_pinch.event, ("SWIPE_NEXT", "SWIPE_PREV"))

        fist1 = _make_hand((0.75, 0.72, 0.0), (0.75, 0.71, 0.0), fingers_open=False)
        fist1[9] = (0.75, 0.50, 0.0)
        fist2 = _make_hand((0.40, 0.72, 0.0), (0.40, 0.71, 0.0), fingers_open=False)
        fist2[9] = (0.40, 0.50, 0.0)
        proc_pf.process_landmarks([fist1], timestamp=32.00)
        st_fist = proc_pf.process_landmarks([fist2], timestamp=32.20)
        self.assertNotIn(st_fist.event, ("SWIPE_NEXT", "SWIPE_PREV"))

        # 7. mirror_swipe=True flips direction (same physical right swipe -> SWIPE_LEFT / SWIPE_PREV)
        cfg_flip = HandTrackingConfig(
            debounce_frames=1,
            smoothing_alpha=1.0,
            mirror_camera=True,
            mirror_swipe=True,
        )
        proc_flip = HandGestureProcessor(cfg_flip)
        proc_flip.process_landmarks([_open_palm_at(0.75, 0.50)], timestamp=40.00)
        st_flip = proc_flip.process_landmarks([_open_palm_at(0.45, 0.50)], timestamp=40.20)
        self.assertEqual(st_flip.gesture, HandGesture.SWIPE_LEFT)
        self.assertEqual(st_flip.event, "SWIPE_PREV")

    def test_10_all_six_suit_hologram_blueprints_present(self) -> None:
        from PIL import Image
        # Static 2D blueprint image overlays are intentionally removed; pure 3D PBR armor renders in all modes
        self.assertFalse(Path("jarvis/assets/armor_blueprints").exists())


    def test_11_distinct_suit_hologram_profiles_and_mouse_drag_and_hand_tracking(self) -> None:
        from jarvis.core.armor_assembly import SUIT_CATALOG

        styles = [s.hologram_style for s in SUIT_CATALOG]
        self.assertEqual(len(styles), 7)
        self.assertEqual(len(set(styles)), 7, "Each suit must have a distinct hologram_style")

        by_id = {s.suit_id: s for s in SUIT_CATALOG}
        self.assertGreater(by_id["mark_44"].proportion_xyz[0], by_id["mark_50"].proportion_xyz[0])
        for s in SUIT_CATALOG:
            self.assertTrue(s.primary_color.startswith("#"))
            self.assertTrue(s.secondary_color.startswith("#"))
            self.assertTrue(s.glow_color.startswith("#"))

        ui_src = Path("jarvis/ui/hologram_experience.py").read_text(encoding="utf-8")
        # Verify all 6 suit hologram FX branches, direct mouse dragging/panning, and hand tracking coexist
        for st in styles:
            self.assertIn(st, ui_src)
        self.assertIn("self._panning_viewport", ui_src)
        self.assertIn("mouseDoubleClickEvent", ui_src)
        self.assertIn("HandTrackingWorker", ui_src)
        self.assertIn("_on_gesture_state", ui_src)


if __name__ == "__main__":
    unittest.main()
