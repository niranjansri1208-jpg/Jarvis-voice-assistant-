"""Automated & UI-level tests for:
1. Dedicated Create New Suit / Duplicate / Customize buttons & SuitWorkshopManager persistence
2. 34-item Armor-Piece Marketplace (>= 30 individual armor components & gadgets)
3. Real 3D GLB previews for every single store item (34 / 34 GLB loads verified)
4. Hand Pinch & Mouse Drag pickup + automatic attachment to exact body position
5. GPU-accelerated OpenGL renderer bridge & safe fallback
6. Smooth hologram-to-solid-armor transformation (`solid_morph` 0.0 <-> 1.0 animation)
"""

from __future__ import annotations

import importlib
import sys
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from jarvis.core.armor_assembly import SUIT_CATALOG, ArmorAssemblyEngine
from jarvis.core.armory_store import ARMORY_CATALOG, ArmoryCategory, StarkArmoryStore
from jarvis.core.hand_tracking import GestureFrameState, HandGesture
from jarvis.core.interaction_controller import InputSource
from jarvis.core.suit_workshop import SuitWorkshopManager
from tests.test_final_interaction_engine import _MouseEv, _build_qt_shim


class TestStarkArmoryStoreAndRealSuits(unittest.TestCase):
    def _create_dialog(self, tmp_suits_path: Path | None = None):
        shim = _build_qt_shim()
        qt_gui = shim["PySide6.QtGui"]
        qt_widgets = shim["PySide6.QtWidgets"]
        qt_core = shim["PySide6.QtCore"]

        class _QColor:
            def __init__(self, *args) -> None:
                self._r, self._g, self._b, self._a = 180, 30, 30, 255
                if len(args) == 1 and isinstance(args[0], str) and args[0].startswith("#") and len(args[0]) == 7:
                    hx = args[0]
                    self._r = int(hx[1:3], 16)
                    self._g = int(hx[3:5], 16)
                    self._b = int(hx[5:7], 16)
                elif len(args) == 1 and isinstance(args[0], _QColor):
                    self._r, self._g, self._b, self._a = args[0]._r, args[0]._g, args[0]._b, args[0]._a
                elif len(args) >= 3:
                    self._r, self._g, self._b = int(args[0]), int(args[1]), int(args[2])
                    self._a = int(args[3]) if len(args) >= 4 else 255

            def red(self) -> int:
                return self._r

            def green(self) -> int:
                return self._g

            def blue(self) -> int:
                return self._b

            def setAlpha(self, a: int) -> None:
                self._a = int(a)

        class _QPainter:
            Antialiasing = 1

            def __init__(self, *_a) -> None:
                self.polygons = 0
                self.lines = 0
                self.ellipses = 0

            def setRenderHint(self, *_a) -> None:
                pass

            def fillRect(self, *_a) -> None:
                pass

            def setPen(self, *_a) -> None:
                pass

            def setBrush(self, *_a) -> None:
                pass

            def setFont(self, *_a) -> None:
                pass

            def drawRect(self, *_a) -> None:
                pass

            def drawLine(self, *_a) -> None:
                self.lines += 1

            def drawEllipse(self, *_a) -> None:
                self.ellipses += 1

            def drawPolygon(self, *_a) -> None:
                self.polygons += 1

            def drawText(self, *_a) -> None:
                pass

            def end(self) -> None:
                pass

        class _QFont:
            Bold = 75

            def __init__(self, *_a) -> None:
                pass

        class _QLineEdit(qt_widgets.QWidget):
            def __init__(self, text: str = "", parent=None) -> None:
                super().__init__(parent)
                self._text = text

            def text(self) -> str:
                return self._text

            def setText(self, t: str) -> None:
                self._text = t

        class _QFormLayout:
            def __init__(self, *_a) -> None:
                pass

            def addRow(self, *_a) -> None:
                pass

        class _QDialogButtonBox(qt_widgets.QWidget):
            Ok = 1
            Cancel = 2

            def __init__(self, *_a, **_kw) -> None:
                super().__init__()
                self.accepted = qt_core.Signal()
                self.rejected = qt_core.Signal()

        qt_gui.QColor = _QColor
        qt_gui.QPainter = _QPainter
        qt_gui.QFont = _QFont
        qt_widgets.QLineEdit = _QLineEdit
        qt_widgets.QFormLayout = _QFormLayout
        qt_widgets.QDialogButtonBox = _QDialogButtonBox

        patcher = patch.dict(sys.modules, shim)
        patcher.start()
        self.addCleanup(patcher.stop)
        for mod_name in ("jarvis.ui.stark_panels", "jarvis.ui.gpu_viewport", "jarvis.ui.hologram_experience"):
            sys.modules.pop(mod_name, None)
        he = importlib.import_module("jarvis.ui.hologram_experience")
        eng = ArmorAssemblyEngine()
        dlg = he.HologramArmorDialog(engine=eng)
        if tmp_suits_path is not None:
            dlg.workshop = SuitWorkshopManager(storage_path=tmp_suits_path)
        dlg.viewport.resize(1200, 700)
        dlg.interaction.mark_camera_active()
        return dlg, shim

    def test_01_marketplace_34_items_and_real_3d_glb_previews_for_every_item(self) -> None:
        store = StarkArmoryStore(initial_credits=35_000)
        self.assertGreaterEqual(len(ARMORY_CATALOG), 30)
        self.assertEqual(len(store.list_items()), 34)
        self.assertEqual(len(store.list_items(ArmoryCategory.ARMOR_PARTS)), 16)

        # Every single store item must have an actual .glb file and load a real Mesh3D preview
        for item in ARMORY_CATALOG:
            mesh = store.load_item_glb_mesh(item.item_id)
            self.assertIsNotNone(mesh, f"Missing .glb mesh for {item.item_id} ({item.glb_model_ref})")
            self.assertGreater(len(mesh.vertices), 0)  # type: ignore[union-attr]
            self.assertGreater(len(mesh.faces), 0)  # type: ignore[union-attr]

        # Credits, buy, equip, use FX, unequip
        ok, _ = store.purchase_or_unlock("armor_helmet_crown")
        self.assertTrue(ok)
        ok_eq, _ = store.equip_item("armor_helmet_crown")
        self.assertTrue(ok_eq)
        self.assertTrue(store.is_equipped("armor_helmet_crown"))
        ok_fx, _, fx = store.use_item("armor_helmet_crown")
        self.assertTrue(ok_fx)
        self.assertIsNotNone(fx)
        store.unequip_item("armor_helmet_crown")
        self.assertFalse(store.is_equipped("armor_helmet_crown"))

    def test_02_ui_grab_glb_armor_pieces_via_hand_and_mouse_auto_attach(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            dlg, shim = self._create_dialog(Path(tmp) / "suits.json")
            qt = shim["PySide6.QtCore"].Qt
            qpf = shim["PySide6.QtCore"].QPointF
            qp = shim["PySide6.QtCore"].QPoint

            # 1. Hand Pinch grabs "armor_helmet_crown" (.glb) and auto-attaches to head
            ok, _msg, sp = dlg.armory_store.spawn_for_grab("armor_helmet_crown")
            self.assertTrue(ok)
            item = dlg.armory_store.get_item("armor_helmet_crown")
            self.assertIsNotNone(item)

            dlg._on_gesture_state(
                GestureFrameState(
                    gesture=HandGesture.PINCH,
                    event="GRAB",
                    cursor_world=sp.position,  # type: ignore[union-attr]
                    cursor_norm_xy=(0.65, 0.50),
                    interaction_active=True,
                    pinch_distance=0.02,
                    hand_count=1,
                    confidence=0.95,
                )
            )
            lk = dlg.interaction.get_source_lock(InputSource.HAND)
            self.assertIsNotNone(lk)
            self.assertEqual(lk.target_kind, "store_item")  # type: ignore[union-attr]
            self.assertEqual(lk.target_id, "armor_helmet_crown")  # type: ignore[union-attr]

            dlg._on_gesture_state(
                GestureFrameState(
                    gesture=HandGesture.PINCH,
                    event="MOVE",
                    cursor_world=item.mount_position,  # type: ignore[union-attr]
                    cursor_norm_xy=(0.50, 0.25),
                    interaction_active=True,
                    pinch_distance=0.02,
                    hand_count=1,
                    confidence=0.95,
                )
            )
            dlg._on_gesture_state(
                GestureFrameState(
                    gesture=HandGesture.OPEN_PALM,
                    event="RELEASE",
                    cursor_world=item.mount_position,  # type: ignore[union-attr]
                    cursor_norm_xy=(0.50, 0.25),
                    interaction_active=True,
                    pinch_distance=0.10,
                    hand_count=1,
                    confidence=0.95,
                )
            )
            self.assertTrue(dlg.armory_store.is_equipped("armor_helmet_crown"))

            # 2. Mouse drag picks up "hard_light_shield" (.glb) and auto-attaches
            ok2, _, _sp2 = dlg.armory_store.spawn_for_grab("hard_light_shield")
            self.assertTrue(ok2)
            dlg.viewport.paintEvent(None)
            self.assertIn("hard_light_shield", dlg.viewport._projected_store_items)
            sx, sy, _ = dlg.viewport._projected_store_items["hard_light_shield"]
            dlg.viewport.mousePressEvent(_MouseEv(qpf, qp, sx, sy, sx, sy, qt.LeftButton, qt.LeftButton))
            self.assertEqual(dlg.viewport._dragging_store_item_id, "hard_light_shield")
            shield_item = dlg.armory_store.get_item("hard_light_shield")
            dlg.armory_store.move_spawned("hard_light_shield", shield_item.mount_position)  # type: ignore[union-attr]
            dlg.viewport.mouseReleaseEvent(_MouseEv(qpf, qp, sx + 20, sy, sx + 20, sy, qt.LeftButton, 0))
            self.assertTrue(dlg.armory_store.is_equipped("hard_light_shield"))

            # 3. Real 3D GLB Preview widget renders selected store item
            dlg.store_glb_preview.set_preview(
                dlg.armory_store.load_item_glb_mesh("armor_helmet_crown"),
                "Mark LXXXV Helmet Crown",
                "head_helmet.glb",
                "#EF4444",
            )
            dlg.store_glb_preview.advance_spin()
            dlg.store_glb_preview.paintEvent(None)

    def test_03_create_save_load_duplicate_customize_suits_and_smooth_morph(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            suits_file = Path(tmp) / "custom_suits.json"
            dlg, _shim = self._create_dialog(suits_file)

            # Dedicated Create New Suit, Duplicate, and Customize buttons exist
            self.assertTrue(hasattr(dlg, "create_suit_btn"))
            self.assertIn("Create New Suit", dlg.create_suit_btn._text)
            self.assertTrue(hasattr(dlg, "dup_suit_btn"))
            self.assertTrue(hasattr(dlg, "custom_suit_btn"))

            # Create & Save custom suit
            prof = dlg.create_custom_suit(
                designation="MARK XC (NIRANJAN)",
                codename="Stealth Gold Edition",
                base_suit_id="mark_85",
                real_primary_color="#1E293B",
                real_secondary_color="#EAB308",
                real_emissive_color="#22D3EE",
            )
            self.assertEqual(dlg.engine.current_suit.suit_id, prof.suit_id)
            self.assertTrue(suits_file.exists())

            # Duplicate & Customize
            dup = dlg.workshop.duplicate_suit(prof.suit_id, new_designation="MARK XCI (CLONE)")
            self.assertIsNotNone(dup)
            cust = dlg.workshop.customize_suit(dup.suit_id, codename="Obsidian Edition", real_primary_color="#0F172A")  # type: ignore[union-attr]
            self.assertEqual(cust.codename, "Obsidian Edition")  # type: ignore[union-attr]

            # Reload from disk into a fresh SuitWorkshopManager
            reloaded = SuitWorkshopManager(storage_path=suits_file)
            loaded_ids = {s.suit_id for s in reloaded.list_custom_suits()}
            self.assertIn(prof.suit_id, loaded_ids)
            self.assertIn(dup.suit_id, loaded_ids)  # type: ignore[union-attr]

            # Smooth hologram-to-solid-armor transformation (animated solid_morph 1.0 -> 0.0 -> 1.0)
            self.assertAlmostEqual(dlg.viewport.solid_morph, 1.0, places=2)
            dlg._toggle_render_mode(False)  # Switch to HOLOGRAM
            self.assertEqual(dlg.viewport.target_solid_morph, 0.0)
            dlg.viewport.advance_animation()
            self.assertLess(dlg.viewport.solid_morph, 1.0)
            self.assertGreater(dlg.viewport.solid_morph, 0.0)  # Smooth intermediate frame!
            for _ in range(20):
                dlg.viewport.advance_animation()
            self.assertAlmostEqual(dlg.viewport.solid_morph, 0.0, places=2)

            dlg._toggle_render_mode(True)  # Morph back to REAL_SUIT
            self.assertEqual(dlg.viewport.target_solid_morph, 1.0)
            dlg.viewport.advance_animation()
            self.assertGreater(dlg.viewport.solid_morph, 0.0)
            self.assertLess(dlg.viewport.solid_morph, 1.0)
            for _ in range(20):
                dlg.viewport.advance_animation()
            self.assertAlmostEqual(dlg.viewport.solid_morph, 1.0, places=2)
            self.assertIn(dlg.viewport.renderer_backend, ("GPU_OPENGL", "GPU_QT_OPENGL_SHADER", "CPU_QPAINTER_FALLBACK"))


if __name__ == "__main__":
    unittest.main()
