"use strict";
(() => {
  const form = document.querySelector('#filters');
  const cards = [...document.querySelectorAll('.paper-card')];
  const sections = [...document.querySelectorAll('.direction')];
  const search = document.querySelector('#search');
  const direction = document.querySelector('#direction');
  const type = document.querySelector('#type');
  const level = document.querySelector('#level');
  const sort = document.querySelector('#sort');
  const expand = document.querySelector('#expand-all');
  const rank = { '必读': 0, '推荐': 1, '选读': 2 };
  const searchable = new Map(cards.map(card => [card,
    (card.textContent + ' ' + [...card.querySelectorAll('a')].map(a => a.href).join(' ')).normalize('NFKC').toLocaleLowerCase()
  ]));
  form.hidden = false;
  form.addEventListener('submit', event => event.preventDefault());

  function updateExpand() {
    const visible = cards.filter(card => !card.hidden);
    const allOpen = visible.length > 0 && visible.every(card => card.querySelector('details').open);
    expand.setAttribute('aria-pressed', String(allOpen));
    expand.textContent = allOpen ? '收起全部详情' : '展开全部详情';
    expand.disabled = visible.length === 0;
  }

  function applyFilters() {
    const words = search.value.trim().normalize('NFKC').toLocaleLowerCase().split(/\s+/).filter(Boolean);
    let count = 0;
    cards.forEach(card => {
      const matchesLevel = level.value === 'all' || (level.value === 'core' ? card.dataset.level !== '选读' : card.dataset.level === level.value);
      const visible = (direction.value === 'all' || card.closest('.direction').dataset.direction === direction.value)
        && (type.value === 'all' || card.dataset.type === type.value)
        && matchesLevel && words.every(word => searchable.get(card).includes(word));
      card.hidden = !visible;
      if (visible) count++;
    });
    sections.forEach(section => {
      const n = [...section.querySelectorAll('.paper-card')].filter(card => !card.hidden).length;
      section.hidden = n === 0;
      section.querySelector('.direction-count').textContent = n + ' 篇';
    });
    document.querySelector('#result-count').textContent = '显示 ' + count + ' / ' + cards.length + ' 篇';
    document.querySelector('#empty-state').hidden = count !== 0;
    updateExpand();
  }

  function applySort() {
    sections.forEach(section => {
      const list = section.querySelector('.paper-list');
      [...list.children].sort((a, b) => {
        const year = Number(a.dataset.year) - Number(b.dataset.year);
        if (sort.value === 'newest') return -year || a.id.localeCompare(b.id);
        if (sort.value === 'oldest') return year || a.id.localeCompare(b.id);
        return rank[a.dataset.level] - rank[b.dataset.level] || year || a.id.localeCompare(b.id);
      }).forEach(card => list.append(card));
    });
  }

  form.addEventListener('input', () => { applySort(); applyFilters(); });
  form.addEventListener('change', () => { applySort(); applyFilters(); });
  // Set each control explicitly so the visible list resets in the same event.
  form.addEventListener('reset', event => {
    event.preventDefault();
    search.value = ''; direction.value = 'all'; type.value = 'all'; level.value = 'all'; sort.value = 'level';
    applySort(); applyFilters();
  });
  document.querySelectorAll('.reading-sidebar nav a').forEach(link => link.addEventListener('click', () => form.reset()));

  function showHash() {
    let id;
    try { id = decodeURIComponent(location.hash.slice(1)); } catch { return; }
    const target = document.getElementById(id);
    if (target?.classList.contains('paper-card')) {
      form.reset(); target.querySelector('details').open = true; target.scrollIntoView();
    }
  }
  window.addEventListener('hashchange', showHash);
  expand.addEventListener('click', () => {
    const open = expand.getAttribute('aria-pressed') !== 'true';
    cards.filter(card => !card.hidden).forEach(card => { card.querySelector('details').open = open; });
    updateExpand();
  });
  cards.forEach(card => card.querySelector('details').addEventListener('toggle', updateExpand));
  document.querySelector('#print-page').addEventListener('click', () => window.print());
  let beforePrint = [];
  window.addEventListener('beforeprint', () => {
    beforePrint = cards.map(card => card.querySelector('details').open);
    cards.forEach(card => { card.querySelector('details').open = true; });
  });
  window.addEventListener('afterprint', () => {
    cards.forEach((card, i) => { card.querySelector('details').open = beforePrint[i] || false; });
    updateExpand();
  });
  applyFilters(); showHash();
})();
