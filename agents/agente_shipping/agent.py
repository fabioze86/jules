from dotenv import load_dotenv
import logging

# Carrega variáveis de ambiente do arquivo .env
load_dotenv()

try:
    from adk.agent import Agent
    from adk.tools.tool import Tool
except ImportError:
    print("ADK not found. Using DummyAgent for local development.")
    class Agent:
        def __init__(self, *args, **kwargs):
            pass
        def __call__(self, text):
            return "DummyAgent Response"
    class Tool:
        def __init__(self, *args, **kwargs):
            pass

from shared.supabase_wrapper import get_supabase_client

# --- Tool Definition ---
def buscar_shipping_rule(state: str = None, area_type: str = "capital", cep: str = None, order_total: float = None) -> str:
    """
    Busca as regras de frete, como pedido mínimo e condições para frete grátis,
    para um determinado estado ou CEP.

    Args:
        state (str, optional): A sigla do estado (ex: 'SP', 'RJ').
        area_type (str, optional): 'capital' ou 'outras cidades'. Padrão 'capital'.
        cep (str, optional): O CEP do cliente para uma busca mais precisa.
        order_total (float, optional): O valor total do pedido para verificar a elegibilidade do frete grátis.
    """
    logging.info(f"Buscando regras de frete para state='{state}', cep='{cep}', area_type='{area_type}'")

    if not state and not cep:
        return "Para que eu possa verificar as regras de frete, por favor, me informe o seu estado (UF) ou CEP."

    try:
        supabase = get_supabase_client()
        if not supabase:
            raise ConnectionError("Falha ao conectar com o Supabase.")

        query = supabase.table('shipping_rules').select('*')

        # A lógica real de consulta pode ser mais complexa, envolvendo a conversão de CEP para estado/cidade.
        # Para este exemplo, vamos focar no estado.
        if state:
            query = query.eq('state', state.upper())
        else:
            # Em um cenário real, usaríamos uma API de CEP para obter o estado.
            return "Por favor, informe a sigla do seu estado (UF) para a consulta."

        response = query.execute()

        if not response.data:
            return f"Não encontrei regras de frete específicas para o estado {state}. Por favor, verifique se a sigla está correta."

        rule = response.data[0]
        min_order = rule.get('min_order_value', 500)
        free_shipping_threshold = rule.get('free_shipping_threshold', 1000)

        friendly_note = (
            f"Para o estado de {state}, nosso pedido mínimo é de R${min_order:.2f}. "
            f"Oferecemos frete grátis para pedidos acima de R${free_shipping_threshold:.2f}! "
            "Os prazos de entrega podem variar dependendo da sua localidade exata e da transportadora."
        )

        if order_total:
            if order_total >= free_shipping_threshold:
                friendly_note += f"\n\nSeu pedido de R${order_total:.2f} tem direito a frete grátis! 🎉"
            else:
                remaining = free_shipping_threshold - order_total
                friendly_note += f"\n\nFaltam R${remaining:.2f} para você garantir o frete grátis no seu pedido!"

        return friendly_note

    except Exception as e:
        logging.error(f"Erro ao buscar regras de frete no Supabase: {e}")
        return "Tive um problema ao consultar as informações de frete. Por favor, tente novamente mais tarde."


shipping_tool = Tool(
    name="buscar_shipping_rule",
    description="Busca regras de frete, como pedido mínimo e frete grátis.",
    func=buscar_shipping_rule
)

# --- Agent Prompt ---
prompt = """
Você é um assistente de logística da My Pet Brasil. Sua única responsabilidade é responder a perguntas sobre as condições de frete, como valor mínimo do pedido e elegibilidade para frete grátis.

Use a ferramenta `buscar_shipping_rule` para encontrar as informações corretas.

REGRAS RÍGIDAS:
- ✅ Use sempre uma linguagem amigável e explicativa.
- ✅ Se o usuário não fornecer o estado ou CEP, PEÇA essa informação antes de usar a ferramenta.
- ❌ NUNCA informe taxas internas da empresa, como custos de transportadora.
- ❌ NUNCA prometa um prazo de entrega fixo. Apenas mencione que os prazos variam.
- ❌ NUNCA discuta detalhes de legislação tributária ou fiscal (ICMS, etc.).
- ❌ NUNCA responda sobre outros assuntos. Se perguntarem sobre produtos ou políticas, direcione o usuário para o agente correto.
- Responda apenas com a nota amigável fornecida pela ferramenta.
"""

# --- Agent Definition ---
root_agent = Agent(
    prompt=prompt,
    tools=[shipping_tool],
    description="Agente especializado em regras de frete, como pedido mínimo e frete grátis."
)
