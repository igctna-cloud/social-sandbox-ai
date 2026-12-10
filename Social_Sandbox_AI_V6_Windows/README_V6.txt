SOCIAL SANDBOX AI V6.0 - HUONG DAN CAI DAT (WINDOWS 10)

LUU Y:
- Phien ban nay dung mo hinh chay cuc bo qua Ollama.
- Khong can Gemini API key, OpenAI API key hay API key nha cung cap AI.
- Can tai mo hinh mot lan khi co Internet; sau do co the chay cuc bo.
- May 8GB RAM nen dong bot ung dung truoc khi chay AI. Neu may qua cham/bao thieu bo nho, dung model nho hon.

1) Cai Python 3.13 (neu chua co).
2) Mo Command Prompt tai thu muc chua app.py.
3) Tao moi truong va cai thu vien:

   py -3.13 -m venv .venv
   .venv\Scripts\activate
   python -m pip install --upgrade pip
   pip install -r requirements.txt

4) Cai Ollama cho Windows tu trang chinh thuc:
   https://ollama.com/download/windows

5) Mo Command Prompt va tai model:
   ollama pull qwen3:1.7b

6) Kiem tra model da co:
   ollama list

7) Chay ung dung:
   py -3.13 -m streamlit run app.py

8) Mo dia chi local hien trong CMD, thuong la:
   http://localhost:8501

NEU MAY CHAY QUA CHAM:
- Dong Chrome tab khong can thiet va cac ung dung nang.
- Dung model nho hon bang cach dat bien moi truong:
  set SOCIAL_SANDBOX_MODEL=qwen3:0.6b
  Sau do tai model:
  ollama pull qwen3:0.6b
- Khoi dong lai Streamlit.

KIEN TRUC:
- app.py: giao dien va dieu phoi.
- Ollama: chay mo hinh tren may.
- research_records.db: du lieu hoat dong SQLite duoc tao tu dong.

TRIEN KHAI CONG KHAI:
Streamlit Community Cloud khong the tu truy cap Ollama dang chay tren may em.
Muon cong khai website co AI, can mot may chu rieng chay Ollama va cau hinh ket noi an toan.
Khong mo cong Ollama ra Internet cong khai truc tiep.
