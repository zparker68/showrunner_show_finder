"""
crew.py — ShowRunner Show Recommendation & Upsell Agent
CrewAI orchestration layer

Pipeline:
  User Query
    → Discovery Agent (filter inventory)
    → Recommendation Agent (rank + explain top 3)
    → Upsell Agent (suggest add-ons)
    → Summary Agent (compile JSON response)
"""

import os
import json
from crewai import Crew, Task, LLM
from dotenv import load_dotenv

from agents.discovery import get_discovery_agent
from agents.recommendation import get_recommendation_agent
from agents.upsell import get_upsell_agent
from agents.summary import get_summary_agent

load_dotenv()

# Module-level LLM instances — created once, reused across requests.
# Temperature is tuned per cognitive role:
#   precise  (0.1) — Discovery: parse intent accurately, call tool correctly
#   creative (0.7) — Recommendation/Upsell: personalized, varied writing
#   structured (0.0) — Summary: JSON schema compliance, zero creativity needed
_llm_precise = LLM(
    model="anthropic/claude-sonnet-4-6",
    api_key=os.getenv("ANTHROPIC_API_KEY"),
    temperature=0.1,
)
_llm_creative = LLM(
    model="anthropic/claude-sonnet-4-6",
    api_key=os.getenv("ANTHROPIC_API_KEY"),
    temperature=0.7,
)
_llm_structured = LLM(
    model="anthropic/claude-sonnet-4-6",
    api_key=os.getenv("ANTHROPIC_API_KEY"),
    temperature=0.0,
)


def build_crew(query: str) -> Crew:
    """Build and return a configured ShowRunner crew for a given customer query."""

    # Each agent receives the LLM tuned for its specific cognitive role
    discovery_agent = get_discovery_agent(_llm_precise)
    recommendation_agent = get_recommendation_agent(_llm_creative)
    upsell_agent = get_upsell_agent(_llm_creative)
    summary_agent = get_summary_agent(_llm_structured)

    # Define tasks with explicit context passing
    task_discover = Task(
        description=(
            f"Customer request: '{query}'\n\n"
            "Parse this request and extract: budget (max price per ticket), "
            "party details (adults/kids/romantic couple), preferred vibe or category, "
            "and any specific requirements. "
            "Then search the ShowRunner inventory using the show_inventory_search tool "
            "with appropriate filters. Return the full list of matching shows as JSON."
        ),
        expected_output="A JSON array of matching shows from the inventory that fit the customer's request.",
        agent=discovery_agent,
    )

    task_recommend = Task(
        description=(
            f"Customer request: '{query}'\n\n"
            "Using the shows discovered in the previous task, select the TOP 3 best matches "
            "for this specific customer. For each show provide: "
            "show name, venue, price, rating, and a 2-3 sentence personalized explanation "
            "of why it's perfect for this customer's specific situation."
        ),
        expected_output=(
            "A ranked list of top 3 show recommendations with personalized explanations for each."
        ),
        agent=recommendation_agent,
        context=[task_discover],
    )

    task_upsell = Task(
        description=(
            f"Customer request: '{query}'\n\n"
            "For each of the 3 recommended shows, suggest 1-2 add-ons or upgrades "
            "from that show's available add-ons list. "
            "Match the upsell to the customer's context "
            "(romantic couple → champagne, family → meet & greet, etc.). "
            "Include the price of each suggested add-on."
        ),
        expected_output=(
            "For each of the 3 shows: 1-2 specific add-on suggestions with prices and brief rationale."
        ),
        agent=upsell_agent,
        context=[task_recommend],
    )

    task_summary = Task(
        description=(
            "Compile the recommendations and upsell suggestions into a final JSON response. "
            "Output ONLY valid JSON — no markdown, no preamble, no explanation outside the JSON. "
            "Use this exact structure:\n"
            "{\n"
            '  "greeting": "A warm 1-sentence intro acknowledging the customer request",\n'
            '  "recommendations": [\n'
            "    {\n"
            '      "rank": 1,\n'
            '      "name": "Show Name",\n'
            '      "venue": "Venue Name",\n'
            '      "price_standard": 99,\n'
            '      "price_vip": 149,\n'
            '      "rating": 4.8,\n'
            '      "why_its_perfect": "Personalized explanation",\n'
            '      "upsells": [\n'
            '        {"name": "Add-on name", "price": 45, "why": "Brief reason"}\n'
            "      ]\n"
            "    }\n"
            "  ],\n"
            '  "closing": "A warm 1-sentence closing with a call to action"\n'
            "}"
        ),
        expected_output="Valid JSON object matching the specified structure exactly.",
        agent=summary_agent,
        context=[task_recommend, task_upsell],
    )

    crew = Crew(
        agents=[discovery_agent, recommendation_agent, upsell_agent, summary_agent],
        tasks=[task_discover, task_recommend, task_upsell, task_summary],
        verbose=True,
    )

    return crew


def run(query: str) -> dict:
    """Run the crew for a customer query and return parsed JSON response."""
    crew = build_crew(query)
    result = crew.kickoff()

    raw = result.raw if hasattr(result, "raw") else str(result)

    # Strip markdown code fences if present
    clean = raw.strip()
    if clean.startswith("```"):
        lines = clean.split("\n")
        clean = "\n".join(lines[1:-1]) if lines[-1].strip() == "```" else "\n".join(lines[1:])

    try:
        return json.loads(clean)
    except json.JSONDecodeError:
        # Fallback: return raw wrapped in error-safe structure
        return {
            "greeting": "Here are your show recommendations!",
            "recommendations": [],
            "closing": "Visit any ShowRunner booth on the Strip to book your show tonight!",
            "_raw": raw,
            "_parse_error": "Could not parse JSON from agent response"
        }


if __name__ == "__main__":
    test_query = "I'm looking for something fun for 2 adults tonight, budget around $100 each, nothing too serious"
    print(f"\n🎭 ShowRunner Agent — Test Run")
    print(f"Query: {test_query}\n")
    result = run(test_query)
    print(json.dumps(result, indent=2))
