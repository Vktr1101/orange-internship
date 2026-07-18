# Orange AI & GenAI Training — OpenAI Agents SDK Labs

Această colecție de laboratoare a fost realizată în cadrul programului de practică susținut de **Orange România**, prin proiectul **Tap That Job**, la modulul de **Inteligență Artificială Generativă (GenAI)**. Laboratoarele acoperă construirea de agenți AI folosind **OpenAI Agents SDK**, de la un agent simplu cu unelte până la un sistem multi-agent complet, cu guardrails de siguranță, observabilitate și memorie persistentă.

## Structura proiectului

```
labs/
├── lab1a_primul_agent.ipynb        # Bazele: function_tool, Agent, Runner
├── lab1b_asistenta_orange.ipynb    # Output structurat (Pydantic), handoffs, orchestrator
├── lab1b_ex2_chat.py               # Chat CLI cu istoric și handoff bidirecțional
├── lab2a_guardrails_hooks.ipynb    # Input/output guardrails, RunHooks (audit & logging)
├── lab2b_multiagent_orange.ipynb   # Sistem multi-agent complet + SQLiteSession (memorie)
└── run_lab2b.py                    # Versiune script (non-notebook) a Lab 2B
```

## Progresia laboratoarelor

1. **Lab 1A** — definirea de unelte cu `@function_tool`, crearea unui `Agent` simplu, rularea cu `Runner.run()`, inspectarea rezultatului și instrucțiuni dinamice per-utilizator.
2. **Lab 1B** — output structurat cu modele Pydantic, arhitectură multi-agent prin **handoffs** (Triage → specialiști) versus arhitectură **orchestrator** cu `as_tool()`.
3. **Lab 2A** — mecanisme de siguranță: `@input_guardrail` (filtrare mesaje nepotrivite) și `@output_guardrail` (validare răspunsuri), plus `RunHooks` pentru logging și audit al execuției.
4. **Lab 2B** — sistemul complet: 3 agenți specialiști (Catalog, Facturare, Suport Tehnic) coordonați de un agent Triage, cu guardrails, hooks extinse și `SQLiteSession` pentru memorie persistentă pe mai multe tururi de conversație.

## Cum rulezi fișierele

### Notebook-urile (`.ipynb`)

Fișierele `.ipynb` sunt **notebook-uri Jupyter**, împărțite în celule de cod și celule explicative (markdown). Fiecare notebook conține deja, în celulele de tip text, pașii și instrucțiunile necesare pentru rulare — nu se rulează din terminal.

Pentru testarea lor ai nevoie de Jupyter instalat local, **sau** poți deschide fișierele direct în **VS Code**, cu extensia **Jupyter** (de la Microsoft) instalată din Marketplace, fără să mai instalezi Jupyter separat.

- În **Jupyter Notebook/JupyterLab**: selectezi o celulă de cod și apeși `Shift + Enter` pentru a o rula și a trece la următoarea.
- În **VS Code**: apeși pe iconița de **Run** (▷) afișată în stânga fiecărei celule.

Celulele trebuie rulate în ordine (de sus în jos), deoarece cele de mai jos depind de variabilele și configurările definite în celulele anterioare (ex. configurarea `OrangeModelProvider` din prima celulă).

### Scripturile Python (`.py`)

Singurele fișiere care trebuie rulate din **terminal** pentru a observa efectiv funcționarea agenților sunt cele cu extensia `.py`:

**`lab1b_ex2_chat.py`** — chat interactiv în terminal:
```bash
python lab1b_ex2_chat.py
```
Scrii mesaje, agentul răspunde, tastezi `quit` pentru a ieși.

**`run_lab2b.py`** — versiunea script a sistemului multi-agent din Lab 2B, rulează automat 3 tururi de conversație demo:
```bash
python run_lab2b.py
```
Acest script creează local un fișier `orange_lab2b.db` (bază de date SQLite) pentru memoria conversației — se regenerează automat la fiecare rulare, nu trebuie păstrat manual.

## Instalarea dependențelor

Indiferent de metoda aleasă (Jupyter sau VS Code), pentru rularea codului din laboratoare e nevoie de:

```bash
pip install openai-agents pydantic python-dotenv
```

## Configurare

Toate laboratoarele folosesc un proxy custom Orange (`OrangeModelProvider`) pentru a comunica cu modelul, prin variabila de mediu `ORANGE_API_KEY`. Poți seta cheia fie direct în mediul de sistem, fie într-un fișier `.env` în folderul `labs/`:

```
ORANGE_API_KEY=<cheia-primita-de-la-trainer>
```

---

## **Notă:** În momentul de față, agenții din aceste laboratoare **nu mai funcționează**, deoarece cheia `ORANGE_API_KEY` oferită de trainer pentru accesarea proxy-ului Orange LLM a expirat. Codul rămâne funcțional din punct de vedere structural (poate fi citit, revizuit și reutilizat ca referință), dar necesită o cheie API validă pentru a putea fi rulat efectiv.
