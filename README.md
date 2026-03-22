# ShowRunner Show Recommendation & Upsell Agent

> **A production-grade multi-agent AI system that understands natural language, searches real show inventory, and returns ranked, personalized Las Vegas entertainment recommendations — complete with contextual upsells.**

![Python](https://img.shields.io/badge/Python-3.12-3776AB?style=flat-square&logo=python&logoColor=white)
![CrewAI](https://img.shields.io/badge/CrewAI-1.11-FF6B6B?style=flat-square)
![FastAPI](https://img.shields.io/badge/FastAPI-0.135-009688?style=flat-square&logo=fastapi&logoColor=white)
![Streamlit](https://img.shields.io/badge/Streamlit-1.55-FF4B4B?style=flat-square&logo=streamlit&logoColor=white)
![Claude](https://img.shields.io/badge/Claude-Sonnet_4.6-8A2BE2?style=flat-square)

---

## What It Does

A customer types: *"Romantic date night, willing to spend up to $150 each"*

Four specialized AI agents go to work:

```
  "Romantic date night, up to $150 each"
              │
              ▼
  ┌─────────────────────┐
  │   Discovery Agent   │  ← parses intent, calls inventory search tool
  │                     │    returns: 7 matching shows filtered by price,
  │  show_inventory_    │    tags: [romantic, date night, adult]
  │  search({           │
  │    max_price: 150,  │
  │    tags: [romantic] │
  │  })                 │
  └──────────┬──────────┘
             │ 7 vetted shows (JSON)
             ▼
  ┌─────────────────────┐
  │ Recommendation Agent│  ← reasons over matches, ranks top 3
  │                     │    writes personalized "why it's perfect"
  │  No tool access.    │    for this specific couple's context
  │  Pure reasoning     │
  │  over vetted data.  │
  └──────────┬──────────┘
             │ Ranked top 3 + rationale
             ▼
  ┌─────────────────────┐
  │    Upsell Agent     │  ← maps each show's add-ons to customer context
  │                     │    romantic → champagne package, not poncho kit
  │  Context-aware,     │
  │  not pushy.         │
  └──────────┬──────────┘
             │ Per-show upsell suggestions + prices
             ▼
  ┌─────────────────────┐
  │    Summary Agent    │  ← serializes everything into strict JSON schema
  │                     │    no reasoning, pure formatting + compliance
  │  Schema enforcer.   │
  └──────────┬──────────┘
             │
             ▼
  {
    "greeting": "...",
    "recommendations": [ { rank, name, venue, price,
                           rating, why_its_perfect,
                           upsells: [{name, price, why}] } ],
    "closing": "..."
  }
```

The customer sees: three ranked show cards with personalized rationale and tailored upsell offers, rendered in a clean Streamlit UI.

---

## System Architecture

```
 ┌──────────────────────────────────────────────────────────────────────┐
 │                          STREAMLIT FRONTEND                          │
 │                           localhost:8501                             │
 │                                                                      │
 │   [Example query buttons]   [Natural language input]   [Find Shows] │
 │                                                                      │
 │   ┌────────────────┐  ┌────────────────┐  ┌────────────────┐        │
 │   │  🥇 Show Card  │  │  🥈 Show Card  │  │  🥉 Show Card  │        │
 │   │  Name, Venue   │  │  Name, Venue   │  │  Name, Venue   │        │
 │   │  Price, Rating │  │  Price, Rating │  │  Price, Rating │        │
 │   │  Why it's      │  │  Why it's      │  │  Why it's      │        │
 │   │  perfect ▸     │  │  perfect ▸     │  │  perfect ▸     │        │
 │   │  ✨ Add-ons    │  │  ✨ Add-ons    │  │  ✨ Add-ons    │        │
 │   └────────────────┘  └────────────────┘  └────────────────┘        │
 └───────────────────────────────┬──────────────────────────────────────┘
                                 │  POST /recommend  {"query": "..."}
                                 ▼
 ┌──────────────────────────────────────────────────────────────────────┐
 │                         FASTAPI BACKEND                              │
 │                           localhost:8000                             │
 │                                                                      │
 │   POST /recommend  ──▶  validates input  ──▶  calls crew.run()      │
 │   GET  /health     ──▶  {"status": "ok"}                            │
 └───────────────────────────────┬──────────────────────────────────────┘
                                 │
                                 ▼
 ┌──────────────────────────────────────────────────────────────────────┐
 │                      CREWAI ORCHESTRATOR                             │
 │                    Sequential Pipeline (crew.py)                     │
 │                                                                      │
 │  ┌─────────────┐    ┌─────────────┐    ┌─────────────┐              │
 │  │  DISCOVERY  │───▶│   RECOMM.   │───▶│   UPSELL    │──┐           │
 │  │   AGENT     │    │   AGENT     │    │   AGENT     │  │           │
 │  │             │    │             │    │             │  │           │
 │  │ Role:       │    │ Role:       │    │ Role:       │  │           │
 │  │ Strip       │    │ Seasoned    │    │ Experience  │  │           │
 │  │ inventory   │    │ concierge   │    │ specialist  │  │           │
 │  │ expert      │    │             │    │             │  │           │
 │  │             │    │ Sees: only  │    │ Sees: only  │  │           │
 │  │ Tool:       │    │ vetted      │    │ recommended │  │           │
 │  │ show_       │    │ matches     │    │ shows       │  │           │
 │  │ inventory_  │    │             │    │             │  │           │
 │  │ search()    │    │ Output:     │    │ Output:     │  │           │
 │  │             │    │ ranked top  │    │ add-ons     │  │           │
 │  │ Output:     │    │ 3 + "why    │    │ matched to  │  │           │
 │  │ filtered    │    │ it's        │    │ customer    │  │           │
 │  │ show list   │    │ perfect"    │    │ context     │  │           │
 │  └─────────────┘    └─────────────┘    └─────────────┘  │           │
 │                                                          │           │
 │                          ┌─────────────┐                │           │
 │                          │   SUMMARY   │◀───────────────┘           │
 │                          │    AGENT    │                             │
 │                          │             │                             │
 │                          │ Sees: recs  │                             │
 │                          │ + upsells   │                             │
 │                          │             │                             │
 │                          │ Output:     │                             │
 │                          │ valid JSON  │                             │
 │                          │ (schema     │                             │
 │                          │ enforced)   │                             │
 │                          └──────┬──────┘                            │
 └─────────────────────────────────┼────────────────────────────────────┘
                                   │
                                   ▼
                          {"greeting": "...",
                           "recommendations": [...],
                           "closing": "..."}
```

### Agent Isolation — Why It Matters

Each agent sees **only what it needs**:

| Agent | Has Access To | Deliberately Excluded From |
|-------|--------------|--------------------------|
| Discovery | Full inventory via tool call | Nothing — it's the source |
| Recommendation | Discovery's vetted matches | Raw inventory (prevents scope creep) |
| Upsell | Recommended shows + add-on lists | Full inventory (keeps suggestions scoped) |
| Summary | All prior outputs | Reasoning tasks (its only job is serialization) |

This isolation means **Discovery cannot hallucinate shows** (tool-grounded), and **each agent's output is independently auditable** without inspecting the full pipeline state.

---

## Tech Stack

| Layer | Technology | Version |
|-------|-----------|---------|
| LLM | Claude Sonnet 4.6 (Anthropic) | Latest |
| Agent Orchestration | CrewAI | 1.11.0 |
| LLM Routing | LiteLLM (via CrewAI) | Built-in |
| API Backend | FastAPI + Uvicorn | 0.135 / 0.42 |
| Frontend | Streamlit | 1.55.0 |
| Data Validation | Pydantic v2 | 2.11.10 |
| Runtime | Python | 3.12 |

---

## Setup

### Prerequisites

- Python 3.12
- An [Anthropic API key](https://console.anthropic.com)

**macOS (Homebrew):**
```bash
brew install python@3.12
```

### Install & Run

```bash
# 1. Clone the repo
git clone <repo-url>
cd showrunner

# 2. Create virtual environment
python3.12 -m venv .venv
source .venv/bin/activate

# 3. Install dependencies
pip install -r requirements.txt

# 4. Add your API key
cp .env.example .env
# open .env and set: ANTHROPIC_API_KEY=sk-ant-...
```

```bash
# Terminal 1 — API
source .venv/bin/activate
uvicorn api:app --host 0.0.0.0 --port 8000

# Terminal 2 — UI
source .venv/bin/activate
streamlit run app.py
```

Open **http://localhost:8501**

### Test the pipeline directly (no UI needed)

```bash
source .venv/bin/activate
python crew.py
```

### Hit the API directly

```bash
curl -s -X POST http://localhost:8000/recommend \
  -H "Content-Type: application/json" \
  -d '{"query": "Romantic date night, budget up to $150 each"}' \
  | python3 -m json.tool
```

---

## API Reference

### `POST /recommend`

**Request**
```json
{ "query": "string — natural language customer request" }
```

**Response**
```json
{
  "success": true,
  "query": "original query echoed back",
  "data": {
    "greeting": "Warm 1-sentence acknowledgment of the request",
    "recommendations": [
      {
        "rank": 1,
        "name": "Cirque du Soleil: O",
        "venue": "Bellagio",
        "price_standard": 115,
        "price_vip": 195,
        "rating": 4.9,
        "why_its_perfect": "Personalized explanation tied to customer context",
        "upsells": [
          {
            "name": "Champagne Package",
            "price": 35,
            "why": "Sets the mood for a romantic evening before the curtain rises"
          }
        ]
      }
    ],
    "closing": "Call-to-action closing line"
  }
}
```

### `GET /health`

```json
{ "status": "ok", "service": "ShowRunner Agent API" }
```

---

## Show Inventory

12 currently-running Las Vegas shows across 6 categories:

| Category | Shows |
|----------|-------|
| Acrobatics | Cirque du Soleil: O (Bellagio), KÀ (MGM Grand), Mystère (Treasure Island), Michael Jackson ONE (Mandalay Bay) |
| Magic | Penn & Teller (Rio), David Copperfield (MGM Grand), Mac King (Harrah's) |
| Performance Art | Blue Man Group (Luxor) |
| Adult Cabaret | Absinthe (Caesars Palace), Atomic Saloon Show (Venetian) |
| Dinner Show | Tournament of Kings (Excalibur) |
| Comedy | Carrot Top (Luxor) |

Price range: **$45 – $185** standard | **$65 – $195** VIP

Each show includes: venue, category, price tiers, duration, rating, age minimum, availability schedule, and available add-ons.

---

## Example Queries

```
"Fun night for 2 adults, budget $100 each, nothing too serious"
→ Discovery filters price ≤ $100, excludes age-restricted shows
→ Recommendation ranks by entertainment value + fun tags
→ Upsell suggests cocktail packages, group photos

"Family with kids under 10, under $80 per ticket"
→ Discovery filters age_minimum = 0, tags: [family, kids], price ≤ $80
→ Recommendation prioritizes interactivity and kid appeal
→ Upsell suggests meet & greets, souvenir packages

"Romantic date night, willing to spend up to $200 each"
→ Discovery unlocks premium shows, filters tags: [romantic, date night]
→ Recommendation leans into spectacle + intimacy
→ Upsell suggests champagne, couples packages, premium seating

"Best acrobatics show on the Strip, money is no object"
→ Discovery filters category = acrobatics, no price ceiling
→ Recommendation ranks by rating, highlights Cirque du Soleil catalog
→ Upsell suggests backstage tours, VIP lounge access
```

---

## Project Structure

```
showrunner/
│
├── agents/
│   ├── __init__.py
│   ├── discovery.py        # NL parsing + show_inventory_search tool
│   ├── recommendation.py   # Top-3 ranking with personalized rationale
│   ├── upsell.py           # Context-aware add-on matching
│   └── summary.py          # Strict JSON schema compiler
│
├── data/
│   └── shows.json          # 12 currently-running Las Vegas shows
│
├── crew.py                 # CrewAI pipeline: agents, tasks, context chaining
├── api.py                  # FastAPI: POST /recommend, GET /health
├── app.py                  # Streamlit: query UI + show card renderer
│
├── requirements.txt        # Pinned dependencies (Python 3.12)
├── .env.example            # ANTHROPIC_API_KEY template
└── CLAUDE.md               # Agentic engineering standards
```

---

## Design Decisions

**Sequential over parallel agents**
Each agent's output is the next agent's input. Parallel execution would require merging outputs mid-stream, introducing coordination complexity with no throughput benefit for a 4-step linear pipeline.

**Tool-grounded Discovery**
The Discovery Agent can only return shows that exist in the inventory — it calls `show_inventory_search()` rather than generating show names from memory. This eliminates hallucination at the source of the pipeline.

**Summary Agent as schema enforcer**
Natural language generation and JSON serialization are separated into different agents. The Summary Agent has no reasoning task — its only job is compliance with the output schema. This makes frontend rendering reliable and predictable.

**FastAPI over direct Streamlit-to-crew**
The REST layer decouples the UI from the agent runtime. The same `/recommend` endpoint can serve a mobile app, an internal tool, or a third-party integration without touching the agent logic.

**Pydantic v2 response model on the API**
`RecommendResponse` validates the shape of every API response before it leaves the server. If an agent returns malformed JSON, the API returns a structured 500 — not an unhandled exception.
