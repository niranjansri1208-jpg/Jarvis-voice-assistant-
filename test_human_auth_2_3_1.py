"""J.A.R.V.I.S. 2.3.1 — Phase 1 Human Approval Authentication & Shutdown Hardening Tests.

Verifies that:
- Forged UI identity strings (`granted_by="user"`, `"ui_dialog"`, etc.) CANNOT authorize actions.
- Spoofed boolean callbacks (`lambda item: True` or `lambda item, ch: True`) are strictly rejected.
- Autonomous agents/planners cannot self-approve or replace the bound TrustedHumanApprovalAuthority.
- Missing UI authority fails closed.
- Replayed challenges/tokens, modified arguments, expired approvals, revoked approvals, and
  concurrent consumption races are all deterministically blocked.
- VoiceEngine.stop() cleanly joins its background audio worker thread and releases the stream.
"""

from __future__ import annotations

import tempfile
import threading
import time
import unittest
from pathlib import Path
from unittest.mock import MagicMock

from jarvis.config import ConfigManager
from jarvis.core.ai_brain import AIBrain
from jarvis.core.autonomous_agent import AutonomousAgent, DesktopActionExecutor
from jarvis.core.mission_manager import MissionManager
from jarvis.core.permission_manager import (
    HumanApprovalReceipt,
    PermissionManager,
    TrustedHumanApprovalAuthority,
)
from jarvis.core.verification_engine import MissionOutcome, VerificationEngine
from jarvis.core.voice_engine import VoiceEngine
from jarvis.database import JarvisDatabase


class TestHumanApprovalAuthentication231(unittest.TestCase):
    def setUp(self) -> None:
        self._tmp = tempfile.TemporaryDirectory()
        self.tmp_dir = Path(self._tmp.name)
        self.config = ConfigManager(data_dir=self.tmp_dir / "appdata")
        self.db = JarvisDatabase(self.config.db_path)
        self.brain = AIBrain(self.config, self.db)
        self.permissions = PermissionManager()
        self.ui_authority = self.permissions.create_trusted_ui_authority()
        self.missions = MissionManager()
        self.verifier = VerificationEngine(db=self.db)
        self.executor = DesktopActionExecutor(dry_run=True)
        self.agent = AutonomousAgent(
            self.brain,
            executor=self.executor,
            mission_manager=self.missions,
            permission_manager=self.permissions,
            verification_engine=self.verifier,
        )

    def tearDown(self) -> None:
        self.missions.shutdown(wait_timeout=1.0)
        self._tmp.cleanup()

    def _mint_authenticated_token(
        self,
        mission_id: str,
        action_id: str,
        action_type: str,
        args: dict,
        challenge_ttl: float = 60.0,
        token_ttl: float = 60.0,
    ) -> str:
        ch = self.permissions.create_approval_challenge(
            mission_id, action_id, action_type, args, ttl_seconds=challenge_ttl
        )
        receipt = self.ui_authority.attest_from_ui_interaction(ch, self.ui_authority.create_interaction_proof(self.ui_authority.begin_ui_dialog_session(ch), ch))
        return self.permissions.grant_authenticated_approval(receipt, ttl_seconds=token_ttl)

    # 1. Forged UI identity
    def test_forged_ui_identity_rejected(self) -> None:
        args = {"x_norm": 120, "y_norm": 240}
        # Caller-supplied identity strings without cryptographic UI receipt MUST fail closed
        for forged_identity in ("user", "ui_dialog", "explicit_user", "admin", "human"):
            with self.assertRaises(PermissionError):
                self.permissions.grant_approval("M-FORGE", "A1", "gui_click", args, granted_by=forged_identity)

        # Receipt signed by a rogue/attacker-created authority MUST be rejected
        rogue_authority = TrustedHumanApprovalAuthority()
        ch = self.permissions.create_approval_challenge("M-FORGE", "A1", "gui_click", args)
        rogue_receipt = rogue_authority.attest_from_ui_interaction(ch, rogue_authority.create_interaction_proof(rogue_authority.begin_ui_dialog_session(ch), ch))
        with self.assertRaises(PermissionError):
            self.permissions.grant_authenticated_approval(rogue_receipt)

        # Write-once protection: attacker cannot replace the already-bound UI authority
        with self.assertRaises(PermissionError):
            self.permissions.register_ui_authority(rogue_authority)

        # Completely fabricated receipt with invented signature MUST be rejected
        fake_receipt = HumanApprovalReceipt(
            challenge_id=ch.challenge_id,
            nonce=ch.nonce,
            mission_id=ch.mission_id,
            action_id=ch.action_id,
            action_type=ch.action_type,
            scope=ch.scope,
            args_hash=ch.args_hash,
            signature="0" * 64,
        )
        with self.assertRaises(PermissionError):
            self.permissions.grant_authenticated_approval(fake_receipt)

    # 2. Spoofed approval callback (bare True / dict / string)
    def test_spoofed_boolean_and_dict_callbacks_rejected(self) -> None:
        fake_vision = MagicMock()
        fake_vision.observe_screen_for_action.return_value = (
            {"action": "click", "x_norm": 400, "y_norm": 400, "reason": "Click submit"},
            1920,
            1080,
            "",
        )
        spoofed_callbacks = [
            lambda _item: True,
            lambda _item, _ch: True,
            lambda _item, _ch: {"approved": True, "granted_by": "user"},
            lambda _item, _ch: "APR-FAKE",
        ]
        for cb in spoofed_callbacks:
            rep = self.agent.execute_visual_goal(
                goal="Click submit",
                vision=fake_vision,
                step_runner=lambda _cmd: None,
                allow_gui_actions=True,
                approval_callback=cb,
            )
            self.assertFalse(rep.ok)
            self.assertTrue(rep.requires_confirmation)
            self.assertEqual(rep.outcome, MissionOutcome.REQUIRES_APPROVAL.value)
        self.assertEqual(len(self.executor.action_history), 0, "Spoofed callbacks must never trigger GUI execution")
        audit = self.permissions.get_audit_log()
        self.assertTrue(any(e["event"] == "DENIED_SPOOFED_CALLBACK" for e in audit))

    # 3. Autonomous self-approval & unverified UI flag
    def test_autonomous_self_approval_and_unverified_flag_blocked(self) -> None:
        # AutonomousAgent must NOT hold a reference to TrustedHumanApprovalAuthority
        self.assertFalse(hasattr(self.agent, "_ui_authority"))
        self.assertFalse(hasattr(self.brain, "_ui_authority"))

        # attest_approval with ui_dialog_verified=False MUST fail closed
        ch = self.permissions.create_approval_challenge("M-SELF", "A1", "gui_type", {"text": "secret"})
        with self.assertRaises(PermissionError):
            self.ui_authority.attest_approval(ch, ui_dialog_verified=False)

        # Unbound PermissionManager (no trusted UI authority) MUST fail closed
        unbound_pm = PermissionManager()
        ch_u = unbound_pm.create_approval_challenge("M-UNBOUND", "A1", "gui_click", {"x_norm": 1, "y_norm": 1})
        rec_u = self.ui_authority.attest_from_ui_interaction(ch_u, self.ui_authority.create_interaction_proof(self.ui_authority.begin_ui_dialog_session(ch_u), ch_u))
        with self.assertRaises(PermissionError):
            unbound_pm.grant_authenticated_approval(rec_u)

    # 4. Replayed approval challenges and replayed approval tokens
    def test_replayed_challenge_and_replayed_token_rejected(self) -> None:
        args = {"x_norm": 500, "y_norm": 500}
        ch = self.permissions.create_approval_challenge("M-REP", "A1", "gui_click", args)
        receipt = self.ui_authority.attest_from_ui_interaction(ch, self.ui_authority.create_interaction_proof(self.ui_authority.begin_ui_dialog_session(ch), ch))

        # First exchange succeeds
        tok = self.permissions.grant_authenticated_approval(receipt)
        # Replaying the exact same receipt/challenge MUST fail
        with self.assertRaises(PermissionError):
            self.permissions.grant_authenticated_approval(receipt)

        # First token consumption succeeds
        dec1 = self.permissions.evaluate("M-REP", "A1", "gui_click", args, consume_approval=True, approval_token=tok)
        self.assertTrue(dec1.allowed)
        # Replaying the consumed token MUST fail
        dec2 = self.permissions.evaluate("M-REP", "A1", "gui_click", args, consume_approval=True, approval_token=tok)
        self.assertFalse(dec2.allowed)
        self.assertEqual(dec2.code, "DENIED_REUSED")

    # 5. Modified arguments
    def test_modified_arguments_rejected(self) -> None:
        args = {"text": "Hello team"}
        tok = self._mint_authenticated_token("M-MOD", "A1", "gui_type", args)
        dec = self.permissions.evaluate(
            "M-MOD", "A1", "gui_type", {"text": "Hello team!"}, consume_approval=True, approval_token=tok
        )
        self.assertFalse(dec.allowed)
        self.assertEqual(dec.code, "DENIED_MISMATCH")

    # 6. Expired challenge and expired approval token
    def test_expired_challenge_and_expired_token_rejected(self) -> None:
        args = {"x_norm": 250, "y_norm": 250}
        ch_short = self.permissions.create_approval_challenge("M-EXP1", "A1", "gui_click", args, ttl_seconds=0.02)
        time.sleep(0.05)
        with self.assertRaises(PermissionError):
            self.ui_authority.attest_from_ui_interaction(ch_short, self.ui_authority.create_interaction_proof(self.ui_authority.begin_ui_dialog_session(ch_short), ch_short))

        tok_short = self._mint_authenticated_token("M-EXP2", "A1", "gui_click", args, token_ttl=0.02)
        time.sleep(0.05)
        dec = self.permissions.evaluate("M-EXP2", "A1", "gui_click", args, consume_approval=True, approval_token=tok_short)
        self.assertFalse(dec.allowed)
        self.assertEqual(dec.code, "DENIED_EXPIRED")

    # 7. Revoked approval token
    def test_revoked_approval_rejected(self) -> None:
        args = {"combo": "ctrl+s"}
        tok = self._mint_authenticated_token("M-REV", "A1", "gui_hotkey", args)
        self.assertTrue(self.permissions.revoke_approval(tok, "User cancelled action"))
        dec = self.permissions.evaluate("M-REV", "A1", "gui_hotkey", args, consume_approval=True, approval_token=tok)
        self.assertFalse(dec.allowed)
        self.assertEqual(dec.code, "DENIED_REVOKED")

    # 8. Concurrent approval consumption (atomic single-use under race)
    def test_concurrent_authenticated_approval_consumption(self) -> None:
        args = {"x_norm": 700, "y_norm": 300}
        tok = self._mint_authenticated_token("M-RACE", "A1", "gui_click", args)

        barrier = threading.Barrier(10)
        outcomes: list[bool] = []
        lock = threading.Lock()

        def _consume() -> None:
            barrier.wait()
            dec = self.permissions.evaluate("M-RACE", "A1", "gui_click", args, consume_approval=True, approval_token=tok)
            with lock:
                outcomes.append(dec.allowed)

        threads = [threading.Thread(target=_consume) for _ in range(10)]
        for t in threads:
            t.start()
        for t in threads:
            t.join(timeout=2.0)

        self.assertEqual(outcomes.count(True), 1, "Only one thread may atomically consume a single-use token")
        self.assertEqual(outcomes.count(False), 9)

    # 9. VoiceEngine stop() joins worker thread and closes audio stream cleanly
    def test_voice_engine_shutdown_joins_worker_and_closes_stream(self) -> None:
        states: list[str] = []
        ve = VoiceEngine(
            config=self.config,
            on_transcript=lambda _t: None,
            on_level=lambda _l: None,
            on_state=states.append,
            on_error=lambda _e: None,
        )
        fake_stream = MagicMock()
        ve._stream = fake_stream
        ve._running.set()

        def _fake_loop() -> None:
            while ve._running.is_set():
                time.sleep(0.01)

        ve._worker_thread = threading.Thread(target=_fake_loop, daemon=True)
        ve._worker_thread.start()

        ve.stop()
        fake_stream.stop.assert_called_once()
        fake_stream.close.assert_called_once()
        self.assertIsNone(ve._stream)
        self.assertIsNone(ve._worker_thread)
        self.assertIn("OFFLINE", states)


if __name__ == "__main__":
    unittest.main()
