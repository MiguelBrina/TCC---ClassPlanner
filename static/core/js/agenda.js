
/*
 * Controla os campos de aluno e disciplina da agenda.
 *
 * Cada horário possui um campo de aluno e um campo de disciplina.
 * As disciplinas são filtradas conforme as matrículas do aluno.
 */

// Recupera todos os campos de seleção de aluno.
const camposAluno = document.querySelectorAll(".campo-aluno");

// Percorre cada campo de aluno.
camposAluno.forEach((campoAluno) => {

    // Identifica o bloco de horário.
    const bloco = campoAluno.dataset.bloco;

    // Localiza o campo de disciplina correspondente.
    const campoDisciplina = document.querySelector(
        `.campo-disciplina[data-bloco="${bloco}"]`
    );

    // Ignora o bloco caso não exista campo de disciplina.
    if (!campoDisciplina) {
        return;
    }

    // Guarda a opção inicial de seleção vazia.
    const opcaoVazia = campoDisciplina.options[0].cloneNode(true);

    // Guarda todas as disciplinas originais.
    const disciplinasOriginais = Array.from(
        campoDisciplina.options
    )
        .slice(1)
        .map((opcao) => opcao.cloneNode(true));

    /*
     * Atualiza as disciplinas disponíveis.
     *
     * limparSelecao:
     * - false: preserva a disciplina ao carregar a página.
     * - true: limpa a disciplina quando o aluno é alterado.
     */
    function atualizarDisciplinas(limparSelecao = false) {

        // Recupera o aluno selecionado.
        const alunoSelecionado = campoAluno.value;

        // Guarda a disciplina atualmente selecionada.
        const disciplinaAtual = limparSelecao
            ? ""
            : campoDisciplina.value;

        // Recupera somente as disciplinas do aluno.
        const disciplinasDoAluno = disciplinasOriginais.filter(
            (opcao) => opcao.dataset.aluno === alunoSelecionado
        );

        // Limpa as opções anteriores.
        campoDisciplina.replaceChildren(
            opcaoVazia.cloneNode(true)
        );

        // Adiciona somente as disciplinas do aluno selecionado.
        disciplinasDoAluno.forEach((opcao) => {
            campoDisciplina.appendChild(opcao.cloneNode(true));
        });

        // Verifica se a disciplina anterior continua disponível.
        const disciplinaValida = disciplinasDoAluno.some(
            (opcao) => opcao.value === disciplinaAtual
        );

        // Preserva a disciplina somente se ela continuar válida.
        campoDisciplina.value = disciplinaValida
            ? disciplinaAtual
            : "";

        // Desativa o campo se não houver aluno ou disciplina.
        campoDisciplina.disabled = (
            !alunoSelecionado ||
            disciplinasDoAluno.length === 0
        );
    }

    // Atualiza a lista quando o aluno é alterado.
    campoAluno.addEventListener("change", () => {
        atualizarDisciplinas(true);
    });

    // Inicializa os campos ao carregar a página.
    atualizarDisciplinas();

});
