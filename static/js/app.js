const API = {
    async get(url) {
        const res = await fetch(url);
        if (!res.ok) throw new Error(`API error: ${res.status}`);
        return res.json();
    }
};

const state = {
    currentView: 'dashboard',
    currentSymbol: null,
    chart: null,
    chartPeriod: '1mo',
    chartInterval: '1d',
};

// Utility
function fmt(n, decimals = 2) {
    if (n == null || isNaN(n)) return 'N/A';
    return Number(n).toLocaleString(undefined, { minimumFractionDigits: decimals, maximumFractionDigits: decimals });
}

function fmtLarge(n) {
    if (n == null || isNaN(n) || n === 0) return 'N/A';
    const abs = Math.abs(n);
    if (abs >= 1e12) return (n / 1e12).toFixed(2) + 'T';
    if (abs >= 1e9) return (n / 1e9).toFixed(2) + 'B';
    if (abs >= 1e6) return (n / 1e6).toFixed(2) + 'M';
    if (abs >= 1e3) return (n / 1e3).toFixed(2) + 'K';
    return n.toFixed(2);
}

function fmtPct(n) {
    if (n == null || isNaN(n)) return 'N/A';
    return (n * 100).toFixed(2) + '%';
}

function changeClass(val) {
    return val >= 0 ? 'positive' : 'negative';
}

function changeArrow(val) {
    return val >= 0 ? '\u25B2' : '\u25BC';
}

function showLoading(el) {
    el.innerHTML = '<div class="loading"><div class="spinner"></div>Loading...</div>';
}

function showEmpty(el, msg = 'No data available') {
    el.innerHTML = `<div class="empty-state">${msg}</div>`;
}

// Views
function switchView(view) {
    document.querySelectorAll('.view').forEach(v => v.classList.remove('active'));
    document.querySelectorAll('.nav-btn').forEach(b => b.classList.remove('active'));

    document.getElementById(`view-${view}`).classList.add('active');
    const navBtn = document.querySelector(`[data-view="${view}"]`);
    if (navBtn) navBtn.classList.add('active');

    state.currentView = view;
}

// Dashboard
async function loadDashboard() {
    loadIndices();
    loadSectors();
    loadTopMovers();
    loadNews();
}

async function loadIndices() {
    const container = document.getElementById('indices-grid');
    showLoading(container);
    try {
        const data = await API.get('/api/market/overview');
        if (!data.indices.length) { showEmpty(container); return; }
        container.innerHTML = data.indices.map(idx => `
            <div class="card" onclick="viewTicker('${idx.symbol}')">
                <div class="card-symbol">${idx.symbol}</div>
                <div class="card-name">${idx.name}</div>
                <div class="card-price">${fmt(idx.price)}</div>
                <div class="card-change ${changeClass(idx.change)}">
                    ${changeArrow(idx.change)} ${fmt(idx.change)} (${fmt(idx.change_percent)}%)
                </div>
            </div>
        `).join('');
    } catch (e) {
        showEmpty(container, 'Failed to load indices');
    }
}

async function loadSectors() {
    const container = document.getElementById('sectors-list');
    showLoading(container);
    try {
        const data = await API.get('/api/market/sectors');
        if (!data.sectors.length) { showEmpty(container); return; }
        container.innerHTML = '<div class="sector-list">' + data.sectors.map(s => `
            <div class="sector-item" onclick="viewTicker('${s.symbol}')">
                <span class="sector-name">${s.name}</span>
                <span class="sector-change ${changeClass(s.change_percent)}">${fmt(s.change_percent)}%</span>
            </div>
        `).join('') + '</div>';
    } catch (e) {
        showEmpty(container, 'Failed to load sectors');
    }
}

async function loadTopMovers() {
    const gainersEl = document.getElementById('gainers-table');
    const losersEl = document.getElementById('losers-table');
    showLoading(gainersEl);
    showLoading(losersEl);
    try {
        const data = await API.get('/api/market/top-movers');

        gainersEl.innerHTML = moversTableHTML(data.gainers);
        losersEl.innerHTML = moversTableHTML(data.losers);
    } catch (e) {
        showEmpty(gainersEl, 'Failed to load');
        showEmpty(losersEl, 'Failed to load');
    }
}

function moversTableHTML(items) {
    if (!items.length) return '<div class="empty-state">No data</div>';
    return `<table class="movers-table">
        <thead><tr><th>Symbol</th><th>Price</th><th>Change</th></tr></thead>
        <tbody>${items.map(i => `
            <tr onclick="viewTicker('${i.symbol}')">
                <td class="symbol-cell">${i.symbol}</td>
                <td>${fmt(i.price)}</td>
                <td class="${changeClass(i.change_percent)}">${changeArrow(i.change_percent)} ${fmt(i.change_percent)}%</td>
            </tr>
        `).join('')}</tbody>
    </table>`;
}

async function loadNews() {
    const container = document.getElementById('news-feed');
    showLoading(container);
    try {
        const data = await API.get('/api/news/general');
        if (!data.articles.length) { showEmpty(container, 'No news available'); return; }
        container.innerHTML = data.articles.map(a => `
            <div class="news-item">
                <a href="${a.link}" target="_blank" rel="noopener">${a.title}</a>
                <div class="news-meta">${a.source} &bull; ${a.published}</div>
                ${a.summary ? `<div class="news-summary">${a.summary}</div>` : ''}
            </div>
        `).join('');
    } catch (e) {
        showEmpty(container, 'Failed to load news');
    }
}

// Ticker Detail View
async function viewTicker(symbol) {
    state.currentSymbol = symbol;
    switchView('ticker');

    const quoteEl = document.getElementById('ticker-quote');
    const chartEl = document.getElementById('ticker-chart-canvas');
    const financialsEl = document.getElementById('ticker-financials');
    const newsEl = document.getElementById('ticker-news');

    showLoading(quoteEl);

    loadTickerQuote(symbol);
    loadTickerChart(symbol, '1mo', '1d');
    loadTickerFinancials(symbol);
    loadTickerNews(symbol);
}

async function loadTickerQuote(symbol) {
    const container = document.getElementById('ticker-quote');
    try {
        const q = await API.get(`/api/market/quote/${symbol}`);
        const change = q.price - q.previous_close;
        const changePct = q.previous_close ? (change / q.previous_close * 100) : 0;

        container.innerHTML = `
            <div class="quote-header">
                <div class="quote-title">
                    <h2>${q.name} <span class="ticker-badge">${q.symbol}</span></h2>
                    <div class="meta">${q.sector} &bull; ${q.industry} &bull; ${q.exchange}</div>
                </div>
                <div class="quote-price-block">
                    <div class="price">${q.currency === 'USD' ? '$' : ''}${fmt(q.price)}</div>
                    <div class="change-line ${changeClass(change)}">
                        ${changeArrow(change)} ${fmt(change)} (${fmt(changePct)}%)
                    </div>
                </div>
            </div>
            ${q.description ? `<div class="description-box">${q.description}</div>` : ''}
            <div class="metrics-grid">
                <div class="metric-item"><span class="metric-label">Market Cap</span><span class="metric-value">${fmtLarge(q.market_cap)}</span></div>
                <div class="metric-item"><span class="metric-label">P/E Ratio</span><span class="metric-value">${fmt(q.pe_ratio)}</span></div>
                <div class="metric-item"><span class="metric-label">Forward P/E</span><span class="metric-value">${fmt(q.forward_pe)}</span></div>
                <div class="metric-item"><span class="metric-label">EPS</span><span class="metric-value">${fmt(q.eps)}</span></div>
                <div class="metric-item"><span class="metric-label">Open</span><span class="metric-value">${fmt(q.open)}</span></div>
                <div class="metric-item"><span class="metric-label">Day Range</span><span class="metric-value">${fmt(q.day_low)} - ${fmt(q.day_high)}</span></div>
                <div class="metric-item"><span class="metric-label">52W Range</span><span class="metric-value">${fmt(q['52w_low'])} - ${fmt(q['52w_high'])}</span></div>
                <div class="metric-item"><span class="metric-label">Volume</span><span class="metric-value">${fmtLarge(q.volume)}</span></div>
                <div class="metric-item"><span class="metric-label">Avg Volume</span><span class="metric-value">${fmtLarge(q.avg_volume)}</span></div>
                <div class="metric-item"><span class="metric-label">Beta</span><span class="metric-value">${fmt(q.beta)}</span></div>
                <div class="metric-item"><span class="metric-label">50D Avg</span><span class="metric-value">${fmt(q['50d_avg'])}</span></div>
                <div class="metric-item"><span class="metric-label">200D Avg</span><span class="metric-value">${fmt(q['200d_avg'])}</span></div>
                <div class="metric-item"><span class="metric-label">Dividend Yield</span><span class="metric-value">${q.dividend_yield ? fmtPct(q.dividend_yield) : 'N/A'}</span></div>
            </div>
        `;
    } catch (e) {
        showEmpty(container, 'Failed to load quote');
    }
}

async function loadTickerChart(symbol, period, interval) {
    state.chartPeriod = period;
    state.chartInterval = interval;

    document.querySelectorAll('.period-btn').forEach(b => {
        b.classList.toggle('active', b.dataset.period === period);
    });

    try {
        const data = await API.get(`/api/market/history/${symbol}?period=${period}&interval=${interval}`);
        renderChart(data);
    } catch (e) {
        console.error('Chart load error:', e);
    }
}

function renderChart(data) {
    const ctx = document.getElementById('ticker-chart-canvas');
    if (state.chart) {
        state.chart.destroy();
    }

    const labels = data.data.map(d => d.date);
    const prices = data.data.map(d => d.close);
    const volumes = data.data.map(d => d.volume);

    const isUp = prices.length >= 2 && prices[prices.length - 1] >= prices[0];
    const lineColor = isUp ? '#22c55e' : '#ef4444';
    const bgColor = isUp ? 'rgba(34,197,94,0.1)' : 'rgba(239,68,68,0.1)';

    state.chart = new Chart(ctx, {
        type: 'line',
        data: {
            labels,
            datasets: [{
                label: 'Price',
                data: prices,
                borderColor: lineColor,
                backgroundColor: bgColor,
                borderWidth: 2,
                fill: true,
                tension: 0.1,
                pointRadius: 0,
                pointHitRadius: 10,
                yAxisID: 'y',
            }, {
                label: 'Volume',
                data: volumes,
                type: 'bar',
                backgroundColor: 'rgba(99, 102, 241, 0.2)',
                borderColor: 'rgba(99, 102, 241, 0.4)',
                borderWidth: 1,
                yAxisID: 'y1',
            }]
        },
        options: {
            responsive: true,
            maintainAspectRatio: false,
            interaction: {
                mode: 'index',
                intersect: false,
            },
            plugins: {
                legend: { display: false },
                tooltip: {
                    backgroundColor: '#1e2130',
                    titleColor: '#e4e6f0',
                    bodyColor: '#9ca3af',
                    borderColor: '#2d3048',
                    borderWidth: 1,
                    padding: 12,
                    callbacks: {
                        label: function(ctx) {
                            if (ctx.datasetIndex === 0) return `Price: $${ctx.parsed.y.toFixed(2)}`;
                            return `Volume: ${fmtLarge(ctx.parsed.y)}`;
                        }
                    }
                }
            },
            scales: {
                x: {
                    grid: { color: 'rgba(45, 48, 72, 0.5)' },
                    ticks: {
                        color: '#6b7280',
                        maxTicksLimit: 12,
                        maxRotation: 0,
                    }
                },
                y: {
                    position: 'right',
                    grid: { color: 'rgba(45, 48, 72, 0.5)' },
                    ticks: {
                        color: '#6b7280',
                        callback: v => '$' + v.toFixed(2),
                    }
                },
                y1: {
                    position: 'left',
                    grid: { display: false },
                    ticks: {
                        color: '#6b7280',
                        callback: v => fmtLarge(v),
                    },
                    max: Math.max(...volumes) * 4,
                }
            }
        }
    });
}

function changePeriod(period) {
    let interval = '1d';
    if (period === '1d') interval = '5m';
    else if (period === '5d') interval = '30m';
    else if (['1mo', '3mo'].includes(period)) interval = '1d';
    else if (['6mo', '1y'].includes(period)) interval = '1d';
    else interval = '1wk';

    loadTickerChart(state.currentSymbol, period, interval);
}

async function loadTickerFinancials(symbol) {
    const container = document.getElementById('ticker-financials');
    showLoading(container);
    try {
        const data = await API.get(`/api/market/financials/${symbol}`);
        renderFinancials(data, container);
    } catch (e) {
        showEmpty(container, 'No financial data available');
    }
}

function renderFinancials(data, container) {
    const sections = [
        { key: 'income_statement', label: 'Income Statement' },
        { key: 'balance_sheet', label: 'Balance Sheet' },
        { key: 'cash_flow', label: 'Cash Flow' },
    ];

    let html = '<div class="fin-tabs">';
    sections.forEach((s, i) => {
        html += `<button class="fin-tab ${i === 0 ? 'active' : ''}" onclick="showFinTab('${s.key}', this)">${s.label}</button>`;
    });
    html += '</div>';

    sections.forEach((s, i) => {
        html += `<div class="fin-tab-content" id="fin-${s.key}" style="display:${i === 0 ? 'block' : 'none'}; overflow-x:auto;">`;
        const records = data[s.key];
        if (!records || !records.length) {
            html += '<div class="empty-state">No data</div>';
        } else {
            const keys = Object.keys(records[0]).filter(k => k !== 'date');
            html += '<table class="fin-table"><thead><tr><th>Metric</th>';
            records.forEach(r => { html += `<th>${r.date}</th>`; });
            html += '</tr></thead><tbody>';
            keys.forEach(key => {
                html += `<tr><td>${key}</td>`;
                records.forEach(r => {
                    const val = r[key];
                    html += `<td>${val != null ? fmtLarge(val) : '-'}</td>`;
                });
                html += '</tr>';
            });
            html += '</tbody></table>';
        }
        html += '</div>';
    });

    container.innerHTML = html;
}

function showFinTab(key, btn) {
    document.querySelectorAll('.fin-tab-content').forEach(el => el.style.display = 'none');
    document.querySelectorAll('.fin-tab').forEach(b => b.classList.remove('active'));
    document.getElementById(`fin-${key}`).style.display = 'block';
    btn.classList.add('active');
}

async function loadTickerNews(symbol) {
    const container = document.getElementById('ticker-news');
    showLoading(container);
    try {
        const data = await API.get(`/api/news/ticker/${symbol}`);
        if (!data.articles.length) { showEmpty(container, 'No news for this ticker'); return; }
        container.innerHTML = data.articles.map(a => `
            <div class="news-item">
                <a href="${a.link}" target="_blank" rel="noopener">${a.title}</a>
                <div class="news-meta">${a.publisher}</div>
            </div>
        `).join('');
    } catch (e) {
        showEmpty(container, 'Failed to load news');
    }
}

// Search
let searchTimeout = null;

function initSearch() {
    const input = document.getElementById('search-input');
    const results = document.getElementById('search-results');

    input.addEventListener('input', () => {
        clearTimeout(searchTimeout);
        const q = input.value.trim();
        if (q.length < 1) { results.classList.remove('active'); return; }

        searchTimeout = setTimeout(async () => {
            try {
                const data = await API.get(`/api/search/ticker?q=${encodeURIComponent(q)}`);
                if (data.results.length) {
                    results.innerHTML = data.results.map(r => `
                        <div class="search-result-item" onclick="viewTicker('${r.symbol}')">
                            <div>
                                <strong>${r.symbol}</strong>
                                <span style="color:var(--text-muted);margin-left:0.5rem">${r.name}</span>
                            </div>
                            <span style="color:var(--text-muted);font-size:0.75rem">${r.exchange}</span>
                        </div>
                    `).join('');
                    results.classList.add('active');
                } else {
                    results.innerHTML = '<div class="search-result-item">No results found</div>';
                    results.classList.add('active');
                }
            } catch (e) {
                results.classList.remove('active');
            }
        }, 400);
    });

    input.addEventListener('keydown', (e) => {
        if (e.key === 'Enter') {
            const q = input.value.trim().toUpperCase();
            if (q) {
                viewTicker(q);
                results.classList.remove('active');
                input.value = '';
            }
        }
    });

    document.addEventListener('click', (e) => {
        if (!e.target.closest('.search-container')) {
            results.classList.remove('active');
        }
    });
}

function goToDashboard() {
    switchView('dashboard');
}

// Init
document.addEventListener('DOMContentLoaded', () => {
    initSearch();
    loadDashboard();
});
