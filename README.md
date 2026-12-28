# 우아도감 (wooadogam.wooahouse.com)

국립수목원 식물(15143513)·버섯(15143501)·곤충(15143483) 도감 + 국립해양생물자원관 종정보(15094770) 정적 사이트.

- 수집: `python scripts/fetch.py` (환경변수 DATA_GO_KR_API_KEY). 곤충·식물 상세는 하루 1,000건 한도라 매일 이어받는다.
- 생성: `python scripts/build_site.py` → `_site/`
- 배포: 푸시·매일 스케줄 (시크릿 DATA_GO_KR_API_KEY 필요)
