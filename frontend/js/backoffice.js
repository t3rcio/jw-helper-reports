(function () {
  "use strict";

  const MESES = [
    "Janeiro", "Fevereiro", "Março", "Abril", "Maio", "Junho",
    "Julho", "Agosto", "Setembro", "Outubro", "Novembro", "Dezembro"
  ];
  const MODALIDADES = [
    "Publicador",
    "Pioneiro Auxiliar",
    "Pioneiro Regular",
    "Pioneiro Especial",
    "Missionário em Campo"
  ];
  const TOKEN_KEY = "jwhelper_admin_token";

  let currentPage = 1;
  let totalPages = 1;
  let currentAdmin = null;
  let cachedRelatorios = [];

  const loginView = document.getElementById("login-view");
  const dashboardView = document.getElementById("dashboard-view");
  const loginAlert = document.getElementById("login-alert");
  const dashAlert = document.getElementById("dash-alert");
  const loginForm = document.getElementById("login-form");

  const reportMes = document.getElementById("report-mes");
  const reportAno = document.getElementById("report-ano");
  const filterMes = document.getElementById("filter-mes");
  const filterAno = document.getElementById("filter-ano");
  const filterModalidade = document.getElementById("filter-modalidade");
  const filterNome = document.getElementById("filter-nome");

  const editModal = document.getElementById("edit-modal");
  const editMes = document.getElementById("edit-mes");
  const editAno = document.getElementById("edit-ano");
  const editModalidade = document.getElementById("edit-modalidade");

  function getToken() {
    return localStorage.getItem(TOKEN_KEY);
  }

  function setToken(token) {
    if (token) {
      localStorage.setItem(TOKEN_KEY, token);
    } else {
      localStorage.removeItem(TOKEN_KEY);
    }
  }

  function showDashAlert(message, isError = false) {
    dashAlert.textContent = message;
    dashAlert.className = `alert ${isError ? "alert-error" : "alert-success"}`;
    dashAlert.classList.remove("hidden");
    window.scrollTo({ top: 0, behavior: "smooth" });
  }

  async function apiFetch(url, options = {}) {
    const token = getToken();
    const headers = new Headers(options.headers || {});
    if (token) {
      headers.set("Authorization", `Bearer ${token}`);
    }
    if (options.body && !(options.body instanceof FormData) && !headers.has("Content-Type")) {
      headers.set("Content-Type", "application/json");
    }

    const res = await fetch(url, { ...options, headers });
    if (res.status === 401) {
      setToken(null);
      showLogin();
      throw new Error("Sua sessão expirou. Faça login novamente.");
    }
    return res;
  }

  function fillSelect(select, items, { includeEmpty = false, emptyLabel = "Todos", defaultValue = "" } = {}) {
    select.innerHTML = "";
    if (includeEmpty) {
      const opt = document.createElement("option");
      opt.value = "";
      opt.textContent = emptyLabel;
      select.appendChild(opt);
    }
    items.forEach((item) => {
      const opt = document.createElement("option");
      opt.value = item;
      opt.textContent = item;
      if (item === defaultValue) opt.selected = true;
      select.appendChild(opt);
    });
  }

  function initSelects() {
    const now = new Date();
    const curMonth = MESES[now.getMonth()];
    const curYear = String(now.getFullYear());
    const years = [];
    for (let y = now.getFullYear() - 2; y <= now.getFullYear() + 1; y++) {
      years.push(String(y));
    }

    fillSelect(reportMes, MESES, { defaultValue: curMonth });
    fillSelect(reportAno, years, { defaultValue: curYear });

    fillSelect(filterMes, MESES, { includeEmpty: true, emptyLabel: "Todos os meses" });
    fillSelect(filterAno, years, { includeEmpty: true, emptyLabel: "Todos os anos" });
    fillSelect(filterModalidade, MODALIDADES, { includeEmpty: true, emptyLabel: "Todos os perfis" });

    fillSelect(editMes, MESES);
    fillSelect(editAno, years);
    fillSelect(editModalidade, MODALIDADES);
  }

  function showLogin() {
    dashboardView.classList.add("hidden");
    loginView.classList.remove("hidden");
  }

  function showDashboard(admin) {
    currentAdmin = admin;
    document.getElementById("admin-badge").textContent = `Olá, ${admin.nome}`;
    loginView.classList.add("hidden");
    dashboardView.classList.remove("hidden");
    loadAllDashboardData();
  }

  async function loadAllDashboardData() {
    await Promise.all([
      loadSummary(),
      loadRelatorios(1),
      loadAdmins(),
      loadEmailLogs()
    ]);
  }

  async function loadSummary() {
    const mes = reportMes.value;
    const ano = reportAno.value;
    const res = await apiFetch(`/api/admin/reports/summary?mes=${encodeURIComponent(mes)}&ano=${encodeURIComponent(ano)}`);
    const data = await res.json();
    if (!res.ok) return;

    const statsEl = document.getElementById("summary-stats");
    statsEl.innerHTML = `
      <div class="stat-box"><span>Total de Registros</span><strong>${data.total_geral_usuarios}</strong></div>
      <div class="stat-box"><span>Saíram no Campo</span><strong>${data.total_geral_saiu_no_campo}</strong></div>
      <div class="stat-box"><span>Total de Horas</span><strong>${data.total_geral_horas}</strong></div>
      <div class="stat-box"><span>Total de Estudos</span><strong>${data.total_geral_estudos}</strong></div>
    `;

    const tbody = document.getElementById("summary-sections-body");
    tbody.innerHTML = "";
    data.sections.forEach((sec) => {
      const tr = document.createElement("tr");
      tr.innerHTML = `
        <td><strong>${sec.titulo}</strong></td>
        <td>${sec.total_usuarios}</td>
        <td>${sec.total_saiu_no_campo}</td>
        <td>${sec.include_hours ? sec.total_horas : "—"}</td>
        <td>${sec.total_estudos}</td>
      `;
      tbody.appendChild(tr);
    });
  }

  async function loadRelatorios(page = 1) {
    currentPage = page;
    const params = new URLSearchParams({
      page: String(page),
      page_size: "12"
    });
    if (filterMes.value) params.set("mes", filterMes.value);
    if (filterAno.value) params.set("ano", filterAno.value);
    if (filterModalidade.value) params.set("modalidade", filterModalidade.value);
    if (filterNome.value.trim()) params.set("nome", filterNome.value.trim());

    const res = await apiFetch(`/api/admin/relatorios?${params.toString()}`);
    const data = await res.json();
    if (!res.ok) return;

    cachedRelatorios = data.items;
    totalPages = data.total_pages;

    const tbody = document.getElementById("relatorios-body");
    tbody.innerHTML = "";

    if (data.items.length === 0) {
      const tr = document.createElement("tr");
      tr.innerHTML = `<td colspan="8" style="text-align:center;color:#64748b;">Nenhum registro encontrado.</td>`;
      tbody.appendChild(tr);
    } else {
      data.items.forEach((item) => {
        const tr = document.createElement("tr");
        const fieldBadge = item.saiu_no_campo
          ? `<span class="badge badge-yes">Sim</span>`
          : `<span class="badge badge-no">Não</span>`;

        const tdNome = document.createElement("td");
        tdNome.textContent = item.nome;

        const tdMes = document.createElement("td");
        tdMes.textContent = `${item.mes}/${item.ano}`;

        const tdMod = document.createElement("td");
        tdMod.textContent = item.modalidade;

        const tdSaiu = document.createElement("td");
        tdSaiu.innerHTML = fieldBadge;

        const tdHoras = document.createElement("td");
        tdHoras.textContent = item.modalidade === "Publicador" ? "—" : item.horas;

        const tdEstudos = document.createElement("td");
        tdEstudos.textContent = String(item.estudos);

        const tdObs = document.createElement("td");
        tdObs.textContent = item.observacoes || "—";

        const tdActions = document.createElement("td");
        tdActions.className = "toolbar-row";

        const editBtn = document.createElement("button");
        editBtn.type = "button";
        editBtn.className = "btn btn-outline btn-sm";
        editBtn.textContent = "Editar";
        editBtn.addEventListener("click", () => openEditModal(item));

        const delBtn = document.createElement("button");
        delBtn.type = "button";
        delBtn.className = "btn btn-danger btn-sm";
        delBtn.textContent = "Excluir";
        delBtn.addEventListener("click", () => deleteRelatorio(item));

        tdActions.append(editBtn, delBtn);
        tr.append(tdNome, tdMes, tdMod, tdSaiu, tdHoras, tdEstudos, tdObs, tdActions);
        tbody.appendChild(tr);
      });
    }

    document.getElementById("pagination-info").textContent =
      `Página ${data.page} de ${data.total_pages} — Total: ${data.total} registro(s)`;
    document.getElementById("prev-page-btn").disabled = data.page <= 1;
    document.getElementById("next-page-btn").disabled = data.page >= data.total_pages;
  }

  function openEditModal(item) {
    document.getElementById("edit-id").value = String(item.id);
    document.getElementById("edit-nome").value = item.nome;
    editMes.value = item.mes;
    editAno.value = item.ano;
    editModalidade.value = item.modalidade;
    document.getElementById("edit-horas").value = item.horas;
    document.getElementById("edit-estudos").value = String(item.estudos);
    document.getElementById("edit-saiu").checked = item.saiu_no_campo;
    document.getElementById("edit-observacoes").value = item.observacoes || "";
    editModal.classList.remove("hidden");
  }

  async function deleteRelatorio(item) {
    if (!confirm(`Deseja realmente excluir o registro de "${item.nome}" (${item.mes}/${item.ano})?`)) {
      return;
    }
    const res = await apiFetch(`/api/admin/relatorios/${item.id}`, { method: "DELETE" });
    if (res.ok) {
      showDashAlert("Registro excluído com sucesso.");
      await Promise.all([loadRelatorios(currentPage), loadSummary()]);
    } else {
      showDashAlert("Não foi possível excluir o registro.", true);
    }
  }

  async function loadAdmins() {
    const res = await apiFetch("/api/admin/admins");
    const admins = await res.json();
    if (!res.ok) return;

    const tbody = document.getElementById("admins-body");
    tbody.innerHTML = "";
    admins.forEach((adm) => {
      const tr = document.createElement("tr");

      const tdNome = document.createElement("td");
      tdNome.textContent = adm.nome;
      const tdUser = document.createElement("td");
      tdUser.textContent = adm.username;
      const tdEmail = document.createElement("td");
      tdEmail.textContent = adm.email;

      const tdReceive = document.createElement("td");
      const recCheck = document.createElement("input");
      recCheck.type = "checkbox";
      recCheck.checked = adm.receive_reports;
      recCheck.addEventListener("change", async () => {
        await apiFetch(`/api/admin/admins/${adm.id}`, {
          method: "PATCH",
          body: JSON.stringify({ receive_reports: recCheck.checked })
        });
        showDashAlert(`Preferência de e-mail atualizada para ${adm.nome}.`);
      });
      tdReceive.appendChild(recCheck);

      const tdActive = document.createElement("td");
      tdActive.innerHTML = adm.is_active
        ? `<span class="badge badge-yes">Ativo</span>`
        : `<span class="badge badge-no">Inativo</span>`;

      const tdAct = document.createElement("td");
      if (currentAdmin && adm.id !== currentAdmin.id) {
        const delBtn = document.createElement("button");
        delBtn.type = "button";
        delBtn.className = "btn btn-danger btn-sm";
        delBtn.textContent = "Remover";
        delBtn.addEventListener("click", async () => {
          if (!confirm(`Remover administrador "${adm.nome}"?`)) return;
          const r = await apiFetch(`/api/admin/admins/${adm.id}`, { method: "DELETE" });
          if (r.ok) {
            showDashAlert("Administrador removido.");
            loadAdmins();
          }
        });
        tdAct.appendChild(delBtn);
      } else {
        tdAct.textContent = "Você";
      }

      tr.append(tdNome, tdUser, tdEmail, tdReceive, tdActive, tdAct);
      tbody.appendChild(tr);
    });
  }

  async function loadEmailLogs() {
    const res = await apiFetch("/api/admin/email-logs?limit=15");
    const logs = await res.json();
    if (!res.ok) return;

    const tbody = document.getElementById("email-logs-body");
    tbody.innerHTML = "";
    if (logs.length === 0) {
      tbody.innerHTML = `<tr><td colspan="6" style="text-align:center;color:#64748b;">Nenhum envio registrado ainda.</td></tr>`;
      return;
    }

    logs.forEach((log) => {
      const tr = document.createElement("tr");
      const dateStr = new Date(log.sent_at).toLocaleString("pt-BR");
      const badgeClass = log.status === "sent" ? "badge-yes" : log.status === "error" ? "badge-err" : "badge-no";

      tr.innerHTML = `
        <td>${dateStr}</td>
        <td>${log.mes}/${log.ano}</td>
        <td>${log.trigger_type === "scheduled" ? "Automático (18–19)" : "Manual"}</td>
        <td></td>
        <td><span class="badge ${badgeClass}">${log.status}</span></td>
        <td></td>
      `;
      tr.children[3].textContent = log.recipients || "—";
      tr.children[5].textContent = log.detail || "—";
      tbody.appendChild(tr);
    });
  }

  // Event listeners
  loginForm.addEventListener("submit", async (e) => {
    e.preventDefault();
    loginAlert.classList.add("hidden");
    const username = document.getElementById("login-username").value.trim();
    const password = document.getElementById("login-password").value;

    try {
      const res = await fetch("/api/auth/login", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ username, password })
      });
      const data = await res.json();
      if (!res.ok) {
        throw new Error(data.detail || "Falha no login.");
      }
      setToken(data.access_token);
      showDashboard(data.admin);
    } catch (err) {
      loginAlert.textContent = err.message;
      loginAlert.classList.remove("hidden");
    }
  });

  document.getElementById("logout-btn").addEventListener("click", () => {
    setToken(null);
    showLogin();
  });

  document.getElementById("refresh-summary-btn").addEventListener("click", loadSummary);
  reportMes.addEventListener("change", loadSummary);
  reportAno.addEventListener("change", loadSummary);

  document.getElementById("download-pdf-btn").addEventListener("click", async () => {
    const mes = reportMes.value;
    const ano = reportAno.value;
    const res = await apiFetch(
      `/api/admin/reports/pdf?mes=${encodeURIComponent(mes)}&ano=${encodeURIComponent(ano)}`
    );
    if (!res.ok) {
      showDashAlert("Erro ao gerar o PDF.", true);
      return;
    }
    const blob = await res.blob();
    const url = URL.createObjectURL(blob);
    const a = document.createElement("a");
    a.href = url;
    a.download = `relatorio-consolidado-${mes.toLowerCase()}-${ano}.pdf`;
    document.body.appendChild(a);
    a.click();
    a.remove();
    URL.revokeObjectURL(url);
  });

  document.getElementById("send-email-btn").addEventListener("click", async () => {
    const mes = reportMes.value;
    const ano = reportAno.value;
    const btn = document.getElementById("send-email-btn");
    btn.disabled = true;
    btn.textContent = "Enviando...";
    try {
      const res = await apiFetch("/api/admin/reports/send-email", {
        method: "POST",
        body: JSON.stringify({ mes, ano })
      });
      const data = await res.json();
      if (!res.ok) throw new Error(data.detail || "Erro ao enviar e-mail.");
      if (data.status === "sent") {
        showDashAlert(`E-mail enviado para: ${data.recipients}`);
      } else {
        showDashAlert(`Status do envio (${data.status}): ${data.detail}`, data.status === "error");
      }
      loadEmailLogs();
    } catch (err) {
      showDashAlert(err.message, true);
    } finally {
      btn.disabled = false;
      btn.textContent = "Enviar por E-mail Agora";
    }
  });

  document.getElementById("filter-form").addEventListener("submit", (e) => {
    e.preventDefault();
    loadRelatorios(1);
  });

  document.getElementById("clear-filters-btn").addEventListener("click", () => {
    filterNome.value = "";
    filterMes.value = "";
    filterAno.value = "";
    filterModalidade.value = "";
    loadRelatorios(1);
  });

  document.getElementById("prev-page-btn").addEventListener("click", () => {
    if (currentPage > 1) loadRelatorios(currentPage - 1);
  });

  document.getElementById("next-page-btn").addEventListener("click", () => {
    if (currentPage < totalPages) loadRelatorios(currentPage + 1);
  });

  document.getElementById("edit-cancel-btn").addEventListener("click", () => {
    editModal.classList.add("hidden");
  });

  document.getElementById("edit-form").addEventListener("submit", async (e) => {
    e.preventDefault();
    const id = document.getElementById("edit-id").value;
    const payload = {
      nome: document.getElementById("edit-nome").value.trim(),
      mes: editMes.value,
      ano: editAno.value,
      modalidade: editModalidade.value,
      horas: document.getElementById("edit-horas").value.trim() || "00:00",
      estudos: parseInt(document.getElementById("edit-estudos").value || "0", 10),
      saiu_no_campo: document.getElementById("edit-saiu").checked,
      observacoes: document.getElementById("edit-observacoes").value.trim() || null
    };
    const res = await apiFetch(`/api/admin/relatorios/${id}`, {
      method: "PATCH",
      body: JSON.stringify(payload)
    });
    const data = await res.json();
    if (!res.ok) {
      showDashAlert(data.detail || "Erro ao atualizar registro.", true);
      return;
    }
    editModal.classList.add("hidden");
    showDashAlert("Registro atualizado com sucesso.");
    await Promise.all([loadRelatorios(currentPage), loadSummary()]);
  });

  document.getElementById("admin-create-form").addEventListener("submit", async (e) => {
    e.preventDefault();
    const payload = {
      nome: document.getElementById("new-admin-nome").value.trim(),
      username: document.getElementById("new-admin-username").value.trim(),
      email: document.getElementById("new-admin-email").value.trim(),
      password: document.getElementById("new-admin-password").value,
      receive_reports: document.getElementById("new-admin-receive").checked
    };
    const res = await apiFetch("/api/admin/admins", {
      method: "POST",
      body: JSON.stringify(payload)
    });
    const data = await res.json();
    if (!res.ok) {
      showDashAlert(data.detail || "Erro ao cadastrar administrador.", true);
      return;
    }
    e.target.reset();
    document.getElementById("new-admin-receive").checked = true;
    showDashAlert(`Administrador ${data.nome} cadastrado com sucesso.`);
    loadAdmins();
  });

  // Boot
  initSelects();
  (async function checkSession() {
    const token = getToken();
    if (!token) {
      showLogin();
      return;
    }
    try {
      const res = await apiFetch("/api/auth/me");
      if (!res.ok) {
        showLogin();
        return;
      }
      const admin = await res.json();
      showDashboard(admin);
    } catch {
      showLogin();
    }
  })();
})();
