"use strict";
const el = id => document.getElementById(id);
const form = el("cenario");
const perfil = el("perfil");
const dinheiro = new Intl.NumberFormat("pt-BR", {style: "currency", currency: "BRL", maximumFractionDigits: 4});
const percentual = new Intl.NumberFormat("pt-BR", {style: "percent", maximumFractionDigits: 2});
const pontos = new Intl.NumberFormat("pt-BR", {maximumFractionDigits: 2});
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

function parametros() {
    const f = new FormData(form);
    return {
        perfil: f.get("perfil"), canal: f.get("canal"), usados: Number(f.get("usados")),
        orcamento: Number(f.get("orcamento")), volume: Number(f.get("volume")),
        infra: Number(f.get("infra")), genai: f.has("genai"),
        resgate: f.get("resgate") === "" ? null : Number(f.get("resgate"))
    };
}

function perfis() {
    const p = catalogo.perfis.find(p => p.codigo === perfil.value);
    el("origem").textContent = p.codigo.startsWith("DEMO-") ? "Demonstração · perfis fictícios" : "Scores locais do XGBoost";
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
    const comparacao = el("comparacao");
    comparacao.replaceChildren();
    for (const item of a.comparacao) {
        const linha = document.createElement("li");
        const nome = document.createElement("strong");
        const situacao = document.createElement("p");
        nome.textContent = item.nome;
        situacao.textContent = item.situacao;
        linha.append(nome, situacao);
        if (item.uplift != null) {
            const efeito = document.createElement("small");
            efeito.textContent = "Efeito observado: +" + pontos.format(item.uplift * 100) + " p.p.";
            linha.append(efeito);
        }
        if (item.custo != null) {
            const valores = document.createElement("small");
            valores.textContent = "Custo: " + moeda(item.custo) + " · saldo conservador: " + moeda(item.conservador);
            linha.append(valores);
        }
        comparacao.append(linha);
    }
    el("area-comparacao").hidden = false;
    const c = d.custos;
    const dados = parametros();
    const contatos = c.limite_canal - dados.usados;
    const genai = !catalogo.genai ? "GenAI indisponível" : !dados.genai ? "GenAI fora da simulação" :
        "GenAI " + moeda(c.ia) + " por mensagem e " + moeda(c.ia_mes) + " no mês";
    el("custos").textContent = a.canal + " · " + contatos + " de " + c.limite_canal +
        " contatos disponíveis · infraestrutura " + moeda(c.infra_por_mensagem) + " por mensagem · " + genai;
    el("area-mensagem").hidden = !d.mensagem;
    if (d.mensagem) {
        const m = d.mensagem;
        el("mensagem").textContent = m.texto;
        el("mensagem-origem").textContent = [m.origem, m.aviso, m.uso ?
            m.uso.entrada + " tokens de entrada · " + m.uso.saida + " de saída · " + moeda(m.uso.custo_brl) : ""]
            .filter(Boolean).join(" · ");
    }
    el("gerar").hidden = !catalogo.genai || !dados.genai;
    el("gerar-ajuda").hidden = !catalogo.genai || dados.genai;
    el("gerar").disabled = false;
}

async function avaliar(gerar = false) {
    if (!catalogo || el("avaliar").disabled || !form.reportValidity()) return;
    if (gerar && (!catalogo.genai || !form.elements.genai.checked)) return;
    const atual = ++versao;
    el("avaliar").disabled = true;
    el("erro").hidden = true;
    el("gerar").disabled = true;
    if (!gerar) el("area-mensagem").hidden = true;
    el("resultado-status").textContent = gerar ? "Gerando rascunho…" : "Avaliando…";
    el("resultado-status").classList.remove("positivo");
    perfis();
    try {
        const resposta = await api(gerar ? "/api/mensagem" : "/api/avaliar", parametros());
        if (atual === versao) resultado(resposta);
    } catch (e) {
        if (atual !== versao) return;
        el("resultado-status").textContent = "Cenário não avaliado";
        el("resultado-status").classList.remove("positivo");
        el("acao").textContent = "Avaliação indisponível";
        el("motivo").textContent = "Confira as premissas e tente novamente.";
        for (const id of ["custo", "central", "conservador"]) el(id).textContent = "—";
        el("area-comparacao").hidden = true;
        el("area-mensagem").hidden = true;
        el("custos").textContent = "";
        el("erro").textContent = e.message;
        el("erro").hidden = false;
    } finally {
        if (atual === versao) el("avaliar").disabled = false;
    }
}

form.addEventListener("submit", e => { e.preventDefault(); avaliar(); });
form.addEventListener("input", () => {
    ++versao;
    el("avaliar").disabled = !catalogo;
    el("erro").hidden = true;
    el("gerar").disabled = true;
    el("area-mensagem").hidden = true;
    el("resultado-status").textContent = "Cenário alterado";
    el("resultado-status").classList.remove("positivo");
    el("acao").textContent = "A avaliar";
    el("motivo").textContent = "Avalie novamente para atualizar a decisão.";
    for (const id of ["custo", "central", "conservador"]) el(id).textContent = "—";
    el("area-comparacao").hidden = true;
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
    el("horizonte").textContent = "60 dias · até " + data.horizonte;
    form.elements.genai.disabled = !data.genai;
    el("genai-status").textContent = data.genai
        ? "Estimativa: " + data.tokens.entrada + " tokens de entrada e " + data.tokens.saida + " de saída."
        : "API desativada. A prévia usa um modelo de mensagem.";
    el("avaliar").disabled = false;
    avaliar();
}).catch(e => {
    el("origem").textContent = "Perfis indisponíveis";
    el("resultado-status").textContent = "Sem avaliação";
    el("erro").textContent = e.message;
    el("erro").hidden = false;
});
