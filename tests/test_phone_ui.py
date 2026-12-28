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
