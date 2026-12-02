
import json
from datetime import date
from decimal import Decimal

from django.contrib.auth import get_user_model
from django.test import TestCase
from django.urls import reverse

from account.models import Professor, DisponibilidadeProfessor
from core.models import (
    Aluno,
    Conteudo,
    DiarioDeBordo,
    Disciplina,
    Matricula,
    Mensalidade,
    Registro,
    Tema,
)

User = get_user_model()


class FluxoCompletoClassPlannerTest(TestCase):
    """
    Teste E2E em nível HTTP usando o cliente de testes do Django.
    Percorre o fluxo principal sem navegador real.
    """

    def setUp(self):
        self.usuario = User.objects.create_user(
            username="professor_e2e",
            email="e2e@example.com",
            password="SenhaForte#123",
        )

        # O signal já criou o Professor.
        self.professor = Professor.objects.get(usuario=self.usuario)

        self.client.force_login(self.usuario)

    def test_fluxo_principal_do_classplanner(self):
        # 1. Primeiro acesso: configurar agenda e concluir configuração inicial.
        resposta = self.client.get(reverse("pos_login"))
        self.assertEqual(resposta.status_code, 302)
        self.assertEqual(resposta.url, reverse("configuracao_inicial"))

        resposta = self.client.post(
            reverse("configuracao_inicial"),
            {
                "nome_exibicao": "Professor E2E",
                "dias": json.dumps(["segunda", "quarta"]),
                "horarios": json.dumps([
                    {"horario": "09:00"},
                    {"horario": "10:00"},
                ]),
            },
        )
        self.assertEqual(resposta.status_code, 302)
        self.assertEqual(resposta.url, reverse("painel"))

        self.professor.refresh_from_db()
        self.assertTrue(self.professor.agenda_configurada)
        self.assertEqual(
            DisponibilidadeProfessor.objects.filter(
                professor=self.professor
            ).count(),
            4,
        )

        # 2. Criar disciplina.
        resposta = self.client.post(
            reverse("lista_disciplinas"),
            {"nome": "Violão", "cor": "#3b82f6"},
        )
        self.assertEqual(resposta.status_code, 302)

        disciplina = Disciplina.objects.get(
            professor=self.professor,
            nome="Violão",
        )

        # 3. Criar tema e conteúdo da disciplina.
        resposta = self.client.post(
            reverse("lista_temas", args=[disciplina.pk]),
            {"nome": "Acordes"},
        )
        self.assertEqual(resposta.status_code, 302)

        tema = Tema.objects.get(disciplina=disciplina, nome="Acordes")

        resposta = self.client.post(
            reverse("lista_conteudos", args=[tema.pk]),
            {"nome": "Acordes maiores"},
        )
        self.assertEqual(resposta.status_code, 302)

        conteudo = Conteudo.objects.get(
            tema=tema,
            nome="Acordes maiores",
        )

        # 4. Cadastrar aluno.
        resposta = self.client.post(
            reverse("cadastrar_aluno"),
            {
                "nome_completo": "Aluno Fluxo Completo",
                "telefone": "11987654321",
            },
        )
        self.assertEqual(resposta.status_code, 302)

        aluno = Aluno.objects.get(
            professor=self.professor,
            nome_completo="Aluno Fluxo Completo",
        )

        # 5. Matricular aluno na disciplina; o sistema deve criar o diário.
        resposta = self.client.post(
            reverse("matricular_aluno", args=[aluno.pk]),
            {
                "disciplinas": [disciplina.pk],
                "data_inicio": "2026-12-02",
                "valor_mensal": "180.00",
            },
        )
        self.assertEqual(resposta.status_code, 302)

        matricula = Matricula.objects.get(
            aluno=aluno,
            disciplina=disciplina,
        )
        diario = DiarioDeBordo.objects.get(matricula=matricula)

        self.assertEqual(matricula.valor_mensal, Decimal("180.00"))

        # 6. Registrar acompanhamento pedagógico.
        resposta = self.client.post(
            reverse("diario_aluno", args=[aluno.pk, matricula.pk]),
            {
                "data": "2026-12-02",
                "observacao": "Aluno desenvolveu os acordes maiores.",
                "temas": [tema.pk],
                "conteudos": [conteudo.pk],
            },
        )
        self.assertEqual(resposta.status_code, 302)

        registro = Registro.objects.get(diario=diario)
        self.assertEqual(
            registro.observacao,
            "Aluno desenvolveu os acordes maiores.",
        )
        self.assertIn(tema, registro.temas.all())
        self.assertIn(conteudo, registro.conteudos.all())

        # 7. Abrir financeiro, gerar mensalidade(s) e conferir persistência.
        url_financeiro = reverse(
            "financeiro_matricula",
            args=[aluno.pk, matricula.pk],
        )

        resposta = self.client.post(
            url_financeiro,
            {
                "acao": "salvar_valor",
                "valor_mensal": "180.00",
                "quantidade_parcelas": "2",
                "mes": "2026-12",
            },
        )
        self.assertEqual(resposta.status_code, 302)

        mensalidade = Mensalidade.objects.get(
            matricula=matricula,
            competencia=date(2026, 12, 1),
        )

        self.assertEqual(mensalidade.valor, Decimal("180.00"))
        self.assertEqual(
            Mensalidade.objects.filter(matricula=matricula).count(),
            2,
        )

        # 8. Confirmar pagamento e verificar alteração do estado.
        resposta = self.client.post(
            url_financeiro,
            {
                "acao": "confirmar_pagamento",
                "mensalidade_id": mensalidade.pk,
                "mes": "2026-12",
            },
        )
        self.assertEqual(resposta.status_code, 302)

        mensalidade.refresh_from_db()
        self.assertIsNotNone(mensalidade.pago_em)
        self.assertEqual(mensalidade.status, "pago")

        # 9. Emitir recibo PDF e verificar resposta.
        resposta = self.client.get(
            reverse("recibo_mensalidade_pdf", args=[mensalidade.pk])
        )
        self.assertEqual(resposta.status_code, 200)
        self.assertEqual(resposta["Content-Type"], "application/pdf")
        self.assertTrue(resposta.content.startswith(b"%PDF"))

        # 10. Consultar as páginas principais e encerrar sessão.
        self.assertEqual(
            self.client.get(
                reverse("detalhe_aluno", args=[aluno.pk])
            ).status_code,
            200,
        )

        self.assertEqual(
            self.client.get(url_financeiro).status_code,
            200,
        )

        resposta = self.client.post(reverse("logout"))
        self.assertEqual(resposta.status_code, 302)
        self.assertNotIn("_auth_user_id", self.client.session)
