import { MON } from '../data/monsters';
import { canFuse, enhChance, enhCost, enhMatChance, fuseCost, gearCost } from '../logic/growth';
import { levelCap } from '../logic/stats';
import type { Owned } from '../logic/types';
import { ACHS, Game } from './state';
/** 평범한 이용자처럼 키우는 봇. 밀리면 합성 재료를 데리고 앞 단계를 돌고, 강해지면 최고 팀으로 나아간다. 균형 확인에만 쓴다. */
export function keeper(G: Game) {
  const s = G.s, got = { pull: 0, six: 0 }, star = (o: Owned) => MON[o.id].star, worth = (o: Owned) => star(o) * 100 + o.enh * 6 + o.lv * 0.6 + o.limit * 20;
  const set = (t: Owned[]) => { s.team = [t[0]?.uid ?? 0, t[1]?.uid ?? 0, t[2]?.uid ?? 0]; }, best = () => { const o = [...s.mons].sort((a, b) => worth(b) - worth(a)), r: Owned[] = []; for (const m of o) if (r.length < 3 && !r.some((x) => x.id === m.id)) r.push(m); return r; };
  const push = () => { set(best()); for (const m of G.teamMons()) G.autoEquip(m.uid); return G.teamGauge(); };
  const farm = () => { const b = best()[0], o = s.mons.filter((m) => m.uid !== b.uid && !(m.lv >= levelCap(m))), pick: Owned[] = []; if (b.lv < levelCap(b)) { /* 아직 크는 중 */ } for (let k = 5; k >= 1 && pick.length < 2; k--) { const c = o.filter((m) => star(m) === k), full = s.mons.filter((m) => m.uid !== b.uid && star(m) === k).length; if (full >= 2) for (const m of c.sort((x, y) => worth(y) - worth(x))) if (pick.length < 2 && m.id !== b.id && !pick.some((x) => x.id === m.id)) pick.push(m); } if (pick.length < 2) for (const m of best()) if (pick.length < 2 && m.uid !== b.uid && !pick.some((x) => x.id === m.id)) pick.push(m); set([b, ...pick]); for (const g of s.gear) if (g.on && g.on !== b.uid) g.on = undefined; G.autoEquip(b.uid); const save = s.team; s.team = [b.uid, 0, 0]; const g = G.teamGauge(); s.team = save; return g * 0.82; };
  const grow = () => {
    if (G.freeSummon('normal')) G.summon('normal', 1); while (s.wax >= 270) { const r = G.summon('premium', 10); if (typeof r === 'string') break; got.pull += 10; got.six += r.filter((x) => star(x.o) === 6).length; } while (s.ticket > 0 && typeof G.summon('premium', 1) !== 'string') got.pull++; while (s.fp >= 60 && s.mons.length < 170) G.summon('friend', 1); while (s.gold > 60000 + 9000 * star(best()[0]) && s.mons.length < 150) G.summon('normal', 1);
    G.attend(); for (let i = 0; i < 8; i++) G.claimQuest(i); G.claimAll(); G.claimDex(); s.friends.forEach((_, i) => G.sendFriend(i)); for (const a of ACHS) while (G.claimAch(a));
    set(best()); const keep = new Set(best().map((m) => m.uid));
    for (let k = 1; k < 6; k++) for (let j = 0; j < 4; j++) { const f = s.mons.filter((m) => star(m) === k && m.lv >= 30 && m.enh >= 5).sort((a, b) => +keep.has(a.uid) - +keep.has(b.uid)); if (f.length >= 2 && canFuse(f[0], f[1]) && s.gold >= fuseCost(k)) G.fuse(f[0].uid, f[1].uid); }
    // 강화: 팀, 그다음 합성 재료로 다 자란 몬스터
    const tg = [...best(), ...s.mons.filter((m) => m.lv >= 30 && star(m) < 6).sort((a, b) => star(b) - star(a))]; for (const t of tg) { let guard = 0; while (t.enh < 5 && s.mons.includes(t) && guard++ < 30) { const need = [...s.mons].filter((m) => m !== t && G.canFeed(m) && !keep.has(m.uid) && m.lv < 10 && !m.enh && star(m) <= star(t) && (star(m) < 4 || star(m) < star(t) - 0 && s.mons.filter((x) => star(x) === star(m)).length > 6)).sort((a, b) => star(a) - star(b)); const use: Owned[] = []; for (const m of need.reverse()) if (use.length < 5 && enhChance(t, use) < 0.95 && enhMatChance(t, m) > 0.03) use.push(m); if (!use.length || enhChance(t, use) < 0.25 || s.gold < enhCost(t, use.length)) break; G.enhance(t.uid, use.map((m) => m.uid)); } }
    for (const m of best()) { for (const g of G.gearOf(m.uid)) while (g.enh < 10 && s.gold > gearCost(g) * 5) G.enhGear(g.uid); if (star(m) === 6 && m.lv >= levelCap(m)) for (const x of s.mons.filter((y) => star(y) === 6 && !keep.has(y.uid))) if (G.limit(m.uid, x.uid)) break; }
    G.sellGear(s.gear.filter((g) => !g.on).sort((a, b) => b.star - a.star).slice(25).map((g) => g.uid)); if (s.mons.length > 185) G.sell(s.mons.filter((m) => G.canFeed(m) && star(m) <= 2 && m.lv < 5).slice(0, 40).map((m) => m.uid));
  };
  return { got, push, farm, grow };
}
