"""Main application and command dispatcher for the `telegram` terminal CLI."""

import argparse
import asyncio
import os
import sys
from typing import List, Optional

from check_tdata import export_reports, run_scan
from telegram_cli.bulker import MAX_REPEAT_COUNT, run_bulk
from telegram_cli.hacker import run_hack, run_hack_from_tdata
from telegram_cli.joiner import run_join
from telegram_cli.killer import VALID_2FA_FILTERS, find_tdata_folders_by_root, run_kill
from telegram_cli.renovator import VALID_STYLES, run_renovate
from telegram_cli.ui import (
    CLEAR_SCREEN,
    RESET,
    TG_LIGHT,
    TG_MUTED,
    TG_PRIMARY,
    TG_SKY,
    WHITE_BOLD,
    MenuCommand,
    build_banner_lines,
    get_terminal_size,
    prompt_value,
    prompt_yes_no,
    select_command_interactive,
    select_option_interactive,
)

COMMANDS: List[MenuCommand] = [
    MenuCommand("/check", "Scan & verify tdata sessions", ready=True),
    MenuCommand("/renovate", "Renovate & refresh sessions", ready=True),
    MenuCommand("/delete", "Delete & terminate sessions", ready=False),
    MenuCommand("/join", "Join groups or channels", ready=True),
    MenuCommand("/bulk", "Send bulk messages to chats or DMs", ready=True),
    MenuCommand("/hack", "Login & create new tdata session", ready=True),
    MenuCommand("/kill", "Kill & log out tdata sessions in folder", ready=True),
    MenuCommand("/report", "Generate & manage audit reports", ready=False),
]


def print_section_header(command_name: str, subtitle: str) -> None:
    """Clear screen and display a compact Telegram-accented command header."""
    term_width, _ = get_terminal_size()
    sys.stdout.write(CLEAR_SCREEN)
    for line in build_banner_lines(term_width):
        print(line)
    print()
    print(f"{TG_PRIMARY}{'─' * min(term_width, 76)}{RESET}")
    print(f"{TG_SKY}◆{RESET}  {WHITE_BOLD}{command_name}{RESET}  {TG_MUTED}— {subtitle}{RESET}")
    print(f"{TG_PRIMARY}{'─' * min(term_width, 76)}{RESET}\n")


def wait_for_return() -> None:
    """Pause before returning to the interactive main menu."""
    if not sys.stdin.isatty():
        return
    try:
        input(f"\n{TG_LIGHT}Press Enter to return to the Telegram menu...{RESET}")
    except (EOFError, KeyboardInterrupt):
        pass


def handle_check_interactive() -> None:
    """Auto-scan the full workspace for tdata folders and offer a structured TXT report."""
    print_section_header("/check", "Scanning workspace for tdata folders")

    workspace_root = os.getcwd()
    results = None

    try:
        results = asyncio.run(run_scan(target=workspace_root, timeout=4.0))
    except KeyboardInterrupt:
        print(f"\n{TG_MUTED}Scan interrupted by user.{RESET}")

    if results:
        if prompt_yes_no("Generate structured TXT report?", default=True):
            txt_path = prompt_value("Report filename", default="tdata_report.txt")
            export_reports(results, txt_path=txt_path, search_root=workspace_root)

    wait_for_return()


def handle_join_interactive() -> None:
    """Prompt for a channel/group link and join with all workspace tdata accounts."""
    print_section_header("/join", "Join Telegram channel or group with all workspace accounts")

    link = prompt_value("Paste channel/group link or @username", default="")
    if not link:
        print(f"{TG_MUTED}No link entered. Cancelled.{RESET}")
        wait_for_return()
        return

    try:
        asyncio.run(run_join(link, target_dir=os.getcwd(), timeout=6.0))
    except KeyboardInterrupt:
        print(f"\n{TG_MUTED}Join interrupted by user.{RESET}")

    wait_for_return()


def handle_bulk_interactive() -> None:
    """Prompt for target link(s)/username(s) and message, then send via multithreaded workers."""
    print_section_header("/bulk", "Fast multithreaded bulk messaging to groups or DMs")

    raw_targets = prompt_value("Paste group/user link(s) or @username(s)", default="")
    if not raw_targets:
        print(f"{TG_MUTED}No target entered. Cancelled.{RESET}")
        wait_for_return()
        return

    message = prompt_value("Message to send", default="")
    if not message:
        print(f"{TG_MUTED}No message entered. Cancelled.{RESET}")
        wait_for_return()
        return

    repeat_raw = prompt_value(f"How many times to send per target (1-{MAX_REPEAT_COUNT})", default="1")
    try:
        repeat = int(repeat_raw)
        if not (1 <= repeat <= MAX_REPEAT_COUNT):
            raise ValueError
    except ValueError:
        print(f"{TG_MUTED}Invalid repeat count '{repeat_raw}'. Must be 1-{MAX_REPEAT_COUNT}. Cancelled.{RESET}")
        wait_for_return()
        return

    workers_raw = prompt_value("Worker threads", default="10")
    try:
        workers = int(workers_raw)
        if workers < 1:
            raise ValueError
    except ValueError:
        print(f"{TG_MUTED}Invalid worker count '{workers_raw}'. Using 10.{RESET}")
        workers = 10

    try:
        run_bulk(
            raw_targets=raw_targets,
            message=message,
            target_dir=os.getcwd(),
            workers=workers,
            timeout=8.0,
            repeat=repeat,
        )
    except KeyboardInterrupt:
        print(f"\n{TG_MUTED}Bulk send interrupted by user.{RESET}")

    wait_for_return()


def handle_hack_interactive() -> None:
    """Interactively log into Telegram or auto-scan tdata (non-2FA first, then 2FA)."""
    print_section_header("/hack", "Login & save new tdata session (non-2FA first, auto-tries 2FA hint)")

    phone = prompt_value("Phone number (leave blank to auto-scan tdata folders)", default="")
    out_dir = prompt_value("Output folder", default="new-tdata") or "new-tdata"

    def _fallback_password(hint: str) -> str:
        hint_note = f" (hint '{hint}' failed)" if hint else " (no hint set)"
        return prompt_value(f"2FA password{hint_note}", default="")

    try:
        if phone.strip():
            asyncio.run(
                run_hack(
                    phone=phone.strip(),
                    output_root=out_dir,
                    timeout=15.0,
                    password_provider=_fallback_password,
                )
            )
        else:
            asyncio.run(
                run_hack_from_tdata(
                    target_dir=os.getcwd(),
                    output_root=out_dir,
                    timeout=15.0,
                    password_provider=_fallback_password,
                )
            )
    except KeyboardInterrupt:
        print(f"\n{TG_MUTED}Hack login interrupted by user.{RESET}")

    wait_for_return()


def handle_renovate_interactive() -> None:
    """Interactively configure and run /renovate across workspace tdata accounts."""
    print_section_header("/renovate", "Renovate workspace accounts with hacker & anime profiles")

    style = prompt_value("Profile style (mixed / hacker / anime)", default="mixed").strip().lower()
    if style not in VALID_STYLES:
        print(f"{TG_MUTED}Invalid style '{style}'. Choose: {', '.join(VALID_STYLES)}{RESET}")
        wait_for_return()
        return

    update_name = prompt_yes_no("Update display name?", default=True)
    update_username = prompt_yes_no("Update @username?", default=True)
    update_bio = prompt_yes_no("Update bio?", default=True)
    update_avatar = prompt_yes_no("Update avatar (non-AI hacker/anime)?", default=True)
    dry_run = prompt_yes_no("Dry run preview only (no changes sent)?", default=False)

    if not any((update_name, update_username, update_bio, update_avatar)):
        print(f"{TG_MUTED}Nothing selected. Cancelled.{RESET}")
        wait_for_return()
        return

    try:
        asyncio.run(
            run_renovate(
                target_dir=os.getcwd(),
                style=style,
                update_name=update_name,
                update_username=update_username,
                update_bio=update_bio,
                update_avatar=update_avatar,
                timeout=8.0,
                dry_run=dry_run,
            )
        )
    except KeyboardInterrupt:
        print(f"\n{TG_MUTED}Renovate interrupted by user.{RESET}")

    wait_for_return()


def handle_kill_interactive() -> None:
    """Prompt the user to choose a folder and kill all tdata sessions inside it."""
    print_section_header("/kill", "Kill & log out all tdata sessions in a chosen folder")

    workspace_root = os.getcwd()
    candidates = find_tdata_folders_by_root(workspace_root)
    if candidates:
        print(f"{WHITE_BOLD}Folders with tdata sessions:{RESET}")
        for idx, (folder, count) in enumerate(candidates, start=1):
            label = f"{folder} (all workspace)" if folder == "." else folder
            print(f"  {TG_LIGHT}{idx}.{RESET} {label} {TG_MUTED}({count} tdata){RESET}")
        print()

    choice = prompt_value("Choose folder (number or path)", default="")
    if not choice:
        print(f"{TG_MUTED}No folder selected. Cancelled.{RESET}")
        wait_for_return()
        return

    if choice.isdigit() and candidates:
        idx = int(choice) - 1
        if not (0 <= idx < len(candidates)):
            print(f"{TG_MUTED}Invalid selection '{choice}'. Cancelled.{RESET}")
            wait_for_return()
            return
        chosen_folder = candidates[idx][0]
    else:
        chosen_folder = choice

    target_path = (
        chosen_folder
        if os.path.isabs(chosen_folder)
        else os.path.abspath(os.path.join(workspace_root, chosen_folder))
    )
    if not os.path.isdir(target_path):
        print(f"{TG_MUTED}Folder not found: '{chosen_folder}'. Cancelled.{RESET}")
        wait_for_return()
        return

    twofa_options = [
        ("2FA On", "Kill only sessions with 2FA enabled (default)"),
        ("2FA Off", "Kill only sessions with 2FA disabled"),
        ("All", "Kill all tdata sessions regardless of 2FA"),
    ]
    filter_idx = select_option_interactive(
        "Which sessions to kill?",
        twofa_options,
        default_index=0,
    )
    if filter_idx is None:
        print(f"{TG_MUTED}Cancelled.{RESET}")
        wait_for_return()
        return
    twofa_filter = VALID_2FA_FILTERS[filter_idx]
    filter_label = twofa_options[filter_idx][0]

    limit_raw = prompt_value("How many sessions to kill? (1+ or all)", default="all").strip().lower()
    if limit_raw == "all":
        limit: Optional[int] = None
    else:
        try:
            limit = int(limit_raw)
            if limit < 1:
                raise ValueError
        except ValueError:
            print(f"{TG_MUTED}Invalid count '{limit_raw}'. Enter a number >= 1 or 'all'. Cancelled.{RESET}")
            wait_for_return()
            return

    limit_desc = f"max {limit}" if limit is not None else "all"
    if not prompt_yes_no(f"Kill ({filter_label}, {limit_desc}) tdata sessions in '{chosen_folder}'?", default=False):
        print(f"{TG_MUTED}Cancelled.{RESET}")
        wait_for_return()
        return

    delete_local = prompt_yes_no("Also delete local tdata folders after killing?", default=False)

    try:
        asyncio.run(
            run_kill(
                target_dir=target_path,
                timeout=6.0,
                delete_local=delete_local,
                twofa_filter=twofa_filter,
                limit=limit,
            )
        )
    except KeyboardInterrupt:
        print(f"\n{TG_MUTED}Kill interrupted by user.{RESET}")

    wait_for_return()


def handle_coming_soon(cmd: MenuCommand) -> None:
    """Display a clean placeholder screen for commands not built yet."""
    print_section_header(cmd.name, cmd.description)
    print(f"{TG_LIGHT}ℹ{RESET}  {WHITE_BOLD}{cmd.name}{RESET} is planned next and not implemented yet.")
    print(f"   {TG_MUTED}Currently ready: /check, /renovate, /join, /bulk, /hack, /kill{RESET}")
    wait_for_return()


def run_interactive_menu() -> int:
    """Run the arrow-key interactive Telegram CLI menu loop."""
    last_idx = 0
    while True:
        selected = select_command_interactive(COMMANDS, initial_index=last_idx)
        if selected is None:
            sys.stdout.write(CLEAR_SCREEN)
            print(f"{TG_PRIMARY}◆  Goodbye!{RESET}")
            return 0

        last_idx = selected
        cmd = COMMANDS[selected]
        if cmd.name == "/check":
            handle_check_interactive()
        elif cmd.name == "/renovate":
            handle_renovate_interactive()
        elif cmd.name == "/join":
            handle_join_interactive()
        elif cmd.name == "/bulk":
            handle_bulk_interactive()
        elif cmd.name == "/hack":
            handle_hack_interactive()
        elif cmd.name == "/kill":
            handle_kill_interactive()
        else:
            handle_coming_soon(cmd)


def build_arg_parser() -> argparse.ArgumentParser:
    """Build top-level CLI parser supporting direct subcommands or bare `telegram`."""
    parser = argparse.ArgumentParser(
        prog="telegram",
        description="Telegram Session Suite CLI — run without arguments for interactive arrow-key menu.",
    )
    subparsers = parser.add_subparsers(dest="subcommand")

    check_parser = subparsers.add_parser("check", help="Scan & verify tdata sessions directly.")
    check_parser.add_argument("target", nargs="?", default=".", help="Target directory or tdata folder.")
    check_parser.add_argument("--timeout", type=float, default=4.0, help="Connection timeout in seconds.")
    check_parser.add_argument("--passcode", default=None, help="Local Telegram passcode if locked.")
    check_parser.add_argument("--json", dest="json_file", default=None, help="Path to save JSON report.")
    check_parser.add_argument("--csv", dest="csv_file", default=None, help="Path to save CSV report.")
    check_parser.add_argument("--txt", dest="txt_file", default=None, help="Path to save structured TXT report.")
    check_parser.add_argument("--export-sessions", dest="export_dir", default=None, help="Directory for .session files.")
    check_parser.add_argument("-c", "--concurrency", type=int, default=10, help="Concurrent tdata checks (default: 10).")

    renovate_parser = subparsers.add_parser("renovate", help="Renovate workspace tdata accounts with hacker/anime profiles.")
    renovate_parser.add_argument("--target", default=".", help="Workspace root directory to search for tdata folders.")
    renovate_parser.add_argument("--style", choices=VALID_STYLES, default="mixed", help="Profile theme (mixed, hacker, anime).")
    renovate_parser.add_argument("--no-name", action="store_true", help="Do not update display name.")
    renovate_parser.add_argument("--no-username", action="store_true", help="Do not update @username.")
    renovate_parser.add_argument("--no-bio", action="store_true", help="Do not update bio.")
    renovate_parser.add_argument("--no-avatar", action="store_true", help="Do not update profile photo.")
    renovate_parser.add_argument("--passcode", default=None, help="Local Telegram passcode if locked.")
    renovate_parser.add_argument("--timeout", type=float, default=8.0, help="Connection timeout in seconds.")
    renovate_parser.add_argument("--dry-run", action="store_true", help="Preview assigned profiles without updating Telegram.")

    join_parser = subparsers.add_parser("join", help="Join a channel/group with all workspace tdata accounts.")
    join_parser.add_argument("link", help="Channel/group link (https://t.me/..., https://t.me/+...) or @username.")
    join_parser.add_argument("--target", default=".", help="Workspace root directory to search for tdata folders.")
    join_parser.add_argument("--timeout", type=float, default=6.0, help="Connection timeout in seconds.")

    bulk_parser = subparsers.add_parser("bulk", help="Fast multithreaded bulk messaging to group chats or user DMs.")
    bulk_parser.add_argument("recipient", help="Target link(s) or @username(s), comma-separated.")
    bulk_parser.add_argument("message", help="Message text to send.")
    bulk_parser.add_argument("--target", default=".", help="Workspace root directory to search for tdata folders.")
    bulk_parser.add_argument("--repeat", type=int, default=1, help=f"How many times to send per target (1-{MAX_REPEAT_COUNT}).")
    bulk_parser.add_argument("--workers", type=int, default=10, help="Number of concurrent worker threads.")
    bulk_parser.add_argument("--timeout", type=float, default=8.0, help="Connection and send timeout in seconds.")
    bulk_parser.add_argument("--passcode", default=None, help="Local Telegram passcode if locked.")

    hack_parser = subparsers.add_parser("hack", help="Log in to create new tdata sessions in new-tdata/.")
    hack_parser.add_argument("phone", nargs="?", default=None, help="Optional phone number; omit to auto-scan workspace tdata (non-2FA first, then 2FA).")
    hack_parser.add_argument("--target", default=".", help="Workspace root directory to search for source tdata folders.")
    hack_parser.add_argument("--out", default="new-tdata", help="Output root folder (default: new-tdata).")
    hack_parser.add_argument("--timeout", type=float, default=15.0, help="Connection and sign-in timeout in seconds.")
    hack_parser.add_argument("--passcode", default=None, help="Local Telegram passcode if source tdata is locked.")

    kill_parser = subparsers.add_parser("kill", help="Kill (log out) all tdata sessions in a chosen folder.")
    kill_parser.add_argument("target", nargs="?", default=None, help="Folder containing tdata sessions (prompts if omitted).")
    kill_parser.add_argument("--2fa", dest="twofa_filter", choices=VALID_2FA_FILTERS, default="2fa-on", help="Filter by 2FA status: 2fa-on (default), 2fa-off, or all.")
    kill_parser.add_argument("--limit", type=int, default=None, help="Maximum number of matching sessions to kill (default: all).")
    kill_parser.add_argument("--timeout", type=float, default=6.0, help="Connection and logout timeout in seconds.")
    kill_parser.add_argument("--passcode", default=None, help="Local Telegram passcode if locked.")
    kill_parser.add_argument("--delete-local", action="store_true", help="Also delete local tdata folders after logout.")

    return parser


def main(argv: Optional[List[str]] = None) -> int:
    """Entry point for the `telegram` command."""
    parser = build_arg_parser()
    args = parser.parse_args(argv)

    if args.subcommand == "check":
        results = asyncio.run(
            run_scan(
                target=args.target,
                timeout=args.timeout,
                passcode=args.passcode,
                json_file=args.json_file,
                csv_file=args.csv_file,
                txt_file=args.txt_file,
                export_dir=args.export_dir,
                concurrency=args.concurrency,
            )
        )
        return 1 if results is None else 0

    if args.subcommand == "renovate":
        return asyncio.run(
            run_renovate(
                target_dir=args.target,
                style=args.style,
                update_name=not args.no_name,
                update_username=not args.no_username,
                update_bio=not args.no_bio,
                update_avatar=not args.no_avatar,
                timeout=args.timeout,
                passcode=args.passcode,
                dry_run=args.dry_run,
            )
        )

    if args.subcommand == "join":
        return asyncio.run(
            run_join(
                raw_link=args.link,
                target_dir=args.target,
                timeout=args.timeout,
            )
        )

    if args.subcommand == "bulk":
        return run_bulk(
            raw_targets=args.recipient,
            message=args.message,
            target_dir=args.target,
            workers=args.workers,
            timeout=args.timeout,
            passcode=args.passcode,
            repeat=args.repeat,
        )

    if args.subcommand == "hack":
        if args.phone:
            return asyncio.run(
                run_hack(
                    phone=args.phone,
                    output_root=args.out,
                    timeout=args.timeout,
                )
            )
        return asyncio.run(
            run_hack_from_tdata(
                target_dir=args.target,
                output_root=args.out,
                timeout=args.timeout,
                passcode=args.passcode,
            )
        )

    if args.subcommand == "kill":
        if not args.target:
            handle_kill_interactive()
            return 0
        return asyncio.run(
            run_kill(
                target_dir=args.target,
                timeout=args.timeout,
                passcode=args.passcode,
                delete_local=args.delete_local,
                twofa_filter=args.twofa_filter,
                limit=args.limit,
            )
        )

    return run_interactive_menu()


if __name__ == "__main__":
    sys.exit(main())
