"""Unit tests for the /hack command, live step tracker, 2FA-hint login, and tdata writer."""

import asyncio
import io
import os
import tempfile
import unittest
from contextlib import redirect_stdout
from types import SimpleNamespace

from unittest.mock import patch

from tdesktop_decrypter.decrypter import TdataReader
from telethon.errors import PasswordHashInvalidError, SessionPasswordNeededError
from telethon.tl.functions.account import GetPasswordRequest

from check_tdata import discover_tdata_folders, read_tdata_folder
from telegram_cli.app import COMMANDS, build_arg_parser
from telegram_cli.hacker import run_hack, run_hack_from_tdata, write_tdata_session


class FakeHackClient:
    def __init__(
        self,
        require_2fa: bool = True,
        hint: str = "my_hint_pass",
        actual_password: str = "my_hint_pass",
    ) -> None:
        self.require_2fa = require_2fa
        self.hint = hint
        self.actual_password = actual_password
        self.connected = False
        self.signed_in_passwords = []
        self.auth_key = os.urandom(256)
        self.session = SimpleNamespace(
            dc_id=2,
            auth_key=SimpleNamespace(key=self.auth_key),
        )

    async def connect(self) -> None:
        self.connected = True

    def is_connected(self) -> bool:
        return self.connected

    async def disconnect(self) -> None:
        self.connected = False

    async def send_code_request(self, phone: str):
        return SimpleNamespace(phone_code_hash="hash_123")

    async def sign_in(self, phone=None, code=None, phone_code_hash=None, password=None):
        if password is not None:
            self.signed_in_passwords.append(password)
            if password != self.actual_password:
                raise PasswordHashInvalidError(request=None)
            return SimpleNamespace(id=777888999)

        if self.require_2fa:
            raise SessionPasswordNeededError(request=None)
        return SimpleNamespace(id=777888999)

    async def __call__(self, req):
        if isinstance(req, GetPasswordRequest):
            return SimpleNamespace(hint=self.hint)
        return None

    async def get_me(self):
        return SimpleNamespace(id=777888999, phone="15550199999", username="hacked_user")


class TestHackCommand(unittest.TestCase):
    def test_cli_menu_and_parser(self) -> None:
        hack_cmd = next(c for c in COMMANDS if c.name == "/hack")
        self.assertTrue(hack_cmd.ready)

        parser = build_arg_parser()
        args = parser.parse_args(["hack", "+15550199999", "--out", "new-tdata", "--timeout", "20"])
        self.assertEqual(args.subcommand, "hack")
        self.assertEqual(args.phone, "+15550199999")
        self.assertEqual(args.out, "new-tdata")
        self.assertEqual(args.timeout, 20.0)

    def test_write_tdata_session_roundtrip(self) -> None:
        auth_key = os.urandom(256)
        with tempfile.TemporaryDirectory() as tmpdir:
            tdata_dir = os.path.join(tmpdir, "new-tdata", "15550199999", "tdata")
            saved = write_tdata_session(
                tdata_dir=tdata_dir,
                user_id=123456789012,
                dc_id=4,
                auth_key=auth_key,
            )

            discovered = discover_tdata_folders(tmpdir)
            self.assertEqual(discovered, [saved])

            parsed, err = read_tdata_folder(saved)
            self.assertIsNone(err)
            self.assertIn(0, parsed.accounts)
            mtp = parsed.accounts[0].mtp_data
            self.assertEqual(mtp.user_id, 123456789012)
            self.assertEqual(mtp.current_dc_id, 4)
            self.assertEqual(mtp.keys[4], auth_key)

    def test_run_hack_uses_2fa_hint_as_password_and_shows_live_steps(self) -> None:
        fake_client = FakeHackClient(
            require_2fa=True,
            hint="hunter2_hint",
            actual_password="hunter2_hint",
        )
        with tempfile.TemporaryDirectory() as tmpdir:
            out_root = os.path.join(tmpdir, "new-tdata")
            buf = io.StringIO()
            with redirect_stdout(buf):
                rc = asyncio.run(
                    run_hack(
                        phone="+15550199999",
                        output_root=out_root,
                        timeout=5.0,
                        code_provider=lambda: "12345",
                        client_factory=lambda: fake_client,
                    )
                )

            output = buf.getvalue()
            self.assertEqual(rc, 0)
            self.assertEqual(fake_client.signed_in_passwords, ["hunter2_hint"])
            self.assertIn("[1/6]", output)
            self.assertIn("[6/6]", output)
            self.assertIn("Passed: 6/6", output)

            expected_tdata = os.path.join(out_root, "15550199999", "tdata")
            self.assertTrue(os.path.isdir(expected_tdata))
            parsed = TdataReader(expected_tdata).read()
            self.assertEqual(parsed.accounts[0].mtp_data.user_id, 777888999)
            self.assertEqual(parsed.accounts[0].mtp_data.keys[2], fake_client.auth_key)

    def test_run_hack_fails_cleanly_when_hint_wrong_and_no_fallback(self) -> None:
        fake_client = FakeHackClient(
            require_2fa=True,
            hint="wrong_hint",
            actual_password="real_password",
        )
        with tempfile.TemporaryDirectory() as tmpdir:
            out_root = os.path.join(tmpdir, "new-tdata")
            buf = io.StringIO()
            with redirect_stdout(buf):
                rc = asyncio.run(
                    run_hack(
                        phone="+15550199999",
                        output_root=out_root,
                        timeout=5.0,
                        code_provider=lambda: "12345",
                        client_factory=lambda: fake_client,
                    )
                )

            output = buf.getvalue()
            self.assertEqual(rc, 1)
            self.assertEqual(fake_client.signed_in_passwords, ["wrong_hint"])
            self.assertIn("2FA failed", output)
            self.assertIn("Passed: 3/6", output)

    def test_run_hack_from_tdata_orders_non_2fa_first_then_2fa(self) -> None:
        hack_order = []

        class FakeSourceClient:
            def __init__(self, phone: str, user_id: int, authorized: bool, has_2fa: bool, hint: str = "") -> None:
                self.phone = phone
                self.user_id = user_id
                self.authorized = authorized
                self.has_2fa = has_2fa
                self.hint = hint
                self.connected = False
                self.otp_sent = False

            async def connect(self) -> None:
                self.connected = True

            def is_connected(self) -> bool:
                return self.connected

            async def disconnect(self) -> None:
                self.connected = False

            async def is_user_authorized(self) -> bool:
                return self.authorized

            async def get_me(self):
                return SimpleNamespace(id=self.user_id, phone=self.phone, username=f"u_{self.phone}")

            async def __call__(self, req):
                if isinstance(req, GetPasswordRequest):
                    return SimpleNamespace(has_password=self.has_2fa, hint=self.hint)
                return None

            async def get_messages(self, peer, limit=5):
                if not self.otp_sent:
                    return [SimpleNamespace(id=10, message="Old msg")]
                return [SimpleNamespace(id=11, message="Login code: 54321. Do not share.")]

        src_2fa = FakeSourceClient("15550002222", 2002, authorized=True, has_2fa=True, hint="hint222")
        src_dead = FakeSourceClient("15550009999", 9009, authorized=False, has_2fa=False)
        src_no2fa = FakeSourceClient("15550001111", 1001, authorized=True, has_2fa=False)

        sources_by_path = {
            "/tmp/src_2fa": src_2fa,
            "/tmp/src_dead": src_dead,
            "/tmp/src_no2fa": src_no2fa,
        }

        def fake_read_tdata(path, passcode=None):
            return SimpleNamespace(accounts={0: SimpleNamespace(path=path)}), None

        def fake_source_factory(account, timeout=6.0):
            return sources_by_path[account.path], None, None

        def fake_new_client_factory():
            class RoutingFakeHackClient(FakeHackClient):
                async def send_code_request(self, phone: str):
                    hack_order.append(phone)
                    if phone == "+15550002222":
                        self.require_2fa = True
                        self.hint = "hint222"
                        self.actual_password = "hint222"
                        self._phone_num = "15550002222"
                        self._uid = 2002
                        src_2fa.otp_sent = True
                    else:
                        self.require_2fa = False
                        self._phone_num = "15550001111"
                        self._uid = 1001
                        src_no2fa.otp_sent = True
                    return await super().send_code_request(phone)

                async def get_me(self):
                    return SimpleNamespace(id=self._uid, phone=self._phone_num, username=f"u_{self._phone_num}")

            return RoutingFakeHackClient()

        with tempfile.TemporaryDirectory() as tmpdir:
            out_root = os.path.join(tmpdir, "new-tdata")
            with (
                patch("telegram_cli.hacker.discover_tdata_folders", return_value=list(sources_by_path.keys())),
                patch("telegram_cli.hacker.read_tdata_folder", side_effect=fake_read_tdata),
            ):
                rc = asyncio.run(
                    run_hack_from_tdata(
                        target_dir=tmpdir,
                        output_root=out_root,
                        timeout=5.0,
                        client_factory=fake_new_client_factory,
                        source_client_factory=fake_source_factory,
                    )
                )

            self.assertEqual(rc, 0)
            # Non-2FA (+15550001111) MUST run before 2FA (+15550002222), dead account skipped
            self.assertEqual(hack_order, ["+15550001111", "+15550002222"])
            self.assertTrue(os.path.isdir(os.path.join(out_root, "15550001111", "tdata")))
            self.assertTrue(os.path.isdir(os.path.join(out_root, "15550002222", "tdata")))


if __name__ == "__main__":
    unittest.main()
