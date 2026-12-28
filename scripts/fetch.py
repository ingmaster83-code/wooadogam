# -*- coding: utf-8 -*-
"""국립수목원 식물·버섯·곤충 도감(상세 포함) + 해양생물자원관 종정보 → data/*.json.gz
   중간에 끊겨도 다시 실행하면 data/part/ 에서 이어받는다."""
import sys, json, gzip, re, html, pathlib, time, concurrent.futures as cf, xml.etree.ElementTree as ET
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
from api import call, LimitExceeded

ROOT = pathlib.Path(__file__).resolve().parent.parent
PART = ROOT / "data" / "part"

def clean(s):
    s = html.unescape(s or "").replace("\r", "")
    s = re.sub(r"<br\s*/?>", "\n", s, flags=re.I)
    s = re.sub(r"</?[a-zA-Z][^>]{0,80}>", "", s)
    return "\n".join(x.strip() for x in s.split("\n") if x.strip())

def items(body):
    root = ET.fromstring(body.encode("utf-8"))
    out = [{c.tag: clean(c.text) for c in it} for it in root.iter("item")]
    total = root.find(".//totalCount")
    if total is None: total = root.find(".//TotalCount")
    return out, int(total.text) if total is not None and total.text else len(out)

def get(path, **kw):
    for i in range(5):
        try:
            return items(call(path, **kw))
        except ET.ParseError:
            time.sleep(3 * (i + 1))
    raise RuntimeError("XML 오류 " + path)

def listing(path, per=1000, **kw):
    rows, total = get(path, pageNo=1, numOfRows=per, **kw)
    n = 2
    while len(rows) < total:
        more, _ = get(path, pageNo=n, numOfRows=per, **kw)
        if not more: break
        rows += more; n += 1
    return rows

def dump(path, obj):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes(gzip.compress(json.dumps(obj, ensure_ascii=False, separators=(",", ":")).encode("utf-8"), 9, mtime=0))

def load(path, default):
    return json.loads(gzip.decompress(path.read_bytes())) if path.exists() else default

# 상세를 받았는지 판별하는 필드(목록에는 없는 것)
DETAIL = {"plant": ("shpe", "dstrb", "rrngType", "grwEvrntDesc", "engNm", "useMthdDesc", "orplcNm"),
          "fungi": ("shpe", "grwEvrntDesc", "fngsPrpseTpcdNm"),
          "insect": ("ordKorNm", "gnrlDsrct"),
          "bird": ("gnrlSpftrCont", "eclgDpftrCont", "anmlOrdKorNm")}

def with_details(kind, svc, listop, infoop, idkey, reqkey, **listkw):
    out = ROOT / "data" / (kind + ".json.gz")
    lst = listing("1400119/%s/%s" % (svc, listop), **(listkw or dict(reqSearchWrd="", st=1)))
    done = load(PART / (kind + ".json.gz"), {})
    for r in load(out, []):          # CI에는 part 가 없으므로 저장된 결과에서 이어받는다
        if r.get(idkey) not in done and any(r.get(k) for k in DETAIL[kind]):
            done[r[idkey]] = r
    todo = [r for r in lst if r.get(idkey) and r[idkey] not in done]
    print(kind, "list", len(lst), "todo", len(todo), flush=True)
    def one(r):
        d, _ = get("1400119/%s/%s" % (svc, infoop), **{reqkey: r[idkey]})
        return r[idkey], (d[0] if d else {})
    fail = 0
    with cf.ThreadPoolExecutor(6) as ex:
        futs = [ex.submit(one, r) for r in todo]
        for i, f in enumerate(cf.as_completed(futs), 1):
            try:
                k, d = f.result(); done[k] = d
            except LimitExceeded:
                print(kind, "일일 한도 도달", flush=True)
                for x in futs: x.cancel()
                break
            except Exception as e:
                fail += 1
                if fail <= 3: print(" 실패", type(e).__name__, str(e)[:80], flush=True)
            if i % 500 == 0:
                dump(PART / (kind + ".json.gz"), done); print(" ", kind, i, "/", len(todo), flush=True)
    dump(PART / (kind + ".json.gz"), done)
    merged = []
    for r in lst:
        d = dict(r); d.update({k: v for k, v in done.get(r.get(idkey), {}).items() if v})
        merged.append({k: v for k, v in d.items() if v})
    dump(out, merged)
    print(kind, "saved", len(merged), "with detail", sum(1 for r in lst if done.get(r.get(idkey))), "fail", fail, flush=True)

def marine():
    if (ROOT / "data" / "marine.json.gz").exists():
        return
    rows = listing("B553482/mbrisdataview3/taxonlist3")
    dump(ROOT / "data" / "marine.json.gz", [{k: v for k, v in r.items() if v} for r in rows])
    print("marine saved", len(rows), flush=True)

if __name__ == "__main__":
    for step in (marine,
                 lambda: with_details("bird", "BirdService", "birdIlstrSearch", "birdIlstrInfo", "anmlSpecsId", "q1", sw="", st=1),
                 lambda: with_details("fungi", "FungiService", "fngsPilbkSearch", "fngsPilbkInfo", "fngsPilbkNo", "reqFngsPilbkNo"),
                 lambda: with_details("insect", "InsectService", "insectPilbkSearch", "insectPilbkInfo", "insctPilbkNo", "reqInsctPilbkNo"),
                 lambda: with_details("plant", "PlantResource", "plantPilbkSearch", "plantPilbkInfo", "plantPilbkNo", "reqPlantPilbkNo")):
        try:
            step()
        except Exception as e:
            print("단계 실패", type(e).__name__, str(e)[:120], flush=True)
    (ROOT / "data" / "asof.txt").write_text(time.strftime("%Y-%m-%d"))
    print("done", flush=True)
