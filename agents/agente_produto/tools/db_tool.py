import logging
from typing import List, Dict, Any
from shared.supabase_wrapper import get_supabase_client

def buscar_produto_por_ref(ref: str) -> List[Dict[str, Any]]:
    """
    Busca um produto específico e suas variantes pela referência (SKU).
    Use esta função para consultas diretas quando o usuário fornecer um código de referência.
    """
    logging.info(f"Buscando produto pela referência: {ref}")
    try:
        supabase = get_supabase_client()
        response = supabase.table('tabela_produtos_mypet').select('*').eq('ref', ref).execute()
        return response.data if response.data else []
    except Exception as e:
        logging.error(f"Erro ao buscar produto por ref '{ref}': {e}")
        return []

def buscar_produtos_por_nome(termo: str, limit: int = 5) -> List[Dict[str, Any]]:
    """
    Busca produtos cujo nome corresponda a um termo de pesquisa.
    Use esta função para buscas abertas quando o usuário descrever um produto.
    """
    logging.info(f"Buscando produtos por nome: '{termo}'")
    try:
        supabase = get_supabase_client()
        # Usando text_search para uma busca mais eficiente em texto
        response = supabase.table('tabela_produtos_mypet').select('*').text_search('nome_produto', termo).limit(limit).execute()
        return response.data if response.data else []
    except Exception as e:
        logging.error(f"Erro ao buscar produtos por nome '{termo}': {e}")
        return []

def buscar_preco_estoque_por_refs(refs: List[str]) -> Dict[str, Dict[str, Any]]:
    """
    Busca rapidamente o preço e o estoque para uma lista de referências (SKUs).
    Use esta função para verificações rápidas de disponibilidade e preço quando o usuário listar vários códigos.
    """
    logging.info(f"Buscando preço e estoque para as refs: {refs}")
    results = {}
    try:
        supabase = get_supabase_client()
        response = supabase.table('tabela_produtos_mypet').select('ref, preco, estoque').in_('ref', refs).execute()

        if response.data:
            for item in response.data:
                results[item['ref']] = {'preco': item['preco'], 'estoque': item['estoque']}
        return results
    except Exception as e:
        logging.error(f"Erro ao buscar preço/estoque para refs '{refs}': {e}")
        return {}
