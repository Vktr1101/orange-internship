"""
run_lab2b.py — versiune script a lab2b_multiagent_orange.ipynb
Rulare: python run_lab2b.py
"""

# ─── Fix Windows event loop (Python 3.8+ ProactorEventLoop) ──────────────────
import sys
import asyncio

if sys.platform == "win32":
    asyncio.set_event_loop_policy(asyncio.WindowsSelectorEventLoopPolicy())

# ─── Imports ──────────────────────────────────────────────────────────────────
import os
import time
import json
import random
from datetime import datetime
from typing import Optional

from dotenv import load_dotenv
from openai import AsyncOpenAI
from agents import (
    Agent, Runner, RunConfig, handoff,
    ModelProvider, Model,
    OpenAIChatCompletionsModel,
    RunContextWrapper, function_tool,
    input_guardrail, output_guardrail,
    GuardrailFunctionOutput,
    InputGuardrailTripwireTriggered,
    OutputGuardrailTripwireTriggered,
    RunHooks, SQLiteSession,
    set_tracing_disabled,
)
from pydantic import BaseModel, Field

load_dotenv()
set_tracing_disabled(True)

# ─── Provider ─────────────────────────────────────────────────────────────────
ORANGE_BASE_URL = "https://llmproxy.ai.orange"
ORANGE_API_KEY  = os.environ.get("ORANGE_API_KEY", "sk-1N5VPoC1uTFngf-1PRZ6xg")

if not ORANGE_API_KEY or "INLOCUITI" in ORANGE_API_KEY:
    print("⚠️  ORANGE_API_KEY nu e setata! Editati fisierul .env")
else:
    print(f"✅ ORANGE_API_KEY incarcata ({ORANGE_API_KEY[:8]}...)")

orange_client = AsyncOpenAI(
    base_url=ORANGE_BASE_URL,
    api_key=ORANGE_API_KEY,
)

class OrangeModelProvider(ModelProvider):
    def __init__(self, model: str = "openai/gpt-5-chat"):
        self._model = model

    def get_model(self, model_name):
        return OpenAIChatCompletionsModel(
            model=model_name or self._model,
            openai_client=orange_client,
        )

BASE_PROVIDER = OrangeModelProvider()
print("✅ OrangeModelProvider configurat!")

# ─── Modele date ──────────────────────────────────────────────────────────────
class RaspunsSpecialist(BaseModel):
    raspuns:     str           = Field(description="Raspunsul complet pentru client, in romana")
    domeniu:     str           = Field(description="Domeniul: catalog, facturare sau tehnic")
    actiune:     Optional[str] = Field(None, description="Actiunea efectuata, daca exista")
    ref_tichet:  Optional[str] = Field(None, description="ID tichet creat, daca exista")
    recomandare: Optional[str] = Field(None, description="Recomandare proactiva pentru client")
    prioritate:  int           = Field(1, ge=1, le=5, description="1=scazut, 5=critic")

class AnalizaInput(BaseModel):
    este_adecvat: bool
    este_telecom: bool
    motiv: Optional[str] = None

class AnalizaOutput(BaseModel):
    este_romana: bool
    motiv_respingere: Optional[str] = None

print("✅ Modele definite")

# ─── Unelte Catalog ───────────────────────────────────────────────────────────
@function_tool
def cauta_abonamente(tip: str = "mobil", buget_max: float = 999.0) -> list:
    """Cauta abonamentele Orange disponibile dupa tip si buget.

    Args:
        tip: Tipul abonamentului: mobil, internet, tv sau bundle
        buget_max: Bugetul maxim lunar in RON
    """
    catalog = {
        "mobil": [
            {"plan": "Orange Start 5G",    "pret": 29.99, "date": "10 GB",     "extra": "Apeluri nelimitate"},
            {"plan": "Orange Pro 5G",      "pret": 44.99, "date": "50 GB",     "extra": "Roaming EU, Disney+"},
            {"plan": "Orange Infinity 5G", "pret": 59.99, "date": "Nelimitat", "extra": "All-inclusive"},
        ],
        "internet": [
            {"plan": "Fibra 500 Mbps", "pret": 39.99, "viteza": "500 Mbps", "extra": "Router Wi-Fi 6"},
            {"plan": "Fibra 1 Gbps",   "pret": 59.99, "viteza": "1 Gbps",   "extra": "Router + TV Basic"},
        ],
        "tv": [
            {"plan": "Orange TV Start",   "pret": 19.99, "canale": 60,  "extra": "HD, decodor inclus"},
            {"plan": "Orange TV Premium", "pret": 34.99, "canale": 150, "extra": "4K, sport, cinema"},
        ],
        "bundle": [
            {"plan": "Orange All-in-One", "pret": 89.99,
             "include": "Mobil + Internet 1Gbps + TV Premium"},
        ],
    }
    oferte = catalog.get(tip.lower(), [])
    return [o for o in oferte if o.get("pret", 0) <= buget_max]


@function_tool
def verifica_disponibilitate(localitate: str, serviciu: str) -> dict:
    """Verifica disponibilitatea unui serviciu Orange intr-o localitate.

    Args:
        localitate: Orasul sau comuna
        serviciu: Serviciul de verificat: 5G, fibra sau tv
    """
    disponibil = localitate.lower() not in ["sat_izolat", "munte"]
    return {
        "localitate": localitate,
        "serviciu": serviciu,
        "disponibil": disponibil,
        "acoperire_procent": 95 if disponibil else 15,
    }

# ─── Unelte Facturare ─────────────────────────────────────────────────────────
@function_tool
def verifica_factura(numar_telefon: str, luna: str = "curenta") -> dict:
    """Verifica factura unui client Orange.

    Args:
        numar_telefon: Numarul de telefon al clientului
        luna: curenta, anterioara sau format YYYY-MM
    """
    return {
        "numar": numar_telefon,
        "luna": luna,
        "suma_totala_ron": 74.99,
        "abonament_ron": 49.99,
        "servicii_extra_ron": 25.00,
        "scadenta": "2025-04-15",
        "status": "neachitata",
    }


@function_tool
def verifica_sold(numar_telefon: str) -> dict:
    """Verifica soldul de date si minute al unui abonat.

    Args:
        numar_telefon: Numarul de telefon format 07XXXXXXXX
    """
    return {
        "numar": numar_telefon,
        "date_ramase_gb": 8.3,
        "minute_ramase": 320,
        "valabil_pana": "2025-04-30",
        "status": "activ",
    }


@function_tool
def inregistreaza_plata(numar_telefon: str, suma: float, metoda: str) -> dict:
    """Inregistreaza o plata pentru factura unui client.

    Args:
        numar_telefon: Numarul de telefon
        suma: Suma platita in RON
        metoda: Metoda de plata: card, transfer sau cash_point
    """
    return {
        "referinta": f"PAY-{random.randint(100000, 999999)}",
        "suma": suma,
        "metoda": metoda,
        "status": "confirmata",
        "data": datetime.now().strftime("%Y-%m-%d %H:%M"),
    }

# ─── Unelte Suport Tehnic ─────────────────────────────────────────────────────
@function_tool
def diagnostica_problema(numar_telefon: str, tip_problema: str) -> dict:
    """Ruleaza un diagnostic automat pentru o problema tehnica.

    Args:
        numar_telefon: Numarul de telefon afectat
        tip_problema: Tipul problemei: semnal, internet, apeluri, sms, roaming
    """
    diagnostice = {
        "semnal":   {"cauza": "Lucrari planificate in zona",    "eta": "4 ore"},
        "internet": {"cauza": "Supraaincarcare nod local",       "eta": "2 ore"},
        "apeluri":  {"cauza": "Setari APN incorecte",           "eta": "imediat cu reset"},
        "sms":      {"cauza": "Filtru mesaje activ",            "eta": "30 minute"},
        "roaming":  {"cauza": "Serviciu roaming neactivat",     "eta": "imediat"},
    }
    info = diagnostice.get(tip_problema, {"cauza": "Investigatie manuala necesara", "eta": "necunoscut"})
    return {
        "numar": numar_telefon,
        "tip": tip_problema,
        "status": "investigat",
        "cauza_probabila": info["cauza"],
        "eta_rezolvare": info["eta"],
    }


@function_tool
def creeaza_tichet_suport(
    numar_telefon: str,
    descriere: str,
    tip_problema: str,
    prioritate: str = "normala",
) -> dict:
    """Creeaza un tichet de suport tehnic in sistemul Orange.

    Args:
        numar_telefon: Numarul clientului afectat
        descriere: Descrierea detaliata a problemei
        tip_problema: Categoria: semnal, internet, facturare, dispozitiv
        prioritate: Urgenta: scazuta, normala, ridicata, critica
    """
    sla = {"scazuta": "72 ore", "normala": "24-48 ore", "ridicata": "4-8 ore", "critica": "1-2 ore"}
    return {
        "tichet_id": f"TKT-{random.randint(10000, 99999)}",
        "status": "deschis",
        "prioritate": prioritate,
        "sla_rezolvare": sla.get(prioritate, "24 ore"),
        "canal_urmarire": "MyOrange app > Suport > Tichetele mele",
    }

print("✅ Unelte definite")

# ─── Agenti ───────────────────────────────────────────────────────────────────
agent_catalog = Agent(
    name="AgentCatalog",
    instructions=(
        "Esti expertul Orange in oferte si abonamente. "
        "Ajuti clientii sa gaseasca planul perfect dupa nevoi si buget. "
        "Verifici disponibilitatea serviciilor in zona clientului. "
        "Raspunzi INTOTDEAUNA in romana. Completeaza domeniu cu 'catalog'."
    ),
    tools=[cauta_abonamente, verifica_disponibilitate],
    output_type=RaspunsSpecialist,
)

agent_facturare = Agent(
    name="AgentFacturare",
    instructions=(
        "Esti expertul Orange in facturare si plati. "
        "Verifici facturile, soldurile si procesezi platile. "
        "Raspunzi in romana. Completeaza domeniu cu 'facturare'."
    ),
    tools=[verifica_factura, verifica_sold, inregistreaza_plata],
    output_type=RaspunsSpecialist,
)

agent_tehnic = Agent(
    name="AgentTehnic",
    instructions=(
        "Esti specialistul tehnic Orange. Diagnostichezi probleme de semnal, "
        "internet, apeluri si dispozitive. Creezi tichete cand e nevoie. "
        "Raspunzi in romana. Completeaza domeniu cu 'tehnic'. "
        "Daca creezi tichet, pune ID-ul in ref_tichet."
    ),
    tools=[diagnostica_problema, creeaza_tichet_suport],
    output_type=RaspunsSpecialist,
)

agent_triage = Agent(
    name="AgentTriage",
    instructions=(
        "Esti Orange Triage — primul punct de contact. "
        "Rolul tau UNIC este sa identifici tipul cererii si sa transferi. "
        "NU rezolva cereri singur.\n"
        "CATALOG: abonamente, oferte, pret, disponibilitate, upgrade.\n"
        "FACTURARE: facturi, solduri, plati, debitare.\n"
        "TEHNIC: semnal, internet, apeluri, SMS, dispozitiv, aplicatie."
    ),
    handoffs=[
        handoff(
            agent_catalog,
            tool_name_override="transfer_catalog",
            tool_description_override="Transfera la AgentCatalog pentru abonamente, oferte si disponibilitate",
        ),
        handoff(
            agent_facturare,
            tool_name_override="transfer_facturare",
            tool_description_override="Transfera la AgentFacturare pentru facturi, solduri si plati",
        ),
        handoff(
            agent_tehnic,
            tool_name_override="transfer_tehnic",
            tool_description_override="Transfera la AgentTehnic pentru probleme de semnal, internet, apeluri",
        ),
    ],
)

print("✅ Agenti definiti")

# ─── Guardrails ───────────────────────────────────────────────────────────────
@input_guardrail
async def guardrail_input(context, agent, input) -> GuardrailFunctionOutput:
    verificator = Agent(
        name="Verificator",
        instructions=(
            "Analizezi daca un mesaj este adecvat (fara limbaj ofensator) "
            "si in domeniu telecom (telefonie, internet, TV, facturi, dispozitive). "
            "Fii permisiv cu saluturile normale."
        ),
        output_type=AnalizaInput,
    )
    r = await Runner.run(verificator, input, run_config=RunConfig(model_provider=BASE_PROVIDER))
    a = r.final_output
    return GuardrailFunctionOutput(
        output_info={"adecvat": a.este_adecvat, "telecom": a.este_telecom},
        tripwire_triggered=not a.este_adecvat or not a.este_telecom,
    )


@output_guardrail
async def guardrail_output(context: RunContextWrapper, agent: Agent, output) -> GuardrailFunctionOutput:
    """Verifica ca raspunsul este in romana."""
    text = output.raspuns if isinstance(output, RaspunsSpecialist) else str(output)
    agent_verificare = Agent(
        name="VerificatorOutput",
        instructions=(
            "Analizezi mesajele scrise de un asistent Orange Telecom. "
            "Determina: "
            "    1) este_romana: raspunsul este in limba romana; "
            "    2) divulga_telefon: raspunsul contine/divulga un numar de telefon. "
            "Daca NU este in limba romana sau divulga un numar de telefon, completeaza motiv_respingere."
        ),
        output_type=AnalizaOutput,
    )
    result = await Runner.run(agent_verificare, text, run_config=RunConfig(model_provider=BASE_PROVIDER))
    analiza: AnalizaOutput = result.final_output
    return GuardrailFunctionOutput(
        output_info={"limba_romana": analiza.este_romana, "motiv": analiza.motiv_respingere},
        tripwire_triggered=not analiza.este_romana,
    )

# ─── Hooks ────────────────────────────────────────────────────────────────────
class OrangeSystemHooks(RunHooks):
    def __init__(self):
        self.nr_tool_calls = 0
        self.nr_handoffs   = 0
        self.agenti_activi = []
        self.tool_log      = []
        self._t0           = time.monotonic()

    async def on_agent_start(self, context, agent) -> None:
        self.agenti_activi.append(agent.name)
        print(f"  [START] {agent.name}")

    async def on_agent_end(self, context, agent, output) -> None:
        print(f"  [END]   {agent.name} | {time.monotonic()-self._t0:.2f}s")

    async def on_tool_start(self, context, agent, tool) -> None:
        self.nr_tool_calls += 1
        self.tool_log.append(tool.name)
        print(f"  [TOOL>] {agent.name} -> {tool.name}")

    async def on_tool_end(self, context, agent, tool, result) -> None:
        print(f"  [<TOOL] {tool.name}: {str(result)[:60]}")

    async def on_handoff(self, context, from_agent, to_agent) -> None:
        self.nr_handoffs += 1
        print(f"  [HANDOFF #{self.nr_handoffs}] {from_agent.name} -> {to_agent.name}")

    def raport(self) -> str:
        d = time.monotonic() - self._t0
        linii = [
            "=" * 50,
            "  RAPORT SISTEM ORANGE",
            "=" * 50,
            f"  Durata   : {d:.2f}s",
            f"  Agenti   : {' -> '.join(self.agenti_activi)}",
            f"  Handoffs : {self.nr_handoffs}",
            f"  Tools    : {self.nr_tool_calls} ({', '.join(self.tool_log)})",
            "=" * 50,
        ]
        return "\n".join(linii)

print("✅ Guardrails si Hooks definite")

# ─── Exercitiu 4 — 3 tururi cu memorie ───────────────────────────────────────
async def ruleaza_tur(session, mesaj: str, nr_tur: int) -> None:
    print(f"\n{'=' * 60}")
    print(f"  TUR {nr_tur}: {mesaj}")
    print("=" * 60)

    hooks = OrangeSystemHooks()
    run_config = RunConfig(
        model_provider=BASE_PROVIDER,
        input_guardrails=[guardrail_input],
        output_guardrails=[guardrail_output],
    )

    try:
        result = await Runner.run(
            agent_triage,
            mesaj,
            session=session,
            run_config=run_config,
            hooks=hooks,
        )
        output = result.final_output
        if isinstance(output, RaspunsSpecialist):
            print(f"\n[{output.domeniu.upper()}] {output.raspuns}")
            if output.ref_tichet:
                print(f"Tichet: {output.ref_tichet}")
            if output.recomandare:
                print(f"Recomandare: {output.recomandare}")
        else:
            print(f"\n{output}")
    except InputGuardrailTripwireTriggered as e:
        print(f"\nINPUT BLOCAT: {e.guardrail_result.output.output_info}")
    except OutputGuardrailTripwireTriggered as e:
        print(f"\nOUTPUT BLOCAT: {e.guardrail_result.output.output_info}")
    except Exception as e:
        print(f"\nEroare: {type(e).__name__}: {e}")
    finally:
        print()
        print(hooks.raport())


async def main():
    tururi = [
        "Buna ziua! Ma numesc Andrei si nu am semnal 4G in Cluj-Napoca de 2 zile.",
        "Ce s-a intamplat cu tichetul meu? A mai evoluat situatia?",
        "Ok multumesc. Apropo, ce abonamente 5G aveti sub 50 RON?",
    ]

    # DB-ul se salveaza langa script
    db_path = os.path.join(os.path.dirname(os.path.abspath(__file__)), "orange_lab2b.db")
    session = SQLiteSession(db_path, "sesiune_demo_001")

    for i, mesaj in enumerate(tururi, 1):
        await ruleaza_tur(session, mesaj, i)


if __name__ == "__main__":
    asyncio.run(main())
