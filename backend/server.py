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
import hashlib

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
    senha_hash: Optional[str] = None
    criado_em: datetime = Field(default_factory=datetime.utcnow)
    ultima_compra: Optional[datetime] = None
    total_compras: int = 0
    total_gasto: float = 0.0

class UsuarioCreate(BaseModel):
    nome: str
    email: EmailStr
    cpf: str
    telefone: str
    cidade: str
    estado: str
    senha: Optional[str] = None

class UsuarioLogin(BaseModel):
    email: EmailStr
    senha: str

class UsuarioResponse(BaseModel):
    id: str
    nome: str
    email: str
    cpf: str
    telefone: str
    cidade: str
    estado: str
    criado_em: datetime
    ultima_compra: Optional[datetime]
    total_compras: int
    total_gasto: float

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
    percentual_vendido: float = 0.0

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
    aprovada_em: Optional[datetime] = None
    time_nome: Optional[str] = None

class ParticipacaoCreate(BaseModel):
    rifa_id: str
    usuario_id: str

class ParticipacaoResponse(BaseModel):
    id: str
    rifa_id: str
    usuario_id: str
    numero: int
    valor_pago: float
    status_pagamento: str
    payment_id: Optional[str]
    criada_em: datetime
    aprovada_em: Optional[datetime]
    time_nome: str
    rifa_time: str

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

class DashboardCliente(BaseModel):
    usuario: UsuarioResponse
    participacoes_ativas: List[ParticipacaoResponse]
    historico_compras: List[ParticipacaoResponse]
    estatisticas: dict

class LoginResponse(BaseModel):
    token: str
    usuario: UsuarioResponse

# ===== FUNÇÕES AUXILIARES =====
def hash_senha(senha: str) -> str:
    """Gera hash da senha"""
    return hashlib.sha256(senha.encode()).hexdigest()

def verificar_senha(senha: str, hash_armazenado: str) -> bool:
    """Verifica se a senha está correta"""
    return hash_senha(senha) == hash_armazenado

def gerar_token(usuario_id: str) -> str:
    """Gera token simples para autenticação"""
    return f"token_{usuario_id}_{int(datetime.now().timestamp())}"

async def obter_usuario_por_token(token: str) -> Optional[dict]:
    """Obtém usuário pelo token"""
    try:
        usuario_id = token.split('_')[1]
        usuario = await db.usuarios.find_one({"id": usuario_id})
        return usuario
    except:
        return None

async def gerar_numero_aleatorio(rifa_id: str) -> int:
    """Gera um número aleatório não usado para a rifa"""
    participacoes = await db.participacoes.find({"rifa_id": rifa_id}).to_list(1200)
    numeros_usados = {p["numero"] for p in participacoes}
    
    numeros_disponiveis = set(range(1, 1201)) - numeros_usados
    if not numeros_disponiveis:
        raise HTTPException(status_code=400, detail="Todos os números já foram vendidos")
    
    return random.choice(list(numeros_disponiveis))

async def atualizar_progresso_rifa(rifa_id: str):
    """Atualiza o progresso da rifa baseado nas participações aprovadas"""
    participacoes_aprovadas = await db.participacoes.count_documents({
        "rifa_id": rifa_id, 
        "status_pagamento": "aprovado"
    })
    
    rifa = await db.rifas.find_one({"id": rifa_id})
    if rifa:
        percentual = (participacoes_aprovadas / rifa["total"]) * 100
        
        await db.rifas.update_one(
            {"id": rifa_id},
            {
                "$set": {
                    "vendidos": participacoes_aprovadas,
                    "percentual_vendido": round(percentual, 2)
                }
            }
        )
        
        # Se completou, realiza sorteio
        if participacoes_aprovadas >= rifa["total"]:
            await realizar_sorteio(rifa_id)

async def realizar_sorteio(rifa_id: str):
    """Realiza o sorteio da rifa"""
    participacoes = await db.participacoes.find({
        "rifa_id": rifa_id, 
        "status_pagamento": "aprovado"
    }).to_list(1200)
    
    if participacoes:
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

async def atualizar_estatisticas_usuario(usuario_id: str):
    """Atualiza estatísticas do usuário"""
    participacoes = await db.participacoes.find({
        "usuario_id": usuario_id,
        "status_pagamento": "aprovado"
    }).to_list(1000)
    
    total_compras = len(participacoes)
    total_gasto = sum(p["valor_pago"] for p in participacoes)
    ultima_compra = max([p["aprovada_em"] for p in participacoes], default=None)
    
    await db.usuarios.update_one(
        {"id": usuario_id},
        {
            "$set": {
                "total_compras": total_compras,
                "total_gasto": total_gasto,
                "ultima_compra": ultima_compra
            }
        }
    )

# ===== INTEGRAÇÃO GEMINI API (SIMULADA) =====
async def gerar_historia_camisa_gemini(time: str) -> str:
    """
    🔑 INTEGRAÇÃO GEMINI API - ALTERE AQUI PARA USAR SUA CHAVE REAL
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

# ===== INTEGRAÇÃO MERCADO PAGO (SIMULADA) =====
async def criar_pagamento_pix(valor: float, participacao_id: str) -> PagamentoResponse:
    """
    🔑 INTEGRAÇÃO MERCADO PAGO - ALTERE AQUI PARA USAR SUAS CREDENCIAIS REAIS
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

# ===== ROTAS DE AUTENTICAÇÃO =====

@api_router.post("/auth/cadastro", response_model=LoginResponse)
async def cadastrar_usuario(usuario_data: UsuarioCreate):
    # Verifica se email já existe
    usuario_existente = await db.usuarios.find_one({"email": usuario_data.email})
    if usuario_existente:
        raise HTTPException(status_code=400, detail="Email já cadastrado")
    
    # Verifica se CPF já existe
    cpf_existente = await db.usuarios.find_one({"cpf": usuario_data.cpf})
    if cpf_existente:
        raise HTTPException(status_code=400, detail="CPF já cadastrado")
    
    # Cria usuário
    usuario_dict = usuario_data.dict()
    if usuario_data.senha:
        usuario_dict["senha_hash"] = hash_senha(usuario_data.senha)
    del usuario_dict["senha"]
    
    usuario_obj = Usuario(**usuario_dict)
    await db.usuarios.insert_one(usuario_obj.dict())
    
    # Gera token
    token = gerar_token(usuario_obj.id)
    
    return LoginResponse(
        token=token,
        usuario=UsuarioResponse(**usuario_obj.dict())
    )

@api_router.post("/auth/login", response_model=LoginResponse)
async def fazer_login(login_data: UsuarioLogin):
    usuario = await db.usuarios.find_one({"email": login_data.email})
    if not usuario:
        raise HTTPException(status_code=401, detail="Email ou senha incorretos")
    
    if not usuario.get("senha_hash") or not verificar_senha(login_data.senha, usuario["senha_hash"]):
        raise HTTPException(status_code=401, detail="Email ou senha incorretos")
    
    token = gerar_token(usuario["id"])
    
    return LoginResponse(
        token=token,
        usuario=UsuarioResponse(**usuario)
    )

@api_router.get("/auth/perfil", response_model=UsuarioResponse)
async def obter_perfil(authorization: HTTPAuthorizationCredentials = Depends(security)):
    token = authorization.credentials
    usuario = await obter_usuario_por_token(token)
    
    if not usuario:
        raise HTTPException(status_code=401, detail="Token inválido")
    
    return UsuarioResponse(**usuario)

# ===== ROTAS DE USUÁRIOS =====

@api_router.post("/usuarios", response_model=Usuario)
async def criar_usuario(usuario: UsuarioCreate):
    # Para compatibilidade - sem senha
    usuario_dict = usuario.dict()
    if "senha" in usuario_dict:
        del usuario_dict["senha"]
    
    usuario_obj = Usuario(**usuario_dict)
    await db.usuarios.insert_one(usuario_obj.dict())
    return usuario_obj

@api_router.get("/usuarios/{usuario_id}", response_model=Usuario)
async def obter_usuario(usuario_id: str):
    usuario = await db.usuarios.find_one({"id": usuario_id})
    if not usuario:
        raise HTTPException(status_code=404, detail="Usuário não encontrado")
    return Usuario(**usuario)

# ===== ROTAS DE RIFAS =====

@api_router.get("/rifas", response_model=List[Rifa])
async def listar_rifas():
    rifas = await db.rifas.find({"ativa": True}).to_list(100)
    
    # Atualiza contadores de vendidos para todas as rifas
    for rifa in rifas:
        await atualizar_progresso_rifa(rifa["id"])
    
    # Busca rifas atualizadas
    rifas_atualizadas = await db.rifas.find({"ativa": True}).to_list(100)
    return [Rifa(**rifa) for rifa in rifas_atualizadas]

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
    
    # Atualiza progresso
    await atualizar_progresso_rifa(rifa_id)
    
    # Busca rifa atualizada
    rifa_atualizada = await db.rifas.find_one({"id": rifa_id})
    return Rifa(**rifa_atualizada)

# ===== ROTAS DE PARTICIPAÇÕES =====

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
        valor_pago=rifa["valor"],
        time_nome=rifa["time"]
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
        {
            "$set": {
                "status_pagamento": "aprovado",
                "aprovada_em": datetime.utcnow()
            }
        }
    )
    
    # Atualiza progresso da rifa
    await atualizar_progresso_rifa(participacao["rifa_id"])
    
    # Atualiza estatísticas do usuário
    await atualizar_estatisticas_usuario(participacao["usuario_id"])
    
    return {"status": "pagamento_confirmado"}

# ===== ROTAS DO DASHBOARD DO CLIENTE =====

@api_router.get("/cliente/dashboard", response_model=DashboardCliente)
async def obter_dashboard_cliente(authorization: HTTPAuthorizationCredentials = Depends(security)):
    token = authorization.credentials
    usuario = await obter_usuario_por_token(token)
    
    if not usuario:
        raise HTTPException(status_code=401, detail="Token inválido")
    
    # Atualiza estatísticas do usuário
    await atualizar_estatisticas_usuario(usuario["id"])
    usuario_atualizado = await db.usuarios.find_one({"id": usuario["id"]})
    
    # Busca participações ativas (rifas ainda em andamento)
    participacoes_ativas = []
    participacoes_db = await db.participacoes.find({
        "usuario_id": usuario["id"],
        "status_pagamento": "aprovado"
    }).to_list(1000)
    
    for participacao in participacoes_db:
        rifa = await db.rifas.find_one({"id": participacao["rifa_id"]})
        if rifa and rifa["ativa"]:
            participacao_response = ParticipacaoResponse(
                **participacao,
                rifa_time=rifa["time"]
            )
            participacoes_ativas.append(participacao_response)
    
    # Busca histórico completo de compras
    historico_compras = []
    for participacao in participacoes_db:
        rifa = await db.rifas.find_one({"id": participacao["rifa_id"]})
        if rifa:
            participacao_response = ParticipacaoResponse(
                **participacao,
                rifa_time=rifa["time"]
            )
            historico_compras.append(participacao_response)
    
    # Ordena por data mais recente
    historico_compras.sort(key=lambda x: x.criada_em, reverse=True)
    
    # Estatísticas
    rifas_ganhas = await db.rifas.count_documents({"ganhador_id": usuario["id"]})
    
    estatisticas = {
        "total_participacoes": len(historico_compras),
        "participacoes_ativas": len(participacoes_ativas),
        "total_investido": usuario_atualizado["total_gasto"],
        "rifas_ganhas": rifas_ganhas,
        "ultima_compra": usuario_atualizado.get("ultima_compra")
    }
    
    return DashboardCliente(
        usuario=UsuarioResponse(**usuario_atualizado),
        participacoes_ativas=participacoes_ativas,
        historico_compras=historico_compras[:20],  # Últimas 20 compras
        estatisticas=estatisticas
    )

@api_router.get("/cliente/participacoes", response_model=List[ParticipacaoResponse])
async def listar_participacoes_cliente(authorization: HTTPAuthorizationCredentials = Depends(security)):
    token = authorization.credentials
    usuario = await obter_usuario_por_token(token)
    
    if not usuario:
        raise HTTPException(status_code=401, detail="Token inválido")
    
    participacoes = await db.participacoes.find({
        "usuario_id": usuario["id"]
    }).sort("criada_em", -1).to_list(100)
    
    resultado = []
    for participacao in participacoes:
        rifa = await db.rifas.find_one({"id": participacao["rifa_id"]})
        if rifa:
            participacao_response = ParticipacaoResponse(
                **participacao,
                rifa_time=rifa["time"]
            )
            resultado.append(participacao_response)
    
    return resultado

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
            {"time": "Flamengo", "imagem_url": "https://placehold.co/600x600/C8102E/000000?text=CRF", "vendidos": 350},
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
            rifa_obj.percentual_vendido = (rifa_data["vendidos"] / 1200) * 100
            await db.rifas.insert_one(rifa_obj.dict())
        
        logger.info("Rifas iniciais criadas com progresso simulado")

@app.on_event("shutdown")
async def shutdown_db_client():
    client.close()