from datetime import date
from decimal import Decimal

from django.contrib.auth import get_user_model
from django.db import IntegrityError, transaction
from django.test import TestCase

from account.models import Professor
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


class TestesIntegridadeBanco(TestCase):
    """Testa relacionamentos, unicidade e consistência dos dados."""

    def setUp(self):
        self.usuario = User.objects.create_user(
            username="professor_integridade",
            email="integridade@example.com",
            password="SenhaForte#123",
        )
        self.professor = Professor.objects.get(usuario=self.usuario)
        self.disciplina = Disciplina.objects.create(
            professor=self.professor,
            nome="Violão",
            cor="#3b82f6",
        )
        self.aluno = Aluno.objects.create(
            professor=self.professor,
            nome_completo="Aluno Teste",
            telefone="11999999999",
        )
        self.matricula = Matricula.objects.create(
            aluno=self.aluno,
            disciplina=self.disciplina,
            data_inicio=date(2026, 1, 10),
            valor_mensal=Decimal("150.00"),
        )

    def test_matricula_deve_apontar_para_aluno_e_disciplina_corretos(self):
        matricula = Matricula.objects.select_related(
            "aluno", "disciplina"
        ).get(pk=self.matricula.pk)

        self.assertEqual(matricula.aluno, self.aluno)
        self.assertEqual(matricula.disciplina, self.disciplina)

    def test_nao_permite_duas_matriculas_do_mesmo_aluno_na_mesma_disciplina(self):
        with self.assertRaises(IntegrityError):
            with transaction.atomic():
                Matricula.objects.create(
                    aluno=self.aluno,
                    disciplina=self.disciplina,
                    data_inicio=date(2026, 2, 1),
                    valor_mensal=Decimal("150.00"),
                )

    def test_nao_permite_disciplina_duplicada_para_o_mesmo_professor(self):
        with self.assertRaises(IntegrityError):
            with transaction.atomic():
                Disciplina.objects.create(
                    professor=self.professor,
                    nome="Violão",
                    cor="#ffffff",
                )

    def test_nao_permite_tema_duplicado_na_mesma_disciplina(self):
        Tema.objects.create(disciplina=self.disciplina, nome="Acordes")

        with self.assertRaises(IntegrityError):
            with transaction.atomic():
                Tema.objects.create(
                    disciplina=self.disciplina,
                    nome="Acordes",
                )

    def test_nao_permite_mensalidade_duplicada_na_mesma_competencia(self):
        Mensalidade.objects.create(
            matricula=self.matricula,
            competencia=date(2026, 12, 1),
            valor=Decimal("150.00"),
        )

        with self.assertRaises(IntegrityError):
            with transaction.atomic():
                Mensalidade.objects.create(
                    matricula=self.matricula,
                    competencia=date(2026, 12, 1),
                    valor=Decimal("170.00"),
                )

    def test_diario_de_bordo_e_unico_por_matricula(self):
        DiarioDeBordo.objects.create(matricula=self.matricula)

        with self.assertRaises(IntegrityError):
            with transaction.atomic():
                DiarioDeBordo.objects.create(matricula=self.matricula)

    def test_exclusao_do_aluno_remove_matricula_e_dados_dependentes(self):
        diario = DiarioDeBordo.objects.create(matricula=self.matricula)
        mensalidade = Mensalidade.objects.create(
            matricula=self.matricula,
            competencia=date(2026, 12, 1),
            valor=Decimal("150.00"),
        )

        self.aluno.delete()

        self.assertFalse(Matricula.objects.filter(pk=self.matricula.pk).exists())
        self.assertFalse(DiarioDeBordo.objects.filter(pk=diario.pk).exists())
        self.assertFalse(Mensalidade.objects.filter(pk=mensalidade.pk).exists())

    def test_conteudo_permanece_vinculado_ao_tema_e_disciplina(self):
        tema = Tema.objects.create(
            disciplina=self.disciplina,
            nome="Escalas",
        )
        conteudo = Conteudo.objects.create(
            tema=tema,
            nome="Escala maior",
        )

        conteudo_recarregado = Conteudo.objects.select_related(
            "tema__disciplina"
        ).get(pk=conteudo.pk)

        self.assertEqual(conteudo_recarregado.tema, tema)
        self.assertEqual(conteudo_recarregado.tema.disciplina, self.disciplina)
