"""Kill (log out) Telegram sessions from decrypted tdata folders."""

import asyncio
import os
import shutil
from typing import Any, Dict, List, Optional, Tuple

from telethon.errors import (
    AuthKeyUnregisteredError,
    FloodWaitError,
    SessionPasswordNeededError,
    SessionRevokedError,
    UserDeactivatedError,
)
from telethon.tl.functions.account import GetPasswordRequest

from check_tdata import (
    _truncate,
    build_account_client,
    discover_tdata_folders,
    read_tdata_folder,
)

VALID_2FA_FILTERS = ("2fa-on", "2fa-off", "all")


def find_tdata_folders_by_root(workspace_root: str) -> List[Tuple[str, int]]:
    """
    Group discovered tdata folders by top-level directory under workspace_root.
    Returns a sorted list of (relative_folder, tdata_count) pairs.
    """
    root = os.path.abspath(workspace_root)
    tdata_folders = discover_tdata_folders(root)
    if not tdata_folders:
        return []

    counts: Dict[str, int] = {}
    for path in tdata_folders:
        rel = os.path.relpath(path, root)
        if rel == ".":
            top = "."
        else:
            top = rel.split(os.sep)[0]
        counts[top] = counts.get(top, 0) + 1

    items = sorted(counts.items(), key=lambda kv: (kv[0] == ".", kv[0]))
    if len(items) > 1 and "." not in counts:
        items.append((".", len(tdata_folders)))
    return items


async def kill_single_account(
    index: int,
    account: Any,
    timeout: float = 6.0,
    twofa_filter: str = "2fa-on",
) -> Dict[str, Any]:
    """Connect an account from tdata, optionally check 2FA, and terminate its session via log_out()."""
    if twofa_filter not in VALID_2FA_FILTERS:
        raise ValueError(f"Invalid 2FA filter '{twofa_filter}'. Choose from {VALID_2FA_FILTERS}.")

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
            res["status"] = "ALREADY_DEAD"
            res["details"] = "Already logged out or unauthorized"
            return res

        me = await asyncio.wait_for(client.get_me(), timeout=timeout)
        if me is not None:
            res["phone"] = f"+{me.phone}" if getattr(me, "phone", None) else f"ID:{me.id}"
            res["username"] = f"@{me.username}" if getattr(me, "username", None) else "-"

        if twofa_filter != "all":
            pw = await asyncio.wait_for(client(GetPasswordRequest()), timeout=timeout)
            has_2fa = bool(getattr(pw, "has_password", False))
            if twofa_filter == "2fa-on" and not has_2fa:
                res["status"] = "SKIPPED"
                res["details"] = "2FA is OFF (skipped)"
                return res
            if twofa_filter == "2fa-off" and has_2fa:
                res["status"] = "SKIPPED"
                res["details"] = "2FA is ON (skipped)"
                return res

        logged_out = await asyncio.wait_for(client.log_out(), timeout=timeout)
        if logged_out:
            res["status"] = "KILLED"
            res["details"] = "Session terminated (logged out)"
        else:
            res["status"] = "FAILED"
            res["details"] = "LogOut request failed"

    except FloodWaitError as e:
        res["status"] = "FLOOD_WAIT"
        res["details"] = f"Wait {e.seconds}s"
    except (asyncio.TimeoutError, TimeoutError):
        res["status"] = "TIMEOUT"
        res["details"] = "Connection timed out"
    except UserDeactivatedError:
        res["status"] = "BANNED"
        res["details"] = "Account banned/deleted"
    except (AuthKeyUnregisteredError, SessionRevokedError):
        res["status"] = "ALREADY_DEAD"
        res["details"] = "Session already revoked"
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


async def run_kill(
    target_dir: str = ".",
    timeout: float = 6.0,
    passcode: Optional[str] = None,
    delete_local: bool = False,
    twofa_filter: str = "2fa-on",
    limit: Optional[int] = None,
) -> int:
    """Discover all tdata accounts inside target_dir, filter by 2FA, log them out, and print a summary."""
    if twofa_filter not in VALID_2FA_FILTERS:
        print(f"❌ Invalid 2FA filter '{twofa_filter}'. Choose: {', '.join(VALID_2FA_FILTERS)}")
        return 1
    if limit is not None and limit < 1:
        print(f"❌ Invalid limit '{limit}'. Must be >= 1 or None (all).")
        return 1

    search_root = os.path.abspath(target_dir)
    if not os.path.isdir(search_root):
        print(f"❌ Folder does not exist: {search_root}")
        return 1

    tdata_folders = discover_tdata_folders(search_root)
    if not tdata_folders:
        print(f"❌ No tdata folders found in '{search_root}'.")
        return 1

    filter_label = {"2fa-on": "2FA ON only", "2fa-off": "2FA OFF only", "all": "All sessions"}[twofa_filter]
    limit_label = f"max {limit}" if limit is not None else "all"
    print(
        f"\n🔍 Found {len(tdata_folders)} tdata folder(s) in '{search_root}'. "
        f"Killing ({filter_label}, {limit_label})...\n"
    )

    table_w = 104
    print("=" * table_w)
    print(f"{'#':<3} | {'STATUS':<14} | {'PHONE / ID':<16} | {'USERNAME':<17} | {'DETAILS':<22} | PATH")
    print("-" * table_w, flush=True)

    row_idx = 1
    killed_count = 0
    skipped_count = 0
    dead_count = 0
    failed_count = 0

    for path in tdata_folders:
        if limit is not None and killed_count >= limit:
            break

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

        keep_local_folder = False
        for acc_idx, account in parsed.accounts.items():
            if limit is not None and killed_count >= limit:
                keep_local_folder = True
                break

            res = await kill_single_account(
                acc_idx,
                account,
                timeout=timeout,
                twofa_filter=twofa_filter,
            )
            status = res["status"]

            if status == "KILLED":
                killed_count += 1
                color = "\033[92m"
            elif status == "SKIPPED":
                skipped_count += 1
                keep_local_folder = True
                color = "\033[93m"
            elif status in ("ALREADY_DEAD", "BANNED", "UNAUTHENTICATED"):
                dead_count += 1
                color = "\033[96m"
            elif status in ("TIMEOUT", "FLOOD_WAIT"):
                failed_count += 1
                keep_local_folder = True
                color = "\033[93m"
            else:
                failed_count += 1
                keep_local_folder = True
                color = "\033[91m"

            print(
                f"{row_idx:<3} | {color}{status:<14}\033[0m | {_truncate(res['phone'], 16):<16} | "
                f"{_truncate(res['username'], 17):<17} | {_truncate(res['details'], 22):<22} | {disp_path}",
                flush=True,
            )
            row_idx += 1
            await asyncio.sleep(0.05)

        if delete_local and not keep_local_folder:
            shutil.rmtree(path, ignore_errors=True)

    total_accounts = killed_count + skipped_count + dead_count + failed_count
    print("=" * table_w)
    print(
        f"📊 KILL SUMMARY: Total: {total_accounts} | \033[92mKilled: {killed_count}\033[0m | "
        f"\033[93mSkipped: {skipped_count}\033[0m | \033[96mAlready Dead: {dead_count}\033[0m | "
        f"\033[91mFailed: {failed_count}\033[0m"
    )
    print("=" * table_w + "\n", flush=True)
    return 0
