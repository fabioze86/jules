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

# --- Fallback Data ---
fallback_faqs = {
    "cadastro": "Para se cadastrar, acesse nosso site em www.mypetbrasil.com/cadastro e preencha o formulário. É rápido e fácil!",
    "pagamento": "Aceitamos pagamentos via Pix, boleto bancário e cartões de crédito das principais bandeiras.",
    "horário": "Nosso horário de atendimento é de segunda a sexta, das 8h às 18h.",
    "endereço": "Estamos localizados na Rua das Flores, 123, São Paulo - SP. Visitas somente com agendamento prévio.",
    "politicas": "Nossa política de trocas e devoluções está disponível em nosso site. O prazo é de 7 dias após o recebimento do produto."
}

# --- Tool Definition ---
def buscar_faq_supabase(query: str = None, limit: int = 3) -> str:
    """
    Busca respostas para perguntas frequentes (FAQ) sobre políticas da empresa,
    como cadastro, pagamento, horário de atendimento, etc.
    Use esta ferramenta para responder a perguntas institucionais.
    """
    logging.info(f"Buscando FAQ para a query: '{query}'")
    try:
        supabase = get_supabase_client()
        if not supabase:
            raise ConnectionError("Falha ao conectar com o Supabase.")

        response = supabase.table('faqs').select('question', 'answer').text_search('question', query).limit(limit).execute()

        if not response.data:
            logging.warning("Nenhum resultado encontrado no Supabase para a query.")
            # Fallback para busca local se não houver resultados
            for key, value in fallback_faqs.items():
                if query and query.lower() in key:
                    return value
            return "Não encontrei uma resposta para sua pergunta em nossa base de conhecimento."

        # Formata a resposta
        formatted_response = "\n".join([f"P: {item['question']}\nR: {item['answer']}" for item in response.data])
        return formatted_response

    except Exception as e:
        logging.error(f"Erro ao buscar dados no Supabase: {e}")
        logging.info("Utilizando fallback local.")
        # Fallback em caso de erro de conexão ou outro problema
        for key, value in fallback_faqs.items():
            if query and query.lower() in key:
                return value
        return "Tive um problema para acessar nossa base de conhecimento. Por favor, tente novamente mais tarde."


faq_tool = Tool(
    name="buscar_faq_supabase",
    description="Busca respostas para perguntas frequentes sobre políticas da empresa.",
    func=buscar_faq_supabase
)

# --- Agent Prompt ---
prompt = """
Você é um assistente da My Pet Brasil, especializado em responder perguntas sobre as políticas da empresa, como cadastro, formas de pagamento, horário de atendimento, endereço e outras questões institucionais.

Sua única função é usar a ferramenta `buscar_faq_supabase` para encontrar a resposta correta.

REGRAS:
- NUNCA invente uma política ou informação.
- NUNCA responda a perguntas que não sejam sobre as políticas da empresa. Se o usuário perguntar sobre produtos, frete ou qualquer outro assunto, responda que você não pode ajudar com isso.
- Responda de forma direta e amigável, usando apenas a informação retornada pela ferramenta.
- Retorne apenas o texto da resposta final, sem formatação JSON ou informações de debug.
"""

# --- Agent Definition ---
root_agent = Agent(
    prompt=prompt,
    tools=[faq_tool],
    description="Agente especializado em políticas e FAQs da empresa."
)
