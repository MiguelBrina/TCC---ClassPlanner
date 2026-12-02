from datetime import date
from decimal import Decimal
from unittest.mock import patch

from django.contrib.auth import get_user_model
from django.test import TestCase
from django.utils import timezone

from account.models import Professor
from core.forms import (
    AlunoForm,
    DisciplinaForm,
    MatricularDisciplinasForm,
    RegistroMatriculaForm,
)
from core.models import Aluno, Conteudo, Disciplina, Matricula, Mensalidade, Tema

User = get_user_model()


class TestesUnitariosFormularios(TestCase):
    """Testa regras isoladas dos formulários e propriedades dos modelos."""

    def setUp(self):
        self.usuario = User.objects.create_user(
            username="professor_unidade",
            email="unidade@example.com",
            password="SenhaForte#123",
        )
        self.professor = Professor.objects.get(usuario=self.usuario)
        self.disciplina = Disciplina.objects.create(
            professor=self.professor,
            nome="Piano",
            cor="#3b82f6",
        )
        self.aluno = Aluno.objects.create(
            professor=self.professor,
            nome_completo="Aluna Teste",
            telefone="11987654321",
        )

    def test_disciplina_form_aceita_cor_hexadecimal(self):
        form = DisciplinaForm(data={"nome": "Teoria", "cor": "#AABBCC"})

        self.assertTrue(form.is_valid(), form.errors)
        self.assertEqual(form.cleaned_data["cor"], "#aabbcc")

    def test_disciplina_form_rejeita_cor_invalida(self):
        form = DisciplinaForm(data={"nome": "Teoria", "cor": "azul"})

        self.assertFalse(form.is_valid())
        self.assertIn("cor", form.errors)

    def test_aluno_form_padroniza_telefone(self):
        form = AlunoForm(data={
            "nome_completo": "Novo Aluno",
            "telefone": "(11) 98765-4321",
        })

        self.assertTrue(form.is_valid(), form.errors)
        self.assertEqual(form.cleaned_data["telefone"], "(11) 98765-4321")

    def test_aluno_form_rejeita_telefone_invalido(self):
        form = AlunoForm(data={
            "nome_completo": "Novo Aluno",
            "telefone": "123",
        })

        self.assertFalse(form.is_valid())
        self.assertIn("telefone", form.errors)

    def test_matricula_form_filtra_disciplinas_de_outros_professores(self):
        outro_usuario = User.objects.create_user(
            username="outro_professor",
            email="outro@example.com",
            password="SenhaForte#123",
        )
        outro_professor = Professor.objects.get(usuario=outro_usuario)
        disciplina_alheia = Disciplina.objects.create(
            professor=outro_professor,
            nome="Flauta",
        )

        form = MatricularDisciplinasForm(
            data={
                "disciplinas": [self.disciplina.pk],
                "valor_mensal": "120.00",
                "data_inicio": "2026-12-01",
            },
            professor=self.professor,
            aluno=self.aluno,
        )

        ids_disponiveis = list(
            form.fields["disciplinas"].queryset.values_list("id", flat=True)
        )
        self.assertIn(self.disciplina.pk, ids_disponiveis)
        self.assertNotIn(disciplina_alheia.pk, ids_disponiveis)

    def test_registro_form_nao_permite_conteudo_de_tema_nao_selecionado(self):
        tema = Tema.objects.create(disciplina=self.disciplina, nome="Acordes")
        outro_tema = Tema.objects.create(disciplina=self.disciplina, nome="Ritmo")
        conteudo = Conteudo.objects.create(tema=outro_tema, nome="Compasso")

        form = RegistroMatriculaForm(
            data={
                "data": "2026-12-02",
                "observacao": "Aula de teste",
                "temas": [tema.pk],
                "conteudos": [conteudo.pk],
            },
            professor=self.professor,
            disciplina=self.disciplina,
        )

        self.assertFalse(form.is_valid())
        self.assertIn("conteudos", form.errors)

    def test_registro_form_rejeita_disciplina_de_outro_professor(self):
        outro_usuario = User.objects.create_user(
            username="professor_alheio",
            email="alheio@example.com",
            password="SenhaForte#123",
        )
        outro_professor = Professor.objects.get(usuario=outro_usuario)
        disciplina_alheia = Disciplina.objects.create(
            professor=outro_professor,
            nome="Canto",
        )

        form = RegistroMatriculaForm(
            data={"data": "2026-12-02", "observacao": "Teste"},
            professor=self.professor,
            disciplina=disciplina_alheia,
        )

        self.assertFalse(form.is_valid())

    def test_mensalidade_calcula_vencimento_no_ultimo_dia_do_mes(self):
        matricula = Matricula.objects.create(
            aluno=self.aluno,
            disciplina=self.disciplina,
            data_inicio=date(2026, 1, 1),
            valor_mensal=Decimal("100.00"),
        )
        mensalidade = Mensalidade.objects.create(
            matricula=matricula,
            competencia=date(2026, 2, 1),
            valor=Decimal("100.00"),
        )

        self.assertEqual(mensalidade.vencimento, date(2026, 2, 28))

    def test_mensalidade_paga_tem_status_pago(self):
        matricula = Matricula.objects.create(
            aluno=self.aluno,
            disciplina=self.disciplina,
            data_inicio=date(2026, 1, 1),
            valor_mensal=Decimal("100.00"),
        )
        mensalidade = Mensalidade.objects.create(
            matricula=matricula,
            competencia=date(2026, 12, 1),
            valor=Decimal("100.00"),
            pago_em=timezone.now(),
        )

        self.assertEqual(mensalidade.status, "pago")
        self.assertEqual(mensalidade.status_display, "Pago")

    def test_mensalidade_sem_pagamento_e_classificada_conforme_vencimento(self):
        matricula = Matricula.objects.create(
            aluno=self.aluno,
            disciplina=self.disciplina,
            data_inicio=date(2026, 1, 1),
            valor_mensal=Decimal("100.00"),
        )
        mensalidade = Mensalidade.objects.create(
            matricula=matricula,
            competencia=date(2026, 12, 1),
            valor=Decimal("100.00"),
        )

        # A competência futura/atual ainda não venceu em 02/12/2026.
        with patch("core.models.timezone.localdate", return_value=date(2026, 12, 2)):
            self.assertEqual(mensalidade.status, "pendente")

        with patch("core.models.timezone.localdate", return_value=date(2027, 1, 1)):
            self.assertEqual(mensalidade.status, "atrasado")
