# Backend FastAPI - Turismo Inteligente
# Agente de turismo com integração a banco de dados local

import os
import json
import requests
import sqlite3
import mysql.connector
from datetime import datetime
from fastapi import FastAPI
from fastapi.responses import FileResponse, HTMLResponse
from fastapi.staticfiles import StaticFiles
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel
from typing import Dict, Any, List, Optional
import uvicorn

# Importar configurações
from config import (
    AGENT_CONFIG,
    GROQ_API_KEY,
    GROQ_API_URL,
    GROQ_MODEL,
    APP_TITLE,
    APP_DESCRIPTION,
    APP_VERSION,
    HOST,
    PORT,
    RELOAD,
    DB_PATH,
    DB_ENGINE,
    DB_CONFIG,
    SYSTEM_PROMPT_TEMPLATE
)

class ChatMessage(BaseModel):
    message: str
    user_id: str = "user"

class ChatResponse(BaseModel):
    response: str
    timestamp: str
    agent_name: str

app = FastAPI(
    title=APP_TITLE,
    description=APP_DESCRIPTION,
    version=APP_VERSION,
    docs_url="/docs",
    openapi_url="/openapi.json"
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

conversas = {}

def get_db_connection():
    """Obtém conexão com banco de dados (MySQL ou SQLite)"""
    if DB_ENGINE == "mysql":
        return mysql.connector.connect(**DB_CONFIG)
    else:
        import sqlite3
        conn = sqlite3.connect(DB_PATH)
        conn.row_factory = sqlite3.Row
        return conn

def buscar_informacoes_cidade(cidade_nome: str) -> Optional[Dict]:
    """Busca informações de uma cidade no banco de dados"""
    try:
        conn = get_db_connection()
        c = conn.cursor(dictionary=True) if DB_ENGINE == "mysql" else conn.cursor()
        
        # Buscar pontos turísticos (tabela MySQL real)
        if DB_ENGINE == "mysql":
            c.execute(
                "SELECT id, nome, descricao, categoria, setor, endereco, telefone, whatsapp FROM pontos_turisticos_pontoturistico WHERE cidade = %s LIMIT 10",
                (cidade_nome,)
            )
            pontos = c.fetchall()
            
            # Buscar restaurantes (tabela MySQL real)
            c.execute(
                "SELECT id, nome, tipo, descricao, especialidade, endereco, telefone, horario_funcionamento, preco_medio FROM estabelecimentos_restaurante WHERE cidade = %s AND ativo = 1 LIMIT 10",
                (cidade_nome,)
            )
            restaurantes = c.fetchall()
        else:
            # Fallback para SQLite (estrutura legada)
            c.execute("SELECT * FROM cidades WHERE nome LIKE ?", (f"%{cidade_nome}%",))
            cidade = c.fetchone()
            
            if not cidade:
                conn.close()
                return None
            
            cidade_id = cidade['id']
            c.execute("SELECT * FROM pontos_turisticos WHERE cidade_id = ?", (cidade_id,))
            pontos = [dict(p) for p in c.fetchall()]
            c.execute("SELECT * FROM restaurantes WHERE cidade_id = ?", (cidade_id,))
            restaurantes = [dict(r) for r in c.fetchall()]
        
        conn.close()
        
        return {
            "cidade": {"nome": cidade_nome},
            "pontos": pontos if isinstance(pontos, list) else [pontos],
            "restaurantes": restaurantes if isinstance(restaurantes, list) else [restaurantes]
        }
    except Exception as e:
        print(f"Erro ao buscar informações: {e}")
        return None

def criar_sistema_prompt():
    cidades_str = ', '.join(AGENT_CONFIG['cidades_disponiveis'])
    servicos_str = ', '.join(AGENT_CONFIG['servicos'])
    idiomas_str = ', '.join(AGENT_CONFIG['idiomas'])
    
    return SYSTEM_PROMPT_TEMPLATE.format(
        nome=AGENT_CONFIG['nome'],
        especialidade=AGENT_CONFIG['especialidade'],
        cidades=cidades_str,
        servicos=servicos_str,
        idiomas=idiomas_str
    )

def formatar_contexto_local(info_cidade: Dict) -> str:
    """Formata informações locais para incluir no prompt do GPT"""
    if not info_cidade or not info_cidade.get('pontos'):
        return ""
    
    contexto = f"\n\nINFORMAÇÕES TURÍSTICAS DE {info_cidade['cidade']['nome'].upper()}:\n"
    
    # Adicionar pontos turísticos
    if info_cidade['pontos']:
        contexto += "\n🏛️ PONTOS TURÍSTICOS:\n"
        for p in info_cidade['pontos'][:5]:
            contexto += f"- {p['nome']} ({p['categoria']})\n"
            contexto += f"  {p.get('endereco', 'Endereço não informado')}\n"
            if p.get('descricao'):
                contexto += f"  📄 {p['descricao'][:150]}...\n"
            if p.get('telefone'):
                contexto += f"  ☎️ {p['telefone']}\n"
    
    # Adicionar restaurantes
    if info_cidade['restaurantes']:
        contexto += "\n🍽️ RESTAURANTES RECOMENDADOS:\n"
        for r in info_cidade['restaurantes'][:5]:
            contexto += f"- {r['nome']} ({r.get('tipo', 'Restaurante')})\n"
            contexto += f"  Especialidade: {r.get('especialidade', 'Variada')}\n"
            contexto += f"  {r.get('endereco', 'Endereço não informado')}\n"
            if r.get('horario_funcionamento'):
                contexto += f"  {r['horario_funcionamento']}\n"
            if r.get('preco_medio'):
                contexto += f"  {r['preco_medio']}\n"
    
    return contexto

def chat_com_groq(mensagem: str, historico: List[Dict] = None) -> str:
    """Processa mensagem do usuário com contexto de turismo usando Groq API"""
    if not GROQ_API_KEY:
        return "Desculpe, estou com problemas técnicos. Tente novamente mais tarde."
    
    # SEMPRE buscar dados da cidade principal (Uruguaiana)
    info_cidade = buscar_informacoes_cidade("Uruguaiana")
    
    try:
        sistema_prompt = criar_sistema_prompt()
        
        # SEMPRE adicionar dados do banco de dados ao contexto
        if info_cidade:
            contexto_local = formatar_contexto_local(info_cidade)
            sistema_prompt += "\n\nDADOS DO BANCO DE DADOS - USE ESTAS INFORMAÇÕES:\n"
            sistema_prompt += contexto_local
            sistema_prompt += "\n\nIMPORTANTE: Responda APENAS com base nos dados acima. Se não tiver informação, diga que não tem dados cadastrados."
        
        mensagens = [{"role": "system", "content": sistema_prompt}]
        
        if historico:
            for msg in historico[-10:]:
                mensagens.append({
                    "role": "user" if msg["tipo"] == "user" else "assistant",
                    "content": msg["mensagem"]
                })
        
        mensagens.append({"role": "user", "content": mensagem})
        
        headers = {
            "Authorization": f"Bearer {GROQ_API_KEY}",
            "Content-Type": "application/json"
        }
        
        data = {
            "model": GROQ_MODEL,
            "messages": mensagens,
            "max_tokens": 500,
            "temperature": 0.7
        }
        
        response = requests.post(
            GROQ_API_URL, headers=headers, json=data, timeout=30
        )
        
        if response.status_code == 200:
            resultado = response.json()
            return resultado["choices"][0]["message"]["content"]
        else:
            print(f"ERRO Groq {response.status_code}: {response.text}")
            try:
                erro = response.json()
                return f"Erro na comunicação Groq: {erro.get('error', {}).get('message', str(response.status_code))}"
            except:
                return f"Erro na comunicação: {response.status_code}"
    
    except Exception as e:
        return f"Desculpe, ocorreu um erro: {str(e)}"

@app.get("/")
async def root():
    """Serve o frontend HTML"""
    try:
        # Usar caminho absoluto relativo ao arquivo de configuração
        frontend_path = os.path.join(os.path.dirname(__file__), "frontend.html")
        with open(frontend_path, "r", encoding="utf-8") as f:
            html_content = f.read()
        return HTMLResponse(content=html_content)
    except FileNotFoundError:
        return HTMLResponse(content="<h1>Frontend não encontrado</h1>", status_code=404)

@app.post("/chat")
async def chat_endpoint(request: ChatMessage):
    """Endpoint para processar mensagens do chat"""
    historico = conversas.get(request.user_id, [])
    resposta = chat_com_groq(request.message, historico)
    historico.append({"tipo": "user", "mensagem": request.message, "timestamp": datetime.now().isoformat()})
    historico.append({"tipo": "agent", "mensagem": resposta, "timestamp": datetime.now().isoformat()})
    conversas[request.user_id] = historico[-20:]
    return ChatResponse(response=resposta, timestamp=datetime.now().isoformat(), agent_name=AGENT_CONFIG["nome"])

@app.get("/health")
async def health_check():
    """Verifica saúde da aplicação"""
    db_existe = os.path.exists(DB_PATH)
    return {
        "status": "healthy",
        "agent_name": AGENT_CONFIG["nome"],
        "groq_api_configured": bool(GROQ_API_KEY),
        "database_loaded": db_existe,
        "timestamp": datetime.now().isoformat()
    }

@app.get("/cidades")
async def listar_cidades():
    """Retorna lista de cidades disponíveis"""
    return {"cidades": AGENT_CONFIG['cidades_disponiveis']}

if __name__ == "__main__":
    print(f"Iniciando {APP_TITLE}...")
    print(f"Cidades disponíveis: {', '.join(AGENT_CONFIG['cidades_disponiveis'])}")
    print(f"Banco de dados: {'OK' if os.path.exists(DB_PATH) else 'ERRO'} {DB_PATH}")
    print(f"Groq API: {'OK' if GROQ_API_KEY else 'ERRO'}")
    print(f"\nRodando em http://{HOST}:{PORT}")
    uvicorn.run("app:app", host=HOST, port=PORT, reload=RELOAD, log_level="info")
