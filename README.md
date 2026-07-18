# Orange AI & GenAI Training — OpenAI Agents SDK Labs
 
This collection of labs was completed as part of the internship program supported by **Orange România**, through the **Tap That Job** project, in the **Generative AI (GenAI)** module. The labs cover building AI agents with the **OpenAI Agents SDK**, progressing from a simple single-tool agent to a full multi-agent system with safety guardrails, observability, and persistent memory.
 
## Project structure
 
```
labs/
├── lab1a_primul_agent.ipynb        # Basics: function_tool, Agent, Runner
├── lab1b_asistenta_orange.ipynb    # Structured output (Pydantic), handoffs, orchestrator
├── lab1b_ex2_chat.py               # CLI chat with history and bidirectional handoff
├── lab2a_guardrails_hooks.ipynb    # Input/output guardrails, RunHooks (audit & logging)
├── lab2b_multiagent_orange.ipynb   # Full multi-agent system + SQLiteSession (memory)
└── run_lab2b.py                    # Script version (non-notebook) of Lab 2B
```
 
## Lab progression
 
1. **Lab 1A** — defining tools with `@function_tool`, creating a simple `Agent`, running it with `Runner.run()`, inspecting the result, and per-user dynamic instructions.
2. **Lab 1B** — structured output with Pydantic models, multi-agent architecture via **handoffs** (Triage → specialists) versus **orchestrator** architecture with `as_tool()`.
3. **Lab 2A** — safety mechanisms: `@input_guardrail` (filtering inappropriate messages) and `@output_guardrail` (validating responses), plus `RunHooks` for execution logging and auditing.
4. **Lab 2B** — the complete system: 3 specialist agents (Catalog, Billing, Technical Support) coordinated by a Triage agent, with guardrails, extended hooks, and `SQLiteSession` for persistent memory across multiple conversation turns.
## How to run the files
 
### Notebooks (`.ipynb`)
 
The `.ipynb` files are **Jupyter notebooks**, split into code cells and explanatory (markdown) cells. Each notebook already includes, in its text cells, the steps and instructions needed to run it — they are not meant to be run from the terminal.
 
To test them you need Jupyter installed locally, **or** you can open the files directly in **VS Code**, with the **Jupyter** extension (by Microsoft) installed from the Marketplace, without installing Jupyter separately.
 
- In **Jupyter Notebook/JupyterLab**: select a code cell and press `Shift + Enter` to run it and move to the next one.
- In **VS Code**: click the **Run** icon (▷) shown to the left of each cell.
Cells should be run in order (top to bottom), since later cells depend on variables and configuration defined in earlier ones (e.g. the `OrangeModelProvider` setup in the first cell).
 
### Python scripts (`.py`)
 
The only files that need to be run from the **terminal** to actually observe the AI agents working are the ones with the `.py` extension:
 
**`lab1b_ex2_chat.py`** — interactive terminal chat:
```bash
python lab1b_ex2_chat.py
```
Type messages, the agent replies, type `quit` to exit.
 
**`run_lab2b.py`** — script version of the multi-agent system from Lab 2B, automatically runs 3 demo conversation turns:
```bash
python run_lab2b.py
```
This script creates a local `orange_lab2b.db` file (SQLite database) for conversation memory — it is regenerated automatically on each run and doesn't need to be kept manually.
 
## Installing dependencies
 
Regardless of the method you choose (Jupyter or VS Code), running the lab code requires:
 
```bash
pip install openai-agents pydantic python-dotenv
```
 
## Configuration
 
All labs use a custom Orange proxy (`OrangeModelProvider`) to communicate with the model, via the `ORANGE_API_KEY` environment variable. You can set the key either directly in your system environment, or in a `.env` file in the `labs/` folder:
 
```
ORANGE_API_KEY=<key-provided-by-the-trainer>
```
 
---
 
## **Note:** At the moment, the agents in these labs **no longer work**, since the `ORANGE_API_KEY` provided by the trainer for accessing the Orange LLM proxy has expired. The code remains structurally functional (it can be read, reviewed, and reused as reference), but requires a valid API key to actually be run.
