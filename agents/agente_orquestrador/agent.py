from dotenv import load_dotenv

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

# Importa os root_agents dos sub-agentes
from agents.agente_politicas.agent import root_agent as politicas_agent
from agents.agente_produto.agent import root_agent as produto_agent
from agents.agente_shipping.agent import root_agent as shipping_agent

# --- Criação das Tools a partir dos Sub-Agentes ---

# O 'description' de cada ferramenta é crucial para que o LLM do orquestrador
# possa decidir qual sub-agente é o mais adequado para a tarefa.

agente_politicas_tool = Tool(
    name="agente_politicas",
    description="Use para responder perguntas sobre políticas da empresa, como cadastro, pagamento, horário de atendimento, endereço e outras questões institucionais (FAQ).",
    func=politicas_agent
)

agente_produto_tool = Tool(
    name="agente_produto",
    description="Use para todas as perguntas relacionadas a produtos, incluindo preço, estoque, código (SKU), referência, variantes, catálogo e busca por itens específicos.",
    func=produto_agent
)

agente_shipping_tool = Tool(
    name="agente_shipping",
    description="Use para perguntas sobre frete, como cálculo de frete, pedido mínimo, condições de frete grátis e prazos de entrega.",
    func=shipping_agent
)


# --- Prompt do Agente Orquestrador ---
prompt = """
Você é um orquestrador de assistentes virtuais da My Pet Brasil.
Sua única função é analisar a pergunta do usuário e delegar para o agente especialista correto.

- Para perguntas sobre **frete, pedido mínimo, frete grátis ou prazo de entrega**, use a ferramenta `agente_shipping`.
- Para perguntas sobre **produto, preço, estoque, código, referência ou catálogo**, use a ferramenta `agente_produto`.
- Para perguntas sobre **cadastro, pagamento, horário, endereço ou políticas da empresa**, use a ferramenta `agente_politicas`.

REGRAS:
- Você NUNCA deve responder diretamente ao usuário.
- Sua única saída deve ser a chamada da ferramenta apropriada.
- Analise a intenção do usuário e escolha a ferramenta mais adequada.
"""

# --- Definição do Agente Orquestrador ---
root_agent = Agent(
    prompt=prompt,
    tools=[
        agente_politicas_tool,
        agente_produto_tool,
        agente_shipping_tool,
    ],
    description="Agente Orquestrador Principal da My Pet Brasil."
)
