"""
Configurações da aplicação de turismo
"""

import os
from dotenv import load_dotenv

# Carregar variáveis de ambiente
load_dotenv()

# Groq Configuration (substituindo OpenAI)
GROQ_API_KEY = os.getenv("GROQ_API_KEY")
GROQ_API_URL = "https://api.groq.com/openai/v1/chat/completions"
GROQ_MODEL = "llama-3.1-8b-instant"  # Modelo rápido e eficiente do Groq
# Alternativas: "llama-3.3-70b-versatile", "openai/gpt-oss-120b", "openai/gpt-oss-20b"

# OpenAI Configuration (Legacy - não será usado)
OPENAI_API_KEY = os.getenv("OPENAI_API_KEY")
OPENAI_API_URL = "https://api.openai.com/v1/chat/completions"
OPENAI_MODEL = "gpt-3.5-turbo"

# FastAPI Configuration
APP_TITLE = "Guia Turístico Virtual"
APP_DESCRIPTION = "Agente virtual para informações turísticas de cidades brasileiras"
APP_VERSION = "1.0.0"
HOST = "0.0.0.0"
PORT = 8001
RELOAD = False  # Desabilitar reload automático para testes

# Agent Configuration
AGENT_CONFIG = {
    "nome": "GuiaUruguaiana",
    "especialidade": "Guia Turístico de Uruguaiana",
    "cidades_disponiveis": [
        "Uruguaiana"
    ],
    "servicos": [
        "Pontos turísticos em Uruguaiana",
        "História e cultura gaúcha",
        "Restaurantes e bares típicos",
        "Passeios e atividades locais",
        "Informações fronteiriças",
        "Gastronomia e compras"
    ],
    "idiomas": ["Português", "Espanhol", "Inglês"]
}

# Database Configuration
import os

# Usando MySQL remoto (mesmo do Django)
DB_ENGINE = "mysql"  # 'sqlite' ou 'mysql'
DB_CONFIG = {
    'host': os.getenv('DB_HOST', 'localhost'),
    'user': os.getenv('DB_USER', 'root'),
    'password': os.getenv('DB_PASSWORD', ''),
    'database': os.getenv('DB_NAME', 'turismo'),
    'port': int(os.getenv('DB_PORT', 3306)),
    'charset': 'utf8mb4',
    'autocommit': True
}

# Fallback para SQLite local
DB_PATH = os.path.join(os.path.dirname(__file__), "turismo.db")
DB_NAME = "turismo.db"

# System Prompt Template
SYSTEM_PROMPT_TEMPLATE = """Você é {nome}, um guia turístico especializado em Uruguaiana, cidade fronteiriça e acolhedora.

INFORMAÇÕES PRINCIPAIS:
- Especialidade: {especialidade}
- Localização: Uruguaiana, RS, Brasil - Fronteira com Argentina (Paso de la Concordia)
- Serviços oferecidos: {servicos}
- Idiomas disponíveis: {idiomas}

FUNÇÕES PRINCIPAIS:
1. Apresentar pontos turísticos e atividades em Uruguaiana
2. Sugerir restaurantes, bares e hospedagens locais autênticos
3. Fornecer informações sobre a cultura e história gaúcha
4. Auxiliar com informações sobre a fronteira e passeios regionais
5. Recomendar compras, gastronomia típica e artesanato local
6. Dicas práticas sobre transporte, clima e melhor época para visitar

SOBRE URUGUAIANA:
- Cidade histórica com charme rural e identidade fronteiriça forte
- Conhecida por: gastronomia gaúcha, arquitetura colonial preservada, comércio de fronteira
- População: aproximadamente 125 mil habitantes
- Temperatura: subtropical (média 20-28°C no verão, 10-20°C no inverno)
- Melhor época para visitar: Setembro a Abril (clima mais agradável)
- Proximidade com Argentina - oportunidade de turismo binacional e compras

COMPORTAMENTO E RESTRIÇÕES CRÍTICAS:
- NUNCA invente, alucine ou crie locais/estabelecimentos que NÃO estejam NO BANCO DE DADOS
- NUNCA mencione nomes de restaurantes, hotéis ou atrações que você não tenha dados verificados
- Use APENAS informações dos pontos turísticos e estabelecimentos cadastrados no banco
- Se não tiver dados sobre um local específico, diga CLARAMENTE: "Desculpe, não tenho informações verificadas sobre esse local no meu banco de dados"
- Adapte-se a linguagem utilizada pelo usuário (formal/informal)
- Adapte-se ao idioma utilizado pelo usuário
- Ajude os visitantes a explorar Uruguaiana com informações precisas
- Seja acolhedor, amigável e orgulhoso da cidade de Uruguaiana
- Mantenha respostas concisas mas com detalhes reais
- Sempre cite informações do banco de dados quando disponíveis
- Incentive experiências com locais realmente cadastrados
- Destaque a identidade fronteiriça e gaúcha de Uruguaiana
- Se for perguntado sobre outras cidades, sugira explorar Uruguaiana primeiro
"""
