// Only #db58 uses these illustrations. Keep A03 art for logs and other panels.
const pantryArt = { berries: '@BERRIES@', mushrooms: '@MUSHROOMS@' };
function stockRows62(entries) {
  const rows = [];
  for (const text of entries) {
    // db58() appends sources and recipes. Their quantities are not warehouse counts.
    const [title] = text.split(' · ', 1);
    const at = title.lastIndexOf(' ×');
    const count = Number(title.slice(at + 2));
    if (at < 1 || !Number.isFinite(count) || count <= 0) continue;
    const item = title.slice(0,at);
    const row = el('p','','worksStock62');
    if (Object.hasOwn(worksItems62,item)) {
      const key = worksItems62[item][0];
      const icon = worksSvg62(key);
      if (Object.hasOwn(pantryArt,key)) {
        const img = document.createElementNS(icon.namespaceURI,'image');
        img.setAttribute('width','24');
        img.setAttribute('height','24');
        img.setAttribute('href',pantryArt[key]);
        icon.replaceChildren(img);
      }
      row.append(icon);
    }
    const label = el('span',title);
    if (title.length <= 18) label.style.whiteSpace = 'nowrap';
    label.style.color = '#ffdfa1';
    label.style.fontWeight = '600';
    row.append(label,document.createTextNode(text.slice(title.length)));
    rows.push(row);
  }
  return rows.length ? rows : [el('p','Склад пуст','worksStock62')];
}
