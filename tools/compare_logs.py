#!/usr/bin/env python3
"""对比 android.xlsx / iphone.xlsx 中作文与拼音题的事件特征（精简输出）。"""
import json
import sys
from collections import Counter, defaultdict
from openpyxl import load_workbook

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")

for fname in ("exports_test/android.xlsx", "exports_test/iphone.xlsx"):
    print("=" * 60)
    print(f"FILE: {fname}")
    wb = load_workbook(fname, read_only=True)
    ws = wb["action_log_detail"]
    rows = list(ws.iter_rows(values_only=True))
    header = rows[0]
    ev_counter = Counter()
    # 每个题型取第一个样本的关键事件
    targets = defaultdict(list)  # question_type -> [events]
    for r in rows[1:]:
        rec = dict(zip(header, r))
        qtype = str(rec.get("question_type") or "")
        event = str(rec.get("event") or "")
        detail = rec.get("event_detail_json") or ""
        try:
            d = json.loads(detail) if isinstance(detail, str) else (detail or {})
        except Exception:
            d = {"raw": detail}
        ev_counter[event] += 1
        if qtype in ("essay", "pinyin_input") and len(targets[qtype]) < 200:
            targets[qtype].append((event, d))
    print("event counts:", dict(ev_counter))
    for qtype, evs in targets.items():
        if not evs:
            continue
        print(f"--- {qtype} ({len(evs)} events) ---")
        for event, d in evs:
            if event in ("keydown", "compositionupdate", "compositionstart", "compositionend", "input", "beforeinput"):
                keep = {k: d[k] for k in d if k in ("key", "code", "data", "inputType", "value", "composing", "caretPos")}
                print(f"{event}: {json.dumps(keep, ensure_ascii=False)}")
    wb.close()
