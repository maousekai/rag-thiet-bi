"""Kiểm tra liên kết khách và giao tiếp với trang chat, không cần mở cổng mạng."""

import shutil
import subprocess

import pytest

from src.base import ROOT

pytestmark = pytest.mark.skipif(not shutil.which("node"), reason="Cần Node.js")


def run_js(code):
    subprocess.run(
        ["node", "-"],
        input="""
const assert = require("node:assert/strict");
const vm = require("node:vm");
const fs = require("node:fs");
const load = name => vm.runInThisContext(fs.readFileSync("src/web/" + name, "utf8"));
const host = {}, label = {textContent: "", classList: {remove() {}, add() {}}};
const key = "Ab-_".repeat(8);
const requests = [], redirects = [], events = {};
global.window = global;
global.document = {getElementById: id => ({"chat-host": host, status: label})[id]};
global.addEventListener = (name, handler) => events[name] = handler;
global.location = {hash: "#" + key, replace(path) {redirects.push(path)}};
global.history = {replaceState(state, title, path) {
  assert.equal(state, null);
  assert.equal(path, "/");
  location.hash = "";
}};
let response = {ok: true, json: async () => ({ok: true})};
global.fetch = async (path, options) => {
  requests.push({hash: location.hash, path, ...options});
  if (!response) throw new Error("offline");
  return response;
};
function checkPost(index, path, body) {
  const req = requests[index];
  assert.equal(req.hash, "");
  assert.equal(req.path, path);
  assert.equal(req.method, "POST");
  assert.equal(req.mode, "same-origin");
  assert.equal(req.credentials, "same-origin");
  assert.equal(req.referrerPolicy, "same-origin");
  assert.equal(req.redirect, "error");
  assert.equal(req.cache, "no-store");
  assert.equal(req.headers["Content-Type"], "application/json");
  assert.deepEqual(JSON.parse(req.body), body);
}
(async () => {
"""
        + code
        + """
})().catch(error => {console.error(error); process.exitCode = 1;});
""",
        cwd=ROOT,
        check=True,
        encoding="utf8",
    )


def test_quet_ma_xoa_khoa_va_khong_lap_khi_trinh_duyet_chan_cookie():
    run_js("""
await load("invite.js");
checkPost(0, "/join", {key});
assert.deepEqual(redirects, ["/"]);
await load("invite.js");
assert.equal(requests.length, 1);
assert.equal(redirects.length, 1);
assert.match(label.textContent, /cookie/);
""")


def test_thieu_ma_hoac_sai_dinh_dang_thi_khong_gui():
    run_js("""
for (const fragment of ["", "#" + key.slice(1), "#" + key + "A", "#!" + key.slice(1)]) {
  location.hash = fragment;
  await load("invite.js");
  assert.equal(location.hash, "");
  assert.match(label.textContent, /QR/);
}
assert.equal(requests.length, 0);
assert.equal(redirects.length, 0);
""")


def test_mo_lai_lien_ket_trong_cung_mot_the():
    run_js("""
location.hash = "";
await load("invite.js");
location.hash = "#" + key;
await events.hashchange();
checkPost(0, "/join", {key});
assert.deepEqual(redirects, ["/"]);
""")


def test_loi_khi_tham_gia_khong_chuyen_trang_hoac_lo_ma():
    run_js("""
for (response of [null, {status: 403}, {status: 429}, {status: 502},
                  {ok: true, json: async () => ({ok: false})}]) {
  location.hash = "#" + key;
  label.textContent = "";
  await load("invite.js");
  assert.equal(location.hash, "");
  assert.match(label.textContent, /liên kết/);
  assert.ok(!label.textContent.includes(key));
}
assert.equal(redirects.length, 0);
""")


def test_gui_thang_luot_chat_va_danh_sach_can_xoa():
    run_js("""
const packet = {action: "lookup", text: "Máy giặt Samsung báo 4C"};
const answer = {status: "answer", text: "Kiểm tra nguồn nước."};
load("guest.js");
assert.equal(element, host);
assert.equal(location.hash, "");
response.json = async () => answer;
assert.deepEqual(await server.send_turn(packet), answer);
response.json = async () => ({ok: true});
await server.forget_turns(["a", "b"]);
checkPost(0, "/chat", packet);
checkPost(1, "/forget", ["a", "b"]);
location.hash = "#" + key;
await events.hashchange();
assert.equal(location.hash, "");
""")


def test_mat_ket_noi_va_loi_may_chu_hien_thong_bao_khi_chat_bao_loi_khi_xoa():
    run_js("""
load("guest.js");
for (const [status, message] of [[401, /QR/], [403, /QR/], [413, /ảnh/],
    [429, /đợi/], [502, /kết nối/], [503, /đợi/], [0, /mạng/]]) {
  response = status ? {ok: false, status} : null;
  assert.match((await server.send_turn({})).error, message);
  await assert.rejects(server.forget_turns(["a"]));
}
response = {ok: true, json: async () => ({error: "Thiếu thông tin"})};
assert.deepEqual(await server.send_turn({}), {error: "Thiếu thông tin"});
await assert.rejects(server.forget_turns(["a"]));
""")


def test_mo_duoc_ca_khi_thieu_quyen_doi_dia_chi():
    run_js("""
history.replaceState = () => {throw new Error("WebView")};
await load("invite.js");
assert.equal(requests.length, 1);
assert.equal(requests[0].path, "/join");
assert.deepEqual(redirects, ["/"]);
load("guest.js");
assert.equal(element, host);
""")


def test_mat_mang_nhan_thu_lai_ma_khong_can_quet_lai():
    run_js("""
const retry = {hidden:true, addEventListener(name, fn){this.click=fn}};
document.getElementById = id => ({retry, status:label})[id];
response=null;
await load("invite.js");
assert.equal(location.hash, "");
assert.equal(retry.hidden,false);
assert.equal(redirects.length,0);
response={ok:true,json:async()=>({ok:true})};
await retry.click();
checkPost(1, "/join", {key});
assert.deepEqual(redirects, ["/"]);
""")


def test_ung_dung_quet_bo_phan_ma_cho_dan_lai_dung_link_khong_luu():
    run_js("""
const manual = {hidden:true, addEventListener(name, fn){this.submit=fn}};
const address = {value:""};
location.hash="";
location.origin="https://may-chu.example";
document.getElementById=id=>({manual,address,status:label})[id];
await load("invite.js");
assert.equal(manual.hidden,false);
for (const value of ["https://sai.example/#"+key,"https://may-chu.example/chat#"+key, "test"]) {
 address.value=value;
 await manual.submit({preventDefault(){}});
 assert.equal(requests.length,0);
}
address.value=location.origin+"/?utm_source=qr#"+key;
await manual.submit({preventDefault(){}});
assert.equal(address.value,"");
checkPost(0, "/join", {key});
assert.deepEqual(redirects, ["/"]);
""")
