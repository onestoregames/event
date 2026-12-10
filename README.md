# onestoregames/event

ONE store 게임 이벤트 공지의 공개 데이터 저장소. 사람이 직접 고치지 않는다.

- `posts/index.json` 목록, `posts/<id>.json` 글, `img/<id>/` 이미지 — 작성 페이지(https://onestoregames.github.io/edit/)가 커밋한다.
- `.github/workflows/publish-scheduled.yml` — 5분마다 비공개 대기열의 예약 글 중 시각이 된 것을 옮긴다.
- 공개 화면: https://introduction.onestorecorp.com/event
