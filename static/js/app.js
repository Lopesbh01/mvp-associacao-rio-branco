/* Comportamentos de interface. Sem dependências além do Bootstrap; compatível com CSP estrita. */
(function () {
  "use strict";

  // Fechar alertas
  document.addEventListener("click", function (e) {
    var botao = e.target.closest("[data-fechar-alerta]");
    if (botao) {
      var alerta = botao.closest(".alert-app");
      if (alerta) { alerta.remove(); }
    }
  });

  // Mostrar/ocultar senha
  document.querySelectorAll("[data-alternar-senha]").forEach(function (botao) {
    botao.addEventListener("click", function () {
      var campo = document.getElementById(botao.getAttribute("data-alternar-senha"));
      if (!campo) { return; }
      var mostrar = campo.type === "password";
      campo.type = mostrar ? "text" : "password";
      botao.setAttribute("aria-pressed", mostrar ? "true" : "false");
      botao.setAttribute("aria-label", mostrar ? "Ocultar senha" : "Mostrar senha");
      botao.querySelector("i").className = mostrar ? "bi bi-eye-slash-fill" : "bi bi-eye-fill";
    });
  });

  // Contador de caracteres (ex.: 43 / 500)
  document.querySelectorAll("[data-contador-de]").forEach(function (contador) {
    var campo = document.getElementById(contador.getAttribute("data-contador-de"));
    var valor = contador.querySelector("[data-contador-valor]");
    var max = parseInt(contador.getAttribute("data-max"), 10) || 500;
    if (!campo || !valor) { return; }
    function atualizar() {
      var n = campo.value.length;
      valor.textContent = n;
      contador.classList.toggle("limite", n >= max);
    }
    campo.addEventListener("input", atualizar);
    atualizar();
  });

  // Máscara leve de telefone: só atua quando o conteúdo é numérico (e-mails passam direto)
  document.querySelectorAll('[data-mascara="contato"]').forEach(function (campo) {
    campo.addEventListener("input", function () {
      var bruto = campo.value;
      if (/[^\d\s()\-+.]/.test(bruto)) { return; }
      var d = bruto.replace(/\D/g, "").slice(0, 11);
      var f = d;
      if (d.length > 10) { f = "(" + d.slice(0, 2) + ") " + d.slice(2, 7) + "-" + d.slice(7); }
      else if (d.length > 6) { f = "(" + d.slice(0, 2) + ") " + d.slice(2, 6) + "-" + d.slice(6); }
      else if (d.length > 2) { f = "(" + d.slice(0, 2) + ") " + d.slice(2); }
      else if (d.length > 0) { f = "(" + d; }
      campo.value = f;
    });
  });
})();
