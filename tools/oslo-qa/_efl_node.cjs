// verify_efl.py 呼叫：node _efl_node.cjs '[[r,t,glass],...]' [stop ebr field] → 印出 "EFL BFL [孔徑...]"
const OS = require('./engine.js');
const S = JSON.parse(process.argv[2]).map(([r, t, glass]) => ({ r, t, glass }));
const e = OS.efl(S, 'd');
let out = [e.efl, e.bfl];
if (process.argv.length > 3) {
  const [stop, ebr, ang] = process.argv.slice(3).map(Number);
  out = out.concat(OS.apertures({ S, stop, ebr, ang }));
}
console.log(out.join(' '));
