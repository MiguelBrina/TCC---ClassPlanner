const modalExclusao = document.getElementById("modal-exclusao");

const abrirExclusao = document.getElementById("abrir-exclusao");

const cancelarExclusao = document.getElementById("cancelar-exclusao");

const cancelarExclusaoSecundario = document.getElementById(
    "cancelar-exclusao-secundario"
);

const diasSelecionados = [];

const horarios = [];

const elementoDiasIniciais = document.getElementById("dias-iniciais");

const elementoHorariosIniciais = document.getElementById("horarios-iniciais");

const diasIniciais = elementoDiasIniciais
    ? JSON.parse(elementoDiasIniciais.textContent)
    : [];

const horariosIniciais = elementoHorariosIniciais
    ? JSON.parse(elementoHorariosIniciais.textContent)
    : [];


/* MODAL DE EXCLUSÃO */

function fecharModalExclusao() {

    if (modalExclusao) {
        modalExclusao.style.display = "none";
    }

}

function abrirModalExclusao() {

    if (modalExclusao) {
        modalExclusao.style.display = "block";
    }

}

if (modalExclusao) {

    // Reabre o modal caso tenha ocorrido um erro na confirmação.
    if (modalExclusao.dataset.temErros === "true") {
        abrirModalExclusao();
    }

}

if (abrirExclusao) {

    abrirExclusao.addEventListener("click", () => {
        abrirModalExclusao();
    });

}

if (cancelarExclusao) {

    cancelarExclusao.addEventListener("click", () => {
        fecharModalExclusao();
    });

}

if (cancelarExclusaoSecundario) {

    cancelarExclusaoSecundario.addEventListener("click", () => {
        fecharModalExclusao();
    });

}


/* DIAS DA SEMANA */

document.querySelectorAll(".dia").forEach(botao => {

    botao.addEventListener("click", () => {

        const dia = botao.dataset.dia;

        const index = diasSelecionados.indexOf(dia);

        if (index === -1) {

            diasSelecionados.push(dia);

            botao.classList.add("selecionado");

        } else {

            diasSelecionados.splice(index, 1);

            botao.classList.remove("selecionado");

        }

        atualizarCampoDias();

    });

});


function atualizarCampoDias() {

    const campoDias = document.getElementById("id_dias");

    if (campoDias) {

        campoDias.value = JSON.stringify(diasSelecionados);

    }

}


/* HORÁRIOS */

function renderizarHorarios() {

    const container = document.getElementById("horarios-container");

    if (!container) {
        return;
    }

    container.innerHTML = "";

    horarios.forEach((horario, index) => {

        const linha = document.createElement("div");

        linha.className = "horario";

        linha.innerHTML = `
            <input
                type="time"
                value="${horario.horario}"
                data-index="${index}"
            >

            <button
                type="button"
                data-remover="${index}"
                title="Remover horário"
            >
                ×
            </button>
        `;

        container.appendChild(linha);

    });

    atualizarCampoHorarios();

}


function atualizarCampoHorarios() {

    const campoHorarios = document.getElementById("id_horarios");

    if (campoHorarios) {

        campoHorarios.value = JSON.stringify(horarios);

    }

}


/* ADICIONAR HORÁRIO */

const botaoAdicionarHorario = document.getElementById("adicionar-horario");

if (botaoAdicionarHorario) {

    botaoAdicionarHorario.addEventListener("click", () => {

        horarios.push({
            horario: ""
        });

        renderizarHorarios();

    });

}


/* ALTERAR HORÁRIO */

const containerHorarios = document.getElementById("horarios-container");

if (containerHorarios) {

    containerHorarios.addEventListener("input", event => {

        const input = event.target;

        if (input.dataset.index === undefined) {
            return;
        }

        const index = Number(input.dataset.index);

        horarios[index].horario = input.value;

        atualizarCampoHorarios();

    });


    /* REMOVER HORÁRIO */

    containerHorarios.addEventListener("click", event => {

        const remover = event.target.dataset.remover;

        if (remover === undefined) {
            return;
        }

        horarios.splice(Number(remover), 1);

        renderizarHorarios();

    });

}


/* CARREGAR DIAS EXISTENTES */

diasIniciais.forEach(dia => {

    diasSelecionados.push(dia);

    const botao = document.querySelector(
        `.dia[data-dia="${dia}"]`
    );

    if (botao) {

        botao.classList.add("selecionado");

    }

});


/* CARREGAR HORÁRIOS EXISTENTES */

horariosIniciais.forEach(horario => {

    horarios.push({
        horario: horario.horario
    });

});


/* INICIALIZAÇÃO */

atualizarCampoDias();

renderizarHorarios();


/* ENVIO DO FORMULÁRIO */

const formularioConfiguracao = document.getElementById(
    "configuracao-form"
);

if (formularioConfiguracao) {

    formularioConfiguracao.addEventListener("submit", () => {

        atualizarCampoDias();

        atualizarCampoHorarios();

    });

}