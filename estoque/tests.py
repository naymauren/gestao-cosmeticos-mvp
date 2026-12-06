from datetime import date, timedelta
from decimal import Decimal
from django.test import TestCase
from django.urls import reverse
from .models import Cosmetico, Venda


class EstoqueMVPTests(TestCase):
    def setUp(self):
        self.produto = Cosmetico.objects.create(
            nome='Protetor Solar FPS 50',
            marca='Natura',
            preco_custo=Decimal('32.00'),
            preco_venda=Decimal('54.90'),
            quantidade_estoque=5,
            data_validade=date.today() + timedelta(days=15),
        )

    def test_baixa_automatica_e_calculo_lucro(self):
        venda = Venda.objects.create(cosmetico=self.produto, quantidade=2)
        self.produto.refresh_from_db()
        self.assertEqual(self.produto.quantidade_estoque, 3)
        self.assertEqual(venda.valor_total, Decimal('109.80'))
        self.assertEqual(venda.lucro_estimado, Decimal('45.80'))

    def test_validade_nos_cards_e_formatacao_resultados(self):
        Venda.objects.create(cosmetico=self.produto, quantidade=1)
        resp_painel = self.client.get(reverse('painel_inicial'))
        self.assertContains(resp_painel, self.produto.data_validade.strftime('%d/%m/%Y'))

        resp_res = self.client.get(reverse('alertas_gerais'))
        self.assertContains(resp_res, '54,90')
        self.assertContains(resp_res, '22,90')

    def test_entrada_estoque_mobile(self):
        resp = self.client.post(reverse('entrada_estoque'), {
            'acao': 'repor',
            'cosmetico_id': self.produto.id,
            'quantidade': 4,
        })
        self.assertEqual(resp.status_code, 302)
        self.produto.refresh_from_db()
        self.assertEqual(self.produto.quantidade_estoque, 9)
