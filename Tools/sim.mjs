// Plays whole games straight against the rules, with a fake clock, as fast as the computer can.
// Every player makes random legal moves; some phones drop out to check nobody gets stuck.
//   node Tools/sim.mjs [games per kind] [--seed n]
import fs from 'node:fs'; import path from 'node:path'; import vm from 'node:vm'; import { fileURLToPath } from 'node:url';
const root = path.join(path.dirname(fileURLToPath(import.meta.url)), '..', 'Ballyhoo', 'Game');
const SCRIPTS = ['room', 'eights', 'liars', 'moonrise', 'fictionary', 'oddone', 'zingers'];
const DATA = ['words', 'oddone', 'oddtasks', 'zingers', 'fakes'];
const args = process.argv.slice(2), runs = +args.find(a => /^\d+$/.test(a)) || 20;
let seed = +(args[args.indexOf('--seed') + 1]) || 7;
Math.random = () => ((seed = (seed * 1103515245 + 12345) % 2147483648) / 2147483648);

function load() {
  const box = { console }; vm.createContext(box);
  for (const n of SCRIPTS) vm.runInContext(fs.readFileSync(`${root}/${n}.js.txt`, 'utf8'), box, { filename: n });
  for (const d of DATA) box.Ballyhoo.load(d, JSON.parse(fs.readFileSync(`${root}/${d}.json`, 'utf8')));
  return box.Ballyhoo;
}
const pick = a => a[Math.floor(Math.random() * a.length)];
const SIZES = { eights: [2, 3, 5, 6, 8], liars: [2, 4, 7, 10], moonrise: [5, 6, 8, 12], fictionary: [3, 6, 12], oddone: [3, 4, 7, 12], zingers: [3, 4, 7, 12] };
const BOTS = ['eights', 'liars', 'fictionary', 'zingers'];

let failures = 0;
for (const game of Object.keys(SIZES)) for (let r = 0; r < runs; r++) {
  const B = load(), n = pick(SIZES[game]); let now = 1_000_000;
  const keys = Array.from({ length: n }, (_, i) => 'key-' + String(i).padStart(14, '0'));
  B.handle('host', { t: 'hostKey', key: keys[0] }, now);
  // Half the games that take computer players are one person and the rest computers.
  const bots = BOTS.includes(game) && r % 2 === 1 ? n - 1 : 0;
  if (bots) keys.length = 1;
  keys.forEach((k, i) => { const a = B.handle(k, { t: 'join', name: 'P' + i }, now); if (!a.ok) throw new Error(a.why); B.connected(k, true, now); });
  for (let i = 0; i < bots; i++) { const a = B.handle('host', { t: 'bot' }, now); if (!a.ok) throw new Error(a.why); }
  if (!BOTS.includes(game) && n < 12) { const a = B.handle('host', { t: 'bot' }, now); if (!a.ok) throw new Error(a.why); }
  const opts = { eights: { hands: pick([1, 3]) }, liars: { dice: pick([3, 5]), wild: pick([true, false]) }, moonrise: { talk: 120, reveal: pick([true, false]) }, fictionary: { rounds: 3, write: 60 }, oddone: { rounds: pick([3, 5]), talk: 30, play: pick(['mix', 'words', 'acts']) }, zingers: { rounds: pick([1, 2]), write: 60 } }[game];
  // The room votes first, then the host picks this game anyway.
  if (n >= 3 && Math.random() < .5) { B.handle('host', { t: 'poll' }, now); keys.forEach(k => B.handle(k, { t: 'ballot', i: 0 }, now)); now += 5000; B.tick(now); if (B.view('host', now).poll?.winner == null) throw new Error('poll never decided'); now += 5000; B.tick(now); }
  B.handle('host', { t: 'setup', game, options: opts }, now);
  const st = B.handle('host', { t: 'start' }, now); if (!st.ok) throw new Error(game + ': ' + st.why);
  // Games played in person leave computer players out.
  const hv = B.view('host', now), seated = hv.players.filter(p => p.bot && hv.seats.includes(p.id));
  if (!BOTS.includes(game) && seated.length) throw new Error('a computer player sat in ' + game);
  const gone = new Set(); let steps = 0, saved = 0;
  try {
    while (true) {
      now += 50 + Math.floor(Math.random() * 400); B.tick(now); B.events();
      const host = B.view('host', now); JSON.stringify(B.view('tv', now));
      if (host.phase === 'over') break;
      if (host.phase === 'teach' && Math.random() < .3) B.handle('host', { t: 'skip' }, now);
      if (++steps > 40000 + bots * 8000) throw new Error('never ended, stuck in ' + JSON.stringify(host.g).slice(0, 400));
      // Now and then a phone drops out, or comes back. And the app restarts from its save once.
      if (Math.random() < .003) { const k = pick(keys); const on = gone.has(k); on ? gone.delete(k) : gone.add(k); B.connected(k, on, now); }
      // Someone arrives late, and plays once their game lets them in.
      if (steps === 500 && keys.length < 12) { const k = 'key-late-' + String(keys.length).padStart(8, '0'); keys.push(k); B.handle(k, { t: 'join', name: 'Late' }, now); B.connected(k, true, now); }
      if (!saved && steps === 300) { saved = 1; const text = B.save(); B.restore(text, now); B.handle('host', { t: 'pause' }, now); keys.forEach(k => { if (!gone.has(k)) B.connected(k, true, now); }); }
      if (host.phase !== 'play') continue;
      if (game === 'moonrise' && host.g.stage === 'day' && Math.random() < .02) B.handle('host', { t: 'skip' }, now);
      for (const k of keys) {
        if (gone.has(k) || Math.random() < .6) continue;
        const v = B.view(k, now), g = v.g; if (!g) continue;
        if (game === 'eights' && g.turn === v.you && g.stage === 'play') {
          if (g.fits && g.fits.length && Math.random() < .85) { const c = pick(g.fits); B.handle(k, { t: 'play', card: c, suit: c % 13 + 1 === 8 ? Math.floor(Math.random() * 4) : undefined }, now); }
          else if (!g.drew) B.handle(k, { t: 'draw' }, now); else B.handle(k, { t: 'pass' }, now);
        }
        if (game === 'liars') {
          if (g.stage === 'roll') B.handle(k, { t: 'roll' }, now);
          if (g.stage === 'bid' && g.turn === v.you) {
            if (g.bid && Math.random() < .3) B.handle(k, { t: 'liar' }, now);
            else { const q = g.next.q + (Math.random() < .3 ? 1 : 0), f = g.next.f; const a = B.handle(k, { t: 'bid', q: Math.min(q, g.total), f }, now); if (!a.ok) B.handle(k, { t: 'liar' }, now); }
          }
        }
        if (game === 'moonrise' && g.me) {
          if (g.stage === 'roles') B.handle(k, { t: 'seen' }, now);
          if (g.stage === 'night' && g.me.choices && !g.me.pick) B.handle(k, { t: 'pick', who: pick(g.me.choices) }, now);
          if (g.stage === 'day' && g.me.alive && Math.random() < .05) B.handle(k, { t: 'ready' }, now);
          if (g.stage === 'vote' && g.me.alive && !g.me.vote) B.handle(k, { t: 'vote', who: Math.random() < .15 ? 'none' : pick(g.alive.filter(x => x !== v.you)) }, now);
        }
        if (game === 'oddone' && g.me) {
          if (g.stage === 'deal') B.handle(k, { t: 'seen' }, now);
          if (g.stage === 'clues' && g.speaker === v.you && Math.random() < .3) B.handle(k, { t: 'said' }, now);
          if (g.stage === 'talk' && Math.random() < .05) B.handle(k, { t: 'ready' }, now);
          if (g.stage === 'vote' && !g.me.vote) B.handle(k, { t: 'vote', who: pick(g.seats.filter(x => x !== v.you)) }, now);
          if (g.stage === 'guess' && g.me.outsider && Math.random() < .3) B.handle(k, { t: 'guess', i: Math.floor(Math.random() * g.words.length) }, now);
          if (g.stage !== 'deal' && !g.me.outsider && g.me.secret == null && !g.act) throw new Error('someone who knows the word was not told it');
          if (g.me.outsider && (g.me.secret != null || g.me.task)) throw new Error('the odd one out was told the word or task');
          if (g.act && !g.me.outsider && !g.me.task) throw new Error('someone was not told the task');
          if (g.act && g.act.task && ['deal', 'count', 'show'].includes(g.stage)) throw new Error('the task showed before everyone did it');
        }
        if (game === 'zingers' && g.me) {
          if (g.stage === 'write') for (const p of g.me.prompts) if (!p.answer && Math.random() < .3) B.handle(k, { t: 'answer', k: p.k, text: pick(['A goose in a hat', 'My uncle', 'Soup', 'Way too many ducks']) + ' ' + k.slice(-3) + p.k }, now);
          if (g.stage === 'vote' && !g.me.author && !g.me.vote) B.handle(k, { t: 'vote', side: pick(['a', 'b']) }, now);
          if (g.stage === 'vote' && g.match.who) throw new Error('the authors showed during the vote');
          if (g.stage === 'final' && !g.me.answer && Math.random() < .3) B.handle(k, { t: 'answer', text: 'The final answer ' + k.slice(-3) }, now);
          if (g.stage === 'finalvote' && g.me.vote == null) { const o = g.cards.map((_, i) => i).filter(i => i !== g.me.own); if (o.length) B.handle(k, { t: 'vote', i: pick(o) }, now); }
        }
        if (game === 'fictionary' && g.me) {
          if (g.stage === 'write' && !g.me.fake) {
            if (Math.random() < .02) B.handle(k, { t: 'know' }, now);
            else B.handle(k, { t: 'write', text: pick(['a small brass hinge', 'To dance badly at weddings', 'An old word for a goat', 'a soup made of turnips']) + ' ' + k.slice(-2) }, now);
          }
          if (g.stage === 'vote' && g.me.vote == null) { const opts = g.cards.map((_, i) => i).filter(i => i !== g.me.own); if (opts.length) B.handle(k, { t: 'vote', i: pick(opts) }, now); }
        }
      }
    }
    const res = B.view('host', now).result;
    if (!res || !res.winners.length && game !== 'moonrise') throw new Error('no winner ' + JSON.stringify(res));
    process.stdout.write('.');
  } catch (e) { failures++; console.log(`\n${game} with ${n}: ${e.stack || e}`); }
}
console.log(failures ? `\n${failures} failed` : '\nAll games finished.');
process.exit(failures ? 1 : 0);
