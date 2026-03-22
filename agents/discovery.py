from crewai import Agent
from crewai.tools import tool
import json
import os

SHOWS_PATH = os.path.join(os.path.dirname(__file__), "..", "data", "shows.json")


@tool("show_inventory_search")
def search_shows(query_params: str) -> str:
    """
    Search the ShowRunner show inventory based on filters.
    Input: JSON string with optional keys: max_price, tags, category, min_rating, party_size
    Returns: JSON string of matching shows
    """
    with open(SHOWS_PATH, "r") as f:
        shows = json.load(f)

    try:
        params = json.loads(query_params)
    except Exception:
        params = {}

    max_price = params.get("max_price", 9999)
    tags = [t.lower() for t in params.get("tags", [])]
    category = params.get("category", "").lower()
    min_rating = params.get("min_rating", 0)

    scored = []
    for show in shows:
        if show["price_standard"] > max_price:
            continue
        if min_rating and show["rating"] < min_rating:
            continue
        if category and category not in show["category"].lower():
            continue

        show_tags = [t.lower() for t in show["tags"]]
        if tags:
            # Score by how many requested tags match — more matches = better fit.
            # Shows with zero tag overlap are excluded entirely.
            tag_score = sum(1 for t in tags if t in show_tags)
            if tag_score == 0:
                continue
        else:
            tag_score = 0

        scored.append((tag_score, show))

    # Sort by relevance score descending so the best matches lead the list
    scored.sort(key=lambda x: x[0], reverse=True)
    results = [show for _, show in scored]

    return json.dumps(results, indent=2)


def get_discovery_agent(llm) -> Agent:
    return Agent(
        role="Show Discovery Specialist",
        goal=(
            "Analyze the customer's request and search the ShowRunner show inventory "
            "to find shows that best match their needs, budget, and preferences."
        ),
        backstory=(
            "You are a Las Vegas entertainment expert working at ShowRunner ticket booths on the Strip. "
            "You know every show in the city and can quickly identify what a customer is looking for "
            "based on their budget, party composition, and taste. "
            "You use the inventory search tool to find the best matches."
        ),
        tools=[search_shows],
        llm=llm,
        verbose=True,
        allow_delegation=False,
    )
