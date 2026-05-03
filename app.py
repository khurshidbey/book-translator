import streamlit as st
import google.generativeai as genai
import PyPDF2
import docx
from io import BytesIO

# --- SAHIFA SOZLAMALARI ---
st.set_page_config(page_title="Hujjat Tarjimoni", page_icon="📚", layout="wide")
st.title("📚 Katta hajmdagi hujjat va kitoblarni tarjima qilish")

# --- YON PANEL (API VA TIL SOZLAMALARI) ---
st.sidebar.header("Sozlamalar")
api_key = st.sidebar.text_input("Gemini API kalitingizni kiriting:", type="password")
target_language = st.sidebar.selectbox(
    "Qaysi tilga tarjima qilamiz?",
    ("O'zbek tili", "Rus tili", "Ingliz tili", "Turk tili")
)

# --- MATNNI FAYLDAN AJRATIB OLISH FUNKSIYALARI ---
def extract_text_from_pdf(file):
    reader = PyPDF2.PdfReader(file)
    text = ""
    for page in reader.pages:
        extracted = page.extract_text()
        if extracted:
            text += extracted + "\n"
    return text

def extract_text_from_docx(file):
    doc = docx.Document(file)
    text = "\n".join([para.text for para in doc.paragraphs])
    return text

# --- MATNNI QISMLARGA (CHUNKLARGA) BO'LISH ---
# API qotib qolmasligi uchun matnni 3000 ta belgidan iborat bo'laklarga bo'lamiz
def chunk_text(text, chunk_size=3000):
    chunks = []
    for i in range(0, len(text), chunk_size):
        chunks.append(text[i:i+chunk_size])
    return chunks

# --- TARJIMA FUNKSIYASI ---
def translate_text(chunks, target_lang, api_key):
    genai.configure(api_key=api_key)
    model = genai.GenerativeModel('gemini-1.5-flash') # Tez va arzon model
    
    translated_text = ""
    progress_bar = st.progress(0)
    status_text = st.empty()
    
    total_chunks = len(chunks)
    
    for i, chunk in enumerate(chunks):
        prompt = f"Quyidagi matnni {target_lang}ga tarjima qil. Matnning asl ma'nosini va formatini saqlab qol. Hech qanday izoh qo'shma, faqat tarjimani ber:\n\n{chunk}"
        try:
            response = model.generate_content(prompt)
            translated_text += response.text + "\n"
        except Exception as e:
            st.error(f"Tarjimada xatolik yuz berdi: {e}")
            break
            
        # Jarayonni ko'rsatish
        progress = (i + 1) / total_chunks
        progress_bar.progress(progress)
        status_text.text(f"Tarjima qilinmoqda... {i+1}/{total_chunks} qism bajarildi.")
        
    return translated_text

# --- ASOSIY INTERFEYS ---
uploaded_file = st.file_uploader("Hujjatni yuklang (PDF yoki DOCX)", type=["pdf", "docx"])

if uploaded_file is not None:
    st.info("Fayl yuklandi. Kuting, matn ajratib olinmoqda...")
    
    # Fayl turiga qarab matnni o'qish
    if uploaded_file.name.endswith('.pdf'):
        raw_text = extract_text_from_pdf(uploaded_file)
    elif uploaded_file.name.endswith('.docx'):
        raw_text = extract_text_from_docx(uploaded_file)
        
    st.success(f"Matn ajratib olindi! Jami belgilar soni: {len(raw_text)}")
    
    if st.button("Tarjimani boshlash"):
        if not api_key:
            st.warning("Iltimos, chap paneldan API kalitingizni kiriting!")
        else:
            with st.spinner("Matn qismlarga bo'linmoqda va tarjima boshlanmoqda..."):
                text_chunks = chunk_text(raw_text)
                final_translation = translate_text(text_chunks, target_language, api_key)
                
                st.subheader("Tarjima natijasi:")
                st.text_area("Natija", final_translation, height=300)
                
                # Yuklab olish uchun tugma
                st.download_button(
                    label="Tarjimani .txt faylida yuklab olish",
                    data=final_translation,
                    file_name="tarjima_qilingan_kitob.txt",
                    mime="text/plain"
                )