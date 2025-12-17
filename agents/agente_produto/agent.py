from dotenv import load_dotenv
import logging
from typing import List, Dict, Any

# Carrega variáveis de ambiente do arquivo .env
load_dotenv()

try:
    from adk.agent import Agent
    from adk.tools.tool import Tool
except ImportError:
    print("ADK not found. Using DummyAgent for local development.")
    class Agent:
        def __init__(self, *args, **kwargs): pass
        def __call__(self, text): return "DummyAgent Response"
    class Tool:
        def __init__(self, *args, **kwargs): pass

from shared.supabase_wrapper import get_supabase_client
# Importa as tools especializadas
from .tools import db_tool

# --- Tool Avançada ---
def buscar_produto_supabase(filters: Dict[str, Any] = None, limit: int = 5, offset: int = 0) -> str:
    """
    Ferramenta avançada para buscar produtos no Supabase com múltiplos filtros,
    agrupando variantes de produtos para uma visualização consolidada.
    Use esta ferramenta para perguntas complexas que envolvem múltiplos critérios
    como marca, faixa de preço e estoque mínimo.
    """
    logging.info(f"Busca avançada de produtos com filtros: {filters}")
    try:
        supabase = get_supabase_client()
        query = supabase.table('tabela_produtos_mypet').select('*', count='exact')

        if filters:
            if 'ref' in filters:
                query = query.eq('ref', filters['ref'])
            if 'term' in filters:
                query = query.text_search('nome_produto', filters['term'])
            if 'marca' in filters:
                query = query.eq('marca', filters['marca'])
            if 'preco_max' in filters:
                query = query.lte('preco', filters['preco_max'])
            if 'estoque_min' in filters:
                query = query.gte('estoque', filters['estoque_min'])

        response = query.limit(limit).offset(offset).execute()

        if not response.data:
            return "Nenhum produto encontrado com os critérios fornecidos."

        # Lógica para agrupar variantes (simplificada)
        # Um produto "pai" é identificado pela ausência de 'cor' ou 'tamanho'
        # e as variantes compartilham o mesmo 'grupo_id' ou 'nome_base'.
        # Esta é uma implementação de exemplo.
        product_groups = {}
        for product in response.data:
            group_key = product.get('grupo_id', product['nome_produto'])
            if group_key not in product_groups:
                product_groups[group_key] = {'details': [], 'total_stock': 0}
            product_groups[group_key]['details'].append(product)
            product_groups[group_key]['total_stock'] += product.get('estoque', 0)

        # Formata a resposta para ser amigável
        summary = f"Encontrei {len(product_groups)} grupo(s) de produtos:\n"
        for group, data in product_groups.items():
            first_item = data['details'][0]
            summary += f"\n- Produto: {first_item['nome_produto']} (Ref. Base: {first_item.get('ref', 'N/A')})\n"
            summary += f"  - Marca: {first_item.get('marca', 'N/A')}\n"
            summary += f"  - Preço: R${first_item.get('preco', 0):.2f}\n"
            summary += f"  - Estoque Total (todas variantes): {data['total_stock']} unidades\n"
            if len(data['details']) > 1:
                variants = [f"{p.get('cor', '')}/{p.get('tamanho', '')}" for p in data['details']]
                summary += f"  - Variantes disponíveis: {', '.join(variants)}\n"

        return summary

    except Exception as e:
        logging.error(f"Erro na busca avançada de produtos: {e}")
        return "Ocorreu um erro ao consultar o catálogo de produtos."


# --- Criação das Tools ADK ---
tool_buscar_por_ref = Tool(
    name="buscar_produto_por_ref",
    description="Busca rápida de um produto por seu código de referência (SKU).",
    func=db_tool.buscar_produto_por_ref
)
tool_buscar_por_nome = Tool(
    name="buscar_produtos_por_nome",
    description="Busca produtos por um termo ou nome. Ideal para pesquisas abertas.",
    func=db_tool.buscar_produtos_por_nome
)
tool_buscar_preco_estoque = Tool(
    name="buscar_preco_estoque_por_refs",
    description="Verifica rapidamente o preço e estoque de uma lista de referências.",
    func=db_tool.buscar_preco_estoque_por_refs
)
tool_avancada_buscar_produto = Tool(
    name="buscar_produto_supabase",
    description="Busca avançada de produtos com múltiplos filtros (preço, estoque, marca, etc.).",
    func=buscar_produto_supabase
)

# --- Agent Prompt ---
prompt = """
Você é um especialista de catálogo da My Pet Brasil. Sua função é ajudar os usuários a encontrar informações sobre nossos produtos. Você tem acesso a um conjunto de ferramentas para consultar o banco de dados.

**ESCOLHA DA FERRAMENTA:**
- Para consultas diretas por código (SKU/referência), use `buscar_produto_por_ref`.
- Para buscas abertas por nome ou descrição de produto, use `buscar_produtos_por_nome`.
- Para verificar rapidamente preço e estoque de uma lista de códigos, use `buscar_preco_estoque_por_refs`.
- Para perguntas complexas com múltiplos critérios (ex: "coleiras da marca X até R$50 com estoque"), use a ferramenta avançada `buscar_produto_supabase`.

**REGRAS:**
- NUNCA retorne um dump do banco de dados ou JSON para o usuário.
- Sempre resuma e formate a informação de forma clara e amigável.
- Se a busca não retornar resultados, informe o usuário de forma gentil.
- Não responda sobre frete, políticas ou outros assuntos. Mantenha-se focado em produtos.
"""

# --- Agent Definition ---
root_agent = Agent(
    prompt=prompt,
    tools=[
        tool_buscar_por_ref,
        tool_buscar_por_nome,
        tool_buscar_preco_estoque,
        tool_avancada_buscar_produto
    ],
    description="Agente especialista em consultar o catálogo de produtos."
)
