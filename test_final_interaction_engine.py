"""UI-level interaction tests for J.A.R.V.I.S. 2.5.8 — Final Interaction Engine Upgrade.

Exercises the ACTUAL `HologramArmorDialog` and `StarkFloatingPanel` Python implementations
(using a lightweight Qt geometry/event shim when PySide6 is absent in headless Linux) to prove:
1. Hand-controlled floating panel grab, move, release, visual feedback, and button-zone guard.
2. Hand-based panel resizing (corner pinch-resize & two-hand scale) with min/max clamping.
3. Simultaneous Hybrid control: Mouse drags one panel while Hand drags a separate panel independently.
4. Input conflict prevention: Mouse and Hand cannot simultaneously own the same object.
5. Camera disconnect during an active Hybrid drag: releases ONLY Hand lock, falls back to Mouse Mode,
   and leaves Mouse's active drag completely intact.
6. All 7 suit transitions (MARK I, III, VII, XLII, XLIV, L, LXXXV) update live UI panels cleanly.
"""

from __future__ import annotations

import importlib
import sys
import types
import unittest
from unittest.mock import patch

from jarvis.core.armor_assembly import SUIT_CATALOG, ArmorAssemblyEngine
from jarvis.core.hand_tracking import GestureFrameState, HandGesture
from jarvis.core.interaction_controller import InputSource, InteractionMode


def _build_qt_shim() -> dict[str, types.ModuleType]:
    """Minimal pure-Python Qt widget geometry/event shim so real UI classes execute headlessly."""

    class _SignalInstance:
        def __init__(self) -> None:
            self._slots: list = []

        def connect(self, fn) -> None:
            self._slots.append(fn)

        def emit(self, *args) -> None:
            for fn in list(self._slots):
                fn(*args)

    class Signal:
        def __init__(self, *args) -> None:
            self._name = ""

        def __set_name__(self, owner, name: str) -> None:
            self._name = f"__sig_{name}"

        def __get__(self, obj, objtype=None):
            if obj is None:
                return self
            inst = obj.__dict__.get(self._name)
            if inst is None:
                inst = _SignalInstance()
                obj.__dict__[self._name] = inst
            return inst

    class QPoint:
        def __init__(self, x: int = 0, y: int = 0) -> None:
            self._x, self._y = int(x), int(y)

        def x(self) -> int:
            return self._x

        def y(self) -> int:
            return self._y

        def __sub__(self, other: "QPoint") -> "QPoint":
            return QPoint(self._x - other._x, self._y - other._y)

        def __add__(self, other: "QPoint") -> "QPoint":
            return QPoint(self._x + other._x, self._y + other._y)

    class QPointF:
        def __init__(self, x: float = 0.0, y: float = 0.0) -> None:
            self._x, self._y = float(x), float(y)

        def x(self) -> float:
            return self._x

        def y(self) -> float:
            return self._y

        def toPoint(self) -> QPoint:
            return QPoint(int(round(self._x)), int(round(self._y)))

    class QRect:
        def __init__(self, x: int = 0, y: int = 0, w: int = 0, h: int = 0) -> None:
            self._x, self._y, self._w, self._h = x, y, w, h

        def contains(self, pt: QPoint) -> bool:
            return self._x <= pt.x() <= self._x + self._w and self._y <= pt.y() <= self._y + self._h

        def bottomLeft(self) -> QPoint:
            return QPoint(self._x, self._y + self._h)

    class Qt:
        LeftButton = 1
        RightButton = 2
        MiddleButton = 4
        NoModifier = 0
        ControlModifier = 1
        ShiftModifier = 2
        OpenHandCursor = 1
        ClosedHandCursor = 2
        PointingHandCursor = 3
        SizeFDiagCursor = 4
        ArrowCursor = 5
        StrongFocus = 1
        WA_StyledBackground = 1
        UserRole = 256
        AlignCenter = 1
        Horizontal = 1
        NoBrush = 0
        NoPen = 0
        DashLine = 1
        DotLine = 2
        DashDotLine = 3
        Key_Left = 10
        Key_Right = 11
        Key_Up = 12
        Key_Down = 13
        Key_Plus = 14
        Key_Equal = 15
        Key_Minus = 16
        Key_1 = 17
        Key_2 = 18
        Key_3 = 19
        Key_Escape = 20
        Key_Return = 21
        Key_Enter = 22
        Key_Space = 23

    class QTimer:
        def __init__(self, parent=None) -> None:
            self.timeout = _SignalInstance()
            self._active = False

        def start(self, _ms: int = 0) -> None:
            self._active = True

        def stop(self) -> None:
            self._active = False

    class _Style:
        def unpolish(self, _w) -> None:
            pass

        def polish(self, _w) -> None:
            pass

    class QWidget:
        def __init__(self, parent=None) -> None:
            self._parent = parent
            self._x, self._y = 0, 0
            self._w, self._h = 1180, 620
            self._visible = True
            self._style_sheet = ""
            self._obj_name = ""
            self._raised_count = 0
            self._signals_blocked = False

        def parentWidget(self):
            return self._parent

        def width(self) -> int:
            return self._w

        def height(self) -> int:
            return self._h

        def x(self) -> int:
            return self._x

        def y(self) -> int:
            return self._y

        def move(self, x: int, y: int) -> None:
            self._x, self._y = int(x), int(y)

        def resize(self, w: int, h: int) -> None:
            self._w, self._h = int(w), int(h)

        def geometry(self) -> QRect:
            return QRect(self._x, self._y, self._w, self._h)

        def rect(self) -> QRect:
            return QRect(0, 0, self._w, self._h)

        def mapToParent(self, pt: QPoint) -> QPoint:
            return QPoint(self._x + pt.x(), self._y + pt.y())

        def mapFromParent(self, pt: QPoint) -> QPoint:
            return QPoint(pt.x() - self._x, pt.y() - self._y)

        def mapToGlobal(self, pt: QPoint) -> QPoint:
            return pt

        def raise_(self) -> None:
            self._raised_count += 1

        def setVisible(self, v: bool) -> None:
            self._visible = bool(v)

        def isVisible(self) -> bool:
            return self._visible

        def setMinimumSize(self, w: int, h: int) -> None:
            self._w, self._h = max(self._w, w), max(self._h, h)

        def setMinimumHeight(self, h: int) -> None:
            self._h = max(self._h, h)

        def setMaximumHeight(self, h: int) -> None:
            self._h = min(self._h, h)

        def setFixedHeight(self, h: int) -> None:
            self._h = h

        def setFixedWidth(self, w: int) -> None:
            self._w = w

        def setFixedSize(self, w: int, h: int) -> None:
            self._w, self._h = w, h

        def setWindowTitle(self, _t: str) -> None:
            pass

        def setStyleSheet(self, s: str) -> None:
            self._style_sheet = s

        def setObjectName(self, n: str) -> None:
            self._obj_name = n

        def setAttribute(self, *_a) -> None:
            pass

        def setMouseTracking(self, _v: bool) -> None:
            pass

        def setFocusPolicy(self, _p) -> None:
            pass

        def setCursor(self, _c) -> None:
            pass

        def setToolTip(self, _t: str) -> None:
            pass

        def blockSignals(self, b: bool) -> None:
            self._signals_blocked = b

        def update(self) -> None:
            pass

        def style(self):
            return _Style()

        def mousePressEvent(self, _e) -> None:
            pass

        def mouseMoveEvent(self, _e) -> None:
            pass

        def mouseReleaseEvent(self, _e) -> None:
            pass

        def closeEvent(self, _e) -> None:
            pass

    class QFrame(QWidget):
        pass

    class QDialog(QWidget):
        pass

    class QLabel(QWidget):
        def __init__(self, text: str = "", parent=None) -> None:
            super().__init__(parent)
            self._text = text

        def setText(self, t: str) -> None:
            self._text = t

        def text(self) -> str:
            return self._text

        def setWordWrap(self, _w: bool) -> None:
            pass

    class QPushButton(QWidget):
        def __init__(self, text: str = "", parent=None) -> None:
            super().__init__(parent)
            self._text = text
            self.clicked = _SignalInstance()
            self.toggled = _SignalInstance()

        def setText(self, t: str) -> None:
            self._text = t

        def setCheckable(self, _c: bool) -> None:
            pass

        def setChecked(self, _c: bool) -> None:
            pass

    class QProgressBar(QWidget):
        def __init__(self, parent=None) -> None:
            super().__init__(parent)
            self._val = 0
            self._fmt = ""

        def setRange(self, _a: int, _b: int) -> None:
            pass

        def setValue(self, v: int) -> None:
            self._val = v

        def value(self) -> int:
            return self._val

        def setFormat(self, f: str) -> None:
            self._fmt = f

    class QComboBox(QWidget):
        def __init__(self, parent=None) -> None:
            super().__init__(parent)
            self._items: list[tuple[str, object]] = []
            self._idx = 0
            self.currentIndexChanged = _SignalInstance()

        def addItem(self, text: str, data=None) -> None:
            self._items.append((text, data))

        def clear(self) -> None:
            self._items.clear()
            self._idx = 0

        def setCurrentIndex(self, idx: int) -> None:
            self._idx = idx

        def currentData(self):
            return self._items[self._idx][1] if self._items else None

    class QListWidgetItem:
        def __init__(self, text: str = "") -> None:
            self._text = text
            self._data = {}

        def setData(self, role: int, val) -> None:
            self._data[role] = val

        def data(self, role: int):
            return self._data.get(role)

    class QListWidget(QWidget):
        def __init__(self, parent=None) -> None:
            super().__init__(parent)
            self._items: list[QListWidgetItem] = []
            self._cur_row: int = -1
            self.itemClicked = _SignalInstance()

        def clear(self) -> None:
            self._items.clear()
            self._cur_row = -1

        def addItem(self, item: QListWidgetItem) -> None:
            self._items.append(item)
            if self._cur_row < 0:
                self._cur_row = 0

        def count(self) -> int:
            return len(self._items)

        def setCurrentRow(self, row: int) -> None:
            if 0 <= row < len(self._items):
                self._cur_row = row

        def currentItem(self):
            if 0 <= self._cur_row < len(self._items):
                return self._items[self._cur_row]
            return None

    class QTextEdit(QWidget):
        def __init__(self, parent=None) -> None:
            super().__init__(parent)
            self._plain = ""

        def setReadOnly(self, _r: bool) -> None:
            pass

        def setPlainText(self, t: str) -> None:
            self._plain = t

    class _Layout:
        def __init__(self, _parent=None) -> None:
            pass

        def setContentsMargins(self, *_a) -> None:
            pass

        def setSpacing(self, _s: int) -> None:
            pass

        def addWidget(self, *_a) -> None:
            pass

        def addLayout(self, *_a) -> None:
            pass

        def addStretch(self, *_a) -> None:
            pass

    class QMenu(QWidget):
        def addAction(self, _a) -> None:
            pass

        def addSeparator(self) -> None:
            pass

        def exec(self, _pt) -> None:
            pass

    class QAction:
        def __init__(self, text: str = "", parent=None) -> None:
            self._text = text
            self.toggled = _SignalInstance()
            self.triggered = _SignalInstance()

        def setCheckable(self, _c: bool) -> None:
            pass

        def setChecked(self, _c: bool) -> None:
            pass

    class _DummyGui:
        def __init__(self, *args, **kwargs) -> None:
            pass

    qt_root = types.ModuleType("PySide6")
    qt_core = types.ModuleType("PySide6.QtCore")
    qt_gui = types.ModuleType("PySide6.QtGui")
    qt_widgets = types.ModuleType("PySide6.QtWidgets")

    qt_core.QPoint = QPoint
    qt_core.QPointF = QPointF
    qt_core.QRect = QRect
    qt_core.Qt = Qt
    qt_core.QTimer = QTimer
    qt_core.Signal = Signal

    qt_gui.QAction = QAction
    for name in ("QBrush", "QColor", "QFont", "QMouseEvent", "QPainter", "QPen", "QPolygonF", "QWheelEvent"):
        setattr(qt_gui, name, _DummyGui)

    qt_widgets.QComboBox = QComboBox
    class QLineEdit(QWidget):
        def __init__(self, text: str = '', parent=None) -> None:
            super().__init__(parent)
            self._text = text
        def text(self) -> str:
            return self._text
        def setText(self, val: str) -> None:
            self._text = val

    class QFormLayout:
        def __init__(self, *_a) -> None:
            pass
        def addRow(self, *_a) -> None:
            pass

    class QDialogButtonBox(QWidget):
        Ok = 1
        Cancel = 2
        def __init__(self, *_a, **_kw) -> None:
            super().__init__()
            self.accepted = _SignalInstance()
            self.rejected = _SignalInstance()

    qt_widgets.QDialog = QDialog
    qt_widgets.QDialogButtonBox = QDialogButtonBox
    qt_widgets.QFormLayout = QFormLayout
    qt_widgets.QLineEdit = QLineEdit
    qt_widgets.QFrame = QFrame
    qt_widgets.QHBoxLayout = _Layout
    qt_widgets.QLabel = QLabel
    qt_widgets.QListWidget = QListWidget
    qt_widgets.QListWidgetItem = QListWidgetItem
    qt_widgets.QMenu = QMenu
    qt_widgets.QProgressBar = QProgressBar
    qt_widgets.QPushButton = QPushButton
    qt_widgets.QTextEdit = QTextEdit
    qt_widgets.QVBoxLayout = _Layout
    qt_widgets.QWidget = QWidget

    qt_root.QtCore = qt_core
    qt_root.QtGui = qt_gui
    qt_root.QtWidgets = qt_widgets
    return {"PySide6": qt_root, "PySide6.QtCore": qt_core, "PySide6.QtGui": qt_gui, "PySide6.QtWidgets": qt_widgets}


class _MouseEv:
    """Synthetic QMouseEvent carrying local position, global position, button, buttons, and modifiers."""

    def __init__(self, qpointf_cls, qpoint_cls, lx: float, ly: float, gx: float, gy: float, button: int, buttons: int, modifiers: int = 0) -> None:
        self._pos = qpointf_cls(lx, ly)
        self._gpos = qpointf_cls(gx, gy)
        self._button = button
        self._buttons = buttons
        self._mods = modifiers
        self.accepted = False

    def position(self):
        return self._pos

    def globalPosition(self):
        return self._gpos

    def button(self) -> int:
        return self._button

    def buttons(self) -> int:
        return self._buttons

    def modifiers(self) -> int:
        return self._mods

    def accept(self) -> None:
        self.accepted = True


class TestFinalInteractionEngineUI(unittest.TestCase):
    def setUp(self) -> None:
        self._shim = _build_qt_shim()
        self._mod_patch = patch.dict(sys.modules, self._shim)
        self._mod_patch.start()
        # Reload UI modules against the shim so real StarkFloatingPanel & HologramArmorDialog execute
        for mod_name in ("jarvis.ui.stark_panels", "jarvis.ui.hologram_experience"):
            if mod_name in sys.modules:
                del sys.modules[mod_name]
        self.stark_panels = importlib.import_module("jarvis.ui.stark_panels")
        self.holo_exp = importlib.import_module("jarvis.ui.hologram_experience")
        self.Qt = self._shim["PySide6.QtCore"].Qt
        self.QPointF = self._shim["PySide6.QtCore"].QPointF
        self.QPoint = self._shim["PySide6.QtCore"].QPoint

        self.engine = ArmorAssemblyEngine()
        self.dialog = self.holo_exp.HologramArmorDialog(engine=self.engine)
        self.dialog.viewport.resize(1180, 620)
        self.dialog._reset_panel_layout()
        for pnl in self.dialog._panels.values():
            pnl._btn_min.move(pnl.width() - 46, 3)
            pnl._btn_close.move(pnl.width() - 24, 3)
        self.dialog.interaction.mark_camera_active()

    def tearDown(self) -> None:
        self.dialog.closeEvent(None)
        self._mod_patch.stop()
        for mod_name in ("jarvis.ui.stark_panels", "jarvis.ui.hologram_experience"):
            sys.modules.pop(mod_name, None)

    def _norm(self, px: float, py: float) -> tuple[float, float]:
        return (px / float(self.dialog.viewport.width()), py / float(self.dialog.viewport.height()))

    def _gesture(self, gesture: HandGesture, event: str, px: float, py: float, hand_count: int = 1, scale: float = 1.0) -> GestureFrameState:
        return GestureFrameState(
            gesture=gesture,
            interaction_active=(hand_count > 0),
            cursor_world=(0.0, 0.0, 0.0),
            pinch_distance=0.03 if gesture == HandGesture.PINCH else 0.15,
            two_hand_scale_delta=scale,
            hand_count=hand_count,
            camera_status="ACTIVE",
            event=event,
            confidence=0.95,
            cursor_norm_xy=self._norm(px, py),
        )

    # PRIORITY 1: Hand-controlled floating panel grab, drag, release, visual feedback & button guard
    def test_01_ui_hand_panel_grab_drag_release_and_button_guard(self) -> None:
        st = self.dialog.interaction.get_panel("arc_reactor")
        panel = self.dialog._panels["arc_reactor"]
        assert st is not None
        orig_x, orig_y = st.x, st.y

        # 1a. Hover over title bar -> visual feedback becomes "hover"
        self.dialog._on_gesture_state(self._gesture(HandGesture.POINTING, "HIGHLIGHT", orig_x + 40, orig_y + 12))
        self.assertEqual(panel._hand_state, "hover")

        # 1b. Pinch GRAB on top-right button zone -> MUST be blocked (no accidental minimize/close/grab!)
        self.dialog._on_gesture_state(self._gesture(HandGesture.PINCH, "GRAB", orig_x + st.width - 12, orig_y + 10))
        self.assertIsNone(self.dialog.interaction.get_source_lock(InputSource.HAND))
        self.assertTrue(st.visible)
        self.assertFalse(st.minimized)

        # 1c. Pinch GRAB on title bar -> acquires lock, visual state "grabbed", MOVE updates panel pos, RELEASE frees lock
        self.dialog._on_gesture_state(self._gesture(HandGesture.PINCH, "GRAB", orig_x + 40, orig_y + 12))
        self.assertEqual(self.dialog.interaction.get_object_owner("panel", "arc_reactor"), InputSource.HAND)
        self.assertEqual(panel._hand_state, "grabbed")

        self.dialog._on_gesture_state(self._gesture(HandGesture.PINCH, "MOVE", orig_x + 190, orig_y + 112))
        self.assertEqual(st.x, orig_x + 150)
        self.assertEqual(st.y, orig_y + 100)
        self.assertEqual((panel.x(), panel.y()), (st.x, st.y))

        self.dialog._on_gesture_state(self._gesture(HandGesture.OPEN_PALM, "RELEASE", orig_x + 190, orig_y + 112))
        self.assertIsNone(self.dialog.interaction.get_source_lock(InputSource.HAND))
        self.assertEqual(panel._hand_state, "idle")

    # PRIORITY 3: Hand-based panel resizing (corner pinch-resize + two-hand scale + min/max clamping)
    def test_02_ui_hand_panel_corner_resize_and_two_hand_resize_clamping(self) -> None:
        st = self.dialog.interaction.get_panel("suit_blueprint")
        panel = self.dialog._panels["suit_blueprint"]
        assert st is not None
        orig_w, orig_h = st.width, st.height

        # Pinch GRAB on bottom-right resize corner
        corner_x = st.x + st.width - 6
        corner_y = st.y + st.height - 6
        self.dialog._on_gesture_state(self._gesture(HandGesture.PINCH, "GRAB", corner_x, corner_y))
        self.assertEqual(panel._hand_state, "resizing")
        lk = self.dialog.interaction.get_source_lock(InputSource.HAND)
        self.assertIsNotNone(lk)
        self.assertEqual(lk.operation, "resize")  # type: ignore[union-attr]

        # Drag corner outward -> grows cleanly
        self.dialog._on_gesture_state(self._gesture(HandGesture.PINCH, "MOVE", corner_x + 80, corner_y + 60))
        self.assertEqual(st.width, orig_w + 80)
        self.assertEqual(st.height, orig_h + 60)
        self.assertEqual((panel.width(), panel.height()), (st.width, st.height))

        # Extreme shrink -> clamped to min_width / min_height
        self.dialog._on_gesture_state(self._gesture(HandGesture.PINCH, "MOVE", corner_x - 500, corner_y - 500))
        self.assertEqual(st.width, st.min_width)
        self.assertEqual(st.height, st.min_height)

        # Extreme expand -> clamped to max_width / max_height
        self.dialog._on_gesture_state(self._gesture(HandGesture.PINCH, "MOVE", corner_x + 900, corner_y + 900))
        self.assertEqual(st.width, st.max_width)
        self.assertEqual(st.height, st.max_height)

        self.dialog._on_gesture_state(self._gesture(HandGesture.OPEN_PALM, "RELEASE", corner_x, corner_y))
        self.assertEqual(panel._hand_state, "idle")

        # Two-hand resize while hovering panel
        self.dialog.interaction.resize_panel("suit_blueprint", 280, 200)
        self.dialog._on_gesture_state(self._gesture(HandGesture.POINTING, "HIGHLIGHT", st.x + 40, st.y + 40))
        self.dialog._on_gesture_state(self._gesture(HandGesture.TWO_HAND_TRANSFORM, "TRANSFORM", st.x + 40, st.y + 40, hand_count=2, scale=1.15))
        self.assertGreater(st.width, 280)
        self.assertEqual(panel._hand_state, "resizing")

    # PRIORITY 2 & 5: Simultaneous Hybrid control of TWO SEPARATE objects (Mouse + Hand at once!)
    def test_03_ui_simultaneous_mouse_and_hand_control_of_separate_objects(self) -> None:
        st_arc = self.dialog.interaction.get_panel("arc_reactor")
        st_bp = self.dialog.interaction.get_panel("suit_blueprint")
        p_arc = self.dialog._panels["arc_reactor"]
        p_bp = self.dialog._panels["suit_blueprint"]
        assert st_arc is not None and st_bp is not None

        arc_x0, arc_y0 = st_arc.x, st_arc.y
        bp_x0, bp_y0 = st_bp.x, st_bp.y

        # 1. Mouse starts dragging `arc_reactor` via real StarkFloatingPanel.mousePressEvent
        p_arc.mousePressEvent(_MouseEv(self.QPointF, self.QPoint, 20, 12, arc_x0 + 20, arc_y0 + 12, self.Qt.LeftButton, self.Qt.LeftButton))
        self.assertEqual(self.dialog.interaction.get_object_owner("panel", "arc_reactor"), InputSource.MOUSE)

        # 2. Simultaneously, Hand grabs & moves `suit_blueprint` via real HologramArmorDialog._on_gesture_state
        self.dialog._on_gesture_state(self._gesture(HandGesture.PINCH, "GRAB", bp_x0 + 40, bp_y0 + 12))
        self.assertEqual(self.dialog.interaction.get_object_owner("panel", "suit_blueprint"), InputSource.HAND)
        # BOTH locks are held concurrently!
        self.assertEqual(self.dialog.interaction.get_object_owner("panel", "arc_reactor"), InputSource.MOUSE)

        # 3. Both inputs drag their respective panels simultaneously without interfering
        p_arc.mouseMoveEvent(_MouseEv(self.QPointF, self.QPoint, 110, 62, arc_x0 + 110, arc_y0 + 62, self.Qt.LeftButton, self.Qt.LeftButton))
        self.dialog._on_gesture_state(self._gesture(HandGesture.PINCH, "MOVE", bp_x0 - 80, bp_y0 + 72))

        self.assertEqual((st_arc.x, st_arc.y), (arc_x0 + 90, arc_y0 + 50))
        self.assertEqual((st_bp.x, st_bp.y), (bp_x0 - 120, bp_y0 + 60))
        self.assertEqual((p_arc.x(), p_arc.y()), (st_arc.x, st_arc.y))
        self.assertEqual((p_bp.x(), p_bp.y()), (st_bp.x, st_bp.y))

        # 4. Release both cleanly
        p_arc.mouseReleaseEvent(_MouseEv(self.QPointF, self.QPoint, 110, 62, arc_x0 + 110, arc_y0 + 62, self.Qt.LeftButton, 0))
        self.dialog._on_gesture_state(self._gesture(HandGesture.OPEN_PALM, "RELEASE", bp_x0 - 80, bp_y0 + 72))
        self.assertIsNone(self.dialog.interaction.get_source_lock(InputSource.MOUSE))
        self.assertIsNone(self.dialog.interaction.get_source_lock(InputSource.HAND))

    # PRIORITY 2 & 5: Input conflict on the SAME object blocked cleanly until release
    def test_04_ui_input_conflict_same_object_blocked_until_release(self) -> None:
        st = self.dialog.interaction.get_panel("arc_reactor")
        p_arc = self.dialog._panels["arc_reactor"]
        assert st is not None
        x0, y0 = st.x, st.y

        # Mouse acquires `arc_reactor`
        p_arc.mousePressEvent(_MouseEv(self.QPointF, self.QPoint, 25, 12, x0 + 25, y0 + 12, self.Qt.LeftButton, self.Qt.LeftButton))
        self.assertEqual(self.dialog.interaction.get_object_owner("panel", "arc_reactor"), InputSource.MOUSE)

        # Hand tries to steal `arc_reactor` -> MUST fail
        self.dialog._on_gesture_state(self._gesture(HandGesture.PINCH, "GRAB", x0 + 40, y0 + 12))
        self.dialog._on_gesture_state(self._gesture(HandGesture.PINCH, "MOVE", x0 + 240, y0 + 162))
        self.assertEqual(self.dialog.interaction.get_object_owner("panel", "arc_reactor"), InputSource.MOUSE)
        self.assertEqual((st.x, st.y), (x0, y0))

        # Mouse releases -> Hand now acquires and drags cleanly
        p_arc.mouseReleaseEvent(_MouseEv(self.QPointF, self.QPoint, 25, 12, x0 + 25, y0 + 12, self.Qt.LeftButton, 0))
        self.dialog._on_gesture_state(self._gesture(HandGesture.PINCH, "GRAB", x0 + 40, y0 + 12))
        self.dialog._on_gesture_state(self._gesture(HandGesture.PINCH, "MOVE", x0 + 140, y0 + 92))
        self.assertEqual(self.dialog.interaction.get_object_owner("panel", "arc_reactor"), InputSource.HAND)
        self.assertEqual((st.x, st.y), (x0 + 100, y0 + 80))

    # PRIORITY 2 & 5: Camera disconnect during active Hybrid drag preserves Mouse drag safely
    def test_05_ui_camera_disconnect_during_active_hybrid_drag(self) -> None:
        st_arc = self.dialog.interaction.get_panel("arc_reactor")
        st_bp = self.dialog.interaction.get_panel("suit_blueprint")
        p_arc = self.dialog._panels["arc_reactor"]
        p_bp = self.dialog._panels["suit_blueprint"]
        assert st_arc is not None and st_bp is not None

        arc_x0, arc_y0 = st_arc.x, st_arc.y
        bp_x0, bp_y0 = st_bp.x, st_bp.y

        # Start simultaneous Mouse drag (`arc_reactor`) + Hand drag (`suit_blueprint`)
        p_arc.mousePressEvent(_MouseEv(self.QPointF, self.QPoint, 20, 12, arc_x0 + 20, arc_y0 + 12, self.Qt.LeftButton, self.Qt.LeftButton))
        self.dialog._on_gesture_state(self._gesture(HandGesture.PINCH, "GRAB", bp_x0 + 40, bp_y0 + 12))
        self.assertEqual(p_bp._hand_state, "grabbed")

        # Simulate sudden webcam disconnect mid-drag!
        self.dialog._on_camera_fallback("DISCONNECTED", "Webcam disconnected mid-drag")

        # Hand lock MUST be cleanly released, visual state reset, mode switched to MOUSE
        self.assertEqual(self.dialog.interaction.mode, InteractionMode.MOUSE)
        self.assertTrue(self.dialog.interaction.fallback_active)
        self.assertIsNone(self.dialog.interaction.get_source_lock(InputSource.HAND))
        self.assertEqual(p_bp._hand_state, "idle")

        # Mouse drag on `arc_reactor` MUST remain active and uninterrupted!
        self.assertEqual(self.dialog.interaction.get_object_owner("panel", "arc_reactor"), InputSource.MOUSE)
        p_arc.mouseMoveEvent(_MouseEv(self.QPointF, self.QPoint, 95, 52, arc_x0 + 95, arc_y0 + 52, self.Qt.LeftButton, self.Qt.LeftButton))
        self.assertEqual((st_arc.x, st_arc.y), (arc_x0 + 75, arc_y0 + 40))

        # Mouse releases cleanly
        p_arc.mouseReleaseEvent(_MouseEv(self.QPointF, self.QPoint, 95, 52, arc_x0 + 95, arc_y0 + 52, self.Qt.LeftButton, 0))
        self.assertIsNone(self.dialog.interaction.get_source_lock(InputSource.MOUSE))

    # PRIORITY 5: All 7 suit transitions through actual UI dialog methods
    def test_06_ui_all_seven_suit_transitions(self) -> None:
        seen_designations: list[str] = []
        seen_styles: list[str] = []
        for suit in SUIT_CATALOG:
            msg = self.dialog.apply_voice_command("select_suit", suit.suit_id)
            self.assertIn(suit.designation, msg)
            self.assertIn(suit.power_core, self.dialog.lbl_arc_core.text())
            self.assertIn(suit.designation, self.dialog.lbl_blueprint.text())
            self.assertEqual(self.dialog.diag_integrity.value(), int(suit.armor_integrity_pct))
            seen_designations.append(self.engine.current_suit.designation)
            seen_styles.append(self.engine.current_suit.hologram_style)

        self.assertEqual(len(seen_designations), 7)
        self.assertEqual(len(set(seen_styles)), 7)


if __name__ == "__main__":
    unittest.main()
