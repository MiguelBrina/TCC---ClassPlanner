
import pytest
from django.contrib.auth import get_user_model
from django.urls import reverse

from account.models import Professor

User = get_user_model()
pytestmark = pytest.mark.django_db


def criar_professor_configurado(email="configuracoes@example.com"):
    usuario = User.objects.create_user(
        username=email,
        email=email,
        password="SenhaForte#123",
    )

    # O signal já cria o Professor automaticamente.
    professor = Professor.objects.get(usuario=usuario)

    # Atualiza os dados do Professor existente.
    professor.nome_exibicao = "Professor das Configurações"
    professor.agenda_configurada = True
    professor.save(update_fields=["nome_exibicao", "agenda_configurada"])

    return usuario, professor


def test_configuracoes_exibe_email_da_conta(client):
    usuario, professor = criar_professor_configurado()
    client.force_login(usuario)

    resposta = client.get(reverse("configuracoes"))

    assert resposta.status_code == 200
    assert resposta.context["email_usuario"] == usuario.email
    assert b"configuracoes@example.com" in resposta.content


def test_configuracoes_redireciona_perfil_incompleto_para_primeiro_acesso(client):
    usuario = User.objects.create_user(
        username="incompleto",
        email="incompleto@example.com",
        password="SenhaForte#123",
    )

    # Recupera o Professor criado automaticamente.
    professor = Professor.objects.get(usuario=usuario)
    professor.nome_exibicao = ""
    professor.agenda_configurada = False
    professor.save(update_fields=["nome_exibicao", "agenda_configurada"])

    client.force_login(usuario)

    resposta = client.get(reverse("configuracoes"))

    assert resposta.status_code == 302
    assert resposta.url == reverse("configuracao_inicial")


def test_configuracoes_disponibiliza_formulario_de_exclusao_para_perfil_completo(client):
    usuario, professor = criar_professor_configurado(
        "exclusao.form@example.com"
    )
    client.force_login(usuario)

    resposta = client.get(reverse("configuracoes"))

    assert resposta.status_code == 200
    assert "form_exclusao" in resposta.context
    assert resposta.context["form_exclusao"].is_bound is False
