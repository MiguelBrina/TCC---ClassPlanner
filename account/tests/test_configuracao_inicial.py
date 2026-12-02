import json

import pytest
from allauth.socialaccount.models import SocialAccount
from django.contrib.auth import get_user_model
from django.urls import reverse

from account.models import Professor, DisponibilidadeProfessor

User = get_user_model()
pytestmark = pytest.mark.django_db


def criar_usuario(nome="", email="primeiro.acesso@example.com"):
    usuario = User.objects.create_user(
        username=email,
        email=email,
        password="SenhaForte#123",
        first_name=nome,
    )
    Professor.objects.get_or_create(usuario=usuario)
    return usuario


def dados_agenda(nome="Professor Teste"):
    return {
        "nome_exibicao": nome,
        "dias": json.dumps(["segunda", "quarta"]),
        "horarios": json.dumps([
            {"horario": "09:00"},
            {"horario": "10:00"},
        ]),
    }


def test_configuracao_inicial_exige_login(client):
    resposta = client.get(reverse("configuracao_inicial"))

    assert resposta.status_code == 302
    assert reverse("login") in resposta.url


def test_primeiro_acesso_preenche_nome_com_nome_do_cadastro(client):
    usuario = criar_usuario(nome="Nome Completo do Cadastro")
    client.force_login(usuario)

    resposta = client.get(reverse("configuracao_inicial"))

    assert resposta.status_code == 200
    assert resposta.context["form"].initial["nome_exibicao"] == "Nome Completo do Cadastro"


def test_primeiro_acesso_usa_nome_da_conta_google_quando_nao_ha_nome_local(client):
    usuario = criar_usuario(nome="", email="google.nome@example.com")
    SocialAccount.objects.create(
        user=usuario,
        provider="google",
        uid="google-user-123",
        extra_data={"name": "Nome da Conta Google"},
    )
    client.force_login(usuario)

    resposta = client.get(reverse("configuracao_inicial"))

    assert resposta.status_code == 200
    assert resposta.context["form"].initial["nome_exibicao"] == "Nome da Conta Google"


def test_configuracao_inicial_rejeita_nome_vazio(client):
    usuario = criar_usuario(nome="Nome do Cadastro")
    client.force_login(usuario)

    resposta = client.post(
        reverse("configuracao_inicial"),
        dados_agenda(nome=""),
    )

    usuario.professor.refresh_from_db()
    assert resposta.status_code == 200
    assert "nome_exibicao" in resposta.context["form"].errors
    assert usuario.professor.agenda_configurada is False
    assert usuario.professor.nome_exibicao == ""
    assert DisponibilidadeProfessor.objects.filter(professor=usuario.professor).count() == 0


def test_configuracao_inicial_salva_nome_e_horarios_selecionados(client):
    usuario = criar_usuario(nome="Nome do Cadastro")
    client.force_login(usuario)

    resposta = client.post(
        reverse("configuracao_inicial"),
        dados_agenda(nome="Professor Configurado"),
    )

    usuario.professor.refresh_from_db()
    assert resposta.status_code == 302
    assert resposta.url == reverse("painel")
    assert usuario.professor.nome_exibicao == "Professor Configurado"
    assert usuario.professor.agenda_configurada is True
    assert DisponibilidadeProfessor.objects.filter(professor=usuario.professor).count() == 4
