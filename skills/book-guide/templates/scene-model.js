// 操作、输入两种场景的模型样板：照着改名字、状态和画法。模型只算状态、返回 SVG 字符串，不碰页面。
// 这里的例子是一个容量为 3 的队列：放入、取出；满了再放就被拒绝。
self.BookGuideModels = self.BookGuideModels || {};
BookGuideModels['sample-queue'] = (() => {
  const esc = s => String(s).replace(/&/g, '&amp;').replace(/</g, '&lt;').replace(/>/g, '&gt;').replace(/"/g, '&quot;');
  const LIMIT = 3;

  // 空状态；options 来自原稿里这个场景的 options
  function init(options) { return { items: [], limit: options.limit || LIMIT, done: 0, lit: null }; }

  // 改 state，返回这一步的过程记录；要分两段演示的动作再返回 later
  function act(st, action, arg) {
    if (action === 'put') {
      if (st.items.length >= st.limit) return { lines: [['head', `放入 ${arg}`], ['bad', '队列满了：拒绝']] };
      st.items.push(arg); st.lit = st.items.length - 1;
      return { lines: [['head', `放入 ${arg}`], ['ok', '排到队尾']] };
    }
    if (action === 'take') {
      if (!st.items.length) return { lines: [['head', '取出'], ['miss', '队列是空的']] };
      const x = st.items.shift(); st.lit = null;
      return { lines: [['head', `取出 ${x}`], ['ok', '从队头取走']], later(s2) { s2.done += 1; return [['ok', `处理完 ${x}`]]; } };
    }
    if (action === 'input') {   // 输入场景：每次从 init 重来，再调这一次
      arg.text.split('').slice(0, st.limit).forEach(c => st.items.push(c));
      return { lines: [['head', `输入 ${arg.text}`], ['ok', `排进 ${st.items.length} 个`]] };
    }
    return { lines: [] };
  }

  // 画图：只用基本图形和场景样式类；data-x 的元素可点，点了调 pick
  function view(st) {
    const out = [`<text x="10" y="20" class="sc-tag">队列（容量 ${st.limit}）</text>`];
    for (let i = 0; i < st.limit; i++) {
      const x = 10 + i * 90, item = st.items[i];
      out.push(`<g data-x="slot-${i}"><rect x="${x}" y="32" width="80" height="40" rx="4" class="${item === undefined ? 'sc-muted' : i === st.lit ? 'sc-core' : 'sc-box'}"/>`);
      out.push(`<text x="${x + 40}" y="57" text-anchor="middle" class="sc-sub">${esc(item === undefined ? '空' : item)}</text></g>`);
    }
    return { svg: out.join(''), height: 84, counters: { size: st.items.length, done: st.done } };
  }

  // 可选：点 data-x 元素时的说明；table 是 {head, rows, mark}
  function pick(st, id) {
    const i = Number(id.split('-')[1]);
    return { title: `第 ${i + 1} 格`, text: st.items[i] === undefined ? '这一格还空着。' : `这一格是 ${st.items[i]}。` };
  }

  return { init, act, view, pick };
})();
