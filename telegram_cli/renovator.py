"""Bulk Telegram profile renovator using decrypted tdata sessions and 10k hacker/anime pools."""

import asyncio
import os
import random
from dataclasses import dataclass
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple

from telethon.errors import (
    AboutTooLongError,
    AuthKeyUnregisteredError,
    FirstNameInvalidError,
    FloodWaitError,
    ImageProcessFailedError,
    PhotoInvalidDimensionsError,
    RPCError,
    SessionPasswordNeededError,
    SessionRevokedError,
    UserDeactivatedError,
    UsernameInvalidError,
    UsernameNotModifiedError,
    UsernameOccupiedError,
)
from telethon.tl.functions.account import UpdateProfileRequest, UpdateUsernameRequest
from telethon.tl.functions.photos import DeletePhotosRequest, UploadProfilePhotoRequest
from telethon.utils import get_input_photo

from check_tdata import (
    _truncate,
    build_account_client,
    discover_tdata_folders,
    read_tdata_folder,
)

DATA_DIR = Path(__file__).resolve().parent / "data"
AVATARS_DIR = DATA_DIR / "avatars"
VALID_STYLES = ("mixed", "hacker", "anime")
IMAGE_EXTS = {".jpg", ".jpeg", ".png"}


@dataclass(frozen=True)
class ProfilePool:
    """Loaded pools of hacker/anime names, usernames, bios, and non-AI avatar files."""

    names: List[Tuple[str, str]]
    usernames: List[str]
    bios: List[str]
    avatars: List[Path]


def _read_lines(path: Path) -> List[str]:
    if not path.is_file():
        return []
    return [line.strip() for line in path.read_text(encoding="utf-8").splitlines() if line.strip()]


def _filter_by_style(items: List[str], style: str) -> List[str]:
    if style == "hacker":
        return items[0::2]
    if style == "anime":
        return items[1::2]
    return items


def _parse_name_entry(raw: str) -> Tuple[str, str]:
    if "|" in raw:
        first, last = raw.split("|", 1)
        return first.strip()[:64] or "Zero", last.strip()[:64]
    return raw.strip()[:64] or "Zero", ""


def _collect_avatars(style: str) -> List[Path]:
    folders: List[Path] = []
    if style in ("mixed", "hacker"):
        folders.append(AVATARS_DIR / "hacker")
    if style in ("mixed", "anime"):
        folders.append(AVATARS_DIR / "anime")

    paths: List[Path] = []
    for folder in folders:
        if folder.is_dir():
            for p in sorted(folder.iterdir()):
                if p.is_file() and p.suffix.lower() in IMAGE_EXTS and p.stat().st_size > 0:
                    paths.append(p)
    return paths


def load_profile_pool(style: str = "mixed") -> ProfilePool:
    """Load the 10k names, usernames, bios, and local non-AI avatar images for the requested style."""
    norm_style = (style or "mixed").strip().lower()
    if norm_style not in VALID_STYLES:
        raise ValueError(f"Unsupported style '{style}'. Choose from: {', '.join(VALID_STYLES)}")

    raw_names = _filter_by_style(_read_lines(DATA_DIR / "names.txt"), norm_style)
    raw_usernames = _filter_by_style(_read_lines(DATA_DIR / "usernames.txt"), norm_style)
    raw_bios = _filter_by_style(_read_lines(DATA_DIR / "bios.txt"), norm_style)

    names = [_parse_name_entry(n) for n in raw_names]
    avatars = _collect_avatars(norm_style)

    return ProfilePool(
        names=names,
        usernames=raw_usernames,
        bios=raw_bios,
        avatars=avatars,
    )


async def _update_name_and_bio(
    client,
    first_name: Optional[str],
    last_name: Optional[str],
    bio: Optional[str],
    timeout: float,
) -> Tuple[bool, str]:
    try:
        await asyncio.wait_for(
            client(
                UpdateProfileRequest(
                    first_name=first_name,
                    last_name=last_name,
                    about=bio,
                )
            ),
            timeout=timeout,
        )
        return True, ""
    except AboutTooLongError:
        return False, "Bio too long"
    except FirstNameInvalidError:
        return False, "Invalid name"
    except FloodWaitError as e:
        return False, f"Profile wait {e.seconds}s"
    except RPCError as e:
        return False, f"Profile RPC: {e.__class__.__name__}"


async def _update_username_with_retry(
    client,
    usernames: List[str],
    rng: random.Random,
    timeout: float,
    max_attempts: int = 6,
) -> Tuple[bool, str, str]:
    """Try up to `max_attempts` usernames from the pool until an available one succeeds."""
    if not usernames:
        return False, "", "Empty username pool"

    tried = set()
    last_err = "Username failed"
    target_attempts = min(max_attempts, len(usernames))
    if len(usernames) <= target_attempts * 4:
        candidates = rng.sample(usernames, k=target_attempts)
    else:
        candidates = []
        draws = 0
        while len(candidates) < target_attempts and draws < target_attempts * 10:
            draws += 1
            cand = rng.choice(usernames)
            if cand not in tried:
                tried.add(cand)
                candidates.append(cand)

    for candidate in candidates:
        try:
            await asyncio.wait_for(client(UpdateUsernameRequest(candidate)), timeout=timeout)
            return True, f"@{candidate}", ""
        except (UsernameOccupiedError, UsernameInvalidError, UsernameNotModifiedError):
            last_err = "Username taken"
            continue
        except FloodWaitError as e:
            return False, "", f"User wait {e.seconds}s"
        except RPCError as e:
            # e.g., USERNAME_PURCHASE_AVAILABLE or account restriction
            last_err = e.__class__.__name__
            if "PURCHASE" in last_err.upper() or "OCCUPIED" in last_err.upper():
                continue
            return False, "", last_err

    return False, "", last_err


async def _update_avatar(client, avatar_path: Path, timeout: float) -> Tuple[bool, str]:
    try:
        old_photos = []
        try:
            old_photos = list(await asyncio.wait_for(client.get_profile_photos("me"), timeout=timeout))
        except Exception:
            old_photos = []

        uploaded = await asyncio.wait_for(client.upload_file(str(avatar_path)), timeout=max(timeout, 15.0))
        await asyncio.wait_for(client(UploadProfilePhotoRequest(file=uploaded)), timeout=max(timeout, 15.0))

        if old_photos:
            try:
                input_photos = [get_input_photo(p) for p in old_photos]
                await asyncio.wait_for(client(DeletePhotosRequest(id=input_photos)), timeout=timeout)
            except Exception:
                pass

        return True, ""
    except (PhotoInvalidDimensionsError, ImageProcessFailedError):
        return False, "Invalid avatar image"
    except FloodWaitError as e:
        return False, f"Photo wait {e.seconds}s"
    except RPCError as e:
        return False, f"Photo RPC: {e.__class__.__name__}"


async def renovate_single_account(
    index: int,
    account,
    pool: ProfilePool,
    rng: random.Random,
    *,
    update_name: bool = True,
    update_username: bool = True,
    update_bio: bool = True,
    update_avatar: bool = True,
    timeout: float = 8.0,
    dry_run: bool = False,
) -> Dict[str, Any]:
    """Connect an account from tdata and apply a fresh hacker/anime profile."""
    res: Dict[str, Any] = {
        "account_index": index,
        "status": "UNKNOWN",
        "phone": "-",
        "new_name": "-",
        "new_username": "-",
        "details": "",
    }

    first_name, last_name = rng.choice(pool.names) if pool.names else ("Zero", "Daemon")
    full_name = f"{first_name} {last_name}".strip()
    bio = rng.choice(pool.bios) if pool.bios else "root@void:~# silent moves"
    avatar_path = rng.choice(pool.avatars) if pool.avatars else None

    if dry_run:
        preview_user = f"@{rng.choice(pool.usernames)}" if (update_username and pool.usernames) else "-"
        res["status"] = "DRY_RUN"
        res["phone"] = f"ID:{account.mtp_data.user_id}"
        res["new_name"] = full_name if update_name else "-"
        res["new_username"] = preview_user
        parts = []
        if update_name:
            parts.append("name")
        if update_bio:
            parts.append("bio")
        if update_username:
            parts.append("user")
        if update_avatar and avatar_path:
            parts.append(avatar_path.name)
        res["details"] = ", ".join(parts) or "no-op"
        return res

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
        res["new_name"] = f"{me.first_name or ''} {me.last_name or ''}".strip() or "-"
        res["new_username"] = f"@{me.username}" if getattr(me, "username", None) else "-"

        requested = 0
        succeeded = 0
        done_tags: List[str] = []
        fail_tags: List[str] = []

        if update_name or update_bio:
            requested += 1
            ok, err = await _update_name_and_bio(
                client,
                first_name=first_name if update_name else None,
                last_name=last_name if update_name else None,
                bio=bio if update_bio else None,
                timeout=timeout,
            )
            if ok:
                succeeded += 1
                if update_name:
                    res["new_name"] = full_name
                    done_tags.append("name")
                if update_bio:
                    done_tags.append("bio")
            else:
                fail_tags.append(err)

        if update_username:
            requested += 1
            ok, assigned_user, err = await _update_username_with_retry(
                client, pool.usernames, rng, timeout=timeout
            )
            if ok:
                succeeded += 1
                res["new_username"] = assigned_user
                done_tags.append("user")
            else:
                fail_tags.append(err)

        if update_avatar:
            if avatar_path is None:
                requested += 1
                fail_tags.append("No avatars")
            else:
                requested += 1
                ok, err = await _update_avatar(client, avatar_path, timeout=timeout)
                if ok:
                    succeeded += 1
                    done_tags.append("avatar")
                else:
                    fail_tags.append(err)

        if requested == 0:
            res["status"] = "SKIPPED"
            res["details"] = "Nothing selected"
        elif succeeded == requested:
            res["status"] = "RENOVATED"
            res["details"] = "Updated: " + "+".join(done_tags)
        elif succeeded > 0:
            res["status"] = "PARTIAL"
            res["details"] = f"OK:{'+'.join(done_tags)} | {fail_tags[0]}"
        else:
            res["status"] = "FAILED"
            res["details"] = "; ".join(fail_tags)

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


async def run_renovate(
    target_dir: str = ".",
    *,
    style: str = "mixed",
    update_name: bool = True,
    update_username: bool = True,
    update_bio: bool = True,
    update_avatar: bool = True,
    timeout: float = 8.0,
    passcode: Optional[str] = None,
    dry_run: bool = False,
) -> int:
    """Discover all workspace tdata accounts, renovate their profiles, and print summary."""
    try:
        pool = load_profile_pool(style=style)
    except ValueError as e:
        print(f"❌ {e}")
        return 1

    if not pool.names or not pool.usernames or not pool.bios:
        print("❌ Profile datasets missing in telegram_cli/data/. Run scripts/generate_10k_profiles.py first.")
        return 1

    search_root = os.path.abspath(target_dir)
    tdata_folders = discover_tdata_folders(search_root)
    if not tdata_folders:
        print("❌ No tdata folders found in workspace.")
        return 1

    mode_note = " [DRY RUN]" if dry_run else ""
    print(
        f"\n🎨 Style: {style} | Pool: {len(pool.names)} names, {len(pool.usernames)} usernames, "
        f"{len(pool.bios)} bios, {len(pool.avatars)} non-AI avatars{mode_note}"
    )
    print(f"🔍 Found {len(tdata_folders)} tdata folder(s). Starting renovation...\n")

    table_w = 118
    print("=" * table_w)
    print(
        f"{'#':<3} | {'STATUS':<13} | {'PHONE / ID':<15} | {'NEW NAME':<20} | "
        f"{'NEW USERNAME':<19} | {'DETAILS':<24} | PATH"
    )
    print("-" * table_w, flush=True)

    rng = random.SystemRandom()
    row_idx = 1
    renovated_count = 0
    partial_count = 0
    failed_count = 0

    for path in tdata_folders:
        rel_path = os.path.relpath(path, search_root)
        disp_path = ("..." + rel_path[-18:]) if len(rel_path) > 21 else rel_path

        parsed, err = read_tdata_folder(path, passcode=passcode)
        if parsed is None:
            failed_count += 1
            print(
                f"{row_idx:<3} | \033[91m{'FAILED':<13}\033[0m | {'-':<15} | {'-':<20} | "
                f"{'-':<19} | {_truncate(err or 'Read error', 24):<24} | {disp_path}",
                flush=True,
            )
            row_idx += 1
            continue

        for acc_idx, account in parsed.accounts.items():
            res = await renovate_single_account(
                acc_idx,
                account,
                pool,
                rng,
                update_name=update_name,
                update_username=update_username,
                update_bio=update_bio,
                update_avatar=update_avatar,
                timeout=timeout,
                dry_run=dry_run,
            )
            status = res["status"]

            if status in ("RENOVATED", "DRY_RUN"):
                renovated_count += 1
                color = "\033[92m"
            elif status == "PARTIAL":
                partial_count += 1
                color = "\033[93m"
            elif status in ("TIMEOUT", "FLOOD_WAIT", "UNAUTHENTICATED", "UNAUTHORIZED"):
                failed_count += 1
                color = "\033[93m"
            else:
                failed_count += 1
                color = "\033[91m"

            print(
                f"{row_idx:<3} | {color}{status:<13}\033[0m | {_truncate(res['phone'], 15):<15} | "
                f"{_truncate(res['new_name'], 20):<20} | {_truncate(res['new_username'], 19):<19} | "
                f"{_truncate(res['details'], 24):<24} | {disp_path}",
                flush=True,
            )
            row_idx += 1
            if not dry_run:
                await asyncio.sleep(0.15)

    total_accounts = renovated_count + partial_count + failed_count
    print("=" * table_w)
    print(
        f"📊 RENOVATE SUMMARY: Total: {total_accounts} | \033[92mRenovated: {renovated_count}\033[0m | "
        f"\033[93mPartial: {partial_count}\033[0m | \033[91mFailed: {failed_count}\033[0m"
    )
    print("=" * table_w + "\n", flush=True)
    return 0
