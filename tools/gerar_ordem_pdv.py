"""Gera js/ordem-pdv.js: a ordem em que o PDV lista os produtos em cada
contagem e quais produtos do app de contagem formam cada código do PDV.

Uso: python3 tools/gerar_ordem_pdv.py [--produtos cardapio.xlsx] Contagem_11.xlsx Contagem_13.xlsx ...
(planilhas de contagem exportadas do PDV, na ordem em que você dá entrada)

O PDV corta os nomes em 24 letras na exportação da contagem. Para o PDF
mostrar o nome inteiro, o gerador usa os nomes corrigidos do cardápio
(cardapio/dados.js) e, se informada, a planilha completa de produtos
do PDV (--produtos), a mesma usada para gerar o cardápio.

O PDF da contagem usa esse arquivo para listar os produtos na mesma ordem
do PDV, com o total de cada código já somado.
"""
import json
import re
import sys

import openpyxl

TITULOS = {
    'Contagem 11': 'Matéria-prima, embalagens e coberturas',
    'Contagem 13': 'Sorvetes de pote',
    'Contagem 14': 'Balcão',
    'Contagem 15': 'Bebidas',
}

# Código do PDV -> produtos do app ("Categoria|Produto"). Lista vazia: o
# código existe no PDV, mas não é contado no app (fica 0 / sem contagem).
MAPA = {
    # Contagem 11
    '457': [], '458': [], '459': ['Mercearia|Leite integral 1 lt'], '460': ['Mercearia|Açúcar'],
    '461': ['Mercearia|Liga neutra'], '462': ['Algemix|Nata'], '463': ['Acompanhamentos|Leite em pó'],
    '464': ['Copos|Copo 300 ml normal', 'Copos|Copo 300 ml personalizado'],
    '465': ['Copos|Copo 400 ml normal', 'Copos|Copo 400 ml personalizado'],
    '466': ['Copos|Copo 500 ml normal', 'Copos|Copo 500 ml personalizado'],
    '467': ['Copos|Copo 700 ml normal', 'Copos|Copo 700 ml personalizado'],
    '468': ['Tampas|Tampa 700 ml', 'Tampas|Tampa 400 e 500 ml', 'Tampas|Tampa 300 ml'],
    '469': ['Calda de Sorvete – Milk Shake|' + s for s in
            ['Uva', 'Leite condensado', 'Chocolate (Brigatta)', 'Leitinho', 'Morango', 'Frozen', 'Maracujá', 'Baunilha']],
    '470': ['Descartáveis|Canudo'], '471': ['Acompanhamentos|Flocos'], '472': ['Descartáveis|Casquinha'],
    '473': ['Descartáveis|Cascão'], '474': ['Descartáveis|Pazinha de casquinha'],
    '475': ['Descartáveis|Embalagem de casquinha'], '476': ['Acompanhamentos|Amendoim'],
    '477': ['Acompanhamentos|Creme de avelã'], '478': ['Descartáveis|Kit embalagem delivery'],
    '479': ['Acompanhamentos|Ovomaltine'], '480': ['Acompanhamentos|Granulado', 'Acompanhamentos|Granulado colorido'],
    '481': ['Acompanhamentos|Coco ralado'], '482': ['Descartáveis|Colher grande', 'Descartáveis|Colher pequena'],
    '483': ['Mercearia|Emulsificante'], '517': ['Mercearia|Açaí (polpa)'], '531': ['Descartáveis|Tubetes'],
    '533': ['Copos|Copo 200 ml normal'], '534': ['Acompanhamentos|Ferrero Rocher'], '535': ['Acompanhamentos|Paçoca'],
    '536': ['Acompanhamentos|Leite condensado'], '537': [], '538': [], '556': ['Mercearia|Café'], '560': [], '565': [],
    '578': ['Coberturas|Abacaxi'], '579': [], '580': [], '581': [], '582': ['Algemix Cobertura|Amendoim'],
    '583': ['Coberturas|Amora'], '584': ['Coberturas|Banana'], '585': ['Coberturas|Baunilha'],
    '586': ['Algemix Cobertura|Beijo de coco'], '587': ['Coberturas|Blue Ice'], '588': ['Algemix Cobertura|Bombom'],
    '589': ['Coberturas|Brigadeiro'], '590': ['Algemix Cobertura|Cappuccino'], '591': ['Coberturas|Caramelo'],
    '592': ['Coberturas|Cereja'], '593': [], '594': ['Coberturas|Chocolate'], '595': ['Coberturas|Chocolate branco'],
    '596': ['Coberturas|Coco'], '597': ['Algemix Cobertura|Cupuaçu'], '598': [],
    '599': ['Algemix Cobertura|Frutas tropicais'], '600': ['Coberturas|Frutas vermelhas'], '601': ['Coberturas|Goiaba'],
    '602': ['Coberturas|Groselha'], '603': ['Coberturas|Kiwi'], '604': ['Coberturas|Leite condensado'],
    '605': ['Coberturas|Limão'], '606': [], '607': ['Algemix Cobertura|Mamão'], '608': ['Coberturas|Maracujá'],
    '609': ['Algemix Cobertura|Melão'], '610': ['Coberturas|Menta'], '611': ['Algemix Cobertura|Milho'],
    '612': ['Coberturas|Morango'], '613': ['Algemix Cobertura|Pêssego'], '614': ['Algemix Cobertura|Pistache'],
    '615': ['Coberturas|Tutti-frutti'], '616': ['Coberturas|Uva'], '617': [], '619': ['Acompanhamentos|Variegato leitinho'],
    # Contagem 14
    '374': ['Balcão|Tic Tac laranja'], '375': ['Balcão|Tic Tac citrus'], '376': ['Balcão|Tic Tac menta'],
    '382': ['Balcão|Trident menta'], '383': ['Balcão|Trident melancia'], '384': ['Balcão|Trident morango'],
    '385': ['Balcão|Halls morango'], '386': ['Balcão|Halls cereja'], '387': ['Balcão|Halls menta'],
    '388': ['Balcão|Halls preto'], '391': [], '392': [], '393': ['Salgadinhos|Doritos'],
    '394': ['Salgadinhos|Fandangos presunto'], '395': ['Salgadinhos|Fandangos queijo'], '396': ['Salgadinhos|Ruffles'],
    '397': [], '402': ['Coberturas Mini|Morango'], '403': ['Coberturas Mini|Caramelo'], '404': ['Coberturas Mini|Chocolate'],
    '405': ['Coberturas Mini|Blue Ice'], '406': ['Coberturas Mini|Tutti-frutti'], '443': ['Balcão|Mentos menta'],
    '444': ['Balcão|Mentos morango'], '445': ['Balcão|Trident tutti-frutti'], '446': ['Balcão|Trident hortelã'],
    '447': [], '448': [], '449': ['Balcão|Docinho de leite Ninho'], '455': [], '456': [], '513': [],
    '514': ['Balcão|Tic Tac menta forte'], '515': ['Balcão|Tic Tac morango cereja'], '516': ['Coberturas Mini|Leite condensado'],
    # Contagem 15
    '55': ['Bebidas|Coca-Cola tradicional'], '56': ['Bebidas|Coca-Cola Zero'], '57': ['Bebidas|Sprite Zero'],
    '58': ['Bebidas|Sprite tradicional'], '59': ['Bebidas|Del Valle uva'], '60': ['Bebidas|Del Valle maracujá'],
    '61': ['Bebidas|Del Valle pêssego'], '62': ['Bebidas|Energético tradicional'], '63': ['Bebidas|Água sem gás'],
    '64': ['Bebidas|Água com gás'], '65': ['Bebidas|Brahma'], '66': ['Bebidas|Skol'], '67': ['Bebidas|Schweppes'],
    '549': ['Bebidas|Budweiser'], '555': ['Bebidas|Heineken lata'], '564': ['Bebidas|Energético zero'],
    '620': [],  # Grego Flocos 1L Zero: produto novo do PDV, ainda não está na contagem
}

# Potes de sorvete: os nomes da contagem vieram do cardápio, então o código
# do PDV é achado pelo cardápio.
CATEGORIA_CARDAPIO = {
    'Potes de 1 litro': 'Potes de 1 litro', 'Potes de 1,5 litro': 'Potes de 1,5 litro',
    'Potes de 1,8 litro': 'Potes de 1,8 litro', 'Potes de 2 litros': 'Potes de 2 litros',
}


def mapa_cardapio():
    texto = open('cardapio/dados.js', encoding='utf-8').read()
    itens = json.loads(texto[texto.index('['):texto.rindex(']') + 1])
    m = {}
    for i in itens:
        if i['categoria'] in CATEGORIA_CARDAPIO:
            nome = 'Sorvete 1 litro' if i['codigo'] == '52' else i['nome']
            m[i['codigo']] = [CATEGORIA_CARDAPIO[i['categoria']] + '|' + nome]
    return m


TAMANHO_POTE = {'Potes de 1 litro': '1 L', 'Potes de 1,5 litro': '1,5 L', 'Potes de 1,8 litro': '1,8 L', 'Potes de 2 litros': '2 L'}


def nomes_completos(planilha_produtos):
    """Código -> nome inteiro: primeiro o nome corrigido do cardápio, depois o da planilha de produtos."""
    nomes = {}
    if planilha_produtos:
        ws = openpyxl.load_workbook(planilha_produtos, data_only=True).worksheets[0]
        for nome, _preco, _grupo, codigo in ws.iter_rows(min_row=2, max_col=4, values_only=True):
            if nome and codigo is not None:
                nomes[str(codigo).strip()] = re.sub(r'\s+', ' ', str(nome)).strip()
    texto = open('cardapio/dados.js', encoding='utf-8').read()
    for i in json.loads(texto[texto.index('['):texto.rindex(']') + 1]):
        tamanho = TAMANHO_POTE.get(i['categoria'])
        nomes[i['codigo']] = f"{i['nome']} (pote {tamanho})" if tamanho else i['nome']
    return nomes


def main(planilhas):
    produtos = None
    if planilhas and planilhas[0] == '--produtos':
        produtos, planilhas = planilhas[1], planilhas[2:]
    completos = nomes_completos(produtos)
    mapa = dict(mapa_cardapio(), **MAPA)
    secoes, sem_mapa = [], []
    for caminho in planilhas:
        ws = openpyxl.load_workbook(caminho, data_only=True).worksheets[0]
        titulo = str(ws['B3'].value or ws.title).strip()
        itens = []
        for linha in ws.iter_rows(min_row=11, max_col=1, values_only=True):
            if not linha[0]:
                continue
            m = re.match(r'\s*(\d+)\s*-\s*(.+)$', str(linha[0]))
            if not m:
                continue
            codigo, nome = m.group(1), completos.get(m.group(1), m.group(2).strip())
            if codigo not in mapa:
                sem_mapa.append(f'{codigo} - {nome}')
            itens.append({'codigo': codigo, 'nome': nome, 'produtos': mapa.get(codigo, [])})
        secoes.append({'titulo': f'{titulo} · {TITULOS.get(titulo, "")}'.rstrip(' ·'), 'itens': itens})
    with open('js/ordem-pdv.js', 'w', encoding='utf-8') as f:
        f.write('// Gerado por tools/gerar_ordem_pdv.py a partir das contagens exportadas do PDV.\n')
        f.write('// Ordem em que o PDV lista os produtos e quais produtos do app formam cada código.\n')
        f.write('window.ORDEM_PDV = ')
        json.dump(secoes, f, ensure_ascii=False, indent=1)
        f.write(';\n')
    print(sum(len(s['itens']) for s in secoes), 'códigos em', len(secoes), 'contagens')
    if sem_mapa:
        print('Códigos sem correspondência definida:', ', '.join(sem_mapa))


if __name__ == '__main__':
    main(sys.argv[1:])
