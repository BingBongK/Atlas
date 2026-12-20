// Atlas cloud step 1. Run previewAtlas in the Apps Script editor.
function previewAtlas() {
  const feeds = [
    ['BBC', 'https://feeds.bbci.co.uk/news/world/rss.xml'],
    ['Al Jazeera', 'https://www.aljazeera.com/xml/rss/all.xml'],
    ['The Hindu', 'https://www.thehindu.com/news/international/feeder/default.rss'],
    ['Africanews', 'https://www.africanews.com/feed/rss'],
    ['ABC Australia', 'https://www.abc.net.au/news/feed/51120/rss.xml'],
    ['NPR', 'https://feeds.npr.org/1004/rss.xml']
  ];
  const started = Date.now();
  const reports = [];
  let available = 0;
  feeds.forEach(([name, url]) => {
    try {
      const response = UrlFetchApp.fetch(url, {muteHttpExceptions:true});
      if (response.getResponseCode() !== 200) throw Error('HTTP ' + response.getResponseCode());
      const root = XmlService.parse(response.getContentText()).getRootElement();
      const items = root.getChild('channel').getChildren('item');
      const rows = items.map(item => ({
        name, title:item.getChildText('title'), url:item.getChildText('link'),
        time:Date.parse(item.getChildText('pubDate'))
      })).filter(r => r.title && /^https?:\/\//i.test(r.url) &&
        r.time <= started && started - r.time <= 86400000);
      reports.push(...rows);
      if (rows.length) available++;
      console.log(name + ': ' + rows.length + ' recent reports');
    } catch (err) {
      console.warn(name + ': ' + err.message);
    }
  });
  if (!reports.length) throw Error('No recent reports. Check feed messages above.');
  const groups = groupAtlas_(reports);
  console.log('Atlas | ' + available + '/' + feeds.length + ' feeds | ' +
    reports.length + ' reports | ' + groups.length + ' groups | ' +
    ((Date.now()-started)/1000).toFixed(1) + ' seconds');
  groups.slice(0,10).forEach((g,i) => console.log((i+1) + '. ' +
    g.rows[0].title + ' — ' + [...g.names].join(', ') + ' | ' + g.rows[0].url));
}

function groupAtlas_(reports) {
  const groups = [], seen = new Set();
  for (const r of reports.slice().sort((a,b) => b.time-a.time)) {
    if (seen.has(r.url)) continue;
    seen.add(r.url);
    const words = new Set((r.title.toLowerCase().match(/[a-z0-9]{4,}/g)||[])
      .filter(w => !/^(says|after|from|with|over|into|this|that|amid|will|news|more|have|than|live)$/.test(w)));
    let match, best = 0;
    for (const g of groups) {
      const n = [...words].filter(w => g.words.has(w)).length;
      const score = 2*n/(words.size+g.words.size);
      if (g.rows[0].title === r.title) { match = g; break; }
      if (n >= 2 && score >= 0.5 && score > best) { match = g; best = score; }
    }
    if (!match) {
      match = {words, rows:[], names:new Set()};
      groups.push(match);
    }
    match.rows.push(r);
    match.names.add(r.name);
  }
  return groups.sort((a,b) => b.names.size-a.names.size || b.rows[0].time-a.rows[0].time);
}
