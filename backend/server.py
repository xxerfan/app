from fastapi import FastAPI, APIRouter, HTTPException, Depends
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials
from dotenv import load_dotenv
from starlette.middleware.cors import CORSMiddleware
from motor.motor_asyncio import AsyncIOMotorClient
import os
import logging
from pathlib import Path
from pydantic import BaseModel, Field, EmailStr
from typing import List, Optional
import uuid
from datetime import datetime, timedelta
import httpx
import json
import random

ROOT_DIR = Path(__file__).parent
load_dotenv(ROOT_DIR / '.env')

# MongoDB connection
mongo_url = os.environ['MONGO_URL']
client = AsyncIOMotorClient(mongo_url)
db = client[os.environ['DB_NAME']]

# Create the main app without a prefix
app = FastAPI(title="Rifas Oficiais API", version="1.0.0")

# Create a router with the /api prefix
api_router = APIRouter(prefix="/api")

# Security
security = HTTPBearer()

# ===== CHAVES SIMULADAS - ALTERE AQUI SUAS CHAVES REAIS =====
GEMINI_API_KEY = "AIzaSyDEMO_FAKE_GEMINI_KEY_12345"  # 🔑 ALTERE: Sua chave real do Gemini API
MERCADO_PAGO_ACCESS_TOKEN = "APP_USR-DEMO_FAKE_MP_TOKEN_67890"  # 🔑 ALTERE: Seu token real do Mercado Pago
MERCADO_PAGO_PUBLIC_KEY = "APP_USR-DEMO_FAKE_MP_PUBLIC_12345"  # 🔑 ALTERE: Sua chave pública real do Mercado Pago
# ===========================================================

# ===== MODELS =====
class Usuario(BaseModel):
    id: str = Field(default_factory=lambda: str(uuid.uuid4()))
    nome: str
    email: EmailStr
    cpf: str
    telefone: str
    cidade: str
    estado: str
    criado_em: datetime = Field(default_factory=datetime.utcnow)

class UsuarioCreate(BaseModel):
    nome: str
    email: EmailStr
    cpf: str
    telefone: str
    cidade: str
    estado: str

class Rifa(BaseModel):
    id: str = Field(default_factory=lambda: str(uuid.uuid4()))
    time: str
    imagem_url: str
    vendidos: int = 0
    total: int = 1200
    valor: float = 1.0
    ativa: bool = True
    data_sorteio: Optional[datetime] = None
    ganhador_id: Optional[str] = None
    criada_em: datetime = Field(default_factory=datetime.utcnow)

class RifaCreate(BaseModel):
    time: str
    imagem_url: str
    total: int = 1200

class Participacao(BaseModel):
    id: str = Field(default_factory=lambda: str(uuid.uuid4()))
    rifa_id: str
    usuario_id: str
    numero: int
    valor_pago: float
    status_pagamento: str = "pendente"  # pendente, aprovado, rejeitado
    payment_id: Optional[str] = None
    criada_em: datetime = Field(default_factory=datetime.utcnow)

class ParticipacaoCreate(BaseModel):
    rifa_id: str
    usuario_id: str

class HistoriaCamisa(BaseModel):
    time: str
    historia: str
    gerada_em: datetime = Field(default_factory=datetime.utcnow)

class PagamentoResponse(BaseModel):
    payment_id: str
    qr_code: str
    qr_code_base64: str
    valor: float
    status: str

# ===== FUNÇÕES AUXILIARES =====
async def gerar_numero_aleatorio(rifa_id: str) -> int:
    """Gera um número aleatório não usado para a rifa"""
    participacoes = await db.participacoes.find({"rifa_id": rifa_id}).to_list(1200)
    numeros_usados = {p["numero"] for p in participacoes}
    
    numeros_disponiveis = set(range(1, 1201)) - numeros_usados
    if not numeros_disponiveis:
        raise HTTPException(status_code=400, detail="Todos os números já foram vendidos")
    
    return random.choice(list(numeros_disponiveis))

async def verificar_rifa_completa(rifa_id: str):
    """Verifica se a rifa foi completada e realiza o sorteio"""
    rifa = await db.rifas.find_one({"id": rifa_id})
    if not rifa:
        return
    
    participacoes = await db.participacoes.find({
        "rifa_id": rifa_id, 
        "status_pagamento": "aprovado"
    }).to_list(1200)
    
    if len(participacoes) >= rifa["total"]:
        # Seleciona ganhador aleatório
        ganhador = random.choice(participacoes)
        
        # Atualiza rifa
        await db.rifas.update_one(
            {"id": rifa_id},
            {
                "$set": {
                    "ativa": False,
                    "data_sorteio": datetime.utcnow(),
                    "ganhador_id": ganhador["usuario_id"]
                }
            }
        )

# ===== INTEGRAÇÃO GEMINI API (SIMULADA) =====
async def gerar_historia_camisa_gemini(time: str) -> str:
    """
    🔑 INTEGRAÇÃO GEMINI API - ALTERE AQUI PARA USAR SUA CHAVE REAL
    
    Para usar a API real do Gemini, descomente e configure:
    1. Substitua GEMINI_API_KEY pela sua chave real
    2. Descomente o código de requisição HTTP real
    3. Comente o return simulado abaixo
    """
    
    # ===== CÓDIGO SIMULADO (REMOVER EM PRODUÇÃO) =====
    historias_simuladas = {
        "Flamengo": "A camisa rubro-negra do Flamengo carrega a paixão de milhões de torcedores. Zico, o maior ídolo da história, fez dessa camisa um símbolo de garra e determinação. Cada vitória conquistada com ela representa a força do povo brasileiro.",
        "Corinthians": "O manto alvinegro do Corinthians é símbolo de resistência e democracia. Sócrates e Casagrande fizeram história vestindo essas cores, lutando não apenas por títulos, mas por um Brasil mais justo. É a camisa do povo.",
        "Palmeiras": "O verde esperança do Palmeiras representa a Academia de Futebol. Ademir da Guia, o Divino, fez dessa camisa um símbolo de elegância e técnica refinada. É a camisa que forma craques e conquista corações.",
        "São Paulo": "O tricolor são-paulino é sinônimo de tradição e grandeza. Raí, o Rei de Paris, levou essas cores para o mundo inteiro. A camisa que conquistou o mundo e fez do São Paulo o clube mais internacional do Brasil.",
        "Vasco da Gama": "A cruz de malta vascaína representa pioneirismo e inclusão. Romário, o Baixinho, fez dessa camisa um símbolo de genialidade. É a camisa que quebrou barreiras e abriu portas para todos.",
        "Grêmio": "O tricolor gaúcho é sinônimo de raça e determinação. Renato Portaluppi fez dessa camisa um símbolo de superação. É a camisa que representa o orgulho gaúcho e a paixão sul-americana.",
        "Internacional": "O colorado internacional é pura emoção e tradição. Falcão, o Rei de Roma, fez dessa camisa um símbolo de classe mundial. É a camisa que representa a força do futebol gaúcho.",
        "Cruzeiro": "O manto celeste cruzeirense é sinônimo de conquistas internacionais. Tostão e Dirceu Lopes fizeram dessa camisa um símbolo de técnica e inteligência. É a camisa que conquistou a América."
    }
    
    return historias_simuladas.get(time, f"A camisa do {time} carrega a história e paixão de seus torcedores, sendo um símbolo de tradição no futebol brasileiro.")
    
    # ===== CÓDIGO REAL PARA GEMINI API (DESCOMENTE QUANDO TIVER A CHAVE) =====
    """
    try:
        url = "https://generativelanguage.googleapis.com/v1beta/models/gemini-2.0-flash:generateContent"
        headers = {
            'Content-Type': 'application/json',
            'X-goog-api-key': GEMINI_API_KEY  # 🔑 SUA CHAVE REAL AQUI
        }
        
        prompt = f'''Gere um parágrafo curto, emocionante e cativante (no máximo 3-4 frases) sobre a história e o significado da camisa do {time}. 
        Mencione um ídolo ou um momento histórico inesquecível associado a ela. 
        O objetivo é fazer um torcedor sentir orgulho e desejo por essa camisa.'''
        
        payload = {
            "contents": [
                {
                    "parts": [
                        {
                            "text": prompt
                        }
                    ]
                }
            ]
        }
        
        async with httpx.AsyncClient() as client:
            response = await client.post(url, headers=headers, json=payload, timeout=10.0)
            
            if response.status_code == 200:
                result = response.json()
                return result['candidates'][0]['content']['parts'][0]['text']
            else:
                return f"A camisa do {time} carrega história e tradição do futebol brasileiro."
                
    except Exception as e:
        logging.error(f"Erro na API Gemini: {e}")
        return f"A camisa do {time} carrega história e tradição do futebol brasileiro."
    """

# ===== INTEGRAÇÃO MERCADO PAGO (SIMULADA) =====
async def criar_pagamento_pix(valor: float, participacao_id: str) -> PagamentoResponse:
    """
    🔑 INTEGRAÇÃO MERCADO PAGO - ALTERE AQUI PARA USAR SUAS CREDENCIAIS REAIS
    
    Para usar a API real do Mercado Pago, descomente e configure:
    1. Substitua MERCADO_PAGO_ACCESS_TOKEN pelo seu token real
    2. Descomente o código de requisição HTTP real
    3. Comente o return simulado abaixo
    """
    
    # ===== CÓDIGO SIMULADO (REMOVER EM PRODUÇÃO) =====
    payment_id = f"MP_DEMO_{uuid.uuid4().hex[:10]}"
    qr_code = f"00020101021126580014br.gov.bcb.pix2536example.com/pix/{payment_id}5204000053039865802BR5925RIFAS OFICIAIS LTDA6009SAO PAULO62{len(participacao_id):02d}{participacao_id}6304"
    
    return PagamentoResponse(
        payment_id=payment_id,
        qr_code=qr_code,
        qr_code_base64="iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAYAAAAfFcSJAAAADUlEQVR42mNkYPhfDwAChwGA60e6kgAAAABJRU5ErkJggg==",
        valor=valor,
        status="pending"
    )
    
    # ===== CÓDIGO REAL PARA MERCADO PAGO (DESCOMENTE QUANDO TIVER AS CREDENCIAIS) =====
    """
    try:
        url = "https://api.mercadopago.com/v1/payments"
        headers = {
            'Authorization': f'Bearer {MERCADO_PAGO_ACCESS_TOKEN}',  # 🔑 SEU TOKEN REAL AQUI
            'Content-Type': 'application/json'
        }
        
        payload = {
            "transaction_amount": valor,
            "description": f"Rifa Camisa Oficial - Participação {participacao_id}",
            "payment_method_id": "pix",
            "payer": {
                "email": "test@test.com"
            }
        }
        
        async with httpx.AsyncClient() as client:
            response = await client.post(url, headers=headers, json=payload, timeout=10.0)
            
            if response.status_code == 201:
                result = response.json()
                return PagamentoResponse(
                    payment_id=result['id'],
                    qr_code=result['point_of_interaction']['transaction_data']['qr_code'],
                    qr_code_base64=result['point_of_interaction']['transaction_data']['qr_code_base64'],
                    valor=valor,
                    status=result['status']
                )
            else:
                raise HTTPException(status_code=400, detail="Erro ao criar pagamento")
                
    except Exception as e:
        logging.error(f"Erro na API Mercado Pago: {e}")
        raise HTTPException(status_code=500, detail="Erro interno do servidor")
    """

# ===== ROTAS DA API =====

# Usuários
@api_router.post("/usuarios", response_model=Usuario)
async def criar_usuario(usuario: UsuarioCreate):
    usuario_dict = usuario.dict()
    usuario_obj = Usuario(**usuario_dict)
    await db.usuarios.insert_one(usuario_obj.dict())
    return usuario_obj

@api_router.get("/usuarios/{usuario_id}", response_model=Usuario)
async def obter_usuario(usuario_id: str):
    usuario = await db.usuarios.find_one({"id": usuario_id})
    if not usuario:
        raise HTTPException(status_code=404, detail="Usuário não encontrado")
    return Usuario(**usuario)

# Rifas
@api_router.get("/rifas", response_model=List[Rifa])
async def listar_rifas():
    rifas = await db.rifas.find({"ativa": True}).to_list(100)
    
    # Atualiza contadores de vendidos
    for rifa in rifas:
        vendidos = await db.participacoes.count_documents({
            "rifa_id": rifa["id"],
            "status_pagamento": "aprovado"
        })
        rifa["vendidos"] = vendidos
        await db.rifas.update_one({"id": rifa["id"]}, {"$set": {"vendidos": vendidos}})
    
    return [Rifa(**rifa) for rifa in rifas]

@api_router.post("/rifas", response_model=Rifa)
async def criar_rifa(rifa: RifaCreate):
    rifa_dict = rifa.dict()
    rifa_obj = Rifa(**rifa_dict)
    await db.rifas.insert_one(rifa_obj.dict())
    return rifa_obj

@api_router.get("/rifas/{rifa_id}", response_model=Rifa)
async def obter_rifa(rifa_id: str):
    rifa = await db.rifas.find_one({"id": rifa_id})
    if not rifa:
        raise HTTPException(status_code=404, detail="Rifa não encontrada")
    
    # Atualiza contador
    vendidos = await db.participacoes.count_documents({
        "rifa_id": rifa_id,
        "status_pagamento": "aprovado"
    })
    rifa["vendidos"] = vendidos
    await db.rifas.update_one({"id": rifa_id}, {"$set": {"vendidos": vendidos}})
    
    return Rifa(**rifa)

# Participações
@api_router.post("/participacoes", response_model=dict)
async def criar_participacao(participacao: ParticipacaoCreate):
    # Verifica se a rifa existe e está ativa
    rifa = await db.rifas.find_one({"id": participacao.rifa_id, "ativa": True})
    if not rifa:
        raise HTTPException(status_code=404, detail="Rifa não encontrada ou inativa")
    
    # Verifica se ainda há números disponíveis
    numero = await gerar_numero_aleatorio(participacao.rifa_id)
    
    # Cria participação
    participacao_obj = Participacao(
        rifa_id=participacao.rifa_id,
        usuario_id=participacao.usuario_id,
        numero=numero,
        valor_pago=rifa["valor"]
    )
    
    await db.participacoes.insert_one(participacao_obj.dict())
    
    # Cria pagamento PIX
    pagamento = await criar_pagamento_pix(rifa["valor"], participacao_obj.id)
    
    # Atualiza participação com ID do pagamento
    await db.participacoes.update_one(
        {"id": participacao_obj.id},
        {"$set": {"payment_id": pagamento.payment_id}}
    )
    
    return {
        "participacao_id": participacao_obj.id,
        "numero": numero,
        "pagamento": pagamento.dict()
    }

@api_router.post("/participacoes/{participacao_id}/confirmar-pagamento")
async def confirmar_pagamento(participacao_id: str):
    """Simula confirmação de pagamento - em produção seria webhook do Mercado Pago"""
    participacao = await db.participacoes.find_one({"id": participacao_id})
    if not participacao:
        raise HTTPException(status_code=404, detail="Participação não encontrada")
    
    # Simula aprovação do pagamento
    await db.participacoes.update_one(
        {"id": participacao_id},
        {"$set": {"status_pagamento": "aprovado"}}
    )
    
    # Verifica se a rifa foi completada
    await verificar_rifa_completa(participacao["rifa_id"])
    
    return {"status": "pagamento_confirmado"}

# História das camisas
@api_router.post("/historia-camisa", response_model=HistoriaCamisa)
async def gerar_historia(time: str = ""):
    if not time:
        raise HTTPException(status_code=400, detail="Nome do time é obrigatório")
    
    # Verifica se já existe história recente
    historia_existente = await db.historias.find_one({
        "time": time,
        "gerada_em": {"$gte": datetime.utcnow() - timedelta(hours=1)}
    })
    
    if historia_existente:
        return HistoriaCamisa(**historia_existente)
    
    # Gera nova história
    texto_historia = await gerar_historia_camisa_gemini(time)
    
    historia_obj = HistoriaCamisa(time=time, historia=texto_historia)
    await db.historias.insert_one(historia_obj.dict())
    
    return historia_obj

# Ganhadores recentes
@api_router.get("/ganhadores-recentes")
async def obter_ganhadores_recentes():
    rifas_finalizadas = await db.rifas.find({
        "ativa": False,
        "ganhador_id": {"$ne": None}
    }).sort("data_sorteio", -1).limit(10).to_list(10)
    
    ganhadores = []
    for rifa in rifas_finalizadas:
        usuario = await db.usuarios.find_one({"id": rifa["ganhador_id"]})
        if usuario:
            ganhadores.append({
                "nome": usuario["nome"].split()[0] + " " + usuario["nome"].split()[-1][0] + ".",
                "cidade": usuario["cidade"],
                "estado": usuario["estado"],
                "time": rifa["time"],
                "data": rifa["data_sorteio"]
            })
    
    return ganhadores

# Status básico
@api_router.get("/")
async def root():
    return {"message": "Rifas Oficiais API - Funcionando!"}

# Include the router in the main app
app.include_router(api_router)

app.add_middleware(
    CORSMiddleware,
    allow_credentials=True,
    allow_origins=os.environ.get('CORS_ORIGINS', '*').split(','),
    allow_methods=["*"],
    allow_headers=["*"],
)

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)

# Inicialização de dados demo
@app.on_event("startup")
async def startup_event():
    # Cria rifas iniciais se não existirem
    rifas_existentes = await db.rifas.count_documents({})
    
    if rifas_existentes == 0:
        rifas_iniciais = [
            {"time": "Flamengo", "imagem_url": "https://placehold.co/600x600/C8102E/000000?text=CRF", "vendidos": 1050},
            {"time": "Corinthians", "imagem_url": "https://placehold.co/600x600/000000/FFFFFF?text=SCCP", "vendidos": 890},
            {"time": "Palmeiras", "imagem_url": "https://placehold.co/600x600/006437/FFFFFF?text=SEP", "vendidos": 1150},
            {"time": "São Paulo", "imagem_url": "https://placehold.co/600x600/FF0000/FFFFFF?text=SPFC", "vendidos": 750},
            {"time": "Vasco da Gama", "imagem_url": "https://placehold.co/600x600/000000/FFFFFF?text=CRVG", "vendidos": 420},
            {"time": "Grêmio", "imagem_url": "https://placehold.co/600x600/0D80BF/FFFFFF?text=GFPA", "vendidos": 980},
            {"time": "Internacional", "imagem_url": "https://placehold.co/600x600/C8102E/FFFFFF?text=SCI", "vendidos": 330},
            {"time": "Cruzeiro", "imagem_url": "https://placehold.co/600x600/0033A0/FFFFFF?text=CEC", "vendidos": 610},
        ]
        
        for rifa_data in rifas_iniciais:
            rifa_obj = Rifa(**rifa_data)
            await db.rifas.insert_one(rifa_obj.dict())
            
            # Simula algumas participações aprovadas para mostrar progresso
            if rifa_data["vendidos"] > 0:
                await db.rifas.update_one(
                    {"id": rifa_obj.id},
                    {"$set": {"vendidos": rifa_data["vendidos"]}}
                )
        
        logger.info("Rifas iniciais criadas")

@app.on_event("shutdown")
async def shutdown_db_client():
    client.close()