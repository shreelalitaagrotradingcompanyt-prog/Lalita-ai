import streamlit as st
import os
import time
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
    st.header("👹 Devil Mode (APEDA + All B2B Portals)")
    q = st.text_input("Country/State/City (e.g., Dubai, Kerala, Delhi)")
    
    col1, col2 = st.columns(2)
    with col1:
        start_hunt = st.button("Start Devil Hunt")
    with col2:
        stop_hunt = st.button("Stop")
    
    if "hunting" not in st.session_state:
        st.session_state.hunting = False

    if start_hunt:
        st.session_state.hunting = True
        
    if stop_hunt:
        st.session_state.hunting = False

    if st.session_state.hunting and q:
        st.success(f"👹 Devil Mode ON: {q} ke buyers Go4, Glanza, APEDA sab jagah scan ho rahe hain...")
        placeholder = st.empty()
        
        while st.session_state.hunting:
            with placeholder.container():
                st.info("Step 1: APEDA, Customs, Go4WorldBusiness, Glanza, IndiaMART scan ho rahe hain...")
                
                # Step 1: Targeting all major B2B platforms
                queries = [
                    f"site:apeda.gov.in onion buyer OR importer OR trade enquiry {q}",
                    f"site:go4worldbusiness.com OR site:glanza.com OR site:exportersindia.com onion buyer OR importer {q}",
                    f"site:indiamart.com OR site:tradeindia.com OR site:alibaba.com onion buyer {q} contact",
                    f"onion import tender OR 20 tons bulk requirement in {q} email phone whatsapp"
                ]
                
                combined_context = ""
                for query in queries:
                    try:
                        res = tavily.search(query=query, search_depth="advanced", max_results=4)
                        for r in res['results']:
                            combined_context += f"\n--- {query} ---\n{r['content']}\n"
                        time.sleep(1)
                    except Exception as e:
                        st.error(f"Tavily Error: {e}")

                st.info("Step 2: AI data ko filter kar raha hai aur buyers drop nahi kar raha...")

                # Step 2: Final Output
                final_prompt = f"""Act as the ultimate ruthless B2B Global Intelligence Agent.
                I scanned APEDA, Customs, Go4WorldBusiness, Glanza, IndiaMART, and the deep web.
                Data: {combined_context}
                
                STRICT TASK:
                1. List ALL A1 (big) buyers and domestic players.
                2. Extract Phone/WhatsApp numbers. Look for hidden numbers in the raw data.
                3. DO NOT DROP ANY BIG BUYER (20+ tons). Even if you don't find the number, keep the company in the list.
                4. If the number is hidden, add a Google Search link for that company like this: [Find Number via Google](https://www.google.com/search?q=CompanyName+onion+contact+number)
                5. Provide: Company Name, Platform Found On, Location, Requirement, Phone/WhatsApp (or Search Link), and Score (1-10)."""
                
                try:
                    res_final = client.models.generate_content(model="gemini-3.5-flash-lite", contents=final_prompt).text
                    st.markdown("### 🎯 Fresh A1 Leads Found (All Platforms):")
                    st.markdown(res_final)
                except Exception as e:
                    st.error(f"Gemini API Error: {e}")
                
                st.write("---")
                st.write("🔄 Next Deep Scan starting in 4 minutes...")
            
            time.sleep(240)
    
    elif not q:
        st.warning("Please enter a location.")

with tab2:
    st.header("Quotation Generator (INR / USD)")
    buyer = st.text_input("Buyer Name", key="q_b")
    size = st.selectbox("Size", ["25mm", "35mm", "45mm", "55mm+"])
    rate = st.text_input("Rate (Rs/kg or $/kg)")
    currency = st.selectbox("Currency Type", ["INR (Domestic)", "USD (Export)"])
    
    if st.button("Generate Quotation"):
        if currency == "INR (Domestic)":
            prompt_text = f"Write a professional domestic quotation for buyer {buyer}. Size: {size}, Rate: {rate}/kg. Terms: 40% Advance. Currency: INR."
        else:
            prompt_text = f"Write a professional international export quotation for buyer {buyer}. Size: {size}, Rate: {rate}/kg. Terms: 40% Advance. Port: Nhava Sheva/JNPT. Currency: USD."
            
        res = client.models.generate_content(model="gemini-3.5-flash-lite", contents=prompt_text).text
        st.markdown(res)

with tab3:
    st.header("Marketing Manager (Insta/FB/LinkedIn)")
    topic = st.text_input("Topic (e.g., Fresh loading for Maldives)")
    if st.button("Generate Posts"):
        res = client.models.generate_content(model="gemini-3.5-flash-lite", contents=f"Write Insta, FB, LinkedIn posts for: {topic}. Include relevant hashtags.").text
        st.write(res)

with tab4:
    st.header("Business Memory (Permanent Database)")
    action = st.radio("Action", ["Save", "Ask"])
    name = st.text_input("Buyer Name / Query")
    details = st.text_input("Details (For Save only)")
    if st.button("Submit"):
        if action == "Save":
            data = {"name": name, "details": details}
            supabase.table("memory").insert(data).execute()
            st.success(f"Saved permanently in database!")
        else:
            response = supabase.table("memory").select("*").execute()
            all_data = "\n".join([f"{row['name']}: {row['details']}" for row in response.data])
            res = client.models.generate_content(model="gemini-3.5-flash-lite", contents=f"Data: {all_data}. Answer: {name}").text
            st.write(res)

with tab5:
    st.header("PDF Invoice")
    inv_b = st.text_input("Buyer Name", key="i_b")
    inv_s = st.text_input("Size")
    inv_q = st.text_input("Tons")
    inv_r = st.text_input("Rate")
    if st.button("Generate PDF"):
        pdf = FPDF()
        pdf.add_page()
        pdf.set_font("Arial", size=14)
        pdf.cell(200, 10, txt="SHREE LALITA AGRO EXPORT", ln=1, align='C')
        pdf.cell(200, 10, txt=f"Buyer: {inv_b} | Size: {inv_s}", ln=1)
        pdf.cell(200, 10, txt=f"Qty: {inv_q} Tons | Rate: {inv_r}/kg", ln=1)
        pdf.cell(200, 10, txt=f"Total: Rs {float(inv_q)*1000*float(inv_r)}", ln=1)
        pdf.output("invoice.pdf")
        st.success("PDF Generated!")
        with open("invoice.pdf", "rb") as f:
            st.download_button("Download Invoice PDF", f, file_name=f"Invoice_{inv_b}.pdf")
