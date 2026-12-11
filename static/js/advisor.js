/**
 * KrishiDristi - Advisor Reactive Engine & Dynamic Charting
 * Implements real-time calculation and Chart.js integration for
 * Sell/Hold recommendation, Mandi ranking, and Fair-Price middleman checking.
 */

document.addEventListener('DOMContentLoaded', function() {
    initAdvisorEngine();
    initPriceChart();
    initFairPriceChecker();
});

let priceChartInstance = null;
const _advEl = document.getElementById('advisor-data');
const ADV = _advEl ? JSON.parse(_advEl.textContent) : {};
const T = (k, d) => (window.KD ? window.KD.tr(k, d) : d);

function initAdvisorEngine() {
    const qtySlider = document.getElementById('slider-qty');
    const distSlider = document.getElementById('slider-dist');
    const rateSlider = document.getElementById('slider-rate');
    const storageSlider = document.getElementById('slider-storage');

    if (!qtySlider) return;

    function recalculate() {
        const qty = parseFloat(qtySlider.value) || 40;
        const dist = parseFloat(distSlider ? distSlider.value : 25) || 25;
        const rate = parseFloat(rateSlider ? rateSlider.value : 0.65) || 0.65;
        const days = parseFloat(storageSlider ? storageSlider.value : 10) || 10;

        // Display slider labels
        const qtyVal = document.getElementById('val-qty');
        const distVal = document.getElementById('val-dist');
        const rateVal = document.getElementById('val-rate');
        const storageVal = document.getElementById('val-storage');

        if (qtyVal) qtyVal.innerText = `${qty} ${T('quintals','Quintals')}`;
        if (distVal) distVal.innerText = `${dist} km`;
        if (rateVal) rateVal.innerText = `₹${rate.toFixed(2)}/qtl/km`;
        if (storageVal) storageVal.innerText = `${days} ${T('days','Days')}`;

        // Get base modal price from data attribute
        const modalPrice = parseFloat(document.getElementById('advisor-container')?.dataset.modalPrice) || 0;
        const mandiFeePct = parseFloat(document.getElementById('advisor-container')?.dataset.mandiFeePct) || 1.5;
        const storageCostMonth = parseFloat(document.getElementById('advisor-container')?.dataset.storageCost) || 32;

        // Net Profit Calculations (Section 8.1)
        const grossRevenue = modalPrice * qty;
        const transportCost = dist * rate * qty;
        const mandiFee = (mandiFeePct / 100) * grossRevenue;
        const netProfit = grossRevenue - transportCost - mandiFee;
        const netPerQtl = netProfit / qty;

        // Holding Gain Projection (Section 8.2)
        const seasonal = ADV.seasonal || {};
        const expectedPriceRisePct = (seasonal[String(days)] !== undefined ? seasonal[String(days)] : 0);
        const expectedFuturePrice = modalPrice * (1 + expectedPriceRisePct / 100);
        const grossHoldGain = (expectedFuturePrice - modalPrice) * qty;
        const storageCost = (storageCostMonth / 30.0) * days * qty;
        const spoilage = ((ADV.spoilage_pct_month || 0) / 100) * (days / 30.0) * modalPrice * qty;
        const netHoldGain = grossHoldGain - storageCost - spoilage;

        // Update DOM
        const grossEl = document.getElementById('stat-gross-revenue');
        const transportEl = document.getElementById('stat-transport-cost');
        const feeEl = document.getElementById('stat-mandi-fee');
        const netEl = document.getElementById('stat-net-profit');
        const netPerQtlEl = document.getElementById('stat-net-per-qtl');
        const holdGainEl = document.getElementById('stat-hold-gain');

        if (grossEl) grossEl.innerText = `₹${Math.round(grossRevenue).toLocaleString('en-IN')}`;
        if (transportEl) transportEl.innerText = `-₹${Math.round(transportCost).toLocaleString('en-IN')}`;
        if (feeEl) feeEl.innerText = `-₹${Math.round(mandiFee).toLocaleString('en-IN')}`;
        if (netEl) netEl.innerText = `₹${Math.round(netProfit).toLocaleString('en-IN')}`;
        if (netPerQtlEl) netPerQtlEl.innerText = `₹${Math.round(netPerQtl).toLocaleString('en-IN')}/qtl`;
        if (holdGainEl) {
            holdGainEl.innerText = `${netHoldGain >= 0 ? '+' : ''}₹${Math.round(netHoldGain).toLocaleString('en-IN')}`;
            holdGainEl.className = netHoldGain >= 0 ? 'text-emerald-600 font-bold' : 'text-rose-600 font-bold';
        }

        // Dynamic update of comparison cards
        updateMandiCards(qty, rate);
    }

    [qtySlider, distSlider, rateSlider, storageSlider].forEach(slider => {
        if (slider) slider.addEventListener('input', recalculate);
    });

    recalculate();
}

function updateMandiCards(qty, rate) {
    const cards = document.querySelectorAll('.mandi-compare-card');
    let bestProfit = -Infinity;
    let bestCard = null;

    cards.forEach(card => {
        const price = parseFloat(card.dataset.price);
        const dist = parseFloat(card.dataset.distance);
        const feePct = parseFloat(card.dataset.feePct);

        const gross = price * qty;
        const trans = dist * rate * qty;
        const fee = (feePct / 100) * gross;
        const net = gross - trans - fee;

        const netEl = card.querySelector('.card-net-profit');
        const transEl = card.querySelector('.card-trans-cost');
        if (netEl) netEl.innerText = `₹${Math.round(net).toLocaleString('en-IN')}`;
        if (transEl) transEl.innerText = `₹${Math.round(trans).toLocaleString('en-IN')}`;

        if (net > bestProfit) {
            bestProfit = net;
            bestCard = card;
        }
    });

    cards.forEach(card => {
        const badge = card.querySelector('.best-value-badge');
        if (badge) {
            badge.style.display = (card === bestCard) ? 'inline-flex' : 'none';
        }
    });
}

function initPriceChart() {
    const canvas = document.getElementById('priceTrendChart');
    if (!canvas || typeof Chart === 'undefined') return;

    const chartData = ADV.chart || {'7d': {labels: [], data: []}, '15d': {labels: [], data: []}, '30d': {labels: [], data: []}};

    const ctx = canvas.getContext('2d');
    const gradient = ctx.createLinearGradient(0, 0, 0, 300);
    gradient.addColorStop(0, 'rgba(16, 185, 129, 0.45)');
    gradient.addColorStop(1, 'rgba(16, 185, 129, 0.0)');

    priceChartInstance = new Chart(ctx, {
        type: 'line',
        data: {
            labels: chartData['7d'].labels,
            datasets: [{
                label: T('chart_label','Modal Mandi Price (₹/Quintal)'),
                data: chartData['7d'].data,
                borderColor: '#059669',
                borderWidth: 3,
                backgroundColor: gradient,
                fill: true,
                tension: 0.35,
                pointBackgroundColor: '#064e3b',
                pointBorderColor: '#ffffff',
                pointBorderWidth: 2,
                pointRadius: 4,
                pointHoverRadius: 7,
            }]
        },
        options: {
            responsive: true,
            maintainAspectRatio: false,
            plugins: {
                legend: { display: false },
                tooltip: {
                    backgroundColor: '#064e3b',
                    titleFont: { size: 13, weight: 'bold' },
                    bodyFont: { size: 14 },
                    padding: 12,
                    callbacks: {
                        label: function(context) {
                            return ` ${T('price','Price')}: ₹${context.raw.toLocaleString('en-IN')}/qtl`;
                        }
                    }
                }
            },
            scales: {
                x: {
                    grid: { display: false }
                },
                y: {
                    grid: { color: 'rgba(226, 232, 240, 0.7)' },
                    ticks: {
                        callback: function(val) { return `₹${val}`; }
                    }
                }
            }
        }
    });

    // Timeframe switch buttons
    document.querySelectorAll('.timeframe-btn').forEach(btn => {
        btn.addEventListener('click', function() {
            document.querySelectorAll('.timeframe-btn').forEach(b => {
                b.classList.remove('bg-emerald-600', 'text-white');
                b.classList.add('bg-slate-100', 'text-slate-700');
            });
            this.classList.add('bg-emerald-600', 'text-white');
            this.classList.remove('bg-slate-100', 'text-slate-700');

            const range = this.dataset.range || '7d';
            if (chartData[range] && priceChartInstance) {
                priceChartInstance.data.labels = chartData[range].labels;
                priceChartInstance.data.datasets[0].data = chartData[range].data;
                priceChartInstance.update();
            }
        });
    });
}

function initFairPriceChecker() {
    const offerInput = document.getElementById('trader-offer-input');
    const resultBox = document.getElementById('fair-price-result');
    if (!offerInput || !resultBox) return;

    const minFair = parseFloat(offerInput.dataset.fairMin) || 0;
    const maxFair = parseFloat(offerInput.dataset.fairMax) || 0;

    offerInput.addEventListener('input', function() {
        const val = parseFloat(this.value);
        if (isNaN(val) || val <= 0) {
            resultBox.innerHTML = '<span class="text-slate-400">' + T('fair_enter','Enter trader rate to verify fair price') + '</span>';
            return;
        }

        if (val < minFair) {
            const diff = minFair - val;
            resultBox.innerHTML = `
                <div class="p-3 rounded-xl bg-rose-50 border border-rose-200 text-rose-800 text-xs">
                    <strong class="font-bold flex items-center gap-1 text-sm text-rose-900">
                        ⚠️ ${T('fair_low_h','Underpayment Warning!')}
                    </strong>
                    ${T('fair_low_b','Trader is quoting below the 30-day fair floor. Do not accept this rate.')} (₹${diff.toLocaleString('en-IN')}/qtl &lt; ₹${minFair.toLocaleString('en-IN')})
                </div>
            `;
        } else if (val > maxFair) {
            resultBox.innerHTML = `
                <div class="p-3 rounded-xl bg-purple-50 border border-purple-200 text-purple-800 text-xs">
                    <strong class="font-bold flex items-center gap-1 text-sm text-purple-900">
                        ✨ ${T('fair_high_h','Premium Offer!')}
                    </strong>
                    ₹${val.toLocaleString('en-IN')}/qtl — ${T('fair_high_b','above the usual market band. Highly profitable to sell!')}
                </div>
            `;
        } else {
            resultBox.innerHTML = `
                <div class="p-3 rounded-xl bg-emerald-50 border border-emerald-200 text-emerald-800 text-xs">
                    <strong class="font-bold flex items-center gap-1 text-sm text-emerald-900">
                        ✅ ${T('fair_ok_h','Fair Market Range')}
                    </strong>
                    ₹${val.toLocaleString('en-IN')}/qtl — ${T('fair_ok_b','within the expected fair corridor')} (₹${minFair} - ₹${maxFair}).
                </div>
            `;
        }
    });
}
