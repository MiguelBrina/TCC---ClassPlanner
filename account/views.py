# Encerra a sessão do usuário.
from django.contrib.auth import logout

# Restringe as páginas aos usuários autenticados.
from django.contrib.auth.decorators import login_required

# Permite executar alterações como uma única operação.
from django.db import transaction

# Funções para redirecionar e renderizar páginas.
from django.shortcuts import redirect, render

# Restringe a exclusão ao método POST.
from django.views.decorators.http import require_POST

# Formulários utilizados nesta área.
from .forms import (
    ConfiguracaoAgendaForm,
    ExclusaoContaForm,
)

# Modelos relacionados ao professor e à agenda.
from .models import (
    Professor,
    AgendaProfessor,
    DisponibilidadeProfessor,
)


# Converte os nomes dos dias para os números utilizados pelo Django.
NUMEROS_DIAS = {
    "segunda": 0,
    "terca": 1,
    "quarta": 2,
    "quinta": 3,
    "sexta": 4,
    "sabado": 5,
    "domingo": 6,
}


# Recupera ou cria a agenda principal do professor.
def obter_agenda_principal(professor):
    agenda, _ = AgendaProfessor.objects.get_or_create(
        professor=professor,
        nome="Agenda principal",
    )

    return agenda


# Busca um nome para preencher automaticamente o primeiro formulário.
def obter_nome_inicial(usuario):

    # Primeiro tenta recuperar o nome completo do cadastro.
    nome = usuario.get_full_name().strip()

    if nome:
        return nome

    # Depois tenta usar o primeiro e o último nome.
    primeiro_nome = getattr(usuario, "first_name", "") or ""
    sobrenome = getattr(usuario, "last_name", "") or ""

    nome = f"{primeiro_nome} {sobrenome}".strip()

    if nome:
        return nome

    # Se for uma conta Google, tenta recuperar o nome dos dados sociais.
    try:
        from allauth.socialaccount.models import SocialAccount

        conta_google = SocialAccount.objects.filter(
            user=usuario,
            provider="google",
        ).first()

        if conta_google:
            dados = conta_google.extra_data or {}

            nome_google = (
                dados.get("name")
                or dados.get("given_name")
                or ""
            )

            if nome_google.strip():
                return nome_google.strip()

    except ImportError:
        pass

    # Se não houver nome disponível, o campo ficará vazio
    # e o professor precisará preenchê-lo.
    return ""


# Atualiza os horários da agenda sem recriar os que continuam iguais.
def salvar_disponibilidades(professor, agenda, dias, horarios):

    horarios_desejados = set()

    for nome_dia in dias:
        numero_dia = NUMEROS_DIAS[nome_dia]

        for horario in horarios:
            horarios_desejados.add(
                (numero_dia, horario["horario"])
            )

    disponibilidades_atuais = DisponibilidadeProfessor.objects.filter(
        professor=professor,
        agenda=agenda,
    )

    horarios_atuais = {}

    for disponibilidade in disponibilidades_atuais:
        chave = (
            disponibilidade.dia_semana,
            disponibilidade.horario.strftime("%H:%M"),
        )

        horarios_atuais[chave] = disponibilidade

    # Remove somente os horários que deixaram de ser selecionados.
    for chave, disponibilidade in horarios_atuais.items():
        if chave not in horarios_desejados:
            disponibilidade.delete()

    # Cria somente os horários que ainda não existem.
    for numero_dia, horario in horarios_desejados:
        chave = (numero_dia, horario)

        if chave not in horarios_atuais:
            DisponibilidadeProfessor.objects.create(
                professor=professor,
                agenda=agenda,
                dia_semana=numero_dia,
                horario=horario,
            )


# Configuração inicial realizada no primeiro acesso.
@login_required
def configuracao_inicial(request):

    professor, _ = Professor.objects.get_or_create(
        usuario=request.user
    )

    # Só libera o painel se a configuração estiver completa.
    if (
        professor.agenda_configurada
        and professor.nome_exibicao.strip()
    ):
        return redirect("painel")

    agenda = obter_agenda_principal(professor)

    if request.method == "POST":

        form = ConfiguracaoAgendaForm(request.POST)

        if form.is_valid():

            with transaction.atomic():

                # Salva o nome obrigatório.
                professor.nome_exibicao = (
                    form.cleaned_data["nome_exibicao"]
                )

                salvar_disponibilidades(
                    professor,
                    agenda,
                    form.cleaned_data["dias"],
                    form.cleaned_data["horarios"],
                )

                professor.agenda_configurada = True
                professor.save()

            return redirect("painel")

    else:

        # Sugere o nome do cadastro ou da conta Google.
        nome_sugerido = (
            professor.nome_exibicao.strip()
            or obter_nome_inicial(request.user)
        )

        form = ConfiguracaoAgendaForm(
            initial={
                "nome_exibicao": nome_sugerido,
                "dias": [],
                "horarios": [],
            }
        )

    return render(
        request,
        "account/configuracao_inicial.html",
        {
            "form": form,
        },
    )


# Decide para onde o usuário deve ir depois do login.
@login_required
def pos_login(request):

    professor, _ = Professor.objects.get_or_create(
        usuario=request.user
    )

    # Nome vazio também impede a entrada no painel.
    if (
        not professor.agenda_configurada
        or not professor.nome_exibicao.strip()
    ):
        return redirect("configuracao_inicial")

    return redirect("painel")


# Página de configurações da conta e da agenda.
@login_required
def configuracoes(request):

    professor, _ = Professor.objects.get_or_create(
        usuario=request.user
    )

    # Impede acesso às configurações completas antes do primeiro cadastro.
    if (
        not professor.agenda_configurada
        or not professor.nome_exibicao.strip()
    ):
        return redirect("configuracao_inicial")

    agenda = obter_agenda_principal(professor)

    disponibilidades = (
        DisponibilidadeProfessor.objects.filter(
            professor=professor,
            agenda=agenda,
        ).order_by("dia_semana", "horario")
    )

    dias = sorted(
        set(
            disponibilidade.dia_semana
            for disponibilidade in disponibilidades
        )
    )

    horarios = sorted(
        set(
            disponibilidade.horario
            for disponibilidade in disponibilidades
        )
    )

    if request.method == "POST":

        form = ConfiguracaoAgendaForm(request.POST)

        if form.is_valid():

            with transaction.atomic():

                professor.nome_exibicao = (
                    form.cleaned_data["nome_exibicao"]
                )

                professor.save(
                    update_fields=["nome_exibicao"]
                )

                salvar_disponibilidades(
                    professor,
                    agenda,
                    form.cleaned_data["dias"],
                    form.cleaned_data["horarios"],
                )

            return redirect("configuracoes")

    else:

        nomes_dias = {
            0: "segunda",
            1: "terca",
            2: "quarta",
            3: "quinta",
            4: "sexta",
            5: "sabado",
            6: "domingo",
        }

        dias_iniciais = [
            nomes_dias[dia]
            for dia in dias
        ]

        horarios_iniciais = [
            {
                "horario": horario.strftime("%H:%M")
            }
            for horario in horarios
        ]

        form = ConfiguracaoAgendaForm(
            initial={
                "nome_exibicao": professor.nome_exibicao,
                "dias": dias_iniciais,
                "horarios": horarios_iniciais,
            }
        )

    form_exclusao = ExclusaoContaForm(
        professor=professor
    )

    return render(
        request,
        "account/configuracoes.html",
        {
            "form": form,
            "professor": professor,
            "form_exclusao": form_exclusao,

            # E-mail da conta autenticada.
            "email_usuario": request.user.email,
        },
    )


# Permite que o professor exclua sua própria conta.
@login_required
@require_POST
def excluir_conta(request):

    professor, _ = Professor.objects.get_or_create(
        usuario=request.user
    )

    # Proteção no servidor: não permite excluir antes da configuração.
    if (
        not professor.agenda_configurada
        or not professor.nome_exibicao.strip()
    ):
        return redirect("configuracao_inicial")

    form = ExclusaoContaForm(
        request.POST,
        professor=professor,
    )

    if form.is_valid():

        usuario = request.user

        logout(request)

        usuario.delete()

        return redirect("index")

    agenda = obter_agenda_principal(professor)

    disponibilidades = (
        DisponibilidadeProfessor.objects.filter(
            professor=professor,
            agenda=agenda,
        ).order_by("dia_semana", "horario")
    )

    nomes_dias = {
        0: "segunda",
        1: "terca",
        2: "quarta",
        3: "quinta",
        4: "sexta",
        5: "sabado",
        6: "domingo",
    }

    dias_iniciais = [
        nomes_dias[item.dia_semana]
        for item in disponibilidades
    ]

    horarios_iniciais = [
        {
            "horario": item.horario.strftime("%H:%M")
        }
        for item in disponibilidades
    ]

    form_configuracao = ConfiguracaoAgendaForm(
        initial={
            "nome_exibicao": professor.nome_exibicao,
            "dias": dias_iniciais,
            "horarios": horarios_iniciais,
        }
    )

    return render(
        request,
        "account/configuracoes.html",
        {
            "form": form_configuracao,
            "professor": professor,
            "form_exclusao": form,
            "email_usuario": request.user.email,
        },
    )