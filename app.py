import streamlit as st
import re
import json
import time
import hashlib
import pandas as pd
from datetime import datetime, timezone
from urllib.parse import urlparse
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
st.subheader("LALITA AI - High Command Intelligence 🚀")

COMPANY_NAME = "SHREE LALITA AGRO EXPORT"
COMPANY_PHONE = "+91 9270049791"
COMPANY_EMAIL = "shreelalitaagrotradingcompanyt@gmail.com"
GEMINI_MODEL = "gemini-3.5-flash-lite"

# ============================================================
# 2. API CONNECTIONS
# ============================================================

@st.cache_resource
def get_gemini_client():
    key = st.secrets.get("GEMINI_API_KEY")
    return genai.Client(api_key=key) if key else None

@st.cache_resource
def get_tavily_client():
    key = st.secrets.get("TAVILY_API_KEY")
    return TavilyClient(api_key=key) if key else None

@st.cache_resource
def get_supabase_client():
    url = st.secrets.get("SUPABASE_URL")
    key = st.secrets.get("SUPABASE_KEY")
    return create_client(url, key) if url and key else None

try:
    client = get_gemini_client()
    tavily = get_tavily_client()
    supabase = get_supabase_client()
except Exception as e:
    st.error(f"Connection error: {e}")

def ask_ai(prompt):
    if client is None:
        raise RuntimeError("Gemini API is not connected.")
    response = client.models.generate_content(model=GEMINI_MODEL, contents=prompt)
    if not response or not response.text:
        raise RuntimeError("Gemini returned an empty response.")
    return response.text.strip()

# ============================================================
# 3. HIGH COMMAND EXACT MATCH LOGIC
# ============================================================

def is_valid_phone(phone_str):
    if not phone_str or "hidden" in str(phone_str).lower():
        return False
    if "X" in str(phone_str).upper() or "*" in str(phone_str):
        return False
    digits = re.sub(r'\D', '', str(phone_str))
    if len(digits) < 10:
        return False
    return True

def search_web(query, max_results=5):
    if tavily is None: raise RuntimeError("Tavily API is not connected.")
    response = tavily.search(query=query, search_depth="advanced", max_results=max_results)
    return response.get("results", [])

def collect_search_results(queries, max_results=5):
    all_results = []
    seen_urls = set()
    progress = st.progress(0)
    status = st.empty()

    for index, query in enumerate(queries):
        status.info(f"Searching {index + 1}/{len(queries)}: {query}")
        try:
            results = search_web(query, max_results=max_results)
            for result in results:
                url = (result.get("url") or "").strip()
                if not url or url in seen_urls: continue
                seen_urls.add(url)
                all_results.append({
                    "query": query,
                    "title": result.get("title", ""),
                    "url": url,
                    "content": result.get("content", "")
                })
        except Exception:
            pass
        progress.progress((index + 1) / max(1, len(queries)))
        time.sleep(0.25)
    status.success(f"Search complete: {len(all_results)} unique sources.")
    return all_results

def prepare_source_context(results):
    chunks = []
    for item in results:
        chunks.append(f"SOURCE URL: {item.get('url', '')}\nCONTENT:\n{item.get('content', '')[:2000]}")
    return "\n\n".join(chunks)

def deep_search_hidden_numbers(buyers):
    updated_buyers = []
    hidden_count = 0
    
    for b in buyers:
        phone = b.get("phone_email", "")
        
        # Agar number valid nahi hai aur limit bachi hai
        if not is_valid_phone(phone) and hidden_count < 3: 
            company = b.get("company_or_person", "")
            loc = b.get("location", "")
            if company:
                with st.spinner(f"Deep extracting exact number/link for: {company}..."):
                    q1 = f'"{company}" {loc} "wa.me" OR "tel:" OR "+91" OR "+971" contact'
                    q2 = f'"{company}" {loc} official website OR linkedin'
                    
                    try:
                        res1 = search_web(q1, max_results=3)
                        res2 = search_web(q2, max_results=3)
                        context = prepare_source_context(res1 + res2)
                        
                        # HIGH COMMAND PROMPT (No Exact Not Found Option)
                        prompt = f"""HIGH COMMAND ORDER: 
                        I need the EXACT phone number or email for '{company}' in '{loc}'.
                        Reject any number containing 'X' or '*'.
                        If you find the exact number/email, return ONLY the number/email.
                        If you absolutely cannot find a number, return the Official Website URL or LinkedIn URL.
                        DO NOT write 'Exact Not Found' or 'Hidden'. Give me the URL to check.
                        Data: {context}"""
                        
                        extracted = ask_ai(prompt).strip()
                        
                        if is_valid_phone(extracted):
                            b["phone_email"] = extracted
                        elif "http" in extracted or "www." in extracted:
                            b["phone_email"] = f"URL: {extracted}" # Website link dega
                        else:
                            b["phone_email"] = "Hidden (Check Portal)"
                    except:
                        b["phone_email"] = "Hidden (Check Portal)"
            hidden_count += 1
        elif not is_valid_phone(phone):
            b["phone_email"] = "Hidden (Check Portal)"
            
        updated_buyers.append(b)
    return updated_buyers

def extract_buyers_from_batch(results, target_location):
    if not results: return []
    source_context = prepare_source_context(results)
    prompt = f"""
You are LALITA AI, an elite B2B intelligence agent for {COMPANY_NAME}.
Analyze these public search results for {target_location}.
Extract companies or individuals that BUY onions.

HIGH COMMAND RULES:
1. Extract only EXACT phone numbers, emails, or URLs (Website/LinkedIn).
2. If a number has 'X' or '*' (e.g., +91-97XXXXX76), DO NOT include it. Look for a website URL instead.
3. Never invent data.

Return ONLY a valid JSON array. No extra text.
Format each item:
{{
  "company_or_person": "",
  "location": "",
  "phone_email": "Exact number/email OR Website URL",
  "requirement": "What do they need?",
  "status": "VERIFIED/POTENTIAL",
  "pitch": "Write a 2-line WhatsApp/Email pitch from Datta."
}}

DATA:
{source_context}
"""
    cleaned = ask_ai(prompt)
    cleaned = re.sub(r"^```(?:json)?", "", cleaned, flags=re.IGNORECASE)
    cleaned = re.sub(r"```$", "", cleaned).strip()
    start = cleaned.find("[")
    end = cleaned.rfind("]")
    if start < 0 or end < 0: raise ValueError("No JSON array found")
    return json.loads(cleaned[start:end + 1])

def save_to_supabase(buyers):
    if supabase is None: return 0
    saved = 0
    for b in buyers:
        try:
            supabase.table("memory").insert({
                "name": b.get("company_or_person", "Unknown"),
                "details": f"Loc: {b.get('location', '')}, Contact: {b.get('phone_email', '')}, Req: {b.get('requirement', '')}, Pitch: {b.get('pitch', '')}"
            }).execute()
            saved += 1
        except Exception:
            pass
    return saved

# ============================================================
# 4. MAIN TABS
# ============================================================

tab1, tab2, tab3, tab4, tab5 = st.tabs(["Buyer Hunter 🕵️", "Quotation 📝", "Marketing 📢", "Memory 🧠", "Invoice 🧾"])

with tab1:
    st.header("👹 Master Buyer Hunter (High Command)")
    
    target_loc = st.text_input("State/City or Country (e.g., Maharashtra, Dubai)", key="hunt_loc")
    
    strategies = st.multiselect(
        "Select Strategies",
        [
            "1. Domestic Mandi & Arhtiya",
            "2. FMCG/Supermart Buyers",
            "3. Food Factories",
            "4. PDF Dorking",
            "5. Competitor Jasoosi",
            "6. Job Portal Trick",
            "7. Gmail/WhatsApp Dork",
            "8. Customs Data",
            "9. GST Bypass (Hidden Numbers)",
            "10. Competitor Poaching",
            "11. Hiring Spy",
            "12. Mock Inquiry"
        ],
        default=["1. Domestic Mandi & Arhtiya", "9. GST Bypass (Hidden Numbers)"],
        key="hunt_strat"
    )
    
    max_records = st.selectbox("Max Buyers to fetch", [5, 10, 20], index=0, key="max_rec")

    if st.button("🌍 Start Global Hunt", type="primary"):
        if target_loc and strategies:
            queries = []
            for s in strategies:
                if "1." in s: queries.append(f"onion wholesaler OR arhtiya in {target_loc} mandi contact number")
                if "2." in s: queries.append(f"supermarket procurement manager onion {target_loc} contact")
                if "3." in s: queries.append(f"food processing factory chips pickle onion buyer {target_loc} contact email")
                if "4." in s: queries.append(f"onion importer OR buyer {target_loc} filetype:pdf contact email phone")
                if "5." in s: queries.append(f"top onion export companies {target_loc} buyer client list contact")
                if "6." in s: queries.append(f"onion procurement manager hiring {target_loc} linkedin phone")
                if "7." in s: queries.append(f"onion buyer {target_loc} \"@gmail.com\" OR \"wa.me/\"")
                if "8." in s: queries.append(f"onion import {target_loc} \"bill of lading\" OR \"customs data\"")
                if "9." in s: queries.append(f"indiamart onion buyer {target_loc} GST number contact")
                if "10." in s: queries.append(f"top onion exporters in india buyers list {target_loc} linkedin")
                if "11." in s: queries.append(f"\"procurement manager\" OR \"buyer\" onion {target_loc} hiring vacancy contact")
                if "12." in s: queries.append(f"onion importer {target_loc} \"inquiry\" OR \"contact us\" OR \"get quote\"")

            with st.spinner("Scanning with selected strategies..."):
                search_results = collect_search_results(queries, max_results=3)
            
            if search_results:
                with st.spinner("AI is extracting EXACT data..."):
                    buyers = extract_buyers_from_batch(search_results, target_loc)[:max_records]
                    buyers = deep_search_hidden_numbers(buyers)
                    st.session_state['hunted_buyers'] = buyers
            else:
                st.error("No data found.")

    if "hunted_buyers" in st.session_state and st.session_state.hunted_buyers:
        st.divider()
        st.subheader("🎯 Extracted Leads")
        
        df = pd.DataFrame(st.session_state.hunted_buyers)
        if not df.empty:
            st.dataframe(df, use_container_width=True)
            
            if st.button("💾 Save All to Database"):
                saved = save_to_supabase(st.session_state.hunted_buyers)
                st.success(f"{saved} buyers saved to Supabase!")

with tab2:
    st.header("Quotation Generator 📝")
    quote_buyer = st.text_input("Buyer Name", key="q_buyer")
    quote_size = st.selectbox("Onion Size", ["25mm", "35mm", "45mm", "55mm+"], key="q_size")
    quote_currency = st.selectbox("Type", ["INR", "USD"], key="q_curr")
    quote_rate = st.text_input("Rate", key="q_rate")
    
    if st.button("Generate Quotation", key="btn_quote"):
        if quote_buyer and quote_rate:
            res = ask_ai(f"Quote {quote_buyer}, {quote_size}, {quote_rate}/{quote_currency}. Exporter: {COMPANY_NAME}")
            st.markdown(res)

with tab3:
    st.header("Marketing Manager 📢")
    marketing_topic = st.text_input("Topic", key="m_topic")
    if st.button("Generate Posts", key="btn_market"):
        if marketing_topic:
            res = ask_ai(f"Write Insta/FB posts for {COMPANY_NAME}. Topic: {marketing_topic}.")
            st.markdown(res)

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
            st.markdown(ask_ai(f"Data: {all_data}. Query: {memory_name}"))

with tab5:
    st.header("Invoice Generator 🧾")
    inv_buyer = st.text_input("Buyer Name", key="i_buyer")
    inv_size = st.text_input("Size/Product", key="i_size")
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
            pdf.cell(0, 9, txt=f"Size: {inv_size}", ln=1)
            pdf.cell(0, 9, txt=f"Qty: {qty} MT", ln=1)
            pdf.cell(0, 9, txt=f"Rate: {rate} {inv_curr}", ln=1)
            pdf.cell(0, 9, txt=f"Total: {total:,.2f}", ln=1)
            
            pdf_bytes = bytes(pdf.output(dest="S"))
            st.success("Invoice Generated!")
            st.download_button("Download PDF", data=pdf_bytes, file_name=f"Invoice_{inv_buyer}.pdf")
        except Exception as e:
            st.error(f"Error: {e}")
