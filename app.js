(function () {
  const D = window.DASHBOARD_DATA;
  if (!D) { document.body.innerHTML = '<p style="padding:40px;color:#c0392b">数据脚本未加载，请确认 data.js 与 index.html 位于同一目录。</p>'; return; }

  const $ = (s, root = document) => root.querySelector(s);
  const $$ = (s, root = document) => Array.from(root.querySelectorAll(s));
  const esc = (v) => String(v ?? '').replace(/[&<>"']/g, (c) => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' }[c]));
  const fmt = (v) => typeof v === 'number' ? v.toLocaleString('zh-CN', { maximumFractionDigits: 2 }) : esc(v);

  const params = new URLSearchParams(location.search);
  if (params.get('autologin') === '1') localStorage.setItem('dq_login', '1');

  let currentHeaders = [];
  let currentRows = [];
  const validTabs = ['overview', 'catalog', 'rules', 'ledger', 'scores', 'changes', 'lineage'];
  let activeTab = validTabs.includes(params.get('tab')) ? params.get('tab') : 'overview';

  const loginForm = $('#loginForm');
  const loginError = $('#loginError');
  loginForm.addEventListener('submit', (e) => {
    e.preventDefault();
    const u = $('#user').value.trim();
    const p = $('#pass').value;
    if (u === D.meta.loginUser && p === D.meta.loginPass) {
      localStorage.setItem('dq_login', '1');
      showApp();
    } else {
      loginError.textContent = '账号或访问口令不正确，请使用页面下方演示账号。';
    }
  });
  $('#logoutBtn').addEventListener('click', () => {
    localStorage.removeItem('dq_login');
    $('#appView').classList.add('hidden');
    $('#loginView').classList.remove('hidden');
  });

  function showApp() {
    $$('#nav button').forEach((b) => b.classList.toggle('active', b.dataset.tab === activeTab));
    $('#loginView').classList.add('hidden');
    $('#appView').classList.remove('hidden');
    render(activeTab);
  }

  $$('#nav button').forEach((b) => b.addEventListener('click', () => {
    $$('#nav button').forEach((x) => x.classList.remove('active'));
    b.classList.add('active');
    activeTab = b.dataset.tab;
    render(activeTab);
  }));

  $('#exportBtn').addEventListener('click', () => {
    if (!currentRows.length) return;
    const lines = [currentHeaders, ...currentRows].map((r) => r.map((v) => '"' + String(v ?? '').replace(/"/g, '""') + '"').join(','));
    const blob = new Blob(['\ufeff' + lines.join('\n')], { type: 'text/csv;charset=utf-8' });
    const a = document.createElement('a');
    a.href = URL.createObjectURL(blob);
    a.download = `${activeTab}_${D.meta.sid}.csv`;
    a.click();
    URL.revokeObjectURL(a.href);
  });

  const titles = {
    overview: ['总览', '四张表 · 29 条规则 · 40 行人工基准'],
    catalog: ['资产目录', '31 个原始字段 + 2 个 v2 新增字段，支持主题域/表/字段检索'],
    rules: ['质量规则', '覆盖完整性、唯一性、有效性、规范性、准确性、及时性六类维度'],
    ledger: ['人工台账', '随机种子 20261015 抽取的 40 行订单行逐类标注'],
    scores: ['对账与评分', '0—100 质量分、单维度权重 ±10pp 敏感性与人工/机器对账'],
    changes: ['变更与留痕', 'CR-A-01 变更响应、决策日志、AI 纠错与澄清单'],
    lineage: ['血缘关系', '客户、商品、退款与订单行之间的关联路径'],
  };

  function render(tab) {
    $('#pageTitle').textContent = titles[tab][0];
    $('#pageDesc').textContent = titles[tab][1];
    const fn = { overview: renderOverview, catalog: renderCatalog, rules: renderRules, ledger: renderLedger, scores: renderScores, changes: renderChanges, lineage: renderLineage }[tab];
    fn();
    window.scrollTo(0, 0);
  }

  function tableHTML(headers, rows, opt = {}) {
    currentHeaders = headers;
    currentRows = rows;
    if (!rows.length) return '<div class="note">当前筛选条件下没有记录。</div>';
    const body = rows.map((r, i) => '<tr><td>' + (i + 1) + '</td>' + r.map((v, j) => '<td>' + (opt.render && opt.render[j] ? opt.render[j](v, r) : fmt(v)) + '</td>').join('') + '</tr>').join('');
    return '<div class="table-wrap"><table><thead><tr><th>#</th>' + headers.map((h) => '<th>' + esc(h) + '</th>').join('') + '</tr></thead><tbody>' + body + '</tbody></table></div>';
  }

  function bar(label, value, max, suffix = '') {
    const pct = Math.max(0, Math.min(100, Number(value) / max * 100));
    return `<div class="bar-row"><span>${esc(label)}</span><div class="bar-track"><div class="bar-fill" style="width:${pct}%"></div></div><strong>${fmt(value)}${suffix}</strong></div>`;
  }

  function renderOverview() {
    const totals = D.ledger.reduce((a, r) => { a[5] += r[5]; a[6] += r[6]; a[7] += r[7]; a[8] += r[8]; a[9] += r[9]; a[10] += r[10]; a[14] += r[14]; return a; }, [0,0,0,0,0,0,0,0,0,0,0,0,0,0,0]);
    const html = `
      <div class="kpis">
        <div class="kpi"><div class="label">全局质量分（按行加权）</div><div class="value">82.55</div><div class="foot">四表 29,097 行 · 基准日 2026-12-01</div></div>
        <div class="kpi"><div class="label">质量规则总数</div><div class="value">29</div><div class="foot">v1 23 条 + v2 新增 6 条</div></div>
        <div class="kpi"><div class="label">已确认真实缺陷</div><div class="value">${totals[14]}</div><div class="foot">40 行人工基准样本</div></div>
        <div class="kpi"><div class="label">v2 渠道改写</div><div class="value">1,587</div><div class="foot">口径统一，旧值残留 0 行</div></div>
      </div>
      <div class="grid2">
        <div class="card"><h2>图1 按表的记录数与问题命中次数</h2>
          ${bar('products · 记录', 400, 25997)}${bar('products · 问题', 38, 24498)}
          ${bar('customers · 记录', 2500, 25997)}${bar('customers · 问题', 2118, 24498)}
          ${bar('orders · 记录', 25997, 25997)}${bar('orders · 问题', 24498, 24498)}
          ${bar('refunds · 记录', 200, 25997)}${bar('refunds · 问题', 47, 24498)}
          <div class="legend"><span>问题数为六维度规则命中次数，未按行去重</span></div>
        </div>
        <div class="card"><h2>图2 六维度平均质量得分</h2>
          ${['完整性','唯一性','规范性','有效性','准确性','时效性'].map((n, i) => {
            const vals = D.scores.map((s) => s[2 + i]);
            const avg = vals.reduce((a,b)=>a+b,0) / vals.length;
            return bar(n, avg.toFixed(2), 100, ' 分');
          }).join('')}
          <div class="note">规范性平均得分最低，主要受客户日期多格式与订单渠道别名影响；完整性受线上订单门店空值影响。</div>
        </div>
      </div>
      <div class="card"><h2>核心发现</h2>
        <p>1. 订单表 25,997 行只有 18,000 个 order_id，6,435 个订单含多行；order_id 不能作为行级主键。</p>
        <p>2. 全表存在 250 组 (order_id, line_no) 全字段重复，属于真实冗余；另有 282 行创建时间早于下单日期。</p>
        <p>3. v2 映射后渠道规范值由 7 种原值收敛为 4 种，改写 1,587 行；非规范命中下降是口径统一，不代表原数据缺陷自行消失。</p>
      </div>`;
    $('#content').innerHTML = html;
    currentRows = []; currentHeaders = [];
  }

  function renderCatalog() {
    $('#content').innerHTML = `
      <div class="card">
        <div class="toolbar">
          <input id="catSearch" type="search" placeholder="搜索主题域、表名、字段名或业务含义，如 channel / 渠道 / 成本" />
          <select id="catTable"><option value="">全部表</option>${[...new Set(D.dictionary.map(r=>r[0]))].map(t=>`<option>${esc(t)}</option>`).join('')}</select>
        </div>
        <div id="catResult"></div>
        <div class="note">责任人、更新频率在源材料中没有依据，统一标为“待确认”；所有字段含义均附判断依据。</div>
      </div>`;
    const draw = () => {
      const q = $('#catSearch').value.trim().toLowerCase();
      const t = $('#catTable').value;
      const rows = D.dictionary.filter((r) => (!t || r[0] === t) && (!q || r.join(' ').toLowerCase().includes(q)));
      $('#catResult').innerHTML = tableHTML(['表名','字段名','业务含义','类型','必填','取值范围/约束','来源','责任人','更新频率','敏感级别','判断依据'], rows, { render: { 3: v => `<span class="tag info">${esc(v)}</span>`, 9: v => v.startsWith('待') ? esc(v) : `<span class="tag low">${esc(v)}</span>` } });
    };
    $('#catSearch').addEventListener('input', draw);
    $('#catTable').addEventListener('change', draw);
    draw();
  }

  function renderRules() {
    $('#content').innerHTML = `
      <div class="card">
        <div class="toolbar">
          <input id="ruleSearch" type="search" placeholder="搜索规则ID、判定条件或证据" />
          <select id="ruleDim"><option value="">全部维度</option>${[...new Set(D.rules.map(r=>r[2]))].map(x=>`<option>${esc(x)}</option>`).join('')}</select>
          <select id="ruleVer"><option value="">全部版本</option><option value="v1">v1</option><option value="v2">v2</option></select>
        </div>
        <div id="ruleResult"></div>
        <div class="note">严重度：高＝会污染下游结论或需阻断；中＝需人工复核；低/提示＝可保留但需登记。</div>
      </div>`;
    const draw = () => {
      const q = $('#ruleSearch').value.trim().toLowerCase();
      const dim = $('#ruleDim').value;
      const ver = $('#ruleVer').value;
      const rows = D.rules.filter((r) => (!dim || r[2] === dim) && (!ver || r[1] === ver) && (!q || r.join(' ').toLowerCase().includes(q)));
      $('#ruleResult').innerHTML = tableHTML(['ID','版本','维度','判定条件','命中数','严重度','证据','处理说明'], rows, { render: { 1: v => `<span class="tag ${v==='v2'?'mid':'info'}">${esc(v)}</span>`, 5: v => `<span class="tag ${v==='高'?'high':v==='中'?'mid':'low'}">${esc(v)}</span>` } });
    };
    ['#ruleSearch','#ruleDim','#ruleVer'].forEach(s => $(s).addEventListener(s === '#ruleSearch' ? 'input' : 'change', draw));
    draw();
  }

  function renderLedger() {
    const labels = ['全部','空值','重复','孤儿外键','格式不一致','金额异常','时间倒挂','已确认缺陷'];
    $('#content').innerHTML = `
      <div class="card">
        <div class="toolbar">
          <input id="ledSearch" type="search" placeholder="搜索 order_id 或证据" />
          <select id="ledFilter">${labels.map(x=>`<option>${x}</option>`).join('')}</select>
        </div>
        <div id="ledResult"></div>
        <div class="note">“空值”列记录所有空单元格；其中 26 条 store_id 空值按字段清单属于业务允许，1 条 cost_amount 空值标为待确认，均不计入“已确认缺陷”。</div>
      </div>`;
    const idxMap = { '空值':5, '重复':6, '孤儿外键':7, '格式不一致':8, '金额异常':9, '时间倒挂':10, '已确认缺陷':14 };
    const draw = () => {
      const q = $('#ledSearch').value.trim().toLowerCase();
      const f = $('#ledFilter').value;
      const key = idxMap[f];
      const rows = D.ledger.filter((r) => (!q || (r[3] + ' ' + r[11]).toLowerCase().includes(q)) && (f === '全部' || Number(r[key]) === 1));
      $('#ledResult').innerHTML = tableHTML(['序','索引','CSV行','order_id','行号','空值','重复','孤儿','格式','金额','倒挂','证据','业务判定','说明','缺陷数'], rows, {
        render: {
          5: v => `<span class="dot ${v?'on':''}"></span>${v}`, 6: v => `<span class="dot ${v?'on':''}"></span>${v}`, 7: v => `<span class="dot ${v?'on':''}"></span>${v}`,
          8: v => `<span class="dot ${v?'on':''}"></span>${v}`, 9: v => `<span class="dot ${v?'on':''}"></span>${v}`, 10: v => `<span class="dot ${v?'on':''}"></span>${v}`,
          12: v => `<span class="tag ${v==='真实缺陷'?'high':v==='干净'?'low':'mid'}">${esc(v)}</span>`,
          14: v => `<span class="tag ${v?'high':''}">${v}</span>`
        }
      });
    };
    $('#ledSearch').addEventListener('input', draw);
    $('#ledFilter').addEventListener('change', draw);
    draw();
  }

  function renderScores() {
    const scoreRows = D.scores;
    const sensRows = D.sensitivity;
    const html = `
      <div class="grid2">
        <div class="card"><h2>质量分（0—100）</h2>${tableHTML(['表','记录数','完整性','唯一性','规范性','有效性','准确性','时效性','加权总分'], scoreRows, { render: { 8: v => `<strong>${esc(v)}</strong>` } })}
          <div class="note">维度权重：完整性20%、唯一性15%、规范性15%、有效性15%、准确性20%、时效性15%。全局按行加权总分 82.55。</div>
        </div>
        <div class="card"><h2>权重敏感性（±10pp）</h2>${tableHTML(['维度','原权重','+10pp权重','+10pp总分','Δ','−10pp权重','−10pp总分','Δ'], sensRows, { render: { 4: v => `<span class="tag ${Number(v)<0?'high':'low'}">${v>0?'+':''}${esc(v)}</span>`, 7: v => `<span class="tag ${Number(v)<0?'high':'low'}">${v>0?'+':''}${esc(v)}</span>` } })}
          <div class="note">完整性是最敏感维度：+10pp 使总分下降 6.25 分，−10pp 使总分上升 7.61 分。</div>
        </div>
      </div>
      <div class="card"><h2>人工—机器对账摘要</h2>
        ${tableHTML(['维度','人工40行','机器40行','机器全表','结论'], [
          ['空值',27,27,'customer_id 1020 / cost 1327 / store 18153','27 处命中中 26 条线上门店空值为业务允许；1 条成本空值待确认'],
          ['重复',2,2,'250 组','样本命中 2 行，与人工一致'],
          ['孤儿外键',4,4,'customer 277 / product 515','样本命中 4 行，与人工一致'],
          ['格式',5,5,'日期 792 / 渠道 1587','样本命中 5 行，与人工一致'],
          ['金额',1,1,'互斥分层 1805','样本命中 1 行，与人工一致'],
          ['时间倒挂',1,1,'282','样本命中 1 行，与人工一致'],
        ])}
      </div>`;
    $('#content').innerHTML = html;
  }

  function renderChanges() {
    $('#content').innerHTML = `
      <div class="card"><h2>v1 → v2 差异与推翻结论</h2>${tableHTML(['编号','主题','v1结论','v2结果','变化量','解释'], D.v2diff)}</div>
      <div class="grid2">
        <div class="card"><h2>决策日志（6 条）</h2>${tableHTML(['编号','主题','备选方案','选择及理由','代价','影响幅度'], D.decisions)}</div>
        <div class="card"><h2>AI 纠错记录（5 条）</h2>${tableHTML(['编号','环节','AI原始输出','数据反证','修正','证据'], D.aiErrors)}</div>
      </div>
      <div class="grid2">
        <div class="card"><h2>业务沟通反证</h2>${tableHTML(['编号','来源','业务方说法','数据证据','结论','处理口径'], D.contradictions)}</div>
        <div class="card"><h2>澄清单</h2>${tableHTML(['编号','问题','涉及字段','已尝试验证','回复','收到日期','状态'], D.clarifications)}</div>
      </div>`;
  }

  function renderLineage() {
    $('#content').innerHTML = `
      <div class="card">
        <div class="lineage">
          <div class="node"><h3>customers / customers_v2</h3><p>粒度：一行一客户</p><p>键：customer_id</p><p>v2 新增 is_blacklist、prefer_channel</p></div>
          <div class="arrow">→<small>customer_id<br/>1:N</small></div>
          <div class="node"><h3>orders（事实表）</h3><p>粒度：一行一订单行</p><p>复合键：order_id + line_no</p><p>25,997 行 · 18,000 个订单</p></div>
          <div class="arrow">←<small>product_id<br/>1:N</small></div>
          <div class="node"><h3>products</h3><p>粒度：一行一 SKU</p><p>键：product_id</p><p>400 行 · 8 字段</p></div>
        </div>
        <div class="flow-note"><strong>退款血缘（v2 新增）：</strong>refunds 通过 (order_id, line_no) 关联 orders 的订单行，当前 200 行中 15 行无法关联、1 行退款早于下单、3 行正向超额退款。channel_map 作为维表映射 orders.channel 的 7 种原值为 4 种规范值，改写 1,587 行，计数守恒 25,997。</div>
      </div>
      <div class="card"><h2>字段假设与证据（12 项）</h2>${tableHTML(['表','字段','业务含义','类型','必填','样本证据','判断','验证状态'], D.fieldAssumptions)}</div>`;
  }

  if (localStorage.getItem('dq_login') === '1') showApp();
})();
