# 밀랍의 서약 (Waxbound)

중세 유럽 판타지풍 수집형 액션 RPG입니다. 몬스터 셋을 데리고 던전을 돌며 봉인을 풀고, 키우고, 합성합니다.
서버 없이 브라우저에서 혼자 즐기며 진행은 기기에 저장됩니다. 실제 결제는 없습니다.

## 실행

```bash
npm install
npm run dev
```

`npm run build`로 만든 `dist`는 어느 경로에 올려도 돌아갑니다. `npm test`는 규칙과 자료를, `npm run typecheck`는 형식을 검사합니다.

## 조작

| | 터치 | 키보드 |
|---|---|---|
| 이동 | 화면 왼쪽을 누른 채 끌기 | WASD |
| 공격 | 붉은 단추 | J |
| 기술 | 금테 두른 둥근 단추 | K, L |
| 교대 | 왼쪽 위 동료 | Q, E |
| 친구 부르기 | 오른쪽 위 둥근 단추 | F |
| 자동, 속도 | 오른쪽 위 | T, R |

설계와 제작 방법은 [docs/DESIGN.md](docs/DESIGN.md)에 있습니다. 글꼴은 Jua, IBM Plex Sans KR, Hahmlet(SIL Open Font License 1.1)입니다.
