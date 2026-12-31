// Giao diện Gradio. Chỉ tạo phần tử từ dữ liệu văn bản, không chèn HTML do người dùng cung cấp.
const root = element.querySelector("#nha");
const $ = (selector, host = root) => host.querySelector(selector);
const $$ = (selector, host = root) =>
  Array.from(host.querySelectorAll(selector));
const symbols = {
  panel: '<rect x="3" y="4" width="18" height="16" rx="3"/><path d="M9 4v16"/>',
  edit: '<path d="M12 4H6a3 3 0 0 0-3 3v11a3 3 0 0 0 3 3h11a3 3 0 0 0 3-3v-6M18 3l3 3-10 10-4 1 1-4z"/>',
  search: '<circle cx="10.4" cy="10.4" r="6.9"/><path d="m16 16 5 5"/>',
  box: '<rect x="3" y="3" width="11" height="18" rx="2"/><path d="M4 8h9M7 5.5h1M16 11h4a1 1 0 0 1 1 1v8a1 1 0 0 1-1 1h-4M18.5 18h.1"/><circle cx="8.5" cy="14.5" r="3.2"/>',
  help: '<circle cx="12" cy="12" r="9"/><path d="M9.25 9a2.85 2.85 0 1 1 4.12 2.61c-1.3.67-1.37 1-1.37 2.29M12 17h.01"/>',
  settings:
    '<path d="m9.5 3 .7-1h3.6l.7 2.4 2 .8 2.2-1 2.4 2.7-1.05 2.2.75 1.7 2 .75v2.7l-2.3.8-.9 1.9.92 2.05-2.5 2.2-2.1-1.15-1.85.65-.78 2.1h-3L9.55 20.5l-1.9-.8-2.17 1-2.34-2.6 1.1-2.12-.73-1.83-2.15-.75V10.4l2.2-.85.89-1.87-1-2.15 2.52-2.2L8.04 4.4l1.46-.5Z" transform="translate(1.4 1) scale(.89)"/><circle cx="12" cy="12" r="3.3"/>',
  down: '<path d="m6.5 9.5 5.5 5.4 5.5-5.4"/>',
  moon: '<path d="M20.5 14a8.8 8.8 0 0 1-10.7-11 9.1 9.1 0 1 0 10.7 11Z"/>',
  sun: '<circle cx="12" cy="12" r="4"/><path d="M12 2v2m0 16v2M2 12h2m16 0h2M5 5l1.5 1.5m11 11L19 19M19 5l-1.5 1.5m-11 11L5 19"/>',
  auto: '<rect x="2" y="4" width="20" height="14" rx="2.5"/><path d="M12 18v3m-4 0h8"/>',
  ghost:
    '<path stroke-dasharray="3.15 3.4" d="M12 3a9 9 0 1 1-4.2 17L3 21l1.2-4.6A9 9 0 0 1 12 3z"/><path d="M8 12h8"/>',
  plus: '<path d="M5 12h14M12 5v14"/>',
  crop: '<path d="M6 2v14a2 2 0 0 0 2 2h14M2 6h14a2 2 0 0 1 2 2v14M12 12l9-9"/>',
  image:
    '<rect x="3" y="3" width="18" height="18" rx="3"/><circle cx="8.6" cy="8.6" r="1.8"/><path d="m21 16-5-5-9.5 10"/>',
  sliders:
    '<path d="M3 7h3m5 0h10M3 17h10m5 0h3"/><circle cx="8.5" cy="7" r="2.5"/><circle cx="15.5" cy="17" r="2.5"/>',
  close: '<path d="m6.2 6.2 11.6 11.6M17.8 6.2 6.2 17.8"/>',
  arrow: '<path d="M12 20V4M5 11l7-7 7 7" stroke-width="2.3"/>',
  washer:
    '<rect x="4" y="2" width="16" height="20" rx="2.5"/><path d="M4 7h16M7.4 4.6h.2m3 0h.2"/><circle cx="12" cy="14" r="4.45"/><path d="M8.2 14.5q2-1.4 4 0t4 0"/>',
  wind: '<path d="M3 8h10a2.6 2.6 0 1 0-2.6-2.6M2 12h17a2.6 2.6 0 1 0-2.6-2.6M4.5 16H14a2.6 2.6 0 1 1-2.6 2.6"/>',
  scan: '<path d="M3 9V6a3 3 0 0 1 3-3h3M15 3h3a3 3 0 0 1 3 3v3m0 6v3a3 3 0 0 1-3 3h-3m-6 0H6a3 3 0 0 1-3-3v-3M2 12h20"/>',
  camera:
    '<path d="M5 7h2l2-3h6l2 3h2a2.4 2.4 0 0 1 2.5 2.5v8A2.5 2.5 0 0 1 19 20H5a2.5 2.5 0 0 1-2.5-2.5v-8A2.3 2.3 0 0 1 5 7Z"/><circle cx="12" cy="13" r="4"/>',
  chat: '<path d="M20 15.5a4 4 0 0 1-4 4H9l-5.5 2 1-5A5 5 0 0 1 3 13V8a4 4 0 0 1 4-4h9a4 4 0 0 1 4 4Z"/>',
  dots: '<path d="M5 12h.1M12 12h.1M19 12h.1" stroke-width="3.3"/>',
  trash: '<path d="M3 6h18M6 6l1 15h10l1-15M9 6V3h6v3m-5 4v7m4-7v7"/>',
  copy: '<rect x="8" y="8" width="12" height="13" rx="2"/><path d="M5 16H4a1.5 1.5 0 0 1-1-1.5V5a2 2 0 0 1 2-2h9a2 2 0 0 1 2 2"/>',
  check: '<path d="m4 12 5 5L20 6" stroke-width="2.25"/>',
  external:
    '<path d="M14 4h6v6m0-6L10 14m9-1v5a2 2 0 0 1-2 2H6a2 2 0 0 1-2-2V7a2 2 0 0 1 2-2h5"/>',
  ref: '<path d="M14 3H6a2 2 0 0 0-2 2v14a2 2 0 0 0 2 2h12a2 2 0 0 0 2-2V9Zm0 0v6h6M8 13h8m-8 4h6"/>',
  alert:
    '<path d="M10 4c1-1.7 3-1.7 4 0l8 14c.8 1.5 0 3-2 3H4c-2 0-2.8-1.5-2-3ZM12 9v5m0 3h.01"/>',
  pin: '<path d="m15 3 6 6-3 2-3 3-1 4-8-8 4-1 3-3zM10 14l-7 7"/>',
};
function el(tag, cls = "", txt) {
  const n = document.createElement(tag);
  if (cls) n.className = cls;
  if (txt !== undefined) n.textContent = txt;
  return n;
}
function icon(key) {
  const holder = el("span", "ico");
  holder.setAttribute("aria-hidden", "true");
  holder.innerHTML =
    '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round">' +
    (symbols[key] || "") +
    "</svg>";
  return holder;
}
function paint(node, key) {
  node.querySelector(":scope > .ico")?.remove();
  node.prepend(icon(key));
}
$$("[data-icon]").forEach((n) => paint(n, n.dataset.icon));
function button(text, act, symbol = "", cls = "", label = "") {
  const node = el("button", cls, text);
  node.type = "button";
  node.dataset.act = act;
  if (symbol) paint(node, symbol);
  if (label) {
    node.title = label;
    node.setAttribute("aria-label", label);
  }
  return node;
}
function bind(node, fn) {
  node.removeAttribute("data-act");
  node.addEventListener("click", (e) => {
    e.preventDefault();
    e.stopPropagation();
    fn(e);
  });
  return node;
}
const catalog = JSON.parse(root.dataset.catalog);
const brands = Object.keys(catalog.models);
const applianceNames = catalog.appliances || {};
function deviceTitle(d) {
  return d.name || applianceNames[d.appliance] || d.brand || d.model;
}
function deviceLabel(d) {
  return [applianceNames[d.appliance], d.brand, d.model]
    .filter(Boolean)
    .join(" · ");
}
const box = $("textarea"),
  form = $(".composer"),
  go = $(".send");
const feed = $(".feed"),
  feedBody = $(".conversation"),
  recent = $(".threads");
const popup = $(".popup"),
  dialog = $("dialog"),
  content = $(".content");
const storagePrefix = "nha-minh-v1.";
const darkMedia = matchMedia("(prefers-color-scheme:dark)");
const lowMotion = matchMedia("(prefers-reduced-motion:reduce)");
const phone = matchMedia("(max-width: 780px)");
const defaults = {
  theme: "light",
  effects: !lowMotion.matches,
  pace: true,
  effort: "balanced",
  accent: "violet",
  size: "normal",
  keep: false,
  sidebar: true,
};
const settings = Object.assign({}, defaults, read("settings", false, {}));
const known = read("devices", false, []);
if (read("cleared", true, "") !== read("cleared", false, "")) {
  write("threads", null, true);
  write("selected", null, true);
  write("cleared", read("cleared", false, ""), true);
}
let threads = read("threads", !settings.keep, []);
if (!Array.isArray(threads)) threads = [];
let current = null,
  temporary = false,
  askMode = "lookup",
  device = null,
  attachment = null;
let busy = false,
  toastTimer,
  activePopup = null,
  typing = false;
const photos = new Map();
function read(key, session, fallback) {
  try {
    const value = (session ? sessionStorage : localStorage).getItem(
      storagePrefix + key,
    );
    return value ? JSON.parse(value) : fallback;
  } catch {
    return fallback;
  }
}
function write(key, value, session = false) {
  try {
    const handle = session ? sessionStorage : localStorage;
    if (value === null) handle.removeItem(storagePrefix + key);
    else handle.setItem(storagePrefix + key, JSON.stringify(value));
  } catch {
    message("Trình duyệt không cho lưu dữ liệu. Bạn vẫn có thể chat ở đây.");
  }
}
function message(text) {
  const bar = $(".toast");
  bar.hidden = false;
  bar.textContent = text;
  clearTimeout(toastTimer);
  toastTimer = setTimeout(() => (bar.hidden = true), 3200);
}
function save() {
  write("threads", threads, !settings.keep);
  write("selected", !temporary && current ? current.id : null, true);
}
function appearance(persist = true) {
  const dark =
    settings.theme === "dark" ||
    (settings.theme === "auto" && darkMedia.matches);
  root.dataset.theme = dark ? "dark" : "light";
  root.dataset.accent = settings.accent;
  root.dataset.size = settings.size;
  root.classList.toggle("still", !settings.effects);
  root.classList.toggle("small-side", !settings.sidebar);
  const toggle = $('[data-act="day"]');
  paint(toggle, dark ? "sun" : "moon");
  toggle.title = dark ? "Chế độ sáng" : "Chế độ tối";
  toggle.setAttribute("aria-label", toggle.title);
  if (persist) write("settings", settings);
  screen();
}
function closeSide() {
  root.classList.remove("drawer");
  $(".shade").hidden = true;
  if (phone.matches) $(".sidebar").inert = true;
}
function fit() {
  closeSide();
  $(".sidebar").inert = phone.matches || !settings.sidebar;
  $(".buttons .device span:not(.ico)").textContent = device
    ? deviceTitle(device)
    : "Chọn thiết bị";
}
function toggleSide() {
  if (phone.matches) {
    if (root.classList.contains("drawer")) closeSide();
    else {
      root.classList.add("drawer");
      $(".shade").hidden = false;
      $(".sidebar").inert = false;
      $(".brandbar .square").focus();
    }
  } else {
    settings.sidebar = !settings.sidebar;
    appearance();
    fit();
  }
}
function adjust() {
  box.style.height = "auto";
  box.style.height = Math.min(166, Math.max(37, box.scrollHeight)) + "px";
  go.disabled = busy || !(attachment || box.value.trim());
  $(".pills").classList.toggle("draft", !!(attachment || box.value.trim()));
  go.setAttribute("aria-busy", String(busy));
  $(".buttons [data-act=image]").disabled = busy;
}
function setMode(mode) {
  askMode = mode;
  $(".mode span").textContent =
    mode === "lookup" ? "Trợ lý thiết bị" : "Cách sử dụng";
  $(".greeting h1").textContent =
    mode === "lookup"
      ? "Nhà mình cần hỗ trợ gì?"
      : "Bạn muốn dùng chức năng nào?";
  box.placeholder =
    mode === "lookup"
      ? "Nhập mã lỗi, mô tả hoặc gửi ảnh…"
      : "Ví dụ, vệ sinh lồng giặt Samsung";
  $(".pills").hidden = mode !== "lookup";
  $(".photo-hint").hidden = mode !== "lookup";
}
function selectDevice(value) {
  device = value;
  $(".device").classList.toggle("selected", !!device);
  $(".unpin").hidden = !device;
  $(".device").title = device
    ? deviceLabel(device)
    : "Chọn tên thiết bị hoặc nhận diện từ ảnh";
  fit();
}
function preview(value) {
  attachment = value;
  $(".attachment").hidden = !value;
  const img = $(".attachment img");
  if (value) img.src = value;
  else img.removeAttribute("src");
  adjust();
}
function screen() {
  const empty = !current?.rows?.length;
  root.classList.toggle("start", empty);
  $(".temp-label").hidden = !temporary;
  $('[data-act="temp"]').setAttribute("aria-pressed", String(temporary));
  const info = $(".privacy");
  info.textContent = [
    temporary ? "Cuộc trò chuyện này không lưu vào lịch sử." : "",
    catalog.external && settings.effort !== "quick"
      ? "Nội dung sẽ được gửi đến API do chủ máy cấu hình."
      : "",
  ]
    .filter(Boolean)
    .join(" ");
  info.hidden = !info.textContent;
  adjust();
}
function summary(s) {
  return s.replace(/\s+/g, " ").trim().slice(0, 70);
}
function last(rows) {
  return rows?.[rows.length - 1];
}
function uid() {
  return Array.from(crypto.getRandomValues(new Uint32Array(4)), (n) =>
    n.toString(16),
  ).join("-");
}
function normalize(s) {
  return s
    .toLocaleLowerCase("vi")
    .normalize("NFD")
    .replace(/\p{M}/gu, "")
    .replace(/đ/g, "d");
}
function openThread(thread, temp = false) {
  if (busy) {
    message("Đợi câu trả lời hiện tại hoàn tất.");
    return;
  }
  if (temporary && current !== thread && current) erase(current);
  current = thread;
  temporary = temp;
  closeSide();
  closePopup();
  closeDialog();
  preview(null);
  box.value = "";
  selectDevice(thread?.device || null);
  setMode(thread?.mode || "lookup");
  feedBody.textContent = "";
  screen();
  showRecent();
  (thread?.rows || []).forEach((r, i) =>
    render(r, i === thread.rows.length - 1),
  );
  write("selected", !temporary && current ? current.id : null, true);
  jump(true);
  if (!phone.matches) box.focus({ preventScroll: true });
}
function erase(t) {
  const keys = t.rows.map((r) => r.turn).filter(Boolean);
  for (const r of t.rows) photos.delete(r.id);
  if (keys.length)
    server
      .forget_turns(keys)
      .catch(() =>
        message(
          "Đã xóa trên thiết bị. Dữ liệu tạm trên máy chủ sẽ tự hết hạn.",
        ),
      );
}
function showRecent() {
  recent.textContent = "";
  $(".kicker").hidden = !threads.length;
  for (const t of threads) {
    const row = el("div", "thread" + (t === current ? " active" : ""));
    const select = bind(button(t.title, "", "", "thread-title", t.title), () =>
      openThread(t),
    );
    const more = bind(
      button("", "", "dots", "square", "Tùy chọn cuộc trò chuyện"),
      () => threadMenu(t, more),
    );
    row.append(select, more);
    recent.append(row);
  }
}
function jump(force = false) {
  requestAnimationFrame(() => {
    if (force) feed.scrollTop = feed.scrollHeight;
    $(".to-end").hidden =
      feed.scrollHeight - feed.scrollTop - feed.clientHeight < 105;
  });
}
function toResponse(node) {
  requestAnimationFrame(() => {
    feed.scrollTop = Math.max(
      0,
      feed.scrollTop +
        node.getBoundingClientRect().top -
        feed.getBoundingClientRect().top -
        92,
    );
    jump();
  });
}

function selector(values, label, placeholder, selected = "") {
  const sel = el("select");
  sel.setAttribute("aria-label", label);
  if (placeholder !== null) sel.add(new Option(placeholder, ""));
  for (const id of values) sel.add(new Option(id, id));
  sel.value = selected;
  return sel;
}
function field(label, control) {
  const item = el("label", "field");
  item.append(el("span", "", label), control);
  return item;
}
function input(value, limit, placeholder) {
  const control = el("input");
  control.type = "text";
  control.value = value || "";
  control.maxLength = limit;
  control.autocomplete = "off";
  control.placeholder = placeholder;
  return control;
}
function quick(box, text, fn, ico = "", cls = "chip") {
  const b = bind(button(text, "", ico, cls), fn);
  box.append(b);
  return b;
}

function imageData(canvas) {
  for (const quality of [0.94, 0.88, 0.8, 0.72]) {
    const data = canvas.toDataURL("image/jpeg", quality);
    if (data.length <= 5530000 && data.startsWith("data:image/jpeg;base64,"))
      return data;
  }
  throw new Error("Ảnh sau khi thu nhỏ còn quá lớn.");
}
function useSuggestion(text) {
  if (attachment || box.value.trim()) {
    message(
      "Bạn còn tin nhắn đang soạn. Hãy gửi hoặc xóa trước khi chọn gợi ý.",
    );
    box.focus();
    return;
  }
  send("lookup", text);
}
function cropAgain(bar, scan) {
  const previous = last(
    current?.rows?.filter((r) => r.role === "user" && r.photo),
  );
  const data = photos.get(previous?.id);
  if (!data || previous.sample) return;
  quick(
    bar,
    "Khoanh mã",
    () => {
      if (attachment)
        return message("Hãy gửi hoặc gỡ ảnh đang soạn trước nhé.");
      cropImage(data, scan);
    },
    "crop",
  );
}
async function cropImage(data, scan = {}) {
  if (!data || busy) return;
  const img = new Image();
  img.src = data;
  try {
    await img.decode();
  } catch {
    message("Không mở được ảnh này. Hãy chọn lại ảnh.");
    return;
  }
  if (busy) return;
  modal("Khoanh vùng hiển thị");
  tip(
    "Kéo một khung quanh phần đang sáng. Bạn có thể kéo lại để thay đổi vùng chọn.",
  );
  const holder = el("div", "crop-view");
  const canvas = el("canvas", "crop-image");
  canvas.width = img.naturalWidth;
  canvas.height = img.naturalHeight;
  canvas.tabIndex = 0;
  canvas.setAttribute("role", "group");
  canvas.setAttribute(
    "aria-label",
    "Chọn vùng mã. Dùng phím mũi tên để di chuyển, giữ Shift để đổi kích thước.",
  );
  holder.append(canvas);
  const out = el("div", "crop-result");
  const previewCanvas = el("canvas");
  previewCanvas.setAttribute("aria-label", "Xem trước vùng đã chọn");
  const details = el("div", "crop-info");
  const measure = el("small", "muted");
  details.append(el("strong", "", "Ảnh sẽ gửi"), measure);
  out.append(previewCanvas, details);
  content.append(holder, out);
  const ctx = canvas.getContext("2d");
  const clamp = (v, a, b) => Math.max(a, Math.min(b, v));
  function bounds(x, y, w, h) {
    w = clamp(w, 0.03, 1);
    h = clamp(h, 0.03, 1);
    return [clamp(x, 0, 1 - w), clamp(y, 0, 1 - h), w, h];
  }
  function defaults() {
    if (scan.region?.length === 4) {
      const [x, y, right, bottom] = scan.region.map((n) => n / 1000);
      return bounds(x, y, right - x, bottom - y);
    }
    if (scan.scene === "washer_front") return [0.12, 0.055, 0.76, 0.22];
    if (scan.scene === "remote") return [0.23, 0.1, 0.54, 0.37];
    return [0.18, 0.29, 0.64, 0.42];
  }
  let rect = defaults(),
    drag = null;
  function pixels() {
    const [x, y, w, h] = rect;
    const W = canvas.width,
      H = canvas.height;
    return [
      Math.round(x * W),
      Math.round(y * H),
      Math.max(1, Math.round(w * W)),
      Math.max(1, Math.round(h * H)),
    ];
  }
  function draw() {
    const [x, y, w, h] = pixels();
    const W = canvas.width,
      H = canvas.height;
    const bar = Math.max(1, W / Math.max(50, canvas.clientWidth));
    ctx.drawImage(img, 0, 0);
    ctx.fillStyle = "rgba(8,11,24,.57)";
    ctx.fillRect(0, 0, W, H);
    ctx.drawImage(img, x, y, w, h, x, y, w, h);
    ctx.strokeStyle = "#fff";
    ctx.lineWidth = bar * 1.5;
    ctx.strokeRect(x, y, w, h);
    ctx.fillStyle = "#76f6ce";
    for (const px of [x, x + w])
      for (const py of [y, y + h]) {
        ctx.fillRect(px - 3.5 * bar, py - 3.5 * bar, 7 * bar, 7 * bar);
      }
    const scale = Math.min(1, 340 / w, 160 / h);
    previewCanvas.width = Math.max(1, Math.round(w * scale));
    previewCanvas.height = Math.max(1, Math.round(h * scale));
    previewCanvas
      .getContext("2d")
      .drawImage(
        img,
        x,
        y,
        w,
        h,
        0,
        0,
        previewCanvas.width,
        previewCanvas.height,
      );
    measure.textContent = w + " × " + h + " px";
  }
  function point(e) {
    const r = canvas.getBoundingClientRect();
    return [
      clamp((e.clientX - r.left) / r.width, 0, 1),
      clamp((e.clientY - r.top) / r.height, 0, 1),
    ];
  }
  canvas.addEventListener("pointerdown", (e) => {
    if (drag || e.button !== 0) return;
    e.preventDefault();
    const [x, y] = point(e);
    const [left, top, w, h] = rect;
    const padX = Math.min(0.065, w * 0.25),
      padY = Math.min(0.09, h * 0.25);
    const edgeX = [left, left + w].find((n) => Math.abs(n - x) < padX);
    const edgeY = [top, top + h].find((n) => Math.abs(n - y) < padY);
    const corner = edgeX !== undefined && edgeY !== undefined;
    const move = !corner && x > left && x < left + w && y > top && y < top + h;
    drag = {
      id: e.pointerId,
      rect,
      move,
      x: corner ? (edgeX === left ? left + w : left) : x,
      y: corner ? (edgeY === top ? top + h : top) : y,
    };
    canvas.setPointerCapture?.(e.pointerId);
  });
  canvas.addEventListener("pointermove", (e) => {
    if (!drag || e.pointerId !== drag.id) return;
    const [x, y] = point(e);
    const [left, top, w, h] = drag.rect;
    const dx = x - drag.x,
      dy = y - drag.y;
    rect = drag.move
      ? bounds(left + dx, top + dy, w, h)
      : bounds(
          Math.min(x, drag.x),
          Math.min(y, drag.y),
          Math.abs(dx),
          Math.abs(dy),
        );
    draw();
  });
  for (const event of ["pointerup", "pointercancel", "lostpointercapture"])
    canvas.addEventListener(event, (e) => {
      if (drag && e.pointerId === drag.id) drag = null;
    });
  canvas.addEventListener("keydown", (e) => {
    if (!["ArrowLeft", "ArrowRight", "ArrowUp", "ArrowDown"].includes(e.key))
      return;
    e.preventDefault();
    const dx =
      e.key === "ArrowLeft" ? -0.02 : e.key === "ArrowRight" ? 0.02 : 0;
    const dy = e.key === "ArrowUp" ? -0.02 : e.key === "ArrowDown" ? 0.02 : 0;
    const [x, y, w, h] = rect;
    rect = e.shiftKey
      ? bounds(x, y, w + dx, h + dy)
      : bounds(x + dx, y + dy, w, h);
    draw();
  });
  function size(factor) {
    const [x, y, w, h] = rect;
    rect = bounds(
      x + (w * (1 - factor)) / 2,
      y + (h * (1 - factor)) / 2,
      w * factor,
      h * factor,
    );
    draw();
  }
  const controls = el("div", "rowline crop-controls");
  quick(controls, "Thu hẹp", () => size(0.75));
  quick(controls, "Mở rộng", () => size(1.3));
  quick(controls, "Đặt lại", () => {
    rect = defaults();
    draw();
  });
  content.append(controls);
  actions("Dùng vùng này", () => {
    const [x, y, w, h] = pixels();
    if (w < 20 || h < 16)
      return message(
        "Vùng này quá nhỏ. Hãy mở rộng khung hoặc chọn ảnh gần hơn.",
      );
    const selection = el("canvas");
    selection.width = w;
    selection.height = h;
    selection.getContext("2d").drawImage(img, x, y, w, h, 0, 0, w, h);
    try {
      const result = imageData(selection);
      closeDialog();
      preview(result);
      if (!phone.matches) box.focus();
      message("Đã đính kèm vùng chọn. Bấm gửi khi bạn sẵn sàng.");
    } catch {
      message("Hãy chọn một vùng khác hoặc chụp lại gần hơn.");
    }
  });
  draw();
  canvas.focus({ preventScroll: true });
}

function addReader(host, scan) {
  const panel = el("div", "photo-form");
  const brand = selector(brands, "Hãng trên máy", "Chọn hãng", scan.brand);
  const model = input(scan.model, 60, "Nếu biết");
  const codes = input(scan.codes.join(", "), 100, "Ví dụ, DE");
  codes.autocapitalize = "characters";
  const more = el("details", "wide code-option");
  more.open = !!scan.model;
  more.append(
    el("summary", "", "Mã máy trên tem (nếu biết)"),
    field("Mã máy", model),
  );
  panel.append(field("Hãng", brand), field("Mã hiển thị", codes), more);
  const hints = el("div", "rowline wide");
  for (const opt of scan.options) {
    quick(hints, opt, () => {
      codes.value = scan.alternatives
        ? opt
        : [...new Set([...scan.codes, opt])].join(", ");
      codes.focus();
    });
  }
  if (scan.options.length) panel.append(hints);
  const bar = el("div", "rowline wide");
  quick(
    bar,
    "Xác nhận và tra cứu",
    () => {
      if (!brand.value) {
        brand.focus();
        message("Hãy chọn hãng trên máy.");
        return;
      }
      if (!codes.value.trim()) {
        codes.focus();
        message("Bạn hãy nhập mã đã kiểm tra trên máy.");
        return;
      }
      const data = {
        brand: brand.value,
        model: model.value.trim().toUpperCase(),
        codes: codes.value.trim().toUpperCase(),
      };
      send(
        "confirm",
        "",
        { ...data },
        ["Xác nhận", data.brand, data.model, data.codes]
          .filter(Boolean)
          .join(" · "),
      );
    },
    "check",
    "solid",
  );
  cropAgain(bar, scan);
  quick(bar, "Chọn ảnh khác", () => $(".photo-input").click(), "image");
  panel.append(bar);
  host.append(panel);
}
function addRefs(host, refs) {
  if (!refs?.length) return;
  const source = el("details", "sources");
  const pages = [...new Set(refs.map((r) => r.page))];
  const label = el(
    "summary",
    "",
    pages.length === 1
      ? "Nguồn · trang " + pages[0]
      : "Nguồn tham khảo (" + refs.length + ")",
  );
  label.prepend(icon("ref"));
  label.append(icon("down"));
  source.append(label);
  for (const ref of refs) {
    if (!/^https:\/\/[^/]+\/./i.test(ref.url)) continue;
    const a = el("a", "", ref.title + " · trang " + ref.page);
    a.href = ref.url;
    a.target = "_blank";
    a.rel = "noreferrer noopener";
    a.append(icon("external"));
    source.append(a);
  }
  host.append(source);
}
function copyRow(r, b) {
  if (!navigator.clipboard?.writeText) {
    message("Vui lòng chọn đoạn văn bản cần sao chép.");
    return;
  }
  const refs = (r.refs || [])
    .map((x) => x.title + " · trang " + x.page + "\n" + x.url)
    .join("\n");
  navigator.clipboard
    .writeText([r.text, refs].filter(Boolean).join("\n"))
    .then(() => {
      paint(b, "check");
      message("Đã sao chép câu trả lời");
      setTimeout(() => paint(b, "copy"), 1700);
    })
    .catch(() => message("Vui lòng chọn đoạn văn bản cần sao chép."));
}
function addAnswer(host, r, active) {
  const warn = r.danger;
  const ans = el("div", "answer" + (warn ? " caution" : ""));
  const title = {
    emergency: "Dừng ngay",
    stop: "Nguy cơ mất an toàn",
    handoff: "Thông tin cho kỹ thuật viên",
    pages: "Hướng dẫn liên quan",
    expired: "Cần tra lại",
    blink: "Kiểm tra đèn báo",
    error: "Chưa gửi được",
  };
  if (title[r.status] || warn) {
    const head = el("strong", "alert-title", title[r.status] || "Cần gọi thợ");
    if (warn) head.prepend(icon("alert"));
    ans.append(head);
  }
  let text = r.text || "";
  if (r.reading?.name && !warn && r.reading.status !== "conflict") {
    const card = el("div", "recognized");
    const desc = el("div");
    desc.append(
      el("span", "", "Nhận diện từ ảnh"),
      el("strong", "", r.reading.name),
    );
    card.append(
      icon(r.reading.device === "máy giặt" ? "washer" : "wind"),
      desc,
    );
    ans.append(card);
    const prefix = "Mình thấy " + r.reading.name.toLocaleLowerCase("vi");
    for (const start of [prefix + " trong ảnh.", prefix + "."]) {
      if (text.startsWith(start)) text = text.slice(start.length).trim();
    }
  }
  const lines = text.split("\n");
  let section = true;
  for (let s of lines) {
    if (!s.trim()) {
      section = true;
      continue;
    }
    if (r.status === "handoff" && s.startsWith("Liên hệ bảo hành."))
      s = "Hãy liên hệ trung tâm bảo hành và cung cấp các thông tin sau.";
    if (/^\d+\. /.test(s)) {
      const step = el("div", "step");
      step.append(
        el("b", "", s.split(". ")[0]),
        el("span", "", s.replace(/^\d+\. /, "")),
      );
      ans.append(step);
    } else if (
      section &&
      ["answer", "guide"].includes(r.status) &&
      s.length < 90 &&
      s.includes(" · ")
    ) {
      ans.append(el("h3", "", s));
    } else if (
      [
        "Có thể tự xử lý",
        "Thử một bước rồi gọi nếu chưa hết",
        "Thông báo",
        "Tạm dừng xử lý",
        "Cần gọi thợ",
      ].includes(s)
    ) {
      if (!warn || s !== "Cần gọi thợ") ans.append(el("span", "level", s));
    } else if (s === "Thông tin báo cho kỹ thuật viên") {
      ans.append(el("b", "extra", s));
    } else ans.append(el("p", "", s));
    section = false;
  }
  if (r.method === "offline" || r.method === "ocr_backup")
    ans.append(
      el(
        "small",
        "",
        r.method === "offline"
          ? "AI đang bận. Đã dùng nội dung tra cứu đã kiểm chứng."
          : "AI đang bận. Kết quả đọc bằng OCR, hãy đối chiếu từng ký tự.",
      ),
    );
  if (r.method === "cross_checked" || r.method === "photo_checked")
    ans.append(
      el(
        "small",
        "",
        r.method === "photo_checked"
          ? "Hai lần đọc cho cùng mã. Bạn vẫn cần xác nhận trên máy."
          : "Đã đối chiếu thêm bằng tra cứu từ khóa.",
      ),
    );
  if (r.model && !warn && r.status === "answer")
    ans.append(el("small", "", "Mã máy đã đối chiếu · " + r.model));
  if (
    r.reading &&
    !["confirm", "ask_brand", "uncertain"].includes(r.reading.status)
  ) {
    const found = [r.reading.brand, r.reading.model]
      .filter(Boolean)
      .join(" · ");
    if (found) ans.append(el("small", "", "Nhận diện được " + found));
  }
  host.append(ans);
  addRefs(host, r.refs);
  if (r.product && !warn) {
    const product = catalog.products?.find((p) => p.model === r.product);
    if (product) productCard(host, product);
  }
  if (active) {
    const actions = el("div", "rowline actions");
    if (warn) {
      quick(
        actions,
        "Tra thiết bị khác",
        () => openThread(null, temporary),
        "edit",
      );
    } else if (r.reading?.status === "blink") {
      const brand = selector(
        brands,
        "Xác nhận hãng đèn nháy",
        "Chọn hãng",
        r.reading.brand,
      );
      actions.append(field("Hãng", brand));
      quick(
        actions,
        "Xác nhận đèn nháy",
        () => {
          if (!brand.value) {
            brand.focus();
            message("Hãy chọn hãng trên máy.");
            return;
          }
          send(
            "blink",
            "",
            { brand: brand.value, model: r.reading.model || "" },
            "Xác nhận đèn nháy · " + brand.value,
          );
        },
        "check",
        "solid",
      );
    } else if (r.can_follow) {
      actions.append(el("b", "wide", "Máy hết lỗi chưa?"));
      quick(
        actions,
        "Đã hết lỗi",
        () => send("yes", "", {}, "Đã hết lỗi"),
        "check",
      );
      quick(
        actions,
        "Chưa hết",
        () => send("no", "", {}, "Chưa hết"),
        "",
        "chip primary",
      );
    } else if (r.status === "ask_brand") {
      for (const brand of brands)
        quick(actions, brand, () =>
          send("lookup", brand, { brand, model: "" }),
        );
    } else if (
      r.reading &&
      ["confirm", "ask_brand", "uncertain"].includes(r.reading.status)
    )
      addReader(host, r.reading);
    else if (
      r.reading?.status === "retake" ||
      r.reading?.status === "conflict"
    ) {
      if (
        r.reading.status === "retake" &&
        r.reading.device &&
        !r.reading.unsupported
      ) {
        if (r.reading.brand) {
          const label = [r.reading.brand, r.reading.model]
            .filter(Boolean)
            .join(" ");
          quick(
            actions,
            "Đúng là " + label,
            () => useSuggestion(label),
            "check",
          );
        } else {
          const which =
            r.reading.device === "máy giặt"
              ? ["LG", "Samsung", "Electrolux"]
              : ["Daikin", "Panasonic"];
          for (const label of which)
            quick(actions, label, () => useSuggestion(label));
        }
      }
      if (r.reading.name && catalog.products?.length)
        quick(
          actions,
          "Xem các mẫu máy",
          () => productBrowser(r.reading.scene, r.reading.brand || ""),
          "image",
        );
      if (r.reading.name || r.reading.status === "conflict")
        quick(actions, "Đổi thiết bị", () => devices(), "sliders");
      if (r.reading.status === "retake" && !r.reading.name)
        cropAgain(actions, r.reading);
      quick(actions, "Chọn ảnh khác", () => $(".photo-input").click(), "image");
    } else if (r.status === "expired" || r.status === "error")
      quick(
        actions,
        "Nhập lại câu hỏi",
        () => {
          box.value =
            last(current.rows.filter((it) => it.role === "user"))?.text || "";
          adjust();
          box.focus();
        },
        "edit",
      );
    if (!warn)
      for (const hint of (r.suggestions || []).slice(0, r.can_follow ? 2 : 3)) {
        quick(actions, hint, () => useSuggestion(hint));
      }
    if (actions.childElementCount) host.append(actions);
  }
  const tools = el("div", "tools");
  const copy = bind(
    button("", "", "copy", "square", "Sao chép câu trả lời"),
    () => copyRow(r, copy),
  );
  tools.append(copy);
  host.append(tools);
}
function render(r, active = false) {
  const user = r.role === "user";
  const article = el("article", user ? "user-line" : "assistant-line");
  article.setAttribute("aria-label", user ? "Bạn" : "Nhà Mình");
  if (user) {
    const bubble = el("div", "bubble");
    if (r.photo) {
      if (photos.has(r.id)) {
        const thumb = el("img");
        thumb.src = photos.get(r.id);
        thumb.alt = "Ảnh màn hình thiết bị đã gửi";
        bubble.append(thumb);
      } else {
        const alt = el(
          "span",
          "img-label",
          r.sample ? "Ảnh mẫu LG" : "Ảnh thiết bị",
        );
        alt.prepend(icon("image"));
        bubble.append(alt);
      }
    }
    if (r.text) bubble.append(el("p", "", r.text));
    if (r.device) bubble.append(el("small", "", r.device));
    article.append(bubble);
  } else {
    const mark = $(".wordmark svg").cloneNode(true);
    const body = el("div", "response");
    addAnswer(body, r, active);
    article.append(mark, body);
  }
  feedBody.append(article);
  return article;
}
// Chỉ làm dịu nhịp hiển thị. Không giữ cảnh báo hay thêm thời gian vào lượt chậm.
function thinkingDelay(result, elapsed, enabled) {
  if (
    !enabled ||
    result.danger ||
    ["emergency", "stop", "error", "expired"].includes(result.status)
  )
    return 0;
  return Math.max(0, 2300 - elapsed);
}

function waiting(photo) {
  const item = el("article", "assistant-line waiting"),
    dots = el("span", "dots");
  dots.append(el("i"), el("i"), el("i"));
  const body = el("div", "thinking", photo ? "Đang đọc ảnh" : "Đang suy nghĩ");
  dots.setAttribute("aria-hidden", "true");
  body.append(dots);
  item.append($(".wordmark svg").cloneNode(true), body);
  feedBody.append(item);
  return item;
}
async function send(action = "lookup", text = "", extra = {}, shown = null) {
  if (busy) {
    message("Vui lòng đợi phản hồi hiện tại.");
    return;
  }
  closePopup();
  closeSide();
  const draft = box.value.trim();
  const previous = last(current?.rows);
  if (previous?.danger && !previous.turn) {
    message("Hãy dừng xử lý thiết bị này. Mở trò chuyện mới để tra máy khác.");
    return;
  }
  if (attachment && action !== "photo") {
    message("Hãy gửi ảnh kèm tin nhắn hoặc gỡ ảnh trước khi chọn thao tác.");
    return;
  }
  const isPhoto = action === "photo" || action === "sample";
  const attached = action === "photo" ? attachment : null;
  const sample = action === "sample";
  if (action === "photo" && !attached) {
    message("Hãy chọn ảnh.");
    return;
  }
  const data = {
    action,
    text:
      text && draft && text !== draft ? [text, draft].join(" ") : text || draft,
    effort: settings.effort,
    afterDanger: !!previous?.danger,
    brand: sample ? "" : device?.brand || "",
    model: sample ? "" : device?.model || "",
    appliance: sample ? "" : device?.appliance || "",
    ...extra,
  };
  if (attached) data.image = attached.split(",")[1];
  if (!current) {
    current = {
      id: uid(),
      title:
        summary(data.text || shown || "") ||
        (sample ? "Ảnh mẫu LG" : "Đọc ảnh thiết bị"),
      rows: [],
      device,
      mode: askMode,
    };
  }
  data.previous = previous?.turn || "";
  current.device = device;
  current.mode = askMode;
  if (!temporary) {
    const updated = [current, ...threads.filter((t) => t.id !== current.id)];
    for (const t of updated.slice(30)) erase(t);
    threads = updated.slice(0, 30);
  }
  const saved = {
    id: uid(),
    role: "user",
    text: shown && draft ? [shown, draft].join("\n") : (shown ?? data.text),
    photo: isPhoto,
    sample,
    device:
      device && !sample && action !== "confirm" ? deviceLabel(device) : "",
  };
  if (attached) photos.set(saved.id, attached);
  if (sample && root.dataset.demo) photos.set(saved.id, root.dataset.demo);
  for (const old of $$(".photo-form,.actions", feedBody)) old.remove();
  current.rows.push(saved);
  busy = true;
  box.value = "";
  preview(null);
  render(saved);
  showRecent();
  screen();
  save();
  const started = performance.now();
  const loader = waiting(isPhoto);
  jump(true);
  let reply;
  try {
    const result = await server.send_turn(data);
    if (result?.error) reply = { status: "error", text: result.error };
    else if (result && typeof result.text === "string") reply = result;
    else throw new Error("Dữ liệu trả về không hợp lệ.");
  } catch {
    reply = {
      status: "error",
      text: "Chưa nhận được phản hồi từ máy chủ. Hãy kiểm tra đường truyền hoặc tải lại trang.",
    };
  }
  const spent = performance.now() - started;
  const delay = thinkingDelay(reply, spent, settings.pace);
  if (delay > 0) await new Promise((done) => setTimeout(done, delay));
  loader.remove();
  reply.role = "bot";
  reply.id = uid();
  if (!temporary && !threads.includes(current)) {
    busy = false;
    erase({ rows: [reply] });
    openThread(null);
    message("Lịch sử đã thay đổi ở thẻ khác. Lượt này không được lưu.");
    return;
  }
  current.rows.push(reply);
  if (current.rows.length > 120) {
    for (const item of current.rows.splice(0, 2)) photos.delete(item.id);
    feedBody.firstElementChild?.remove();
    feedBody.firstElementChild?.remove();
  }
  busy = false;
  const node = render(reply, true);
  save();
  adjust();
  toResponse(node);
  if (!phone.matches && !reply.reading && !dialog.open)
    box.focus({ preventScroll: true });
}
async function putImage(file) {
  if (!file || busy) return;
  if (!["image/png", "image/jpeg", "image/webp"].includes(file.type)) {
    message("Dùng ảnh JPEG, PNG hoặc WebP.");
    return;
  }
  if (file.size > 10 * 1024 * 1024) {
    message("Hãy chọn ảnh dưới 10 MB.");
    return;
  }
  const url = URL.createObjectURL(file);
  try {
    const image = new Image();
    image.src = url;
    await image.decode();
    const canvas = el("canvas");
    const scale = Math.min(
      1,
      1920 / Math.max(image.naturalWidth, image.naturalHeight),
    );
    canvas.width = Math.max(1, Math.round(image.naturalWidth * scale));
    canvas.height = Math.max(1, Math.round(image.naturalHeight * scale));
    const ctx = canvas.getContext("2d", { alpha: false });
    ctx.fillStyle = "#fff";
    ctx.fillRect(0, 0, canvas.width, canvas.height);
    ctx.drawImage(image, 0, 0, canvas.width, canvas.height);
    preview(imageData(canvas));
    if (!phone.matches) box.focus();
  } catch {
    message("Không đọc được ảnh. Hãy chọn ảnh khác.");
  } finally {
    URL.revokeObjectURL(url);
  }
}

function closePopup() {
  popup.hidden = true;
  popup.textContent = "";
  if (activePopup) activePopup.setAttribute("aria-expanded", "false");
  activePopup = null;
}
function menu(anchor, items) {
  const same = activePopup === anchor;
  closePopup();
  if (same) return;
  activePopup = anchor;
  anchor.setAttribute("aria-expanded", "true");
  for (const [label, symbol, fn, mark] of items) {
    const b = bind(
      button(label, "", symbol, mark === "danger" ? "red" : ""),
      () => {
        closePopup();
        fn();
      },
    );
    if (mark === true) b.append(icon("check"));
    popup.append(b);
  }
  popup.hidden = false;
  placeMenu();
  popup.firstElementChild?.focus({ preventScroll: true });
}
function placeMenu() {
  if (!activePopup || popup.hidden) return;
  const rect = activePopup.getBoundingClientRect();
  const viewport = window.visualViewport;
  const pad = 10;
  const minTop = (viewport?.offsetTop || 0) + pad;
  const bottom = minTop + (viewport?.height || innerHeight) - 2 * pad;
  const top =
    rect.bottom + 7 + popup.offsetHeight < bottom
      ? rect.bottom + 7
      : rect.top - popup.offsetHeight - 7;
  popup.style.top = Math.max(minTop, top) + "px";
  popup.style.left =
    Math.max(pad, Math.min(innerWidth - popup.offsetWidth - pad, rect.left)) +
    "px";
}
// Một số trình duyệt nhúng nhận thẻ dialog nhưng chưa có showModal và close.
function closeDialog() {
  if (!dialog.open) return;
  if (dialog.close) dialog.close();
  else {
    dialog.open = false;
    dialog.removeAttribute("open");
    root.classList.remove("dialog-open");
  }
}
function modal(title) {
  closePopup();
  $("#nha-modal-title").textContent = title;
  content.textContent = "";
  if (!dialog.open) {
    if (dialog.showModal) dialog.showModal();
    else {
      dialog.open = true;
      dialog.setAttribute("open", "");
      dialog.setAttribute("role", "dialog");
      dialog.setAttribute("aria-modal", "true");
      dialog.classList.add("fallback");
      root.classList.add("dialog-open");
      $('[data-act="close"]', dialog)?.focus();
    }
  }
  content.scrollTop = 0;
}
function tip(text) {
  content.append(el("p", "muted", text));
}
function actions(label, fn, remove = false) {
  const bar = el("div", "footer-actions");
  quick(bar, "Hủy", closeDialog, "", "chip");
  const b = quick(bar, label, fn, "", remove ? "solid danger" : "solid");
  content.append(bar);
  return b;
}
function confirm(title, explain, label, fn) {
  modal(title);
  tip(explain);
  actions(
    label,
    () => {
      closeDialog();
      fn();
    },
    true,
  );
}
function threadMenu(t, anchor) {
  menu(anchor, [
    [
      "Đổi tên",
      "edit",
      () => {
        modal("Đổi tên cuộc trò chuyện");
        const n = input(t.title, 70, "Tên cuộc trò chuyện");
        content.append(field("Tên hiển thị", n));
        const saveName = () => {
          if (!n.value.trim()) {
            n.focus();
            return;
          }
          t.title = summary(n.value);
          closeDialog();
          save();
          showRecent();
        };
        actions("Lưu", saveName);
        n.addEventListener("keydown", (e) => {
          if (e.key === "Enter" && !e.isComposing) saveName();
        });
        n.select();
      },
    ],
    [
      "Xóa cuộc trò chuyện",
      "trash",
      () =>
        confirm(
          "Xóa cuộc trò chuyện?",
          "Tin nhắn của cuộc trò chuyện này sẽ bị xóa khỏi trình duyệt này.",
          "Xóa",
          () => {
            if (busy) {
              message("Hãy đợi nhận phản hồi trước khi xóa.");
              return;
            }
            erase(t);
            threads = threads.filter((x) => x.id !== t.id);
            save();
            if (t.id === current?.id) openThread(null);
            else showRecent();
          },
        ),
      "danger",
    ],
  ]);
}
function findChats() {
  modal("Tìm cuộc trò chuyện");
  const q = input("", 120, "Nhập nội dung, hãng hoặc mã lỗi…");
  q.setAttribute("aria-label", "Tìm trong lịch sử");
  content.append(q);
  const results = el("div", "matches");
  content.append(results);
  function search() {
    results.textContent = "";
    const term = normalize(q.value.trim());
    const hits = threads.filter(
      (t) =>
        normalize(t.title).includes(term) ||
        t.rows.some((r) => normalize(r.text || "").includes(term)),
    );
    if (!hits.length) {
      results.append(
        el(
          "p",
          "muted",
          threads.length
            ? "Chưa tìm thấy kết quả."
            : "Chưa có cuộc trò chuyện trong lịch sử.",
        ),
      );
      return;
    }
    for (const t of hits)
      quick(results, t.title, () => openThread(t), "chat", "result-button");
  }
  q.oninput = search;
  q.focus();
  search();
}
function productCard(host, p, choose = false) {
  const card = el("div", "product-card");
  const title = el("div", "product-title");
  title.append(
    icon(p.scene === "ac" ? "wind" : "washer"),
    el("strong", "", p.brand + " " + p.model),
  );
  if (p.year) title.append(el("span", "model-year", p.year));
  card.append(title, el("div", "product-name", p.title));
  const links = el("div", "rowline product-links");
  function link(url, label, symbol) {
    if (!/^https:\/\/[^/]+\//i.test(url || "")) return;
    const a = el("a", "", label);
    a.href = url;
    a.target = "_blank";
    a.rel = "noreferrer noopener";
    a.prepend(icon(symbol));
    links.append(a);
  }
  link(p.image_url, "Xem ảnh", "image");
  if (p.trouble)
    link(
      p.manual_url + "#page=" + p.trouble,
      "Xử lý sự cố · tr. " + p.trouble,
      "ref",
    );
  link(
    p.manual_url,
    p.pages ? "PDF · " + p.pages + " trang" : "Link hướng dẫn",
    "ref",
  );
  link(p.source_url, "Sản phẩm", "external");
  if (p.store_url && p.store_url !== p.source_url)
    link(
      p.store_url,
      new URL(p.store_url).hostname === "www.dienmayxanh.com"
        ? "Điện Máy Xanh"
        : "Cửa hàng",
      "external",
    );
  if (p.evidence_url && !p.pages)
    link(p.evidence_url, "Trang hỗ trợ", "external");
  card.append(links);
  if (p.series)
    card.append(
      el(
        "small",
        "",
        "Tài liệu chung cho dòng " +
          p.series +
          ". Đối chiếu phiên bản trên tem trước khi dùng.",
      ),
    );
  if (p.manual_url && !p.pages)
    card.append(el("small", "", "Chưa kiểm tra được nội dung tệp hướng dẫn."));
  if (choose && p.lookup)
    quick(
      card,
      "Chọn máy này",
      () => {
        selectDevice({ appliance: p.scene, brand: p.brand, model: p.lookup });
        closeDialog();
        message("Đã chọn " + p.model);
      },
      "check",
    );
  host.append(card);
}
function productBrowser(scene = "", brand = "", query = "") {
  modal("Ảnh và hướng dẫn");
  const tools = el("div", "rowline");
  quick(tools, "Chọn thiết bị", () => devices(), "sliders");
  const q = input(query, 80, "Tên máy, hãng, dung tích hoặc mã trên tem");
  const type = selector([], "Lọc theo thiết bị", "Tất cả thiết bị");
  for (const key of ["washer_front", "washer_top", "ac"])
    type.add(new Option(applianceNames[key], key));
  type.value = scene === "remote" ? "ac" : scene === "washer" ? "" : scene;
  const maker = selector(
    [...new Set(catalog.products.map((p) => p.brand))].sort(),
    "Lọc theo hãng",
    "Tất cả hãng",
    brand,
  );
  const group = el("div", "device-form search-device");
  group.append(type, maker);
  const results = el("div", "product-list");
  const note = el("p", "muted");
  note.setAttribute("aria-live", "polite");
  content.append(tools, field("Tìm thiết bị", q), group, note, results);
  let limit = 8;
  function search() {
    const parts = normalize(q.value).trim().split(/\s+/);
    const filtered = catalog.products.filter((p) => {
      if (
        (type.value && p.scene !== type.value) ||
        (maker.value && p.brand !== maker.value)
      )
        return false;
      const synonyms = {
        ac: "máy lạnh",
        washer_top: "lồng đứng",
        washer_front: "cửa ngang lồng ngang",
      };
      const line = normalize(
        [
          p.model,
          p.brand,
          p.title,
          applianceNames[p.scene],
          synonyms[p.scene],
          p.year,
        ].join(" "),
      );
      return parts.every((part) => line.includes(part));
    });
    note.textContent = filtered.length
      ? filtered.length +
        " mẫu. Chỉ mở trang bên ngoài khi bạn bấm liên kết. Đối chiếu mã trên tem vì nhiều máy có hình giống nhau."
      : "Chưa có mẫu khớp. Thử bỏ bớt từ hoặc đổi bộ lọc.";
    results.textContent = "";
    for (const p of filtered.slice(0, limit)) productCard(results, p, true);
    if (filtered.length > limit)
      quick(
        results,
        "Xem thêm",
        () => {
          limit += 12;
          search();
        },
        "down",
      );
  }
  type.onchange =
    maker.onchange =
    q.oninput =
      () => {
        limit = 8;
        search();
      };
  search();
  if (!phone.matches) q.focus();
}
function devices(manage = false) {
  modal(manage ? "Thiết bị của tôi" : "Chọn thiết bị");
  if (known.length) {
    const saved = el("div", "devices");
    for (const d of known) {
      const row = el("div", "saved-device");
      const select = quick(
        row,
        deviceTitle(d),
        () => {
          selectDevice(d);
          closeDialog();
          message("Đã chọn " + deviceTitle(d));
        },
        "box",
        "result-button",
      );
      if (deviceLabel(d) !== deviceTitle(d))
        select.append(el("small", "", deviceLabel(d)));
      if (manage)
        quick(
          row,
          "",
          () =>
            confirm(
              "Xóa thiết bị?",
              "Thông tin thiết bị lưu trong trình duyệt sẽ bị xóa.",
              "Xóa",
              () => {
                known.splice(known.indexOf(d), 1);
                write("devices", known);
                if (device?.id === d.id) selectDevice(null);
                devices(true);
              },
            ),
          "trash",
          "square",
        ).setAttribute("aria-label", "Xóa thiết bị " + deviceTitle(d));
      saved.append(row);
    }
    content.append(saved);
  }
  tip(
    "Chụp cả mặt trước máy hoặc chọn tên thiết bị bên dưới. Hãy che số sê-ri, mã QR và thông tin riêng trước khi gửi ảnh.",
  );
  const photosBar = el("div", "rowline photo-choices");
  function takePhoto(inputClass) {
    if (busy) return;
    closeDialog();
    selectDevice(null);
    $(inputClass).click();
  }
  quick(photosBar, "Chụp ảnh", () => takePhoto(".camera-input"), "camera");
  quick(photosBar, "Chọn ảnh", () => takePhoto(".photo-input"), "image");
  const row = el("div", "device-form");
  const selected = manage ? null : device;
  const type = selector([], "Tên thiết bị", "Chưa rõ loại máy");
  for (const [id, label] of Object.entries(applianceNames))
    type.add(new Option(label, id));
  type.value = selected?.appliance || "";
  const brand = selector([], "Hãng", "Chưa rõ hãng");
  const model = selector([], "Mã máy", "Chưa rõ mã máy");
  const detail = el("details", "wide code-option");
  detail.open = !!selected?.model;
  const summary = el("summary", "", "Mã máy trên tem (nếu biết)");
  detail.append(summary, field("Mã máy đã có hướng dẫn", model));
  const name = input("", 38, "Ví dụ, máy giặt ban công");
  const saved = el("input");
  saved.type = "checkbox";
  saved.checked = manage;
  const remember = el(
    "label",
    "remember",
    "Ghi nhớ thiết bị trên trình duyệt này",
  );
  remember.prepend(saved);
  const nickname = field("Đặt tên riêng (không bắt buộc)", name);
  nickname.hidden = !saved.checked;
  saved.onchange = () => (nickname.hidden = !saved.checked);
  function options(nextBrand = "", nextModel = "") {
    const family = type.value.startsWith("washer") ? "washer" : "ac";
    const form = type.value.split("_")[1];
    brand.options.length = 1;
    model.options.length = 1;
    for (const b of brands) {
      if (type.value && catalog.kinds[b] !== family) continue;
      const ids = catalog.models[b].filter(
        (id) => !form || catalog.forms[id] === form,
      );
      if (!ids.length) continue;
      brand.add(new Option(b, b));
      if (!nextBrand || nextBrand === b)
        for (const m of ids)
          model.add(new Option(nextBrand ? m : b + " · " + m, m));
    }
    brand.value = nextBrand;
    if (brand.selectedIndex < 0) {
      options();
      return;
    }
    model.value = nextModel;
    if (model.selectedIndex < 0) model.value = "";
  }
  type.onchange = () => options(brand.value, model.value);
  brand.onchange = () => options(brand.value, model.value);
  model.onchange = () => {
    const m = model.value;
    if (!m) return;
    const b = brands.find((item) => catalog.models[item].includes(m));
    if (!type.value || type.value === "washer")
      type.value = catalog.forms[m] ? "washer_" + catalog.forms[m] : "ac";
    options(b, m);
  };
  options(selected?.brand, selected?.model);
  row.append(
    field("Tên thiết bị", type),
    field("Hãng (nếu biết)", brand),
    detail,
  );
  content.append(photosBar, row);
  if (catalog.products?.length)
    quick(
      content,
      "Tìm ảnh và hướng dẫn",
      () => productBrowser(type.value, brand.value, model.value),
      "ref",
      "chip browse-devices",
    );
  content.append(remember, nickname);
  actions(manage ? "Lưu và sử dụng" : "Sử dụng", () => {
    if (!brand.value && !type.value) {
      type.focus();
      type.setCustomValidity(
        "Chọn tên thiết bị hoặc hãng, hoặc gửi ảnh để nhận diện.",
      );
      type.reportValidity();
      type.oninput = brand.oninput = () => type.setCustomValidity("");
      return;
    }
    let d = {
      appliance: type.value,
      brand: brand.value,
      model: model.value,
      name: saved.checked ? name.value.trim() : "",
    };
    if (saved.checked) {
      const existing = known.find(
        (x) =>
          (x.appliance || "") === d.appliance &&
          x.brand === d.brand &&
          x.model === d.model &&
          x.name === d.name,
      );
      if (existing) d = existing;
      else {
        d.id = uid();
        known.push(d);
        write("devices", known);
      }
    }
    selectDevice(d);
    closeDialog();
  });
}
function section(title) {
  content.append(el("h3", "setting-title", title));
}
function toggle(label, description, state, fn) {
  const group = el("label", "setting-row");
  const text = el("div");
  text.append(el("b", "", label), el("small", "", description));
  const check = el("input", "switch");
  check.type = "checkbox";
  check.checked = state;
  check.setAttribute("role", "switch");
  check.setAttribute("aria-label", label);
  check.onchange = () => fn(check.checked);
  group.append(text, check);
  content.append(group);
}
function choices(key, items, cls = "", changed = null) {
  const bar = el("div", "options " + cls);
  for (const [value, label, symbol] of items) {
    const button = quick(
      bar,
      cls ? "" : label,
      () => {
        settings[key] = value;
        appearance();
        changed?.();
        $$("button", bar).forEach((b) =>
          b.setAttribute("aria-pressed", String(b.dataset.value === value)),
        );
      },
      symbol,
      "choice",
    );
    button.dataset.value = value;
    button.title = label;
    button.setAttribute("aria-label", label);
    button.setAttribute("aria-pressed", String(settings[key] === value));
  }
  content.append(bar);
}
function settingsMenu() {
  modal("Cài đặt");
  section("Mức xử lý");
  const summary = el("p", "muted effort-info");
  const describe = () => {
    const withAI = catalog.engine !== "OCR cục bộ";
    summary.textContent = {
      quick: "Tìm bằng từ khóa, đọc ảnh bằng OCR. Bỏ qua mô hình ngôn ngữ.",
      balanced: withAI
        ? "Dùng " + catalog.engine + " để đọc ảnh và chọn nội dung phù hợp."
        : "Tra cứu theo mã và mô tả, đọc ảnh bằng OCR trên máy.",
      careful: withAI
        ? "So thêm kết quả tìm bằng từ khóa. Đọc ảnh bằng cả AI và OCR nên có thể chậm hơn."
        : "So thêm kết quả tìm bằng từ khóa. Cần bật mô hình thị giác để đối chiếu ảnh với OCR.",
    }[settings.effort];
  };
  choices(
    "effort",
    [
      ["quick", "Nhanh"],
      ["balanced", "Cân bằng"],
      ["careful", "Soát kỹ"],
    ],
    "",
    describe,
  );
  describe();
  content.append(summary);
  section("Giao diện");
  choices("theme", [
    ["light", "Sáng", "sun"],
    ["dark", "Tối", "moon"],
    ["auto", "Hệ thống", "auto"],
  ]);
  section("Màu nhấn");
  choices(
    "accent",
    [
      ["violet", "Tím", "check"],
      ["ocean", "Xanh dương", "check"],
      ["jade", "Xanh ngọc", "check"],
      ["rose", "Hồng mận", "check"],
    ],
    "swatches",
  );
  section("Cỡ chữ hội thoại");
  choices("size", [
    ["small", "Nhỏ"],
    ["normal", "Vừa"],
    ["large", "Lớn"],
  ]);
  toggle(
    "Hiệu ứng chuyển động",
    "Hình minh họa và tin nhắn mới.",
    settings.effects,
    (v) => {
      settings.effects = v;
      appearance();
    },
  );
  toggle(
    "Nhịp trả lời tự nhiên",
    "Hiện “Đang suy nghĩ” khoảng 2,3 giây với câu trả lời nhanh. Cảnh báo nguy hiểm luôn hiện ngay.",
    settings.pace,
    (v) => {
      settings.pace = v;
      appearance();
    },
  );
  toggle(
    "Lưu lịch sử trên máy",
    "Khi tắt, lịch sử chỉ còn trong thẻ hiện tại. Ảnh không được ghi vào lịch sử.",
    settings.keep,
    (v) => {
      settings.keep = v;
      appearance();
      save();
      write("threads", null, v);
    },
  );
  const bar = el("div", "bottom-actions");
  quick(
    bar,
    "Xóa lịch sử",
    () =>
      confirm(
        "Xóa tất cả cuộc trò chuyện?",
        "Thao tác này xóa lịch sử của ứng dụng trên trình duyệt này. Các thiết bị đã lưu và tùy chỉnh hiển thị được giữ lại.",
        "Xóa lịch sử",
        () => {
          if (busy) {
            message("Đợi nhận phản hồi rồi thử lại.");
            return;
          }
          for (const t of threads) erase(t);
          threads = [];
          const stamp = uid();
          write("cleared", stamp, false);
          write("cleared", stamp, true);
          write("threads", null, false);
          write("threads", null, true);
          openThread(null);
        },
      ),
    "trash",
    "red",
  );
  quick(bar, "Thông tin ứng dụng", help, "help", "link");
  content.append(bar);
}
function help() {
  modal("Về Nhà Mình");
  tip(
    "Chụp toàn bộ máy giặt, dàn lạnh hoặc điều khiển để xem tên thiết bị. Mã máy trên tem giúp đối chiếu đúng hướng dẫn.",
  );
  for (const [key, label, info] of [
    [
      "edit",
      "Hỏi theo hãng và mã",
      "Ví dụ “Máy giặt Samsung báo 4C”. Bạn có thể chọn tên thiết bị hoặc gõ mã máy trên tem.",
    ],
    [
      "image",
      "Chụp cả máy hoặc khoanh mã",
      "Ảnh toàn máy giúp nhận biết loại thiết bị. Dùng Khoanh mã để chọn màn hình hoặc chụp gần. Che số sê-ri và thông tin cá nhân. Kiểm tra mã trước khi xác nhận.",
    ],
    [
      "ref",
      "Xem hướng dẫn",
      "Hỏi cách sử dụng ngay trong chat. Bạn có thể hỏi tiếp “vì sao?”, “nhắc lại bước trước” hoặc mở Nguồn để xem trang hướng dẫn.",
    ],
    [
      "alert",
      "Khi có nguy hiểm",
      "Tránh xa máy và vùng ướt. Khi có cháy, ra nơi an toàn và gọi 114. Nếu có người bị nạn, gọi 115 tại Việt Nam.",
    ],
  ]) {
    const item = el("div", "how");
    const txt = el("div");
    txt.append(el("b", "", label), el("p", "muted", info));
    item.append(icon(key), txt);
    content.append(item);
  }
  const foot = el("div", "infos");
  foot.append(
    el("b", "", "Cấu hình đang dùng"),
    el("p", "", catalog.engine + " · " + catalog.search),
    el(
      "p",
      "",
      catalog.external
        ? "Câu hỏi và ảnh gửi đến API do chủ máy cấu hình."
        : server.guestRelay
          ? `Bạn đang dùng link khách. Tin nhắn và ảnh đi qua ${server.guestRelay} tới máy đang chia sẻ. Hãy che thông tin cá nhân trước khi gửi.`
          : "Xử lý trên máy chạy ứng dụng. Khi truy cập từ xa, nội dung đi qua kết nối riêng đã chọn.",
    ),
    el(
      "p",
      "",
      "Dữ liệu tra cứu có giới hạn. Hãy đối chiếu với thiết bị thật. Lượt xác nhận và bước tiếp theo có thể hết hạn sau một giờ.",
    ),
  );
  content.append(foot);
}

// Tất cả thao tác với ảnh đều bắt đầu từ người dùng. Không tự gửi sau khi chọn.
root.addEventListener("click", (evt) => {
  const target = evt.target.closest("[data-act]");
  if (!target) {
    closePopup();
    return;
  }
  const act = target.dataset.act;
  if (!["plus", "mode"].includes(act)) closePopup();
  switch (act) {
    case "new":
      openThread(null);
      break;
    case "temp":
      openThread(null, !temporary);
      break;
    case "toggle":
      toggleSide();
      break;
    case "search":
      findChats();
      break;
    case "settings":
      settingsMenu();
      break;
    case "help":
      help();
      break;
    case "close":
      closeDialog();
      break;
    case "choose":
      devices();
      break;
    case "devices":
      devices(true);
      break;
    case "unpin":
      selectDevice(null);
      break;
    case "bottom":
      jump(true);
      break;
    case "mode":
      menu(target, [
        [
          "Trợ lý thiết bị",
          "sliders",
          () => setMode("lookup"),
          askMode === "lookup",
        ],
        [
          "Tìm cách sử dụng",
          "ref",
          () => setMode("pages"),
          askMode === "pages",
        ],
      ]);
      break;
    case "day":
      settings.theme = root.dataset.theme === "dark" ? "light" : "dark";
      appearance();
      break;
    case "plus":
      menu(target, [
        [
          "Tìm ảnh và hướng dẫn",
          "ref",
          () => productBrowser(device?.appliance, device?.brand),
        ],
        ["Tải ảnh lên", "image", () => $(".photo-input").click()],
        ["Chụp ảnh", "camera", () => $(".camera-input").click()],
        ["Thử ảnh mẫu LG", "scan", () => sample()],
        [
          "Máy chỉ nháy đèn",
          "alert",
          () => send("blink", "", {}, "Máy chỉ nháy đèn"),
        ],
      ]);
      break;
    case "identify":
      if (!busy)
        menu(target, [
          ["Chụp cả máy", "camera", () => $(".camera-input").click()],
          ["Chọn ảnh có sẵn", "image", () => $(".photo-input").click()],
          ["Thử ảnh mẫu LG", "scan", () => sample()],
        ]);
      break;
    case "image":
      $(".photo-input").click();
      break;
    case "crop":
      cropImage(attachment);
      break;
    case "remove":
      preview(null);
      break;
    case "sample":
      sample();
      break;
    case "example":
      if (!busy) {
        selectDevice(null);
        send("lookup", target.dataset.msg);
      }
      break;
  }
});
function sample() {
  if (busy) return;
  selectDevice(null);
  setMode("lookup");
  send("sample", "", {}, "Đọc giúp mình mã trên ảnh mẫu");
}
form.addEventListener("submit", (e) => {
  e.preventDefault();
  const text = box.value.trim();
  if (busy || (!text && !attachment)) return;
  send(attachment ? "photo" : askMode, text);
});
box.addEventListener("input", adjust);
box.addEventListener("compositionstart", () => (typing = true));
box.addEventListener("compositionend", () => (typing = false));
box.addEventListener("keydown", (e) => {
  if (
    e.key === "Enter" &&
    !e.shiftKey &&
    !e.isComposing &&
    !typing &&
    !phone.matches
  ) {
    e.preventDefault();
    if (form.requestSubmit) form.requestSubmit();
    else go.click();
  }
});
function keyboard(e) {
  if (dialog.open && !dialog.showModal && e.key === "Escape") {
    closeDialog();
    return;
  }
  if (dialog.open || !root.isConnected) return;
  if ((e.ctrlKey || e.metaKey) && e.key.toLowerCase() === "k") {
    e.preventDefault();
    findChats();
  } else if (e.key === "Escape") {
    if (!popup.hidden) {
      const b = activePopup;
      closePopup();
      b?.focus();
    } else if (root.classList.contains("drawer")) closeSide();
    else if (attachment) preview(null);
  }
}
document.addEventListener("keydown", keyboard);
popup.addEventListener("keydown", (e) => {
  if (!["ArrowDown", "ArrowUp"].includes(e.key)) return;
  const options = $$("button", popup);
  const i = options.indexOf(e.target);
  e.preventDefault();
  options[
    (i + (e.key === "ArrowUp" ? 1 : -1) * -1 + options.length) % options.length
  ]?.focus();
});
dialog.addEventListener("click", (e) => {
  if (e.target !== dialog) return;
  const r = dialog.getBoundingClientRect();
  if (
    e.clientX < r.left ||
    e.clientY < r.top ||
    e.clientX > r.right ||
    e.clientY > r.bottom
  )
    closeDialog();
});
for (const f of [$(".photo-input"), $(".camera-input")]) {
  f.onchange = () => {
    const file = f.files[0];
    f.value = "";
    putImage(file);
  };
}
root.addEventListener("paste", (evt) => {
  if (dialog.open) return;
  const file = evt.clipboardData?.files[0];
  if (file?.type.startsWith("image/")) {
    evt.preventDefault();
    putImage(file);
  }
});
let dragDepth = 0;
const overlay = $(".drop");
root.addEventListener("dragenter", (evt) => {
  if (evt.dataTransfer.types.includes("Files") && !dialog.open) {
    evt.preventDefault();
    dragDepth++;
    overlay.hidden = false;
  }
});
root.addEventListener("dragover", (evt) => {
  if (evt.dataTransfer.types.includes("Files")) evt.preventDefault();
});
root.addEventListener("dragleave", () => {
  dragDepth = Math.max(0, dragDepth - 1);
  if (!dragDepth) overlay.hidden = true;
});
root.addEventListener("drop", (evt) => {
  evt.preventDefault();
  dragDepth = 0;
  overlay.hidden = true;
  if (!dialog.open) putImage(evt.dataTransfer.files[0]);
});
feed.addEventListener("scroll", () => jump());
function watchMedia(query, listener) {
  if (query.addEventListener) query.addEventListener("change", listener);
  else query.addListener?.(listener);
}
watchMedia(darkMedia, () => appearance(false));
watchMedia(phone, fit);
// Bàn phím có thể đẩy trang lên sau sự kiện resize mà không đổi chiều cao CSS.
function positionView() {
  const viewport = window.visualViewport;
  if (viewport && viewport.scale !== 1) return;
  const height = Math.round(viewport?.height || window.innerHeight);
  root.style.setProperty("--view-height", height + "px");
  root.style.setProperty(
    "--view-top",
    Math.round(viewport?.offsetTop || 0) + "px",
  );
  root.classList.toggle("compact", height <= 535);
  root.classList.toggle("tight", height <= 365);
  placeMenu();
}
function resize() {
  positionView();
  adjust();
  jump();
}
window.addEventListener("resize", resize);
window.visualViewport?.addEventListener("resize", resize);
window.visualViewport?.addEventListener("scroll", positionView);
// Khi một thẻ xóa lịch sử, các thẻ cũ không được ghi lại bản đã xóa.
window.addEventListener("storage", (event) => {
  if (!root.isConnected || event.storageArea !== localStorage) return;
  const key = event.key?.slice(storagePrefix.length);
  if (event.key !== null && !event.key.startsWith(storagePrefix)) return;
  if (key === "devices") {
    const updated = read("devices", false, []);
    if (Array.isArray(updated)) known.splice(0, known.length, ...updated);
    if (device?.id && !known.some((d) => d.id === device.id))
      selectDevice(null);
    return;
  }
  const cleared = event.key === null || key === "cleared";
  const oldKeep = settings.keep;
  if (key === "settings" || event.key === null) {
    Object.assign(settings, defaults, read("settings", false, {}));
    appearance(false);
    fit();
    if (dialog.open && $("#nha-modal-title").textContent === "Cài đặt")
      settingsMenu();
  }
  const changed = oldKeep !== settings.keep;
  if (!cleared && !changed && !(settings.keep && key === "threads")) return;
  if (cleared || changed) {
    write("threads", null, true);
    write("selected", null, true);
    write("cleared", read("cleared", false, ""), true);
  }
  const latest = !cleared && settings.keep ? read("threads", false, []) : [];
  threads = Array.isArray(latest) ? latest : [];
  const selected = threads.findIndex((t) => t.id === current?.id);
  const active = selected < 0 ? null : threads[selected];
  if (current && !temporary) {
    if (!active) {
      for (const row of current.rows) photos.delete(row.id);
      if (!busy) openThread(null);
    } else if (busy) {
      current.title = active.title;
      threads[selected] = current;
    } else {
      const changedRows = last(active.rows)?.id !== last(current.rows)?.id;
      current = active;
      if (changedRows) {
        feedBody.textContent = "";
        current.rows.forEach((r, i) =>
          render(r, i === current.rows.length - 1),
        );
        screen();
        jump(true);
      }
    }
  }
  if (dialog.open && $("#nha-modal-title").textContent !== "Cài đặt")
    closeDialog();
  closePopup();
  showRecent();
});
appearance(false);
openThread(threads.find((t) => t.id === read("selected", true, "")) || null);
resize();
