"use strict";
const el = id => document.getElementById(id);
const form = el("cenario");
const perfil = el("perfil");
const dinheiro = new Intl.NumberFormat("pt-BR", {style: "currency", currency: "BRL", maximumFractionDigits: 4});
const percentual = new Intl.NumberFormat("pt-BR", {style: "percent", maximumFractionDigits: 2});
const moeda = n => n == null ? "—" : dinheiro.format(n);
let catalogo;
let versao = 0;

async function api(path, body) {
    const response = await fetch(path, body ? {
        method: "POST", headers: {"Content-Type": "application/json"}, body: JSON.stringify(body)
    } : {});
    const data = await response.json();
    if (!response.ok) throw new Error(data.erro || "Serviço indisponível.");
    return data;
}

function parametros(comIA) {
    const f = new FormData(form);
    return {
        perfil: f.get("perfil"), canal: f.get("canal"), usados: Number(f.get("usados")),
        orcamento: Number(f.get("orcamento")), volume: Number(f.get("volume")),
        infra: Number(f.get("infra")), genai: comIA || f.has("genai"),
        resgate: f.get("resgate") === "" ? null : Number(f.get("resgate"))
    };
}

function perfis() {
    const p = catalogo.perfis.find(p => p.codigo === perfil.value);
    el("origem").textContent = p.origem;
    el("segmento").textContent = p.segmento;
    el("plano").textContent = "Plano " + p.plano;
    el("risco").textContent = p.risco == null ? "Sem score" : percentual.format(p.risco);
    el("limiar").textContent = p.limiar == null ? "—" : percentual.format(p.limiar);
    el("fonte-score").textContent = "Origem · " + p.origem;
}

function resultado(d) {
    const a = d.decisao;
    el("resultado-status").textContent = a.acao ? "Contato sugerido" : "Aguardar";
    el("resultado-status").classList.toggle("positivo", Boolean(a.acao));
    el("acao").textContent = a.nome || "Sem ação neste cenário";
    el("motivo").textContent = a.motivo;
    el("custo").textContent = moeda(a.custo);
    el("central").textContent = moeda(a.central);
    el("conservador").textContent = moeda(a.conservador);
    el("comparacao").replaceChildren();
    for (const item of a.opcoes) {
        const row = document.createElement("p");
        row.textContent = item.nome + " · efeito médio " + percentual.format(item.uplift) +
            " · saldo conservador " + moeda(item.conservador);
        el("comparacao").append(row);
    }
    const c = d.custos;
    el("custos").textContent = a.canal + " · " + c.limite_canal + " contatos/mês · infraestrutura " +
        moeda(c.infra_por_mensagem) + " por mensagem · GenAI estimada " + moeda(c.ia) +
        " por mensagem e " + moeda(c.ia_mes) + " no mês";
    el("area-mensagem").hidden = !d.mensagem;
    if (d.mensagem) {
        const m = d.mensagem;
        el("mensagem").textContent = m.texto;
        el("mensagem-origem").textContent = [m.origem, m.aviso, m.uso ?
            m.uso.entrada + " tokens de entrada · " + m.uso.saida + " de saída · " + moeda(m.uso.custo_brl) : ""]
            .filter(Boolean).join(" · ");
    }
    el("gerar").disabled = !catalogo.genai;
}

async function avaliar(gerar = false) {
    if (!catalogo || !form.reportValidity()) return;
    const atual = ++versao;
    el("erro").hidden = true;
    el("gerar").disabled = true;
    el("area-mensagem").hidden = true;
    perfis();
    try {
        const resposta = await api(gerar ? "/api/mensagem" : "/api/avaliar", parametros(gerar));
        if (atual === versao) resultado(resposta);
    } catch (e) {
        if (atual !== versao) return;
        el("resultado-status").textContent = "Cenário não avaliado";
        el("resultado-status").classList.remove("positivo");
        el("acao").textContent = "Avaliação indisponível";
        el("motivo").textContent = "Confira as premissas e tente novamente.";
        for (const id of ["custo", "central", "conservador"]) el(id).textContent = "—";
        el("comparacao").replaceChildren();
        el("custos").textContent = "";
        el("erro").textContent = e.message;
        el("erro").hidden = false;
    }
}

form.addEventListener("submit", e => { e.preventDefault(); avaliar(); });
form.addEventListener("change", () => {
    ++versao;
    el("gerar").disabled = true;
    el("area-mensagem").hidden = true;
    el("resultado-status").textContent = "Cenário alterado";
    el("resultado-status").classList.remove("positivo");
    el("acao").textContent = "A avaliar";
    el("motivo").textContent = "Avalie novamente para atualizar a decisão.";
    for (const id of ["custo", "central", "conservador"]) el(id).textContent = "—";
    el("comparacao").replaceChildren();
    el("custos").textContent = "";
    if (catalogo) perfis();
});
form.elements.canal.addEventListener("change", () => {
    form.elements.usados.max = form.elements.canal.value === "cs" ? 300 : 1500;
});
el("gerar").addEventListener("click", () => avaliar(true));

api("/api/perfis").then(data => {
    catalogo = data;
    for (const p of data.perfis) perfil.add(new Option(p.codigo + " · " + p.segmento, p.codigo));
    el("horizonte").textContent = "Até " + data.horizonte;
    form.elements.genai.disabled = !data.genai;
    el("genai-status").textContent = data.genai
        ? "Estimativa: " + data.tokens.entrada + " tokens de entrada e " + data.tokens.saida + " de saída."
        : "API desativada. A prévia usa um modelo de mensagem.";
    avaliar();
}).catch(e => { el("erro").textContent = e.message; el("erro").hidden = false; });
