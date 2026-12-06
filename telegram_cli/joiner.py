"""Bulk channel/group joiner using decrypted Telegram Desktop (tdata) sessions."""

import asyncio
import os
import re
from typing import Dict, Any, Optional, Tuple
from urllib.parse import urlparse

from telethon.errors import (
    AuthKeyUnregisteredError,
    ChannelPrivateError,
    ChannelsTooMuchError,
    FloodWaitError,
    InviteHashExpiredError,
    InviteHashInvalidError,
    SessionPasswordNeededError,
    SessionRevokedError,
    UserAlreadyParticipantError,
    UserDeactivatedError,
    UsernameInvalidError,
    UsernameNotOccupiedError,
)
from telethon.tl.functions.channels import JoinChannelRequest
from telethon.tl.functions.messages import ImportChatInviteRequest

from check_tdata import (
    _truncate,
    build_account_client,
    discover_tdata_folders,
    read_tdata_folder,
)

USERNAME_RE = re.compile(r"^[A-Za-z0-9_]{3,64}$")


def parse_join_target(raw_link: str) -> Tuple[str, str]:
    """
    Parse a Telegram channel/group link or username into ('invite'|'public', value).
    Raises ValueError for empty or unrecognized inputs.
    """
    text = (raw_link or "").strip()
    if not text:
        raise ValueError("Channel link cannot be empty.")

    if text.startswith("+") and len(text) > 1:
        return "invite", text[1:].split("?")[0].strip("/")

    if text.startswith("@"):
        uname = text[1:].split("/")[0].split("?")[0]
        if not USERNAME_RE.match(uname):
            raise ValueError(f"Invalid username: {raw_link}")
        return "public", uname

    # Add scheme if user pasted t.me/... without https://
    if text.startswith(("t.me/", "telegram.me/", "telegram.dog/")):
        text = "https://" + text

    if "://" in text:
        parsed = urlparse(text)
        host = parsed.netloc.lower()
        if host not in ("t.me", "www.t.me", "telegram.me", "www.telegram.me", "telegram.dog"):
            raise ValueError(f"Unsupported link host: {parsed.netloc}")
        parts = [p for p in parsed.path.split("/") if p]
        if not parts:
            raise ValueError(f"Missing channel or invite path in link: {raw_link}")
        if parts[0].startswith("+") and len(parts[0]) > 1:
            return "invite", parts[0][1:]
        if parts[0] == "joinchat" and len(parts) >= 2:
            return "invite", parts[1]
        uname = parts[0].lstrip("@")
        if not USERNAME_RE.match(uname):
            raise ValueError(f"Invalid channel username in link: {raw_link}")
        return "public", uname

    if USERNAME_RE.match(text):
        return "public", text

    raise ValueError(f"Unrecognized Telegram channel link or username: {raw_link}")


async def join_single_account(
    index: int,
    account,
    target_type: str,
    target_value: str,
    timeout: float = 6.0,
) -> Dict[str, Any]:
    """Connect an account from tdata and join the specified Telegram channel/group."""
    res: Dict[str, Any] = {
        "account_index": index,
        "status": "UNKNOWN",
        "phone": "-",
        "username": "-",
        "details": "",
    }

    client, err_status, err_details = build_account_client(account, timeout=timeout)
    if client is None:
        res["status"] = err_status or "ERROR"
        res["details"] = err_details or "Invalid session"
        return res

    try:
        await asyncio.wait_for(client.connect(), timeout=timeout)
        is_auth = await asyncio.wait_for(client.is_user_authorized(), timeout=timeout)
        if not is_auth:
            res["status"] = "UNAUTHORIZED"
            res["details"] = "Session expired or logged out"
            return res

        me = await asyncio.wait_for(client.get_me(), timeout=timeout)
        res["phone"] = f"+{me.phone}" if getattr(me, "phone", None) else f"ID:{me.id}"
        res["username"] = f"@{me.username}" if getattr(me, "username", None) else "-"

        if target_type == "invite":
            await asyncio.wait_for(client(ImportChatInviteRequest(target_value)), timeout=timeout)
        else:
            await asyncio.wait_for(client(JoinChannelRequest(target_value)), timeout=timeout)

        res["status"] = "JOINED"
        res["details"] = "Joined successfully"

    except UserAlreadyParticipantError:
        res["status"] = "ALREADY_IN"
        res["details"] = "Already a member"
    except FloodWaitError as e:
        res["status"] = "FLOOD_WAIT"
        res["details"] = f"Wait {e.seconds}s"
    except (InviteHashExpiredError, InviteHashInvalidError, UsernameInvalidError, UsernameNotOccupiedError):
        res["status"] = "INVALID_LINK"
        res["details"] = "Invalid or expired channel link"
    except ChannelsTooMuchError:
        res["status"] = "LIMIT_REACHED"
        res["details"] = "Account joined too many channels"
    except ChannelPrivateError:
        res["status"] = "PRIVATE"
        res["details"] = "Channel is private or account is banned from it"
    except (asyncio.TimeoutError, TimeoutError):
        res["status"] = "TIMEOUT"
        res["details"] = "Connection timed out"
    except UserDeactivatedError:
        res["status"] = "BANNED"
        res["details"] = "Account banned/deleted"
    except (AuthKeyUnregisteredError, SessionRevokedError):
        res["status"] = "REVOKED"
        res["details"] = "Session revoked"
    except SessionPasswordNeededError:
        res["status"] = "2FA_LOCKED"
        res["details"] = "2FA password required"
    except OSError as e:
        res["status"] = "NETWORK_ERROR"
        res["details"] = f"Network failed: {e}"
    except Exception as e:
        res["status"] = "ERROR"
        res["details"] = str(e)
    finally:
        try:
            if client.is_connected():
                await client.disconnect()
        except Exception:
            pass

    return res


async def run_join(
    raw_link: str,
    target_dir: str = ".",
    timeout: float = 6.0,
    passcode: Optional[str] = None,
) -> int:
    """Discover all workspace tdata accounts, join the given channel/group, and print a short summary."""
    try:
        target_type, target_value = parse_join_target(raw_link)
    except ValueError as e:
        print(f"❌ {e}")
        return 1

    search_root = os.path.abspath(target_dir)
    tdata_folders = discover_tdata_folders(search_root)
    if not tdata_folders:
        print("❌ No tdata folders found in workspace.")
        return 1

    kind_label = "private invite" if target_type == "invite" else f"@{target_value}"
    print(f"\n🔍 Found {len(tdata_folders)} tdata folder(s). Joining: {kind_label}\n")

    table_w = 104
    print("=" * table_w)
    print(f"{'#':<3} | {'STATUS':<14} | {'PHONE / ID':<16} | {'USERNAME':<17} | {'DETAILS':<22} | PATH")
    print("-" * table_w, flush=True)

    row_idx = 1
    joined_count = 0
    already_count = 0
    failed_count = 0

    for path in tdata_folders:
        rel_path = os.path.relpath(path, search_root)
        disp_path = ("..." + rel_path[-22:]) if len(rel_path) > 25 else rel_path

        parsed, err = read_tdata_folder(path, passcode=passcode)
        if parsed is None:
            failed_count += 1
            print(
                f"{row_idx:<3} | \033[91m{'FAILED':<14}\033[0m | {'-':<16} | {'-':<17} | "
                f"{_truncate(err or 'Read error', 22):<22} | {disp_path}",
                flush=True,
            )
            row_idx += 1
            continue

        for acc_idx, account in parsed.accounts.items():
            res = await join_single_account(acc_idx, account, target_type, target_value, timeout=timeout)
            status = res["status"]

            if status == "JOINED":
                joined_count += 1
                color = "\033[92m"
            elif status == "ALREADY_IN":
                already_count += 1
                color = "\033[96m"
            elif status in ("TIMEOUT", "FLOOD_WAIT", "UNAUTHENTICATED", "UNAUTHORIZED"):
                failed_count += 1
                color = "\033[93m"
            else:
                failed_count += 1
                color = "\033[91m"

            print(
                f"{row_idx:<3} | {color}{status:<14}\033[0m | {_truncate(res['phone'], 16):<16} | "
                f"{_truncate(res['username'], 17):<17} | {_truncate(res['details'], 22):<22} | {disp_path}",
                flush=True,
            )
            row_idx += 1
            await asyncio.sleep(0.05)

    total_accounts = joined_count + already_count + failed_count
    print("=" * table_w)
    print(
        f"📊 JOIN SUMMARY: Total: {total_accounts} | \033[92mJoined: {joined_count}\033[0m | "
        f"\033[96mAlready In: {already_count}\033[0m | \033[91mFailed: {failed_count}\033[0m"
    )
    print("=" * table_w + "\n", flush=True)
    return 0
