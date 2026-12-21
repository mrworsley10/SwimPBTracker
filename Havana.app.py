import streamlit as st
import pandas as pd
import requests
from bs4 import BeautifulSoup
import re
import urllib3
import html
import json
from urllib.parse import urlencode, urljoin
import streamlit.components.v1 as components
from datetime import date

# --- PAGE SETUP ---
st.set_page_config(page_title="Warriors of Warrington PB Tracker", page_icon="🏊", layout="centered")

# --- CUSTOM CSS FOR A BEAUTIFUL MOBILE UI ---
st.markdown("""
<style>
    .stApp { background-color: #0f1115; color: #e8eaed; }
    .hdr { margin: 4px 0 18px; padding: 16px 16px 16px 18px; border: 1px solid #242833; border-left: 5px solid #F5C518; border-radius: 14px; background: linear-gradient(135deg, #1b1f28 0%, #121419 100%); }
    .hdr-kicker { font-size: 0.7rem; font-weight: 700; letter-spacing: 0.16em; text-transform: uppercase; color: #F5C518; margin-bottom: 4px; }
    .hdr-title { font-size: 2.5rem; font-weight: 800; color: #ffffff; line-height: 1.1; letter-spacing: -0.02em; }
    .hdr-sub { display: flex; flex-wrap: wrap; gap: 6px; margin-top: 10px; }
    .chip { font-size: 0.78rem; color: #c7ccd4; background: #0f1115; border: 1px solid #2a2f3a; border-radius: 999px; padding: 3px 10px; }
    .chip.hot { color: #0f1115; background: #F5C518; border-color: #F5C518; font-weight: 600; }
    .tiles { display: grid; grid-template-columns: 1fr 1fr; gap: 8px; margin-bottom: 16px; }
    .tile { background: #171a21; border: 1px solid #242833; border-radius: 10px; padding: 10px 12px; }
    .tile-label { font-size: 0.75rem; color: #8b93a1; }
    .tile-val { font-size: 1.5rem; font-weight: 600; color: #e8eaed; font-variant-numeric: tabular-nums; }
    .tile-val.good { color: #3ddc97; }
    .tile-val.near { color: #F5C518; }
    .sec-label { font-size: 0.78rem; color: #8b93a1; margin: 18px 0 8px; }
    .near-row { background: #171a21; border: 1px solid #242833; border-radius: 10px; padding: 10px 12px; margin-bottom: 6px; display: flex; justify-content: space-between; align-items: baseline; gap: 10px; }
    .near-evt { color: #e8eaed; font-size: 0.95rem; }
    .near-lvl { color: #8b93a1; font-size: 0.8rem; margin-left: 6px; }
    .gap { color: #F5C518; font-size: 0.85rem; font-variant-numeric: tabular-nums; white-space: nowrap; }
    .hit { color: #3ddc97; font-size: 0.85rem; white-space: nowrap; }
    .pb-card { background: #171a21; border: 1px solid #242833; border-radius: 10px; padding: 12px; margin-bottom: 8px; }
    .pb-card.qualified-county, .pb-card.qualified-regional { border-color: #1f5a43; }
    .pb-top { display: flex; justify-content: space-between; align-items: baseline; }
    .pb-evt { color: #c7ccd4; font-size: 0.95rem; }
    .pb-where { color: #94a3b8; font-size: 0.78rem; margin-top: 2px; }
    .pb-time { color: #e8eaed; font-size: 1.3rem; font-weight: 600; font-variant-numeric: tabular-nums; }
    .bar { height: 4px; background: #242833; border-radius: 2px; margin: 10px 0 8px; }
    .bar-fill { height: 4px; border-radius: 2px; background: #F5C518; }
    .bar-fill.done { background: #3ddc97; }
    .tgt { display: flex; justify-content: space-between; font-size: 0.8rem; color: #8b93a1; margin-top: 3px; }
    .tgt.note { font-style: normal; }
    /* Expander heading: dark bar with light text (was white-on-white) */
    [data-testid="stExpander"] details summary { background: #171a21 !important; color: #f8fafc !important; border-radius: 8px; }
    [data-testid="stExpander"] details summary p, [data-testid="stExpander"] details summary span { color: #f8fafc !important; }

    /* The page is always dark, whatever the phone's light/dark setting, so labels and
       small print must always be light (Streamlit's light theme makes them dark grey) */
    .stApp label, .stApp label p, [data-testid="stWidgetLabel"], [data-testid="stWidgetLabel"] p { color: #cbd5e1 !important; }
    [data-testid="stCaptionContainer"], [data-testid="stCaptionContainer"] p, .stCaption, .stCaption p { color: #94a3b8 !important; }
    .stApp input::placeholder { color: #64748b !important; opacity: 1; }
    /* Hide Streamlit's "Running..." indicator in the top corner */
    [data-testid="stStatusWidget"] { visibility: hidden; }
    [data-testid="stCaptionContainer"] *, .stCaption * { color: #94a3b8 !important; }

    /* Buttons (swimmer picker, Swim England link): always dark with light text.
       In light mode Streamlit makes them white, and the page's light text vanished on them. */
    .stButton > button, [data-testid^="stBaseButton"], .stLinkButton a, [data-testid="stLinkButton"] a {
        background-color: #171a21 !important; color: #f8fafc !important; border: 1px solid #2a2f3a !important; }
    .stButton > button *, [data-testid^="stBaseButton"] *, .stLinkButton a *, [data-testid="stLinkButton"] a * { color: #f8fafc !important; }
    .stButton > button:hover, [data-testid^="stBaseButton"]:hover, .stLinkButton a:hover, [data-testid="stLinkButton"] a:hover {
        background-color: #2a2f3a !important; border-color: #F5C518 !important; }
</style>
""", unsafe_allow_html=True)

# --- HELPER FUNCTIONS ---
def extract_standard_event(event_str):
    t = str(event_str).lower()
    t = t.replace('breaststroke', 'breast').replace('breaststrok', 'breast')
    t = t.replace('freestyle', 'free').replace('backstroke', 'back').replace('butterfly', 'fly')
    t = t.replace('individual medley', 'im').replace('ind medley', 'im').replace('ind. medley', 'im')
    t = t.replace('individual', 'im')
    
    m = re.search(r'(\d+)\s*m?\s*([a-z]+)', t)
    if m:
        dist = m.group(1)
        stroke = m.group(2).capitalize()
        if stroke.lower() == 'im': stroke = "IM"
        return f"{dist}m {stroke}"
    return str(event_str).title()

def time_to_seconds(t_str):
    if not t_str or pd.isna(t_str) or str(t_str).strip().upper() in ["N/A", "NT", ""]: return None
    t_str = re.sub(r'[^\d:\.]', '', str(t_str).strip())
    if not t_str: return None
    try:
        parts = re.split(r'[:\.]', t_str)
        if len(parts) == 3: return float(parts[0]) * 60 + float(parts[1]) + float(parts[2].ljust(2,'0')[:2]) / 100.0
        elif len(parts) == 2:
            ms_val = parts[1].ljust(2,'0')[:2]
            if ":" in t_str or len(parts[0]) < 3: return float(parts[0]) * 60 + float(parts[1]) if ":" in t_str else float(parts[0]) + float(ms_val) / 100.0
            else: return int(parts[0][:-2]) * 60 + int(parts[0][-2:]) + float(ms_val) / 100.0
        elif len(parts) == 1: return float(parts[0])
    except: return None
    return None

def seconds_to_time(sec):
    return "N/A" if sec is None or sec < 0 else (f"{int(sec // 60)}:{sec % 60:05.2f}" if sec >= 60 else f"{sec % 60:05.2f}")

# --- WEB SCRAPER ---
@st.cache_data(ttl=3600, show_spinner=False)
def scrape_swim_england_pbs(tiref):
    # Swim England biog page: personal details (name, year of birth, female/male, club)
    # and one table with "Short Course PB" / "Long Course PB" columns.
    # Network errors are raised (not cached) so the next load tries again.
    url = f"https://www.swimmingresults.org/biogs/biogs_details.php?tiref={tiref}"
    urllib3.disable_warnings(urllib3.exceptions.InsecureRequestWarning)
    headers = {'User-Agent': 'Mozilla/5.0', 'Accept': 'text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8'}
    resp = requests.get(url, headers=headers, verify=False, timeout=15)
    resp.raise_for_status()
    soup = BeautifulSoup(resp.text, 'html.parser')

    info = {}
    labels = {"name": "name", "known as": "known_as", "year of birth": "yob", "eligibility category": "category", "ranked club": "club"}
    for tr in soup.find_all('tr'):
        tds = tr.find_all(['td', 'th'])
        if len(tds) == 2:
            key = labels.get(tds[0].get_text(" ", strip=True).lower())
            if key and key not in info: info[key] = tds[1].get_text(" ", strip=True)
    for _a in soup.find_all('a', href=True):   # the biog page links each swimmer to their full personal-best list (with date, meet and venue)
        if "personal_best" in _a["href"]: info["pb_url"] = urljoin(url, _a["href"]); break
    if "not been released for viewing" in resp.text: info["private"] = True   # the swimmer has not made their biog public
    cat = info.get("category", "").lower()
    info["gender"] = "F" if "female" in cat else ("M" if "male" in cat else "")   # boys can show as "Open/Male", so look anywhere in the text ("female" first, as it contains "male")

    all_swims = []
    for table in soup.find_all('table'):
        sc_idx = lc_idx = -1
        for tr in table.find_all('tr'):
            cells = [td.get_text(strip=True) for td in tr.find_all(['td', 'th'])]
            if not cells: continue
            if sc_idx == -1:
                for i, c in enumerate(cells):
                    if "short course pb" in c.lower(): sc_idx = i
                    elif "long course pb" in c.lower(): lc_idx = i
                continue
            if sc_idx == -1 or lc_idx == -1: break

            event_name = cells[0]
            if not re.search(r'\d+m\s+[A-Za-z]+', event_name, re.IGNORECASE): continue
            clean_evt = extract_standard_event(event_name)
            if not clean_evt: continue

            if len(cells) > max(sc_idx, lc_idx):
                sc_time, lc_time = cells[sc_idx], cells[lc_idx]
                if sc_time and sc_time != '.': all_swims.append({"Event": clean_evt, "Course": "25m", "Time": sc_time})
                if lc_time and lc_time != '.': all_swims.append({"Event": clean_evt, "Course": "50m", "Time": lc_time})
        if sc_idx != -1: break
    return pd.DataFrame(all_swims), info

@st.cache_data(ttl=3600, show_spinner=False)
def scrape_pb_details(pb_url):
    """Date, meet and venue of each personal best, from the swimmer's personal-best list (the page the biog page links to).
    Returns ({(event, '25m'|'50m'): (time, date, meet, venue)}, problem). One ordinary request; if Swim England's site refuses it
    (it has a bot check on that section) nothing is worked around: the PBs just show without a date and venue."""
    if not pb_url: return {}, "no link"
    try:
        resp = requests.get(pb_url, headers={'User-Agent': 'Mozilla/5.0', 'Accept': 'text/html,application/xhtml+xml'}, verify=False, timeout=15)
    except Exception as e:
        return {}, type(e).__name__
    if resp.status_code != 200 or "Just a moment" in resp.text[:2000]: return {}, f"blocked ({resp.status_code})"
    soup, out = BeautifulSoup(resp.text, 'html.parser'), {}
    for table in soup.find_all('table'):
        rows = [[td.get_text(" ", strip=True) for td in tr.find_all(['td', 'th'])] for tr in table.find_all('tr')]
        rows = [r for r in rows if r]
        if not rows: continue
        head = [c.lower() for c in rows[0]]
        try: d_i, m_i, v_i = head.index("date"), head.index("meet"), head.index("venue")
        except ValueError: continue
        course = "50m" if any(c.startswith("lc time") for c in head) else "25m" if any(c.startswith("sc time") for c in head) else None
        if not course: continue
        for r in rows[1:]:
            if len(r) <= max(d_i, m_i, v_i): continue
            evt = extract_standard_event(re.sub(r'^(\d+)\s', r'\1m ', r[0]))
            if evt: out[(evt, course)] = (r[1], r[d_i], r[m_i], r[v_i])
    return out, ("" if out else "no table found")

# --- SWIMMER DIRECTORY (our own list in Supabase) ---
# Swim England's name search is behind Cloudflare bot protection, so the app can't use it.
# Instead, every swimmer opened by membership number is remembered here (name, known-as,
# club - all public on their Swim England biog), and "Search by name" searches this list.
# Table: swimmer_directory (membership_no PK, name, known_as, club, updated_at), RLS on.
# Needs SUPABASE_URL and SUPABASE_KEY (service_role) in Streamlit secrets; without them
# the app still works, just without name search.
@st.cache_resource(show_spinner=False)
def get_db():
    try:
        from supabase import create_client
        return create_client(st.secrets["SUPABASE_URL"], st.secrets["SUPABASE_KEY"])
    except Exception:
        return None

def remember_swimmer(tiref, info):
    db = get_db()
    if not db or not info.get("name"): return
    try:
        db.table("swimmer_directory").upsert({"membership_no": tiref, "name": info.get("name", ""),
            "known_as": info.get("known_as", ""), "club": info.get("club", ""),
            "updated_at": pd.Timestamp.now(tz="UTC").isoformat()}).execute()
    except Exception:
        pass  # never let the directory get in the way of showing PBs

@st.cache_data(ttl=300, show_spinner=False)
def list_swimmers():
    """Everyone in our own swimmer directory, A to Z (None if the directory isn't reachable)."""
    db = get_db()
    if not db: return None
    return db.table("swimmer_directory").select("membership_no,name,known_as,club").order("name").limit(2000).execute().data or []

# --- CLUB PBs PAGE (?view=club): every swimmer in the directory, one table ---
def _event_sort_key(evt):
    m = re.match(r"(\d+)m\s+(\w+)", evt)
    order = ["Free", "Back", "Breast", "Fly", "IM"]
    return (order.index(m.group(2)) if m and m.group(2) in order else 9, int(m.group(1)) if m else 0)

def fetch_club_pbs(people, progress):
    """Opens each swimmer's biog page one after another (half a second apart) and returns (rows, swimmers, problems)."""
    import time as _time
    rows, swimmers, problems = [], [], []
    for i, m in enumerate(people):
        no = m["membership_no"]
        progress.progress((i + 1) / len(people), text=f"{i + 1} of {len(people)}: {m.get('name') or no}")
        try:
            df, inf = scrape_swim_england_pbs(no)
        except Exception as e:
            problems.append((no, m.get("name", ""), f"could not load ({type(e).__name__})"))
            continue
        name = inf.get("name") or m.get("name", "") or no
        swimmers.append({"Membership no": no, "Name": name, "Gender": inf.get("gender", ""), "Year of birth": inf.get("yob", ""),
                         "Club": inf.get("club", "") or m.get("club", "")})
        if inf.get("private"): problems.append((no, name, "private - Swim England does not release their data"))
        elif df.empty: problems.append((no, name, "no PBs listed"))
        for _, r in df.iterrows():
            rows.append({"Membership no": no, "Name": name, "Gender": inf.get("gender", ""), "Year of birth": inf.get("yob", ""),
                         "Event": r["Event"], "Course": r["Course"], "Time": r["Time"], "Seconds": time_to_seconds(r["Time"])})
        _time.sleep(0.5)   # be gentle with Swim England's site
    return rows, swimmers, problems

if str(st.query_params.get("view", "")).lower() == "club":
    st.markdown("## Club PBs")
    st.caption("Every swimmer in the directory, with their personal bests read from their Swim England page. Swimmers who keep their data private are listed at the end.")
    try: _people = list_swimmers()
    except Exception: _people = None
    if not _people:
        st.info("The swimmer directory isn't reachable, so there is nobody to fetch.")
        st.stop()
    _club = st.text_input("Only this club (leave empty for everyone)", value="Warrington", key="club_filter").strip().lower()
    _people = [m for m in _people if not _club or _club in (m.get("club") or "").lower()]
    st.write(f"**{len(_people)} swimmers** in the directory.")
    if st.button(f"Fetch PBs for all {len(_people)} swimmers", key="fetch_club") and _people:
        _bar = st.progress(0.0, text="Starting...")
        st.session_state["club_pbs"] = fetch_club_pbs(_people, _bar)
        _bar.empty()
    _res = st.session_state.get("club_pbs")
    if _res:
        _rows, _sw, _prob = _res
        _all = pd.DataFrame(_rows)
        st.success(f"Read {len(_sw)} swimmers and {len(_all)} PBs.")
        if not _all.empty:
            _course = st.radio("Course", ["25m", "50m"], horizontal=True, key="club_course")
            _v = _all[(_all["Course"] == _course) & _all["Seconds"].notna()]
            _wide = _v.pivot_table(index=["Name", "Gender", "Year of birth"], columns="Event", values="Time", aggfunc="first")
            _wide = _wide[sorted(_wide.columns, key=_event_sort_key)].reset_index()
            st.dataframe(_wide, hide_index=True, use_container_width=True)
            st.download_button("Download every PB (CSV)", _all.to_csv(index=False).encode("utf-8"), file_name="warriors_pbs.csv", mime="text/csv")
        if _prob:
            with st.expander(f"{len(_prob)} swimmers with a problem"):
                for no, nm, why in _prob: st.write(f"{nm or no} ({no}): {why}")
    st.stop()

# --- APP UI & LOGIC ---

RESTORE_HTML = """<div id="r" style="font-family:sans-serif;"></div><script>
try {
  var v = JSON.parse(window.parent.localStorage.getItem('pb_last') || 'null');
  if (v && v.qs) {
    var u = window.parent.location.pathname + '?' + v.qs;
    var r = document.getElementById('r');
    r.innerHTML = '<a target="_top" href="' + u + '" style="display:block;background:#171a21;border:1px solid #2a2f3a;border-radius:10px;padding:12px 14px;color:#e8eaed;text-decoration:none;font-size:15px;">Continue as <b>' + String(v.name).replace(/[<>&]/g, '') + '</b> &rsaquo;</a>';
    try { window.parent.location.replace(u); } catch (e) {}
  }
} catch (e) {}
</script>"""

DEFAULT_ID = ""  # no ?id= in the link: ask for a membership number

# Personal link: ?id=<membership no>&g=F|M&age=<racing age>&t=none|cheshire&c=25m|50m
qp = st.query_params
try: start_age = int(qp.get("age", "11"))
except ValueError: start_age = 11
if not 9 <= start_age <= 18: start_age = 11
start_g = 1 if str(qp.get("g", "F")).upper() == "M" else 0

# County and Regional times use the age a swimmer will be on 31 December of the county season's year.
# Same rule as the Swim Gala Hub: September to December looks ahead to next year (so Nov 2026 -> 2027), January to August uses this year.
# To pin a different year, replace this line with e.g. AGE_YEAR = 2027.
AGE_YEAR = date.today().year + (1 if date.today().month >= 9 else 0)

header_slot = st.empty()  # filled in once the swimmer's name is known

TARGET_SETS = {"none": "PBs only", "cheshire": "County + Regionals"}
# County times: Cheshire uses target_times.csv; the others are in the county_times folder (Staffordshire has no regional times there).
COUNTIES = {"cheshire": ("Cheshire", "target_times.csv", "NW Regional"), "lancashire": ("Lancashire", "county_times/lancashire.csv", "NW Regional"),
            "cumbria": ("Cumbria", "county_times/cumbria.csv", "NW Regional"), "staffordshire": ("Staffordshire", "county_times/staffordshire.csv", "")}
qp_id = re.sub(r'\D', '', str(qp.get("id", DEFAULT_ID)))
swimmer_id = qp_id

def _pick_from_list(label_to_no):
    mno = label_to_no.get(st.session_state.get("swimmer_pick"))
    if mno:
        st.query_params["id"] = mno
        st.session_state["swimmer_pick"] = None
        st.session_state["find_number"] = ""

def _forget():
    st.query_params.clear()
    st.query_params["new"] = "1"   # tells the page not to jump back to the swimmer remembered on this phone
    st.session_state["swimmer_pick"] = None
    st.session_state["find_number"] = ""

# Pick a swimmer from a drop-down (tap and scroll, or type to narrow it down); a membership number works too
with st.expander("Change swimmer" if qp_id else "Find a swimmer", expanded=not qp_id):
    try:
        people = list_swimmers()
    except Exception as e:
        people = None
        st.caption(f"The swimmer list isn't working right now ({type(e).__name__}).")
    if people:
        multi_club = len({(m.get("club") or "") for m in people}) > 1
        label_to_no, seen = {}, {}
        for m in people:
            label = m.get("name", "") or m["membership_no"]
            if m.get("known_as") and m["known_as"].split()[0].lower() not in label.lower(): label += f" ({m['known_as']})"
            if multi_club and m.get("club"): label += f" - {m['club']}"
            if label in seen: label += f" #{m['membership_no']}"
            seen[label] = 1
            label_to_no[label] = m["membership_no"]
        st.selectbox("Swimmer", list(label_to_no), index=None, placeholder="Choose a swimmer", key="swimmer_pick",
                     on_change=_pick_from_list, args=(label_to_no,), label_visibility="collapsed")
    elif people is not None:
        st.info("No swimmers saved yet. Enter a membership number below and they will appear here next time.")
    q_num = st.text_input("Not in the list? Enter a membership number", value="", placeholder="e.g. 1790307", key="find_number").strip()
    if q_num and re.sub(r"\D", "", q_num): swimmer_id = re.sub(r"\D", "", q_num)
    st.link_button("Find a membership number on Swim England ↗", "https://www.swimmingresults.org/individualbest/")
    if qp_id:
        st.button("Forget this swimmer on this phone", key="forget_swimmer", on_click=_forget)

# Tapping the swimmer drop-down opens the list without the phone keyboard (the number box below is the typing option)
components.html("""<script>
(function () { try {
  var pdoc = window.parent.document;
  var tag = function () {
    pdoc.querySelectorAll('.st-key-swimmer_pick input, .st-key-gender_pick input').forEach(function (el) {
      if (el.getAttribute('inputmode') !== 'none') { el.setAttribute('inputmode', 'none'); el.setAttribute('readonly', 'readonly'); }
    });
  };
  tag();
  if (window.parent.__pbNoKb) { window.parent.__pbNoKb.disconnect(); }
  window.parent.__pbNoKb = new MutationObserver(tag);
  window.parent.__pbNoKb.observe(pdoc.body, { childList: true, subtree: true });
} catch (e) {} })();
</script>""", height=0)

pb_df, info, fetch_error = pd.DataFrame(), {}, None
if swimmer_id:
    try:
        with st.spinner("Fetching official times from Swim England..."):
            pb_df, info = scrape_swim_england_pbs(swimmer_id)
    except Exception as e:
        fetch_error = type(e).__name__
pb_where, pb_where_problem = {}, ""
if swimmer_id and not fetch_error and info.get("pb_url"):
    try: pb_where, pb_where_problem = scrape_pb_details(info["pb_url"])
    except Exception as e: pb_where_problem = type(e).__name__

# Girl/boy and age come from Swim England when the page shows them, otherwise from the link
if info.get("gender"): start_g = 1 if info["gender"] == "M" else 0
try: yob = int(info.get("yob", ""))
except ValueError: yob = None
if yob and 9 <= AGE_YEAR - yob <= 18: start_age = AGE_YEAR - yob  # age on 31 Dec of AGE_YEAR

def choice(label, options, current, key):
    """Two-way switch (a segmented control; a horizontal radio on older Streamlit)."""
    if hasattr(st, "segmented_control"):
        return st.segmented_control(label, options, default=current, key=key, label_visibility="collapsed") or current
    return st.radio(label, options, index=options.index(current), horizontal=True, key=key, label_visibility="collapsed")

course_filter = qp.get("c") if qp.get("c") in ("25m", "50m") else "25m"
target_key = qp.get("t") if qp.get("t") in TARGET_SETS else "cheshire"   # County + Regionals unless the link says otherwise
county_key = qp.get("k") if qp.get("k") in COUNTIES else "cheshire"
gender_code, current_age = ("M" if start_g == 1 else "F"), start_age
if swimmer_id and not fetch_error and not pb_df.empty:
    course_filter = choice("Pool size", ["25m", "50m"], course_filter, "pool_choice")
    _labels = {v: k for k, v in TARGET_SETS.items()}
    target_key = _labels[choice("Targets", list(TARGET_SETS.values()), TARGET_SETS[target_key], "target_choice")]
    _cnames = {v[0]: k for k, v in COUNTIES.items()}
    if target_key != "none":
        county_key = _cnames[st.selectbox("County", list(_cnames), index=list(COUNTIES).index(county_key), key="county_pick")]
    st.caption(f"Targets: {COUNTIES[county_key][0]} County" + (f" and {COUNTIES[county_key][2]} times." if COUNTIES[county_key][2] else " times only (no regional times loaded yet)."))
    # Girl/boy and age are filled in from Swim England, so they stay tucked away unless the page had no birth year
    with st.expander("Adjust girl/boy and racing age", expanded=not yob):
        gender_code = "M" if st.selectbox("Girl or boy (for targets)", ["Girl", "Boy"], index=start_g, key="gender_pick") == "Boy" else "F"
        current_age = st.number_input(f"Racing age (age on 31 Dec {AGE_YEAR})", min_value=9, max_value=18, value=start_age)

# Keep the address bar up to date so it can be bookmarked as this swimmer's link
st.query_params.update({"id": swimmer_id, "g": gender_code, "age": str(current_age), "t": target_key, "k": county_key, "c": course_filter})
if swimmer_id: st.query_params.pop("new", None)

def draw_header(name, club):
    if name:
        title = html.escape(name)
        chips = (f'<span class="chip">{html.escape(club)}</span>' if club else "") + f'<span class="chip hot">Racing age {current_age} in {AGE_YEAR}</span>'
        kicker = "Warriors of Warrington PB Tracker"
    else:
        title, chips, kicker = "PB Tracker", '<span class="chip">Swim England personal bests, with County and Regional targets</span>', "Warriors of Warrington"
    header_slot.markdown(f"""<div class="hdr"><div class="hdr-kicker">{kicker}</div><div class="hdr-title">{title}</div><div class="hdr-sub">{chips}</div></div>""", unsafe_allow_html=True)

draw_header("", "")

try:
    target_df = pd.read_csv(COUNTIES[county_key][1])
    cols = {str(c).strip().lower(): c for c in target_df.columns}
    rename_map = {}
    for c_lower, c_orig in cols.items():
        if 'county' in c_lower: rename_map[c_orig] = 'county_time'
        elif 'region' in c_lower: rename_map[c_orig] = 'regional_time'
        elif 'event' in c_lower: rename_map[c_orig] = 'event'
        elif 'age' in c_lower: rename_map[c_orig] = 'age'
        elif 'gender' in c_lower or 'sex' in c_lower: rename_map[c_orig] = 'gender'
    target_df.rename(columns=rename_map, inplace=True)
    if "event" in target_df.columns: target_df["event"] = target_df["event"].apply(extract_standard_event)
    has_targets = True
except:
    has_targets = False
    st.warning(f"⚠️ Could not load the {COUNTIES[county_key][0]} times file ({COUNTIES[county_key][1]}).")
if target_key == "none": has_targets = False  # PBs only

def privacy_note():
    st.caption("Privacy: this page shows only what is already public on Swim England's swimmer pages (name, club and times). Nothing else about a swimmer is kept, except a name and club in the club's search list.")

if not swimmer_id:
    if qp.get("new") == "1":
        components.html("<script>try{window.parent.localStorage.removeItem('pb_last');}catch(e){}</script>", height=0)
    else:
        components.html(RESTORE_HTML, height=56)
    st.info("Choose a swimmer above to see their times.")
    privacy_note()
    st.stop()

if fetch_error:
    st.error(f"Couldn't reach Swim England just now ({fetch_error}). Please try again in a minute.")
    st.stop()

swimmer_name, swimmer_club = info.get("known_as") or info.get("name", ""), info.get("club", "")

draw_header(swimmer_name, swimmer_club)

if swimmer_name:   # remember this swimmer in this phone's browser only, so the plain address can offer to reopen them
    _qs = urlencode({"id": swimmer_id, "g": gender_code, "age": current_age, "t": target_key, "k": county_key, "c": course_filter})
    components.html("<script>try{window.parent.localStorage.setItem('pb_last'," + json.dumps(json.dumps({"qs": _qs, "name": swimmer_name})) + ");}catch(e){}</script>", height=0)

if info.get("name") and st.session_state.get("remembered") != swimmer_id:
    remember_swimmer(swimmer_id, info)
    st.session_state["remembered"] = swimmer_id

if pb_df.empty:
    if info.get("private"):
        st.info("This swimmer has not made their Swim England details public, so their times can't be shown here. They can change this by logging in to their Swim England membership account.")
    elif not swimmer_name:
        st.info(f"No swimmer found with membership number {swimmer_id}. Please check the number.")
    else:
        st.info("No personal best times found for this swimmer yet.")
    st.stop()

st.caption("Tip: bookmark this page (or add it to your home screen) - the link remembers this swimmer.")

view_df = pb_df[pb_df["Course"] == course_filter].copy()

if view_df.empty:
    st.info(f"No PB times found for the {course_filter} pool.")
    st.stop()

# --- PRE-PROCESS DATA FOR SPOTLIGHT ---
close_targets = []
dashboard_cards = []
county_total = county_hit = 0
regional_total = regional_hit = 0

def fmt_gap(diff):
    return f"{diff:.2f}s" if diff < 60 else seconds_to_time(diff)

# Swim England / British Swimming "Equivalent Time Algorithm" (Graham Sykes), 25m -> 50m:
#   T50 = (T25 + sqrt(T25^2 + 4 * N * F)) / 2, N = 2 * (distance/100)^2, rounded to 0.1s.
# F is the turn factor for the event (published table). Used because Regionals accept 25m times converted to 50m.
TURN_FACTORS = {("free", 50): 42.245, ("free", 100): 42.245, ("free", 200): 43.786, ("free", 400): 44.233, ("free", 800): 45.525, ("free", 1500): 46.221,
                ("breast", 50): 63.616, ("breast", 100): 63.616, ("breast", 200): 66.598,
                ("fly", 50): 38.269, ("fly", 100): 38.269, ("fly", 200): 39.76,
                ("back", 50): 40.5, ("back", 100): 40.5, ("back", 200): 41.98,
                ("im", 200): 49.7, ("im", 400): 55.366}

def sc_to_lc(sec, evt):
    m = re.match(r"(\d+)m\s+([A-Za-z]+)", str(evt))
    f = TURN_FACTORS.get((m.group(2).lower(), int(m.group(1)))) if m else None
    if not sec or not f: return None
    n = 2 * (int(m.group(1)) / 100) ** 2
    return round((sec + (sec * sec + 4 * n * f) ** 0.5) / 2, 1)

def regional_pb(evt):
    """Best time for comparing with Regional (50m) times: the 50m PB, or the 25m PB converted to 50m, whichever is faster."""
    rows = pb_df[pb_df["Event"] == evt]
    lc = next((time_to_seconds(t) for t in rows[rows["Course"] == "50m"]["Time"]), None)
    sc = next((time_to_seconds(t) for t in rows[rows["Course"] == "25m"]["Time"]), None)
    conv = sc_to_lc(sc, evt)
    opts = [(v, n) for v, n in ((lc, "50m"), (conv, "25m converted")) if v]
    return min(opts) if opts else (None, "")

for _, row in view_df.iterrows():
    evt, pb_str = row["Event"], row["Time"]
    pb_sec = time_to_seconds(pb_str)
    
    c_str, r_str, c_sec, r_sec = "N/A", "N/A", None, None
    r_pb, r_src = None, ""
    status_class, status_badge = "", "Keep Pushing!"
    
    if has_targets and "gender" in target_df.columns and "age" in target_df.columns and "event" in target_df.columns:
        match = target_df[(target_df["gender"].str.upper() == gender_code) & (target_df["age"] == current_age) & (target_df["event"].str.lower() == evt.lower())]
        
        if not match.empty:
            c_val, r_val = match.iloc[0].get("county_time"), match.iloc[0].get("regional_time")
            c_str = str(c_val) if pd.notna(c_val) and str(c_val).lower() != "nan" else "N/A"
            r_str = str(r_val) if pd.notna(r_val) and str(r_val).lower() != "nan" else "N/A"
            c_sec, r_sec = time_to_seconds(c_str), time_to_seconds(r_str)
            if r_sec: r_pb, r_src = regional_pb(evt)   # Regionals: 50m PB or 25m PB converted to 50m
            
            # Check qualifications
            if r_sec and r_pb and r_pb <= r_sec: status_class, status_badge = "qualified-regional", "🏆 REGIONAL QUALIFIER"
            elif c_sec and pb_sec and pb_sec <= c_sec: status_class, status_badge = "qualified-county", "🌟 COUNTY QUALIFIER"
            
            # Track missed targets for Spotlight
            if c_sec and pb_sec > c_sec: 
                close_targets.append({"Event": evt, "Level": "County", "Gap": pb_sec - c_sec, "Target": c_str})
            if r_sec and r_pb and r_pb > r_sec: 
                close_targets.append({"Event": evt, "Level": "Regional", "Gap": r_pb - r_sec, "Target": r_str})

    def tgt_row(label, t_str, t_sec, mine=None):
        mine = pb_sec if mine is None else mine
        if t_sec is None: return ""
        if mine and mine <= t_sec: return f"<div class='tgt'><span>{label} {t_str}</span><span class='hit'>{label} time hit</span></div>"
        return f"<div class='tgt'><span>{label} {t_str}</span><span class='gap'>{fmt_gap(mine - t_sec) if mine else ''} to go</span></div>"

    extra = ""
    if has_targets and (c_sec or r_sec):
        if c_sec and pb_sec:
            county_total += 1
            if pb_sec <= c_sec: county_hit += 1
        if r_sec and r_pb:
            regional_total += 1
            if r_pb <= r_sec: regional_hit += 1
        unmet = [(t, p) for t, p in ((c_sec, pb_sec), (r_sec, r_pb)) if t and p and p > t]
        if unmet: bar = f"<div class='bar'><div class='bar-fill' style='width:{min(100, unmet[0][0] / unmet[0][1] * 100):.0f}%'></div></div>"
        else: bar = "<div class='bar'><div class='bar-fill done' style='width:100%'></div></div>"
        extra = bar + tgt_row("County", c_str, c_sec) + tgt_row("Regional", r_str, r_sec, r_pb)
        if r_sec and r_pb and r_src == "25m converted": extra += f"<div class='tgt note'><span>Regional uses your 25m time converted to 50m: {fmt_gap(r_pb) if r_pb < 60 else seconds_to_time(r_pb)}</span></div>"

    _w = pb_where.get((evt, row["Course"]))
    where_html = ""
    if _w and _w[0].strip() == str(pb_str).strip():   # only when the list shows the very same time as the PB
        _bits = [b for b in (_w[1], _w[2], _w[3]) if b]
        where_html = f"<div class='pb-where'>{html.escape(' · '.join(_bits))}</div>" if _bits else ""
    dashboard_cards.append(f"""<div class="pb-card {status_class}"><div class="pb-top"><span class="pb-evt">{evt}</span><span class="pb-time">{pb_str}</span></div>{where_html}{extra}</div>""")

# --- RENDER SUMMARY ---
if has_targets and county_total:
    close_targets.sort(key=lambda x: x["Gap"])
    def _closest(level):
        if level == "Regional" and not regional_total: return "<div class='tile-val'>n/a</div>"   # e.g. 25m view: Regionals aren't compared
        gaps = [t["Gap"] for t in close_targets if t["Level"] == level]
        return f"<div class='tile-val near'>{fmt_gap(min(gaps))}</div>" if gaps else "<div class='tile-val good'>None left</div>"
    reg_val = f"{regional_hit} of {regional_total}" if regional_total else "n/a"
    st.markdown(f"""<div class="tiles"><div class="tile"><div class="tile-label">County times hit</div><div class="tile-val{' good' if county_hit else ''}">{county_hit} of {county_total}</div></div><div class="tile"><div class="tile-label">Regional times hit</div><div class="tile-val{' good' if regional_hit else ''}">{reg_val}</div></div><div class="tile"><div class="tile-label">Closest county gap</div>{_closest("County")}</div><div class="tile"><div class="tile-label">Closest regional gap</div>{_closest("Regional")}</div></div>""", unsafe_allow_html=True)

if close_targets:
    near_html = "<div class='sec-label'>Closest targets</div>"
    for t in close_targets[:3]:
        near_html += f"""<div class="near-row"><span class="near-evt">{t['Event']}<span class="near-lvl">{t['Level']} {t['Target']}</span></span><span class="gap">{fmt_gap(t['Gap'])} to go</span></div>"""
    st.markdown(near_html, unsafe_allow_html=True)

# --- RENDER PERSONAL BESTS ---
st.markdown("<div class='sec-label'>Personal bests</div>", unsafe_allow_html=True)
for card in dashboard_cards:
    st.markdown(card, unsafe_allow_html=True)

privacy_note()
