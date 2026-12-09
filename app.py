import streamlit as st
import os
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
    st.header("Global Buyer Hunter (No Limits Search)")
    q = st.text_input("Country/City (e.g., Dubai, Delhi, Mumbai)")
    if st.button("Find Buyers"):
        if q:
            with st.spinner("Scanning the entire web for buyers, importers and WhatsApp numbers..."):
                # No site limits, broad search for maximum contacts
                search_query = f"onion importer OR wholesale buyer OR distributor OR trader in {q} contact email phone whatsapp mobile number"
                search_result = tavily.search(query=search_query, search_depth="advanced", max_results=10)
                context = "\n".join([r['content'] for r in search_result['results']])
                
                prompt = f"""Act as an expert B2B export agent. Based on the live web data below, extract 5 to 7 potential onion buyers, importers, wholesalers, or traders in {q}. 
Your main goal is to find direct contact details (Mobile, WhatsApp, Email).
For each, strictly provide:
1. **Company Name**
2. **Type** (Importer/Distributor/Wholesaler)
3. **City/Country**
4. **Contact Info** (Email, Phone, Mobile/WhatsApp, Website)
5. **Score (1-10)** (10 means highly likely to be a real active buyer)

Data:
{context}

If contact info is missing, write 'Not found in search'. Do not invent data. Format neatly with bullet points."""
                
                res = client.models.generate_content(model="gemini-3.5-flash-lite", contents=prompt).text
                st.markdown(res)
        else:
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
