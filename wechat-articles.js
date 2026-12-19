(() => {
  const input = document.querySelector('#wechatSearch');
  const category = document.querySelector('#wechatCategory');
  const year = document.querySelector('#wechatYear');
  const cards = [...document.querySelectorAll('.wechat-article-card')];
  const count = document.querySelector('#wechatResultCount');
  const empty = document.querySelector('#wechatNoResults');
  if (!input || !category || !year) return;
  const params = new URLSearchParams(window.location.search);
  if (params.get('keyword')) input.value = params.get('keyword');
  const render = () => {
    const query = input.value.trim().toLowerCase();
    const selectedCategory = category.value;
    const selectedYear = year.value;
    let visible = 0;
    cards.forEach((card) => {
      const haystack = `${card.dataset.title} ${card.dataset.keywords}`.toLowerCase();
      const match = (!query || haystack.includes(query))
        && (!selectedCategory || card.dataset.category === selectedCategory)
        && (!selectedYear || card.dataset.date.startsWith(selectedYear));
      card.hidden = !match;
      if (match) visible += 1;
    });
    count.textContent = `找到 ${visible} 篇文章`;
    empty.hidden = visible !== 0;
  };
  [input, category, year].forEach((control) => control.addEventListener('input', render));
  render();
})();
