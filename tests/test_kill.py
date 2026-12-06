"""Unit tests for the /kill command and tdata session termination."""

import asyncio
import io
import os
import tempfile
import unittest
from contextlib import redirect_stdout
from types import SimpleNamespace
from unittest.mock import patch

from telethon.errors import SessionRevokedError, UserDeactivatedError
from telethon.tl.functions.account import GetPasswordRequest

from telegram_cli.app import COMMANDS, build_arg_parser, handle_kill_interactive
from telegram_cli.hacker import write_tdata_session
from telegram_cli.killer import (
    find_tdata_folders_by_root,
    kill_single_account,
    run_kill,
)


class FakeKillClient:
    def __init__(
        self,
        authorized: bool = True,
        logout_ok: bool = True,
        has_2fa: bool = True,
        raise_on_auth: Exception | None = None,
        phone: str = "15550100001",
        username: str = "kill_test_user",
    ) -> None:
        self.authorized = authorized
        self.logout_ok = logout_ok
        self.has_2fa = has_2fa
        self.raise_on_auth = raise_on_auth
        self.phone = phone
        self.username = username
        self.connected = False
        self.logged_out_called = False

    async def connect(self) -> None:
        self.connected = True

    def is_connected(self) -> bool:
        return self.connected

    async def disconnect(self) -> None:
        self.connected = False

    async def is_user_authorized(self) -> bool:
        if self.raise_on_auth is not None:
            raise self.raise_on_auth
        return self.authorized

    async def get_me(self):
        return SimpleNamespace(id=101010, phone=self.phone, username=self.username)

    async def __call__(self, req):
        if isinstance(req, GetPasswordRequest):
            return SimpleNamespace(has_password=self.has_2fa)
        return None

    async def log_out(self) -> bool:
        self.logged_out_called = True
        self.connected = False
        return self.logout_ok


class TestKillCommand(unittest.TestCase):
    def test_cli_menu_and_parser(self) -> None:
        kill_cmd = next(c for c in COMMANDS if c.name == "/kill")
        self.assertTrue(kill_cmd.ready)

        parser = build_arg_parser()
        args = parser.parse_args(["kill", "new-tdata", "--timeout", "10", "--delete-local"])
        self.assertEqual(args.subcommand, "kill")
        self.assertEqual(args.target, "new-tdata")
        self.assertEqual(args.timeout, 10.0)
        self.assertEqual(args.twofa_filter, "2fa-on")
        self.assertIsNone(args.limit)
        self.assertTrue(args.delete_local)

        args_off = parser.parse_args(["kill", "new-tdata", "--2fa", "2fa-off", "--limit", "3"])
        self.assertEqual(args_off.twofa_filter, "2fa-off")
        self.assertEqual(args_off.limit, 3)

        args_all = parser.parse_args(["kill", "new-tdata", "--2fa", "all"])
        self.assertEqual(args_all.twofa_filter, "all")

        args_no_target = parser.parse_args(["kill"])
        self.assertEqual(args_no_target.subcommand, "kill")
        self.assertIsNone(args_no_target.target)

    def test_find_tdata_folders_by_root(self) -> None:
        with tempfile.TemporaryDirectory() as tmpdir:
            write_tdata_session(os.path.join(tmpdir, "folder_a", "acc1", "tdata"), 1001, 2, os.urandom(256))
            write_tdata_session(os.path.join(tmpdir, "folder_a", "acc2", "tdata"), 1002, 2, os.urandom(256))
            write_tdata_session(os.path.join(tmpdir, "folder_b", "acc3", "tdata"), 1003, 2, os.urandom(256))

            grouped = find_tdata_folders_by_root(tmpdir)
            self.assertEqual(grouped, [("folder_a", 2), ("folder_b", 1), (".", 3)])

    def test_kill_single_account_statuses(self) -> None:
        fake_acc = SimpleNamespace()

        c_ok = FakeKillClient(authorized=True, logout_ok=True)
        with patch("telegram_cli.killer.build_account_client", return_value=(c_ok, None, None)):
            res = asyncio.run(kill_single_account(0, fake_acc, timeout=3.0))
        self.assertEqual(res["status"], "KILLED")
        self.assertTrue(c_ok.logged_out_called)
        self.assertEqual(res["phone"], "+15550100001")

        c_unauth = FakeKillClient(authorized=False)
        with patch("telegram_cli.killer.build_account_client", return_value=(c_unauth, None, None)):
            res = asyncio.run(kill_single_account(0, fake_acc, timeout=3.0))
        self.assertEqual(res["status"], "ALREADY_DEAD")
        self.assertFalse(c_unauth.logged_out_called)

        c_revoked = FakeKillClient(raise_on_auth=SessionRevokedError(request=None))
        with patch("telegram_cli.killer.build_account_client", return_value=(c_revoked, None, None)):
            res = asyncio.run(kill_single_account(0, fake_acc, timeout=3.0))
        self.assertEqual(res["status"], "ALREADY_DEAD")

        c_banned = FakeKillClient(raise_on_auth=UserDeactivatedError(request=None))
        with patch("telegram_cli.killer.build_account_client", return_value=(c_banned, None, None)):
            res = asyncio.run(kill_single_account(0, fake_acc, timeout=3.0))
        self.assertEqual(res["status"], "BANNED")

    def test_run_kill_kills_all_sessions_in_folder_and_optional_delete(self) -> None:
        with tempfile.TemporaryDirectory() as tmpdir:
            t1 = write_tdata_session(os.path.join(tmpdir, "batch1", "a1", "tdata"), 2001, 2, os.urandom(256))
            t2 = write_tdata_session(os.path.join(tmpdir, "batch1", "a2", "tdata"), 2002, 2, os.urandom(256))
            t_other = write_tdata_session(os.path.join(tmpdir, "batch2", "a3", "tdata"), 2003, 2, os.urandom(256))

            clients = [FakeKillClient(phone="111"), FakeKillClient(phone="222")]
            idx = 0

            def _make_client(_account, timeout=6.0):
                nonlocal idx
                c = clients[idx]
                idx += 1
                return c, None, None

            buf = io.StringIO()
            with patch("telegram_cli.killer.build_account_client", side_effect=_make_client):
                with redirect_stdout(buf):
                    rc = asyncio.run(
                        run_kill(
                            target_dir=os.path.join(tmpdir, "batch1"),
                            timeout=3.0,
                            delete_local=True,
                        )
                    )

            self.assertEqual(rc, 0)
            self.assertTrue(all(c.logged_out_called for c in clients))
            self.assertFalse(os.path.exists(t1))
            self.assertFalse(os.path.exists(t2))
            self.assertTrue(os.path.exists(t_other))
            out = buf.getvalue()
            self.assertIn("KILLED", out)
            self.assertIn("Killed: 2", out)

    def test_kill_single_account_2fa_filters(self) -> None:
        fake_acc = SimpleNamespace()

        c_2fa_on = FakeKillClient(authorized=True, has_2fa=True)
        with patch("telegram_cli.killer.build_account_client", return_value=(c_2fa_on, None, None)):
            res = asyncio.run(kill_single_account(0, fake_acc, timeout=3.0, twofa_filter="2fa-on"))
        self.assertEqual(res["status"], "KILLED")
        self.assertTrue(c_2fa_on.logged_out_called)

        c_2fa_off_skipped = FakeKillClient(authorized=True, has_2fa=False)
        with patch("telegram_cli.killer.build_account_client", return_value=(c_2fa_off_skipped, None, None)):
            res = asyncio.run(kill_single_account(0, fake_acc, timeout=3.0, twofa_filter="2fa-on"))
        self.assertEqual(res["status"], "SKIPPED")
        self.assertFalse(c_2fa_off_skipped.logged_out_called)

        c_2fa_off_killed = FakeKillClient(authorized=True, has_2fa=False)
        with patch("telegram_cli.killer.build_account_client", return_value=(c_2fa_off_killed, None, None)):
            res = asyncio.run(kill_single_account(0, fake_acc, timeout=3.0, twofa_filter="2fa-off"))
        self.assertEqual(res["status"], "KILLED")
        self.assertTrue(c_2fa_off_killed.logged_out_called)

        c_2fa_on_skipped = FakeKillClient(authorized=True, has_2fa=True)
        with patch("telegram_cli.killer.build_account_client", return_value=(c_2fa_on_skipped, None, None)):
            res = asyncio.run(kill_single_account(0, fake_acc, timeout=3.0, twofa_filter="2fa-off"))
        self.assertEqual(res["status"], "SKIPPED")
        self.assertFalse(c_2fa_on_skipped.logged_out_called)

        c_all_no_2fa = FakeKillClient(authorized=True, has_2fa=False)
        with patch("telegram_cli.killer.build_account_client", return_value=(c_all_no_2fa, None, None)):
            res = asyncio.run(kill_single_account(0, fake_acc, timeout=3.0, twofa_filter="all"))
        self.assertEqual(res["status"], "KILLED")
        self.assertTrue(c_all_no_2fa.logged_out_called)

    def test_run_kill_respects_limit(self) -> None:
        with tempfile.TemporaryDirectory() as tmpdir:
            write_tdata_session(os.path.join(tmpdir, "batch", "a1", "tdata"), 2101, 2, os.urandom(256))
            write_tdata_session(os.path.join(tmpdir, "batch", "a2", "tdata"), 2102, 2, os.urandom(256))
            write_tdata_session(os.path.join(tmpdir, "batch", "a3", "tdata"), 2103, 2, os.urandom(256))

            clients = [
                FakeKillClient(phone="111", has_2fa=True),
                FakeKillClient(phone="222", has_2fa=True),
                FakeKillClient(phone="333", has_2fa=True),
            ]
            idx = 0

            def _make_client(_account, timeout=6.0):
                nonlocal idx
                c = clients[idx]
                idx += 1
                return c, None, None

            buf = io.StringIO()
            with patch("telegram_cli.killer.build_account_client", side_effect=_make_client):
                with redirect_stdout(buf):
                    rc = asyncio.run(
                        run_kill(
                            target_dir=os.path.join(tmpdir, "batch"),
                            timeout=3.0,
                            twofa_filter="2fa-on",
                            limit=2,
                        )
                    )

            self.assertEqual(rc, 0)
            self.assertEqual(sum(1 for c in clients if c.logged_out_called), 2)
            self.assertIn("Killed: 2", buf.getvalue())

    def test_handle_kill_interactive_chooses_folder_and_runs(self) -> None:
        with tempfile.TemporaryDirectory() as tmpdir:
            write_tdata_session(os.path.join(tmpdir, "my_sessions", "s1", "tdata"), 3001, 2, os.urandom(256))
            called_with = {}

            async def _fake_run_kill(
                target_dir,
                timeout=6.0,
                passcode=None,
                delete_local=False,
                twofa_filter="2fa-on",
                limit=None,
            ):
                called_with["target_dir"] = target_dir
                called_with["delete_local"] = delete_local
                called_with["twofa_filter"] = twofa_filter
                called_with["limit"] = limit
                return 0

            with patch("os.getcwd", return_value=tmpdir):
                with patch("telegram_cli.app.prompt_value", side_effect=["1", "2"]):
                    with patch("telegram_cli.app.select_option_interactive", return_value=0) as mock_sel:
                        with patch("telegram_cli.app.prompt_yes_no", side_effect=[True, False]):
                            with patch("telegram_cli.app.run_kill", side_effect=_fake_run_kill):
                                with patch("telegram_cli.app.wait_for_return"):
                                    buf = io.StringIO()
                                    with redirect_stdout(buf):
                                        handle_kill_interactive()

            self.assertEqual(mock_sel.call_args.kwargs["default_index"], 0)
            self.assertEqual(called_with["target_dir"], os.path.join(tmpdir, "my_sessions"))
            self.assertEqual(called_with["twofa_filter"], "2fa-on")
            self.assertEqual(called_with["limit"], 2)
            self.assertFalse(called_with["delete_local"])
