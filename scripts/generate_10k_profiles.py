#!/usr/bin/env python3
"""
Generate 10,000 unique Telegram names, 10,000 unique valid Telegram usernames,
and 10,000 unique Telegram bios (<= 70 chars) in two authentic styles:
  - Hacker / Infosec / Cyberpunk / UNIX
  - Anime Lover / Otaku / Cyber-Anime

Usage:
    python3 scripts/generate_10k_profiles.py
"""

import os
import random
import re
from pathlib import Path
from typing import List, Set, Tuple

TARGET_COUNT = 10_000
MAX_BIO_LEN = 70
USERNAME_RE = re.compile(r"^[a-z][a-z0-9_]{4,31}$")

ROOT_DIR = Path(__file__).resolve().parent.parent
DATA_DIR = ROOT_DIR / "telegram_cli" / "data"

# ---------------------------------------------------------------------------
# Curated Vocabularies: Hacker / Cyberpunk / UNIX
# ---------------------------------------------------------------------------
HACKER_FIRST = [
    "Zero", "Null", "Void", "Root", "Kernel", "Daemon", "Cipher", "Ghost",
    "Phantom", "Shadow", "Specter", "Wraith", "Glitch", "Vector", "Syntax",
    "Hex", "Byte", "Packet", "Socket", "Proxy", "Shell", "Trace", "Probe",
    "Beacon", "Payload", "Entropy", "Hash", "Nonce", "Salt", "Mutex",
    "Syscall", "Opcode", "Stack", "Heap", "Relay", "Node", "Mesh", "Tor",
    "Onion", "Dark", "Neon", "Cyber", "Static", "Signal", "Pulse", "Drift",
    "Silent", "Rogue", "Frost", "Ash", "Cobalt", "Onyx", "Obsidian", "Crimson",
    "Chrome", "Vex", "Nyx", "Krypt", "Nmap", "Netcat", "Grep", "Awk", "Sudo",
    "Chroot", "Ping", "Route", "Cache", "Buffer", "Thread", "Fork", "Pipe",
    "Daemonx", "Vortex", "Prism", "Mirror", "Echo", "Delta", "Sigma", "Omega",
    "Alpha", "Arc", "Grid", "Core", "Edge", "Gate", "Port", "Frame", "Block",
    "Shard", "Loop", "Jump", "Trap", "Hook", "Patch", "Fault", "Panic",
    "Cold", "Deep", "Raw", "Hard", "Stealth", "Ghostly", "Crypt", "Vault",
    "Lock", "Key", "Token", "Cert", "Trust", "ZeroDay", "Net", "Sys", "Dev",
    "Bin", "Lib", "Boot", "Firm", "Micro", "Nano", "Quantum", "Binary",
    "Octal", "Sub", "Over", "Under", "Back", "Side", "Dead", "Live",
]

HACKER_SECOND = [
    "Pointer", "Panic", "Protocol", "Daemon", "Shell", "Root", "Kernel",
    "Cipher", "Packet", "Vector", "Socket", "Syscall", "Overflow", "Payload",
    "Beacon", "Relay", "Node", "Proxy", "Trace", "Probe", "Drift", "Pulse",
    "Glitch", "Matrix", "Terminal", "Console", "Sandbox", "Loopback", "Subnet",
    "Gateway", "Firewall", "Backdoor", "Firmware", "Bootloader", "Hypervisor",
    "Debugger", "Disasm", "Compiler", "Linker", "Parser", "Encoder", "Hasher",
    "Keygen", "Crackme", "Exploit", "Shellcode", "Bytecode", "Machine",
    "Register", "Segment", "Interrupt", "Handler", "Scheduler", "Allocator",
    "Netrunner", "Operator", "Ghost", "Runner", "Breaker", "Seeker", "Watcher",
    "Sniffer", "Scanner", "Auditor", "Cracker", "Fuzzer", "Spoofer", "Tunnel",
    "Shadow", "Specter", "Wraith", "Phantom", "Void", "Abyss", "Nexus",
    "Horizon", "Vortex", "Sector", "Cluster", "Mainframe", "Grid", "Wire",
    "Circuit", "Silicon", "Carbon", "Cobalt", "Chrome", "Obsidian", "Onyx",
    "Zero", "Null", "One", "Ring0", "TTY0", "Localhost", "DevNull", "Rootfs",
    "Initrd", "Systemd", "Netfilter", "Wireguard", "OpenBSD", "Plan9", "Nix",
    "Arch", "Gentoo", "Linux", "POSIX", "Bash", "Zsh", "Tmux", "Vim", "Neovim",
]

HACKER_HEX_TAGS = [
    "0x00", "0x01", "0x07", "0x0A", "0x0F", "0x13", "0x1F", "0x2A", "0x3F",
    "0x41", "0x42", "0x55", "0x64", "0x7F", "0x80", "0x90", "0xA1", "0xB4",
    "0xC0", "0xD3", "0xE7", "0xEF", "0xF0", "0xFF", "0xDEAD", "0xBEEF",
    "0xCAFE", "0x1337", "0xC0DE", "0xFEED", "0xBAAD", "0x404", "0x777",
    "0x8080", "0xFFFF", "0x9090", "0xCC", "0xCD80", "0x0D0A", "0xABCD",
]

HACKER_PREFIXES_USER = [
    "0x", "r00t", "root", "null", "void", "kern", "sys", "dev", "net", "sec",
    "hex", "bin", "tcp", "udp", "ssh", "pgp", "tor", "nix", "tty", "pid",
    "sh", "zsh", "vim", "gdb", "asm", "op", "cry", "pkt", "syn", "ack",
    "fin", "rst", "dns", "arp", "bgp", "vpn", "raw", "eof", "sig", "err",
    "x86", "arm", "elf", "mem", "cpu", "io", "fs", "srv", "cli", "bot",
    "cyber", "dark", "ghost", "proxy", "crypt", "glitch", "shadow", "zero",
    "byte", "node", "mesh", "wire", "shell", "trace", "stack", "heap",
    "mutex", "chmod", "sudo", "grep", "curl", "nmap", "frida", "qemu",
    "arch", "kali", "voidx", "nyx", "vex", "krypt", "ciph", "hash",
]

HACKER_SUFFIXES_USER = [
    "sec", "ops", "dev", "sys", "sh", "tty", "0x", "io", "net", "bin",
    "elf", "asm", "dbg", "hex", "pkt", "syn", "ack", "vpn", "tor", "pgp",
    "ssh", "nix", "vim", "exe", "dll", "iso", "cfg", "log", "pid", "uid",
    "gid", "eof", "err", "mem", "cpu", "bus", "irq", "dma", "rom", "ram",
    "404", "403", "500", "200", "777", "600", "644", "31337", "1337", "9090",
    "8080", "443", "22", "53", "00", "01", "07", "09", "13", "21", "42", "64",
    "7f", "ff", "x64", "x86", "v2", "v3", "v4", "core", "node", "root", "null",
    "void", "wire", "mesh", "port", "gate", "pipe", "fork", "loop", "hash",
    "salt", "keys", "lock", "trap", "hook", "dump", "fuzz", "scan", "ping",
]

# ---------------------------------------------------------------------------
# Curated Vocabularies: Anime Lover / Otaku / Cyber-Anime
# ---------------------------------------------------------------------------
ANIME_NAMES = [
    "Killua", "Lelouch", "Spike", "Lain", "Kaneki", "Gojo", "Itachi", "Levi",
    "Mikasa", "Makima", "Guts", "Alucard", "Rei", "Asuka", "Shinji", "Kurisu",
    "Okabe", "Motoko", "Batou", "Araragi", "Shinobu", "Yoru", "Aki", "Denji",
    "Sukuna", "Megumi", "Toji", "Shoto", "Todoroki", "Dabi", "Hisoka", "Kurapika",
    "Chrollo", "Feitan", "Zoro", "Luffy", "Trafalgar", "Sanji", "Shanks",
    "Kakashi", "Obito", "Madara", "Nagato", "Minato", "Sasuke", "Aizen",
    "Ichigo", "Ulquiorra", "Grimmjow", "Byakuya", "Kenpachi", "Yhwach",
    "Eren", "Armin", "Erwin", "Hange", "Saitama", "Genos", "Garou", "Shigeo",
    "Reigen", "Thorfinn", "Askeladd", "Musashi", "Kojiro", "Vash", "Dante",
    "Vergil", "Nero", "Lucy", "David", "Rebecca", "Tetsuo", "Kaneda", "Kogami",
    "Makishima", "Akane", "Ayanokoji", "Kiyotaka", "Ryuk", "Near", "Mello",
    "Johan", "Tenma", "ZeroTwo", "Violet", "Frieren", "Fern", "Stark",
    "Himmel", "Jinwoo", "Igris", "Rimuru", "Anos", "Ainz", "Albedo", "Subaru",
    "Emilia", "Eris", "Tanya", "Izaya", "Shizuo", "Celty", "Kuro", "Shiro",
    "Sora", "Yuki", "Haru", "Ren", "Kaito", "Akira", "Ryo", "Tatsuya",
    "Miyuki", "Yuta", "Rika", "Maki", "Geto", "Nanami", "Choso", "Yuji",
    "Tengen", "Rengoku", "Giyu", "Muichiro", "Akaza", "Kokushibo", "Yoriichi",
    "Tanjiro", "Nezuko", "Zenitsu", "Inosuke", "Kanao", "Yoruichi", "Kisuke",
    "Hitsugaya", "Rukia", "Shunsui", "Starrk", "Shikamaru", "Gaara", "Jiraiya",
    "Tsunade", "Orochimaru", "Shisui", "Kaguya", "Senku", "Gen", "Tsukasa",
    "Edward", "Alphonse", "Roy", "Scar", "Greed", "Winry", "Kenshin", "Saito",
    "Sesshomaru", "Inuyasha", "Kagome", "Yusuke", "Hiei", "Kurama", "Kuwabara",
    "Gon", "Meruem", "Neferpitou", "Illumi", "Netero", "Ging", "Kite",
    "Gintoki", "Hijikata", "Okita", "Katsura", "Takasugi", "Kagura", "Kamui",
    "Yato", "Yukine", "Bishamon", "Natsu", "Gray", "Erza", "Jellal", "Zeref",
    "Asta", "Yuno", "Yami", "Noelle", "Mereoleona", "Baki", "Yujiro", "Ohma",
    "Aoi", "Asuna", "Kirito", "Sinon", "Eugeo", "Alice", "Esdeath", "Akame",
    "Tatsumi", "Mine", "Kamina", "Simon", "Yoko", "Nia", "Satsuki", "Ryuko",
    "Mako", "Homura", "Madoka", "Mami", "Kyoko", "Sayaka", "Ciel", "Sebastian",
    "Undertaker", "Grell", "osamu", "Dazai", "Chuuya", "Atsushi", "Akutagawa",
    "Ranpo", "Fyodor", "Gogol", "Touka", "Juuzou", "Arima", "Eto", "Uta",
    "Hyakkimaru", "Dororo", "Asta", "Ban", "Meliodas", "Escanor", "Merlin",
    "Mash", "Gabimaru", "Sagiri", "Power", "Kobeni", "Kishibe", "Quanxi",
    "Kafka", "Mina", "Hoshina", "Reno", "Kikoru", "Loid", "Yor", "Anya",
    "Maomao", "Jinshi", "Okarun", "Momo", "Turbo", "SungJin", "ChaHae",
]

ANIME_SURNAMES_TITLES = [
    "Zoldyck", "Uchiha", "Ackerman", "Yeager", "Lamperouge", "Spiegel", "Elric",
    "Kurosaki", "Uzumaki", "Hatake", "Hyuga", "Nara", "Senju", "Trafalgar",
    "Roronoa", "Vinsmoke", "Portgas", "Donquixote", "Forger", "Briefs",
    "Satou", "Iwakura", "Kusanagi", "Makise", "Okabe", "Lawliet", "Yagami",
    "Dazai", "Nakahara", "Ryuguji", "Sano", "Hanagaki", "Baji", "Matsuno",
    "Kageyama", "Hinata", "Oikawa", "Kuroo", "Bokuto", "Kenma", "Akaashi",
    "Gojo", "Fushiguro", "Zenin", "Okkotsu", "Itadori", "Kamado", "Tomioka",
    "Rengoku", "Kocho", "Tokito", "Shinazugawa", "Agatsuma", "Hashibira",
    "Kuro", "Shiro", "Yami", "Kage", "Tsuki", "Hoshi", "Kaze", "Ame", "Yuki",
    "Kori", "Raiden", "Sora", "Umi", "Yume", "Tamashii", "Kokoro", "Kyomu",
    "Mugen", "Setsuna", "Ronin", "Shinobi", "Shinigami", "Oni", "Tengu",
    "Kitsune", "Neko", "Senpai", "Kohai", "Otaku", "San", "Kun", "Chan",
    "Sama", "Sensei", "Wired", "Akihabara", "Shibuya", "Shinjuku", "Kyoto",
    "NeoTokyo", "Tokyo", "Osaka", "Sapporo", "Zero", "Eclipse", "Phantom",
    "Abyss", "Hollow", "Bankai", "Geass", "Domain", "Reaper", "Valkyrie",
    "Nocturne", "Moonlight", "Starfall", "Midnight", "Twilight", "Solstice",
]

ANIME_KANJI_TAGS = [
    "影", "黒", "零", "夜", "夢", "魂", "雷", "月", "霧", "桜",
    "龍", "鬼", "神", "星", "風", "雨", "雪", "氷", "焔", "虚",
    "闇", "光", "剣", "狐", "猫", "忍", "侍", "凪", "蒼", "紅",
]

ANIME_SUFFIXES_USER = [
    "kun", "san", "chan", "sama", "senpai", "kohai", "otaku", "weeb", "anime",
    "manga", "jp", "tokyo", "shibuya", "kyoto", "akiba", "wired", "lain",
    "kage", "kuro", "shiro", "yami", "tsuki", "hoshi", "sora", "yuki", "ame",
    "kaze", "oni", "neko", "kitsune", "ronin", "shinobi", "reaper", "hollow",
    "bankai", "geass", "nen", "ghoul", "sensei", "sama99", "xoxo", "chan7",
    "00", "02", "07", "09", "13", "24", "77", "99", "404", "777", "999",
    "v2", "xv", "zx", "fx", "tv", "ova", "ost", "op", "ed", "sub",
]

SEPARATORS_NAME = [" // ", " · ", " | ", " :: ", " × ", " — ", " ", " "]

# ---------------------------------------------------------------------------
# Bios Builders (Strictly <= 70 chars)
# ---------------------------------------------------------------------------
HACKER_PROMPTS = [
    "root@void:~#", "0xdeadbeef |", "tty0 //", "/dev/null ->", "ssh://dark |",
    "opsec:", "sys@kernel:", "ring0 //", "bgp://", "tor://", "0x7f |",
    "chmod +x", "sudo !!", "cat /proc/", "grep -rn", "nmap -sS", "tcpdump:",
    "gdb>", "frida>", "radare2:", "git commit", "ping 127.1", "curl -s",
    "whoami ->", "uname -a:", "hexdump:", "cipher:", "pgp:", "sha256:",
    "ed25519:", "wireguard:", "localhost:", "0x1337 |", "404:", "503:",
]

HACKER_CLAUSES = [
    "packets don't lie, people do",
    "living between syscalls & coffee",
    "just a ghost in the kernel",
    "opsec first, sleep later",
    "encrypted thoughts, silent moves",
    "breaking abstractions since tty0",
    "social battery not found",
    "packet sniffer by night",
    "vim user by eternal curse",
    "zero trust, maximum entropy",
    "no logs, no masters, no noise",
    "compiling patience at 03:00 AM",
    "offline in mind, online in shell",
    "reading hex like bedtime stories",
    "minimal footprint, clean trace",
    "stack overflowed, soul intact",
    "patched the bugs, kept the scars",
    "staying invisible in plain sight",
    "running on caffeine & dark mode",
    "keys rotated, mind uncompromised",
    "signal over noise, code over talk",
    "lost somewhere inside /etc/shadow",
    "sandboxed heart, root privileges",
    "verify signatures, trust nobody",
    "quiet terminal, loud architecture",
    "only speaking fluent POSIX",
    "watching traffic cross the wire",
    "built different, compiled from src",
    "dead drops & clean commits",
    "memory safe except my sleep",
    "zero days left for small talk",
    "pinging the void, waiting for ACK",
    "decrypting chaos one byte at once",
    "cold boot energy at midnight",
    "air-gapped from fake vibes",
    "leaving no artifacts behind",
    "hardened kernel, soft lo-fi",
    "listening on port 1337 forever",
    "forked reality, detached HEAD",
    "never trust default credentials",
    "tunneling through static noise",
    "parsing life as raw binary",
    "kernel panic on Mondays",
    "stealth mode permanently enabled",
    "keep your secrets in hardware",
    "darknet aesthetic, clean intent",
    "tracing routes through the dark",
    "syntax clean, intentions unknown",
    "binary soul in an analog world",
    "always check the checksum first",
]

HACKER_TAILS = [
    "", " [0x7F]", " // EOF", " | #opsec", " ⌁", " ▓", " :: root",
    " [PGP]", " | tty0", " (stealth)", " // 0x00", " | ~", " [404]",
    " // ACK", " | CLI", " ◈", " | UNIX", " [OK]",
]

ANIME_OPENERS = [
    "☾", "✦", "⛩", "⚡", "「夜」", "「影」", "「零」", "「夢」", "「魂」",
    "24fps //", "Wired:", "Sub > Dub |", "Neo-Tokyo:", "Shibuya //",
    "Akihabara:", "Otaku //", "Midnight:", "Nightcore:", "Lo-fi //",
    "Manga &", "Anime:", "Senpai //", "Ronin:", "Shinobi:", "Hollow:",
    "Domain:", "Geass:", "Nen:", "Bankai:", "Kyoto //", "Tokyo 3AM:",
]

ANIME_CLAUSES = [
    "present day, present time",
    "see you, space cowboy",
    "watching anime till 4 AM",
    "chasing moonlight like Killua",
    "waiting for a letter from Tokyo",
    "subtitles on, world off",
    "just one more episode, promise",
    "wired in like Lain at 2 AM",
    "ramen, manga & late-night rain",
    "equivalent exchange for sleep",
    "lost in Neo-Tokyo traffic",
    "domain expansion: infinite bed",
    "no game, no life, just vibes",
    "running on opening themes",
    "manga panels over real drama",
    "staring at Shibuya neon lights",
    "powered by studio Sakuga",
    "protecting peace like a shinobi",
    "quiet nights, loud soundtracks",
    "living between arcs & fillers",
    "coffee, rain & classic OVAs",
    "soul bound to 90s cel animation",
    "waiting for the next season",
    "walking the path of a ronin",
    "ghost in the wired forever",
    "counting stars over Akihabara",
    "reading chapters till sunrise",
    "half human, half insomnia",
    "too busy rewatching classics",
    "falling petals & sharp blades",
    "drifting through rainy Kyoto",
    "no fillers, pure plot twists",
    "silent observer in the back row",
    "charging chakra before midnight",
    "collecting memories in 24fps",
    "dreaming in ink & halftone",
    "escaping reality one arc at once",
    "cold gaze, warm ramen bowl",
    "listening to ending credits",
    "lost between panels & playlists",
    "staying loyal to old-school art",
    "searching for the hidden village",
    "moonlit rooftops & quiet vows",
    "forever loyal to late-night anime",
    "wired soul in a quiet room",
    "caught in an endless time loop",
    "nothing personal, just plot armor",
    "living life like a winter OVA",
    "inked shadows & midnight trains",
    "saving energy for the finale",
]

ANIME_TAILS = [
    "", " ☾", " ✦", " ⚡", " ⛩", " // 影", " // 零", " | 夜", " · 夢",
    " | 24fps", " ~", " ★", " [OVA]", " [SUB]", " // 東京", " ✿",
]


def _cap_name(first: str, last: str) -> Tuple[str, str]:
    first = first.strip()[:64]
    last = last.strip()[:64]
    if not first:
        first = "Zero"
    return first, last


def _interleave(first_half: List[str], second_half: List[str]) -> List[str]:
    """Interleave two equal-length lists so even indices are hacker and odd indices are anime."""
    combined: List[str] = []
    for a, b in zip(first_half, second_half):
        combined.append(a)
        combined.append(b)
    return combined


def generate_names(rng: random.Random, count: int) -> List[str]:
    """Generate `count` unique `First|Last` display names (even=hacker, odd=anime)."""
    seen: Set[str] = set()
    hacker_names: List[str] = []
    anime_names: List[str] = []

    half = count // 2

    # 1. Hacker-styled names
    while len(hacker_names) < half:
        style = rng.randrange(5)
        f_word = rng.choice(HACKER_FIRST)
        s_word = rng.choice(HACKER_SECOND)
        hex_tag = rng.choice(HACKER_HEX_TAGS)

        if style == 0:
            first, last = f_word, s_word
        elif style == 1:
            sep = rng.choice(["//", "·", "|", "::"])
            first, last = f"{f_word} {sep}", s_word
        elif style == 2:
            first, last = f"{f_word} {s_word}", hex_tag
        elif style == 3:
            first, last = f_word, f"{s_word} {hex_tag}"
        else:
            code = rng.choice(["tty0", "ring0", "ssh", "pgp", "tor", "eof", "sys", "dev", "sec", "bin", "v2", "x64"])
            first, last = f"{f_word}.{code}", s_word

        first, last = _cap_name(first, last)
        entry = f"{first}|{last}"
        if entry not in seen:
            seen.add(entry)
            hacker_names.append(entry)

    # 2. Anime-lover-styled names
    while len(anime_names) < count - half:
        style = rng.randrange(5)
        a_first = rng.choice(ANIME_NAMES).capitalize()
        a_second = rng.choice(ANIME_SURNAMES_TITLES)
        kanji = rng.choice(ANIME_KANJI_TAGS)
        sym = rng.choice(["☾", "✦", "⚡", "⛩", "★", "✿"])

        if style == 0:
            first, last = a_first, a_second
        elif style == 1:
            first, last = f"{a_first} {kanji}", a_second
        elif style == 2:
            first, last = a_first, f"{a_second} {sym}"
        elif style == 3:
            sep = rng.choice(["//", "·", "|"])
            first, last = f"{a_first} {sep}", f"{a_second} [{kanji}]"
        else:
            tag = rng.choice(["02", "07", "24", "99", "404", "777", "OVA", "JP", "XL", "EX"])
            first, last = f"{sym} {a_first}", f"{a_second} {tag}"

        first, last = _cap_name(first, last)
        entry = f"{first}|{last}"
        if entry not in seen:
            seen.add(entry)
            anime_names.append(entry)

    rng.shuffle(hacker_names)
    rng.shuffle(anime_names)
    return _interleave(hacker_names, anime_names)


def _sanitize_username(raw: str) -> str:
    cleaned = re.sub(r"[^a-z0-9_]", "", raw.lower())
    cleaned = re.sub(r"_+", "_", cleaned).strip("_")
    if not cleaned or not cleaned[0].isalpha():
        cleaned = "x" + cleaned
    return cleaned[:32]


def generate_usernames(rng: random.Random, count: int) -> List[str]:
    """Generate `count` unique valid Telegram usernames (even=hacker, odd=anime)."""
    seen: Set[str] = set()
    hacker_users: List[str] = []
    anime_users: List[str] = []
    half = count // 2

    # 1. Hacker usernames
    while len(hacker_users) < half:
        p = rng.choice(HACKER_PREFIXES_USER)
        w1 = rng.choice(HACKER_FIRST).lower()
        w2 = rng.choice(HACKER_SECOND).lower()
        s = rng.choice(HACKER_SUFFIXES_USER)
        style = rng.randrange(5)

        if style == 0:
            cand = f"{p}_{w1}_{s}"
        elif style == 1:
            cand = f"{w1}_{w2}_{s}"
        elif style == 2:
            cand = f"{p}{w1}_{s}"
        elif style == 3:
            num = rng.randint(10, 9999)
            cand = f"{w1}_{s}_{num}"
        else:
            cand = f"{w1}_{p}_{w2}"

        cand = _sanitize_username(cand)
        if USERNAME_RE.match(cand) and "__" not in cand and not cand.endswith("_") and cand not in seen:
            seen.add(cand)
            hacker_users.append(cand)

    # 2. Anime usernames
    while len(anime_users) < count - half:
        a1 = rng.choice(ANIME_NAMES).lower()
        a2 = rng.choice(ANIME_SURNAMES_TITLES).lower()
        s = rng.choice(ANIME_SUFFIXES_USER)
        style = rng.randrange(5)

        if style == 0:
            cand = f"{a1}_{a2}_{s}"
        elif style == 1:
            cand = f"{a1}_{s}_{rng.randint(10, 999)}"
        elif style == 2:
            cand = f"x_{a1}_{a2}"
        elif style == 3:
            cand = f"{a1}_{a2}{rng.randint(10, 99)}"
        else:
            prefix = rng.choice(["kuro", "shiro", "void", "neko", "kami", "dark", "cyber", "neo", "otaku", "zen"])
            cand = f"{prefix}_{a1}_{s}"

        cand = _sanitize_username(cand)
        if USERNAME_RE.match(cand) and "__" not in cand and not cand.endswith("_") and cand not in seen:
            seen.add(cand)
            anime_users.append(cand)

    rng.shuffle(hacker_users)
    rng.shuffle(anime_users)
    return _interleave(hacker_users, anime_users)


def generate_bios(rng: random.Random, count: int) -> List[str]:
    """Generate `count` unique cool Telegram bios <= 70 chars (even=hacker, odd=anime)."""
    seen: Set[str] = set()
    hacker_bios: List[str] = []
    anime_bios: List[str] = []
    half = count // 2

    # 1. Hacker bios
    while len(hacker_bios) < half:
        prompt = rng.choice(HACKER_PROMPTS)
        clause = rng.choice(HACKER_CLAUSES)
        tail = rng.choice(HACKER_TAILS)
        style = rng.randrange(3)

        if style == 0:
            cand = f"{prompt} {clause}{tail}"
        elif style == 1:
            cand = f"{clause.capitalize()}{tail}"
        else:
            tag = rng.choice(HACKER_HEX_TAGS)
            cand = f"{tag} // {clause}{tail}"

        cand = " ".join(cand.split()).strip()
        if 8 <= len(cand) <= MAX_BIO_LEN and cand not in seen:
            seen.add(cand)
            hacker_bios.append(cand)

    # 2. Anime-lover bios
    while len(anime_bios) < count - half:
        opener = rng.choice(ANIME_OPENERS)
        clause = rng.choice(ANIME_CLAUSES)
        tail = rng.choice(ANIME_TAILS)
        style = rng.randrange(3)

        if style == 0:
            cand = f"{opener} {clause}{tail}"
        elif style == 1:
            cand = f"{clause.capitalize()}{tail}"
        else:
            hero = rng.choice(ANIME_NAMES)
            cand = f"{opener} {clause} ({hero}){tail}"

        cand = " ".join(cand.split()).strip()
        if 8 <= len(cand) <= MAX_BIO_LEN and cand not in seen:
            seen.add(cand)
            anime_bios.append(cand)

    rng.shuffle(hacker_bios)
    rng.shuffle(anime_bios)
    return _interleave(hacker_bios, anime_bios)


def main() -> None:
    DATA_DIR.mkdir(parents=True, exist_ok=True)
    rng = random.Random(20261130)

    names = generate_names(rng, TARGET_COUNT)
    usernames = generate_usernames(rng, TARGET_COUNT)
    bios = generate_bios(rng, TARGET_COUNT)

    (DATA_DIR / "names.txt").write_text("\n".join(names) + "\n", encoding="utf-8")
    (DATA_DIR / "usernames.txt").write_text("\n".join(usernames) + "\n", encoding="utf-8")
    (DATA_DIR / "bios.txt").write_text("\n".join(bios) + "\n", encoding="utf-8")

    print(f"Generated {len(names)} names -> {DATA_DIR / 'names.txt'}")
    print(f"Generated {len(usernames)} usernames -> {DATA_DIR / 'usernames.txt'}")
    print(f"Generated {len(bios)} bios -> {DATA_DIR / 'bios.txt'}")
    print("Sample names:", names[:5])
    print("Sample usernames:", usernames[:5])
    print("Sample bios:", bios[:5])


if __name__ == "__main__":
    main()
