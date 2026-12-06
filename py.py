from rich import box
from rich.console import Console
from rich.padding import Padding
from rich.table import Table
from rich.text import Text

console = Console()

BANNER = [
    "▀█▀▀▀ █▀▀▀▄ ▄█▀▀█▄ ▀█▀▀▀ █▀▄▀   █   █   █ █▀▀▀  █▀▀▄",
    " █    █▀▀▀▄ █▀▀▀▀█  █    █▀▄    █   █   █ █▀▀▀  █▀▀▄",
    "▄█▄▄▄ █   ▀ █    █ ▄█▄▄▄ █  ▀▄  ▀█▄█▀█▄▀  ▀█▄▄▄ ▀▄▄▀",
]

# Top-to-bottom vertical gradient from soft lavender/violet to deeper purple
ROW_COLORS = [
    "#d8b4fe",
    "#b57edc",
    "#8b5cf6",
]


def render_banner() -> None:
    console.print()
    for row_idx, line in enumerate(BANNER):
        text = Text("  ")
        color = ROW_COLORS[row_idx % len(ROW_COLORS)]
        for ch in line:
            if ch == " ":
                text.append(" ")
            else:
                text.append(ch, style=f"bold {color}")
        console.print(text)
    console.print()


def render_meta_bar() -> None:
    meta = Text()
    meta.append("  Author  ", style="bright_black")
    meta.append("Kozmopolitan", style="bold #c084fc")
    meta.append("  |  Website ", style="bright_black")
    meta.append("crackweb.org", style="bold #c084fc")
    meta.append("  |  Netflix Checker  v3", style="bright_black")
    meta.pad_right(4)

    bar = Padding(meta, (0, 0), style="on #18181b")
    console.print("  ", bar)
    console.print()


def build_table(rows: list[tuple[str, str, Text]]) -> Table:
    table = Table(
        box=box.SQUARE,
        border_style="#581c87",
        header_style="bold white",
        show_lines=True,
        expand=True,
        padding=(0, 1),
    )
    table.add_column("#", style="bold #a855f7", width=8, no_wrap=True)
    table.add_column("Name", style="#e5e7eb", width=24, no_wrap=True)
    table.add_column("Description", style="#818cf8")

    for key, name, desc in rows:
        table.add_row(key, name, desc)

    return table


def render_ui() -> None:
    render_banner()
    render_meta_bar()

    console.print("[bold white]CHECKERS[/]", justify="center")
    checkers_rows = [
        ("1", "Browser", Text("Browser / GQL mode", style="#818cf8")),
        ("2", "iOS", Text("iOS / Argo mode", style="#818cf8")),
        ("3", "Auto", Text("Auto-detect via proxy", style="#818cf8")),
    ]
    console.print(Padding(build_table(checkers_rows), (0, 2)))
    console.print()

    console.print("[bold white]TOOLS[/]", justify="center")

    webhook_desc = Text()
    webhook_desc.append("Notifications  ", style="#818cf8")
    webhook_desc.append("[", style="bright_black")
    webhook_desc.append("off", style="bold white")
    webhook_desc.append("]", style="bright_black")

    tools_rows = [
        ("w", "Webhook", webhook_desc),
        ("c", "Config", Text("Threads / timeout", style="#818cf8")),
        ("q", "Quit", Text("Exit program", style="#818cf8")),
    ]
    console.print(Padding(build_table(tools_rows), (0, 2)))
    console.print()

    console.print("  [bold #9333ea]crackweb.org »[/]")
    console.print()


if __name__ == "__main__":
    render_ui()