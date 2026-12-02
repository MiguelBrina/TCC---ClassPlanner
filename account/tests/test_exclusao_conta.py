
import pytest
from django.contrib.auth import get_user_model
from django.urls import reverse

from account.models import Professor

User = get_user_model()
pytestmark = pytest.mark.django_db


def criar_professor(email, nome="Professor para Excluir", configurado=True):
    usuario = User.objects.create_user(
        username=email,
        email=email,
        password="SenhaForte#123",
    )

    # Recupera o Professor criado pelo signal.
    professor = Professor.objects.get(usuario=usuario)

    # Configura os dados necessários para cada teste.
    professor.nome_exibicao = nome
    professor.agenda_configurada = configurado
    professor.save(update_fields=["nome_exibicao", "agenda_configurada"])

    return usuario


def test_exclusao_bloqueia_conta_que_nao_concluiu_primeiro_acesso(client):
    usuario = criar_professor(
        "nao.configurado@example.com",
        nome="",
        configurado=False,
    )
    client.force_login(usuario)

    resposta = client.post(
        reverse("excluir_conta"),
        {"nome_exibicao": ""},
    )

    assert resposta.status_code == 302
    assert resposta.url == reverse("configuracao_inicial")
    assert User.objects.filter(pk=usuario.pk).exists()


def test_nome_incorreto_nao_exclui_conta(client):
    usuario = criar_professor("nome.incorreto@example.com")
    client.force_login(usuario)

    resposta = client.post(
        reverse("excluir_conta"),
        {"nome_exibicao": "Nome Errado"},
    )

    assert resposta.status_code == 200
    assert User.objects.filter(pk=usuario.pk).exists()
    assert resposta.context["form_exclusao"].errors


def test_confirmacao_correta_exclui_conta_e_encerra_sessao(client):
    usuario = criar_professor("confirmacao.correta@example.com")
    usuario_id = usuario.pk
    client.force_login(usuario)

    resposta = client.post(
        reverse("excluir_conta"),
        {"nome_exibicao": "Professor para Excluir"},
    )

    assert resposta.status_code == 302
    assert resposta.url == reverse("index")
    assert not User.objects.filter(pk=usuario_id).exists()
    assert "_auth_user_id" not in client.session
