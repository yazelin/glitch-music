// MV（YouTube）用到的純函式：驗 id、組縮圖與嵌入網址。
// tracks.json 的曲目帶 "mv": "<YouTube 影片 id>" 才顯示「看 MV」。

const ID_RE = /^[A-Za-z0-9_-]{11}$/;

export function validMvId(id) {
  return typeof id === 'string' && ID_RE.test(id);
}

export function mvThumbUrl(id) {
  if (!validMvId(id)) return '';
  return `https://i.ytimg.com/vi/${id}/hqdefault.jpg`;
}

// 點了才載入：youtube-nocookie，autoplay 因為是使用者點擊觸發
export function mvEmbedUrl(id) {
  if (!validMvId(id)) return '';
  return `https://www.youtube-nocookie.com/embed/${id}?autoplay=1&rel=0&playsinline=1`;
}

export function mvWatchUrl(id) {
  if (!validMvId(id)) return '';
  return `https://youtu.be/${id}`;
}
