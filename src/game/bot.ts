import { MON } from '../data/monsters';
import { canFuse, enhChance, enhCost, fuseCost, gearCost, monSell } from '../logic/growth';
import { levelCap } from '../logic/stats';
import type { Owned } from '../logic/types';
import type { Game } from './state';
/** 평범한 플레이어처럼 육성하는 봇. 진행 곡선 테스트에 쓴다. */
export function manage(G: Game) {
  const s = G.s, star = (o: Owned) => MON[o.id].star, worth = (o: Owned) => star(o) * 100 + o.enh * 6 + o.lv * 0.4;
  if (G.freeSummon('normal')) G.summon('normal', 1); while (s.wax >= 270 && G.summon('premium', 10) !== 'full'); while (s.ticket > 0 && typeof G.summon('premium', 1) !== 'string'); while (s.fp >= 60 && s.mons.length < 180) G.summon('friend', 1);
  G.attend(); for (let i = 0; i < 8; i++) G.claimQuest(i); G.claimAll(); G.claimDex(); s.friends.forEach((_, i) => G.sendFriend(i));
  // 합성: 같은 등급에서 다 큰 둘
  for (let k = 1; k < 6; k++) { const full = s.mons.filter((m) => star(m) === k && m.lv >= 30 && m.enh >= 5); if (full.length >= 2 && canFuse(full[0], full[1]) && s.gold >= fuseCost(k)) G.fuse(full[0].uid, full[1].uid); }
  const best = [...s.mons].sort((a, b) => worth(b) - worth(a)), team = best.slice(0, 3); s.team = [0, 0, 0]; team.forEach((m, i) => (s.team[i] = m.uid)); for (const m of team) G.autoEquip(m.uid);
  const need = team.find((m) => m.enh < 5); if (need) { const mats = s.mons.filter((m) => G.canFeed(m) && (star(m) < star(need) || (star(m) === star(need) && m.lv < 5 && star(m) < 5))).sort((a, b) => star(a) - star(b)); while (need.enh < 5 && mats.length) { const use = mats.splice(-5).filter((m) => s.mons.includes(m)); if (!use.length || enhChance(need, use) < 0.2 || s.gold < enhCost(need, use.length)) break; G.enhance(need.uid, use.map((m) => m.uid)); } }
  for (const m of team) for (const g of G.gearOf(m.uid)) if (g.enh < 10 && s.gold > gearCost(g) * 6) G.enhGear(g.uid); const sixes = s.mons.filter((m) => star(m) === 6 && !s.team.includes(m.uid)); for (const m of team) if (star(m) === 6 && m.lv >= levelCap(m)) for (const x of sixes) if (G.limit(m.uid, x.uid)) break;
  const junk = s.gear.filter((g) => !g.on).sort((a, b) => b.star - a.star).slice(20); G.sellGear(junk.map((g) => g.uid)); if (s.mons.length > 170) G.sell(s.mons.filter((m) => G.canFeed(m) && star(m) <= 2).slice(0, 40).map((m) => m.uid)); void monSell;
}
