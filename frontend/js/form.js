(function () {
  "use strict";

  const MESES = [
    "Janeiro", "Fevereiro", "Março", "Abril", "Maio", "Junho",
    "Julho", "Agosto", "Setembro", "Outubro", "Novembro", "Dezembro"
  ];

  const MODALIDADES_COM_HORAS = new Set([
    "Pioneiro Auxiliar",
    "Pioneiro Regular",
    "Pioneiro Especial",
    "Missionário em Campo"
  ]);

  const GRATITUDE_OPTIONS = [
    { emoji: "🙏💛", text: "Muito obrigado pelo seu carinho e dedicação! Seu relatório foi guardado com sucesso." },
    { emoji: "🌟😊", text: "Que alegria receber o seu relatório! Somos muito gratos pelo seu esforço neste mês." },
    { emoji: "💐🤝", text: "Recebemos suas informações com muito apreço! Obrigado por enviar seu relatório." }
  ];

  const form = document.getElementById("relatorio-form");
  const reportCard = document.getElementById("report-card");
  const gratitudeCard = document.getElementById("gratitude-card");
  const formAlert = document.getElementById("form-alert");

  const nomeInput = document.getElementById("nome");
  const nomeError = document.getElementById("nome-error");
  const mesSelect = document.getElementById("mes");
  const anoSelect = document.getElementById("ano");
  const mesError = document.getElementById("mes-error");

  const horasGroup = document.getElementById("horas-group");
  const horasHInput = document.getElementById("horas-h");
  const horasMInput = document.getElementById("horas-m");
  const horasError = document.getElementById("horas-error");

  const estudosInput = document.getElementById("estudos");
  const estudosDec = document.getElementById("estudos-dec");
  const estudosInc = document.getElementById("estudos-inc");
  const observacoesInput = document.getElementById("observacoes");
  const submitBtn = document.getElementById("submit-btn");
  const newReportBtn = document.getElementById("new-report-btn");

  function populateDateSelectors() {
    const now = new Date();
    const currentMonthName = MESES[now.getMonth()];
    const currentYear = now.getFullYear();

    mesSelect.innerHTML = "";
    MESES.forEach((mes) => {
      const opt = document.createElement("option");
      opt.value = mes;
      opt.textContent = mes;
      if (mes === currentMonthName) {
        opt.selected = true;
      }
      mesSelect.appendChild(opt);
    });

    anoSelect.innerHTML = "";
    for (let y = currentYear - 2; y <= currentYear + 1; y++) {
      const opt = document.createElement("option");
      opt.value = String(y);
      opt.textContent = String(y);
      if (y === currentYear) {
        opt.selected = true;
      }
      anoSelect.appendChild(opt);
    }
  }

  function getSelectedModalidade() {
    const checked = form.querySelector('input[name="modalidade"]:checked');
    return checked ? checked.value : "Publicador";
  }

  function getSaiuNoCampo() {
    const checked = form.querySelector('input[name="saiu_no_campo"]:checked');
    return checked ? checked.value === "true" : false;
  }

  function toggleHorasVisibility() {
    const mod = getSelectedModalidade();
    if (MODALIDADES_COM_HORAS.has(mod)) {
      horasGroup.classList.remove("hidden");
    } else {
      horasGroup.classList.add("hidden");
      horasError.classList.add("hidden");
    }
  }

  function showError(element, input, message) {
    element.textContent = message;
    element.classList.remove("hidden");
    if (input) input.classList.add("is-invalid");
  }

  function clearError(element, input) {
    element.textContent = "";
    element.classList.add("hidden");
    if (input) input.classList.remove("is-invalid");
  }

  function validateNome() {
    const raw = nomeInput.value.trim().replace(/\s+/g, " ");
    const parts = raw ? raw.split(" ") : [];
    if (parts.length < 2 || parts[0].length < 2 || parts[parts.length - 1].length < 2) {
      showError(
        nomeError,
        nomeInput,
        "Por favor, digite seu nome e pelo menos um sobrenome (ex.: Maria da Silva)."
      );
      return null;
    }
    clearError(nomeError, nomeInput);
    return raw;
  }

  function buildHoras() {
    const mod = getSelectedModalidade();
    if (!MODALIDADES_COM_HORAS.has(mod)) {
      clearError(horasError, null);
      return "00:00";
    }
    const h = parseInt(horasHInput.value || "0", 10);
    const m = parseInt(horasMInput.value || "0", 10);
    if (Number.isNaN(h) || h < 0 || Number.isNaN(m) || m < 0 || m > 59) {
      showError(horasError, null, "Informe horas válidas e minutos entre 0 e 59.");
      return null;
    }
    clearError(horasError, null);
    return `${String(h).padStart(2, "0")}:${String(m).padStart(2, "0")}`;
  }

  function showGratitude(saved) {
    const pick = GRATITUDE_OPTIONS[Math.floor(Math.random() * GRATITUDE_OPTIONS.length)];
    document.getElementById("gratitude-emoji").textContent = pick.emoji;
    document.getElementById("gratitude-message").textContent =
      `${saved.nome}, ${pick.text.charAt(0).toLowerCase()}${pick.text.slice(1)}`;

    const summary = document.getElementById("gratitude-summary");
    summary.innerHTML = "";

    const rows = [
      ["Nome", saved.nome],
      ["Mês / Ano", `${saved.mes} / ${saved.ano}`],
      ["Perfil", saved.modalidade],
      ["Participou no ministério", saved.saiu_no_campo ? "Sim" : "Não"],
      ["Estudos bíblicos", String(saved.estudos)]
    ];
    if (MODALIDADES_COM_HORAS.has(saved.modalidade)) {
      rows.push(["Horas no mês", saved.horas]);
    }
    if (saved.observacoes) {
      rows.push(["Observações", saved.observacoes]);
    }

    rows.forEach(([label, val]) => {
      const p = document.createElement("p");
      const strong = document.createElement("strong");
      strong.textContent = `${label}: `;
      p.appendChild(strong);
      p.appendChild(document.createTextNode(val));
      summary.appendChild(p);
    });

    reportCard.classList.add("hidden");
    formAlert.classList.add("hidden");
    gratitudeCard.classList.remove("hidden");
    window.scrollTo({ top: 0, behavior: "smooth" });
  }

  form.querySelectorAll('input[name="modalidade"]').forEach((radio) => {
    radio.addEventListener("change", toggleHorasVisibility);
  });

  estudosDec.addEventListener("click", () => {
    const current = Math.max(0, parseInt(estudosInput.value || "0", 10) || 0);
    estudosInput.value = String(Math.max(0, current - 1));
  });

  estudosInc.addEventListener("click", () => {
    const current = Math.max(0, parseInt(estudosInput.value || "0", 10) || 0);
    estudosInput.value = String(current + 1);
  });

  nomeInput.addEventListener("blur", validateNome);

  form.addEventListener("submit", async (event) => {
    event.preventDefault();
    formAlert.classList.add("hidden");

    const nome = validateNome();
    const mes = mesSelect.value;
    const ano = anoSelect.value;
    const horas = buildHoras();

    if (!mes) {
      showError(mesError, mesSelect, "Selecione o mês da atividade.");
      return;
    }
    clearError(mesError, mesSelect);

    if (!nome || horas === null) {
      if (!nome) nomeInput.focus();
      return;
    }

    const estudos = Math.max(0, parseInt(estudosInput.value || "0", 10) || 0);
    const payload = {
      nome,
      mes,
      ano,
      saiu_no_campo: getSaiuNoCampo(),
      modalidade: getSelectedModalidade(),
      horas,
      estudos,
      observacoes: observacoesInput.value.trim() || null
    };

    submitBtn.disabled = true;
    submitBtn.textContent = "Enviando...";

    try {
      const response = await fetch("/api/relatorios", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify(payload)
      });

      const data = await response.json();
      if (!response.ok) {
        const msg =
          typeof data.detail === "string"
            ? data.detail
            : Array.isArray(data.detail)
              ? data.detail.map((e) => e.msg).join(" ")
              : "Não foi possível enviar o relatório. Confira os campos e tente novamente.";
        throw new Error(msg);
      }

      showGratitude(data);
    } catch (err) {
      formAlert.textContent = err.message || "Erro de conexão. Verifique sua internet e tente novamente.";
      formAlert.classList.remove("hidden");
      window.scrollTo({ top: 0, behavior: "smooth" });
    } finally {
      submitBtn.disabled = false;
      submitBtn.textContent = "Enviar Relatório";
    }
  });

  newReportBtn.addEventListener("click", () => {
    form.reset();
    populateDateSelectors();
    toggleHorasVisibility();
    estudosInput.value = "0";
    horasHInput.value = "0";
    horasMInput.value = "0";
    clearError(nomeError, nomeInput);
    gratitudeCard.classList.add("hidden");
    reportCard.classList.remove("hidden");
    window.scrollTo({ top: 0, behavior: "smooth" });
  });

  // Inicialização
  populateDateSelectors();
  toggleHorasVisibility();

  if ("serviceWorker" in navigator) {
    window.addEventListener("load", () => {
      navigator.serviceWorker.register("/sw.js").catch(() => {});
    });
  }
})();
