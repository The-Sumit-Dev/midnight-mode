from concurrent.futures import ThreadPoolExecutor, as_completed
from datetime import datetime
import json
import os
import sys
import threading
import time
from urllib.parse import quote
import requests

TARGETS = [
    "https://mstk-2a8d1-default-rtdb.firebaseio.com",
    "https://sarshwatirahul-default-rtdb.firebaseio.com",
    "https://lalu786-default-rtdb.firebaseio.com",
    "https://shivakrk-default-rtdb.firebaseio.com",
    "https://tillu-ki-choti-lulli-default-rtdb.firebaseio.com",
    "https://akashkumar8525-3f446-default-rtdb.firebaseio.com",
    "https://demg-5b242-default-rtdb.firebaseio.com",
    "https://lalu-28b64-default-rtdb.firebaseio.com",
    "https://uditbaba-be884-default-rtdb.asia-southeast1.firebasedatabase.app",
    "https://losb-a714e-default-rtdb.firebaseio.com",
    "https://rk-admin-supar-panel-default-rtdb.firebaseio.com",
    "https://shivnagar-ff0d8-default-rtdb.firebaseio.com",
    "https://udihd-540b4-default-rtdb.firebaseio.com",
    "https://krishhh-default-rtdb.firebaseio.com",
    "https://angrejfdadmin-default-rtdb.firebaseio.com",
    "https://umesh-7ea51-default-rtdb.firebaseio.com",
    "https://gghh-4b86d-default-rtdb.firebaseio.com",
    "https://bigg-panal-36955-default-rtdb.firebaseio.com",
    "https://ravikishan-49fe4-default-rtdb.firebaseio.com",
    "https://loki-penal-11-default-rtdb.firebaseio.com",
    "https://msdhoni-6b092-default-rtdb.firebaseio.com",
    "https://mamu-6c4c2-default-rtdb.firebaseio.com",
    "https://kundan-39a42-default-rtdb.firebaseio.com",
    "https://kiran-af51e-default-rtdb.firebaseio.com",
    "https://sunil-3328e-default-rtdb.firebaseio.com",
    "https://goraam-ab141-default-rtdb.firebaseio.com",
    "https://ghjllhj-default-rtdb.firebaseio.com",
    "https://dhiraj7758-a3555-default-rtdb.firebaseio.com",
    "https://mukesh-da-default-rtdb.firebaseio.com",
    "https://amisha-das-default-rtdb.firebaseio.com",
    "https://lighat-f6298-default-rtdb.firebaseio.com",
    "https://priya-kumari-eb41b-default-rtdb.firebaseio.com",
    "https://puajsks96-default-rtdb.firebaseio.com",
    "https://kmf5-d527a-default-rtdb.firebaseio.com",
    "https://katil-bro-default-rtdb.firebaseio.com",
    "https://land-1ef03-default-rtdb.firebaseio.com",
    "https://free-4a821-default-rtdb.firebaseio.com",
    "https://sajamtiles-default-rtdb.firebaseio.com",
    "https://vinod-c5c3b-default-rtdb.firebaseio.com",
    "https://rakesh-42e97-default-rtdb.firebaseio.com",
    "https://amit-66516-default-rtdb.firebaseio.com",
    "https://pklk-admin-default-rtdb.firebaseio.com",
    "https://uuuu-3efec-default-rtdb.firebaseio.com",
    "https://indarjit-12903-default-rtdb.firebaseio.com",
    "https://diyabati-cc67f-default-rtdb.firebaseio.com",
    "https://kumar-a45b1-default-rtdb.firebaseio.com",
    "https://txf6g7g7guguvy-default-rtdb.firebaseio.com",
    "https://hospitalyell-27no-22augu-default-rtdb.firebaseio.com",
    "https://arti-9ffd0-default-rtdb.firebaseio.com",
    "https://personal-89997-default-rtdb.firebaseio.com",
    "https://admin-515ce-default-rtdb.firebaseio.com",
    "https://hshsndjd-ff778-default-rtdb.firebaseio.com",
    "https://abcd-34300-default-rtdb.firebaseio.com",
    "https://admin-1bf47-default-rtdb.firebaseio.com",
    "https://admin-98208-default-rtdb.firebaseio.com",
    "https://admin-panel-2272-default-rtdb.firebaseio.com",
    "https://admin-panel-cleint-60d91-default-rtdb.firebaseio.com",
    "https://adminpenal-bd78c-default-rtdb.firebaseio.com",
    "https://ajay-25f4a-default-rtdb.firebaseio.com",
    "https://alok-41254-default-rtdb.firebaseio.com",
    "https://amit-ka-7-default-rtdb.firebaseio.com",
    "https://amot-c5b50-default-rtdb.firebaseio.com",
    "https://antu-4141d-default-rtdb.firebaseio.com",
    "https://anshu-cf72c-default-rtdb.firebaseio.com",
    "https://aparajita-15ebb-default-rtdb.firebaseio.com",
    "https://aradhya-31a8d-default-rtdb.firebaseio.com",
    "https://atifhere-4354a-default-rtdb.firebaseio.com",
    "https://b7865590-b71ef-default-rtdb.firebaseio.com",
    "https://aya-baby-34912-default-rtdb.firebaseio.com",
    "https://badboy-8bf0f-default-rtdb.firebaseio.com",
    "https://bhaiji-app-default-rtdb.firebaseio.com",
    "https://biru-40e1f-default-rtdb.firebaseio.com",
    "https://bosobeta-default-rtdb.asia-southeast1.firebasedatabase.app",
    "https://can12-7e4ec-default-rtdb.firebaseio.com",
    "https://chodmuha-ef217-default-rtdb.firebaseio.com",
    "https://chod-patti-default-rtdb.firebaseio.com",
    "https://cyberfriend-49186-default-rtdb.firebaseio.com",
    "https://dakku-don-default-rtdb.firebaseio.com",
    "https://deepesh-randi-d0362-default-rtdb.firebaseio.com",
    "https://dilip-lore-default-rtdb.firebaseio.com",
    "https://do-admin-v19-default-rtdb.firebaseio.com",
    "https://do-admin-v26-default-rtdb.firebaseio.com",
    "https://do-admin-v28-default-rtdb.firebaseio.com",
    "https://do-admin-v4-default-rtdb.firebaseio.com",
    "https://do-admin-v6-default-rtdb.firebaseio.com",
    "https://do-admin-v8-default-rtdb.firebaseio.com",
    "https://do-admin-v9-default-rtdb.firebaseio.com",
    "https://dogledost2-default-rtdb.firebaseio.com",
    "https://ethyl56-5fe64-default-rtdb.firebaseio.com",
    "https://faka-dde37-default-rtdb.firebaseio.com",
    "https://gadiwala-7f08f-default-rtdb.asia-southeast1.firebasedatabase.app",
    "https://gbbbhh-3a444-default-rtdb.firebaseio.com",
    "https://gareebi-default-rtdb.firebaseio.com",
    "https://gojo-sec-default-rtdb.firebaseio.com",
    "https://hack-boss-9de0f-default-rtdb.asia-southeast1.firebasedatabase.app",
    "https://hdfc-cb2a6-default-rtdb.firebaseio.com",
    "https://hineyyy-16ec5-default-rtdb.firebaseio.com",
    "https://hospital-13no-8augu-default-rtdb.firebaseio.com",
    "https://janna-fa413-default-rtdb.firebaseio.com",
    "https://jamtara-a4fe8-default-rtdb.firebaseio.com",
    "https://januggj-808ad-default-rtdb.firebaseio.com",
    "https://jackie-7a125-default-rtdb.firebaseio.com",
    "https://jhatukismat-15c83-default-rtdb.firebaseio.com",
    "https://juhi-d605f-default-rtdb.firebaseio.com",
    "https://johntheedoon-default-rtdb.firebaseio.com",
    "https://kapil-2ba9a-default-rtdb.firebaseio.com",
    "https://kali-4610b-default-rtdb.firebaseio.com",
    "https://kali-of-default-rtdb.firebaseio.com",
    "https://kejsjsj-181b9-default-rtdb.firebaseio.com",
    "https://kajumyjann-default-rtdb.firebaseio.com",
    "https://kimatsic-default-rtdb.firebaseio.com",
    "https://khanpanel-c31a2-default-rtdb.firebaseio.com",
    "https://kiy-a8a88-default-rtdb.firebaseio.com",
    "https://kokpanda-f32a4-default-rtdb.firebaseio.com",
    "https://krish-lattu-default-rtdb.firebaseio.com",
    "https://kuatt876-default-rtdb.firebaseio.com",
    "https://kumar-4d93e-default-rtdb.firebaseio.com",
    "https://lalait-default-rtdb.firebaseio.com",
    "https://ladh-cb-default-rtdb.firebaseio.com",
    "https://lali-c74e2-default-rtdb.firebaseio.com",
    "https://lasthopepanel-default-rtdb.firebaseio.com",
    "https://loudaadmi-f5ab9-default-rtdb.firebaseio.com",
    "https://lol25-9cc11-default-rtdb.firebaseio.com",
    "https://m-panda-default-rtdb.firebaseio.com",
    "https://manju-9dd86-default-rtdb.firebaseio.com",
    "https://mafiyaboy-752c8-default-rtdb.firebaseio.com",
    "https://maxjoker98-d6292-default-rtdb.firebaseio.com",
    "https://meeera-7b5b5-default-rtdb.firebaseio.com",
    "https://milestone-29655-default-rtdb.asia-southeast1.firebasedatabase.app",
    "https://mithun-c197c-default-rtdb.firebaseio.com",
    "https://mmnishh-15c17-default-rtdb.firebaseio.com",
    "https://mojkelalelo-default-rtdb.firebaseio.com",
    "https://my-admin-02-default-rtdb.firebaseio.com",
    "https://my-admin-05-default-rtdb.firebaseio.com",
    "https://myoldmethod-default-rtdb.firebaseio.com",
    "https://myyy-2cf22-default-rtdb.firebaseio.com",
    "https://mycutiesimmu-default-rtdb.firebaseio.com",
    "https://mypnl01-ush-default-rtdb.firebaseio.com",
    "https://newproject-b2ea7-default-rtdb.asia-southeast1.firebasedatabase.app",
    "https://no-chori-default-rtdb.firebaseio.com",
    "https://offline-f65fe-default-rtdb.firebaseio.com",
    "https://pardhan-ji-c7296-default-rtdb.firebaseio.com",
    "https://patidar-7709b-default-rtdb.firebaseio.com",
    "https://patnapanel-9cd68-default-rtdb.firebaseio.com",
    "https://panell-00-default-rtdb.firebaseio.com",
    "https://pawan-5b027-default-rtdb.firebaseio.com",
    "https://penal-a93a8-default-rtdb.firebaseio.com",
    "https://pikachu-650de-default-rtdb.firebaseio.com",
    "https://plppppo-default-rtdb.firebaseio.com",
    "https://pm-awash94631-default-rtdb.firebaseio.com",
    "https://pmch-34970-default-rtdb.firebaseio.com",
    "https://pmyojana-7621e-default-rtdb.firebaseio.com",
    "https://pramod-panel-cleint-default-rtdb.firebaseio.com",
    "https://ponal2-default-rtdb.firebaseio.com",
    "https://prince-28541-default-rtdb.firebaseio.com",
    "https://proadmin-d029c-default-rtdb.firebaseio.com",
    "https://rahul-5c37e-default-rtdb.firebaseio.com",
    "https://rahul-plane-default-rtdb.firebaseio.com",
    "https://rahu-d6f42-default-rtdb.firebaseio.com",
    "https://rahult-6230c-default-rtdb.firebaseio.com",
    "https://raja-bhai-6a19d-default-rtdb.firebaseio.com",
    "https://rajop-29626-default-rtdb.firebaseio.com",
    "https://raniiii-default-rtdb.firebaseio.com",
    "https://randiwala-6258c-default-rtdb.firebaseio.com",
    "https://raju-b3e2b-default-rtdb.firebaseio.com",
    "https://ravan-aa04e-default-rtdb.firebaseio.com",
    "https://ravan-ap-default-rtdb.firebaseio.com",
    "https://ravan-id-default-rtdb.firebaseio.com",
    "https://refer-and-earn-c5740-default-rtdb.firebaseio.com",
    "https://rohit-d373c-default-rtdb.firebaseio.com",
    "https://rto-51-72c68-default-rtdb.firebaseio.com",
    "https://rto-challan-mkd-20-default-rtdb.firebaseio.com",
    "https://safi-b575f-default-rtdb.firebaseio.com",
    "https://samircc-4c78d-default-rtdb.firebaseio.com",
    "https://sanju-ji62-default-rtdb.firebaseio.com",
    "https://sanju-3068d-default-rtdb.firebaseio.com",
    "https://sanjay-da-new-default-rtdb.firebaseio.com",
    "https://sdryiecvh-default-rtdb.firebaseio.com",
    "https://shreya-b309e-default-rtdb.firebaseio.com",
    "https://sizzler-papa-default-rtdb.firebaseio.com",
    "https://sita-admin-default-rtdb.firebaseio.com",
    "https://sn14-ed78a-default-rtdb.firebaseio.com",
    "https://sniper-pass-default-rtdb.firebaseio.com",
    "https://soraj-89cc1-default-rtdb.firebaseio.com",
    "https://sumak-190b8-default-rtdb.firebaseio.com",
    "https://sundhaiii-default-rtdb.firebaseio.com",
    "https://suraj-525d6-default-rtdb.firebaseio.com",
    "https://sumitraj-9b125-default-rtdb.firebaseio.com",
    "https://taniya-setup-panel-default-rtdb.firebaseio.com",
    "https://taaaar-f97b6-default-rtdb.firebaseio.com",
    "https://tsus-e947c-default-rtdb.firebaseio.com",
    "https://twoo-2c7e8-default-rtdb.firebaseio.com",
    "https://vclub-d287b-default-rtdb.firebaseio.com",
    "https://verraaa-988c4-default-rtdb.firebaseio.com",
    "https://vsbsvs-default-rtdb.firebaseio.com",
    "https://vvvvlo-default-rtdb.firebaseio.com",
    "https://vivov-df9bb-default-rtdb.firebaseio.com",
]

NEEDLE_VARIANTS = [
    "+916003572121",
    "916003572121",
    "8630299321",
    "+91 6003572121",
    "6003 572121",
]
CLEAN_NEEDLES = [
    v.replace(" ", "").replace("-", "") for v in NEEDLE_VARIANTS
]

HEADERS = {
    "User-Agent": "Mozilla/5.0",
    "Accept": "application/json",
}

WORKERS = 16
HITS_FILE = "hits.jsonl"

PERIMETER_3X3 = [
    (0, 0), (0, 1), (0, 2),
    (1, 2), (2, 2), (2, 1),
    (2, 0), (1, 0),
]

state_lock = threading.Lock()
state = {
    "completed": 0,
    "total": len(TARGETS),
    "active": {},
    "last_status": "Starting workers...",
    "hits_count": 0,
    "frame": 0,
    "done": False,
}


def flatten(obj, prefix=""):
    items = {}
    if isinstance(obj, dict):
        for k, v in obj.items():
            path = f"{prefix}/{k}" if prefix else k
            items.update(flatten(v, path))
    elif isinstance(obj, list):
        for i, v in enumerate(obj):
            path = f"{prefix}[{i}]"
            items.update(flatten(v, path))
    else:
        items[prefix] = obj
    return items


def check_value(val):
    if val is None:
        return False
    s = str(val).replace(" ", "").replace("-", "")
    return any(needle in s for needle in CLEAN_NEEDLES)


def get_session():
    if not hasattr(thread_local, "session"):
        session = requests.Session()
        adapter = requests.adapters.HTTPAdapter(
            pool_connections=WORKERS, pool_maxsize=WORKERS * 2
        )
        session.mount("https://", adapter)
        session.mount("http://", adapter)
        session.headers.update(HEADERS)
        thread_local.session = session
    return thread_local.session


thread_local = threading.local()


def fetch_root(session, base_url):
    url = base_url.rstrip("/") + "/.json"
    try:
        r = session.get(url, timeout=10)
        if r.status_code == 200:
            return r.json(), "OK"
        return None, f"HTTP {r.status_code}"
    except requests.exceptions.ConnectionError:
        return None, "ConnErr"
    except requests.exceptions.Timeout:
        return None, "Timeout"
    except json.JSONDecodeError:
        return None, "BadJSON"
    except Exception as e:
        return None, type(e).__name__


def fetch_node(session, base_url, node_key):
    url = base_url.rstrip("/") + f"/{quote(node_key, safe='')}.json"
    try:
        r = session.get(url, timeout=10)
        if r.status_code == 200:
            return r.json()
    except Exception:
        pass
    return None


def record_hit(db_url, path, val):
    entry = {
        "time": datetime.now().isoformat(timespec="seconds"),
        "db": db_url,
        "path": path,
        "value": val,
    }
    with state_lock:
        state["hits_count"] += 1
        with open(HITS_FILE, "a", encoding="utf-8") as f:
            f.write(json.dumps(entry, ensure_ascii=False) + "\n")


def scan_one(idx, base_url):
    session = get_session()
    with state_lock:
        state["active"][idx] = base_url
        state["last_status"] = f"Checking #{idx + 1}: {base_url}"

    root, err = fetch_root(session, base_url)
    hits = []

    if root is not None:
        if not isinstance(root, dict):
            flat = flatten(root)
            hits = [(p, v) for p, v in flat.items() if check_value(v)]
        else:
            for node_key, node_val in root.items():
                if node_val is True or node_val is None:
                    node_val = fetch_node(session, base_url, node_key)
                if node_val is None:
                    continue
                flat = flatten(node_val, prefix=node_key)
                for p, v in flat.items():
                    if check_value(v):
                        hits.append((p, v))

    for path, val in hits:
        record_hit(base_url, path, val)

    with state_lock:
        state["active"].pop(idx, None)
        state["completed"] += 1
        short_name = base_url.replace("https://", "").split(".")[0]
        if hits:
            state["last_status"] = (
                f"HIT ({len(hits)}) in {short_name} -> saved to {HITS_FILE}"
            )
        elif err:
            state["last_status"] = f"{short_name} ({err}) -> next DB"
        else:
            state["last_status"] = f"{short_name} (no match) -> next DB"


def render_3x3(frame):
    grid = [["·" for _ in range(3)] for _ in range(3)]
    grid[1][1] = " "
    r, c = PERIMETER_3X3[frame % len(PERIMETER_3X3)]
    grid[r][c] = "■"
    return [f"[{row[0]} {row[1]} {row[2]}]" for row in grid]


def ui_loop(stop_event):
    lines_drawn = 0
    while not stop_event.is_set():
        with state_lock:
            comp = state["completed"]
            tot = state["total"]
            active_list = list(state["active"].values())
            last_st = state["last_status"]
            hits_cnt = state["hits_count"]
            frm = state["frame"]
            state["frame"] += 1

        sq = render_3x3(frm)
        preview_active = active_list[:3]
        extra = len(active_list) - len(preview_active)

        out_lines = [
            f"Progress : {comp}/{tot}   |   Hits: {hits_cnt}   |   Workers: {len(active_list)}/{WORKERS}",
            f"{sq[0]}   Status : {last_st[:70]}",
            f"{sq[1]}   Active : {preview_active[0] if preview_active else 'idle'}",
            f"{sq[2]}   More   : {preview_active[1] if len(preview_active) > 1 else '-'} {f'(+{extra} more)' if extra > 0 else ''}",
        ]

        if lines_drawn:
            sys.stdout.write(f"\033[{lines_drawn}A")
        for line in out_lines:
            sys.stdout.write("\r\033[K" + line + "\n")
        sys.stdout.flush()
        lines_drawn = len(out_lines)
        time.sleep(0.12)


def main():
    if os.name == "nt":
        os.system("")

    print(f"Starting parallel scan ({WORKERS} workers) -> hits saved to {HITS_FILE}\n")
    stop_event = threading.Event()
    ui_thread = threading.Thread(target=ui_loop, args=(stop_event,), daemon=True)
    ui_thread.start()

    try:
        with ThreadPoolExecutor(max_workers=WORKERS) as executor:
            futures = [
                executor.submit(scan_one, i, db) for i, db in enumerate(TARGETS)
            ]
            for fut in as_completed(futures):
                fut.result()
    except KeyboardInterrupt:
        with state_lock:
            state["last_status"] = "Interrupted by user (Ctrl+C). Finishing..."
    finally:
        stop_event.set()
        ui_thread.join(timeout=1.0)

    with state_lock:
        print(
            f"\nFinished: {state['completed']}/{state['total']} scanned | Total"
            f" hits: {state['hits_count']} | File: {HITS_FILE}"
        )


if __name__ == "__main__":
    main()