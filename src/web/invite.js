(() => {
  const status = document.getElementById("status");
  const opening = status.textContent;
  const retry = document.getElementById("retry");
  const manual = document.getElementById("manual");
  const address = document.getElementById("address");
  const offline =
    "Chưa kết nối được với Nhà Mình. Kiểm tra mạng rồi thử lại liên kết này.";
  let lastKey = "";
  let attempt = 0;

  function explain(message, again = false) {
    status.classList.remove("loading");
    status.textContent = message;
    if (!again) lastKey = "";
    if (retry) retry.hidden = !again;
    if (manual) manual.hidden = again;
  }

  async function join(key) {
    const current = ++attempt;
    if (retry) retry.hidden = true;
    if (manual) manual.hidden = true;
    if (!/^[A-Za-z0-9_-]{32}$/.test(key)) {
      explain(
        "Quét lại mã QR hoặc dán link đầy đủ từ nút “Sao chép link” trên máy chủ. Nếu vẫn gặp trang này, hãy mở bằng Safari hoặc Chrome và cho phép cookie.",
      );
      return;
    }

    lastKey = key;
    status.classList.add("loading");
    status.textContent = opening;
    try {
      const response = await fetch("/join", {
        method: "POST",
        mode: "same-origin",
        credentials: "same-origin",
        referrerPolicy: "same-origin",
        redirect: "error",
        cache: "no-store",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ key }),
      });
      const success = response.ok && (await response.json()).ok === true;
      if (attempt !== current) return;
      if (success) {
        lastKey = "";
        location.replace("/");
      } else if (response.status === 429) {
        explain(
          "Có nhiều người đang mở liên kết. Hãy đợi một lát rồi thử lại.",
          true,
        );
      } else if (response.status >= 500) {
        explain(offline, true);
      } else {
        explain("Mã mời không còn hiệu lực. Hãy xin mã QR hoặc liên kết mới.");
      }
    } catch {
      if (current === attempt) explain(offline, true);
    }
  }

  function openLink() {
    const key = location.hash.slice(1);
    if (location.hash || location.search) {
      try {
        history.replaceState(null, "", "/");
      } catch {
        // Một số trình duyệt nhúng chặn History API. Sau khi vào vẫn chuyển về /.
      }
    }
    return join(key);
  }

  if (retry) retry.addEventListener("click", () => join(lastKey));
  if (manual)
    manual.addEventListener("submit", (e) => {
      e.preventDefault();
      const raw = address.value.trim();
      address.value = "";
      try {
        const link = new URL(raw);
        if (
          link.origin === location.origin &&
          link.pathname === "/" &&
          !link.username &&
          !link.password
        ) {
          return join(link.hash.slice(1));
        }
      } catch {}
      explain("Link chưa đúng. Hãy mở nguyên liên kết mới nhất từ máy chủ.");
    });
  window.addEventListener("hashchange", openLink);
  return openLink();
})();
