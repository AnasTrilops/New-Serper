import io
import re
import json
from pathlib import Path
from datetime import datetime

import pandas as pd
import streamlit as st

from scraper import run_scraper
from state_data import state_to_cities
from query_presets import query_presets

OUTPUT_DIR = Path("saved_runs")
OUTPUT_DIR.mkdir(exist_ok=True)

st.set_page_config(
    page_title="Clinic Scraper",
    page_icon="🩺",
    layout="wide",
    initial_sidebar_state="expanded",
)
st.markdown("""
    <style>
    /* Custom CSS for Dropdown to remove extra padding/margin */
    div[data-baseweb="select"] > div {
        padding-top: 0 !important;   /* Remove any padding on top */
        margin-top: 0 !important;    /* Remove any margin on top */
    }
    </style>
""", unsafe_allow_html=True)

st.markdown("""
<style>
@import url('https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600;700&display=swap');

html, body, [class*="css"] {
    font-family: 'Inter', sans-serif;
}

.stApp {
    background: #e5e7eb !important;
    color: #0f172a;
}

div[data-testid="stAppViewContainer"] > .main {
    background: #e5e7eb !important;
}
            
html {
    background: linear-gradient(180deg, #0f172a 0%, #172554 100%) !important;
}
            
/* Main container */
.block-container {
    padding-top: 1.5rem;
    padding-bottom: 2rem;
    max-width: 1350px;
}

/* Sidebar + top bar + collapsed edge fix */
section[data-testid="stSidebar"] {
    background: linear-gradient(180deg, #0f172a 0%, #172554 100%) !important;
    border-right: none !important;
    box-shadow: none !important;
}

section[data-testid="stSidebar"] label,
section[data-testid="stSidebar"] [data-testid="stWidgetLabel"],
section[data-testid="stSidebar"] .stMarkdown,
section[data-testid="stSidebar"] .stCaption,
section[data-testid="stSidebar"] .stSelectbox label,
section[data-testid="stSidebar"] .stMultiSelect label {
    color: #e5eefc !important;
}
            
header[data-testid="stHeader"] {
    background: linear-gradient(180deg, #0f172a 0%, #172554 100%) !important;
    border-bottom: none !important;
    box-shadow: none !important;
}

.stAppHeader {
    background: linear-gradient(180deg, #0f172a 0%, #172554 100%) !important;
    box-shadow: none !important;
}

[data-testid="stSidebarCollapsedControl"] {
    background: linear-gradient(180deg, #0f172a 0%, #172554 100%) !important;
    box-shadow: none !important;
    border: none !important;
}

[data-testid="collapsedControl"] {
    background: linear-gradient(180deg, #0f172a 0%, #172554 100%) !important;
    border-right: none !important;
    border: none !important;
    border-radius: 0 !important;
    box-shadow: none !important;
    margin: 0 !important;
    padding: 0 !important;
    min-width: 48px !important;
}

[data-testid="stSidebarCollapsedControl"] > div,
[data-testid="collapsedControl"] > div,
[data-testid="collapsedControl"] > button,
[data-testid="stSidebarCollapsedControl"] > button {
    background: linear-gradient(180deg, #0f172a 0%, #172554 100%) !important;
    border: none !important;
    box-shadow: none !important;
}

[data-testid="stSidebarCollapsedControl"]::before,
[data-testid="stSidebarCollapsedControl"]::after,
[data-testid="collapsedControl"]::before,
[data-testid="collapsedControl"]::after,
header[data-testid="stHeader"]::before,
header[data-testid="stHeader"]::after {
    content: "" !important;
    background: linear-gradient(180deg, #0f172a 0%, #172554 100%) !important;
    border: none !important;
    box-shadow: none !important;
}

button[kind="header"] {
    background: transparent !important;
    color: #e5eefc !important;
    border: none !important;
    box-shadow: none !important;
}

button[kind="header"]:hover {
    background: rgba(255,255,255,0.08) !important;
    color: #ffffff !important;
}

/* remove animation seam */
section[data-testid="stSidebar"],
[data-testid="stSidebarCollapsedControl"],
[data-testid="collapsedControl"],
header[data-testid="stHeader"] {
    transition: ease !important;
}

section[data-testid="stSidebar"] .stSelectbox div[data-baseweb="select"] > div,
section[data-testid="stSidebar"] .stMultiSelect div[data-baseweb="select"] > div {
    background: rgba(255,255,255,0.08) !important;
    border: 1px solid rgba(255,255,255,0.12) !important;
    border-radius: 12px !important;
    color: #d1d5db !important;
}
            
section[data-testid="stSidebar"] .stSelectbox div[data-baseweb="select"] span,
section[data-testid="stSidebar"] .stMultiSelect div[data-baseweb="select"] span {
    color: #d1d5db !important;
}

section[data-testid="stSidebar"] .stSelectbox div[data-baseweb="select"] input,
section[data-testid="stSidebar"] .stSelectbox div[data-baseweb="select"] div[role="combobox"],
section[data-testid="stSidebar"] .stSelectbox div[data-baseweb="select"] div[aria-expanded],
section[data-testid="stSidebar"] .stMultiSelect div[data-baseweb="select"] input,
section[data-testid="stSidebar"] .stMultiSelect div[data-baseweb="select"] div[role="combobox"],
section[data-testid="stSidebar"] .stMultiSelect div[data-baseweb="select"] div[aria-expanded] {
    color: #e2e8f0 !important;
    -webkit-text-fill-color: #e2e8f0 !important;
    opacity: 1 !important;
}

/* Make selected field text same in both closed dropdowns */
section[data-testid="stSidebar"] div[data-baseweb="select"] > div,
section[data-testid="stSidebar"] div[data-baseweb="select"] > div * {
    font-family: 'Inter', sans-serif !important;
    font-size: 14px !important;
    font-weight: 400 !important;
    color: #e2e8f0 !important;
    -webkit-text-fill-color: #e2e8f0 !important;
}

/* Normal dropdown menu + virtualized dropdown menu */
div[data-baseweb="popover"] div[role="option"],
div[data-baseweb="popover"] div[role="option"] *,
div[data-baseweb="menu"] div[role="option"],
div[data-baseweb="menu"] div[role="option"] *,
ul[role="listbox"] li,
ul[role="listbox"] li *,
div[data-testid="stSelectboxVirtualDropdown"] > div,
div[data-testid="stSelectboxVirtualDropdown"] > div *,
div[data-testid="stSelectboxVirtualDropdown"] [role="option"],
div[data-testid="stSelectboxVirtualDropdown"] [role="option"] * {
    font-family: 'Inter', sans-serif !important;
    font-size: 14px !important;
    font-weight: 500 !important;
    color: #111827 !important;
    -webkit-text-fill-color: #111827 !important;
    opacity: 1 !important;
    letter-spacing: 0 !important;
    text-rendering: optimizeLegibility !important;
}

/* Selected / hovered option should still keep same weight */
div[data-baseweb="popover"] div[role="option"][aria-selected="true"],
div[data-baseweb="popover"] div[role="option"][aria-selected="true"] *,
div[data-testid="stSelectboxVirtualDropdown"] [role="option"][aria-selected="true"],
div[data-testid="stSelectboxVirtualDropdown"] [role="option"][aria-selected="true"] *,
div[data-baseweb="popover"] div[role="option"]:hover,
div[data-baseweb="popover"] div[role="option"]:hover *,
div[data-testid="stSelectboxVirtualDropdown"] [role="option"]:hover,
div[data-testid="stSelectboxVirtualDropdown"] [role="option"]:hover * {
    font-family: 'Inter', sans-serif !important;
    font-size: 14px !important;
    font-weight: 500 !important;
    color: #111827 !important;
    -webkit-text-fill-color: #111827 !important;
}
            /* Force same smoothing for long dropdowns */
div[data-testid="stSelectboxVirtualDropdown"] {
    -webkit-font-smoothing: antialiased !important;
    -moz-osx-font-smoothing: grayscale !important;
}

/* API key input wrapper */
section[data-testid="stSidebar"] .stTextInput > div > div {
    background: #f8fafc !important;
    border: 1px solid rgba(255,255,255,0.12) !important;
    border-radius: 12px !important;
}

/* API key input text */
section[data-testid="stSidebar"] .stTextInput input,
section[data-testid="stSidebar"] .stTextInput input:focus,
section[data-testid="stSidebar"] .stTextInput input:active {
    background: #f8fafc !important;
    color: #111827 !important;
    -webkit-text-fill-color: #111827 !important;
    caret-color: #111827 !important;
    opacity: 1 !important;
    padding-right: 2.2rem !important;
}

/* placeholder text */
section[data-testid="stSidebar"] .stTextInput input::placeholder {
    color: #94a3b8 !important;
    -webkit-text-fill-color: #94a3b8 !important;
}

            
/* hide "Press Enter to apply" text under sidebar input */
section[data-testid="stSidebar"] div[data-testid="InputInstructions"] {
    display: none !important;
}
            
/* dropdowns should show pointer, not I-beam */
section[data-testid="stSidebar"] .stSelectbox,
section[data-testid="stSidebar"] .stSelectbox *,
section[data-testid="stSidebar"] .stMultiSelect,
section[data-testid="stSidebar"] .stMultiSelect * {
    cursor: pointer !important;
}

section[data-testid="stSidebar"] div[data-baseweb="select"] > div {
    cursor: pointer !important;
}

/* password reveal eye icon */
section[data-testid="stSidebar"] input[type="password"]::-ms-reveal,
section[data-testid="stSidebar"] input[type="password"]::-ms-clear,
section[data-testid="stSidebar"] input[type="password"]::-webkit-credentials-auto-fill-button {
    filter: brightness(0) contrast(10) !important;
    opacity: 1 !important;
}

/* Titles */
h1 {
    font-size: 2.2rem !important;
    font-weight: 700 !important;
    color: #0f172a !important;
    letter-spacing: -0.02em;
}

h2, h3 {
    color: #1e293b !important;
}

/* Card feel for metrics */
div[data-testid="metric-container"] {
    background: rgba(255,255,255,0.85);
    border: 1px solid #dbeafe;
    padding: 18px 16px;
    border-radius: 18px;
    box-shadow: 0 8px 24px rgba(15, 23, 42, 0.06);
}

/* Buttons */
.stButton > button,
.stDownloadButton > button {
    border-radius: 12px !important;
    border: none !important;
    font-weight: 600 !important;
    padding: 0.65rem 1rem !important;
    box-shadow: 0 8px 18px rgba(37, 99, 235, 0.18);
    transition: all 0.2s ease;
}

.stButton > button:hover,
.stDownloadButton > button:hover {
    transform: translateY(-1px);
    box-shadow: 0 12px 24px rgba(37, 99, 235, 0.22);
}

/* Primary buttons */
.stButton > button {
    background: linear-gradient(135deg, #2563eb, #1d4ed8) !important;
    color: white !important;
}

/* Download button */
.stDownloadButton > button {
    background: linear-gradient(135deg, #0f766e, #0d9488) !important;
    color: white !important;
}

/* Dataframe card wrapper look */
div[data-testid="stDataFrame"] {
    background: rgba(255,255,255,0.88);
    border: 1px solid #dbeafe;
    border-radius: 18px;
    padding: 8px;
    box-shadow: 0 8px 24px rgba(15, 23, 42, 0.06);
}

/* Expander */
details {
    background: rgba(255,255,255,0.85);
    border: 1px solid #dbeafe;
    border-radius: 16px;
    padding: 0.35rem 0.75rem;
}

/* Success / warning / error */
div[data-baseweb="notification"] {
    border-radius: 14px !important;
}

/* Inputs */
.stTextInput input {
    border-radius: 12px !important;
}

/* Horizontal separators */
hr {
    border-top: 1px solid #dbeafe;
}
            
/* custom loader spinner */
.custom-loader-wrap {
    display: flex;
    justify-content: flex-end;
    align-items: center;
    gap: 8px;
    margin-top: 6px;
    font-size: 14px;
    color: #475569;
}

.custom-loader-spinner {
    width: 13px;
    height: 13px;
    border: 2px solid rgba(100, 116, 139, 0.22);
    border-top-color: #64748b;
    border-right-color: #64748b;
    border-radius: 50%;
    animation: custom-spin 0.7s linear infinite;
}

@keyframes custom-spin {
    to {
        transform: rotate(360deg);
    }
}
</style>
""", unsafe_allow_html=True)



# ==============================
# SIDEBAR / SETTINGS
# ==============================

st.sidebar.markdown("**Search settings**")
st.sidebar.markdown(
    "Enter your Serper API key, choose a state, and let the app scrape built-in city coverage automatically."
)



search_type_options: list[str] = list(query_presets.keys())

query_choice = st.sidebar.selectbox(
    "Search category",
    options=search_type_options,
    index=None,
    placeholder="Choose a clinic category",
    help="Pick clinic type",
)

query: str = query_presets.get(query_choice, "") if query_choice else ""

state_options: list[str] = sorted(state_to_cities.keys())

state = st.sidebar.selectbox(
    "Select State",
    options=state_options,
    index=None,
    placeholder="Choose a state",
    help="Pick a state",
)

cities: list[str] = state_to_cities.get(state, []) if state else []
API_KEY = st.sidebar.text_input(
    "Serper API Key",
    type="password",
    key="api_key",
    placeholder="Add your Serper API key",
    help="Enter API key",
)

if "seen_clinics_by_search" not in st.session_state:
    st.session_state["seen_clinics_by_search"] = {}

if "last_scraped_df" not in st.session_state:
    st.session_state["last_scraped_df"] = None


st.sidebar.markdown("---")
st.sidebar.markdown(
    "- Built-in city coverage for each state\n"
    "- Automatic website email extraction\n"
    "- Export results to Excel when done"
)

st.markdown("""
<div style="
    background: linear-gradient(135deg, rgba(37,99,235,0.10), rgba(14,165,233,0.08));
    border: 1px solid #dbeafe;
    border-radius: 22px;
    padding: 24px 26px;
    margin-bottom: 18px;
    box-shadow: 0 10px 30px rgba(15,23,42,0.06);
">
    <div style="font-size: 2rem; font-weight: 700; color: #0f172a; margin-bottom: 6px;">
        Clinic Scraper
    </div>
    <div style="font-size: 1rem; color: #334155; line-height: 1.6;">
        Professional healthcare lead scraper for state-level city coverage. 
        Collect clinic names, websites, phone numbers, ratings, reviews, and emails in a cleaner workflow.
    </div>
</div>
""", unsafe_allow_html=True)

summary_col1, summary_col2, summary_col3 = st.columns(3)
summary_col1.metric("Selected state", state if state else "-")
summary_col3.metric("Search type", query_choice if query_choice else "-")
summary_col2.metric("Cities included", len(cities))


if query:
    st.markdown(f"**Search query:** {query}")

if state and cities:
    with st.expander(f"View {len(cities)} cities included for {state}", expanded=False):
        cols_per_row = 5

        for i in range(0, len(cities), cols_per_row):
            row_cities = cities[i:i + cols_per_row]
            cols = st.columns(cols_per_row)

            for j in range(cols_per_row):
                with cols[j]:
                    if j < len(row_cities):
                        st.markdown(
                            f"<div style='padding: 6px 0; text-align: left;'>{row_cities[j]}</div>",
                            unsafe_allow_html=True
                        )

# ==============================
# HELPERS
# ==============================

def run_scraper_ui():
    if not query_choice:
        st.warning("Please select a search type.")
        return pd.DataFrame()

    if not state:
        st.warning("Please select a state.")
        return pd.DataFrame()

    if not API_KEY:
        st.warning("Please enter your Serper API key in the sidebar.")
        return pd.DataFrame()

    if not cities:
        st.warning("No cities found for the selected state.")
        return pd.DataFrame()

    status_text = st.empty()
    progress_bar = st.progress(0)

    status_text.markdown(
        """
        <div class="custom-loader-wrap">
            <div class="custom-loader-spinner"></div>
            <div>Scraping in progress...</div>
        </div>
        """,
        unsafe_allow_html=True,
    )

    try:
        df = run_scraper(
            api_key=API_KEY,
            query=query,
            cities=cities,
            extract_emails=True,
        )
    except Exception as e:
        status_text.empty()
        progress_bar.empty()
        st.error(f"Scraping failed: {e}")
        return pd.DataFrame()

    status_text.empty()
    progress_bar.empty()

    if df.empty:
        st.warning("No results were found.")
        return pd.DataFrame()

    return df

# ==============================
# UI BUTTON
# ==============================
def slugify_filename_part(value: str) -> str:
    value = str(value).strip().lower()
    value = value.replace("&", "and")
    value = re.sub(r"[^a-z0-9]+", "_", value)
    value = re.sub(r"_+", "_", value).strip("_")
    return value


filename_category_map = {
    "Chiropractic Clinics": "chiropractor",
    "Dental Clinics": "dental",
    "Dermatology Clinics": "dermatology",
    "Mental health Clinics": "mental_health",
    "Weight loss Clinics": "weight_loss",
    "Pediatrician Clinics": "pediatric",
    "Eye Care Clinics": "eye_care",
    "Hair Loss Clinics": "hair_loss",
    "Pain Management Clinics": "pain_management",
    "Women's Health Clinics": "womens_health",
    "Men's Health Clinics": "mens_health",
    "Addiction Treatment Centers": "addiction_treatment_centers",
    "Home Healthcare Services": "home_healthcare_services"

}


scrape_col, reset_col, full_reset_col = st.columns([6.8, 1.1, 0.9])

with scrape_col:
    start_scraping = st.button("Start Scraping", use_container_width=True)

with reset_col:
    clear_results = st.button(
        "Clear",
        use_container_width=True,
        help="This will clear only the currently visible scraped leads from the screen. It will not remove the temporary saved scrape memory used for future duplicate checking."
    )

with full_reset_col:
    full_reset = st.button(
        "Clear All",
        use_container_width=True,
        help="This will clear all temporary saved data, including generated leads and saved scrape memory. After this, previously scraped data cannot be reused for further scraping or duplicate prevention."
    )

if clear_results:
    st.session_state["last_scraped_df"] = None
    st.success("Generated leads cleared.")

if full_reset:
    st.session_state["last_scraped_df"] = None
    st.session_state["seen_clinics_by_search"] = {}
    st.success("All generated leads and scrape memory cleared.")

if start_scraping:
    st.session_state["last_scraped_df"] = None
    df = run_scraper_ui()
    st.session_state["last_scraped_df"] = df.copy() if not df.empty else None


df = st.session_state["last_scraped_df"]

if df is not None and not df.empty:
    st.success(f"Done! {len(df)} new records found")

    state_slug = slugify_filename_part(state)
    category_slug = filename_category_map.get(
        query_choice,
        slugify_filename_part(query_choice)
    )

    excel_filename = f"{state_slug}_{category_slug}.xlsx"
    json_filename = f"{state_slug}_{category_slug}.json"

    json_path = OUTPUT_DIR / json_filename

    # Build JSON payload
    json_payload = {
        "state": state,
        "category": query_choice,
        "total": int(len(df)),
        "records": df.to_dict(orient="records"),
    }

    # Save only JSON automatically
    with open(json_path, "w", encoding="utf-8") as f:
        json.dump(json_payload, f, indent=2, ensure_ascii=False)

    # Keep Excel only in memory for the download button
    excel_buffer = io.BytesIO()
    with pd.ExcelWriter(excel_buffer, engine="openpyxl") as writer:
        df.to_excel(writer, index=False, sheet_name="Clinics")
    excel_data = excel_buffer.getvalue()

    st.download_button(
        label="Download Excel",
        data=excel_data,
        file_name=excel_filename,
        mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
    )

    df_display = df.copy()

    if "No." in df_display.columns:
        df_display = df_display.drop(columns=["No."])

    df_display.insert(0, "No.", range(1, len(df_display) + 1))

    st.dataframe(df_display, use_container_width=True, hide_index=True)