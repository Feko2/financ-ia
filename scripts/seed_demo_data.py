"""
Seed the database with realistic demo data, bypassing the LLM pipeline.
Run inside the backend container or locally with DB access:
  docker compose exec backend python scripts/seed_demo_data.py
"""

import json
import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "backend"))

import psycopg2

DB_URL = os.environ.get(
    "DATABASE_URL",
    "postgresql://financia:financia_dev@localhost:5432/financia",
)
parsed = DB_URL.replace("postgresql+asyncpg://", "postgresql://")

conn = psycopg2.connect(parsed)
conn.autocommit = False
cur = conn.cursor()

# ---------------------------------------------------------------------------
# Clean existing data (preserving schema)
# ---------------------------------------------------------------------------
for tbl in [
    "regulatory_changes", "obligations", "risk_signals",
    "entity_mentions", "sentiment_scores", "embeddings", "entities", "documents",
]:
    cur.execute(f"DELETE FROM {tbl}")

# Reset sequences
for tbl in [
    "documents", "entities", "embeddings", "sentiment_scores",
    "entity_mentions", "risk_signals", "obligations", "regulatory_changes",
]:
    cur.execute(f"ALTER SEQUENCE {tbl}_id_seq RESTART WITH 1")

# ---------------------------------------------------------------------------
# 1. DOCUMENTS (market + regulatory)
# ---------------------------------------------------------------------------
documents = [
    # --- Market documents ---
    {
        "source": "banxico", "module": "market", "doc_type": "press_release",
        "title": "Banco de México aumenta la tasa de interés objetivo en 25 puntos base",
        "summary": "Banxico incrementó la tasa de referencia al 11.25%, citando presiones inflacionarias persistentes en alimentos y energéticos. La Junta de Gobierno señaló riesgos al alza para la inflación y reiteró su compromiso con la estabilidad de precios.",
        "url": "https://www.banxico.org.mx/publicaciones-y-prensa/anuncios-de-las-decisiones-de-politica-monetaria",
        "publication_date": "2026-02-15 10:00:00",
        "processing_status": "completed",
    },
    {
        "source": "news", "module": "market", "doc_type": "news_article",
        "title": "CEMEX enfrenta presión por costos energéticos y tipo de cambio desfavorable",
        "summary": "CEMEX reportó resultados mixtos en el Q4 2025: ingresos crecieron 3% pero márgenes se comprimieron por altos costos de energía y depreciación del peso. La empresa mantiene su guía de EBITDA pero advierte sobre volatilidad en mercados emergentes.",
        "url": "https://www.eleconomista.com.mx/mercados/cemex-resultados",
        "publication_date": "2026-02-20 14:30:00",
        "processing_status": "completed",
    },
    {
        "source": "news", "module": "market", "doc_type": "news_article",
        "title": "Nearshoring impulsa récord en inversión extranjera directa en México",
        "summary": "México recibió USD 39,400M en IED durante 2025, impulsado por el nearshoring. Los sectores de manufactura avanzada y tecnología lideraron, con Nuevo León, Jalisco y Estado de México como principales receptores. Analistas proyectan que la tendencia se acelerará en 2026.",
        "url": "https://www.eleconomista.com.mx/economia/nearshoring-ied",
        "publication_date": "2026-03-01 09:00:00",
        "processing_status": "completed",
    },
    {
        "source": "bmv", "module": "market", "doc_type": "quarterly_report",
        "title": "Grupo Financiero Banorte - Reporte Q4 2025",
        "summary": "Banorte reportó utilidad neta de MXN 14,200M en Q4 2025, un incremento del 8% interanual. El ROE alcanzó 21.3% y la cartera de crédito creció 12%. El banco destacó su expansión en banca digital con 2M de nuevos usuarios en su app.",
        "url": "https://www.bmv.com.mx/es/emisoras/informacion-financiera",
        "publication_date": "2026-02-28 08:00:00",
        "processing_status": "completed",
    },
    {
        "source": "news", "module": "market", "doc_type": "news_article",
        "title": "Peso mexicano alcanza máximo de 6 meses frente al dólar",
        "summary": "El peso se apreció a 16.85 por dólar, su mejor nivel desde septiembre 2025, impulsado por el carry trade y flujos de nearshoring. Analistas advierten que la fortaleza podría ser temporal ante riesgos geopolíticos y la política monetaria de la Fed.",
        "url": "https://www.elfinanciero.com.mx/mercados/tipo-de-cambio",
        "publication_date": "2026-03-05 11:00:00",
        "processing_status": "completed",
    },
    {
        "source": "banxico", "module": "market", "doc_type": "report",
        "title": "Reporte sobre el Sistema Financiero - Febrero 2026",
        "summary": "Banxico identifica riesgos sistémicos moderados: aumento en morosidad de créditos al consumo (3.8%), concentración en exposiciones al sector energético, y vulnerabilidades en fintechs con alta dependencia de fondeo mayorista. El sistema bancario mantiene capitalización adecuada.",
        "url": "https://www.banxico.org.mx/publicaciones-y-prensa/reportes-sobre-el-sistema-financiero",
        "publication_date": "2026-02-25 10:00:00",
        "processing_status": "completed",
    },

    # --- Regulatory documents ---
    {
        "source": "cnbv", "module": "regulatory", "doc_type": "disposicion",
        "title": "Disposiciones de carácter general aplicables a las instituciones de tecnología financiera",
        "summary": "La CNBV actualizó las disposiciones para ITFs, incluyendo nuevos requerimientos de capital mínimo, obligaciones de reporte de operaciones inusuales, y estándares reforzados de ciberseguridad. Se establece un periodo de transición de 6 meses.",
        "url": "https://www.cnbv.gob.mx/Normatividad/Disposiciones",
        "publication_date": "2026-01-15 00:00:00",
        "processing_status": "completed",
    },
    {
        "source": "banxico", "module": "regulatory", "doc_type": "circular",
        "title": "Circular 4/2026 - Disposiciones aplicables a operaciones con activos virtuales",
        "summary": "Banxico emitió nuevas reglas para instituciones que operan con activos virtuales: límites de exposición del 5% del capital, requisitos de custodia segregada, y obligaciones de divulgación de riesgos a clientes. Entrada en vigor: abril 2026.",
        "url": "https://www.banxico.org.mx/disposiciones/circulares",
        "publication_date": "2026-02-01 00:00:00",
        "processing_status": "completed",
    },
    {
        "source": "dof", "module": "regulatory", "doc_type": "decreto",
        "title": "Reforma a la Ley para Regular las Instituciones de Tecnología Financiera",
        "summary": "Se aprobaron reformas a la Ley Fintech que amplían el perímetro regulatorio para incluir plataformas DeFi y servicios de staking. Se establecen multas de hasta 100,000 UDIs por incumplimiento y se crea un registro público de proveedores de servicios cripto.",
        "url": "https://www.dof.gob.mx/nota_detalle.php",
        "publication_date": "2026-03-01 00:00:00",
        "processing_status": "completed",
    },
    {
        "source": "cnbv", "module": "regulatory", "doc_type": "disposicion",
        "title": "Lineamientos de prevención de lavado de dinero para instituciones fintech",
        "summary": "Nuevos lineamientos PLD/FT específicos para fintechs: KYC reforzado con verificación biométrica obligatoria, umbrales de monitoreo reducidos a MXN 15,000, y reportes de operaciones sospechosas dentro de 24 horas. Aplica a ITFs, SOFOMES y agregadores de pago.",
        "url": "https://www.cnbv.gob.mx/PrevencionDeLavadoDeDinero",
        "publication_date": "2026-02-10 00:00:00",
        "processing_status": "completed",
    },
]

doc_ids = []
for doc in documents:
    cur.execute("""
        INSERT INTO documents (source, module, doc_type, title, raw_text, summary, url, publication_date, processing_status)
        VALUES (%(source)s, %(module)s, %(doc_type)s, %(title)s, %(summary)s, %(summary)s, %(url)s, %(publication_date)s, %(processing_status)s)
        RETURNING id
    """, doc)
    doc_ids.append(cur.fetchone()[0])

print(f"Inserted {len(doc_ids)} documents (ids: {doc_ids})")

# ---------------------------------------------------------------------------
# 2. ENTITIES
# ---------------------------------------------------------------------------
entities = [
    {"name": "Banco de México", "entity_type": "institution", "sector": "Banca Central"},
    {"name": "CEMEX", "entity_type": "company", "sector": "Materiales de Construcción"},
    {"name": "Grupo Financiero Banorte", "entity_type": "company", "sector": "Servicios Financieros"},
    {"name": "CNBV", "entity_type": "institution", "sector": "Regulación Financiera"},
    {"name": "Peso Mexicano (MXN)", "entity_type": "sector", "sector": "Divisas"},
    {"name": "Federal Reserve", "entity_type": "institution", "sector": "Banca Central"},
    {"name": "Nuevo León", "entity_type": "sector", "sector": "Nearshoring"},
    {"name": "Bitso", "entity_type": "company", "sector": "Fintech / Cripto"},
    {"name": "Nu México", "entity_type": "company", "sector": "Fintech / Banca Digital"},
    {"name": "Mercado Pago", "entity_type": "company", "sector": "Fintech / Pagos"},
]

entity_ids = []
for ent in entities:
    cur.execute("""
        INSERT INTO entities (name, entity_type, sector)
        VALUES (%(name)s, %(entity_type)s, %(sector)s)
        RETURNING id
    """, ent)
    entity_ids.append(cur.fetchone()[0])

print(f"Inserted {len(entity_ids)} entities")

# ---------------------------------------------------------------------------
# 3. SENTIMENT SCORES (one per market document)
# ---------------------------------------------------------------------------
sentiments = [
    {"document_id": doc_ids[0], "sector": "Política Monetaria", "score": -0.3, "confidence": 0.88, "model_used": "llama3.1:8b",
     "key_phrases": json.dumps({"phrases": ["presiones inflacionarias", "riesgos al alza", "tasa de referencia al 11.25%"]})},
    {"document_id": doc_ids[1], "sector": "Materiales de Construcción", "score": -0.45, "confidence": 0.82, "model_used": "llama3.1:8b",
     "key_phrases": json.dumps({"phrases": ["costos energéticos", "depreciación del peso", "márgenes comprimidos"]})},
    {"document_id": doc_ids[2], "sector": "Nearshoring", "score": 0.72, "confidence": 0.91, "model_used": "llama3.1:8b",
     "key_phrases": json.dumps({"phrases": ["récord en IED", "nearshoring se acelerará", "manufactura avanzada"]})},
    {"document_id": doc_ids[3], "sector": "Servicios Financieros", "score": 0.55, "confidence": 0.85, "model_used": "llama3.1:8b",
     "key_phrases": json.dumps({"phrases": ["utilidad neta incremento 8%", "ROE 21.3%", "expansión banca digital"]})},
    {"document_id": doc_ids[4], "sector": "Divisas", "score": 0.35, "confidence": 0.75, "model_used": "llama3.1:8b",
     "key_phrases": json.dumps({"phrases": ["máximo de 6 meses", "carry trade", "riesgos geopolíticos"]})},
    {"document_id": doc_ids[5], "sector": "Sistema Financiero", "score": -0.2, "confidence": 0.80, "model_used": "llama3.1:8b",
     "key_phrases": json.dumps({"phrases": ["riesgos sistémicos moderados", "morosidad créditos consumo", "vulnerabilidades fintechs"]})},
]

for s in sentiments:
    cur.execute("""
        INSERT INTO sentiment_scores (document_id, sector, score, confidence, model_used, key_phrases)
        VALUES (%(document_id)s, %(sector)s, %(score)s, %(confidence)s, %(model_used)s, %(key_phrases)s)
    """, s)

print(f"Inserted {len(sentiments)} sentiment scores")

# ---------------------------------------------------------------------------
# 4. ENTITY MENTIONS
# ---------------------------------------------------------------------------
mentions = [
    # Doc 1: Banxico press release
    {"document_id": doc_ids[0], "entity_id": entity_ids[0], "context_snippet": "La Junta de Gobierno del Banco de México decidió aumentar en 25 puntos base el objetivo para la Tasa de Interés Interbancaria a un día a un nivel de 11.25%.", "sentiment_score": -0.3},
    # Doc 2: CEMEX
    {"document_id": doc_ids[1], "entity_id": entity_ids[1], "context_snippet": "CEMEX reportó ingresos consolidados por USD 4,200M en Q4, un crecimiento del 3% interanual, pero los márgenes EBITDA se comprimieron 180 puntos base por mayores costos de combustible.", "sentiment_score": -0.45},
    {"document_id": doc_ids[1], "entity_id": entity_ids[4], "context_snippet": "La depreciación del peso frente al dólar impactó los resultados de CEMEX en sus operaciones internacionales.", "sentiment_score": -0.5},
    # Doc 3: Nearshoring
    {"document_id": doc_ids[2], "entity_id": entity_ids[6], "context_snippet": "Nuevo León lideró la captación de IED con USD 8,200M, seguido de Jalisco con USD 5,100M, impulsados por inversiones de Tesla, BMW y proveedores de semiconductores.", "sentiment_score": 0.8},
    # Doc 4: Banorte
    {"document_id": doc_ids[3], "entity_id": entity_ids[2], "context_snippet": "Grupo Financiero Banorte reportó utilidad neta de MXN 14,200M, con un ROE de 21.3%, consolidándose como el banco mexicano más rentable.", "sentiment_score": 0.6},
    {"document_id": doc_ids[3], "entity_id": entity_ids[8], "context_snippet": "Banorte destacó la competencia creciente de neobancos como Nu México, que alcanzó 8M de clientes en el país.", "sentiment_score": 0.4},
    # Doc 5: Peso
    {"document_id": doc_ids[4], "entity_id": entity_ids[4], "context_snippet": "El peso mexicano se apreció a 16.85 por dólar, impulsado por el diferencial de tasas y los flujos de inversión por nearshoring.", "sentiment_score": 0.4},
    {"document_id": doc_ids[4], "entity_id": entity_ids[5], "context_snippet": "La incertidumbre sobre el ritmo de recortes de tasas de la Federal Reserve mantiene cautela en mercados emergentes.", "sentiment_score": -0.2},
    # Doc 6: Sistema Financiero
    {"document_id": doc_ids[5], "entity_id": entity_ids[0], "context_snippet": "Banxico identificó vulnerabilidades en fintechs con alta dependencia de fondeo mayorista y concentración en créditos al consumo.", "sentiment_score": -0.25},
    {"document_id": doc_ids[5], "entity_id": entity_ids[7], "context_snippet": "Exchanges de criptoactivos como Bitso enfrentan presión regulatoria creciente y nuevos requisitos de reservas.", "sentiment_score": -0.3},
    {"document_id": doc_ids[5], "entity_id": entity_ids[9], "context_snippet": "Mercado Pago expandió agresivamente su cartera de créditos a PyMEs, generando inquietud sobre la calidad crediticia.", "sentiment_score": -0.15},
]

for m in mentions:
    cur.execute("""
        INSERT INTO entity_mentions (document_id, entity_id, context_snippet, sentiment_score)
        VALUES (%(document_id)s, %(entity_id)s, %(context_snippet)s, %(sentiment_score)s)
    """, m)

print(f"Inserted {len(mentions)} entity mentions")

# ---------------------------------------------------------------------------
# 5. RISK SIGNALS
# ---------------------------------------------------------------------------
risks = [
    {"document_id": doc_ids[0], "text": "Presiones inflacionarias persistentes en alimentos y energéticos podrían requerir mayores incrementos en tasas, impactando el costo de financiamiento para empresas y consumidores.", "category": "market", "severity": "high"},
    {"document_id": doc_ids[1], "text": "Compresión de márgenes EBITDA de CEMEX por 180 pb sugiere vulnerabilidad del sector construcción ante shocks energéticos.", "category": "market", "severity": "medium"},
    {"document_id": doc_ids[1], "text": "Exposición cambiaria significativa: 60% de ingresos de CEMEX provienen de mercados internacionales.", "category": "fx", "severity": "high"},
    {"document_id": doc_ids[3], "text": "Concentración de cartera de crédito en sector vivienda (35%) representa riesgo ante desaceleración inmobiliaria.", "category": "credit", "severity": "medium"},
    {"document_id": doc_ids[4], "text": "Reversión abrupta del carry trade podría provocar depreciación acelerada del peso si la Fed cambia su postura.", "category": "fx", "severity": "critical"},
    {"document_id": doc_ids[5], "text": "Aumento en morosidad de créditos al consumo a 3.8% indica deterioro en calidad de activos del sistema.", "category": "credit", "severity": "high"},
    {"document_id": doc_ids[5], "text": "Fintechs con alta dependencia de fondeo mayorista son vulnerables a restricciones de liquidez.", "category": "liquidity", "severity": "high"},
    {"document_id": doc_ids[5], "text": "Concentración en exposiciones al sector energético genera riesgo sistémico ante caída en precios del petróleo.", "category": "market", "severity": "medium"},
    {"document_id": doc_ids[2], "text": "Dependencia excesiva del nearshoring en pocos estados genera riesgo de concentración geográfica.", "category": "operational", "severity": "low"},
    {"document_id": doc_ids[4], "text": "Riesgos geopolíticos globales y tensiones comerciales podrían revertir flujos de inversión.", "category": "market", "severity": "medium"},
]

for r in risks:
    cur.execute("""
        INSERT INTO risk_signals (document_id, text, category, severity)
        VALUES (%(document_id)s, %(text)s, %(category)s, %(severity)s)
    """, r)

print(f"Inserted {len(risks)} risk signals")

# ---------------------------------------------------------------------------
# 6. OBLIGATIONS (from regulatory documents)
# ---------------------------------------------------------------------------
obligations = [
    # Doc 7: CNBV ITF disposiciones
    {"document_id": doc_ids[6], "text": "Las ITFs deberán mantener un capital mínimo equivalente a 500,000 UDIs para operaciones de fondeo colectivo y 700,000 UDIs para instituciones de pagos electrónicos.", "obligation_type": "requirement", "affected_entity_type": "Instituciones de Tecnología Financiera (ITF)", "deadline": "2026-07-15", "frequency": "permanente", "severity": "high"},
    {"document_id": doc_ids[6], "text": "Reportar mensualmente a la CNBV el volumen de operaciones, número de clientes activos, y saldos en cuentas de recursos de clientes.", "obligation_type": "reporting", "affected_entity_type": "Instituciones de Tecnología Financiera (ITF)", "deadline": "Día 10 de cada mes", "frequency": "mensual", "severity": "high"},
    {"document_id": doc_ids[6], "text": "Implementar controles de ciberseguridad conforme al estándar ISO 27001 y realizar pruebas de penetración semestrales.", "obligation_type": "requirement", "affected_entity_type": "Instituciones de Tecnología Financiera (ITF)", "deadline": "2026-07-15", "frequency": "semestral", "severity": "critical"},
    {"document_id": doc_ids[6], "text": "Divulgar a los clientes los riesgos inherentes a sus productos, incluyendo la posibilidad de pérdida total del capital invertido.", "obligation_type": "disclosure", "affected_entity_type": "Instituciones de Tecnología Financiera (ITF)", "deadline": None, "frequency": "permanente", "severity": "medium"},

    # Doc 8: Circular activos virtuales
    {"document_id": doc_ids[7], "text": "Las instituciones que operen con activos virtuales no podrán mantener exposiciones que excedan el 5% de su capital neto.", "obligation_type": "prohibition", "affected_entity_type": "Instituciones financieras / Exchanges", "deadline": "2026-04-01", "frequency": "permanente", "severity": "critical"},
    {"document_id": doc_ids[7], "text": "Los activos virtuales de clientes deberán mantenerse en cuentas de custodia segregadas, con auditoría independiente trimestral.", "obligation_type": "requirement", "affected_entity_type": "Exchanges de activos virtuales", "deadline": "2026-04-01", "frequency": "trimestral", "severity": "high"},
    {"document_id": doc_ids[7], "text": "Informar al cliente por escrito sobre la volatilidad histórica, riesgos de liquidez y ausencia de garantía gubernamental de los activos virtuales.", "obligation_type": "disclosure", "affected_entity_type": "Exchanges de activos virtuales", "deadline": None, "frequency": "en cada operación", "severity": "medium"},

    # Doc 9: Reforma Ley Fintech
    {"document_id": doc_ids[8], "text": "Plataformas DeFi que operen con usuarios en México deberán registrarse ante la CNBV como proveedores de servicios con activos virtuales.", "obligation_type": "requirement", "affected_entity_type": "Plataformas DeFi", "deadline": "2026-09-01", "frequency": "única vez", "severity": "critical"},
    {"document_id": doc_ids[8], "text": "Se prohíbe la oferta de servicios de staking con rendimientos garantizados a clientes minoristas.", "obligation_type": "prohibition", "affected_entity_type": "Plataformas DeFi / Exchanges", "deadline": "2026-06-01", "frequency": "permanente", "severity": "high"},
    {"document_id": doc_ids[8], "text": "Publicar trimestralmente un reporte de transparencia con métricas de operación, incidentes de seguridad y reclamaciones.", "obligation_type": "reporting", "affected_entity_type": "ITF / Proveedores de servicios cripto", "deadline": "Día 15 post-trimestre", "frequency": "trimestral", "severity": "medium"},

    # Doc 10: PLD/FT lineamientos
    {"document_id": doc_ids[9], "text": "Implementar verificación biométrica (facial + dactilar) para todos los procesos de alta de clientes.", "obligation_type": "requirement", "affected_entity_type": "ITF / SOFOMES / Agregadores de pago", "deadline": "2026-08-10", "frequency": "permanente", "severity": "high"},
    {"document_id": doc_ids[9], "text": "Monitorear y reportar operaciones sospechosas cuando el monto individual o acumulado en 30 días exceda MXN 15,000.", "obligation_type": "reporting", "affected_entity_type": "ITF / SOFOMES / Agregadores de pago", "deadline": "24 horas post-detección", "frequency": "evento", "severity": "critical"},
    {"document_id": doc_ids[9], "text": "Mantener registros de identidad y operaciones de clientes por un mínimo de 10 años.", "obligation_type": "requirement", "affected_entity_type": "ITF / SOFOMES / Agregadores de pago", "deadline": None, "frequency": "permanente", "severity": "high"},
    {"document_id": doc_ids[9], "text": "Designar un oficial de cumplimiento PLD/FT con certificación vigente ante la CNBV.", "obligation_type": "governance", "affected_entity_type": "ITF / SOFOMES / Agregadores de pago", "deadline": "2026-05-10", "frequency": "permanente", "severity": "high"},
]

for o in obligations:
    cur.execute("""
        INSERT INTO obligations (document_id, text, obligation_type, affected_entity_type, deadline, frequency, severity)
        VALUES (%(document_id)s, %(text)s, %(obligation_type)s, %(affected_entity_type)s, %(deadline)s, %(frequency)s, %(severity)s)
    """, o)

print(f"Inserted {len(obligations)} obligations")

# ---------------------------------------------------------------------------
# 7. REGULATORY CHANGES
# ---------------------------------------------------------------------------
changes = [
    {
        "document_id": doc_ids[6],
        "previous_document_id": None,
        "change_summary": "Nueva versión de las disposiciones para ITFs: se incrementó el capital mínimo de 300,000 a 500,000 UDIs, se añadieron obligaciones de ciberseguridad ISO 27001, y se redujeron los plazos de reporte mensual de 15 a 10 días.",
        "new_obligations": json.dumps(["Pruebas de penetración semestrales", "Reporte mensual ampliado incluyendo saldos de clientes"]),
        "removed_obligations": json.dumps([]),
        "modified_obligations": json.dumps(["Capital mínimo: 300K → 500K UDIs", "Plazo reporte mensual: 15 → 10 días"]),
    },
    {
        "document_id": doc_ids[7],
        "previous_document_id": None,
        "change_summary": "Primera regulación específica para activos virtuales en México. Establece límites de exposición del 5%, custodia segregada obligatoria, y requisitos de divulgación de riesgos. Entrada en vigor: abril 2026.",
        "new_obligations": json.dumps(["Límite de exposición 5% capital neto", "Custodia segregada con auditoría trimestral", "Divulgación de riesgos por escrito"]),
        "removed_obligations": json.dumps([]),
        "modified_obligations": json.dumps([]),
    },
    {
        "document_id": doc_ids[8],
        "previous_document_id": None,
        "change_summary": "Reforma a la Ley Fintech amplía el perímetro regulatorio a DeFi y staking. Crea registro público de proveedores cripto. Multas de hasta 100,000 UDIs por incumplimiento.",
        "new_obligations": json.dumps(["Registro obligatorio plataformas DeFi", "Prohibición staking con rendimientos garantizados", "Reportes trimestrales de transparencia"]),
        "removed_obligations": json.dumps([]),
        "modified_obligations": json.dumps(["Perímetro regulatorio expandido a DeFi"]),
    },
    {
        "document_id": doc_ids[9],
        "previous_document_id": None,
        "change_summary": "Lineamientos PLD/FT reforzados para fintechs: KYC biométrico obligatorio, umbrales de monitoreo reducidos de MXN 50,000 a MXN 15,000, y plazo de reporte de operaciones sospechosas reducido de 72 a 24 horas.",
        "new_obligations": json.dumps(["Verificación biométrica obligatoria", "Oficial de cumplimiento certificado"]),
        "removed_obligations": json.dumps([]),
        "modified_obligations": json.dumps(["Umbral monitoreo: MXN 50K → MXN 15K", "Plazo reporte sospechosas: 72h → 24h"]),
    },
]

for c in changes:
    cur.execute("""
        INSERT INTO regulatory_changes (document_id, previous_document_id, change_summary, new_obligations, removed_obligations, modified_obligations)
        VALUES (%(document_id)s, %(previous_document_id)s, %(change_summary)s, %(new_obligations)s, %(removed_obligations)s, %(modified_obligations)s)
    """, c)

print(f"Inserted {len(changes)} regulatory changes")

# ---------------------------------------------------------------------------
conn.commit()
cur.close()
conn.close()

print("\n✅ Demo data seeded successfully!")
print(f"   {len(documents)} documents, {len(entities)} entities, {len(sentiments)} sentiments")
print(f"   {len(mentions)} entity mentions, {len(risks)} risk signals")
print(f"   {len(obligations)} obligations, {len(changes)} regulatory changes")
print("\n   Open http://localhost:3000 to see the dashboard")
