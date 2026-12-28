# -*- coding: utf-8 -*-
"""우아도감 정적 사이트 생성기 → _site/.  사용: python scripts/build_site.py  (data/*.json.gz 필요)
설명 자료가 있는 종만 개별 페이지를 만들고, 나머지는 과(科) 목록에 이름만 올린다."""
import sys, json, gzip, re, shutil, time, collections, pathlib
sys.stdout.reconfigure(encoding="utf-8")
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
from common import *

def load(k):
    p = ROOT / "data" / (k + ".json.gz")
    return json.loads(gzip.decompress(p.read_bytes())) if p.exists() else []
ASOF = (ROOT / "data" / "asof.txt").read_text().strip()

KINDS = {
    "plant": dict(label="식물", emoji="🌿", id="plantPilbkNo", name="plantGnrlNm", sci="plantSpecsScnm", fam="familyKorNm", faml="familyNm",
                  info=[("영어 이름", "engNm"), ("속", "genusKorNm"), ("생활형", "rrngType"), ("원산지", "orplcNm"), ("다른 이름", "notRcmmGnrlNm")],
                  sec=[("🌱 생김새", "shpe"), ("🗺️ 국내 분포", "dstrb"), ("🌏 해외 분포", "osDstrb"), ("🏞️ 자라는 환경", "grwEvrntDesc"),
                       ("✨ 특징", "spft"), ("🔎 비슷한 식물", "smlrPlntDesc"), ("🪴 번식 방법", "brdMthdDesc"), ("🧺 이용", "useMthdDesc"),
                       ("🛡️ 보호", "prtcPlnDesc"), ("🚜 재배 특성", "farmSpftDesc"), ("🐛 병해충", "bugInfo"), ("📝 참고", "note")]),
    "fungi": dict(label="버섯", emoji="🍄", id="fngsPilbkNo", name="fngsGnrlNm", sci="fngsScnm", fam="familyKorNm", faml="familyNm",
                  info=[("식·독 구분", "fngsPrpseTpcdNm"), ("생태", "fngsEclgTpcdNm"), ("발생 계절", "occrrSsnNm"), ("속", "genusKorNm"),
                        ("버섯 모양", "mshrmTpcdNm"), ("색", "mshrmColorCdNm"), ("자실체", "crpphFomTpcdNm")],
                  sec=[("🍄 생김새", "shpe"), ("🏞️ 나는 곳", "grwEvrntDesc"), ("🔬 현미경 특징", "microShpe")]),
    "insect": dict(label="곤충", emoji="🐞", id="insctPilbkNo", name="insctGnrlNm", sci="insctSpecsScnm", fam="familyKorNm", faml="familyNm",
                   info=[("목", "ordKorNm"), ("아과", "subFamilyKorNm"), ("속", "genusKorNm"), ("영어 이름", "insctEngNm")],
                   sec=[("🐞 일반 특징", "gnrlDsrct"), ("🌿 생태", "ecoDsrct"), ("🏞️ 서식", "habitDsrct"), ("📅 나타나는 시기", "emrgcEraDscrt"),
                        ("♂ 수컷", "maleDsrct"), ("♀ 암컷", "femaleDsrct"), ("🥚 알", "eggDsrct"), ("🐛 애벌레", "larvaDsrct"),
                        ("🫘 번데기", "pupaDsrct"), ("❄️ 겨울나기", "winterDsrct"), ("⚠️ 피해", "pestDsrct"), ("📝 참고", "referDsrct")]),
    "bird": dict(label="새", emoji="🐦", id="anmlSpecsId", name="anmlGnrlNm", sci="anmlScnm", fam="anmlFmlyKorNm", faml="anmlFmlyEngNm",
                 info=[("강", "anmlClsKorNm"), ("목", "anmlOrdKorNm"), ("속", "anmlGenusEngNm"), ("과 영문명", "anmlFmlyEngNm")],
                 sec=[("🐦 생김새와 특징", "gnrlSpftrCont"), ("🌿 생태", "eclgDpftrCont")]),
    "marine": dict(label="해양생물", emoji="🐚", id="SpcTxnId", name="CommKorNm", sci="SpcScitfNm", fam="FamilyKR", faml="Family",
                   info=[("계", "KingdomKR"), ("문", "PhylumDivisionKR"), ("강", "ClassKR"), ("목", "OrderKR")],
                   sec=[("📌 개요", "ABST"), ("🐚 형태", "FORM"), ("🌊 생태", "ECOL"), ("🏝️ 서식지", "HABI"), ("🗺️ 국내 분포", "NADI"),
                        ("🌏 국외 분포", "INDI"), ("🧺 활용", "UTLZ"), ("🧪 생화학 정보", "BIOCHEMICAL"), ("🧫 배양 정보", "CULTIVINF"), ("💊 활성 정보", "ACTIVINFO")]),
}

def v(r, k):
    s = str(r.get(k, "")).strip()
    return "" if s in ("-", "없음", "null") else s

SP = {}       # kind → 국명 있는 종 목록
for k, c in KINDS.items():
    rows = []
    for r in load(k):
        name = v(r, c["name"])
        if not name or (k == "marine" and v(r, "CorrNmTyp") not in ("", "정명")):
            continue
        r["_name"] = name
        r["_has"] = sum(len(v(r, f)) for _, f in c["sec"]) >= 20 or (k == "fungi" and bool(v(r, "shpe")))
        rows.append(r)
    rows.sort(key=lambda r: (r["_name"], r[c["id"]]))
    SP[k] = rows

def fam_key(k, r):
    c = KINDS[k]
    return r.get(c["faml"]) or r.get(c["fam"]) or "미분류"

FAM, FAMNAME, FAMSLUG = {}, {}, {}
for k, c in KINDS.items():
    g = collections.defaultdict(list)
    for r in SP[k]: g[fam_key(k, r)].append(r)
    FAM[k] = g
    s = Slugger()
    FAMNAME[k] = {f: next((v(r, c["fam"]) for r in rs if v(r, c["fam"])), f) for f, rs in g.items()}
    FAMSLUG[k] = {f: s(FAMNAME[k][f]) for f in sorted(g)}

def spath(k, r): return "/%s/%s/" % (k, "%s-%s" % (sl(r["_name"], 30), r[KINDS[k]["id"]]))
def fpath(k, f): return "/%s/family/%s/" % (k, FAMSLUG[k][f])
def alink(u, t): return '<a href="%s">%s</a>' % (u, esc(t))
def namecell(k, r): return alink(spath(k, r), r["_name"]) if r["_has"] else esc(r["_name"])
def para(t): return '<p class="lead" style="white-space:pre-line;overflow-wrap:anywhere">%s</p>' % esc(t)

# 버섯 식·독 구분
USE = collections.defaultdict(list)
for r in SP["fungi"]:
    if v(r, "fngsPrpseTpcdNm"): USE[v(r, "fngsPrpseTpcdNm")].append(r)
useslug = Slugger()
USESLUG = {u: useslug(u) for u in sorted(USE)}
def upath(u): return "/fungi/use/%s/" % USESLUG[u]

CAUTION = {"plant": "야생 식물은 비슷하게 생긴 독초가 있습니다. 이 설명만으로 먹거나 약으로 쓰지 마세요.",
           "fungi": "야생 버섯은 전문가도 혼동할 수 있습니다. 이 자료로 식용 여부를 판단하지 말고, 먹고 이상이 있으면 즉시 119 또는 응급실에 연락하세요."}

def page_species(k, r, pos, lst):
    c = KINDS[k]; name, sci = r["_name"], v(r, c["sci"])
    fk = fam_key(k, r); fam = FAMNAME[k][fk]
    body = head(esc(name), "%s · <i>%s</i>" % (esc(fam), esc(sci)))
    bits = ["<b>%s</b>(<i>%s</i>)은(는) %s에 속하는 %s입니다." % (esc(name), esc(sci), esc(fam), c["label"])]
    if k == "fungi":
        if v(r, "fngsPrpseTpcdNm"): bits.append("식·독 구분은 ‘%s’입니다." % esc(v(r, "fngsPrpseTpcdNm")))
        if v(r, "occrrSsnNm"): bits.append("주로 %s에 납니다." % esc(v(r, "occrrSsnNm")))
    if k == "plant" and v(r, "rrngType"): bits.append("생활형은 %s입니다." % esc(v(r, "rrngType")))
    if k == "insect" and v(r, "ordKorNm"): bits.append("분류상 %s입니다." % esc(v(r, "ordKorNm")))
    body += lead(" ".join(bits))
    if k in CAUTION: body += '<p class="note">⚠️ %s</p>' % CAUTION[k]
    body += ad()
    info = [["학명", "<i>%s</i>" % esc(sci)], ["과", alink(fpath(k, fk), fam)]] + [[n, esc(v(r, f))] for n, f in c["info"] if v(r, f)]
    body += h2("ℹ️ 분류와 기본 정보") + table(["항목", "내용"], info)
    for title, f in c["sec"]:
        if v(r, f): body += h2(title) + para(v(r, f))
    same = [x for x in FAM[k][fk] if x["_has"] and x is not r]
    if same:
        i = sum(1 for x in same if x["_name"] < name)
        pick = [same[(i + j) % len(same)] for j in range(min(12, len(same)))]
        body += h2("🔁 같은 %s의 %s" % (esc(fam), c["label"])) + chips([(x["_name"], spath(k, x)) for x in pick])
    else:
        nxt = [lst[(pos + j) % len(lst)] for j in range(1, 9)]
        body += h2("➡️ 다른 %s" % c["label"]) + chips([(x["_name"], spath(k, x)) for x in nxt])
    body += note()
    p = spath(k, r)
    first = next((v(r, f) for _, f in c["sec"] if v(r, f)), "")
    extra = (" " + v(r, "fngsPrpseTpcdNm")) if k == "fungi" and v(r, "fngsPrpseTpcdNm") else ""
    title = "%s%s — %s 특징·분포" % (name, (" (%s버섯)" % extra.strip()) if extra.strip() == "독" else "", c["label"])
    if k == "fungi": title = "%s — 버섯 특징·식독 구분(%s)" % (name, v(r, "fngsPrpseTpcdNm") or "정보 없음")
    page(p, title, "%s(%s) %s 도감. %s" % (name, sci, c["label"], re.sub(r"\s+", " ", first)[:90]), body,
         crumbs=[("홈", "/"), (c["label"], "/%s/" % k), (fam, fpath(k, fk)), (name, p)], prio="0.5")

def page_family(k, f):
    c = KINDS[k]; rs = FAM[k][f]; fam = FAMNAME[k][f]
    n = sum(r["_has"] for r in rs)
    def render(part, i, tot, nav, path):
        body = head("%s %s %s종" % (esc(fam), c["label"], num(len(rs))), esc(f))
        if i == 1:
            body += lead("<b>%s</b>(%s)에 속한 %s %s종의 목록입니다.%s" % (esc(fam), esc(f), c["label"], num(len(rs)), (" 설명이 있는 %s종은 이름을 누르면 자세히 볼 수 있습니다." % num(n)) if n else ""))
        body += ad() + table(["국명", "학명"], [[namecell(k, r), "<i>%s</i>" % esc(v(r, c["sci"]))] for r in part]) + nav + note()
        page(path, "%s %s 목록 %s종%s" % (fam, c["label"], num(len(rs)), "" if i == 1 else " (%d쪽)" % i),
             "%s(%s) %s %s종의 국명과 학명. %s 등." % (fam, f, c["label"], num(len(rs)), ", ".join(r["_name"] for r in rs[:4])), body,
             crumbs=[("홈", "/"), (c["label"], "/%s/" % k), (fam, fpath(k, f))], prio="0.4")
    paged(fpath(k, f), rs, 200, render)

def hub(k):
    c = KINDS[k]; fams = sorted(FAM[k], key=lambda f: (-len(FAM[k][f]), f))
    with_page = [r for r in SP[k] if r["_has"]]
    def render(part, i, tot, nav, path):
        body = head("%s %s 도감 — %s종 %s과" % (c["emoji"], c["label"], num(len(SP[k])), num(len(fams))), "과(科)별 목록")
        if i == 1:
            body += lead("국명이 있는 %s %s종을 %s개 과로 나눠 정리했습니다. 설명 자료가 있는 종은 %s종입니다." % (c["label"], num(len(SP[k])), num(len(fams)), num(len(with_page))))
            if k in CAUTION: body += '<p class="note">⚠️ %s</p>' % CAUTION[k]
            if k == "fungi": body += h2("식·독 구분별") + chips([("%s %d종" % (u, len(USE[u])), upath(u)) for u in sorted(USE, key=lambda u: -len(USE[u]))])
            body += search_box("이름 검색")
        body += ad() + table(["과", "라틴명", "종 수"], [[alink(fpath(k, f), FAMNAME[k][f]), esc(f), num(len(FAM[k][f]))] for f in part], (2,)) + nav + note()
        page(path, "%s 도감 — 과별 목록%s" % (c["label"], "" if i == 1 else " (%d쪽)" % i), "우리나라 %s %s종을 과별로 정리한 도감." % (c["label"], num(len(SP[k]))),
             body, crumbs=[("홈", "/"), (c["label"], "/%s/" % k)], prio="0.8", coupang=i == 1)
    paged("/%s/" % k, fams, 200, render)

def use_pages():
    for u, rs in USE.items():
        def render(part, i, tot, nav, path, u=u, rs=rs):
            body = head("%s 버섯 %s종" % (esc(u), num(len(rs))), "식·독 구분별 버섯") if u != "독" else head("독버섯 %s종" % num(len(rs)), "먹으면 안 되는 버섯")
            body += '<p class="note">⚠️ %s</p>' % CAUTION["fungi"]
            body += ad() + table(["버섯", "학명", "발생 계절"], [[namecell("fungi", r), "<i>%s</i>" % esc(v(r, "fngsScnm")), esc(v(r, "occrrSsnNm")) or "-"] for r in part]) + nav + note()
            label = "독버섯" if u == "독" else "%s 버섯" % u
            page(path, "%s 종류 %s종%s" % (label, num(len(rs)), "" if i == 1 else " (%d쪽)" % i),
                 "국립수목원 자료의 %s %s종 목록: %s 등." % (label, num(len(rs)), ", ".join(r["_name"] for r in rs[:6])), body,
                 crumbs=[("홈", "/"), ("버섯", "/fungi/"), (label, upath(u))], prio="0.7")
        paged(upath(u), rs, 200, render)

GUIDE = [("도감 자료는 어디서 왔나요?", "식물·버섯·곤충·새는 산림청 국립수목원의 도감 정보, 해양생물은 국립해양생물자원관의 종 정보를 공공데이터포털을 통해 사용합니다."),
         ("국명과 학명", "국명은 우리나라에서 부르는 표준 이름이고, 학명은 전 세계가 함께 쓰는 라틴어 이름입니다. 같은 이름으로 다르게 불리는 생물이 있어 학명을 함께 확인하는 것이 정확합니다."),
         ("야생 버섯·식물을 먹어도 되나요?", "사진이나 설명만으로 판단하면 안 됩니다. 독버섯과 식용 버섯, 독초와 나물은 겉모습이 비슷한 경우가 많습니다."),
         ("중독이 의심되면", "즉시 119에 신고하거나 가까운 응급실로 가세요. 남은 것과 사진을 가져가면 도움이 됩니다.")]

def guide():
    body = head("도감 이용 안내 — 국명·학명·안전") + ad() + "".join(h2(t) + lead(d) for t, d in GUIDE) + note()
    page("/guide/", "우아도감 이용 안내 — 국명과 학명, 독버섯 주의", "도감 자료의 출처, 국명과 학명, 야생 버섯·식물 섭취 주의.", body,
         faq=[(t, d) for t, d in GUIDE[2:]], crumbs=[("홈", "/"), ("안내", "/guide/")], prio="0.6")

def home():
    total = sum(len(SP[k]) for k in KINDS)
    body = ('<div class="hero"><h1>%s 우리나라 생물 도감 %s종</h1><p>식물·버섯·곤충·새·해양생물의 생김새, 분포, 생태를 찾아보세요.</p></div>' % (EMOJI, num(total))) + \
        search_box("생물 이름 검색 (예: 광대버섯, 사슴벌레)") + ad() + '<div class="card-grid">' + \
        "".join('<a class="card" href="/%s/"><b>%s %s</b><span>%s종</span></a>' % (k, c["emoji"], c["label"], num(len(SP[k]))) for k, c in KINDS.items()) + '</div>'
    if USE: body += h2("🍄 식·독 구분별 버섯") + chips([("%s %d종" % (u, len(USE[u])), upath(u)) for u in sorted(USE, key=lambda u: -len(USE[u]))])
    for k, c in KINDS.items():
        have = [r for r in SP[k] if r["_has"]]
        if have:
            step = max(1, len(have) // 14)
            body += h2("%s %s 둘러보기" % (c["emoji"], c["label"])) + chips([(r["_name"], spath(k, r)) for r in have[::step][:14]])
    body += lead("국립수목원과 국립해양생물자원관의 공공데이터를 정리했습니다(%s 수집). 상세 설명은 매일 조금씩 더해집니다." % ASOF) + note()
    page("/", "우아도감 — 식물·버섯·곤충·새·해양생물 이름과 특징 검색", "우리나라 식물, 버섯, 곤충, 새, 해양생물 %s종의 이름, 학명, 생김새, 분포를 검색하세요." % num(total), body,
         faq=[(t, d) for t, d in GUIDE[:2]], prio="1.0", coupang=True)

def main():
    t0 = time.time()
    if OUT.exists(): shutil.rmtree(OUT)
    OUT.mkdir()
    home(); guide(); use_pages()
    index = []
    for k, c in KINDS.items():
        hub(k)
        have = [r for r in SP[k] if r["_has"]]
        for i, r in enumerate(have):
            page_species(k, r, i, have)
        for f in FAM[k]:
            page_family(k, f)
        index += [[r["_name"], c["label"], spath(k, r)] for r in have]
        index += [[FAMNAME[k][f], "%s 과 · %d종" % (c["label"], len(rs)), fpath(k, f)] for f, rs in FAM[k].items()]
        print(k, "species", len(SP[k]), "pages", len(have), "families", len(FAM[k]), flush=True)
    static_files(index, h2("📚 출처") + lead("산림청 국립수목원 국가생물종지식정보(식물·버섯·곤충·조류 도감), 국립해양생물자원관 해양생물종정보 — 공공데이터포털에서 %s에 수집했습니다. 곤충·식물의 상세 설명은 하루 호출 한도 때문에 나눠 받아 매일 늘어납니다." % ASOF) +
                 h2("🧭 정리 방법") + lead("국명이 있는 종만 정리했고, 설명 자료가 있는 종만 개별 페이지를 만들었습니다.") + h2("⚠️ 한계") + lead(DISCLAIMER))
    write_sitemaps()
    print("pages", len(WRITTEN), "elapsed", round(time.time() - t0), "s")
    verify()

if __name__ == "__main__":
    main()
