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
    st.header("Devil Mode Buyer Hunter 👹 (No-Link Safe Mode)")
    q = st.text_input("Country/State/City (e.g., Dubai, Kerala, Delhi)")
    
    col1, col2 = st.columns(2)
    with col1:
        start_hunt = st.button("Start Devil Mode")
    with col2:
        stop_hunt = st.button("Stop")
    
    if "devil_hunting" not in st.session_state:
        st.session_state.devil_hunting = False

    if start_hunt:
        st.session_state.devil_hunting = True
        
    if stop_hunt:
        st.session_state.devil_hunting = False

    if st.session_state.devil_hunting and q:
        st.success(f"👹 Devil Mode ON: {q} ke buyers ka shikaar shuru... App ko khula rakho.")
        placeholder = st.empty()
        
        while st.session_state.devil_hunting:
            with placeholder.container():
                st.info("AI web scan kar raha hai... (Limit bachane ke liye sirf 2 deep queries chal rahi hain)")
                
                query_prompt = f"Generate 2 highly aggressive web search queries to find actual onion importers in {q} with their phone numbers. Return only queries separated by comma."
                try:
                    queries_text = client.models.generate_content(model="gemini-3.5-flash-lite", contents=query_prompt).text
                    devil_queries = [query.strip() for query in queries_text.split(',') if query.strip()][:2]
                except Exception as e:
                    devil_queries = [f"onion importer in {q} contact number"]

                combined_context = ""
                for query in devil_queries:
                    try:
                        res = tavily.search(query=query, search_depth="advanced", max_results=4)
                        for r in res['results']:
                            combined_context += f"\n--- {query} ---\n{r['content']}\n"
                        time.sleep(2)
                    except Exception as e:
                        st.error(f"Tavily Search Error: {e}")

                # WhatsApp link removed from prompt. Just clean numbers.
                final_prompt = f"""Act as a ruthless B2B agent.
                Data: {combined_context}
                TASK: Extract 3 REAL buyers. Extract Phone/WhatsApp numbers as plain text. 
                Format: Company Name, Location, Phone Number, Email (if any), Demand Score (1-10)."""
                
                try:
                    res_final = client.models.generate_content(model="gemini-3.5-flash-lite", contents=final_prompt).text
                    st.markdown("### 🎯 Fresh Leads Found:")
                    st.markdown(res_final)
                except Exception as e:
                    st.error(f"Gemini API Error: {e} (Limit hit! Please wait 1 minute.)")
                
                st.write("---")
                st.write("🔄 Next Devil Scan starting in 5 minutes...")
            
            time.sleep(300)
    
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
