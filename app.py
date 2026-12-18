import streamlit as st
import streamlit.components.v1 as components
import re
import json
import time
import datetime
import pandas as pd
import threading
from fpdf import FPDF
from google import genai
from supabase import create_client
from tavily import TavilyClient

# ============================================================
# 1. APP CONFIGURATION & SECURITY
# ============================================================

st.set_page_config(page_title="LALITA AI", page_icon="🧅", layout="wide")

def check_password():
    def password_entered():
        if st.session_state["password"] == st.secrets.get("APP_PASSWORD", "lalita123"):
            st.session_state["password_correct"] = True
            del st.session_state["password"]
        else:
            st.session_state["password_correct"] = False

    if "password_correct" not in st.session_state:
        st.title("🔒 LALITA AI - Restricted Access")
        st.text_input("Enter Owner Password", type="password", on_change=password_entered, key="password")
        return False
    elif not st.session_state["password_correct"]:
        st.title("🔒 LALITA AI - Restricted Access")
        st.text_input("Enter Owner Password", type="password", on_change=password_entered, key="password")
        st.error("😕 Wrong Password. Access Denied.")
        return False
    else:
        return True

if not check_password():
    st.stop()

st.title("SHREE LALITA AGRO EXPORT")
st.subheader("LALITA AI - Brahmgyaan Powerhouse 🚀")

COMPANY_NAME = "SHREE LALITA AGRO EXPORT"
GEMINI_MODEL = "gemini-3.5-flash-lite"

# ============================================================
# 2. API CONNECTIONS & KEY ROTATION
# ============================================================

@st.cache_resource
def get_gemini_client():
    key = st.secrets.get("GEMINI_API_KEY")
    return genai.Client(api_key=key, http_options={'api_version': 'v1beta'}) if key else None

@st.cache_resource
def get_tavily_keys():
    keys = []
    for i in range(1, 6):
        key = st.secrets.get(f"TAVILY_API_KEY_{i}")
        if key: keys.append(key)
    if not keys and st.secrets.get("TAVILY_API_KEY"):
        keys.append(st.secrets.get("TAVILY_API_KEY"))
    return keys

@st.cache_resource
def get_supabase_client():
    url = st.secrets.get("SUPABASE_URL")
    key = st.secrets.get("SUPABASE_KEY")
    return create_client(url, key) if url and key else None

try:
    client = get_gemini_client()
    tavily_keys = get_tavily_keys()
    supabase = get_supabase_client()
except Exception as e:
    st.error(f"Connection error: {e}")

def ask_ai(prompt):
    try:
        response = client.models.generate_content(
            model=GEMINI_MODEL,
            contents=prompt,
            config={"temperature": 0.0}
        )
        return response.text.strip() if response and response.text else ""
    except Exception:
        return ""

# ============================================================
# 3. BRAHMGYAAN EXTRACTION LOGIC
# ============================================================

def is_number_in_raw(num_str, raw_text):
    if not num_str or not raw_text:
        return False
    num_digits = re.sub(r'\D', '', str(num_str))
    raw_digits = re.sub(r'\D', '', str(raw_text))
    if len(num_digits) < 10:
        return False
    return num_digits[-10:] in raw_digits

def format_whatsapp(phone_str):
    if not phone_str or "http" in str(phone_str).lower() or "hidden" in str(phone_str).lower() or "unverified" in str(phone_str).lower():
        return phone_str
    digits = re.sub(r'\D', '', str(phone_str))
    if len(digits) > 10 and digits.startswith('91'): digits = digits[2:]
    elif len(digits) > 10 and digits.startswith('0'): digits = digits[1:]
    if len(digits) == 10:
        return f"https://wa.me/91{digits}"
    return phone_str

def is_valid_phone(phone_str):
    if not phone_str or "hidden" in str(phone_str).lower() or "unverified" in str(phone_str).lower():
        return False
    if "X" in str(phone_str).upper() or "*" in str(phone_str):
        return False
    if "wa.me/" in str(phone_str).lower():
        digits = re.sub(r'\D', '', str(phone_str).split("wa.me/")[-1])
        return len(digits) >= 10
    if "http" in str(phone_str).lower():
        return False
    digits = re.sub(r'\D', '', str(phone_str))
    return len(digits) >= 10

def search_web(query, max_results=3):
    for api_key in tavily_keys:
        try:
            t = TavilyClient(api_key=api_key)
            response = t.search(query=query, search_depth="advanced", max_results=max_results)
            return response.get("results", [])
        except Exception:
            continue
    return []

def prepare_source_context(results):
    return "\n\n".join([f"URL: {i.get('url', '')}\nDATA: {i.get('content', '')[:1500]}" for i in results])

def master_number_bypass(company, loc):
    q1 = f'"{company}" {loc} official website OR "contact us" phone OR email'
    q2 = f'"{company}" {loc} site:go4worldbusiness.com OR site:alibaba.com OR site:indiamart.com'
    q3 = f'"{company}" {loc} site:tofler.in OR site:zaubacorp.com director contact GSTIN'
    q4 = f'"{company}" {loc} site:panjiva.com OR site:importyeti.com'
    q5 = f'"{company}" {loc} "wa.me" OR "tel:" OR "+91" OR "+971"'

    all_res = search_web(q1, 2) + search_web(q2, 2) + search_web(q3, 2) + search_web(q4, 2) + search_web(q5, 2)
    context = prepare_source_context(all_res)
    raw_text = " ".join([res.get("content", "") for res in all_res])

    phones = re.findall(r'(?:\+91[\-\s]?)?[6789]\d{9}', raw_text)
    emails = re.findall(r'[\w\.-]+@[\w\.-]+\.\w+', raw_text)

    bad_emails = ['gov.in', 'helpline', 'support', 'example', 'nic.in']
    valid_emails = [e for e in emails if not any(bad in e.lower() for bad in bad_emails)]

    if phones:
        for p in phones:
            if is_number_in_raw(p, raw_text):
                return f"+91 {re.sub(r'\D', '', p)[-10:]}"
    if valid_emails:
        return valid_emails[0]

    prompt = f"""HIGH COMMAND GOD MODE EXTRACTION:
    Find the REAL phone number or email for '{company}' in '{loc}'.
    STRICT RULE:
    - Output ONLY a 10-digit phone number or valid corporate email that EXISTS EXACTLY in DATA below.
    - NEVER guess, invent, or generate any number.
    - If no number/email in DATA, output ONLY: NO_CONTACT
    - Outputting a URL, 'Hidden', 'Failed', or 'X' is STRICTLY FORBIDDEN.
    DATA: {context}"""

    result = ask_ai(prompt)

    if result and "NO_CONTACT" not in result:
        ai_phones = re.findall(r'(?:\+91[\-\s]?)?[6789]\d{9}', result)
        for p in ai_phones:
            if is_number_in_raw(p, raw_text):
                return f"+91 {re.sub(r'\D', '', p)[-10:]}"
        ai_emails = re.findall(r'[\w\.-]+@[\w\.-]+\.\w+', result)
        valid_ai_emails = [e for e in ai_emails if not any(bad in e.lower() for bad in bad_emails)]
        for e in valid_ai_emails:
            if e.lower() in raw_text.lower():
                return e

    return "Unverified — LALITA AI app se nikaalo"

def is_real_order_lead(buyer):
    if not isinstance(buyer, dict):
        return False
    if buyer.get("order_ready") is False or str(buyer.get("order_ready")).lower() == "false":
        return False
    req = str(buyer.get("requirement", "")).lower()
    ev = str(buyer.get("evidence_line", "")).lower()
    combined = req + " " + ev

    buyer_signals = [
        "buy requirement", "buy lead", "rfq", "purchase requirement",
        "wanted", "need", "require", "requirement", "import", "procurement",
        "buying", "order", "tender", "enquiry", "inquiry"
    ]
    seller_signals = [
        "we are supplier", "we are exporter", "manufacturer", "supplier of",
        "available for sale", "sale offer", "sell onion", "exporters of",
        "producer", "vendor", "wholesale supplier"
    ]
    has_buyer = any(sig in combined for sig in buyer_signals)
    has_seller = any(sig in combined for sig in seller_signals) and not any(
        s in combined for s in ["buy requirement", "buy lead", "rfq", "purchase requirement", "wanted", "need ", "require "]
    )
    return has_buyer and not has_seller

def extract_buyers_from_batch(results, target_location, category_name, min_size="55mm+"):
    if not results:
        return []
    source_context = prepare_source_context(results)
    raw_text = " ".join([res.get("content", "") for res in results])

    if "Spices" in category_name:
        category_rule = """
        CATEGORY LEVEL: SPICES BUYERS ONLY (Turmeric, Red Chilli, Coriander, Cumin, Black Pepper, Cardamom, Ginger, Garlic).
        STRICTLY REJECT Onion buyers, Banana buyers, retail masala packs, and 1-5 kg small buyers.
        Require bulk/export/wholesale spices BUY requirement (25+ Ton / container / bulk mandi lot).
        """
    else:
        category_rule = f"""
        CATEGORY LEVEL: ONION BUYERS ONLY (Red Onion / Nashik Onion).
        TARGET GRADE: {min_size} Onion requirement (must mention 55mm+ or 55 mm plus or equivalent large grade; if source says 45mm+/mixed, reject unless 55mm+ clearly stated).
        STRICTLY REJECT Spices buyers, Banana buyers, retail buyers, 1-10 ton buyers, and suppliers/exporters.
        Require bulk onion BUY requirement (25+ Tons / truckload / container bulk quantity).
        """

    prompt = f"""
    Extract STRICTLY REAL BULK BUY ORDER LEADS in {target_location} from this data.
    {category_rule}

    CRITICAL REAL-BUYER FILTER (IndiaMART / TradeIndia / B2B paid platforms):
    1. ONLY accept pages/posts that are BUY REQUIREMENTS, Buy Leads, RFQs, Purchase Requirements, Wanted, Need, Import Requirement, Tender/Enquiry.
    2. STRICTLY REJECT suppliers, exporters, manufacturers, sellers, "available for sale", "we supply", directory category pages, or company profile pages without a real buy post.
    3. Requirement must be ACTIVE / FRESH (Today, Yesterday, This Week). Reject old (> 1 month) or stale listings.
    4. Must have bulk order intent: 25+ Ton / truckload / container / 500+ bags / export order.
    5. evidence_line MUST be a short exact quote from DATA proving this is a BUYER requirement, not a seller listing.

    STRICT NUMBER RULE:
    - phone_email must be EXACTLY present in DATA below.
    - NEVER guess or generate phone numbers.
    - If no phone/email found, write "Hidden".

    Return ONLY a JSON array. Format:
    [{{"buyer_level": "{category_name}", "company_or_person": "Name", "location": "City", "phone_email": "Number or Hidden", "bulk_quantity": "25 Ton / 50 Ton / Container / Bulk", "requirement": "Exact Onion grade {min_size} + bulk qty", "date_posted": "Today/Yesterday/Recent/Old", "is_fresh": true/false, "order_ready": true/false, "evidence_line": "exact short quote from DATA showing buy requirement", "pitch": "2-line bulk pitch"}}]
    DATA: {source_context}
    """
    cleaned = ask_ai(prompt)
    if not cleaned:
        return []
    cleaned = re.sub(r"^```(?:json)?", "", cleaned, flags=re.IGNORECASE).replace("```", "").strip()
    start = cleaned.find("[")
    end = cleaned.rfind("]")
    if start < 0 or end < 0:
        return []
    try:
        buyers = json.loads(cleaned[start:end + 1])
        filtered = []
        for b in buyers:
            b["buyer_level"] = category_name
            pe = str(b.get("phone_email", ""))
            phones_in_pe = re.findall(r'(?:\+91[\-\s]?)?[6789]\d{9}', pe)
            if phones_in_pe:
                if not is_number_in_raw(phones_in_pe[0], raw_text):
                    b["phone_email"] = "Hidden"
            if is_real_order_lead(b):
                filtered.append(b)
        return filtered
    except Exception:
        return []

# ============================================================
# 4. AUTO-PILOT (DAEMON) LOGIC
# ============================================================

def auto_pilot_worker(locations, strategies, category_name, min_size):
    while True:
        for loc in locations:
            queries = []
            is_spices = "Spices" in category_name
            if is_spices:
                if any("1." in x for x in strategies):
                    queries.append(f'"buy requirement" OR "buy lead" bulk spices turmeric chilli coriander 25 ton {loc} mandi contact')
                if any("10." in x for x in strategies):
                    queries.append(f'"buy requirement" OR RFQ spices importer buyer {loc} 25 ton OR container site:go4worldbusiness.com OR site:alibaba.com OR site:indiamart.com')
            else:
                if any("1." in x for x in strategies):
                    queries.append(f'"buy requirement" OR "buy lead" onion {min_size} 25 ton truckload in {loc} mandi contact')
                if any("10." in x for x in strategies):
                    queries.append(f'"buy requirement" OR RFQ onion importer buyer {loc} {min_size} 25 ton OR container site:go4worldbusiness.com OR site:alibaba.com OR site:indiamart.com')

            all_results = []
            for q in queries:
                all_results.extend(search_web(q, 2))
                time.sleep(2)

            if all_results:
                buyers = extract_buyers_from_batch(all_results, loc, category_name, min_size)[:3]
                for b in buyers:
                    company = b.get("company_or_person", "")
                    current_num = b.get("phone_email", "")
                    if not is_valid_phone(current_num) and company:
                        current_num = master_number_bypass(company, loc)

                    final_num = format_whatsapp(current_num)

                    try:
                        supabase.table("memory").insert({
                            "name": f"[AUTO-REAL-{category_name}] {company}",
                            "details": f"Level: {category_name}, Grade: {min_size}, Loc: {b.get('location', '')}, Bulk: {b.get('bulk_quantity', '')}, Contact: {final_num}, Req: {b.get('requirement', '')}, Proof: {b.get('evidence_line', '')}, Fresh: {b.get('is_fresh', '')}"
                        }).execute()
                    except Exception:
                        pass
            time.sleep(3600)

# ============================================================
# 5. MAIN UI
# ============================================================

tab1, tab2, tab3, tab4, tab5, tab6 = st.tabs([
    "Buyer Hunter 🕵️",
    "Quotation 📝",
    "Marketing 📢",
    "Rate Poster 📊",
    "Memory 🧠",
    "Invoice 🧾"
])

with tab1:
    st.header("👹 Brahmgyaan Master Hunter (Real Buy Leads Only — 55mm+ / Bulk 25+ Ton)")

    col0, col1, col2 = st.columns([1.2, 1.5, 1])
    with col0:
        category_choice = st.selectbox(
            "Select Buyer Level / Category",
            ["Onion Bulk (25+ Ton)", "Spices Bulk (25+ Ton)"],
            key="cat_choice"
        )
        min_size = st.selectbox("Onion Target Grade", ["55mm+", "45mm+", "35mm+"], index=0, key="min_size")
    with col1:
        target_loc = st.text_input("Target Location (Mandi / City / Country)", key="hunt_loc")
    with col2:
        st.write("")
        st.write("")
        if st.button("🚀 START AUTO-PILOT (24x7)"):
            if not st.session_state.get("auto_pilot_running"):
                st.session_state["auto_pilot_running"] = True
                daemon = threading.Thread(
                    target=auto_pilot_worker,
                    args=(["Delhi", "Mumbai", "Dubai"], ["1. Mandi", "10. B2B"], category_choice, min_size),
                    daemon=True
                )
                daemon.start()
                st.success(f"Auto-Pilot ON for REAL {category_choice} ({min_size})!")
            else:
                st.info("Auto-Pilot already running.")

    only_fresh = st.checkbox("🔥 Sirf Fresh Leads (Aaj/Kal/This Week ke real orders)", value=True)
    real_only = st.checkbox("🛡️ Sirf Real Buy Leads (Supplier/Exporter/Profile page reject)", value=True)

    st.warning("⚠️ Datta, API limit ka dhyan rakh! Ek baar mein strictly 2-3 strategies hi select kar.")

    strategies = st.multiselect(
        "Select Attack Strategies",
        ["1. Domestic Mandi", "2. Supermarkets", "3. Food Factories", "4. PDF Dorking", "5. Competitor Jasoosi", "6. Job Portals", "7. Gmail/WA Dork", "8. Customs Data", "9. Tofler/GST", "10. Global B2B"],
        default=["1. Domestic Mandi", "10. Global B2B"],
        key="hunt_strat"
    )

    max_records = st.selectbox("Max Buyers", [3, 5, 10], index=1, key="max_rec")

    if st.button("🌍 Start Real Buyer Hunt", type="primary"):
        if target_loc and strategies:
            queries = []
            is_spices = "Spices" in category_choice
            p_word = "spices turmeric chilli coriander cumin" if is_spices else f"onion {min_size}"
            size_term = "25 ton" if is_spices else f'"{min_size}" 25 ton OR truckload'

            for s in strategies:
                if "1." in s: queries.append(f'"buy requirement" OR "buy lead" {p_word} wholesaler OR arhtiya OR trader {size_term} in {target_loc} mandi contact')
                if "2." in s: queries.append(f'"buy requirement" supermarket bulk {p_word} procurement manager {size_term} {target_loc} contact')
                if "3." in s: queries.append(f'"purchase requirement" food processing factory bulk {p_word} buyer {size_term} {target_loc} contact')
                if "4." in s: queries.append(f'"buy requirement" {p_word} bulk importer {target_loc} {size_term} filetype:pdf contact')
                if "5." in s: queries.append(f'"buy lead" top {p_word} exporters {target_loc} buyer list {size_term} contact')
                if "6." in s: queries.append(f'"requirement" {p_word} procurement manager hiring {target_loc} linkedin')
                if "7." in s: queries.append(f'"buy requirement" OR "wanted" {p_word} buyer {target_loc} {size_term} "@gmail.com" OR "wa.me/"')
                if "8." in s: queries.append(f'"import requirement" {p_word} {target_loc} container "bill of lading" OR site:panjiva.com')
                if "9." in s: queries.append(f'"buy requirement" OR "buy lead" {p_word} {target_loc} {size_term} site:indiamart.com OR site:tradeindia.com OR site:exportersindia.com')
                if "10." in s: queries.append(f'"buy requirement" OR RFQ {p_word} importer OR buyer {target_loc} {size_term} OR container site:go4worldbusiness.com OR site:alibaba.com OR site:indiamart.com')

            with st.spinner(f"Scanning Real Buy Leads for {category_choice} ({min_size})..."):
                all_results = []
                for q in queries:
                    all_results.extend(search_web(q, 3))
                    time.sleep(1)

            if all_results:
                with st.spinner("AI filtering real buyers vs sellers..."):
                    buyers = extract_buyers_from_batch(all_results, target_loc, category_choice, min_size)

                    if only_fresh:
                        buyers = [b for b in buyers if b.get("is_fresh") is True or str(b.get("is_fresh")).lower() == "true"]

                    if real_only:
                        buyers = [b for b in buyers if is_real_order_lead(b)]

                    buyers = buyers[:max_records]

                if buyers:
                    st.divider()
                    st.subheader(f"🎯 Extracting Exact Numbers ({category_choice} — {min_size})...")
                    progress = st.progress(0)

                    for idx, b in enumerate(buyers):
                        progress.progress((idx + 1) / len(buyers))
                        company = b.get("company_or_person", "")
                        current_num = b.get("phone_email", "")

                        if not is_valid_phone(current_num) and company:
                            st.write(f"Bypassing God Mode for: **{company}**...")
                            exact_num = master_number_bypass(company, target_loc)
                            b["phone_email"] = format_whatsapp(exact_num)
                        else:
                            b["phone_email"] = format_whatsapp(current_num)

                    st.session_state['hunted_buyers'] = buyers
                    st.success("Real Buyer Hunt Complete!")
                else:
                    st.error("Koi fresh REAL buy lead nahi mila. Filters hata ke ya location badal ke try karo.")
            else:
                st.error("No data found from search.")

    if "hunted_buyers" in st.session_state and st.session_state.hunted_buyers:
        st.divider()
        st.subheader("🎯 Extracted Real Buy Leads (Verified Intent)")
        df = pd.DataFrame(st.session_state.hunted_buyers)
        if not df.empty:
            st.dataframe(df, use_container_width=True)
            if st.button("💾 Save All to Database"):
                for b in st.session_state.hunted_buyers:
                    try:
                        supabase.table("memory").insert({
                            "name": b.get("company_or_person", "Unknown"),
                            "details": f"Level: {b.get('buyer_level', category_choice)}, Grade: {min_size}, Loc: {b.get('location', '')}, Bulk: {b.get('bulk_quantity', '')}, Contact: {b.get('phone_email', '')}, Req: {b.get('requirement', '')}, Proof: {b.get('evidence_line', '')}, Date: {b.get('date_posted', '')}"
                        }).execute()
                    except Exception:
                        pass
                st.success("Saved to Supabase!")

with tab2:
    st.header("Quotation Generator 📝")
    quote_buyer = st.text_input("Buyer Name", key="q_buyer")
    quote_product = st.selectbox("Product", ["Onion", "Banana", "Spices"], key="q_prod")
    if quote_product == "Onion":
        quote_size = st.selectbox("Size", ["25mm", "35mm", "45mm", "55mm+"], index=3, key="q_size")
    elif quote_product == "Banana":
        quote_size = st.selectbox("Size", ["Super Quality", "Super Medium", "Medium"], key="q_size_banana")
    else:
        quote_size = st.selectbox("Spices Type", ["Turmeric", "Red Chilli", "Coriander", "Cumin", "Black Pepper"], key="q_size_spices")
    quote_currency = st.selectbox("Type", ["INR", "USD"], key="q_curr")
    quote_rate = st.text_input("Rate", key="q_rate")
    if st.button("Generate Quotation", key="btn_quote"):
        if quote_buyer and quote_rate:
            res = ask_ai(f"Quote {quote_buyer} for {quote_product} ({quote_size}), {quote_rate}/{quote_currency}. Payment: 30% Advance + 70% against LR. Exporter: {COMPANY_NAME}")
            if res: st.markdown(res)

with tab3:
    st.header("Marketing Manager 📢")
    marketing_topic = st.text_input("Topic", key="m_topic")
    if st.button("Generate Posts", key="btn_market"):
        if marketing_topic:
            res = ask_ai(f"Write Insta/FB posts for {COMPANY_NAME}. Topic: {marketing_topic}.")
            if res: st.markdown(res)

with tab4:
    st.header("Daily Rate Poster 📊 (Exact Blue Poster)")
    st.caption("Sab rates daily editable hain — Saudi/Bahrain aur Loading bhi — Save dabao toh Supabase mein save ho jayega.")

    rate_date = st.date_input("Rate Date", value=datetime.date.today(), key="rp_date")

    colA, colB = st.columns(2)
    with colA:
        st.subheader("Export Rates (Daily)")
        v_vi = st.text_input("Vietnam Rate", value="20", key="rp_vi")
        v_my = st.text_input("Malaysia Rate", value="23", key="rp_my")
        v_sl = st.text_input("Sri Lanka Rate", value="24", key="rp_sl")
        v_g1 = st.text_input("UAE/Qatar/Kuwait/Oman", value="25", key="rp_g1")
        v_g2 = st.text_input("Saudi Arabia/Bahrain", value="25", key="rp_g2")
    with colB:
        st.subheader("Domestic Rates (Daily)")
        v_35 = st.text_input("35 MM+", value="14", key="rp_35")
        v_40 = st.text_input("40 MM+", value="19", key="rp_40")
        v_45 = st.text_input("45 MM+", value="20", key="rp_45")
        v_50 = st.text_input("50 MM+", value="22", key="rp_50")
        v_55 = st.text_input("55 MM+", value="23", key="rp_55")
        v_60 = st.text_input("60 MM+", value="26", key="rp_60")

    v_load = st.text_input("Farm Fresh & Loading", value="23.00", key="rp_load")
    v_phone = st.text_input("Contact Phone", value="+91 9270049791", key="rp_phone")
    v_email = st.text_input("Contact Email", value="shreelalitaagrotradingcompanyt@gmail.com", key="rp_email")

    col_s1, col_s2 = st.columns(2)
    with col_s1:
        if st.button("💾 Save Today's Rates"):
            try:
                rate_payload = {
                    "date": str(rate_date),
                    "vietnam": v_vi,
                    "malaysia": v_my,
                    "srilanka": v_sl,
                    "gulf1": v_g1,
                    "saudi_bahrain": v_g2,
                    "mm35": v_35,
                    "mm40": v_40,
                    "mm45": v_45,
                    "mm50": v_50,
                    "mm55": v_55,
                    "mm60": v_60,
                    "loading": v_load,
                    "phone": v_phone,
                    "email": v_email
                }
                supabase.table("memory").insert({
                    "name": f"[RATE-CARD] {rate_date}",
                    "details": json.dumps(rate_payload)
                }).execute()
                st.success("Rates saved!")
            except Exception as e:
                st.error(f"Save failed: {e}")
    with col_s2:
        if st.button("📥 Load Saved Rate"):
            try:
                res = supabase.table("memory").select("*").eq("name", f"[RATE-CARD] {rate_date}").execute()
                if res.data:
                    d = json.loads(res.data[-1]["details"])
                    st.session_state["rp_vi"] = d.get("vietnam", v_vi)
                    st.session_state["rp_my"] = d.get("malaysia", v_my)
                    st.session_state["rp_sl"] = d.get("srilanka", v_sl)
                    st.session_state["rp_g1"] = d.get("gulf1", v_g1)
                    st.session_state["rp_g2"] = d.get("saudi_bahrain", v_g2)
                    st.session_state["rp_35"] = d.get("mm35", v_35)
                    st.session_state["rp_40"] = d.get("mm40", v_40)
                    st.session_state["rp_45"] = d.get("mm45", v_45)
                    st.session_state["rp_50"] = d.get("mm50", v_50)
                    st.session_state["rp_55"] = d.get("mm55", v_55)
                    st.session_state["rp_60"] = d.get("mm60", v_60)
                    st.session_state["rp_load"] = d.get("loading", v_load)
                    st.rerun()
                else:
                    st.info("Is date ka saved rate nahi mila.")
            except Exception as e:
                st.error(f"Load failed: {e}")

    poster_html = f"""<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="UTF-8">
<meta name="viewport" content="width=device-width, initial-scale=1.0">
<title>Shree Lalita Agro Export - Rate Card</title>
<style>
  * {{ box-sizing: border-box; margin: 0; padding: 0; font-family: 'Georgia', serif; }}
  body {{ background: #e8ecf4; display: flex; justify-content: center; padding: 12px; }}
  .frame {{
    width: 100%; max-width: 520px; background: #ffffff;
    border: 4px solid #0b2578; padding: 6px;
    box-shadow: 0 8px 25px rgba(0,0,0,0.25);
  }}
  .card {{
    border: 1.5px solid #0b2578; padding: 16px 14px;
    color: #0b2578; background: #fff;
  }}
  .top-row {{
    display: flex; justify-content: space-between; align-items: flex-start;
  }}
  .title-area {{ width: 65%; }}
  .brand {{ font-size: 34px; font-weight: 900; line-height: 1.02; letter-spacing: 0.5px; }}
  .brand-sub {{ font-size: 29px; font-weight: 900; line-height: 1.05; margin-top: 2px; }}
  .onion-svg {{ width: 145px; height: auto; margin-top: -6px; }}
  .tagline {{
    text-align: center; font-size: 13px; font-weight: bold;
    margin: 8px 0 10px; letter-spacing: 0.8px;
  }}
  .banner {{
    border: 2.5px solid #0b2578; border-radius: 25px;
    padding: 7px 10px; font-size: 23px; font-weight: bold; font-style: italic;
    margin: 6px 0; background: #ffffff; text-align: center;
  }}
  .subtitle {{ text-align: center; font-size: 18px; font-style: italic; font-weight: bold; margin: 10px 0 6px; }}
  .loc {{ text-align: center; font-size: 15px; font-weight: bold; font-style: italic; margin-bottom: 10px; }}
  table {{ width: 100%; border-collapse: collapse; margin-bottom: 12px; }}
  th, td {{ border: 1.5px solid #0b2578; padding: 5px 4px; text-align: center; font-weight: bold; }}
  th {{ font-size: 15px; font-style: italic; background: #fff; color: #0b2578; }}
  .export-tbl td {{ font-size: 13px; }}
  .dom-title {{
    text-align: center; border: 2px solid #0b2578; border-radius: 20px;
    padding: 4px 8px; font-size: 17px; font-weight: bold; font-style: italic;
    margin: 10px auto; width: 85%;
  }}
  .dom-tbl td {{ font-size: 15px; padding: 4px 8px; }}
  .dom-tbl td:first-child {{ text-align: left; font-style: italic; }}
  .dom-tbl td:last-child {{ width: 22%; text-align: center; }}
  .loading-section {{
    display: flex; align-items: center; justify-content: center;
    gap: 12px; margin: 10px 0 8px; text-align: center;
  }}
  .loading-line {{ flex: 1; height: 1.5px; background: #0b2578; }}
  .loading-center {{ padding: 0 6px; }}
  .loading-label {{ font-size: 14px; font-weight: bold; font-style: italic; margin-bottom: 2px; }}
  .loading-price {{ font-size: 32px; font-weight: 900; }}
  .features {{
    display: flex; justify-content: space-between; font-size: 13px;
    font-weight: bold; font-style: italic; margin: 10px 2px; gap: 6px;
  }}
  .features span {{ display: flex; align-items: center; gap: 4px; }}
  .check-circle {{
    display: inline-flex; align-items: center; justify-content: center;
    width: 18px; height: 18px; border: 1.5px solid #0b2578; border-radius: 50%;
    font-size: 11px; font-style: normal; flex-shrink: 0;
  }}
  .welcome {{
    display: flex; align-items: center; gap: 8px;
    font-size: 16px; font-weight: bold; font-style: italic; margin: 8px 0;
  }}
  .welcome-line {{ flex: 1; height: 1.5px; background: #0b2578; }}
  .contact-row {{
    display: flex; border: 2px solid #0b2578; border-radius: 10px;
    padding: 7px 6px; align-items: center; justify-content: space-between;
    margin-top: 6px; background: #fff;
  }}
  .contact-item {{
    display: flex; align-items: center; gap: 8px;
    font-size: 15px; font-weight: 900; flex: 1;
  }}
  .contact-phone {{ font-size: 18px; }}
  .contact-email {{ font-size: 13px; line-height: 1.15; word-break: break-word; }}
  .contact-divider {{ width: 2px; background: #0b2578; align-self: stretch; margin: 0 8px; }}
  .footer-loc {{
    display: flex; align-items: center; gap: 8px;
    font-size: 14px; font-weight: bold; font-style: italic; margin-top: 10px;
  }}
</style>
</head>
<body>
<div class="frame">
  <div class="card">
    <div class="top-row">
      <div class="title-area">
        <div class="brand">Shree Lalita</div>
        <div class="brand-sub">Agro Export</div>
      </div>
      <svg class="onion-svg" viewBox="0 0 180 130" xmlns="http://www.w3.org/2000/svg">
        <defs>
          <radialGradient id="onionGrad" cx="40%" cy="35%" r="65%">
            <stop offset="0%" stop-color="#ffffff"/>
            <stop offset="45%" stop-color="#b8c4e8"/>
            <stop offset="80%" stop-color="#3a57b0"/>
            <stop offset="100%" stop-color="#0b2578"/>
          </radialGradient>
        </defs>
        <path d="M105,48 C112,15 130,8 148,18 C135,22 125,32 120,48 Z" fill="#163a9c"/>
        <path d="M115,46 C125,20 142,16 158,28 C142,28 132,36 126,50 Z" fill="#0b2578"/>
        <path d="M95,48 C98,18 114,12 126,20 C114,28 108,38 106,50 Z" fill="#274bb5"/>
        <ellipse cx="65" cy="65" rx="46" ry="44" fill="url(#onionGrad)" stroke="#0b2578" stroke-width="2.5"/>
        <path d="M58,23 C55,12 60,6 64,4 C65,12 67,16 67,23" fill="none" stroke="#0b2578" stroke-width="3" stroke-linecap="round"/>
        <path d="M32,54 C45,34 85,34 98,54" fill="none" stroke="#0b2578" stroke-width="1.8" opacity="0.7"/>
        <path d="M26,68 C42,44 88,44 104,68" fill="none" stroke="#0b2578" stroke-width="1.8" opacity="0.7"/>
        <path d="M30,82 C48,100 82,100 100,82" fill="none" stroke="#0b2578" stroke-width="1.8" opacity="0.7"/>
        <ellipse cx="136" cy="80" rx="34" ry="32" fill="url(#onionGrad)" stroke="#0b2578" stroke-width="2.5"/>
        <path d="M131,49 C130,41 134,36 137,34 C138,40 139,43 139,49" fill="none" stroke="#0b2578" stroke-width="2.5" stroke-linecap="round"/>
        <circle cx="98" cy="95" r="27" fill="#ffffff" stroke="#0b2578" stroke-width="2.5"/>
        <circle cx="98" cy="95" r="21" fill="none" stroke="#3a57b0" stroke-width="1.5"/>
        <circle cx="98" cy="95" r="15" fill="none" stroke="#3a57b0" stroke-width="1.5"/>
        <circle cx="98" cy="95" r="9" fill="none" stroke="#3a57b0" stroke-width="1.5"/>
        <circle cx="98" cy="95" r="3.5" fill="#0b2578"/>
      </svg>
    </div>

    <div class="tagline">— Quality • Trust • Global Reach —</div>
    <div class="banner">Premium Indian Red Onions</div>
    <div class="subtitle">— Export & Domestic Supply —</div>
    <div class="loc">📍 Lasalgaon Vinchur, Nashik, Maharashtra, India</div>

    <table class="export-tbl">
      <tr>
        <th>Market</th>
        <th>Size</th>
        <th>Packing</th>
        <th>Rate</th>
      </tr>
      <tr><td>VIETNAM</td><td>25/35/40 MM+</td><td>8/9/10 KG MESH</td><td>₹{v_vi}</td></tr>
      <tr><td>MALAYSIA</td><td>45 MM+</td><td>9/10 KG MESH</td><td>₹{v_my}</td></tr>
      <tr><td>SRI LANKA</td><td>45 MM+</td><td>25/26 KG JUTE</td><td>₹{v_sl}</td></tr>
      <tr><td>UAE/QATAR/KUWAIT/OMAN</td><td>50/52 MM+</td><td>18/20 KG</td><td>₹{v_g1}</td></tr>
      <tr><td>SAUDI ARABIA/BAHRAIN</td><td>50/52 MM+</td><td>18/20 KG</td><td>₹{v_g2}</td></tr>
    </table>

    <div class="dom-title">Domestic Rates &nbsp;|&nbsp; 50 KG Mesh Bag</div>

    <table class="dom-tbl">
      <tr><td>35 MM+ &nbsp;+ &nbsp;New Red Crop</td><td>₹{v_35}</td></tr>
      <tr><td>40 MM+ &nbsp;+ &nbsp;New Red Crop</td><td>₹{v_40}</td></tr>
      <tr><td>45 MM+ &nbsp;+ &nbsp;New Red Crop</td><td>₹{v_45}</td></tr>
      <tr><td>50 MM+ &nbsp;+ &nbsp;New Red Crop</td><td>₹{v_50}</td></tr>
      <tr><td>55 MM+ &nbsp;+ &nbsp;New Red Crop</td><td>₹{v_55}</td></tr>
      <tr><td>60 MM+ &nbsp;+ &nbsp;New Red Crop</td><td>₹{v_60}</td></tr>
    </table>

    <div class="loading-section">
      <div class="loading-line"></div>
      <div class="loading-center">
        <div class="loading-label">Farm Fresh &amp; Loading &nbsp;•&nbsp; 50 KG Mesh Bag</div>
        <div class="loading-price">₹{v_load}</div>
      </div>
      <div class="loading-line"></div>
    </div>

    <div class="features">
      <span><span class="check-circle">✓</span> Farm Fresh</span>
      <span><span class="check-circle">✓</span> Reliable Supply</span>
      <span><span class="check-circle">✓</span> On-Time Dispatch</span>
    </div>

    <div class="welcome">
      <div class="welcome-line"></div>
      <div>Export &amp; Domestic Orders Welcome</div>
      <div class="welcome-line"></div>
    </div>

    <div class="contact-row">
      <div class="contact-item">
        <span style="font-size:20px;">📞</span>
        <span class="contact-phone">{v_phone}</span>
      </div>
      <div class="contact-divider"></div>
      <div class="contact-item">
        <span style="font-size:18px;">✉️</span>
        <span class="contact-email">{v_email}</span>
      </div>
    </div>

    <div class="footer-loc">
      <div class="welcome-line"></div>
      <span>📍 Lasalgaon Vinchur, Nashik, Maharashtra, India</span>
      <div class="welcome-line"></div>
    </div>

  </div>
</div>
</body>
</html>"""

    components.html(poster_html, height=960, scrolling=True)
    st.download_button(
        "📥 Download Exact Poster HTML",
        data=poster_html.encode("utf-8"),
        file_name=f"Shree_Lalita_Rate_{rate_date}.html",
        mime="text/html"
    )

with tab5:
    st.header("Business Memory 🧠")
    memory_action = st.radio("Action", ["Save", "Ask"], key="mem_act")
    memory_name = st.text_input("Name/Query", key="mem_name")
    memory_details = st.text_area("Details (Save only)", key="mem_det")

    if st.button("Submit", key="btn_mem"):
        if memory_action == "Save":
            supabase.table("memory").insert({"name": memory_name, "details": memory_details}).execute()
            st.success("Saved!")
        else:
            res = supabase.table("memory").select("*").limit(200).execute()
            all_data = "\n".join([f"{r.get('name')}: {r.get('details')}" for r in res.data])
            ans = ask_ai(f"Data: {all_data}. Query: {memory_name}")
            if ans: st.markdown(ans)

with tab6:
    st.header("Invoice Generator 🧾")
    inv_buyer = st.text_input("Buyer Name", key="i_buyer")
    inv_prod = st.selectbox("Product", ["Onion", "Banana", "Spices"], key="i_prod")
    inv_size = st.text_input("Size/Quality", key="i_size", value="55mm+")
    inv_qty = st.text_input("Quantity (Tons)", key="i_qty")
    inv_curr = st.selectbox("Type", ["INR", "USD"], key="i_curr")
    inv_rate = st.text_input("Rate", key="i_rate")

    if st.button("Generate PDF", key="btn_pdf"):
        try:
            qty = float(inv_qty)
            rate = float(inv_rate)
            total = qty * 1000 * rate if inv_curr == "INR" else qty * rate

            pdf = FPDF()
            pdf.add_page()
            pdf.set_font("Arial", "B", 16)
            pdf.cell(0, 12, txt=COMPANY_NAME, ln=1, align="C")
            pdf.set_font("Arial", size=11)
            pdf.cell(0, 9, txt=f"Buyer: {inv_buyer}", ln=1)
            pdf.cell(0, 9, txt=f"Product: {inv_prod}", ln=1)
            pdf.cell(0, 9, txt=f"Size: {inv_size}", ln=1)
            pdf.cell(0, 9, txt=f"Qty: {qty} MT", ln=1)
            pdf.cell(0, 9, txt=f"Rate: {rate} {inv_curr}", ln=1)
            pdf.cell(0, 9, txt=f"Total: {total:,.2f}", ln=1)
            pdf.cell(0, 9, txt="Payment: 30% Advance + 70% against LR", ln=1)

            pdf_bytes = bytes(pdf.output(dest="S"))
            st.success("Invoice Generated!")
            st.download_button("Download PDF", data=pdf_bytes, file_name=f"Invoice_{inv_buyer}_{inv_prod}.pdf")
        except Exception as e:
            st.error(f"Error: {e}")
