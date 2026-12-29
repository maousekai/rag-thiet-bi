"""Chạy toàn bộ giao diện chat với các API điện thoại mô phỏng, không kết nối mạng."""

import shutil
import subprocess

import pytest

from src.base import ROOT

pytestmark = pytest.mark.skipif(not shutil.which("node"), reason="Cần Node.js")


def phone(check):
    script = r"""
const assert = require("node:assert/strict");
const fs = require("node:fs");
const vm = require("node:vm");
const nodes = new Map(), calls = [];
function get(key) {
  if (!nodes.has(key)) nodes.set(key, node());
  return nodes.get(key);
}
function node() {
  const classes = new Set();
  return {
    value: "", dataset: {catalog: '{"models":{},"external":false}'},
    events: {}, addEventListener(name, fn) { this.events[name] = fn; },
    style: {setProperty(key, value) { this[key] = value; }},
    classList: {add: key => classes.add(key), remove: key => classes.delete(key),
      contains: key => classes.has(key),
      toggle: (key, on) => on ? classes.add(key) : classes.delete(key)},
    querySelector: get, querySelectorAll: () => [], cloneNode() { return this; },
    getBoundingClientRect() { return {top: 0}; },
    scrollHeight: 37, setAttribute() {}, removeAttribute() {}, focus() {},
    remove() {}, append() {}, prepend() {}, replaceChildren() {},
  };
}
const viewport = {...node(), scale: 1, height: 700, offsetTop: 0};
const storage = {getItem: () => null, setItem() {}, removeItem() {}};
const media = q => ({matches: q.includes("780"), addEventListener() {}});
const context = {
  ...node(), document: {...node(), createElement: node},
  element: node(), matchMedia: media, visualViewport: viewport,
  localStorage: storage, sessionStorage: storage,
  crypto: require("node:crypto").webcrypto, performance,
  requestAnimationFrame: fn => fn(), setTimeout: fn => fn(), clearTimeout() {},
  server: {async send_turn(data) {
    calls.push(data);
    return {status: "answer", text: "Đã nhận", turn: "luot-1"};
  }},
};
context.window = context;
get("dialog").close = () => {};
vm.createContext(context);
function load() {
  vm.runInContext("(()=>{\n" + fs.readFileSync("src/web/chat.js","utf8") + "\n})();", context);
}
async function submit(text) {
  get("textarea").value = text;
  get("textarea").events.input();
  assert.equal(get(".send").disabled, false);
  get(".composer").events.submit({preventDefault() {}});
  await new Promise(setImmediate);
}
(async () => {
"""
    subprocess.run(
        ["node", "--unhandled-rejections=strict", "-"],
        input=script
        + check
        + "\n})().catch(e => {console.error(e); process.exitCode=1});",
        encoding="utf8",
        check=True,
        cwd=ROOT,
        timeout=10,
    )


def test_gui_va_noi_luot_khi_webview_thieu_array_at():
    phone("""
vm.runInContext("delete Array.prototype.at", context);
load();
await submit("Máy giặt báo 4C");
await submit("Samsung");
assert.equal(calls.length, 2);
assert.equal(calls[0].text, "Máy giặt báo 4C");
assert.equal(calls[1].previous, "luot-1");
""")


def test_mo_dong_cai_dat_va_gui_tren_webview_cu():
    phone("""
context.matchMedia = q => ({matches: media(q).matches, addListener() {}});
const dialog = get("dialog");
delete dialog.close;
for (const selector of [".popup", ".content", ".conversation", ".threads"])
  delete get(selector).replaceChildren;
load();
const root = get("#nha");
function tap(act) {
  root.events.click({target: {closest: () => ({dataset: {act}})}});
}
tap("settings");
assert.equal(dialog.open, true);
tap("close");
assert.equal(dialog.open, false);
await submit("LG CL");
assert.equal(calls[0].text, "LG CL");
""")


def test_ban_phim_chiem_man_hinh_va_day_trang_len():
    phone("""
load();
const page = get("#nha");
viewport.height = 300;
viewport.events.resize();
viewport.offsetTop = 77;
viewport.events.scroll?.();
assert.equal(page.style["--view-top"], "77px");
assert.equal(page.style["--view-height"], "300px");
assert.ok(page.classList.contains("compact"));
assert.ok(page.classList.contains("tight"));
await submit("Samsung 4C");
assert.equal(calls.length, 1);
viewport.height = 700;
viewport.offsetTop = 0;
viewport.events.resize();
assert.equal(page.style["--view-top"], "0px");
assert.ok(!page.classList.contains("compact"));
assert.ok(!page.classList.contains("tight"));
""")


def crop(check):
    phone(
        """
const elements = [];
context.Image = class {
  naturalWidth = 1000; naturalHeight = 500;
  async decode() {}
};
context.URL = {createObjectURL: () => "blob:anh-thu", revokeObjectURL() {}};
context.document.createElement = tag => {
  const n = node();
  elements.push(n);
  if (tag !== "canvas") return n;
  n.clientWidth = 250;
  n.getBoundingClientRect = () => ({left: 10, top: 20, width: 250, height: 125});
  n.getContext = () => ({
    fillRect() {}, strokeRect() {},
    drawImage(image, ...args) { n.pixels = args; }
  });
  n.toDataURL = type => "data:" + type + ";base64," +
    Buffer.from(JSON.stringify(n.pixels)).toString("base64");
  return n;
};
const click = {preventDefault() {}, stopPropagation() {}};
const pick = label => elements.find(n => n.textContent === label).events.click(click);
get("dialog").close = () => { get("dialog").open = false; };
load();
const ui = get("#nha");
ui.events.paste({...click, clipboardData: {files: [{type:"image/jpeg", size: 80000}]}});
await new Promise(setImmediate);
ui.events.click({target: {closest: () => ({dataset: {act: "crop"}})}});
await new Promise(setImmediate);
const area = elements.find(n => n.className === "crop-image");
assert.ok(area);
function point(name, x, y, id = 1) {
  area.events[name]({...click, button:0, pointerId:id, clientX:x, clientY:y});
}
function key(name, shiftKey = false) {
  area.events.keydown({...click, key:name, shiftKey});
}
function sent() {
  assert.equal(calls.length, 1);
  assert.equal(calls[0].action, "photo");
  return JSON.parse(Buffer.from(calls[0].image, "base64").toString("utf8"));
}
"""
        + check
    )


def test_khoanh_ma_tren_dien_thoai_chi_gui_vung_da_chon():
    crop("""
point("pointerdown", 35, 30);
point("pointermove", 135, 80);
point("pointermove", 255, 140, 2);
point("pointerup", 135, 80);
point("pointermove", 255, 140);
pick("Dùng vùng này");
assert.equal(calls.length, 0);
await submit("Đọc mã giúp mình");
assert.deepEqual(sent(), [100, 40, 400, 200, 0, 0, 400, 200]);
""")


def test_khoanh_ma_giu_anh_goc_khi_huy_va_chua_tu_gui():
    crop("""
key("ArrowLeft");
key("ArrowDown", true);
pick("Hủy");
assert.equal(calls.length, 0);
await submit("");
assert.deepEqual(sent(), [0, 0, 1000, 500]);
""")
