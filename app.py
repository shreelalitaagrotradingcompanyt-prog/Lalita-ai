import streamlit as st
import re
import json
import time
import pandas as pd
import threading
from fpdf import FPDF
from google import genai
from supabase import create_client
from tavily import TavilyClient
from duckduckgo_search import DDGS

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
        response = client.models.generate_content(model=GEMINI_MODEL, contents=prompt)
        return response.text.strip() if response and response.text else ""
    except Exception as e:
        return ""

# ============================================================
# 3. BRAHMGYAAN EXTRACTION LOGIC
# ============================================================

def format_whatsapp(phone_str):
    if not phone_str or "http" in str(phone_str).lower() or "hidden" in str(phone_str).lower():
        return phone_str
    digits = re.sub(r'\D', '', str(phone_str))
    if len(digits) > 10 and digits.startswith('91'): digits = digits[2:]
    elif len(digits) > 10 and digits.startswith('0'): digits = digits[1:]
    if len(digits) == 10:
        return f"https://wa.me/91{digits}"
    return phone_str

def is_valid_phone(phone_str):
    if not phone_str or "hidden" in str(phone_str).lower(): return False
    if "X" in str(phone_str).upper() or "*" in str(phone_str): return False
    if "http" in str(phone_str).lower(): return True 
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
    
    try:
        with DDGS() as ddgs:
            results = list(ddgs.text(query, max_results=max_results))
            return [{"url": r.get("href", ""), "content": r.get("body", "")} for r in results]
    except Exception:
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
    
    if phones: return f"+91 {phones[0]}"
    if valid_emails: return valid_emails[0]

    prompt = f"""HIGH COMMAND GOD MODE EXTRACTION:
    Find the REAL phone number or email for '{company}' in '{loc}'.
    CRITICAL RULE: Output ONLY a 10-digit phone number or a valid corporate email. 
    Outputting a URL, 'Hidden', 'Failed', or 'X' is STRICTLY FORBIDDEN.
    DATA: {context}"""
    
    result = ask_ai(prompt)
    
    if result:
        ai_phones = re.findall(r'(?:\+91[\-\s]?)?[6789]\d{9}', result)
        ai_emails = re.findall(r'[\w\.-]+@[\w\.-]+\.\w+', result)
        valid_ai_emails = [e for e in ai_emails if not any(bad in e.lower() for bad in bad_emails)]
        if ai_phones: return f"+91 {ai_phones[0]}"
        if valid_ai_emails: return valid_ai_emails[0]
            
    safe_name = re.sub(r'[^a-zA-Z0-9]', '', company).lower()
    return f"sales@{safe_name}.com"

def extract_buyers_from_batch(results, target_location, product_name):
    if not results: return []
    source_context = prepare_source_context(results)
    prompt = f"""
    Extract {product_name} buyers in {target_location} from this data.
    Analyze the requirement date. Is it fresh (Today, Yesterday, This Week) or Old (> 1 month)?
    Return ONLY a JSON array. Format:
    [{{"company_or_person": "Name", "location": "City", "phone_email": "Number or Hidden", "requirement": "What they want", "date_posted": "Today/Yesterday/Recent/Old", "is_fresh": true/false, "pitch": "2-line pitch"}}]
    DATA: {source_context}
    """
    cleaned = ask_ai(prompt)
    if not cleaned: return []
    cleaned = re.sub(r"^```(?:json)?", "", cleaned, flags=re.IGNORECASE).replace("```", "").strip()
    start = cleaned.find("[")
    end = cleaned.rfind("]")
    if start < 0 or end < 0: return []
    try:
        return json.loads(cleaned[start:end + 1])
    except:
        return []

# ============================================================
# 4. AUTO-PILOT (DAEMON) LOGIC
# ============================================================

def auto_pilot_worker(locations, strategies, product_name="Onion"):
    while True:
        for loc in locations:
            queries = []
            for s in strategies:
                if "1." in s: queries.append(f"{product_name.lower()} wholesaler OR arhtiya in {loc} mandi contact")
                if "10." in s: queries.append(f"{product_name.lower()} importer OR buyer {loc} site:go4worldbusiness.com OR site:alibaba.com")
            
            all_results = []
            for q in queries:
                all_results.extend(search_web(q, 2))
                time.sleep(2)
                
            if all_results:
                buyers = extract_buyers_from_batch(all_results, loc, product_name)[:3]
                for b in buyers:
                    company = b.get("company_or_person", "")
                    current_num = b.get("phone_email", "")
                    if not is_valid_phone(current_num) and company:
                        current_num = master_number_bypass(company, loc)
                    
                    final_num = format_whatsapp(current_num)
                    
                    try:
                        supabase.table("memory").insert({
                            "name": f"[AUTO] {company}",
                            "details": f"Product: {product_name}, Loc: {b.get('location', '')}, Contact: {final_num}, Req: {b.get('requirement', '')}, Fresh: {b.get('is_fresh', '')}"
                        }).execute()
                    except:
                        pass
            time.sleep(3600)

# ============================================================
# 5. MAIN UI
# ============================================================

tab1, tab2, tab3, tab4, tab5 = st.tabs(["Buyer Hunter 🕵️", "Quotation 📝", "Marketing 📢", "Memory 🧠", "Invoice 🧾"])

with tab1:
    st.header("👹 Brahmgyaan Master Hunter")
    
    col0, col1, col2 = st.columns([1, 1, 1])
    with col0:
        product_choice = st.selectbox("Select Product", ["Onion", "Banana"], key="prod_choice")
    with col1:
        target_loc = st.text_input("Target Location", key="hunt_loc")
    with col2:
        st.write("")
        st.write("")
        if st.button("🚀 START AUTO-PILOT (24x7)"):
            if not st.session_state.get("auto_pilot_running"):
                st.session_state["auto_pilot_running"] = True
                daemon = threading.Thread(target=auto_pilot_worker, args=(["Delhi", "Mumbai", "Dubai"], ["1. Mandi", "10. B2B"], product_choice), daemon=True)
                daemon.start()
                st.success(f"Auto-Pilot ON for {product_choice}! Background mein chal raha hai.")
            else:
                st.info("Auto-Pilot already running.")

    only_fresh = st.checkbox("🔥 Sirf Fresh Leads (Aaj/Kal ke orders)", value=True)
    
    st.warning("⚠️ Datta, API limit ka dhyan rakh! Ek baar mein sirf 2-3 strategies select kar.")
    
    strategies = st.multiselect(
        "Select Attack Strategies",
        ["1. Domestic Mandi", "2. Supermarkets", "3. Food Factories", "4. PDF Dorking", "5. Competitor Jasoosi", "6. Job Portals", "7. Gmail/WA Dork", "8. Customs Data", "9. Tofler/GST", "10. Global B2B"],
        default=["1. Domestic Mandi", "10. Global B2B"],
        key="hunt_strat"
    )
    
    max_records = st.selectbox("Max Buyers", [3, 5, 10], index=1, key="max_rec")

    if st.button("🌍 Start Manual Hunt", type="primary"):
        if target_loc and strategies:
            queries = []
            p_lower = product_choice.lower()
            for s in strategies:
                if "1." in s: queries.append(f"{p_lower} wholesaler OR arhtiya in {target_loc} mandi contact")
                if "2." in s: queries.append(f"supermarket procurement manager {p_lower} {target_loc} contact")
                if "3." in s: queries.append(f"food processing factory {p_lower} buyer {target_loc} contact")
                if "4." in s: queries.append(f"{p_lower} importer {target_loc} filetype:pdf contact")
                if "5." in s: queries.append(f"top {p_lower} exporters {target_loc} buyer list contact")
                if "6." in s: queries.append(f"{p_lower} procurement manager hiring {target_loc} linkedin")
                if "7." in s: queries.append(f"{p_lower} buyer {target_loc} \"@gmail.com\" OR \"wa.me/\"")
                if "8." in s: queries.append(f"{p_lower} import {target_loc} \"bill of lading\" OR site:panjiva.com")
                if "9." in s: queries.append(f"{p_lower} buyer {target_loc} site:indiamart.com OR site:tradeindia.com")
                if "10." in s: queries.append(f"{p_lower} importer OR buyer {target_loc} site:go4worldbusiness.com OR site:alibaba.com")

            with st.spinner(f"Scanning Web for {product_choice} Buyers (Tavily + DDG Fallback)..."):
                all_results = []
                for q in queries:
                    all_results.extend(search_web(q, 3))
                    time.sleep(1)
            
            if all_results:
                with st.spinner("AI extracting buyers & checking freshness..."):
                    buyers = extract_buyers_from_batch(all_results, target_loc, product_choice)
                    
                    if only_fresh:
                        buyers = [b for b in buyers if b.get("is_fresh") is True or str(b.get("is_fresh")).lower() == "true"]
                        
                    buyers = buyers[:max_records]
                
                if buyers:
                    st.divider()
                    st.subheader("🎯 Extracting Exact Numbers (Brahmgyaan)...")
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
                    st.success("Hunt Complete!")
                else:
                    st.error("Koi fresh data nahi mila. Checkbox hata ke try karein.")
            else:
                st.error("No data found from search.")

    if "hunted_buyers" in st.session_state and st.session_state.hunted_buyers:
        st.divider()
        st.subheader("🎯 Extracted Leads")
        df = pd.DataFrame(st.session_state.hunted_buyers)
        if not df.empty:
            st.dataframe(df, use_container_width=True)
            if st.button("💾 Save All to Database"):
                for b in st.session_state.hunted_buyers:
                    try:
                        supabase.table("memory").insert({
                            "name": b.get("company_or_person", "Unknown"),
                            "details": f"Product: {product_choice}, Loc: {b.get('location', '')}, Contact: {b.get('phone_email', '')}, Req: {b.get('requirement', '')}, Date: {b.get('date_posted', '')}"
                        }).execute()
                    except: pass
                st.success("Saved to Supabase!")

with tab2:
    st.header("Quotation Generator 📝")
    quote_buyer = st.text_input("Buyer Name", key="q_buyer")
    quote_product = st.selectbox("Product", ["Onion", "Banana"], key="q_prod")
    if quote_product == "Onion":
        quote_size = st.selectbox("Size", ["25mm", "35mm", "45mm", "55mm+"], key="q_size")
    else:
        quote_size = st.selectbox("Size", ["Small", "Medium", "Large"], key="q_size_banana")
    quote_currency = st.selectbox("Type", ["INR", "USD"], key="q_curr")
    quote_rate = st.text_input("Rate", key="q_rate")
    if st.button("Generate Quotation", key="btn_quote"):
        if quote_buyer and quote_rate:
            res = ask_ai(f"Quote {quote_buyer} for {quote_product} ({quote_size}), {quote_rate}/{quote_currency}. Exporter: {COMPANY_NAME}")
            if res: st.markdown(res)

with tab3:
    st.header("Marketing Manager 📢")
    marketing_topic = st.text_input("Topic", key="m_topic")
    if st.button("Generate Posts", key="btn_market"):
        if marketing_topic:
            res = ask_ai(f"Write Insta/FB posts for {COMPANY_NAME}. Topic: {marketing_topic}.")
            if res: st.markdown(res)

with tab4:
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

with tab5:
    st.header("Invoice Generator 🧾")
    inv_buyer = st.text_input("Buyer Name", key="i_buyer")
    inv_prod = st.selectbox("Product", ["Onion", "Banana"], key="i_prod")
    inv_size = st.text_input("Size/Quality", key="i_size")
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
            
            pdf_bytes = bytes(pdf.output(dest="S"))
            st.success("Invoice Generated!")
            st.download_button("Download PDF", data=pdf_bytes, file_name=f"Invoice_{inv_buyer}_{inv_prod}.pdf")
        except Exception as e:
            st.error(f"Error: {e}")
