(() => {
  const gate = document.getElementById("auth-gate");
  const form = document.getElementById("auth-form");
  const input = document.getElementById("auth-token");
  const error = document.getElementById("auth-error");
  const logout = document.getElementById("panel-logout-btn");
  const main = document.querySelector("main");

  function showGate() {
    gate.hidden = false;
    main.inert = true;
    input.focus();
  }

  function hideGate() {
    gate.hidden = true;
    main.inert = false;
    error.textContent = "";
  }

  async function request(url, options = {}) {
    const response = await fetch(url, {
      ...options,
      cache: "no-store",
      credentials: "same-origin",
      headers: { "Content-Type": "application/json", ...options.headers },
    });
    if (response.status === 401) showGate();
    return response;
  }

  form.addEventListener("submit", async (event) => {
    event.preventDefault();
    const submit = form.querySelector("button[type=submit]");
    submit.disabled = true;
    error.textContent = "正在验证...";
    try {
      const response = await fetch("/api/auth/login", {
        method: "POST",
        credentials: "same-origin",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ token: input.value.trim() }),
      });
      if (!response.ok) throw new Error(response.status === 401 ? "访问 Token 不正确" : "登录失败，请稍后重试");
      input.value = "";
      hideGate();
      logout.hidden = false;
      window.dispatchEvent(new Event("panel:authenticated"));
    } catch (err) {
      error.textContent = err.message;
      input.focus();
    } finally {
      submit.disabled = false;
    }
  });

  logout.addEventListener("click", async () => {
    try {
      const response = await request("/api/auth/logout", { method: "POST", body: "{}" });
      if (!response.ok && response.status !== 401) throw new Error("退出失败，请重试");
      window.location.reload();
    } catch (err) {
      logout.title = err.message;
    }
  });

  window.PanelAccess = { request };
  fetch("/api/auth/state", { cache: "no-store", credentials: "same-origin" })
    .then((response) => response.json())
    .then((state) => {
      logout.hidden = !state.protected || !state.authorized;
      if (state.protected && !state.authorized) showGate();
    })
    .catch(() => {});
})();
