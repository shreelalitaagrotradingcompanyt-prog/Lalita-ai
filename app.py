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
    st.header("Two-Step Buyer Hunter (Name First, Number Later)")
    q = st.text_input("Country/State/City (e.g., Dubai, Kerala, Delhi)")
    if st.button("Find Buyers"):
        if q:
            # STEP 1: Find Companies (Naam aur address wale)
            with st.spinner("Step 1: Dhoondh raha hoon buyers ke naam aur company..."):
                query1 = f"onion importer OR wholesale buyer OR mandi trader in {q} site:indiamart.com OR site:ninjacart.com OR business directory"
                res1 = tavily.search(query=query1, search_depth="advanced", max_results=5)
                text1 = "\n".join([r['content'] for r in res1['results']])
                
                prompt1 = f"Extract up to 3 company names and their addresses of onion buyers in {q} from this data. Just list the names and cities. Data: {text1}"
                names_text = client.models.generate_content(model="gemini-3.5-flash-lite", contents=prompt1).text

            # STEP 2: Find their Numbers (duniya jahan se)
            with st.spinner("Step 2: Un buyers ke mobile number dhoondh raha hoon..."):
                query2 = f"{names_text} phone number OR mobile OR whatsapp contact email"
                res2 = tavily.search(query=query2, search_depth="advanced", max_results=5)
                text2 = "\n".join([r['content'] for r in res2['results']])

            # STEP 3: Final Output
            with st.spinner("Step 3: Data mila raha hoon..."):
                final_prompt = f"""
                Act as an expert B2B export agent. 
                We found these potential buyers: {names_text}
                Here is their contact data found from the web: {text2}
                
                For each buyer, strictly provide:
                1. **Company Name**
                2. **Location**
                3. **Mobile/WhatsApp Number** (Must try your best to find it from the data provided)
                4. **Email**
                5. **Requirement** (If mentioned)
                
                Format neatly with bullet points. Do not drop a good company just because the number is hidden, but try your best to extract it.
                """
                res_final = client.models.generate_content(model="gemini-3.5-flash-lite", contents=final_prompt).text
                st.markdown(res_final)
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
