"use strict";
const el = id => document.getElementById(id);
const form = el("cenario");
const perfil = el("perfil");
const dinheiro = new Intl.NumberFormat("pt-BR", {style: "currency", currency: "BRL", maximumFractionDigits: 2});
const percentual = new Intl.NumberFormat("pt-BR", {style: "percent", maximumFractionDigits: 2});
const probabilidade = new Intl.NumberFormat("pt-BR", {minimumFractionDigits: 6, maximumFractionDigits: 6});
const pontos = new Intl.NumberFormat("pt-BR", {maximumFractionDigits: 2});
const moeda = n => n == null ? "—" : dinheiro.format(n);
let catalogo;
let versao = 0;
const grupos = {
    controle: "Controle mensal · sem contato", controle_anual: "Controle anual · sem contato",
    teste_anual: "Teste anual", piloto_canal: "Piloto de canal", tratamento: "Onda regular",
    fora: "Fora da campanha", nao_acordar: "Não acordar · exclusão prudencial, sem contato"
};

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
    if (catalogo.lote_operacional) return {perfil: f.get("perfil"), genai: catalogo.genai};
    return {
        perfil: f.get("perfil"), canal: f.get("canal"), usados: Number(f.get("usados") || 0),
        orcamento: Number(f.get("orcamento")), volume: Number(f.get("volume")),
        infra: Number(f.get("infra")), genai: f.has("genai"),
        resgate: f.get("resgate") === "" ? null : Number(f.get("resgate"))
    };
}

function perfis() {
    const p = catalogo.perfis.find(p => p.codigo === perfil.value);
    if (!p) {
        for (const id of ["segmento", "plano", "risco", "limiar", "fonte-score"]) el(id).textContent = "—";
        return;
    }
    el("segmento").textContent = p.segmento;
    const renovacao = p.renovacao_desligada == null ? "" :
        p.renovacao_desligada ? " · renovação desligada" : " · renovação ligada";
    el("plano").textContent = "Plano " + p.plano + renovacao;
    el("risco").textContent = p.risco == null ? "Sem score" : percentual.format(p.risco);
    el("limiar").textContent = p.limiar == null ? "—" : percentual.format(p.limiar);
    el("fonte-score").textContent = p.elegivel_acao == null ? "Origem · " + p.origem :
        !p.elegivel_acao ? "Fora da política de ação" :
        p.elegivel_oferta_paga ? "Elegível a ação e cupom" : "Elegível apenas a ação sem oferta paga";
}

function resultado(d) {
    const a = d.decisao;
    el("resultado-status").textContent = a.acao ? (a.origem === "lote" ? "Ação no lote" : "Contato sugerido") : "Sem contato";
    el("resultado-status").classList.toggle("positivo", Boolean(a.acao));
    el("acao").textContent = a.nome || "Sem ação neste cenário";
    el("motivo").textContent = a.motivo;
    el("custo").textContent = moeda(a.custo);
    el("reserva").textContent = catalogo.motor_compartilhado && a.reserva != null ? "Reserva: " + moeda(a.reserva) : "";
    el("central").textContent = moeda(a.origem ? a.valor : a.central);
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
            efeito.textContent = "Redução observada na saída: " + pontos.format(item.uplift * 100) + " p.p.";
            linha.append(efeito);
        }
        if (item.custo != null) {
            const valores = document.createElement("small");
            const reserva = catalogo.motor_compartilhado ? " · reserva " + moeda(item.reserva) : "";
            valores.textContent = "Custo: " + moeda(item.custo) + reserva +
                " · saldo conservador: " + moeda(item.conservador);
            linha.append(valores);
        }
        comparacao.append(linha);
    }
    el("area-comparacao").hidden = a.comparacao.length === 0;
    const lote = a.origem === "lote";
    const detalhe = el("detalhe-lote");
    detalhe.hidden = !lote;
    detalhe.textContent = lote ? [grupos[a.grupo], a.canal,
        a.uplift === null ? "Efeito ainda não medido" : "",
        a.grupo === "piloto_canal" && a.valor < 0 ? "Custo experimental do piloto" : ""].filter(Boolean).join(" · ") : "";
    const inf = d.inferencia;
    el("inferencia").hidden = !inf;
    el("inferencia").textContent = inf ? "Score calculado agora pelo XGBoost: " + probabilidade.format(inf.score) +
        (inf.confere ? " · confere com o lote (6 casas)" : " · difere do lote (" + probabilidade.format(inf.score_lote) + "). " + inf.aviso) : "";
    el("inferencia").classList.toggle("alerta", Boolean(inf && !inf.confere));
    const c = d.custos;
    const dados = parametros();
    const capacidade = c?.limite_canal == null ? "" :
        " · " + (c.limite_canal - dados.usados) + " de " + c.limite_canal + " contatos disponíveis";
    const genai = lote || !catalogo.genai ? "GenAI indisponível" : !dados.genai ? "GenAI fora da simulação" :
        catalogo.genai_simulada ? "GenAI simulada · sem custo de API" :
        "GenAI " + moeda(c.ia) + " por mensagem e " + moeda(c.ia_mes) + " no mês";
    el("custos").textContent = lote ? "Valores da decisão registrada no lote." :
        a.canal + capacidade + " · infraestrutura " + moeda(c.infra_por_mensagem) + " por mensagem · " + genai;
    el("area-mensagem").hidden = !d.mensagem;
    if (d.mensagem) {
        const m = d.mensagem;
        el("mensagem").textContent = m.texto;
        el("briefing").hidden = !m.briefing;
        const itens = Object.entries(m.briefing || {}).map(([campo, valor]) => {
            const item = document.createElement("li");
            item.textContent = campo + " · " + valor;
            return item;
        });
        el("briefing-itens").replaceChildren(...itens);
        el("mensagem-origem").textContent = [m.origem, m.aviso, m.uso ?
            m.uso.entrada + " tokens de entrada · " + m.uso.saida + " de saída · " + moeda(m.uso.custo_brl) : "",
            m.uso?.custo_projetado_brl != null
                ? "Projeção paga por rascunho: " + new Intl.NumberFormat("pt-BR", {
                    style: "currency", currency: "BRL", maximumFractionDigits: 7
                }).format(m.uso.custo_projetado_brl) : ""]
            .filter(Boolean).join(" · ");
    }
    el("gerar").hidden = !catalogo.genai || !dados.genai;
    el("gerar-ajuda").hidden = !catalogo.genai || dados.genai;
    el("gerar").disabled = false;
}

async function avaliar(gerar = false) {
    if (!catalogo || el("avaliar").disabled || !form.reportValidity()) return;
    if (gerar && (!catalogo.genai || (!catalogo.lote_operacional && !form.elements.genai.checked))) return;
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
        el("reserva").textContent = "";
        el("detalhe-lote").hidden = true;
        el("erro").textContent = e.message;
        el("erro").hidden = false;
    } finally {
        if (atual === versao) el("avaliar").disabled = false;
    }
}

form.addEventListener("submit", e => { e.preventDefault(); avaliar(); });
form.addEventListener("input", () => {
    ++versao;
    el("avaliar").disabled = !catalogo || !perfil.value;
    el("erro").hidden = true;
    el("gerar").disabled = true;
    el("area-mensagem").hidden = true;
    el("resultado-status").textContent = "Cenário alterado";
    el("resultado-status").classList.remove("positivo");
    el("acao").textContent = "A avaliar";
    el("motivo").textContent = catalogo?.lote_operacional ? "Consulte a decisão registrada para este perfil." :
        "Avalie novamente para atualizar a decisão.";
    for (const id of ["custo", "central", "conservador"]) el(id).textContent = "—";
    el("area-comparacao").hidden = true;
    el("custos").textContent = "";
    el("reserva").textContent = "";
    el("detalhe-lote").hidden = true;
    if (catalogo) perfis();
});
function ajustarCanal() {
    const canal = catalogo.canais.find(c => c.codigo === form.elements.canal.value);
    const usados = form.elements.usados;
    el("campo-usados").hidden = canal.limite == null;
    usados.disabled = canal.limite == null;
    usados.max = canal.limite ?? "";
}

function listarPerfis() {
    const termo = el("filtro-perfil").value.trim().toUpperCase();
    const anterior = perfil.value || (!termo && catalogo.perfil_inicial);
    const lista = catalogo.perfis.filter(p => p.codigo.includes(termo)).slice(0, 60);
    if (!termo && anterior && !lista.some(p => p.codigo === anterior)) {
        lista.unshift(catalogo.perfis.find(p => p.codigo === anterior));
        lista.pop();
    }
    perfil.replaceChildren(...lista.map(p => new Option(p.codigo + " · " + p.segmento, p.codigo)));
    if (lista.some(p => p.codigo === anterior)) perfil.value = anterior;
    if (lista.length === 0) perfil.add(new Option("Nenhum perfil encontrado", ""));
}

form.elements.canal.addEventListener("change", ajustarCanal);
el("filtro-perfil").addEventListener("input", listarPerfis);
el("gerar").addEventListener("click", () => avaliar(true));

api("/api/perfis").then(data => {
    catalogo = data;
    listarPerfis();
    el("busca-perfil").hidden = data.perfis.length <= 60;
    form.elements.canal.replaceChildren(...data.canais.map(c => new Option(c.nome, c.codigo)));
    ajustarCanal();
    form.elements.volume.max = data.volume_maximo;
    form.elements.orcamento.max = data.orcamento_maximo;
    form.elements.orcamento.value = data.orcamento_maximo;
    form.elements.resgate.value = data.resgate_padrao_pct ?? "";
    el("origem").textContent = data.lote_operacional ? "XGBoost · decisão do lote" :
        data.motor_compartilhado ? "XGBoost · simulação individual" :
        data.perfis[0].codigo.startsWith("DEMO-") ? "Demonstração · perfis fictícios" : "Scores locais do XGBoost";
    el("rotulo-limiar").textContent = data.motor_compartilhado ? "Limiar de oferta paga" : "Limiar de elegibilidade";
    if (data.motor_compartilhado) {
        el("rotulo-valor").textContent = data.lote_operacional ? "Saldo líquido no lote" : "Saldo conservador";
        el("campo-conservador").hidden = true;
    }
    if (data.lote_operacional) {
        el("controles-cenario").hidden = true;
        for (const campo of el("controles-cenario").querySelectorAll("input, select")) campo.disabled = true;
        el("titulo-resultado").textContent = "Decisão registrada";
        el("avaliar").textContent = "Consultar decisão";
    }
    el("horizonte").textContent = "60 dias · até " + data.horizonte;
    form.elements.genai.disabled = !data.genai;
    if (data.genai_simulada) {
        el("gerar").textContent = "Gerar rascunho simulado";
        el("rotulo-genai").textContent = "Demonstrar a GenAI simulada";
        el("gerar-ajuda").textContent = "Selecione a GenAI simulada no cenário e avalie novamente para gerar.";
    }
    el("genai-status").textContent = data.genai_simulada
        ? "Exemplos locais. Sem chamadas à API ou medição de tokens."
        : data.genai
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
