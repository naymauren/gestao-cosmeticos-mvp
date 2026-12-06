from datetime import date, timedelta
from decimal import Decimal
from django.db.models import Sum
from django.shortcuts import get_object_or_404, redirect, render
from .models import Cosmetico, Encomenda, Venda


def painel_inicial(request):
    produtos = Cosmetico.objects.all()
    em_alerta = sum(1 for p in produtos if p.dias_para_vencer() <= 30)
    return render(request, 'estoque/painel.html', {
        'produtos': produtos,
        'em_alerta': em_alerta,
    })


def entrada_estoque(request):
    produtos = Cosmetico.objects.all()
    erro = None
    if request.method == 'POST':
        acao = request.POST.get('acao', 'repor')
        try:
            if acao == 'repor':
                produto = get_object_or_404(Cosmetico, pk=request.POST.get('cosmetico_id'))
                qtd = int(request.POST.get('quantidade', 0))
                if qtd <= 0:
                    raise ValueError('A quantidade deve ser maior que zero.')
                produto.quantidade_estoque += qtd
                produto.save(update_fields=['quantidade_estoque'])
            else:
                nome = request.POST.get('nome', '').strip()
                marca = request.POST.get('marca', 'Natura').strip() or 'Natura'
                preco_custo = Decimal(request.POST.get('preco_custo', '0').replace(',', '.'))
                preco_venda = Decimal(request.POST.get('preco_venda', '0').replace(',', '.'))
                qtd = int(request.POST.get('quantidade_nova', 0))
                validade = request.POST.get('data_validade')
                if not nome or not validade or qtd < 0:
                    raise ValueError('Preencha nome, validade e quantidade corretamente.')
                Cosmetico.objects.create(
                    nome=nome,
                    marca=marca,
                    preco_custo=preco_custo,
                    preco_venda=preco_venda,
                    quantidade_estoque=qtd,
                    data_validade=validade,
                )
            return redirect('painel_inicial')
        except Exception as exc:
            erro = str(exc)

    return render(request, 'estoque/entrada_estoque.html', {
        'produtos': produtos,
        'erro': erro,
    })


def registrar_venda(request):
    produtos = Cosmetico.objects.filter(quantidade_estoque__gt=0)
    erro = None
    if request.method == 'POST':
        cosmetico = get_object_or_404(Cosmetico, pk=request.POST.get('cosmetico_id'))
        try:
            qtd = int(request.POST.get('quantidade', 1))
            venda = Venda(cosmetico=cosmetico, quantidade=qtd)
            venda.save()
            return redirect('alertas_resultados', venda_id=venda.id)
        except Exception as exc:
            erro = str(exc)
    return render(request, 'estoque/registrar_venda.html', {
        'produtos': produtos,
        'erro': erro,
    })


def alertas_resultados(request, venda_id=None):
    venda = get_object_or_404(Venda, pk=venda_id) if venda_id else None
    limite = date.today() + timedelta(days=30)
    alertas = Cosmetico.objects.filter(quantidade_estoque__gt=0, data_validade__lte=limite)
    encomendas = Encomenda.objects.all()
    agregados = Venda.objects.aggregate(faturamento=Sum('valor_total'), lucro=Sum('lucro_estimado'))
    faturamento = round(agregados['faturamento'] or Decimal('0.00'), 2)
    lucro = round(agregados['lucro'] or Decimal('0.00'), 2)
    resumo_mes = {
        'faturamento': f"{faturamento:.2f}".replace('.', ','),
        'lucro': f"{lucro:.2f}".replace('.', ','),
    }
    return render(request, 'estoque/resultados.html', {
        'venda': venda,
        'alertas': alertas,
        'encomendas': encomendas,
        'resumo_mes': resumo_mes,
    })
