from fastapi import FastAPI, APIRouter, HTTPException
from dotenv import load_dotenv
from starlette.middleware.cors import CORSMiddleware
from motor.motor_asyncio import AsyncIOMotorClient
import os
import logging
from pathlib import Path
from pydantic import BaseModel, Field
from typing import List, Optional, Dict, Any
from datetime import datetime
from bson import ObjectId

ROOT_DIR = Path(__file__).parent
load_dotenv(ROOT_DIR / '.env')

mongo_url = os.environ['MONGO_URL']
client = AsyncIOMotorClient(mongo_url)
db = client[os.environ['DB_NAME']]

app = FastAPI()
api_router = APIRouter(prefix="/api")

def serialize_doc(doc):
    if doc and '_id' in doc:
        doc['_id'] = str(doc['_id'])
    return doc

class Miembro(BaseModel):
    id: str
    nombre: str
    color: str = "#4F46E5"

class GrupoCreate(BaseModel):
    nombre: str
    miembros: List[Miembro]

class Grupo(BaseModel):
    id: str = Field(alias="_id")
    nombre: str
    miembros: List[Miembro]
    createdAt: datetime

    class Config:
        populate_by_name = True

class Participante(BaseModel):
    id: str
    nombre: str

class EventoCreate(BaseModel):
    nombre: str
    descripcion: Optional[str] = ""
    fecha: datetime
    grupo_id: Optional[str] = None
    participantes: List[Participante] = []

class Evento(BaseModel):
    id: str = Field(alias="_id")
    nombre: str
    descripcion: Optional[str] = ""
    fecha: datetime
    grupo_id: Optional[str] = None
    participantes: List[Participante]
    createdAt: datetime

    class Config:
        populate_by_name = True

class Pagador(BaseModel):
    id: str
    nombre: str

class Division(BaseModel):
    persona_id: str
    persona_nombre: str
    tipo: str
    valor: float
    monto_final: float

class GastoCreate(BaseModel):
    descripcion: str
    monto_total: float
    pagador: Pagador
    evento_id: Optional[str] = None
    grupo_id: Optional[str] = None
    divisiones: List[Division]
    fecha: datetime

class Gasto(BaseModel):
    id: str = Field(alias="_id")
    descripcion: str
    monto_total: float
    pagador: Pagador
    evento_id: Optional[str] = None
    grupo_id: Optional[str] = None
    divisiones: List[Division]
    fecha: datetime
    createdAt: datetime

    class Config:
        populate_by_name = True

class Balance(BaseModel):
    persona: str
    debe_a: str
    monto: float

class ResumenResponse(BaseModel):
    titulo: str
    total_gastado: float
    gastos: List[Dict[str, Any]]
    balances: List[Balance]
    texto_compartir: str

@api_router.post("/grupos", response_model=Grupo)
async def crear_grupo(grupo: GrupoCreate):
    grupo_dict = grupo.dict()
    grupo_dict['createdAt'] = datetime.utcnow()
    result = await db.grupos.insert_one(grupo_dict)
    grupo_dict['_id'] = str(result.inserted_id)
    return Grupo(**grupo_dict)

@api_router.get("/grupos", response_model=List[Grupo])
async def listar_grupos():
    grupos = await db.grupos.find().sort('createdAt', -1).to_list(1000)
    return [Grupo(**serialize_doc(grupo)) for grupo in grupos]

@api_router.get("/grupos/{grupo_id}", response_model=Grupo)
async def obtener_grupo(grupo_id: str):
    try:
        grupo = await db.grupos.find_one({'_id': ObjectId(grupo_id)})
        if not grupo:
            raise HTTPException(status_code=404, detail="Grupo no encontrado")
        return Grupo(**serialize_doc(grupo))
    except Exception as e:
        raise HTTPException(status_code=400, detail=str(e))

@api_router.put("/grupos/{grupo_id}", response_model=Grupo)
async def actualizar_grupo(grupo_id: str, grupo: GrupoCreate):
    try:
        grupo_dict = grupo.dict()
        result = await db.grupos.update_one({'_id': ObjectId(grupo_id)}, {'$set': grupo_dict})
        if result.matched_count == 0:
            raise HTTPException(status_code=404, detail="Grupo no encontrado")
        grupo_actualizado = await db.grupos.find_one({'_id': ObjectId(grupo_id)})
        return Grupo(**serialize_doc(grupo_actualizado))
    except Exception as e:
        raise HTTPException(status_code=400, detail=str(e))

@api_router.delete("/grupos/{grupo_id}")
async def eliminar_grupo(grupo_id: str):
    try:
        await db.gastos.delete_many({'grupo_id': grupo_id})
        result = await db.grupos.delete_one({'_id': ObjectId(grupo_id)})
        if result.deleted_count == 0:
            raise HTTPException(status_code=404, detail="Grupo no encontrado")
        return {"message": "Grupo y sus gastos eliminados exitosamente"}
    except Exception as e:
        raise HTTPException(status_code=400, detail=str(e))

@api_router.post("/eventos", response_model=Evento)
async def crear_evento(evento: EventoCreate):
    evento_dict = evento.dict()
    evento_dict['createdAt'] = datetime.utcnow()
    result = await db.eventos.insert_one(evento_dict)
    evento_dict['_id'] = str(result.inserted_id)
    return Evento(**evento_dict)

@api_router.get("/eventos", response_model=List[Evento])
async def listar_eventos():
    eventos = await db.eventos.find().sort('fecha', -1).to_list(1000)
    return [Evento(**serialize_doc(evento)) for evento in eventos]

@api_router.get("/eventos/{evento_id}", response_model=Evento)
async def obtener_evento(evento_id: str):
    try:
        evento = await db.eventos.find_one({'_id': ObjectId(evento_id)})
        if not evento:
            raise HTTPException(status_code=404, detail="Evento no encontrado")
        return Evento(**serialize_doc(evento))
    except Exception as e:
        raise HTTPException(status_code=400, detail=str(e))

@api_router.put("/eventos/{evento_id}", response_model=Evento)
async def actualizar_evento(evento_id: str, evento: EventoCreate):
    try:
        evento_dict = evento.dict()
        result = await db.eventos.update_one({'_id': ObjectId(evento_id)}, {'$set': evento_dict})
        if result.matched_count == 0:
            raise HTTPException(status_code=404, detail="Evento no encontrado")
        evento_actualizado = await db.eventos.find_one({'_id': ObjectId(evento_id)})
        return Evento(**serialize_doc(evento_actualizado))
    except Exception as e:
        raise HTTPException(status_code=400, detail=str(e))

@api_router.delete("/eventos/{evento_id}")
async def eliminar_evento(evento_id: str):
    try:
        await db.gastos.delete_many({'evento_id': evento_id})
        result = await db.eventos.delete_one({'_id': ObjectId(evento_id)})
        if result.deleted_count == 0:
            raise HTTPException(status_code=404, detail="Evento no encontrado")
        return {"message": "Evento y sus gastos eliminados exitosamente"}
    except Exception as e:
        raise HTTPException(status_code=400, detail=str(e))

@api_router.post("/gastos", response_model=Gasto)
async def crear_gasto(gasto: GastoCreate):
    gasto_dict = gasto.dict()
    gasto_dict['createdAt'] = datetime.utcnow()
    result = await db.gastos.insert_one(gasto_dict)
    gasto_dict['_id'] = str(result.inserted_id)
    return Gasto(**gasto_dict)

@api_router.get("/gastos", response_model=List[Gasto])
async def listar_gastos(evento_id: Optional[str] = None, grupo_id: Optional[str] = None):
    query = {}
    if evento_id:
        query['evento_id'] = evento_id
    if grupo_id:
        query['grupo_id'] = grupo_id
    gastos = await db.gastos.find(query).sort('fecha', -1).to_list(1000)
    return [Gasto(**serialize_doc(gasto)) for gasto in gastos]

@api_router.get("/gastos/{gasto_id}", response_model=Gasto)
async def obtener_gasto(gasto_id: str):
    try:
        gasto = await db.gastos.find_one({'_id': ObjectId(gasto_id)})
        if not gasto:
            raise HTTPException(status_code=404, detail="Gasto no encontrado")
        return Gasto(**serialize_doc(gasto))
    except Exception as e:
        raise HTTPException(status_code=400, detail=str(e))

@api_router.delete("/gastos/{gasto_id}")
async def eliminar_gasto(gasto_id: str):
    try:
        result = await db.gastos.delete_one({'_id': ObjectId(gasto_id)})
        if result.deleted_count == 0:
            raise HTTPException(status_code=404, detail="Gasto no encontrado")
        return {"message": "Gasto eliminado exitosamente"}
    except Exception as e:
        raise HTTPException(status_code=400, detail=str(e))

@api_router.get("/balances", response_model=List[Balance])
async def calcular_balances(evento_id: Optional[str] = None, grupo_id: Optional[str] = None):
    query = {}
    if evento_id:
        query['evento_id'] = evento_id
    if grupo_id:
        query['grupo_id'] = grupo_id
    gastos = await db.gastos.find(query).to_list(1000)
    saldos = {}
    for gasto in gastos:
        pagador_id = gasto['pagador']['id']
        pagador_nombre = gasto['pagador']['nombre']
        if pagador_id not in saldos:
            saldos[pagador_id] = {'nombre': pagador_nombre, 'saldo': 0}
        saldos[pagador_id]['saldo'] += gasto['monto_total']
        for division in gasto['divisiones']:
            persona_id = division['persona_id']
            persona_nombre = division['persona_nombre']
            monto_debe = division['monto_final']
            if persona_id not in saldos:
                saldos[persona_id] = {'nombre': persona_nombre, 'saldo': 0}
            saldos[persona_id]['saldo'] -= monto_debe
    acreedores = [(pid, data) for pid, data in saldos.items() if data['saldo'] > 0.01]
    deudores = [(pid, data) for pid, data in saldos.items() if data['saldo'] < -0.01]
    balances = []
    for deudor_id, deudor_data in deudores:
        deuda = abs(deudor_data['saldo'])
        for acreedor_id, acreedor_data in acreedores:
            if deuda < 0.01:
                break
            credito = acreedor_data['saldo']
            if credito < 0.01:
                continue
            monto_pago = min(deuda, credito)
            balances.append(Balance(persona=deudor_data['nombre'], debe_a=acreedor_data['nombre'], monto=round(monto_pago, 2)))
            deuda -= monto_pago
            acreedor_data['saldo'] -= monto_pago
    return balances

@api_router.get("/resumen", response_model=ResumenResponse)
async def generar_resumen(evento_id: Optional[str] = None, grupo_id: Optional[str] = None):
    query = {}
    titulo = "Resumen de Gastos"
    if evento_id:
        query['evento_id'] = evento_id
        evento = await db.eventos.find_one({'_id': ObjectId(evento_id)})
        if evento:
            titulo = f"Resumen: {evento['nombre']}"
    elif grupo_id:
        query['grupo_id'] = grupo_id
        grupo = await db.grupos.find_one({'_id': ObjectId(grupo_id)})
        if grupo:
            titulo = f"Resumen: {grupo['nombre']}"
    gastos = await db.gastos.find(query).sort('fecha', -1).to_list(1000)
    total_gastado = sum(gasto['monto_total'] for gasto in gastos)
    gastos_formateados = [{'descripcion': g['descripcion'], 'monto': g['monto_total'], 'pagador': g['pagador']['nombre']} for g in gastos]
    balances = await calcular_balances(evento_id, grupo_id)
    texto = f"📊 {titulo}\n\n💰 Total gastado: ${total_gastado:.2f}\n\n📝 Gastos:\n"
    for gasto in gastos_formateados:
        texto += f"  • {gasto['descripcion']}: ${gasto['monto']:.2f} (pagó {gasto['pagador']})\n"
    if balances:
        texto += "\n💸 Ajustes necesarios:\n"
        for balance in balances:
            texto += f"  • {balance.persona} debe ${balance.monto:.2f} a {balance.debe_a}\n"
    else:
        texto += "\n✅ ¡Todo está balanceado!\n"
    return ResumenResponse(titulo=titulo, total_gastado=total_gastado, gastos=gastos_formateados, balances=balances, texto_compartir=texto)

app.include_router(api_router)
app.add_middleware(CORSMiddleware, allow_credentials=True, allow_origins=["*"], allow_methods=["*"], allow_headers=["*"])

logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(name)s - %(levelname)s - %(message)s')
logger = logging.getLogger(__name__)

@app.on_event("shutdown")
async def shutdown_db_client():
    client.close()
