"""writing-sdd-blueprints 형식 스펙을 kiroto 형식으로 옮길 때 쓰는 조사·검사 도구.

scan  <docs/specs>      폴더마다 형식, 작업 상태, 알맞은 이전 수준을 추정한다
check <docs/specs/기능>  옮긴 결과를 kiroto 형식과 원본(git 또는 _blueprint/)에 대조한다
"""
import json
import re
import subprocess
import sys
from pathlib import Path

DOCS = ("requirements.md", "design.md", "tasks.md")
PHASES = ("initialized", "requirements-generated", "design-generated", "tasks-generated")
REQ_ID = r"(?:NFR|FR|REQ|AC|R)-?[A-Z]{0,2}\d+(?:[.-]\d+)*[a-z]?"
TASK_ID = r"(?:Task\s+\d+(?:\.\d+)?|[A-Z]{1,2}(?:-[A-Z])?-?\d+(?:[.-]\d+)*[a-z]?)"
LEAD = r"^\s{0,3}(?P<mark>#{2,4}\s+|[-*]\s+|\|\s*|\d+\.\s+)(?:\[(?P<box>[ xX])\]\s+)?(?P<pre>[^\w\[|]*)"
OLD_TASK = re.compile(LEAD + rf"(?P<id>{TASK_ID})(?![\w/])")
OLD_REQ = re.compile(LEAD + rf"(?P<id>{REQ_ID})(?![\w/])")
MARKS = {"✅": "done", "⬜": "pending", "🔄": "pending", "🔶": "pending", "⛔": "pending", "❌": "pending"}
MARK = re.compile("[" + "".join(MARKS) + "]")
NEW_TASK = re.compile(r"^- \[(?P<box>[ x])\]\*? (?P<num>\d+(?:\.\d+)?)\.?(?: \(P\))? (?P<title>.+)$")
FOLLOW = "## Manual Follow-ups"
DEPLOY = re.compile(r"배포|발송 (?:재개|시작)|운영 (?:확인|반영)|\bdeploy\b|cutover", re.I)


def norm(task_id):
    return re.sub(r"\s+", " ", task_id).strip()


def unfenced(text):
    """코드 블록을 빈 줄로 바꾼다. 줄 번호는 유지한다."""
    out, fence = [], False
    for line in text.splitlines():
        if re.match(r"^\s*(```|~~~)", line):
            fence = not fence
            out.append("")
        else:
            out.append("" if fence else line)
    return out


def row_state(line, box, pre=""):
    """취소선, 체크박스, 앞머리 표시, 표의 상태 칸, 제목 순서로 본다. 본문 속 ✅는 상태가 아니다."""
    if "~~" in pre or re.search(r"—\s*(?:Q\d+로\s*)?(?:폐기|삭제|취소)", line) \
            or re.match(rf"{LEAD}{TASK_ID}[^\w(]*\((?:v[\d.]+에서\s*)?(?:폐기|삭제|취소)", line):
        return "retired"
    if box:
        return "done" if box.lower() == "x" else "pending"
    if MARK.search(pre):
        return MARKS[MARK.search(pre)[0]]
    if line.lstrip().startswith("|"):
        for cell in reversed([c.strip() for c in line.strip().strip("|").split("|")][1:]):
            if re.match(r"\**(?:폐기|취소)", cell):
                return "retired"
            if MARK.match(cell.lstrip("*")):
                return MARKS[cell.lstrip("*")[0]]
            if re.match(r"\**(?:완료|done)\b", cell, re.I):
                return "done"
    elif line.startswith("#") and MARK.search(line):
        return MARKS[MARK.findall(line)[-1]]
    return "unknown"


def parse_old_tasks(text):
    """[{id, state, line, title, open_steps}]

    과제는 제목, 목록, 표 어디에나 있다. 번호가 T로 시작하지 않으면(A1, U0.1 등) 상태 표시나
    하위 단계가 있을 때만 과제로 본다. 번호 없는 최상위 체크 항목은 id가 None이다.
    """
    tasks, known, current, lines = [], {}, None, unfenced(text)

    def add(tid, state, no, line, heading):
        old = known.get(tid) if tid else None
        if old:
            if old["state"] == "unknown" and not old["steps"]:
                old.update(state=state, line=no, title=line.strip()[:110], heading=heading)
            return old
        task = {"id": tid, "state": state, "line": no, "title": line.strip()[:110],
                "heading": heading, "steps": [], "children": 0}
        tasks.append(task)
        if tid:
            known[tid] = task
        return task

    for no, line in enumerate(lines, 1):
        heading, m = line.startswith("#"), OLD_TASK.match(line)
        if heading and not m:
            current = None
        if m:
            tid, state = norm(m["id"]), row_state(line, m["box"], m["pre"])
            if heading:
                after = next((x for x in lines[no:no + 3] if x.strip()), "")
                if state == "unknown" and MARK.match(after):
                    state = MARKS[after[0]]
                current = add(tid, state, no, line, True)
                continue
            if state != "unknown" or re.match(r"T(?:ask\s+)?-?\w*\d", tid):
                known_before = tid in known
                add(tid, state, no, line, False)
                if current and not known_before and re.match(re.escape(current["id"]) + r"[.-]", tid):
                    current["children"] += 1
                continue
        item = re.match(r"^(?P<indent>\s*)[-*]\s+(?:\[(?P<box>[ xX])\]\s+)?(?P<pre>[^\w\[|]*)", line)
        state = row_state(line, item["box"], item["pre"]) if item else "unknown"
        if state == "unknown":
            continue
        if current:
            current["steps"].append(state)
        elif not item["indent"]:
            add(None, state, no, line, False)

    result = []
    for task in tasks:
        steps = task.pop("steps")
        task["open_steps"] = steps.count("pending")
        if task["state"] == "unknown" and steps:
            task["state"] = "pending" if "pending" in steps else "done"
        is_task = not task["id"] or re.match(r"T(?:ask\s+)?-?\w*\d", task["id"])
        if task["children"] and not steps or task["state"] == "unknown" and not is_task:
            continue  # 하위 번호가 따로 있는 묶음 제목이거나, 과제가 아닌 표·제목
        result.append(task)
    return result


def parse_old_requirements(text):
    """원본이 정의한 요구사항 번호. 제목 아래 번호 목록은 '제목번호.항목'으로 편다."""
    ids, parent, children = [], None, set()
    for line in unfenced(text):
        m = OLD_REQ.match(line)
        if m:
            rid = m["id"]
            if rid not in ids:
                ids.append(rid)
            if line.lstrip().startswith("#"):
                parent = rid
            continue
        if re.match(r"^#{1,4}\s", line):
            parent = None
        item = re.match(r"^(\d+)\.\s", line)
        if parent and item:
            ids.append(f"{parent}.{item[1]}")
            children.add(parent)
    parents = {i for i in ids if any(o != i and re.match(re.escape(i) + r"[.-]\d", o) for o in ids)}
    return [i for i in ids if i not in parents | children]


def scan(root):
    if not Path(root).is_dir():
        sys.exit(f"오류: {root} 폴더가 없다")
    home = Path.home() / ".claude/plugins/cache/kiroto/kiroto"
    found = sorted(home.glob("*/templates/specs"), key=lambda p: p.stat().st_mtime)
    print(f"kiroto 설치 위치: {found[-1].parent.parent if found else '찾지 못함 — 플러그인을 먼저 설치한다'}\n")
    print("| 스펙 | 문서 | 완료/남음/폐기/불명 | 추정 수준 | 남거나 불명인 과제 |")
    print("|---|---|---|---|---|")
    for folder in sorted(p for p in Path(root).iterdir() if p.is_dir()):
        names = {p.name for p in folder.iterdir()}
        if "spec.json" in names:
            print(f"| {folder.name} | spec.json 있음 | | 이미 kiroto | |")
            continue
        if not names & set(DOCS):
            if "roadmap.md" in names:
                print(f"| {folder.name} | roadmap | | 로드맵 | |")
            continue
        have = "".join(d[0] for d in DOCS if d in names) + ("i" if "implemented.md" in names else "")
        if "tasks.md" not in names:
            print(f"| {folder.name} | {have} | | 부분 전환 또는 등록(tasks.md 없음, 구현 여부 확인) | |")
            continue
        tasks = parse_old_tasks((folder / "tasks.md").read_text(encoding="utf-8"))
        count = {s: sum(t["state"] == s for t in tasks) for s in ("done", "pending", "retired", "unknown")}
        left = [t for t in tasks if t["state"] in ("pending", "unknown") or (t["state"] == "done" and t["open_steps"])]
        level = "등록" if tasks and not left else "전환" if count["pending"] else "직접 읽고 판단"
        sample = ", ".join(f"{t['id'] or '(번호 없음)'}@{t['line']}" for t in left[:6]) + (" …" if len(left) > 6 else "")
        print(f"| {folder.name} | {have} | {count['done']}/{count['pending']}/{count['retired']}/{count['unknown']} | {level} | {sample} |")


def original(folder, commit, name):
    backup = folder / "_blueprint" / name
    if backup.exists():
        return backup.read_text(encoding="utf-8")
    if not commit:
        return None
    run = subprocess.run(["git", "-C", str(folder), "show", f"{commit}:./{name}"], capture_output=True)
    return run.stdout.decode("utf-8") if run.returncode == 0 else None


def tagged(line):
    """줄에 남긴 옛 번호: '… [FR-1.2, T3]'"""
    return {norm(t) for group in re.findall(r"\[([^\[\]]+)\]", line)
            for t in re.split(r"\s*,\s*", group) if re.fullmatch(f"{REQ_ID}|{TASK_ID}", norm(t))}


def check(folder):
    folder, errors, warns = Path(folder), [], []
    spec_path = folder / "spec.json"
    if not spec_path.exists():
        sys.exit("오류: spec.json이 없다")
    spec = json.loads(spec_path.read_text(encoding="utf-8"))
    info = spec.get("migrated_from", {})
    if spec.get("feature_name") != folder.name:
        errors.append(f"spec.json feature_name이 폴더 이름과 다르다: {spec.get('feature_name')}")
    if spec.get("phase") not in PHASES:
        errors.append(f"spec.json phase가 kiroto 값이 아니다: {spec.get('phase')}")
    for doc, key in zip(DOCS, ("requirements", "design", "tasks")):
        state = spec.get("approvals", {}).get(key)
        if not isinstance(state, dict) or set(state) != {"generated", "approved"}:
            errors.append(f"spec.json approvals.{key}에는 generated와 approved가 있어야 한다")
        elif state["generated"] != (folder / doc).exists():
            errors.append(f"spec.json approvals.{key}.generated가 {doc} 유무와 다르다")
    if info.get("level") not in ("registered", "converted"):
        errors.append("spec.json migrated_from.level은 registered 또는 converted여야 한다")
    if info.get("level") == "registered" and not info.get("note"):
        errors.append("등록 수준이면 spec.json migrated_from.note에 구현 상태와 확장 전 전환이 필요하다는 점을 적는다")

    olds = {d: original(folder, info.get("source_commit"), d) for d in DOCS}
    news = {d: (folder / d).read_text(encoding="utf-8") if (folder / d).exists() else None for d in DOCS}
    for doc in DOCS:
        if news[doc] is not None and olds[doc] is None:
            errors.append(f"{doc}의 원본을 찾지 못했다(source_commit 또는 _blueprint/ 확인)")

    if info.get("level") == "registered":
        for doc in DOCS:
            if olds[doc] is not None and news[doc] is not None and olds[doc].split() != news[doc].split():
                errors.append(f"등록 수준인데 {doc} 본문이 원본과 다르다")
    else:
        check_converted(folder, olds, news, errors, warns)

    for label, items in (("오류", errors), ("경고", warns)):
        print(f"{label} {len(items)}건")
        for item in items:
            print(f"  - {item}")
    sys.exit(1 if errors else 0)


def check_converted(folder, olds, news, errors, warns):
    notes = folder / "migration.md"
    dropped = notes.read_text(encoding="utf-8") if notes.exists() else ""
    if not dropped:
        errors.append("migration.md가 없다")
    explained = {norm(x) for x in re.findall(f"{REQ_ID}|{TASK_ID}", dropped)}

    criteria = set()
    if news["requirements.md"]:
        expect, area, tags = 1, None, set()
        in_criteria = False
        for no, line in enumerate(unfenced(news["requirements.md"]), 1):
            head = re.match(r"^### Requirement (\d+): \S", line)
            if head:
                area, in_criteria = int(head[1]), False
                if area != expect:
                    errors.append(f"requirements.md:{no} Requirement 번호가 이어지지 않는다({expect} 자리에 {area})")
                expect = area + 1
            elif re.match(r"^## ", line):
                area, in_criteria = None, False
            elif line.startswith("#### Acceptance Criteria"):
                in_criteria = True
            item = re.match(r"^(\d+)\. (.+)", line)
            if area and in_criteria and item:
                criteria.add(f"{area}.{item[1]}")
                if not re.match(r"(?:When|If|While|Where|The)\b", item[2]) or " shall " not in item[2]:
                    errors.append(f"requirements.md:{no} EARS 형식이 아니다: {item[2][:60]}")
            tags |= tagged(line)
        for n in range(1, expect):
            if not any(c.startswith(f"{n}.") for c in criteria):
                errors.append(f"Requirement {n}에 승인 기준이 없다")
        if olds["requirements.md"]:
            old_ids = parse_old_requirements(olds["requirements.md"])
            missing = [i for i in old_ids if i not in tags | explained]
            if missing:
                errors.append(f"옮긴 곳을 알 수 없는 옛 요구사항 {len(missing)}/{len(old_ids)}: {', '.join(missing[:20])}")
            if not old_ids:
                warns.append("원본 요구사항에 번호가 없다. 항목 수를 직접 대조한다")

    if news["design.md"]:
        body = news["design.md"].splitlines()
        for section in ("## Boundary Commitments", "## File Structure Plan", "## Requirements Traceability"):
            if section not in [b.strip() for b in body]:
                errors.append(f"design.md에 '{section}' 절이 없다")
        if olds["design.md"]:
            lost = [h for h in unfenced(olds["design.md"]) if re.match(r"^#{1,4} ", h) and h not in body]
            for heading in lost:
                errors.append(f"design.md에서 원래 제목이 사라졌거나 바뀌었다: {heading[:80]}")

    if news["tasks.md"]:
        check_tasks(olds["tasks.md"], news["tasks.md"], criteria, explained, errors, warns)


def check_tasks(old, new, criteria, explained, errors, warns):
    tasks, current, where, section = {}, None, {}, ""
    for no, line in enumerate(unfenced(new), 1):
        if line.startswith("#"):
            section, current = line.strip(), None
        m = NEW_TASK.match(line)
        if m:
            if m["num"] in tasks:
                errors.append(f"tasks.md:{no} 작업 번호 {m['num']}이 겹친다")
            current = tasks[m["num"]] = {"done": m["box"] == "x", "line": no, "title": m["title"], "body": []}
        elif re.match(r"^\s*[-*] \[[ xX]\]", line):
            errors.append(f"tasks.md:{no} kiroto 형식이 아닌 체크박스: {line.strip()[:70]}")
        elif current is not None and line.strip():
            current["body"].append(line.strip())
        for tid in tagged(line):
            state = "manual" if section == FOLLOW else ("done" if m["box"] == "x" else "pending") if m else None
            if state:
                where.setdefault(tid, set()).add(state)
        if re.match(r"^#{2,4} .*\b(?:Task \d+|T\d+)\b", line) or re.search(r"[⬜🔄]", line):
            errors.append(f"tasks.md:{no} 옛 표기가 남았다: {line.strip()[:70]}")

    covered, depends = set(), {}
    for num, task in tasks.items():
        group = "." not in num and any(k.startswith(num + ".") for k in tasks)
        text = "\n".join(task["body"])
        refs = re.findall(r"_Requirements:\s*([^_]+)_", text)
        ids = {r.strip() for group_ in refs for r in group_.split(",") if r.strip()}
        for rid in sorted(ids):
            if rid not in criteria and not any(c.startswith(rid + ".") for c in criteria):
                errors.append(f"작업 {num}이 없는 요구사항 {rid}를 가리킨다")
        covered |= {c for c in criteria if c in ids or c.split(".")[0] in ids}
        depends[num] = [d.strip() for g in re.findall(r"_Depends:\s*([^_]+)_", text) for d in g.split(",") if d.strip()]
        for dep in depends[num]:
            if dep not in tasks:
                errors.append(f"작업 {num}의 _Depends:_ {dep}가 없다")
        if group:
            children = [tasks[k]["done"] for k in tasks if k.startswith(num + ".")]
            if task["done"] != all(children):
                errors.append(f"묶음 작업 {num}의 완료 표시가 하위 작업과 맞지 않는다")
        elif not task["done"]:
            if "." not in num:
                errors.append(f"남은 작업 {num}은 {num}.1처럼 하위 번호로 쓴다(/kiroto-impl은 X.Y만 실행한다)")
            if not refs:
                errors.append(f"남은 작업 {num}에 _Requirements:_가 없다")
            if DEPLOY.search(task["title"]):
                warns.append(f"tasks.md:{task['line']} 남은 작업 {num}이 배포·운영 작업으로 보인다. '{FOLLOW}'로 옮길지 확인: {task['title'][:60]}")

    def loops(num, path):
        return num in path or any(loops(d, path | {num}) for d in depends.get(num, []))
    for num in depends:
        if loops(num, frozenset()):
            errors.append(f"작업 {num}의 _Depends:_가 순환한다")
            break
    missing = sorted(criteria - covered, key=lambda c: [int(x) for x in c.split(".")])
    if missing:
        warns.append(f"어느 작업도 가리키지 않는 요구사항 {len(missing)}/{len(criteria)}: {', '.join(missing[:20])}")

    if old:
        for task in parse_old_tasks(old):
            tid = task["id"]
            parent = re.sub(r"[.-]\d+[a-z]?$", "", tid or "")
            states = where.get(tid or "") or where.get(parent, set())
            if tid is None:
                if task["state"] != "done":
                    warns.append(f"원본 tasks.md:{task['line']} 번호 없는 남은 항목, 옮겼는지 확인: {task['title'][:70]}")
            elif not states:
                if not {tid, parent} & explained:
                    errors.append(f"옛 작업 {tid}(원본 {task['line']}행, {task['state']})가 옮긴 문서에 없다")
            elif task["state"] == "done" and not task["open_steps"] and "pending" in states:
                warns.append(f"옛 작업 {tid}은 완료였는데 남은 작업으로 옮겼다")
            elif task["state"] in ("pending", "unknown") and states == {"done"}:
                warns.append(f"옛 작업 {tid}은 {task['state']}였는데 완료로 옮겼다. 근거를 migration.md에 적었는지 확인")


if __name__ == "__main__":
    if len(sys.argv) != 3 or sys.argv[1] not in ("scan", "check"):
        sys.exit(__doc__)
    {"scan": scan, "check": check}[sys.argv[1]](sys.argv[2])
