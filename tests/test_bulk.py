"""Unit tests for the /bulk command and multithreaded bulk messenger."""

import asyncio
import threading
import time
import unittest
from types import SimpleNamespace
from unittest.mock import patch

from telethon.errors import (
    ChatWriteForbiddenError,
    FloodWaitError,
    UserAlreadyParticipantError,
    UserPrivacyRestrictedError,
)
from telethon.tl import types
from telethon.tl.functions.channels import GetFullChannelRequest, JoinChannelRequest
from telethon.tl.functions.messages import CheckChatInviteRequest, ImportChatInviteRequest

from telegram_cli.app import COMMANDS, build_arg_parser
from telegram_cli.bulker import (
    bulk_send_single_account,
    parse_bulk_targets,
    run_bulk,
)


class FakeClient:
    def __init__(self, fail_target: str = "", already_in: bool = False, channel_with_gc: bool = False) -> None:
        self.fail_target = fail_target
        self.already_in = already_in
        self.channel_with_gc = channel_with_gc
        self.sent_messages = []
        self.calls = []
        self.connected = True
        self.joined_gc = False

    async def connect(self) -> None:
        return None

    async def is_user_authorized(self) -> bool:
        return True

    async def get_me(self):
        return SimpleNamespace(id=999, phone="15550123", username="sender_bot")

    async def get_entity(self, target):
        if self.channel_with_gc and target == "hydrax001":
            return types.Channel(
                id=1001,
                title="Hydra Channel",
                photo=types.ChatPhotoEmpty(),
                date=None,
                broadcast=True,
                access_hash=111,
                username="hydrax001",
            )
        return target

    async def __call__(self, req):
        self.calls.append(req)
        if isinstance(req, ImportChatInviteRequest):
            if self.already_in:
                raise UserAlreadyParticipantError(request=req)
            return SimpleNamespace(chats=["invited_chat_entity"])
        if isinstance(req, CheckChatInviteRequest):
            return SimpleNamespace(chat="existing_chat_entity")
        if isinstance(req, GetFullChannelRequest):
            gc = types.Channel(
                id=2002,
                title="Hydra GC",
                photo=types.ChatPhotoEmpty(),
                date=None,
                broadcast=False,
                megagroup=True,
                access_hash=222,
                username="hydrax001_gc",
            )
            return SimpleNamespace(
                full_chat=SimpleNamespace(linked_chat_id=2002),
                chats=[gc],
            )
        if isinstance(req, JoinChannelRequest):
            self.joined_gc = True
            return True
        return True

    async def send_message(self, entity, message: str) -> None:
        if isinstance(entity, types.Channel) and entity.id == 2002 and not self.joined_gc:
            raise ChatWriteForbiddenError(request=None)
        if entity == self.fail_target:
            raise UserPrivacyRestrictedError(request=None)
        if entity == "flood_user":
            err = FloodWaitError(request=None, capture=42)
            raise err
        self.sent_messages.append((entity, message))

    def is_connected(self) -> bool:
        return self.connected

    async def disconnect(self) -> None:
        self.connected = False


class TestBulkCommand(unittest.TestCase):
    def test_cli_menu_and_parser(self) -> None:
        bulk_cmd = next(c for c in COMMANDS if c.name == "/bulk")
        self.assertTrue(bulk_cmd.ready)

        parser = build_arg_parser()
        args = parser.parse_args(
            ["bulk", "@user1, https://t.me/group1", "hello world", "--repeat", "250", "--workers", "16", "--timeout", "12"]
        )
        self.assertEqual(args.subcommand, "bulk")
        self.assertEqual(args.recipient, "@user1, https://t.me/group1")
        self.assertEqual(args.message, "hello world")
        self.assertEqual(args.repeat, 250)
        self.assertEqual(args.workers, 16)
        self.assertEqual(args.timeout, 12.0)

    def test_parse_bulk_targets(self) -> None:
        targets = parse_bulk_targets("@alice, https://t.me/mygroup @alice t.me/+SecretHash123")
        self.assertEqual(
            targets,
            [
                ("public", "alice"),
                ("public", "mygroup"),
                ("invite", "SecretHash123"),
            ],
        )

        with self.assertRaises(ValueError):
            parse_bulk_targets("   ")

    def test_bulk_send_single_account_public_and_invite(self) -> None:
        fake_client = FakeClient(fail_target="private_user", already_in=True)
        account = SimpleNamespace()
        targets = [
            ("public", "alice"),
            ("public", "private_user"),
            ("invite", "InviteHash"),
        ]

        results = asyncio.run(
            bulk_send_single_account(
                index=0,
                account=account,
                targets=targets,
                message="hey there",
                timeout=5.0,
                client_factory=lambda acc, timeout=5.0: (fake_client, None, None),
            )
        )

        self.assertEqual([r["status"] for r in results], ["SENT", "PRIVACY", "SENT"])
        self.assertEqual(
            fake_client.sent_messages,
            [("alice", "hey there"), ("existing_chat_entity", "hey there")],
        )
        self.assertTrue(any(isinstance(c, ImportChatInviteRequest) for c in fake_client.calls))
        self.assertTrue(any(isinstance(c, CheckChatInviteRequest) for c in fake_client.calls))

    def test_run_bulk_multithreaded(self) -> None:
        seen_threads = set()
        lock = threading.Lock()

        def fake_read_tdata(path, passcode=None):
            with lock:
                seen_threads.add(threading.get_ident())
            time.sleep(0.02)
            return SimpleNamespace(accounts={0: SimpleNamespace(path=path)}), None

        def fake_client_factory(account, timeout=8.0):
            return FakeClient(), None, None

        folders = [f"/tmp/fake_tdata_{i}" for i in range(6)]
        with (
            patch("telegram_cli.bulker.discover_tdata_folders", return_value=folders),
            patch("telegram_cli.bulker.read_tdata_folder", side_effect=fake_read_tdata),
            patch("telegram_cli.bulker.build_account_client", side_effect=fake_client_factory),
        ):
            rc = run_bulk(
                raw_targets="@target_group",
                message="gm",
                target_dir="/tmp",
                workers=4,
                timeout=5.0,
            )

        self.assertEqual(rc, 0)
        self.assertGreater(len(seen_threads), 1)

    def test_repeat_count_and_limits(self) -> None:
        fake_client = FakeClient()
        account = SimpleNamespace()
        results = asyncio.run(
            bulk_send_single_account(
                index=0,
                account=account,
                targets=[("public", "alice")],
                message="ping",
                timeout=5.0,
                repeat=5,
                client_factory=lambda acc, timeout=5.0: (fake_client, None, None),
            )
        )
        self.assertEqual(len(results), 1)
        self.assertEqual(results[0]["status"], "SENT")
        self.assertEqual(results[0]["sent_count"], 5)
        self.assertEqual(results[0]["failed_count"], 0)
        self.assertEqual(results[0]["details"], "Sent 5/5")
        self.assertEqual(len(fake_client.sent_messages), 5)

        self.assertEqual(run_bulk("@alice", "ping", repeat=0), 1)
        self.assertEqual(run_bulk("@alice", "ping", repeat=10_001), 1)

    def test_channel_auto_detects_linked_gc(self) -> None:
        fake_client = FakeClient(channel_with_gc=True)
        account = SimpleNamespace()
        results = asyncio.run(
            bulk_send_single_account(
                index=0,
                account=account,
                targets=[("public", "hydrax001")],
                message="hello gc",
                timeout=5.0,
                repeat=2,
                client_factory=lambda acc, timeout=5.0: (fake_client, None, None),
            )
        )
        self.assertEqual(len(results), 1)
        self.assertEqual(results[0]["status"], "SENT")
        self.assertEqual(results[0]["target"], "@hydrax001->@hydrax001_gc")
        self.assertEqual(results[0]["sent_count"], 2)
        self.assertTrue(fake_client.joined_gc)
        self.assertTrue(any(isinstance(c, GetFullChannelRequest) for c in fake_client.calls))
        self.assertEqual(len(fake_client.sent_messages), 2)
        self.assertEqual(fake_client.sent_messages[0][0].id, 2002)

    def test_run_bulk_auto_selects_working_accounts(self) -> None:
        clients_by_path = {}

        def fake_read_tdata(path, passcode=None):
            return SimpleNamespace(accounts={0: SimpleNamespace(path=path)}), None

        def fake_client_factory(account, timeout=8.0):
            if account.path.endswith("_0"):
                # Fails on first run (e.g. privacy/banned/unauthorized)
                client = FakeClient(fail_target="target_group")
            else:
                client = FakeClient()
            clients_by_path.setdefault(account.path, []).append(client)
            return client, None, None

        folders = ["/tmp/fake_tdata_0", "/tmp/fake_tdata_1", "/tmp/fake_tdata_2"]
        with (
            patch("telegram_cli.bulker.discover_tdata_folders", return_value=folders),
            patch("telegram_cli.bulker.read_tdata_folder", side_effect=fake_read_tdata),
            patch("telegram_cli.bulker.build_account_client", side_effect=fake_client_factory),
        ):
            rc = run_bulk(
                raw_targets="@target_group",
                message="gm",
                target_dir="/tmp",
                workers=3,
                timeout=5.0,
                repeat=5,
            )

        self.assertEqual(rc, 0)
        # Failed account (_0) was only called in Phase 1 (1 client), never in Phase 2
        self.assertEqual(len(clients_by_path["/tmp/fake_tdata_0"]), 1)
        # Working accounts (_1 and _2) ran in Phase 1 (1 send) and Phase 2 (4 sends)
        for p in ("/tmp/fake_tdata_1", "/tmp/fake_tdata_2"):
            self.assertEqual(len(clients_by_path[p]), 2)
            total_sent = sum(len(c.sent_messages) for c in clients_by_path[p])
            self.assertEqual(total_sent, 5)


if __name__ == "__main__":
    unittest.main()
