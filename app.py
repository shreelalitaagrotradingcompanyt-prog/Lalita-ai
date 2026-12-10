import streamlit as st
import os
import time
import json
from fpdf import FPDF
from google import genai
from supabase import create_client
from tavily import TavilyClient

api_key = st.secrets["GEMINI_API_KEY"]
client = genai.Client(api_key=api_key)

supabase_url = st.secrets["SUPABASE_URL"]
supabase_key = st.secrets["SUPABASE_KEY"]
supabase = create_client(supabase_url, supabase_key)

tavily_key = st.secrets["TAVILY_API_KEY"]
tavily = TavilyClient(api_key=tavily_key)

st.set_page_config(page_title="Lalita AI", layout="wide")
st.title("SHREE LALITA AGRO - AI DASHBOARD 🚀")

tab1, tab2, tab3, tab4, tab5 = st.tabs(["Buyer Hunter 🕵️‍♂️", "Quotation 📝", "Marketing 📢", "Memory 🧠", "Invoice 🧾"])

with tab1:
    st.header("👹 Master Buyer Hunter")
    
    q = st.text_input("State/City or Country (e.g., Maharashtra, Dubai)")
    
    strategies = st.multiselect(
        "Select Strategies (Zyada select karoge toh limit jaldi khatam hogi)",
        [
            "1. Domestic Mandi & Arhtiya",
            "2. FMCG/Supermart Buyers",
            "3. Food Factories",
            "4. PDF Dorking",
            "5. Competitor Jasoosi",
            "6. Job Portal Trick",
            "7. Gmail/WhatsApp Dork",
            "8. Customs Data",
            "9. GST Bypass (Hidden Numbers)"
        ],
        default=["1. Domestic Mandi & Arhtiya", "9. GST Bypass (Hidden Numbers)"]
    )
    
    if st.button("Start Hunting"):
        if q and strategies:
            with st.spinner("Scanning with selected strategies..."):
                queries = []
                for s in strategies:
                    if "1." in s: queries.append(f"onion wholesaler OR arhtiya in {q} mandi contact number")
                    if "2." in s: queries.append(f"reliance OR dmart OR supermarket procurement manager onion {q} contact")
                    if "3." in s: queries.append(f"food processing factory chips pickle onion buyer {q} contact email")
                    if "4." in s: queries.append(f"onion importer OR buyer {q} filetype:pdf OR filetype:xlsx contact email phone")
                    if "5." in s: queries.append(f"top onion export companies {q} buyer client list contact")
                    if "6." in s: queries.append(f"onion procurement manager hiring {q} linkedin phone")
                    if "7." in s: queries.append(f"onion buyer {q} \"@gmail.com\" OR \"wa.me/\" OR \"+91\"")
                    if "8." in s: queries.append(f"onion import {q} \"bill of lading\" OR \"customs data\" OR \"APEDA\"")
                    if "9." in s: queries.append(f"indiamart onion buyer {q} GST number OR company registration contact")

                combined_context = ""
                for query in queries:
                    try:
                        res = tavily.search(query=query, search_depth="advanced", max_results=3)
                        for r in res['results']:
                            combined_context += f"\n--- {query} ---\n{r['content']}\n"
                        time.sleep(1)
                    except Exception as e:
                        pass

                final_prompt = f"""You are a ruthless B2B data extractor and business strategist.
                Analyze this data for {q}.
                Extract ALL buyers. Bypass hidden numbers by looking for GST, LinkedIn, or company websites.
                
                Return ONLY a valid JSON array. No extra text. No markdown.
                Format: [{{"company": "Name", "location": "City", "phone_email": "Number/Email or Hidden", "requirement": "20 tons etc", "pitch": "Write a short WhatsApp/Email pitch for this buyer selling Indian onions from Lalita Agro."}}]
                
                Data: {combined_context}"""
                
                try:
                    raw_text = client.models.generate_content(model="gemini-3.5-flash-lite", contents=final_prompt).text
                    
                    start = raw_text.find('[')
                    end = raw_text.rfind(']') + 1
                    if start != -1 and end != 0:
                        buyers_list = json.loads(raw_text[start:end])
                        st.session_state['hunted_buyers'] = buyers_list
                    else:
                        st.error("AI format error. Please try again.")
                except Exception as e:
                    st.error(f"Error: {e}")
        else:
            st.warning("Please enter a location and select at least one strategy.")

    # Display Results, Auto-Pitch, and Save Button
    if 'hunted_buyers' in st.session_state and st.session_state['hunted_buyers']:
        st.markdown("### 🎯 Leads Found:")
        for b in st.session_state['hunted_buyers']:
            with st.expander(f"🏢 {b.get('company', 'Unknown')} | {b.get('location', '')}"):
                st.write(f"📞 **Contact:** {b.get('phone_email', 'Hidden')}")
                st.write(f"📦 **Requirement:** {b.get('requirement', 'Unknown')}")
                st.info(f"**Auto-Pitch:**\n{b.get('pitch', '')}")
        
        if st.button("💾 Save All to Database"):
            saved = 0
            for b in st.session_state['hunted_buyers']:
                try:
                    supabase.table("memory").insert({
                        "name": b.get("company", "Unknown"),
                        "details": f"Loc: {b.get('location', '')}, Contact: {b.get('phone_email', '')}, Req: {b.get('requirement', '')}"
                    }).execute()
                    saved += 1
                except:
                    pass
            st.success(f"{saved} buyers saved to Supabase!")

with tab2:
    st.header("Quotation Generator")
    buyer = st.text_input("Buyer Name", key="q_b")
    size = st.selectbox("Size", ["25mm", "35mm", "45mm", "55mm+"])
    rate = st.text_input("Rate")
    currency = st.selectbox("Currency", ["INR", "USD"])
    if st.button("Generate"):
        res = client.models.generate_content(model="gemini-3.5-flash-lite", contents=f"Quote {buyer}, {size}, {rate}/{currency}").text
        st.markdown(res)

with tab3:
    st.header("Marketing Manager")
    topic = st.text_input("Topic")
    if st.button("Generate Posts"):
        res = client.models.generate_content(model="gemini-3.5-flash-lite", contents=f"Write posts for {topic}").text
        st.write(res)

with tab4:
    st.header("Memory")
    action = st.radio("Action", ["Save", "Ask"])
    name = st.text_input("Name/Query")
    details = st.text_input("Details")
    if st.button("Submit"):
        if action == "Save":
            supabase.table("memory").insert({"name": name, "details": details}).execute()
            st.success("Saved!")
        else:
            response = supabase.table("memory").select("*").execute()
            all_data = "\n".join([f"{r['name']}: {r['details']}" for r in response.data])
            res = client.models.generate_content(model="gemini-3.5-flash-lite", contents=f"Data: {all_data}. Query: {name}").text
            st.write(res)

with tab5:
    st.header("Invoice")
    inv_b = st.text_input("Buyer", key="i_b")
    inv_s = st.text_input("Size")
    inv_q = st.text_input("Tons")
    inv_r = st.text_input("Rate")
    if st.button("Generate PDF"):
        pdf = FPDF()
        pdf.add_page()
        pdf.set_font("Arial", size=14)
        pdf.cell(200, 10, txt="SHREE LALITA AGRO EXPORT", ln=1, align='C')
        pdf.cell(200, 10, txt=f"Buyer: {inv_b} | Size: {inv_s}", ln=1)
        pdf.cell(200, 10, txt=f"Total: Rs {float(inv_q)*1000*float(inv_r)}", ln=1)
        pdf.output("invoice.pdf")
        st.success("PDF Generated!")
        with open("invoice.pdf", "rb") as f:
            st.download_button("Download PDF", f, file_name=f"Invoice_{inv_b}.pdf")
