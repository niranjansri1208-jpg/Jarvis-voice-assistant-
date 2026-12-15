"""Tests for J.A.R.V.I.S. 2.6.0 file/page summarization, any-website opening, instant research, homework solver, app registry, and Circle Orb reply display."""

from __future__ import annotations

import sys
import tempfile
import unittest
from pathlib import Path
from unittest.mock import MagicMock, patch

from jarvis.config import ConfigManager
from jarvis.core.ai_brain import AIBrain
from jarvis.core.command_router import CommandRouter
from jarvis.core.computer_control import APP_REGISTRY, WEBSITE_SHORTCUTS, ComputerController
from jarvis.core.personal_assistant import PersonalAssistant
from jarvis.core.vision_agent import VisionResult
from jarvis.database import JarvisDatabase


def _install_qt_shim() -> None:
    """Install lightweight PySide6 shim when running in headless container without PySide6."""
    if "PySide6" in sys.modules:
        return
    import types

    class _FakeSignal:
        def __init__(self, *args, **kwargs):
            self._cbs = []

        def connect(self, cb):
            self._cbs.append(cb)

        def emit(self, *args, **kwargs):
            for cb in list(self._cbs):
                cb(*args, **kwargs)

    class _FakeWidget:
        def __init__(self, *args, **kwargs):
            self._visible = False
            self._text = ""
            self._title = ""
            self._x = 100
            self._y = 400
            self._w = 336
            self._h = 112

        def __getattr__(self, name):
            if name in {"clicked", "returnPressed", "timeout", "triggered"}:
                sig = _FakeSignal()
                setattr(self, name, sig)
                return sig
            return lambda *a, **kw: None

        def setFixedSize(self, w, h):
            self._w, self._h = w, h

        def width(self):
            return self._w

        def height(self):
            return self._h

        def x(self):
            return self._x

        def y(self):
            return self._y

        def show(self):
            self._visible = True

        def hide(self):
            self._visible = False

        def hideEvent(self, event):
            pass

        def closeEvent(self, event):
            pass

        def close(self):
            self._visible = False
            if type(self) is not _FakeWidget:
                self.closeEvent(None)

        def isVisible(self):
            return self._visible

        def setText(self, t):
            self._title = t

        def setPlainText(self, t):
            self._text = t

        def toPlainText(self):
            return self._text

    qt_mod = types.ModuleType("PySide6")
    qt_core = types.ModuleType("PySide6.QtCore")
    qt_gui = types.ModuleType("PySide6.QtGui")
    qt_widgets = types.ModuleType("PySide6.QtWidgets")

    class _FakeQt:
        FramelessWindowHint = 1
        WindowStaysOnTopHint = 2
        Tool = 4
        WA_TranslucentBackground = 8
        PointingHandCursor = 16
        LeftButton = 1
        RightButton = 2
        AlignCenter = 4
        AlignLeft = 1

    qt_core.Qt = _FakeQt
    qt_core.QPoint = _FakeWidget
    qt_core.QPointF = _FakeWidget
    qt_core.QRectF = _FakeWidget
    qt_core.QTimer = _FakeWidget
    qt_core.Signal = _FakeSignal
    qt_core.__getattr__ = lambda _name: _FakeWidget  # type: ignore[method-assign]
    class _FakeFont(_FakeWidget):
        Bold = 75
    qt_gui.QFont = _FakeFont
    qt_gui.__getattr__ = lambda _name: _FakeWidget  # type: ignore[method-assign]
    qt_widgets.__getattr__ = lambda _name: _FakeWidget  # type: ignore[method-assign]

    sys.modules["PySide6"] = qt_mod
    sys.modules["PySide6.QtCore"] = qt_core
    sys.modules["PySide6.QtGui"] = qt_gui
    sys.modules["PySide6.QtWidgets"] = qt_widgets


class TestAssistantCapabilities26(unittest.TestCase):
    def setUp(self) -> None:
        self._td = tempfile.TemporaryDirectory()
        self.root = Path(self._td.name)
        self.cfg = ConfigManager(data_dir=self.root / "appdata")
        self.db = JarvisDatabase(self.root / "jarvis.db")
        self.ws = self.root / "workspace"
        self.ws.mkdir(parents=True, exist_ok=True)
        self.ctrl = ComputerController(self.ws)
        self.brain = MagicMock(spec=AIBrain)
        self.brain.config = self.cfg
        self.brain.generate_reply.return_value = ("• Key point 1: Demand & supply balance.", "en")
        self.assistant = PersonalAssistant(self.db, self.cfg)
        self.router = CommandRouter(
            db=self.db,
            brain=self.brain,
            controller=self.ctrl,
            assistant=self.assistant,
            workspace_dir=self.ws,
        )

    def tearDown(self) -> None:
        self._td.cleanup()

    def test_01_read_and_summarize_docx_and_last_opened_file(self) -> None:
        from docx import Document  # type: ignore

        doc_path = self.ws / "Economics_Notes.docx"
        doc = Document()
        doc.add_paragraph("Law of demand states that price and quantity demanded move inversely.")
        doc.save(str(doc_path))

        res = self.router.process("read Economics Notes document and summarize it")
        self.assertEqual(res.intent, "file_summarize")
        self.assertEqual(res.status, "OK")
        self.assertIn("Demand & supply", res.reply_text)

        # Now test follow-up "what is in this file" using _last_opened_file
        res2 = self.router.process("what is in this file")
        self.assertEqual(res2.intent, "file_summarize")
        self.assertEqual(res2.status, "OK")

    def test_02_summarize_open_page_or_screen(self) -> None:
        self.router.vision.inspect_screen = MagicMock(
            return_value=VisionResult(ok=True, message="Page summary: Supply curve slopes upward.")
        )
        res = self.router.process("what is in this page pls summarize for me")
        self.assertEqual(res.intent, "vision_screen")
        self.assertEqual(res.status, "OK")
        self.assertIn("Supply curve", res.reply_text)
        self.router.vision.inspect_screen.assert_called_once()

    def test_03_open_any_website_and_expanded_apps(self) -> None:
        for site in ("flipkart", "chatgpt", "canva", "spotify", "amazon"):
            self.assertIn(site, WEBSITE_SHORTCUTS)
        for app in ("discord", "telegram", "zoom", "obs studio", "vlc", "figma", "notion"):
            self.assertIn(app, APP_REGISTRY)

        with patch("jarvis.core.computer_control.webbrowser.open", return_value=True) as mock_open:
            r1 = self.router.process("open flipkart")
            self.assertEqual(r1.intent, "open_website")
            self.assertEqual(r1.status, "OK")
            mock_open.assert_called_with("https://www.flipkart.com")

            r2 = self.router.process("open my coolstudy website")
            self.assertEqual(r2.intent, "open_website")
            self.assertEqual(r2.status, "OK")
            mock_open.assert_called_with("https://www.coolstudy.com")

    def test_04_instant_research_and_homework_solver(self) -> None:
        self.brain.generate_reply.return_value = ("Step 1: Isolate x -> x = 5.", "en")
        hw_math = self.router.process("solve 25 * 4 + 10")
        self.assertIn(hw_math.intent, ("calculator", "homework_solver"))
        self.assertIn("110", hw_math.reply_text)

        hw_word = self.router.process("solve this homework: 2x + 4 = 14")
        self.assertEqual(hw_word.intent, "homework_solver")
        self.assertIn("x = 5", hw_word.reply_text)

        # Screen homework
        self.router.vision.inspect_screen = MagicMock(
            return_value=VisionResult(ok=True, message="Solved from screen: x = 7")
        )
        hw_screen = self.router.process("solve this homework on my screen")
        self.assertEqual(hw_screen.intent, "homework_solver")
        self.assertIn("x = 7", hw_screen.reply_text)

        # Instant research
        self.brain.generate_reply.return_value = ("Instant Research: Photosynthesis converts sunlight into glucose.", "en")
        with patch("urllib.request.urlopen", side_effect=OSError("offline test")):
            r_res = self.router.process("research photosynthesis")
        self.assertEqual(r_res.intent, "instant_research")
        self.assertIn("Photosynthesis", r_res.reply_text)

    def test_05_circle_orb_displays_reply_popup_and_cleans_up(self) -> None:
        _install_qt_shim()
        from jarvis.ui.mini_orb import JarvisMiniOrb

        orb = JarvisMiniOrb()
        orb.show()
        orb.show_reply("Summary: Key points extracted cleanly.")
        self.assertTrue(orb._reply_popup.isVisible())
        self.assertIn("Key points extracted", orb._reply_text.toPlainText())
        orb.close()
        self.assertFalse(orb._reply_popup.isVisible())


    def test_06_play_any_song_directly_in_app_without_youtube_redirect(self) -> None:
        # 1. Local track found -> plays directly without browser redirect
        music_dir = self.root / "music"
        music_dir.mkdir(parents=True, exist_ok=True)
        local_song = music_dir / "Radhimaa.mp3"
        local_song.write_bytes(b"ID3test")
        self.router.music._roots = [music_dir]

        with patch("jarvis.core.media_shopping.webbrowser.open") as mock_open:
            r_local = self.router.process("hey play Radhimaa song")
            self.assertEqual(r_local.intent, "music_play_song")
            self.assertEqual(r_local.status, "OK")
            self.assertIn("Radhimaa.mp3", r_local.reply_text)
            mock_open.assert_not_called()

        # 2. Not on disk -> downloads audio via yt-dlp into local cache and plays IN-APP (ZERO browser redirect, ZERO HTTP 403!)
        local_song.unlink()
        cache_dir = self.root / "cache"
        cache_dir.mkdir(parents=True, exist_ok=True)
        cached_file = cache_dir / "radhimaa__Radhimaa_Official_Audio.m4a"
        cached_file.write_bytes(b"M4ATEST")
        with patch.object(
            self.router.music,
            "_download_audio_ytdlp",
            return_value=(
                {
                    "local_path": str(cached_file),
                    "title": "Radhimaa (Official Audio)",
                    "webpage_url": "https://www.youtube.com/watch?v=test1234567",
                },
                "ok",
            ),
        ), patch("jarvis.core.media_shopping.webbrowser.open", return_value=True) as mock_open:
            r_stream = self.router.process("hey play Radhimaa song")
            self.assertEqual(r_stream.intent, "music_play_song")
            self.assertEqual(r_stream.status, "OK")
            self.assertIn("Radhimaa (Official Audio)", r_stream.reply_text)
            self.assertIsNotNone(r_stream.media_action)
            self.assertEqual(r_stream.media_action["action"], "play_stream")
            self.assertEqual(r_stream.media_action["url"], str(cached_file))
            mock_open.assert_not_called()

            # Pause / resume / stop control the in-app stream cleanly
            r_pause = self.router.process("pause song")
            self.assertEqual(r_pause.intent, "music_pause")
            self.assertEqual(r_pause.status, "OK")
            self.assertEqual(r_pause.media_action, {"action": "pause"})

            r_resume = self.router.process("resume song")
            self.assertEqual(r_resume.intent, "music_resume")
            self.assertEqual(r_resume.status, "OK")
            self.assertEqual(r_resume.media_action, {"action": "resume"})

            r_stop = self.router.process("stop song")
            self.assertEqual(r_stop.intent, "music_stop")
            self.assertEqual(r_stop.status, "OK")
            self.assertEqual(r_stop.media_action, {"action": "stop"})

        # 3. Missing yt-dlp -> clear install guidance, STILL never redirects to YouTube
        with patch.object(
            self.router.music,
            "_download_audio_ytdlp",
            return_value=(None, "missing_ytdlp"),
        ), patch("jarvis.core.media_shopping.webbrowser.open", return_value=True) as mock_open:
            r_missing = self.router.process("hey play Radhimaa song")
            self.assertEqual(r_missing.intent, "music_play_song")
            self.assertEqual(r_missing.status, "ERROR")
            self.assertIn("yt-dlp", r_missing.reply_text)
            mock_open.assert_not_called()

    def test_07_natural_email_reading_and_summarization_routing(self) -> None:
        from jarvis.core.google_workspace import WorkspaceResult

        self.router.workspace.list_recent_emails = MagicMock(
            return_value=WorkspaceResult(ok=True, message="Latest Gmail messages — Boss — Project Update: Everything is on track.")
        )
        for cmd in (
            "what emails do i have",
            "summarize my emails",
            "do i have any new emails",
            "what is in my inbox",
            "read my latest mail",
        ):
            res = self.router.process(cmd)
            self.assertEqual(res.intent, "gmail_list", f"Failed on: {cmd}")
            self.assertIn("Project Update", res.reply_text)

    def test_08_fish_audio_key_sanitization_and_401_circuit_breaker(self) -> None:
        from jarvis.core.tts_providers import FishAudioTTSProvider

        self.cfg.set_api_key("fish_audio", '  "Bearer fish_test_key_123"  ')
        provider = FishAudioTTSProvider(self.cfg)
        self.assertEqual(provider.get_api_key(), "fish_test_key_123")

        mock_resp = MagicMock()
        mock_resp.status_code = 401
        mock_resp.ok = False
        with patch("jarvis.core.tts_providers.FishAudio", None), patch(
            "jarvis.core.tts_providers.requests.post", return_value=mock_resp
        ) as mock_post:
            r1 = provider.synthesize("Hello sir")
            self.assertFalse(r1.ok)
            self.assertIn("401", r1.error)
            self.assertEqual(mock_post.call_count, 1)

            # Second call with same rejected key short-circuits without spamming HTTP 401
            r2 = provider.synthesize("Hello again")
            self.assertFalse(r2.ok)
            self.assertEqual(mock_post.call_count, 1)

            # Updating to a new key resets circuit breaker
            self.cfg.set_api_key("fish_audio", "fish_new_key_456")
            r3 = provider.synthesize("New key test")
            self.assertFalse(r3.ok)
            self.assertEqual(mock_post.call_count, 2)

    def test_09_weather_and_weather_alert_natural_routing(self) -> None:
        def _fake_wx(city: str = ""):
            cleaned = self.router.assistant._clean_weather_city(city) or self.router.assistant.default_city
            return {
                "city": cleaned.title(),
                "temperature_c": 31.5,
                "feels_like_c": 34.0,
                "humidity_pct": 68,
                "wind_kmh": 14.2,
                "condition": "Moderate rain",
                "alerts": ["Active rain / shower advisory", "High rain chance (75%)"],
            }

        self.router.assistant.fetch_weather = MagicMock(side_effect=_fake_wx)
        for cmd, expected_city in (
            ("check weather", "Madurai"),
            ("weather alert", "Madurai"),
            ("any weather alerts in Chennai today", "Chennai"),
            ("is it raining in Tokyo", "Tokyo"),
            ("London weather alert", "London"),
            ("check New York weather", "New York"),
            ("weather Mumbai", "Mumbai"),
            ("what is the temperature in Bengaluru", "Bengaluru"),
        ):
            res = self.router.process(cmd)
            self.assertEqual(res.intent, "weather", f"Failed on: {cmd}")
            self.assertIn(expected_city, res.reply_text, f"Wrong city for: {cmd}")
            self.assertIn("Active rain / shower advisory", res.reply_text)

    def test_10_wake_word_variants_and_sensitive_mic_utterance(self) -> None:
        from jarvis.core.voice_engine import VoiceEngine, contains_wake_word

        for phrase in ("hey jarvis check weather", "hi jarvis", "jervis play radhimaa", "hey service"):
            matched, _rem = contains_wake_word(phrase, "hey jarvis")
            self.assertTrue(matched, f"Wake word missed: {phrase}")

        transcripts: list[str] = []
        states: list[str] = []
        ve = VoiceEngine(
            self.cfg,
            on_transcript=transcripts.append,
            on_state=states.append,
            on_level=lambda _lvl: None,
            on_error=lambda _err: None,
        )
        ve.trigger_manual_listen()
        fake_recognizer = MagicMock()
        fake_recognizer.recognize_google.return_value = "check weather in Chennai"
        import numpy as np
        # 3 short quiet chunks (3 * 1024 samples) should be accepted, not dropped
        quiet_chunks = [np.full(1024, 0.008, dtype=np.float32) for _ in range(3)]
        with patch("jarvis.core.voice_engine.sr") as mock_sr:
            mock_sr.UnknownValueError = ValueError
            mock_sr.RequestError = RuntimeError
            ve._finalize_utterance(fake_recognizer, quiet_chunks)
        self.assertEqual(transcripts, ["check weather in Chennai"])

    def test_11_double_clap_wakes_jarvis_at_normal_mic_gain(self) -> None:
        import numpy as np
        from jarvis.core.voice_engine import ClapDetector

        cd = ClapDetector()
        # Smooth speech sine wave should NOT trigger clap
        t = np.linspace(0, 0.064, 1024, dtype=np.float32)
        speech = 0.35 * np.sin(2 * np.pi * 220 * t)
        self.assertEqual(cd.process_chunk(speech, now=1.0), "")

        # Real-world laptop/headset clap impulse (peak ~0.15) triggers single then double_clap
        clap = np.zeros(1024, dtype=np.float32)
        clap[100:106] = 0.15
        self.assertEqual(cd.process_chunk(clap, now=2.0), "single_clap")
        self.assertEqual(cd.process_chunk(clap, now=2.45), "double_clap")

    def test_12_full_codebase_integrity_and_main_window_handlers(self) -> None:
        import ast
        from jarvis.config import get_app_data_dir
        from jarvis.core.suit_workshop import _default_suits_path

        self.assertEqual(_default_suits_path(), get_app_data_dir() / "custom_suits.json")

        mw_src = (Path(__file__).resolve().parent.parent / "jarvis" / "ui" / "main_window.py").read_text(encoding="utf-8")
        tree = ast.parse(mw_src)
        methods = {
            n.name: ast.get_source_segment(mw_src, n) or ""
            for cls in ast.walk(tree)
            if isinstance(cls, ast.ClassDef) and cls.name == "JarvisMainWindow"
            for n in cls.body
            if isinstance(n, ast.FunctionDef)
        }
        self.assertIn("expand_from_mini_orb", methods["_on_live_editor_closed"])
        self.assertNotIn("expand_from_mini_orb", methods["_handle_media_action"])

    def test_13_live_ppt_studio_circle_mode_colors_fonts_typing_and_wps_slides(self) -> None:
        import json
        from jarvis.core.code_builder import launch_wps_and_slides

        fake_deck = {
            "title": "Solar System Explorer",
            "subtitle": "Planets, Orbits & Missions",
            "kicker": "SPACE SCIENCE",
            "closing_takeaway": "Exploring our cosmic neighborhood.",
            "slides": [
                {
                    "heading": "Inner Rocky Planets",
                    "kicker": "SECTION 01",
                    "layout": "kpi_cards",
                    "kpis": [{"value": "4", "label": "Rocky Worlds", "detail": "Mercury to Mars"}],
                    "bullets": ["Mercury orbits fastest", "Earth supports liquid water"],
                    "takeaway": "Terrestrial planets sit closest to the Sun.",
                },
                {
                    "heading": "Outer Gas Giants",
                    "kicker": "SECTION 02",
                    "layout": "process_timeline",
                    "bullets": ["Jupiter is the largest", "Saturn has iconic rings"],
                },
            ],
        }
        self.brain.generate_reply.return_value = (json.dumps(fake_deck), "en")
        with patch.object(self.router.builder, "_fetch_slide_image", return_value=None):
            res = self.router.process("create a 4 slide ppt on Solar System")

        self.assertEqual(res.intent, "build_ppt")
        self.assertEqual(res.status, "OK")
        self.assertIsNotNone(res.ppt_studio_action)
        act = res.ppt_studio_action
        self.assertTrue(Path(act["file_path"]).exists())
        manifest = act["manifest"]
        self.assertIn("theme_name", manifest)
        self.assertIn("accent", manifest["colors"])
        self.assertGreaterEqual(len(manifest["fonts"]), 4)
        self.assertEqual(len(manifest["slides"]), 4)

        # Verify WPS Presentation + Google Slides launcher
        with patch("jarvis.core.code_builder.shutil.which", return_value="/usr/bin/wpp"), patch(
            "jarvis.core.code_builder.subprocess.Popen"
        ) as mock_popen, patch("jarvis.core.code_builder.webbrowser.open", return_value=True) as mock_web:
            launch_res = launch_wps_and_slides(Path(act["file_path"]), open_wps=True, open_slides=True)
            self.assertTrue(launch_res["wps_launched"])
            self.assertTrue(launch_res["slides_launched"])
            mock_popen.assert_called_once()
            mock_web.assert_called_once_with("https://docs.google.com/presentation/u/0/")

        # Verify LivePptStudioDialog shows grabbed colors, fonts, and typed slide text live
        _install_qt_shim()
        from jarvis.ui.live_ppt_studio import LivePptStudioDialog

        with patch("jarvis.core.code_builder.launch_wps_and_slides", return_value={"wps_method": "WPS", "slides_url": "https://docs.google.com/presentation/u/0/"}) as mock_launch:
            dlg = LivePptStudioDialog(act["file_path"], manifest=manifest, auto_launch_wps_and_slides=True)
            dlg.start_live_showcase()
            while dlg._step_index < len(dlg._steps):
                dlg._tick_step()
            log_text = dlg.log_box.toPlainText()
            self.assertIn("[COLOR] Grabbed accent:", log_text)
            self.assertIn("[FONT] Grabbed Cover Title: Georgia Bold 42pt", log_text)
            self.assertIn("Solar System Explorer", log_text)
            self.assertIn("Inner Rocky Planets", log_text)
            mock_launch.assert_called_once()

    def test_14_live_file_editor_enforces_fs_guard_and_allowed_roots(self) -> None:
        _install_qt_shim()
        from jarvis.ui.live_file_editor import LiveFileEditorDialog

        allowed_dir = self.root / "allowed_ws"
        outside_dir = self.root / "outside_dir"
        allowed_dir.mkdir(parents=True, exist_ok=True)
        outside_dir.mkdir(parents=True, exist_ok=True)

        # Outside allowed_roots -> MUST fail closed
        outside_file = outside_dir / "secret.txt"
        outside_file.write_text("original", encoding="utf-8")
        dlg_out = LiveFileEditorDialog(
            str(outside_file),
            original_content="original",
            new_content="tampered",
            allowed_roots=[allowed_dir],
        )
        dlg_out.editor.setPlainText("tampered")
        self.assertFalse(dlg_out.save_to_disk())
        self.assertEqual(outside_file.read_text(encoding="utf-8"), "original")

        # Inside allowed_roots -> atomic write + .bak succeeds
        inside_file = allowed_dir / "notes.txt"
        inside_file.write_text("hello bro", encoding="utf-8")
        dlg_in = LiveFileEditorDialog(
            str(inside_file),
            original_content="hello bro",
            new_content="hello sir",
            allowed_roots=[allowed_dir],
        )
        dlg_in.editor.setPlainText("hello sir")
        self.assertTrue(dlg_in.save_to_disk())
        self.assertEqual(inside_file.read_text(encoding="utf-8"), "hello sir")
        self.assertEqual((allowed_dir / "notes.txt.bak").read_text(encoding="utf-8"), "hello bro")

    def test_15_live_file_editor_fails_closed_on_backup_error(self) -> None:
        _install_qt_shim()
        from jarvis.ui.live_file_editor import LiveFileEditorDialog

        allowed_dir = self.root / "bak_ws"
        allowed_dir.mkdir(parents=True, exist_ok=True)
        target = allowed_dir / "important.txt"
        target.write_text("precious original", encoding="utf-8")

        dlg = LiveFileEditorDialog(
            str(target),
            original_content="precious original",
            new_content="new content",
            allowed_roots=[allowed_dir],
        )
        dlg.editor.setPlainText("new content")
        with patch("jarvis.ui.live_file_editor.shutil.copy2", side_effect=PermissionError("disk read-only")):
            ok = dlg.save_to_disk()
        self.assertFalse(ok)
        self.assertEqual(target.read_text(encoding="utf-8"), "precious original")

if __name__ == "__main__":
    unittest.main()
