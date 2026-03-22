"""
app.py — ShowRunner Show Recommendation & Upsell Agent
Streamlit Frontend
"""

import streamlit as st
import requests
import json

API_URL = "http://localhost:8000"

st.set_page_config(
    page_title="ShowRunner — Show Finder",
    page_icon="🎭",
    layout="centered",
)

# Header
st.markdown("""
    <div style='text-align: center; padding: 1rem 0;'>
        <h1 style='font-size: 2.5rem;'>🎭 ShowRunner Show Finder</h1>
        <p style='color: gray; font-size: 1.1rem;'>AI-powered Las Vegas entertainment recommendations</p>
    </div>
""", unsafe_allow_html=True)

st.divider()

# Example queries
st.markdown("**Try one of these:**")
examples = [
    "Fun show for 2 adults tonight, budget $100 each",
    "Something for a family with young kids, under $80 per ticket",
    "Romantic date night, willing to spend up to $200 each",
    "Best comedy show on the Strip under $70",
    "Cirque-style acrobatics, 2 people, doesn't have to be cheap",
]

cols = st.columns(2)
selected_example = None
for i, ex in enumerate(examples):
    with cols[i % 2]:
        if st.button(ex, use_container_width=True, key=f"ex_{i}"):
            selected_example = ex

# Query input
query = st.text_input(
    "Or describe what you're looking for:",
    value=selected_example or "",
    placeholder="e.g. Fun show for 2 adults, budget $100 each, nothing too loud",
)

run_button = st.button("🔍 Find My Shows", type="primary", use_container_width=True)

st.divider()

# Run the agent
if run_button and query:
    with st.spinner("🤖 AI agents are finding your perfect show..."):
        try:
            response = requests.post(
                f"{API_URL}/recommend",
                json={"query": query},
                timeout=120,
            )
            response.raise_for_status()
            data = response.json()["data"]

            # Greeting
            if "greeting" in data:
                st.success(data["greeting"])

            # Recommendations
            recs = data.get("recommendations", [])
            if recs:
                st.markdown("## 🌟 Your Top Picks")
                for rec in recs:
                    rank = rec.get("rank", "")
                    name = rec.get("name", "Unknown Show")
                    venue = rec.get("venue", "")
                    price_std = rec.get("price_standard", "N/A")
                    price_vip = rec.get("price_vip", "N/A")
                    rating = rec.get("rating", "N/A")
                    why = rec.get("why_its_perfect", "")
                    upsells = rec.get("upsells", [])

                    medal = ["🥇", "🥈", "🥉"][rank - 1] if isinstance(rank, int) and rank <= 3 else f"#{rank}"

                    with st.container(border=True):
                        st.markdown(f"### {medal} {name}")
                        col1, col2, col3 = st.columns(3)
                        col1.metric("Venue", venue)
                        col2.metric("From", f"${price_std}")
                        col3.metric("Rating", f"⭐ {rating}")

                        st.markdown(f"**Why it's perfect for you:** {why}")

                        if upsells:
                            st.markdown("**✨ Enhance your experience:**")
                            for u in upsells:
                                u_name = u.get("name", "")
                                u_price = u.get("price", "")
                                u_why = u.get("why", "")
                                st.markdown(f"- **{u_name}** (+${u_price}) — {u_why}")

            else:
                st.warning("No specific recommendations found. Try adjusting your query.")

                # Show raw response if parse error
                if "_raw" in data:
                    with st.expander("Agent response (raw)"):
                        st.text(data["_raw"])

            # Closing
            if "closing" in data:
                st.info(data["closing"])

        except requests.exceptions.ConnectionError:
            st.error("⚠️ Cannot connect to the API. Make sure `api.py` is running on port 8000.")
        except requests.exceptions.Timeout:
            st.error("⏱️ The agent took too long to respond. Try again.")
        except Exception as e:
            st.error(f"Something went wrong: {str(e)}")

elif run_button and not query:
    st.warning("Please enter a query or select an example above.")

# Footer
st.divider()
st.markdown(
    "<p style='text-align:center; color:gray; font-size:0.85rem;'>"
    "Powered by CrewAI + Claude | ShowRunner Las Vegas"
    "</p>",
    unsafe_allow_html=True,
)
