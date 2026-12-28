// Khách đã có cookie vẫn có thể mở lại liên kết chứa mã mời.
(() => {
  function hideKey() {
    if (!location.hash && !location.search) return;
    try {
      history.replaceState(null, "", "/");
    } catch {
      // Không chặn giao diện khi trình duyệt nhúng hạn chế việc đổi địa chỉ.
    }
  }
  hideKey();
  window.addEventListener("hashchange", hideKey);

  const reconnect =
    "Phiên chia sẻ đã hết hạn. Hãy quét mã QR hoặc mở lại liên kết từ người chia sẻ.";
  const offline =
    "Chưa thể kết nối. Hãy kiểm tra mạng và hỏi người chia sẻ xem máy còn đang bật không.";
  const errors = {
    401: reconnect,
    403: reconnect,
    413: "Nội dung quá lớn. Hãy rút ngắn tin nhắn hoặc gửi ảnh nhỏ hơn.",
    429: "Có nhiều yêu cầu cùng lúc. Hãy đợi một lát rồi thử lại.",
    502: offline,
    503: "Chia sẻ đang tạm ngừng. Hãy đợi một lát hoặc xin liên kết mới.",
  };

  async function post(path, data) {
    const response = await fetch(path, {
      method: "POST",
      mode: "same-origin",
      credentials: "same-origin",
      referrerPolicy: "same-origin",
      redirect: "error",
      cache: "no-store",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(data),
    });
    if (!response.ok) {
      return {
        error:
          errors[response.status] || "Chưa xử lý được yêu cầu. Hãy thử lại.",
      };
    }
    return response.json();
  }

  // Cung cấp cho chat.js cùng hai đối tượng như khi chạy trong Gradio.
  window.element = document.getElementById("chat-host");
  window.server = {
    guestRelay: location.hostname?.endsWith(".devtunnels.ms")
      ? "Microsoft"
      : "Cloudflare",
    async send_turn(packet) {
      try {
        return await post("/chat", packet);
      } catch {
        return { error: offline };
      }
    },
    async forget_turns(keys) {
      const result = await post("/forget", keys);
      if (result?.ok !== true) throw new Error("Chưa xóa được dữ liệu tạm.");
      return result;
    },
  };
})();
