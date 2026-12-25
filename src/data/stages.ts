import { Rng } from '../core/math';
import { MonsterDef } from './monsters';
import { ROLE_MUL, Stats } from '../logic/stats';
import type { MobMul } from '../battle/sim';

export interface Region { id: string; name: string; sub: string; boss: string; mobs: string[]; elites: string[]; intro: [string, string][]; outro: [string, string][]; stages: string[]; tint: string }
/** 싸우지 않고 이야기에만 나오는 사람. 초상화는 몬스터 뒤에 붙는다. */
export const STORY = ['ordo'];
/** 말하는 이의 이름과 그림. 큰 그림은 public/ui/st_<id>.webp에 있다. */
export const SPEAKER: Record<string, string> = { 오드: 'ordo', '종지기 오토': 'bellwarden', 레비아테: 'leviatte', '무쇠 마르타': 'ironmarta', 잿빛갈기: 'graymane', '사슴 수도원장': 'stagprior', '촛농 왕': 'candleking' };
/** 등장인물: 봉인사 스승 '오드'와 지역 인물들. 대사는 [말하는 이, 내용]. */
export const REGIONS: Region[] = [
  { id: 'wheat', name: '황금 밀밭 변경', sub: '바람이 멈춘 풍차 마을', boss: 'threshking', tint: '#e0a83a', mobs: ['hayrat', 'thornpup', 'mandrop', 'knobbin'], elites: ['mossback', 'squirebun'], stages: ['울타리 너머', '쥐가 끓는 헛간', '기운 풍차', '마른 우물길', '수확제 광장', '짚단 미로', '까마귀 언덕', '불탄 곳간', '달빛 이랑', '타작왕의 마당'],
    intro: [['오드', '인장이 녹았다. 대륙의 모든 서약이 오늘 아침에 풀렸어.'], ['오드', '몬스터들이 나쁜 게 아니다. 약속이 사라져서 겁을 먹은 거지. 네 밀랍을 챙겨라.']], outro: [['오드', '허수아비를 버린 건 사람들이었어. 서약이 풀린 틈에 원망이 깨어난 거다.'], ['오드', '종소리가 이상하군. 이끼 수도원으로 가 보자.']] },
  { id: 'abbey', name: '이끼 수도원', sub: '아무도 듣지 않는 종소리', boss: 'abbeygaunt', tint: '#5f9a5a', mobs: ['gravelad', 'chimeling', 'moldcap', 'pagewight'], elites: ['nettlejen', 'oathgaunt'], stages: ['무너진 회랑', '이끼 낀 묘지', '금서고 복도', '버섯 지하실', '금 간 종탑', '수사들의 식당', '젖은 납골당', '색유리 방', '부러진 성상길', '침묵의 제단'],
    intro: [['오드', '이 수도원의 종은 백 년 전에 떨어졌다. 그런데도 매일 밤 울리지.'], ['종지기 오토', '돌아가라, 작은 봉인사. 사제장님은 아직 설교를 끝내지 않으셨다.']], outro: [['종지기 오토', '마침내 조용해졌군. 바다 쪽에서 우는 소리가 들린다.'], ['오드', '항구야. 밀물이 사흘째 빠지지 않는다더구나.']] },
  { id: 'harbor', name: '소금 항구', sub: '물이 빠지지 않는 부두', boss: 'brinequeen', tint: '#3a9ac0', mobs: ['puddlet', 'clampwick', 'foamwight', 'gallowjay'], elites: ['tidenun', 'foamwight'], stages: ['젖은 선착장', '게 떼의 방파제', '가라앉은 시장', '밧줄 창고', '꺼진 등대', '난파선 갑판', '소금 창고', '안개 여울', '부서진 수문', '여제의 만조'],
    intro: [['레비아테', '내 함대는 가라앉았지만 항복한 적은 없다. 너, 배를 탈 줄 아나?'], ['오드', '배 말고 두 발로 가겠습니다, 제독.']], outro: [['레비아테', '물이 빠진다. 바닥에 이런 것이 있더군. 불에 그을린 인장 조각.'], ['오드', '용광로에서 나온 거야. 누군가 봉랍을 일부러 녹이고 있어.']] },
  { id: 'mine', name: '잿불 갱도', sub: '식지 않는 땅속 대장간', boss: 'furnacelord', tint: '#e0602a', mobs: ['cinderimp', 'gildmole', 'emberkit', 'wickling'], elites: ['kilnmaw', 'ironmarta'], stages: ['그을린 입구', '광차 선로', '두더지 막장', '쇳물 다리', '버려진 모루방', '풀무 회랑', '유황 굴', '달궈진 승강기', '재의 저장고', '골그란의 심장로'],
    intro: [['무쇠 마르타', '여긴 내 할머니 때부터 우리 대장간이었어. 지금은 저 쇳덩이가 주인 행세를 하지.'], ['무쇠 마르타', '봉랍을 녹인 가마를 찾는다고? 가장 뜨거운 곳으로 가면 돼.']], outro: [['무쇠 마르타', '골그란은 시킨 대로 불을 땠을 뿐이래. 왕성에서 온 명령서가 있었어.'], ['오드', '왕성으로 가려면 고개를 넘어야 한다. 겨울옷을 꺼내라.']] },
  { id: 'frost', name: '흰서리 고개', sub: '봄이 오지 않는 산길', boss: 'hoarstag', tint: '#9ac8e8', mobs: ['graymane', 'squirebun', 'clampwick', 'gravelad'], elites: ['stagprior', 'graymane'], stages: ['눈 덮인 망루', '얼어붙은 개울', '늑대 울음 숲', '사냥꾼 오두막', '흔들다리', '얼음 동굴', '묻힌 초소', '바람의 계단', '사슴뿔 문', '대왕사슴의 왕좌'],
    intro: [['잿빛갈기', '이 고개를 넘은 사람은 올해 아무도 없다.'], ['사슴 수도원장', '대왕께서는 봄을 기다리다 지치셨습니다. 부디 깨워 주십시오.']], outro: [['사슴 수도원장', '눈이 녹습니다. 보십시오, 왕성이 보입니다.'], ['오드', '저 흘러내리는 게 전부 촛농이란 말이냐.']] },
  { id: 'castle', name: '녹아내린 왕성', sub: '모든 약속이 끝난 곳', boss: 'candleking', tint: '#c04a3a', mobs: ['wickling', 'oathgaunt', 'pagewight', 'gallowjay'], elites: ['barrowlord', 'duskjester', 'honeyknight'], stages: ['촛농 해자', '무너진 성문', '깃발의 뜰', '갑옷 회랑', '왕실 서고', '무도회장', '처형인의 탑', '봉랍 보관실', '녹은 왕좌길', '대봉랍의 방'],
    intro: [['오드', '대봉랍은 살아 있었어. 천 년 동안 모든 약속을 품고 있었지.'], ['오드', '사람들이 지키지 않은 약속까지 전부. 그래서 녹은 거다.']], outro: [['촛농 왕', '약속은… 무거웠다.'], ['오드', '이제 서약은 한 사람이 다 짊어지지 않아도 된다. 네가 하나씩, 새로 맺어 가거라.']] },
];
export const DIFF = ['보통', '어려움', '악몽'];
export const STAGES_PER = 10;
/** 난이도 0~2, 지역 0~5, 스테이지 0~9를 하나의 진행 번호로 잇는다. */
export const stageNo = (d: number, r: number, s: number) => d * 60 + r * 10 + s;
/** 기대 전투력 배율. 보통 끝 19.5배(4~5성), 어려움 끝 39배(5~6성), 악몽 끝 63배(한계를 넘은 6성). 다 키운 팀이 약 75배다. */
export function gauge(n: number) {
  const pts: [number, number][] = [[0, 0.8], [4, 1.15], [9, 2.1], [19, 4.4], [29, 7.6], [39, 11.4], [49, 15.2], [59, 19.5], [89, 28.5], [119, 39], [149, 50], [179, 63]];
  for (let i = 1; i < pts.length; i++) if (n <= pts[i][0]) { const [a, x] = pts[i - 1], [b, y] = pts[i]; return x * (y / x) ** ((n - a) / (b - a)); } return 63 * 1.02 ** (n - 179);
}
/** 첫 지역은 느긋하게, 그 뒤로 서서히 매섭게. 권장 전투력이면 거의 이기고 85%면 열에 일곱, 70%면 대체로 진다(tools/ratio.test.ts). */
export const mobMul = (n: number): MobMul => { const g = gauge(n), k = Math.min(1, Math.max(0, (n - 6) / 44)); return { hp: g * (1 + 0.15 * k), atk: g ** 0.94 * (1 + 0.4 * k), lv: Math.min(60, 1 + Math.round(n * 0.34)) }; };
export function mobStats(d: MonsterDef, m: MobMul, o: { elite?: boolean; boss?: boolean }): Stats {
  const r = ROLE_MUL[d.role], k = o.boss ? 17 : o.elite ? 4.2 : 1, a = o.boss ? 1.75 : o.elite ? 1.3 : 1;
  return { hp: 150 * (o.boss ? 1 : r.hp) * m.hp * k, atk: 13 * r.atk * m.atk * a, def: o.boss ? 0.15 : r.def * 0.6, crit: 0.03, critDmg: 1.5, haste: 0, move: 4.3, leech: 0, thorns: 0, elem: 0, regen: 0, execute: 0, cdr: 0, tag: 0, gold: 0 };
}
export function stageRooms(d: number, r: number, s: number) {
  const g = REGIONS[r], R = new Rng(stageNo(d, r, s) * 131 + 7), rooms: { ids: { id: string; elite?: boolean; boss?: boolean }[][]; boss?: boolean }[] = [], n = s === 9 ? 2 : s >= 4 ? 3 : 2 + (s >= 2 ? 1 : 0);
  const pool = s < 2 ? g.mobs.slice(0, 2) : s < 5 ? g.mobs.slice(0, 3) : g.mobs;
  for (let i = 0; i < n; i++) { const waves = 1 + (i > 0 || s > 2 ? 1 : 0); rooms.push({ ids: Array.from({ length: waves }, () => Array.from({ length: Math.min(6, 3 + Math.floor((s + i) / 4) + (d ? 1 : 0)) }, () => ({ id: R.pick(pool) }))) }); }
  if (s === 9) rooms.push({ ids: [[{ id: g.boss, boss: true }]], boss: true });
  else if (s === 4 || s === 7 || s === 8 || d > 0) { const last = rooms[rooms.length - 1].ids; last[last.length - 1].push({ id: g.elites[s % g.elites.length], elite: true }); if (last[last.length - 1].length > 5) last[last.length - 1].splice(0, 1); }
  return rooms;
}
export const keyCost = (d: number, s: number) => 1 + d + (s === 9 ? 1 : 0);
