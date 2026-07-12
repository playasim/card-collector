import { useCallback, useEffect, useMemo, useState } from 'react';
import { api } from './api.js';

const baseNavItems = [
  { id: 'overview', label: '总览', icon: 'grid' },
  { id: 'cards', label: '我的藏卡', icon: 'card' },
  { id: 'market', label: '市场追踪', icon: 'chart' },
  { id: 'scan', label: '扫描录入', icon: 'scan' },
];

const rangeOptions = [
  { id: '7d', label: '7天' },
  { id: '30d', label: '30天' },
  { id: '1y', label: '年度' },
];

const fallbackCollections = [
  { id: 1, name: '篮球卡', color: '#d6b35f' },
  { id: 2, name: '足球卡', color: '#4ea998' },
  { id: 3, name: '棒球卡', color: '#4b94c6' },
  { id: 4, name: '宝可梦与 TCG', color: '#c95f68' },
  { id: 5, name: '签字与纪念卡', color: '#9b64b5' },
];

const initialsByPlayer = {
  '维克托·文班亚马': 'VW',
  '斯蒂芬·库里': 'SC',
  '卢卡·东契奇': 'LD',
  '勒布朗·詹姆斯': 'LJ',
};

const formatMoney = (cents = 0) => new Intl.NumberFormat('zh-CN', {
  style: 'currency',
  currency: 'CNY',
  maximumFractionDigits: 0,
}).format(cents / 100);

const formatPercent = (value = 0, withArrow = false) => {
  const sign = value >= 0 ? '+' : '';
  return `${withArrow && value >= 0 ? '↑ ' : ''}${sign}${value.toFixed(1)}%`;
};

function cardView(card) {
  const purchase = card.purchase_price_cents || 0;
  const gain = purchase ? ((card.current_value_cents - purchase) / purchase) * 100 : 0;
  return {
    ...card,
    initials: initialsByPlayer[card.player_name] ?? card.player_name.slice(0, 2).toUpperCase(),
    no: card.card_number || '#—',
    name: card.player_name,
    team: card.team || 'PRIVATE COLLECTION',
    tag: card.rarity || (card.grading_company ? 'GRADED' : 'BASE'),
    price: formatMoney(card.current_value_cents),
    gain: formatPercent(gain),
    tone: card.tone || 'violet',
    meta: [card.manufacturer, card.series].filter(Boolean).join(' · ') || 'CARD VAULT',
  };
}

function buildTrendPath(points) {
  if (!points.length) return 'M0 130 L830 130';
  const values = points.map((point) => point.value_cents);
  const min = Math.min(...values);
  const max = Math.max(...values);
  const span = Math.max(max - min, 1);
  const coordinates = points.map((point, index) => {
    const x = points.length === 1 ? 830 : (index / (points.length - 1)) * 830;
    const y = 130 - ((point.value_cents - min) / span) * 108;
    return { x, y };
  });
  if (coordinates.length === 1) return `M0 ${coordinates[0].y.toFixed(1)} L830 ${coordinates[0].y.toFixed(1)}`;
  if (coordinates.length === 2) return `M${coordinates[0].x.toFixed(1)} ${coordinates[0].y.toFixed(1)} L${coordinates[1].x.toFixed(1)} ${coordinates[1].y.toFixed(1)}`;
  let path = `M${coordinates[0].x.toFixed(1)} ${coordinates[0].y.toFixed(1)}`;
  for (let index = 1; index < coordinates.length - 1; index += 1) {
    const point = coordinates[index];
    const next = coordinates[index + 1];
    path += ` Q${point.x.toFixed(1)} ${point.y.toFixed(1)} ${((point.x + next.x) / 2).toFixed(1)} ${((point.y + next.y) / 2).toFixed(1)}`;
  }
  const penultimate = coordinates.at(-2);
  const last = coordinates.at(-1);
  return `${path} Q${penultimate.x.toFixed(1)} ${penultimate.y.toFixed(1)} ${last.x.toFixed(1)} ${last.y.toFixed(1)}`;
}

function Icon({ name, size = 18 }) {
  const paths = {
    grid: <><rect x="3" y="3" width="7" height="7"/><rect x="14" y="3" width="7" height="7"/><rect x="3" y="14" width="7" height="7"/><rect x="14" y="14" width="7" height="7"/></>,
    card: <><rect x="3" y="5" width="18" height="14" rx="2"/><path d="M3 9h18"/></>,
    chart: <><path d="M4 19V5"/><path d="M4 19h17"/><path d="m7 15 4-4 3 2 6-7"/></>,
    scan: <><path d="M4 8V4h4M16 4h4v4M20 16v4h-4M8 20H4v-4"/><path d="M8 12h8"/></>,
    bell: <><path d="M18 8a6 6 0 0 0-12 0c0 7-3 7-3 9h18c0-2-3-2-3-9"/><path d="M10 21h4"/></>,
    plus: <><path d="M12 5v14M5 12h14"/></>,
    close: <><path d="m6 6 12 12M18 6 6 18"/></>,
  };
  return <svg aria-hidden="true" width={size} height={size} viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="1.7" strokeLinecap="round" strokeLinejoin="round">{paths[name]}</svg>;
}

function Sidebar({ active, collections, cardCount, onSelect }) {
  const navItems = baseNavItems.map((item) => item.id === 'cards' ? { ...item, count: cardCount } : item);
  return <aside className="sidebar">
    <div className="brand">
      <div className="brand-mark">✣</div>
      <div><strong>CARD<br/>VAULT</strong><span>PRIVATE COLLECTION</span></div>
    </div>
    <p className="rail-label">WORKSPACE</p>
    <nav>
      {navItems.map((item) => <button key={item.id} className={active === item.id ? 'nav-item active' : 'nav-item'} onClick={() => onSelect(item.id)}>
        <Icon name={item.icon}/><span>{item.label}</span>{item.count !== undefined && <b>{item.count}</b>}
      </button>)}
    </nav>
    <div className="rail-rule"/>
    <p className="rail-label">COLLECTIONS</p>
    <div className="collection-list">
      {collections.map((collection) => <button key={collection.id}><i style={{ background: collection.color }}/><span>{collection.name}</span></button>)}
    </div>
    <button className="help">? <span>帮助与支持</span></button>
  </aside>;
}

function TrendChart({ points }) {
  const path = buildTrendPath(points);
  const labels = points.length ? points.filter((_, index) => index % Math.max(1, Math.floor(points.length / 4)) === 0).slice(0, 5) : [];
  return <div className="chart-wrap" aria-label="收藏价值趋势">
    <svg viewBox="0 0 830 160" preserveAspectRatio="none">
      <defs><linearGradient id="area" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stopColor="#d6b35f" stopOpacity=".12"/><stop offset="1" stopColor="#d6b35f" stopOpacity="0"/></linearGradient></defs>
      <path className="area-path" d={`${path} L830 160 L0 160 Z`}/>
      <path className="line-path" d={path}/>
    </svg>
    <div className="axis">{labels.map((point) => <span key={point.date}>{new Date(`${point.date}T00:00:00`).toLocaleDateString('en-GB', { day: '2-digit', month: 'short' }).toUpperCase()}</span>)}</div>
  </div>;
}

function CollectibleCard({ card }) {
  return <article className="collectible">
    <div className={`card-art ${card.tone}`}>
      <div className="card-meta"><span>{card.meta}</span><span>{card.no}</span></div>
      <strong>{card.initials}</strong>
      <div className="card-caption"><b>{card.tag}</b><span>{card.name}</span><small>{card.team}</small></div>
    </div>
    <div className="card-info"><h3>{card.name}</h3><div><span>{card.price}</span><em>{card.gain}</em></div></div>
  </article>;
}

function AddCardModal({ collections, onClose, onAdd }) {
  const [name, setName] = useState('');
  const [price, setPrice] = useState('');
  const [collectionId, setCollectionId] = useState(collections[0]?.id ?? '');
  const [saving, setSaving] = useState(false);
  const [error, setError] = useState('');

  const submit = async () => {
    const numericPrice = Number(price.replace(/[¥,，\s]/g, ''));
    if (!Number.isFinite(numericPrice) || numericPrice < 0) {
      setError('请输入有效的入藏价格');
      return;
    }
    setSaving(true);
    setError('');
    try {
      await onAdd({
        collection_id: Number(collectionId),
        player_name: name.trim(),
        purchase_price_cents: Math.round(numericPrice * 100),
        current_value_cents: Math.round(numericPrice * 100),
        tone: 'violet',
      });
    } catch (requestError) {
      setError(requestError.message);
      setSaving(false);
    }
  };

  return <div className="modal-backdrop" role="presentation" onMouseDown={(event) => event.target === event.currentTarget && onClose()}>
    <section className="modal" role="dialog" aria-modal="true" aria-labelledby="add-title">
      <button className="modal-close" onClick={onClose} aria-label="关闭"><Icon name="close"/></button>
      <p className="eyebrow">NEW ACQUISITION</p>
      <h2 id="add-title">添加藏卡</h2>
      <label>球员或卡片名称<input autoFocus value={name} onChange={(event) => setName(event.target.value)} placeholder="例如：科比·布莱恩特"/></label>
      <label>入藏价格<input value={price} onChange={(event) => setPrice(event.target.value)} placeholder="¥ 0" inputMode="decimal"/></label>
      <label>藏品分类<select value={collectionId} onChange={(event) => setCollectionId(event.target.value)}>{collections.map((collection) => <option key={collection.id} value={collection.id}>{collection.name}</option>)}</select></label>
      {error && <p className="form-error" role="alert">{error}</p>}
      <button className="submit" disabled={!name.trim() || !price || !collectionId || saving} onClick={submit}>{saving ? '正在保存…' : '确认入藏'}</button>
    </section>
  </div>;
}

export default function App() {
  const [active, setActive] = useState('overview');
  const [range, setRange] = useState('30d');
  const [dashboard, setDashboard] = useState(null);
  const [collections, setCollections] = useState([]);
  const [expandedCards, setExpandedCards] = useState([]);
  const [showAll, setShowAll] = useState(false);
  const [adding, setAdding] = useState(false);
  const [toast, setToast] = useState('');
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState('');
  const title = useMemo(() => baseNavItems.find((item) => item.id === active)?.label ?? '总览', [active]);

  const loadDashboard = useCallback(async (selectedRange, showLoader = false) => {
    if (showLoader) setLoading(true);
    setError('');
    try {
      const result = await api.dashboard(selectedRange);
      setDashboard(result);
    } catch (requestError) {
      setError(requestError.message);
    } finally {
      if (showLoader) setLoading(false);
    }
  }, []);

  useEffect(() => {
    let cancelled = false;
    Promise.all([api.dashboard(range), api.collections()])
      .then(([dashboardResult, collectionResult]) => {
        if (cancelled) return;
        setDashboard(dashboardResult);
        setCollections(collectionResult);
      })
      .catch((requestError) => {
        if (!cancelled) setError(requestError.message);
      })
      .finally(() => {
        if (!cancelled) setLoading(false);
      });
    return () => { cancelled = true; };
  }, []);

  const selectRange = (nextRange) => {
    setRange(nextRange);
    loadDashboard(nextRange);
  };

  const toggleAll = async () => {
    if (showAll) {
      setShowAll(false);
      return;
    }
    try {
      const page = await api.cards({ limit: 8 });
      setExpandedCards(page.items);
      setShowAll(true);
    } catch (requestError) {
      setError(requestError.message);
    }
  };

  const handleAdd = async (payload) => {
    const created = await api.createCard(payload);
    setAdding(false);
    setToast(`${created.player_name} 已加入私人藏库`);
    window.setTimeout(() => setToast(''), 2600);
    await loadDashboard(range);
    if (showAll) {
      const page = await api.cards({ limit: 8 });
      setExpandedCards(page.items);
    }
  };

  const portfolio = dashboard?.portfolio;
  const recentCards = (showAll ? expandedCards : dashboard?.recent_cards ?? []).map(cardView);
  const visibleCollections = collections.length ? collections : fallbackCollections;

  return <div className="app-shell">
    <Sidebar active={active} collections={visibleCollections} cardCount={portfolio?.card_count ?? 0} onSelect={setActive}/>
    <main>
      <header>
        <div><p className="eyebrow">WORKSPACE / 2024 SEASON</p><h1>{title}</h1></div>
        <div className="profile"><button className="bell" aria-label="通知"><Icon name="bell"/><i/></button><div><strong>季言川</strong><span>MASTER COLLECTOR</span></div><div className="avatar">J</div><span className="chevron">⌄</span></div>
      </header>

      {error && <div className="error-banner" role="alert"><span>{error}</span><button onClick={() => loadDashboard(range, true)}>重试</button></div>}
      {loading ? <section className="loading-state" aria-label="正在加载"><div/><div/><div/></section> : active === 'overview' && dashboard ? <>
        <section className="value-section">
          <div className="value-head"><div><p className="eyebrow">COLLECTION VALUE</p><div className="value-row"><h2>{formatMoney(portfolio.total_value_cents)}</h2><span>{formatPercent(portfolio.change_percent, true)}</span></div></div>
          <div className="range-tabs">{rangeOptions.map((item) => <button key={item.id} className={range === item.id ? 'selected' : ''} onClick={() => selectRange(item.id)}>{item.label}</button>)}</div></div>
          <TrendChart points={dashboard.trend}/>
        </section>

        <section className="recent-section">
          <div className="section-title"><div><p className="eyebrow">RECENT ACQUISITIONS</p><h2>新近入藏</h2></div><button onClick={toggleAll}>{showAll ? '收起' : '查看全部'} <span>›</span></button></div>
          <div className={`cards-grid ${showAll ? 'expanded' : ''}`}>{recentCards.map((card) => <CollectibleCard key={card.id} card={card}/>)}</div>
        </section>

        <section className="health-section">
          <p className="eyebrow">PORTFOLIO HEALTH</p>
          <div className="health-card"><div className="health-score"><span>{portfolio.health_score}</span></div><div className="health-copy"><h3>状态优良</h3><p>藏品流动性与赛季表现均高于市场平均。</p></div><dl><div><dt>TOTAL</dt><dd>{portfolio.card_count}</dd></div><div><dt>GRADED</dt><dd>{Math.round(portfolio.graded_percent)}%</dd></div><div><dt>ROI</dt><dd>{formatPercent(portfolio.roi_percent)}</dd></div></dl><button>探索保障方案 →</button></div>
        </section>
      </> : <section className="placeholder-view"><p className="eyebrow">CARD VAULT / {title.toUpperCase()}</p><h2>{title}</h2><p>该工作区已准备好接入真实收藏数据。返回“总览”查看完整仪表盘。</p><button onClick={() => setActive('overview')}>返回总览</button></section>}
    </main>
    <button className="add-card" onClick={() => setAdding(true)} disabled={!collections.length}><Icon name="plus"/> 添加藏卡</button>
    {adding && <AddCardModal collections={collections} onClose={() => setAdding(false)} onAdd={handleAdd}/>}
    {toast && <div className="toast" role="status">✓ {toast}</div>}
  </div>;
}
