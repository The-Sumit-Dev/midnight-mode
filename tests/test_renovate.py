"""Unit tests for the 10k profile dataset and /renovate command."""

import asyncio
import random
import re
import tempfile
import unittest
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import AsyncMock

from telethon.errors import UsernameOccupiedError
from telethon.tl import types
from telethon.tl.functions.account import UpdateProfileRequest, UpdateUsernameRequest
from telethon.tl.functions.photos import DeletePhotosRequest, UploadProfilePhotoRequest

from telegram_cli.app import COMMANDS, build_arg_parser
from telegram_cli.renovator import (
    DATA_DIR,
    ProfilePool,
    load_profile_pool,
    renovate_single_account,
)

USERNAME_RE = re.compile(r"^[a-z][a-z0-9_]{4,31}$")


class TestDatasetAndRenovate(unittest.TestCase):
    def test_10k_dataset_integrity(self) -> None:
        pool_mixed = load_profile_pool("mixed")
        self.assertEqual(len(pool_mixed.names), 10_000)
        self.assertEqual(len(pool_mixed.usernames), 10_000)
        self.assertEqual(len(pool_mixed.bios), 10_000)

        self.assertEqual(len(set(pool_mixed.names)), 10_000)
        self.assertEqual(len(set(pool_mixed.usernames)), 10_000)
        self.assertEqual(len(set(pool_mixed.bios)), 10_000)

        for first, last in pool_mixed.names:
            self.assertTrue(1 <= len(first) <= 64)
            self.assertLessEqual(len(last), 64)

        for uname in pool_mixed.usernames:
            self.assertRegex(uname, USERNAME_RE)
            self.assertNotIn("__", uname)
            self.assertFalse(uname.endswith("_"))

        for bio in pool_mixed.bios:
            self.assertTrue(1 <= len(bio) <= 70)

        pool_hacker = load_profile_pool("hacker")
        pool_anime = load_profile_pool("anime")
        self.assertEqual(len(pool_hacker.names), 5_000)
        self.assertEqual(len(pool_anime.names), 5_000)

    def test_cli_menu_and_parser(self) -> None:
        renovate_cmd = next(c for c in COMMANDS if c.name == "/renovate")
        self.assertTrue(renovate_cmd.ready)

        parser = build_arg_parser()
        args = parser.parse_args(["renovate", "--style", "hacker", "--no-bio", "--dry-run"])
        self.assertEqual(args.subcommand, "renovate")
        self.assertEqual(args.style, "hacker")
        self.assertTrue(args.no_bio)
        self.assertTrue(args.dry_run)
        self.assertFalse(args.no_name)

    def test_renovate_single_account_retries_occupied_username(self) -> None:
        with tempfile.TemporaryDirectory() as tmpdir:
            avatar_file = Path(tmpdir) / "avatar.png"
            avatar_file.write_bytes(b"\x89PNG\r\n\x1a\n" + b"\x00" * 100)

            pool = ProfilePool(
                names=[("Zero", "Kernel")],
                usernames=["taken_user_01", "free_hacker_02"],
                bios=["0x7F // silent moves"],
                avatars=[avatar_file],
            )

            called_requests = []

            class FakeClient:
                async def connect(self):
                    return None

                async def is_user_authorized(self):
                    return True

                async def get_me(self):
                    return SimpleNamespace(id=12345, phone="15550001", first_name="Old", last_name="", username="old_u")

                async def get_profile_photos(self, entity):
                    return [
                        types.Photo(
                            id=999,
                            access_hash=888,
                            file_reference=b"ref",
                            date=None,
                            sizes=[],
                            dc_id=2,
                        )
                    ]

                async def upload_file(self, path):
                    return f"uploaded:{path}"

                async def __call__(self, req):
                    called_requests.append(req)
                    if isinstance(req, UpdateUsernameRequest) and req.username == "taken_user_01":
                        raise UsernameOccupiedError(request=req)
                    return True

                def is_connected(self):
                    return True

                async def disconnect(self):
                    return None

            fake_client = FakeClient()
            account = SimpleNamespace(mtp_data=SimpleNamespace(user_id=12345, current_dc_id=2, keys={2: b"k"}))

            from unittest.mock import patch

            with patch("telegram_cli.renovator.build_account_client", return_value=(fake_client, None, None)):
                res = asyncio.run(
                    renovate_single_account(
                        0,
                        account,
                        pool,
                        random.Random(42),
                        timeout=4.0,
                    )
                )

            self.assertEqual(res["status"], "RENOVATED")
            self.assertEqual(res["new_name"], "Zero Kernel")
            self.assertEqual(res["new_username"], "@free_hacker_02")
            self.assertTrue(any(isinstance(r, UpdateProfileRequest) for r in called_requests))
            self.assertTrue(any(isinstance(r, UploadProfilePhotoRequest) for r in called_requests))
            self.assertTrue(any(isinstance(r, DeletePhotosRequest) for r in called_requests))


if __name__ == "__main__":
    unittest.main()
