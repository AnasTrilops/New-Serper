import re
import threading
from concurrent.futures import ThreadPoolExecutor, as_completed
from urllib.parse import urljoin, urlparse
from urllib.parse import urlparse
import re
import requests
from requests.adapters import HTTPAdapter
from urllib3.util.retry import Retry
import pandas as pd


SERPER_URL = "https://google.serper.dev/maps"

# ──────────────────────────────────────────────
# HTTP SESSION (shared, with retries)
# ──────────────────────────────────────────────

_session = requests.Session()
_retries = Retry(total=3, backoff_factor=0.3, status_forcelist=[429, 500, 502, 503, 504])
_adapter = HTTPAdapter(max_retries=_retries, pool_connections=100, pool_maxsize=100)
_session.mount("http://", _adapter)
_session.mount("https://", _adapter)
_session.headers.update({"User-Agent": "Mozilla/5.0"})

EMAIL_RE = re.compile(r"[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}")

# ──────────────────────────────────────────────
# NORMALISATION HELPERS
# ──────────────────────────────────────────────

def normalize_site(url: str) -> str:
    if not url or str(url).strip().upper() == "N/A":
        return ""
    url = url.strip()
    if not url.startswith(("http://", "https://")):
        url = "https://" + url
    parsed = urlparse(url)
    return f"{parsed.scheme}://{parsed.netloc}" if parsed.netloc else ""


def normalize_text(value: str) -> str:
    if not value or str(value).strip().upper() == "N/A":
        return ""
    return re.sub(r"\s+", " ", str(value).strip().lower())


def normalize_phone(phone: str) -> str:
    if not phone or str(phone).strip().upper() == "N/A":
        return ""
    return re.sub(r"\D", "", str(phone))


def normalize_name(name: str) -> str:
    name = normalize_text(name)
    return re.sub(r"[^a-z0-9\s]", "", name)


def normalize_address(address: str) -> str:
    address = normalize_text(address)
    for long, short in [
        ("street", "st"), ("road", "rd"), ("avenue", "ave"),
        ("boulevard", "blvd"), ("drive", "dr"), ("lane", "ln"), ("suite", "ste"),
    ]:
        address = address.replace(long, short)
    return re.sub(r"[^a-z0-9\s]", "", address)


def normalize_review_value(value):
    if isinstance(value, list):
        return len(value)
    if isinstance(value, dict):
        return value.get("count", value.get("total", "N/A"))
    return value


def get_value(place: dict, keys: list):
    for key in keys:
        if key in place and place[key] not in (None, ""):
            return normalize_review_value(place[key])
    return "N/A"


# ──────────────────────────────────────────────
# DEDUPLICATION
# ──────────────────────────────────────────────

def build_dedupe_key(row) -> str:
    phone   = normalize_phone(row.get("Phone", ""))
    website = normalize_site(row.get("Website", ""))
    name    = normalize_name(row.get("Name", ""))
    address = normalize_address(row.get("Address", ""))

    if website and phone:
        return f"wp::{website}::{phone}"
    if phone and name:
        return f"pn::{phone}::{name}"
    if website and name:
        return f"wn::{website}::{name}"
    if name and address:
        return f"na::{name}::{address}"
    if name:
        return f"n::{name}"
    return ""


def dedupe_dataframe(df: pd.DataFrame, include_email: bool = False) -> pd.DataFrame:
    if df.empty:
        return df

    df = df.copy()
    df["DedupeKey"] = df.apply(build_dedupe_key, axis=1)

    df_with    = df[df["DedupeKey"] != ""].drop_duplicates(subset=["DedupeKey"], keep="first")
    df_without = df[df["DedupeKey"] == ""].copy()

    subset = ["Name", "Address", "Phone", "Website", "City"]
    if include_email:
        subset.append("Email")
    df_without = df_without.drop_duplicates(subset=subset, keep="first")

    df = pd.concat([df_with, df_without], ignore_index=True)
    df.drop(columns=["DedupeKey"], inplace=True, errors="ignore")
    return df.reset_index(drop=True)


# ──────────────────────────────────────────────
# EMAIL EXTRACTION
# ──────────────────────────────────────────────

_BLOCKED_EMAIL_PARTS = [
    "example", "test", "domain.com", "user@", "@domain.",
    "email@", "name@", "yourname@", "youremail@", "sample", "placeholder",
    "micahrich.com", "rfuenzalida.com", "duluth.com"
]
_PREFERRED_EMAIL_PREFIXES = [
    "info@", "contact@", "hello@", "support@", "office@",
    "admin@", "appointments@", "care@", "team@",
]


def find_email_in_html(html: str) -> str:
    emails = EMAIL_RE.findall(html)
    preferred, fallback = [], []
    for email in emails:
        e = email.lower()
        if any(x in e for x in _BLOCKED_EMAIL_PARTS):
            continue
        if any(e.startswith(p) for p in _PREFERRED_EMAIL_PREFIXES):
            preferred.append(email)
        else:
            fallback.append(email)
    return preferred[0] if preferred else (fallback[0] if fallback else "N/A")

BAD_EMAIL_SUBSTRINGS = [
    ".png", ".jpg", ".jpeg", ".webp", ".svg", ".gif", ".css", ".js",
    "fancybox", "sprite", "font", "woff", "woff2", "indiantypefoundry",
    "latofonts"
]

def is_valid_email_candidate(email: str) -> bool:
    if not email:
        return False

    email = email.strip().lower()

    if "@" not in email:
        return False

    if any(bad in email for bad in BAD_EMAIL_SUBSTRINGS):
        return False

    if any(bad in email for bad in _BLOCKED_EMAIL_PARTS):
        return False

    if not re.match(r"^[a-z0-9._%+\-]+@[a-z0-9.\-]+\.[a-z]{2,}$", email):
        return False

    local, domain = email.split("@", 1)

    if local in {"user", "email", "name", "test", "admin123"}:
        return False

    if domain in {"gmail.com", "yahoo.com", "hotmail.com", "outlook.com"}:
        generic_allowed_prefixes = {
            "info", "contact", "office", "hello", "appointments",
            "appts", "frontdesk", "reception", "team"
        }
        if local not in generic_allowed_prefixes:
            return False

    return True

def pick_best_email(candidates: list[str], site_url: str) -> str:
    cleaned = []
    seen = set()

    for email in candidates:
        email = email.strip().lower()
        if email in seen:
            continue
        seen.add(email)

        if not is_valid_email_candidate(email):
            continue

        cleaned.append(email)

    if not cleaned:
        return "N/A"

    same_domain = [e for e in cleaned if email_matches_site_domain(e, site_url)]

    priority_prefixes = (
        "info@", "contact@", "hello@", "office@", "appointments@",
        "appts@", "team@", "admin@", "frontdesk@", "reception@"
    )

    same_domain_priority = [e for e in same_domain if e.startswith(priority_prefixes)]
    if same_domain_priority:
        return same_domain_priority[0]

    if same_domain:
        return same_domain[0]

    fallback_priority = [e for e in cleaned if e.startswith(priority_prefixes)]
    fallback_priority = [e for e in fallback_priority if "gmail.com" not in e and "yahoo.com" not in e]
    if fallback_priority:
        return fallback_priority[0]

    nongeneric = [e for e in cleaned if not any(d in e for d in ["gmail.com", "yahoo.com", "hotmail.com", "outlook.com"])]
    if nongeneric:
        return nongeneric[0]

    return "N/A"


def extract_email_fast(base_url: str) -> str:
    try:
        base_url = normalize_site(base_url)
        if not base_url:
            return "N/A"

        skip = ("facebook.com", "instagram.com", "linkedin.com")
        if any(d in base_url.lower() for d in skip):
            return "N/A"

        for path in ["", "/contact", "/contact-us", "/about"]:
            try:
                url = urljoin(base_url + "/", path.lstrip("/"))
                resp = requests.get(
                    url,
                    headers={"User-Agent": "Mozilla/5.0"},
                    timeout=(2, 3),
                    allow_redirects=True,
                )
                if resp.status_code != 200:
                    continue

                html = resp.text[:150_000]
                emails = EMAIL_RE.findall(html)
                email = pick_best_email(emails, base_url)

                if email != "N/A":
                    return email
            except Exception:
                continue

        return "N/A"
    except Exception:
        return "N/A"


# ──────────────────────────────────────────────
# MAIN SCRAPER
# ──────────────────────────────────────────────

SERPER_WORKERS = 4
EMAIL_WORKERS  = 15
RESULTS_PER_CITY = 20

def normalize_city_name(value: str) -> str:
    if not value:
        return ""
    value = str(value).strip().lower()
    value = value.replace("saint ", "st ")
    value = value.replace("st. ", "st ")
    value = re.sub(r"\s+", " ", value)
    return value

def extract_city_from_address(address: str) -> str:
    if not address or str(address).strip().upper() == "N/A":
        return "N/A"

    parts = [p.strip() for p in str(address).split(",")]

    if len(parts) >= 3:
        return parts[-2]
    elif len(parts) >= 2:
        return parts[-2]

    return "N/A"

def get_base_domain(url: str) -> str:
    try:
        host = urlparse(url).netloc.lower()
        host = host.replace("www.", "")
        return host
    except Exception:
        return ""

def email_matches_site_domain(email: str, site_url: str) -> bool:
    email_domain = email.split("@")[-1].lower()
    site_domain = get_base_domain(site_url)

    if not email_domain or not site_domain:
        return False

    return (
        email_domain == site_domain
        or site_domain.endswith(email_domain)
        or email_domain.endswith(site_domain)
    )

def run_scraper(
    api_key: str,
    query: str,
    cities: list[str],
    extract_emails: bool = True,
) -> pd.DataFrame:
    headers = {
        "X-API-KEY": api_key,
        "Content-Type": "application/json",
    }

    query_blocked  = threading.Event()
    blocked_reason: dict = {}
    clinics: list[dict] = []
    lock = threading.Lock()

    def fetch_city(city: str) -> list[dict]:
        
        if query_blocked.is_set():
            return []

        payload = {"q": query, "location": city, "num": RESULTS_PER_CITY}

        try:
            resp = _session.post(SERPER_URL, json=payload, headers=headers, timeout=30)

            if resp.status_code != 200:
                if resp.status_code == 400 and "Query not allowed" in resp.text:
                    blocked_reason["msg"] = (
                        "Serper rejected the request: Query not allowed. "
                        "Check your plan or try a different search category."
                    )
                    query_blocked.set()
                return []

            places = resp.json().get("places", [])

            rows = []
            for place in places:
                rows.append({
                    "Name": place.get("title", "N/A"),
                    "Address": place.get("address", "N/A"),
                    "Phone": place.get("phoneNumber", "N/A"),
                    "Website": place.get("website", "N/A"),
                    "Email": "N/A",
                    "SearchedCity": city,
                    "City": place.get("address", "N/A"),
                    "Rating": get_value(place, ["rating", "ratingScore", "stars"]),
                    "Reviews": get_value(place, ["ratingCount", "reviewCount", "reviews", "totalReviews"]),
                })
            return rows

        except Exception:
            return []

    # --- fetch all cities concurrently ---
    with ThreadPoolExecutor(max_workers=min(SERPER_WORKERS, len(cities))) as pool:
        futures = {pool.submit(fetch_city, city): city for city in cities}
        for future in as_completed(futures):
            clinics.extend(future.result())

    if query_blocked.is_set():
        raise ValueError(blocked_reason.get("msg", "Query blocked by Serper."))

    df = pd.DataFrame(clinics)
    if df.empty:
        return df

    df["City"] = df["Address"].apply(extract_city_from_address)

    df["SearchedCityName"] = df["SearchedCity"].apply(lambda x: str(x).split(",")[0].strip() if x else "")
    df["NormCity"] = df["City"].apply(normalize_city_name)
    df["NormSearchedCity"] = df["SearchedCityName"].apply(normalize_city_name)

    df = df[df["NormCity"] == df["NormSearchedCity"]].copy()

    df.drop(columns=["SearchedCityName", "NormCity", "NormSearchedCity"], inplace=True, errors="ignore")
    if df.empty:
        return df

    df = dedupe_dataframe(df, include_email=False)



    # --- email extraction ---
    if extract_emails:
        unique_sites = [
            s for s in df["Website"]
            .dropna()
            .astype(str)
            .loc[lambda s: s.ne("N/A")]
            .map(normalize_site)
            .unique()
            if s
        ]

        email_map: dict[str, str] = {}
        with ThreadPoolExecutor(max_workers=min(EMAIL_WORKERS, len(unique_sites) or 1)) as pool:
            futures = {pool.submit(extract_email_fast, site): site for site in unique_sites}
            for future in as_completed(futures):
                site = futures[future]
                email_map[site] = future.result()

        df["NormalizedWebsite"] = df["Website"].map(normalize_site)
        df["Email"] = df["NormalizedWebsite"].map(email_map).fillna("N/A")
        df.drop(columns=["NormalizedWebsite"], inplace=True)

    df = dedupe_dataframe(df, include_email=extract_emails)

    final_columns = ["Name", "Address", "Phone", "Website", "Email", "City", "Rating", "Reviews"]
    df = df[[col for col in final_columns if col in df.columns]]

    return df.reset_index(drop=True)
