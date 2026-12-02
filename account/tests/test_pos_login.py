
import pytest
from django.contrib.auth import get_user_model
from django.urls import reverse

from account.models import Professor

User = get_user_model()
pytestmark = pytest.mark.django_db


def test_pos_login_encaminha_professor_sem_agenda_para_configuracao(client):
    usuario = User.objects.create_user(
        username="sem_agenda",
        email="sem.agenda@example.com",
        password="SenhaForte#123",
    )

    # O Professor já foi criado automaticamente pelo signal.
    professor = Professor.objects.get(usuario=usuario)

    client.force_login(usuario)

    resposta = client.get(reverse("pos_login"))

    assert resposta.status_code == 302
    assert resposta.url == reverse("configuracao_inicial")


def test_pos_login_encaminha_professor_configurado_para_painel(client):
    usuario = User.objects.create_user(
        username="com_agenda",
        email="com.agenda@example.com",
        password="SenhaForte#123",
    )

    # Recupera o Professor criado automaticamente.
    professor = Professor.objects.get(usuario=usuario)

    professor.nome_exibicao = "Professor Configurado"
    professor.agenda_configurada = True
    professor.save(update_fields=["nome_exibicao", "agenda_configurada"])

    client.force_login(usuario)

    resposta = client.get(reverse("pos_login"))

    assert resposta.status_code == 302
    assert resposta.url == reverse("painel")
