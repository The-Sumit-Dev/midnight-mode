"""Unit tests for check_tdata verification, error classification, and concurrency."""

import asyncio
import os
from types import SimpleNamespace
from unittest.mock import patch

import pytest
from telethon.errors import (
    AuthKeyDuplicatedError,
    AuthKeyInvalidError,
    FloodWaitError,
    UserDeactivatedBanError,
)

from check_tdata import (
    _extract_account_key,
    _format_folder_table_rows,
    verify_single_account,
)


def _make_account(user_id: int = 12345, dc_id: int = 2, keys=None):
    if keys is None:
        keys = {dc_id: os.urandom(256)}
    return SimpleNamespace(
        mtp_data=SimpleNamespace(
            user_id=user_id,
            current_dc_id=dc_id,
            keys=keys,
        )
    )


class _FakeClient:
    def __init__(self, connect_side_effect=None, auth_ok=True, me=None):
        self._connect_side_effect = connect_side_effect
        self._auth_ok = auth_ok
        self._me = me
        self._connected = False

    async def connect(self):
        if self._connect_side_effect is not None:
            raise self._connect_side_effect
        self._connected = True

    def is_connected(self):
        return self._connected

    async def disconnect(self):
        self._connected = False

    async def is_user_authorized(self):
        return self._auth_ok

    async def get_me(self):
        return self._me

    async def __call__(self, req):
        req_name = type(req).__name__
        if req_name == "GetPasswordRequest":
            return SimpleNamespace(has_password=True)
        if req_name == "GetAuthorizationsRequest":
            return SimpleNamespace(authorizations=[SimpleNamespace()])
        return None


def test_extract_account_key_fallback_dc():
    key = os.urandom(256)
    acc = _make_account(dc_id=4, keys={2: key})
    dc_id, extracted, err_status, _ = _extract_account_key(acc)
    assert dc_id == 2
    assert extracted == key
    assert err_status is None


def test_verify_duplicated_auth_key():
    acc = _make_account()
    fake = _FakeClient(connect_side_effect=AuthKeyDuplicatedError(request=None))

    with patch("check_tdata.build_account_client", return_value=(fake, None, None)):
        res = asyncio.run(verify_single_account(0, acc, timeout=1.0))

    assert res["status"] == "DUPLICATED"
    assert "duplicated" in res["details"].lower()


def test_verify_invalid_key_and_banned():
    acc = _make_account()

    with patch(
        "check_tdata.build_account_client",
        return_value=(_FakeClient(connect_side_effect=AuthKeyInvalidError(request=None)), None, None),
    ):
        res_invalid = asyncio.run(verify_single_account(0, acc, timeout=1.0))
    assert res_invalid["status"] == "INVALID_KEY"

    with patch(
        "check_tdata.build_account_client",
        return_value=(_FakeClient(connect_side_effect=UserDeactivatedBanError(request=None)), None, None),
    ):
        res_banned = asyncio.run(verify_single_account(0, acc, timeout=1.0))
    assert res_banned["status"] == "BANNED"


def test_verify_flood_wait_long():
    acc = _make_account()
    err = FloodWaitError(request=None, capture=45)
    with patch(
        "check_tdata.build_account_client",
        return_value=(_FakeClient(connect_side_effect=err), None, None),
    ):
        res = asyncio.run(verify_single_account(0, acc, timeout=1.0))
    assert res["status"] == "FLOOD_WAIT"
    assert "45s" in res["details"]


def test_verify_retries_transient_timeout_and_succeeds():
    acc = _make_account()
    me = SimpleNamespace(
        id=999,
        first_name="Test",
        last_name="User",
        username="testuser",
        phone="1234567890",
        premium=False,
        restricted=False,
    )
    clients = [
        (_FakeClient(connect_side_effect=asyncio.TimeoutError()), None, None),
        (_FakeClient(auth_ok=True, me=me), None, None),
    ]

    async def fake_spam(*args, **kwargs):
        return "Clean", "No limits"

    with patch("check_tdata.build_account_client", side_effect=clients), patch(
        "check_tdata.check_spam_status", side_effect=fake_spam
    ):
        res = asyncio.run(verify_single_account(0, acc, timeout=1.0))

    assert res["status"] == "ACTIVE"
    assert res["user_id"] == 999
    assert res["two_fa"] is True
    assert res["spam"] == "Clean"
    assert res["active_devices"] == 1


def test_table_counts_duplicated_and_banned_as_dead_not_error(capsys):
    folder = {
        "path": "/tmp/sample/tdata",
        "success": True,
        "error": None,
        "accounts": [
            {"status": "ACTIVE", "phone": "123", "username": "u", "first_name": "A", "last_name": "", "two_fa": True, "premium": False, "spam": "Clean"},
            {"status": "DUPLICATED"},
            {"status": "INVALID_KEY"},
            {"status": "BANNED"},
            {"status": "FLOOD_WAIT"},
        ],
    }
    next_idx, active_inc, dead_inc, error_inc = _format_folder_table_rows(folder, 1)
    assert next_idx == 6
    assert active_inc == 1
    assert dead_inc == 4
    assert error_inc == 0
