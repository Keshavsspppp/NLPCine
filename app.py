import requests
import streamlit as st

# =============================
# CONFIG
# =============================
API_BASE = "https://movie-rec-466x.onrender.com" or "http://127.0.0.1:8000"
TMDB_IMG = "https://image.tmdb.org/t/p/w500"

st.set_page_config(page_title="NLPCine", page_icon="🎬", layout="wide")

# =============================
# STYLES (minimal modern)
# =============================
st.markdown(
    """
<style>
:root {
    --surface: #ffffff;
    --surface-muted: #ffffff;
    --text: #000000;
    --muted: #374151;
    --accent: #0f766e;
    --accent-2: #d9d6ce;
    --orange: #f97316;
    --orange-dark: #ea580c;
    --orange-light: #fff7ed;
}

html, body, [data-testid="stApp"], [data-testid="stAppViewContainer"], [data-testid="stAppViewContainer"] > .main { background: var(--surface); color: #000000; }
.block-container { background: var(--surface); }
.block-container { padding-top: 0.5rem; padding-bottom: 2rem; max-width: 1400px; }
.small-muted { color: var(--muted); font-size: 0.92rem; }
.movie-title { font-size: 0.95rem; line-height: 1.2rem; min-height: 2.4rem; overflow: hidden; font-weight: 600; color: #000000; }
.card { border: 1px solid var(--accent-2); border-radius: 14px; padding: 14px; background: var(--surface); }

/* Buttons */
.stButton > button { background: #f97316; color: #ffffff; border: 1px solid #ea580c; border-radius: 10px; padding: 10px 14px; font-weight: 700; }
.stButton > button:hover { background: #ea580c; border-color: #c2410c; }
.stButton > button:focus { outline: 2px solid #fb923c; }

/* Hero Section */
.hero-section { background: linear-gradient(145deg, #ffffff 0%, #f3f0e9 100%); padding: 2.4rem 2rem; border-radius: 18px; color: #000000; margin-bottom: 1.5rem; box-shadow: 0 12px 34px rgba(0, 0, 0, 0.08); border: 1px solid var(--accent-2); }
.hero-title { font-size: 2.4rem; font-weight: 800; margin-bottom: 0.35rem; letter-spacing: -0.02em; color: #000000; }
.hero-subtitle { font-size: 1.05rem; color: #000000; margin-bottom: 0; opacity: 0.7; }

/* Search Bar */
.search-container { margin: 1.25rem 0 0.5rem 0; }
.search-input { font-size: 1.05rem !important; padding: 12px 16px !important; border-radius: 12px !important; border: 2px solid var(--orange-dark) !important; transition: all 0.25s ease; background: var(--orange-light); color: #000000; }
.search-input::placeholder { color: #4b5563; opacity: 0.9; }
.search-input:focus { border-color: var(--orange-dark) !important; box-shadow: 0 0 0 3px rgba(234, 88, 12, 0.18) !important; }

/* Category Buttons */
.category-container { margin: 1.5rem 0; }
.section-header { margin-top: 2rem; margin-bottom: 1rem; font-size: 1.5rem; font-weight: 800; color: var(--text); border-bottom: 3px solid var(--accent); padding-bottom: 0.6rem; display: inline-block; }

/* Suggestions & Messages */
.suggestions-box { background: var(--surface); padding: 1.2rem; border-radius: 12px; border: 1px solid var(--accent-2); margin-bottom: 1rem; color: var(--text); }
.info-msg { background: #e0f2f1; padding: 1rem; border-radius: 10px; border: 1px solid #b8e1dd; margin: 1rem 0; color: #0f5132; }
.error-msg { background: #fef2f2; padding: 1rem; border-radius: 10px; border: 1px solid #fca5a5; margin: 1rem 0; color: #991b1b; }
.success-msg { background: #ecfdf3; padding: 1rem; border-radius: 10px; border: 1px solid #bbf7d0; margin: 1rem 0; color: #166534; }

/* Empty state */
.empty-state { text-align: center; padding: 2.5rem 1rem; color: var(--muted); }
.empty-icon { font-size: 3rem; margin-bottom: 0.6rem; }

/* Sidebar tweaks */
[data-testid="stSidebar"] { background: #f3f4f6; color: var(--text); }
</style>
""",
    unsafe_allow_html=True,
)

# =============================
# STATE + ROUTING (single-file pages)
# =============================
if "view" not in st.session_state:
    st.session_state.view = "home"  # home | details
if "selected_tmdb_id" not in st.session_state:
    st.session_state.selected_tmdb_id = None
if "home_category" not in st.session_state:
    st.session_state.home_category = "popular"
if "grid_cols" not in st.session_state:
    st.session_state.grid_cols = 6

qp_view = st.query_params.get("view")
qp_id = st.query_params.get("id")
if qp_view in ("home", "details"):
    st.session_state.view = qp_view
if qp_id:
    try:
        st.session_state.selected_tmdb_id = int(qp_id)
        st.session_state.view = "details"
    except:
        pass


def goto_home():
    st.session_state.view = "home"
    st.query_params["view"] = "home"
    if "id" in st.query_params:
        del st.query_params["id"]
    st.rerun()


def goto_details(tmdb_id: int):
    st.session_state.view = "details"
    st.session_state.selected_tmdb_id = int(tmdb_id)
    st.query_params["view"] = "details"
    st.query_params["id"] = str(int(tmdb_id))
    st.rerun()


# =============================
# API HELPERS
# =============================
@st.cache_data(ttl=30)  # short cache for autocomplete
def api_get_json(path: str, params: dict | None = None):
    try:
        r = requests.get(f"{API_BASE}{path}", params=params, timeout=25)
        if r.status_code >= 400:
            return None, f"HTTP {r.status_code}: {r.text[:300]}"
        return r.json(), None
    except Exception as e:
        return None, f"Request failed: {e}"


def poster_grid(cards, cols=6, key_prefix="grid"):
    if not cards:
        st.markdown(
            """
            <div class='empty-state'>
                <div class='empty-icon'>🎬</div>
                <p style='font-size: 1.1rem; font-weight: 500;'>No movies to show</p>
                <p style='font-size: 0.95rem; opacity: 0.8;'>Try adjusting your search or browse different categories</p>
            </div>
            """,
            unsafe_allow_html=True,
        )
        return

    rows = (len(cards) + cols - 1) // cols
    idx = 0
    for r in range(rows):
        colset = st.columns(cols)
        for c in range(cols):
            if idx >= len(cards):
                break
            m = cards[idx]
            idx += 1

            tmdb_id = m.get("tmdb_id")
            title = m.get("title", "Untitled")
            poster = m.get("poster_url")

            with colset[c]:
                # Movie card with hover effect
                st.markdown(
                    f"""
                    <div style='
                        border-radius: 12px;
                        overflow: hidden;
                        transition: all 0.3s ease;
                        box-shadow: 0 4px 12px rgba(0,0,0,0.1);
                        background: white;
                    '>
                    """,
                    unsafe_allow_html=True,
                )
                
                if poster:
                    st.image(poster, width='stretch')
                else:
                    st.markdown(
                        """
                        <div style='
                            background: linear-gradient(135deg, #0f766e 0%, #1f2937 100%);
                            aspect-ratio: 2/3;
                            display: flex;
                            align-items: center;
                            justify-content: center;
                            color: white;
                            font-size: 2rem;
                        '>
                            🖼️
                        </div>
                        """,
                        unsafe_allow_html=True,
                    )

                # Button and title in a container
                st.markdown('<div style="padding: 12px; background: white;">', unsafe_allow_html=True)
                
                if st.button("Open", key=f"{key_prefix}_{r}_{c}_{idx}_{tmdb_id}", width='stretch'):
                    if tmdb_id:
                        goto_details(tmdb_id)

                st.markdown(
                    f"""
                    <div class='movie-title' style='margin-top: 8px; color: #1f2937;'>
                        {title}
                    </div>
                    """,
                    unsafe_allow_html=True,
                )
                st.markdown('</div>', unsafe_allow_html=True)
                st.markdown('</div>', unsafe_allow_html=True)


def to_cards_from_tfidf_items(tfidf_items):
    cards = []
    for x in tfidf_items or []:
        tmdb = x.get("tmdb") or {}
        if tmdb.get("tmdb_id"):
            cards.append(
                {
                    "tmdb_id": tmdb["tmdb_id"],
                    "title": tmdb.get("title") or x.get("title") or "Untitled",
                    "poster_url": tmdb.get("poster_url"),
                }
            )
    return cards


# =============================
# IMPORTANT: Robust TMDB search parsing
# Supports BOTH API shapes:
# 1) raw TMDB: {"results":[{id,title,poster_path,...}]}
# 2) list cards: [{tmdb_id,title,poster_url,...}]
# =============================
def parse_tmdb_search_to_cards(data, keyword: str, limit: int = 24):
    """
    Returns:
      suggestions: list[(label, tmdb_id)]
      cards: list[{tmdb_id,title,poster_url}]
    """
    keyword_l = keyword.strip().lower()

    # A) If API returns dict with 'results'
    if isinstance(data, dict) and "results" in data:
        raw = data.get("results") or []
        raw_items = []
        for m in raw:
            title = (m.get("title") or "").strip()
            tmdb_id = m.get("id")
            poster_path = m.get("poster_path")
            if not title or not tmdb_id:
                continue
            raw_items.append(
                {
                    "tmdb_id": int(tmdb_id),
                    "title": title,
                    "poster_url": f"{TMDB_IMG}{poster_path}" if poster_path else None,
                    "release_date": m.get("release_date", ""),
                }
            )

    # B) If API returns already as list
    elif isinstance(data, list):
        raw_items = []
        for m in data:
            # might be {tmdb_id,title,poster_url}
            tmdb_id = m.get("tmdb_id") or m.get("id")
            title = (m.get("title") or "").strip()
            poster_url = m.get("poster_url")
            if not title or not tmdb_id:
                continue
            raw_items.append(
                {
                    "tmdb_id": int(tmdb_id),
                    "title": title,
                    "poster_url": poster_url,
                    "release_date": m.get("release_date", ""),
                }
            )
    else:
        return [], []

    # Word-match filtering (contains)
    matched = [x for x in raw_items if keyword_l in x["title"].lower()]

    # If nothing matched, fallback to raw list (so never blank)
    final_list = matched if matched else raw_items

    # Suggestions = top 10 labels
    suggestions = []
    for x in final_list[:10]:
        year = (x.get("release_date") or "")[:4]
        label = f"{x['title']} ({year})" if year else x["title"]
        suggestions.append((label, x["tmdb_id"]))

    # Cards = top N
    cards = [
        {"tmdb_id": x["tmdb_id"], "title": x["title"], "poster_url": x["poster_url"]}
        for x in final_list[:limit]
    ]
    return suggestions, cards


# =============================
# SIDEBAR (clean)
# =============================
with st.sidebar:
    st.markdown(
        """
        <div style='
            background: #f1f5f9;
            padding: 1.25rem;
            border-radius: 12px;
            color: #000000;
            margin-bottom: 1.5rem;
            text-align: center;
            border: 1px solid #d9d6ce;
        '>
            <div style='font-size: 1.7rem; font-weight: 700; margin-bottom: 0.35rem;'>🎬</div>
            <div style='font-weight: 700;'>NLPCine</div>
            <div style='font-size: 0.85rem; color: #374151;'>Movie Recommendations</div>
        </div>
        """,
        unsafe_allow_html=True,
    )
    
    if st.button("🏠 Back to Home", width='stretch'):
        goto_home()

    st.divider()
    
    st.markdown("### ⚙️ Settings")
    st.markdown("**Display Preferences**")
    
    grid_cols = st.slider("Grid Columns", 3, 8, st.session_state.grid_cols, help="Adjust the number of movie columns")
    st.session_state.grid_cols = grid_cols
    
    st.markdown("---")

# =============================
# HEADER
# =============================
st.markdown(
    """
    <div class='hero-section'>
        <div class='hero-title'>🎬 NLPCine</div>
        <div class='hero-subtitle'>Find the right movie faster with clean, simple recommendations.</div>
    </div>
    """,
    unsafe_allow_html=True,
)

# ==========================================================
# VIEW: HOME
# ==========================================================
if st.session_state.view == "home":
    # Enhanced search input
    st.markdown('<div class="search-container">', unsafe_allow_html=True)
    col1, col2 = st.columns([4, 1])
    with col1:
        typed = st.text_input(
            "🔍 Search for movies",
            placeholder="Type: Avengers, Avatar, Inception...",
            label_visibility="collapsed",
        )
    with col2:
        st.markdown(
            f"<div style='margin-top: 10px; font-size: 0.9rem; color: #6b7280;'>Trending today ✨</div>",
            unsafe_allow_html=True,
        )
    st.markdown('</div>', unsafe_allow_html=True)

    # Quick category selector
    st.markdown('<div class="category-container">', unsafe_allow_html=True)
    st.markdown('<div style="margin-bottom: 1rem;"><strong>Browse by Category</strong></div>', unsafe_allow_html=True)
    
    cat_cols = st.columns(5)
    categories = [
        ("🔥 Trending", "trending"),
        ("⭐ Popular", "popular"),
        ("🏆 Top Rated", "top_rated"),
        ("🎭 Now Playing", "now_playing"),
        ("🎬 Upcoming", "upcoming"),
    ]
    
    selected_category = None
    for idx, (label, cat_key) in enumerate(categories):
        with cat_cols[idx]:
            if st.button(label, width='stretch', key=f"cat_{cat_key}"):
                st.session_state.home_category = cat_key
                selected_category = cat_key
    st.markdown('</div>', unsafe_allow_html=True)

    st.divider()

    # SEARCH MODE (Autocomplete + word-match results)
    if typed.strip():
        if len(typed.strip()) < 2:
            st.markdown(
                '<div class="info-msg">✨ Type at least 2 characters to see suggestions</div>',
                unsafe_allow_html=True,
            )
        else:
            st.markdown(
                f'<div class="suggestions-box"><strong>🔎 Searching for:</strong> <em>{typed.strip()}</em></div>',
                unsafe_allow_html=True,
            )
            data, err = api_get_json("/tmdb/search", params={"query": typed.strip()})

            if err or data is None:
                st.markdown(
                    f'<div class="error-msg">❌ Search failed: {err}</div>',
                    unsafe_allow_html=True,
                )
            else:
                suggestions, cards = parse_tmdb_search_to_cards(
                    data, typed.strip(), limit=24
                )

                # Dropdown
                if suggestions:
                    labels = ["-- Select a movie --"] + [s[0] for s in suggestions]
                    selected = st.selectbox("Quick Select", labels, index=0, label_visibility="collapsed")

                    if selected != "-- Select a movie --":
                        # map label -> id
                        label_to_id = {s[0]: s[1] for s in suggestions}
                        goto_details(label_to_id[selected])
                else:
                    st.markdown(
                        '<div class="info-msg">🤔 No suggestions found. Try another keyword.</div>',
                        unsafe_allow_html=True,
                    )

                if cards:
                    st.markdown('<div class="section-header">📺 Search Results</div>', unsafe_allow_html=True)
                    poster_grid(cards, cols=grid_cols, key_prefix="search_results")

        st.stop()

    # HOME FEED MODE
    home_category = st.session_state.home_category
    grid_cols = st.session_state.grid_cols

    category_labels = {
        "trending": "🔥 Trending Now",
        "popular": "⭐ Popular Movies",
        "top_rated": "🏆 Top Rated",
        "now_playing": "🎭 Now Playing",
        "upcoming": "🎬 Upcoming",
    }
    
    st.markdown(
        f"<div class='section-header'>{category_labels.get(home_category, home_category.replace('_', ' ').title())}</div>",
        unsafe_allow_html=True,
    )

    home_cards, err = api_get_json(
        "/home", params={"category": home_category, "limit": 24}
    )
    if err or not home_cards:
        st.markdown(
            f'<div class="error-msg">❌ Home feed failed: {err or "Unknown error"}</div>',
            unsafe_allow_html=True,
        )
        st.stop()

    poster_grid(home_cards, cols=grid_cols, key_prefix="home_feed")

# ==========================================================
# VIEW: DETAILS
# ==========================================================
elif st.session_state.view == "details":
    grid_cols = st.session_state.grid_cols
    
    tmdb_id = st.session_state.selected_tmdb_id
    if not tmdb_id:
        st.warning("No movie selected.")
        if st.button("← Back to Home"):
            goto_home()
        st.stop()

    # Top navigation bar
    col1, col2 = st.columns([8, 2])
    with col1:
        st.markdown("<div style='margin-top: 0.5rem;'></div>", unsafe_allow_html=True)
    with col2:
        if st.button("← Back to Home", width='stretch'):
            goto_home()

    # Details (your FastAPI safe route)
    data, err = api_get_json(f"/movie/id/{tmdb_id}")
    if err or not data:
        st.markdown(
            f'<div class="error-msg">❌ Could not load details: {err or "Unknown error"}</div>',
            unsafe_allow_html=True,
        )
        st.stop()

    # Layout: Poster LEFT, Details RIGHT
    left, right = st.columns([1, 2.4], gap="large")

    with left:
        st.markdown(
            """
            <div style='
                border-radius: 16px;
                overflow: hidden;
                box-shadow: 0 8px 32px rgba(0,0,0,0.15);
                background: white;
            '>
            """,
            unsafe_allow_html=True,
        )
        if data.get("poster_url"):
            st.image(data["poster_url"], width='stretch')
        else:
            st.markdown(
                """
                <div style='
                    background: linear-gradient(135deg, #0f766e 0%, #134e4a 100%);
                    aspect-ratio: 2/3;
                    display: flex;
                    align-items: center;
                    justify-content: center;
                    color: white;
                    font-size: 3rem;
                '>
                    🖼️
                </div>
                """,
                unsafe_allow_html=True,
            )
        st.markdown("</div>", unsafe_allow_html=True)

    with right:
        st.markdown(
            """
            <div style='
                border-radius: 16px;
                background: linear-gradient(135deg, rgba(15, 118, 110, 0.06) 0%, rgba(31, 41, 55, 0.05) 100%);
                padding: 2rem;
                border: 1px solid rgba(15, 118, 110, 0.2);
            '>
            """,
            unsafe_allow_html=True,
        )
        
        st.markdown(f"<div style='font-size: 2.2rem; font-weight: 700; color: #1f2937; margin-bottom: 0.5rem;'>{data.get('title', '')}</div>", unsafe_allow_html=True)
        
        release = data.get("release_date") or "-"
        genres = ", ".join([g["name"] for g in data.get("genres", [])]) or "-"
        vote = data.get("vote_average") or "-"
        
        st.markdown(
            f"""
            <div style='display: grid; grid-template-columns: 1fr 1fr; gap: 1rem; margin-bottom: 1.5rem;'>
                <div style='background: white; padding: 1rem; border-radius: 8px; border-left: 4px solid #0f766e;'>
                    <div style='font-size: 0.85rem; color: #6b7280; font-weight: 600;'>RELEASE DATE</div>
                    <div style='font-size: 1.1rem; font-weight: 600; color: #1f2937;'>{release}</div>
                </div>
                <div style='background: white; padding: 1rem; border-radius: 8px; border-left: 4px solid #115e59;'>
                    <div style='font-size: 0.85rem; color: #6b7280; font-weight: 600;'>RATING</div>
                    <div style='font-size: 1.1rem; font-weight: 600; color: #f59e0b;'>⭐ {vote}</div>
                </div>
            </div>
            """,
            unsafe_allow_html=True,
        )
        
        st.markdown(
            f"""
            <div style='background: white; padding: 1rem; border-radius: 8px; margin-bottom: 1rem;'>
                <div style='font-size: 0.85rem; color: #6b7280; font-weight: 600; margin-bottom: 0.5rem;'>GENRES</div>
                <div style='display: flex; flex-wrap: wrap; gap: 0.5rem;'>
            """,
            unsafe_allow_html=True,
        )
        
        for genre in data.get("genres", [])[:5]:
            st.markdown(
                f"""
                <span style='
                    background: linear-gradient(135deg, #0f766e 0%, #115e59 100%);
                    color: white;
                    padding: 0.35rem 0.75rem;
                    border-radius: 20px;
                    font-size: 0.85rem;
                    font-weight: 500;
                '>
                    {genre.get("name", "")}
                </span>
                """,
                unsafe_allow_html=True,
            )
        
        st.markdown("</div></div>", unsafe_allow_html=True)
        
        st.markdown("---")
        st.markdown("### 📖 Overview")
        st.write(data.get("overview") or "No overview available.")
        st.markdown("</div>", unsafe_allow_html=True)

    if data.get("backdrop_url"):
        st.markdown("### 🎞️ Backdrop")
        st.markdown(
            """
            <div style='
                border-radius: 12px;
                overflow: hidden;
                box-shadow: 0 8px 24px rgba(0,0,0,0.1);
            '>
            """,
            unsafe_allow_html=True,
        )
        st.image(data["backdrop_url"], width='stretch')
        st.markdown("</div>", unsafe_allow_html=True)

    st.divider()
    st.markdown("### ✨ Recommendations For You")

    # Recommendations (TF-IDF + Genre) via your bundle endpoint
    title = (data.get("title") or "").strip()
    if title:
        bundle, err2 = api_get_json(
            "/movie/search",
            params={"query": title, "tfidf_top_n": 12, "genre_limit": 12},
        )

        if not err2 and bundle:
            st.markdown("#### 🔍 Similar Movies (Content-Based)")
            poster_grid(
                to_cards_from_tfidf_items(bundle.get("tfidf_recommendations")),
                cols=grid_cols,
                key_prefix="details_tfidf",
            )

            st.markdown("#### 🎭 More From This Genre")
            poster_grid(
                bundle.get("genre_recommendations", []),
                cols=grid_cols,
                key_prefix="details_genre",
            )
        else:
            st.markdown(
                '<div class="info-msg">📚 Showing Genre recommendations</div>',
                unsafe_allow_html=True,
            )
            genre_only, err3 = api_get_json(
                "/recommend/genre", params={"tmdb_id": tmdb_id, "limit": 18}
            )
            if not err3 and genre_only:
                poster_grid(
                    genre_only, cols=grid_cols, key_prefix="details_genre_fallback"
                )
            else:
                st.markdown(
                    '<div class="info-msg">💭 No recommendations available right now</div>',
                    unsafe_allow_html=True,
                )
    else:
        st.markdown(
            '<div class="error-msg">⚠️ No title available to compute recommendations</div>',
            unsafe_allow_html=True,
        )