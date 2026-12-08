'use strict';

const $ = id => document.getElementById(id);
const fmt = number => number.toLocaleString('en-US');
const pct = (number, denominator) =>
  denominator ? `${(100 * number / denominator).toFixed(2)}%` : 'N/A';
const cats = {
  spam: 'Spam',
  ads: 'Advertisements',
  gov: 'Government',
  notifs: 'Notifications',
  otp: 'OTP'
};
const sum = (items, key) => items.reduce((total, item) => total + item[key], 0);

function bar(name, number, denominator, caption = '', spam = false) {
  const ratio = denominator ? 100 * number / denominator : 0;
  return `<div class="barrow"><div class="barlabel"><strong>${name}</strong><span>${pct(number, denominator)}</span></div><div class="track"><div class="fill ${spam ? 'spam' : ''}" style="width:${ratio}%"></div></div>${caption ? `<small>${caption}</small>` : ''}</div>`;
}

function renderReport(data) {
  const totalRecords = sum(data, 'n');
  const all = Object.keys(cats)
    .map(category => {
      const items = data.filter(item => item.cat === category);
      return {
        cat: category,
        n: sum(items, 'n'),
        eligible: sum(items, 'eligible')
      };
    })
    .sort((left, right) => right.n - left.n);

  $('composition').innerHTML = all
    .map(item => bar(cats[item.cat], item.n, totalRecords, `${fmt(item.n)} records`, item.cat === 'spam'))
    .join('');
  $('eligibility').innerHTML = all
    .map(item => bar(cats[item.cat], item.eligible, item.n, `${fmt(item.eligible)} / ${fmt(item.n)} eligible`))
    .join('');

  const groups = ['spam', 'ads'].map(category => data.filter(item => item.cat === category));
  $('indicators').innerHTML = LABELS.map((label, index) =>
    `<h4>${label}</h4>` + groups.map((items, groupIndex) => {
      const count = items.reduce((total, item) => total + item.hits[index], 0);
      const eligible = sum(items, 'eligible');
      return bar(groupIndex ? 'Advertisements' : 'Spam', count, eligible, `${count} / ${eligible}`, !groupIndex);
    }).join('')
  ).join('');

  const criteria = [
    'Application relevance',
    'Philippine context',
    'Temporal coverage',
    'Feature suitability',
    'Data quality',
    'Reproducibility'
  ];
  let weights = [25, 25, 20, 15, 10, 5];
  $('weights').innerHTML = criteria.map((criterion, index) =>
    `<label>${criterion} <output id="w${index}"></output><input type="range" min="0" max="50" step="1" value="${weights[index]}" data-i="${index}" aria-label="${criterion}"></label>`
  ).join('');

  function rank() {
    const total = weights.reduce((sumWeights, weight) => sumWeights + weight, 0);
    weights.forEach((weight, index) => {
      $(`w${index}`).textContent = total ? `${(100 * weight / total).toFixed(1)}%` : '0%';
    });
    if (!total) {
      $('rank').textContent = 'Assign at least one positive weight.';
      return;
    }

    const ranked = NAMES.map((name, index) => ({
      name,
      score: RATINGS[index].reduce((score, rating, ratingIndex) =>
        score + rating * weights[ratingIndex] / 5, 0) * 100 / total
    })).sort((left, right) => right.score - left.score);
    $('rank').innerHTML =
      `<p><strong>Highest score: ${ranked[0].name} · ${ranked[0].score.toFixed(1)}/100</strong></p>` +
      ranked.map(item => bar(item.name, item.score, 100, `${item.score.toFixed(1)} / 100`)).join('');
  }

  const weightInputs = [...$('weights').querySelectorAll('input')];
  weightInputs.forEach(input => input.addEventListener('input', () => {
    weights[Number(input.dataset.i)] = Number(input.value);
    rank();
  }));
  function preset(values) {
    weights = values;
    weightInputs.forEach((input, index) => {
      input.value = values[index];
    });
    rank();
  }
  $('reset').onclick = () => preset([25, 25, 20, 15, 10, 5]);
  $('equal').onclick = () => preset([1, 1, 1, 1, 1, 1]);
  $('quality-first').onclick = () => preset([15, 15, 10, 10, 45, 5]);
  $('time-first').onclick = () => preset([20, 20, 40, 10, 5, 5]);
  rank();

  const months = [...new Set(data.map(item => item.month))].sort();
  function trend(mode) {
    const points = months.map(month => {
      const items = data.filter(item => item.month === month);
      const records = sum(items, 'n');
      const spam = sum(items.filter(item => item.cat === 'spam'), 'n');
      return { month, records, spam, value: mode === 'share' ? 100 * spam / records : spam };
    });
    const max = mode === 'share' ? 50 : 80;
    const x = index => 46 + index * 850 / (points.length - 1);
    const y = value => 260 - value / max * 220;
    let svg = `<svg viewBox="0 0 920 310" role="img" aria-label="Monthly ${mode === 'share' ? 'spam share' : 'spam count'}"><title>Monthly recorded spam</title>`;
    for (let index = 0; index <= 4; index += 1) {
      const value = max * index / 4;
      svg += `<line x1="46" x2="900" y1="${y(value)}" y2="${y(value)}" stroke="#dce3db"/><text x="38" y="${y(value) + 4}" text-anchor="end" font-size="12" fill="#52685e">${value}${mode === 'share' ? '%' : ''}</text>`;
    }
    svg += `<polyline points="${points.map((point, index) => `${x(index)},${y(point.value)}`).join(' ')}" fill="none" stroke="#237c68" stroke-width="3"/>`;
    points.forEach((point, index) => {
      svg += `<circle cx="${x(index)}" cy="${y(point.value)}" r="4" fill="#237c68"><title>${point.month}: ${point.spam}/${point.records} (${pct(point.spam, point.records)})</title></circle>`;
      if (index % 6 === 0 || index === points.length - 1) {
        svg += `<text x="${x(index)}" y="282" text-anchor="middle" font-size="11" fill="#52685e">${point.month}</text>`;
      }
    });
    $('trend').innerHTML = `${svg}</svg><p class="legend">Hover over a point to inspect its month, count and denominator. Partial months included.</p>`;
    $('counts').setAttribute('aria-pressed', String(mode === 'count'));
    $('shares').setAttribute('aria-pressed', String(mode === 'share'));
  }
  $('counts').onclick = () => trend('count');
  $('shares').onclick = () => trend('share');
  trend('count');

  function renderExplorer() {
    const year = $('filter-year').value;
    const category = $('filter-cat').value;
    const items = data.filter(item =>
      (year === 'all' || item.month.startsWith(year)) &&
      (category === 'all' || item.cat === category)
    );
    const records = sum(items, 'n');
    const spam = sum(items.filter(item => item.cat === 'spam'), 'n');
    const eligible = sum(items, 'eligible');
    $('demo-stats').innerHTML = [
      ['Recorded SMS', fmt(records)],
      ['Labeled spam', pct(spam, records)],
      ['Text-eligible', fmt(eligible)]
    ].map(([label, value]) => `<div><small>${label}</small><b>${value}</b></div>`).join('');
    $('demo-bars').innerHTML = eligible
      ? LABELS.map((label, index) => {
        const count = items.reduce((total, item) => total + item.hits[index], 0);
        return bar(label, count, eligible, `${count} / ${eligible} eligible`);
      }).join('')
      : '<p>No text-eligible records in this selection. Indicator rates are unavailable.</p>';
  }
  $('filter-year').onchange = renderExplorer;
  $('filter-cat').onchange = renderExplorer;
  renderExplorer();
}

async function loadReportData() {
  const status = document.createElement('p');
  status.className = 'note';
  status.id = 'api-status';
  status.setAttribute('role', 'status');
  status.setAttribute('aria-live', 'polite');
  $('explorer').querySelector('.demo').prepend(status);
  status.textContent = 'Loading historical aggregates from the local API…';

  try {
    const response = await fetch('/api/v1/aggregates');
    if (!response.ok) {
      throw new Error(`API request failed with HTTP ${response.status}`);
    }
    const payload = await response.json();
    if (!Array.isArray(payload.items) || payload.items.length === 0) {
      throw new Error('The API returned no aggregate records');
    }
    renderReport(payload.items);
    status.textContent = `Connected to the research API · ${payload.items.length} monthly/category aggregates`;
  } catch (error) {
    status.textContent = `Could not load report data from the API. Start the project with “uvicorn api:app --reload” and open http://127.0.0.1:8000. Details: ${error.message}`;
    status.setAttribute('role', 'alert');
  }
}

loadReportData();
