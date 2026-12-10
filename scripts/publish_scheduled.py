"""event-queue 의 예약 글 중 시각이 된 것을 event 로 옮긴다. 표준 라이브러리만 쓴다.

  publish  --queue Q --event E --ids-out F [--now ISO]   시각이 된 글을 E 에 쓰고, 처리한 id 를 F 에 적는다
  unqueue  --queue Q --ids-file F                         F 의 id 를 대기열에서 지운다(E push 성공 뒤에만 부른다)

로그는 public 저장소에 남는다 → id·건수만 찍고 제목·본문·파일 이름은 찍지 않는다.
"""
import argparse
import json
import re
import shutil
import sys
from datetime import datetime, timezone
from pathlib import Path

ID_RE = re.compile(r"\d{8}-[a-z0-9]{6}")
INDEX_KEYS = ("id", "lang", "title", "tags", "start", "end", "pinned", "author", "publishedAt", "updatedAt", "excerpt")


def parse_time(s):
    dt = datetime.fromisoformat(s)
    if dt.tzinfo is None:
        raise ValueError("시간대 없는 시각")
    return dt


def load_queue(queue_dir):
    """(글 목록, 못 읽은 건수). 파일 이름 = id 이고 형식이 맞는 것만."""
    d = Path(queue_dir) / "queue"
    items, bad = [], 0
    if not d.is_dir():
        return items, bad
    for f in sorted(d.glob("*.json")):
        try:
            p = json.loads(f.read_text(encoding="utf-8"))
            if not ID_RE.fullmatch(str(p.get("id", ""))) or f.stem != p["id"]:
                raise ValueError
            parse_time(p["publishAt"])
            items.append(p)
        except (ValueError, KeyError, TypeError, AttributeError):
            bad += 1
    return items, bad


def due(items, now):
    return [p for p in items if parse_time(p["publishAt"]) <= now]


def _published(p):
    out = {k: v for k, v in p.items() if k != "publishAt"}
    out["publishedAt"] = p["publishAt"]
    return out


def publish_one(p, queue_dir, event_dir):
    """새로 썼으면 True, 이미 공개돼 있으면 False."""
    target = Path(event_dir) / "posts" / f"{p['id']}.json"
    if target.exists():
        return False
    src = Path(queue_dir) / "queue" / "img" / p["id"]
    if src.is_dir():
        shutil.copytree(src, Path(event_dir) / "img" / p["id"], dirs_exist_ok=True)
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_text(json.dumps(_published(p), ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
    return True


def update_index(event_dir, posts):
    path = Path(event_dir) / "posts" / "index.json"
    idx = json.loads(path.read_text(encoding="utf-8")) if path.exists() else []
    ids = {p["id"] for p in posts}
    idx = [e for e in idx if e["id"] not in ids]
    idx += [{k: _published(p).get(k) for k in INDEX_KEYS} for p in posts]
    idx.sort(key=lambda e: parse_time(e["publishedAt"]), reverse=True)
    path.write_text(json.dumps(idx, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")


def run_publish(queue_dir, event_dir, now):
    items, bad = load_queue(queue_dir)
    if bad:
        print(f"bad={bad}", file=sys.stderr)
    ready = due(items, now)
    new = [p for p in ready if publish_one(p, queue_dir, event_dir)]
    if new:
        update_index(event_dir, new)
    return [p["id"] for p in ready]  # 이미 공개돼 있던 것도 대기열에서 지워야 하므로 포함


def run_unqueue(queue_dir, ids):
    for pid in ids:
        if not ID_RE.fullmatch(pid):
            continue
        f = Path(queue_dir) / "queue" / f"{pid}.json"
        if f.exists():
            f.unlink()
        d = Path(queue_dir) / "queue" / "img" / pid
        if d.is_dir():
            shutil.rmtree(d)


def main(argv=None):
    ap = argparse.ArgumentParser()
    sub = ap.add_subparsers(dest="cmd", required=True)
    a = sub.add_parser("publish")
    a.add_argument("--queue", required=True)
    a.add_argument("--event", required=True)
    a.add_argument("--ids-out", required=True)
    a.add_argument("--now")
    b = sub.add_parser("unqueue")
    b.add_argument("--queue", required=True)
    b.add_argument("--ids-file", required=True)
    args = ap.parse_args(argv)
    if args.cmd == "publish":
        now = parse_time(args.now) if args.now else datetime.now(timezone.utc)
        ids = run_publish(args.queue, args.event, now)
        Path(args.ids_out).write_text("\n".join(ids) + ("\n" if ids else ""), encoding="utf-8")
        print(f"published={len(ids)} ids={','.join(ids)}")
    else:
        f = Path(args.ids_file)
        ids = f.read_text(encoding="utf-8").split() if f.exists() else []
        run_unqueue(args.queue, ids)
        print(f"unqueued={len(ids)}")


if __name__ == "__main__":
    main()
