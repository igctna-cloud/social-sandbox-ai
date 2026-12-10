# -*- coding: utf-8 -*-
"""
SOCIAL SANDBOX AI V6.0
Independent local AI for information literacy education.
No Gemini/OpenAI API keys. Uses a locally running Ollama model.
"""
from __future__ import annotations

import os
import json
import sqlite3
from datetime import datetime
from pathlib import Path
from typing import Any

import requests
import pandas as pd
import streamlit as st

APP_DIR = Path(__file__).resolve().parent
DB_PATH = APP_DIR / "research_records.db"
OLLAMA_URL = os.getenv("OLLAMA_URL", "http://127.0.0.1:11434")
MODEL_NAME = os.getenv("SOCIAL_SANDBOX_MODEL", "qwen3:1.7b")
REQUEST_TIMEOUT = (5, 240)

st.set_page_config(
    page_title="Social Sandbox AI V6.0",
    page_icon="🛡️",
    layout="wide",
    initial_sidebar_state="expanded",
)

# ----------------------------- DESIGN ---------------------------------
st.markdown(
    """
    <style>
    @import url('https://fonts.googleapis.com/css2?family=Be+Vietnam+Pro:wght@400;500;600;700;800&display=swap');
    html, body, [class*="css"] { font-family: 'Be Vietnam Pro', sans-serif; }
    .stApp { background: linear-gradient(135deg, #06142e 0%, #09245a 55%, #071a3b 100%); }
    [data-testid="stSidebar"] { background: #06142e; border-right: 1px solid #244477; }
    [data-testid="stHeader"] { background: rgba(0,0,0,0); }
    h1,h2,h3,p,label,li,span { color: inherit; }
    .hero {
      padding: 1.35rem 1.5rem; border-radius: 18px;
      background: linear-gradient(120deg,#cadcfc,#eef5ff);
      color: #09245a; margin-bottom: 1rem;
      box-shadow: 0 8px 26px rgba(0,0,0,.18);
    }
    .hero h1,.hero p { color:#09245a !important; margin:0; }
    .panel {
      background:#eef5ff; color:#10264a; border:1px solid #cadcfc;
      border-radius:15px; padding:1rem 1.1rem; margin:.4rem 0;
    }
    .panel h3,.panel p,.panel li { color:#10264a !important; }
    .muted { color:#49617f !important; font-size:.9rem; }
    div.stButton > button {
      border-radius:10px; border:1px solid #9dbcf0;
      background:#cadcfc; color:#09245a; font-weight:700;
    }
    div.stButton > button:hover { background:#ffffff; color:#09245a; border-color:#ffffff; }
    [data-testid="stChatMessage"] {
      background:rgba(202,220,252,.10); border:1px solid rgba(202,220,252,.20);
      border-radius:14px;
    }
    .small-note { color:#c5d8f5; font-size:.82rem; }
    </style>
    """,
    unsafe_allow_html=True,
)

# ----------------------------- DATABASE -------------------------------
def db_connect():
    conn = sqlite3.connect(DB_PATH, check_same_thread=False)
    conn.execute("""
        CREATE TABLE IF NOT EXISTS records (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            created_at TEXT NOT NULL,
            activity TEXT NOT NULL,
            input_text TEXT,
            result TEXT,
            risk_score INTEGER,
            confidence TEXT
        )
    """)
    conn.commit()
    return conn

def save_record(activity: str, input_text: str, result: str,
                risk_score: int | None = None, confidence: str = "") -> None:
    try:
        with db_connect() as conn:
            conn.execute(
                "INSERT INTO records(created_at,activity,input_text,result,risk_score,confidence) VALUES(?,?,?,?,?,?)",
                (datetime.now().isoformat(timespec="seconds"), activity,
                 input_text[:6000], result[:12000],
                 risk_score, confidence[:100])
            )
            conn.commit()
    except Exception as exc:
        st.warning(f"Chưa lưu được dữ liệu nghiên cứu: {exc}")

def load_records() -> pd.DataFrame:
    with db_connect() as conn:
        return pd.read_sql_query("SELECT * FROM records ORDER BY id DESC", conn)

# ----------------------------- LOCAL MODEL ----------------------------
def ollama_status() -> tuple[bool, str]:
    try:
        response = requests.get(f"{OLLAMA_URL}/api/tags", timeout=4)
        response.raise_for_status()
        data = response.json()
        models = [m.get("name", "") for m in data.get("models", [])]
        match = any(m == MODEL_NAME or m.startswith(MODEL_NAME + ":") for m in models)
        if match:
            return True, f"Đã kết nối Ollama · {MODEL_NAME}"
        return False, f"Ollama đang chạy nhưng chưa thấy mô hình {MODEL_NAME}."
    except requests.RequestException:
        return False, "Chưa kết nối được Ollama trên máy này."

def local_ai(messages: list[dict[str, str]], temperature: float = 0.25,
             max_tokens: int = 450) -> str:
    """Send a prompt to the local Ollama runtime. No external API key."""
    payload: dict[str, Any] = {
        "model": MODEL_NAME,
        "messages": messages,
        "stream": False,
        "options": {
            "temperature": temperature,
            "num_ctx": 2048,
            "num_predict": max_tokens,
        },
        "keep_alive": "5m",
    }
    response = requests.post(
        f"{OLLAMA_URL}/api/chat", json=payload, timeout=REQUEST_TIMEOUT
    )
    response.raise_for_status()
    data = response.json()
    answer = data.get("message", {}).get("content", "").strip()
    if not answer:
        raise RuntimeError("Mô hình trả về nội dung trống.")
    return answer

# ----------------------------- ANALYSIS --------------------------------
RISK_CUES = {
    "Ngôn ngữ giật gân": [
        "sốc", "chấn động", "kinh hoàng", "không thể tin", "bí mật động trời",
        "gây bão", "cực sốc", "sự thật gây sốc"
    ],
    "Thúc giục chia sẻ": [
        "chia sẻ ngay", "gửi ngay", "lan truyền", "trước khi bị xóa",
        "đừng bỏ lỡ", "chuyển tiếp ngay", "phải gửi cho mọi người"
    ],
    "Nguồn tin chưa rõ": [
        "nghe nói", "một người bạn", "nguồn nội bộ", "người quen kể",
        "theo thông tin nhận được", "không rõ nguồn", "có người nói"
    ],
    "Khẳng định tuyệt đối": [
        "100%", "chắc chắn", "tất cả đều", "không bao giờ sai",
        "đã được chứng minh" , "ai cũng biết"
    ],
    "Gây sợ hãi hoặc áp lực": [
        "sẽ bị phạt", "nguy hiểm tính mạng", "nếu không làm ngay",
        "mất tài khoản", "bị đuổi học", "sẽ gặp họa"
    ],
    "Kêu gọi cung cấp dữ liệu nhạy cảm": [
        "mật khẩu", "mã otp", "mã xác thực", "số căn cước",
        "tài khoản ngân hàng", "thông tin đăng nhập"
    ],
}
TRUST_CUES = [
    "theo thông báo chính thức", "văn bản số", "ngày đăng", "tác giả",
    "đường dẫn nguồn", "cơ quan", "trích dẫn", "bản gốc"
]

def heuristic_analysis(text: str) -> dict[str, Any]:
    normalized = text.lower()
    found: dict[str, list[str]] = {}
    for category, words in RISK_CUES.items():
        hits = [w for w in words if w in normalized]
        if hits:
            found[category] = hits
    trust_hits = [w for w in TRUST_CUES if w in normalized]
    score = min(100, sum(min(2, len(v)) * 12 for v in found.values()))
    if not found:
        score = 8
    return {
        "score": score,
        "found": found,
        "trust_hits": trust_hits,
        "level": "Cần kiểm tra kỹ" if score >= 36 else ("Có một số điểm cần chú ý" if score >= 12 else "Chưa thấy nhiều dấu hiệu qua từ khóa"),
    }

ANALYSIS_SYSTEM = """Bạn là chuyên gia giáo dục năng lực thông tin số của Social Sandbox AI.
Nhiệm vụ: phân tích bài đăng tiếng Việt một cách thận trọng, giúp học sinh biết kiểm chứng.
Quy tắc bắt buộc:
- Không khẳng định thật/giả nếu chưa có bằng chứng độc lập.
- Phân biệt: nội dung được nêu, dấu hiệu đáng ngờ, điều chưa biết, cách kiểm chứng.
- Không bịa nguồn, đường dẫn, văn bản, số liệu hoặc trích dẫn.
- Nếu bài có yêu cầu mật khẩu/OTP/thông tin cá nhân, cảnh báo không cung cấp.
- Giải thích dễ hiểu, có cấu trúc và không phán xét người chia sẻ.
Trả lời bằng tiếng Việt."""

def analyze_post(text: str) -> tuple[str, dict[str, Any]]:
    cues = heuristic_analysis(text)
    prompt = f"""Hãy phân tích bài đăng sau cho học sinh trung học.

BÀI ĐĂNG:
{text}

KẾT QUẢ QUÉT DẤU HIỆU TỪ KHÓA (chỉ là tín hiệu sơ bộ, không phải bằng chứng):
{json.dumps(cues, ensure_ascii=False, indent=2)}

Trình bày theo mục:
1. Nội dung chính đang tuyên bố
2. Những điểm cần kiểm tra
3. Dấu hiệu đáng ngờ và giải thích (nếu có)
4. Bằng chứng hiện có và phần chưa đủ dữ liệu
5. Các bước kiểm chứng cụ thể
6. Kết luận thận trọng: chưa đủ căn cứ / có dấu hiệu đáng ngờ / có bằng chứng hỗ trợ / có bằng chứng mâu thuẫn.
Không tự tạo nguồn xác minh."""
    answer = local_ai([
        {"role": "system", "content": ANALYSIS_SYSTEM},
        {"role": "user", "content": prompt},
    ], temperature=0.15, max_tokens=650)
    return answer, cues

CHAT_SYSTEM = """Bạn là Social Sandbox AI, trợ lý chuyên biệt về xác thực thông tin số cho học sinh trung học.
Bạn chỉ tập trung vào: phân tích thông tin, tư duy phản biện, kiểm chứng nguồn, an toàn số và hội thoại giáo dục liên quan.
Hãy trò chuyện tự nhiên, nhớ ngữ cảnh trong các tin nhắn được cung cấp.
Không bịa sự kiện hoặc nguồn. Không kết luận thật/giả khi thiếu bằng chứng.
Khi người dùng hỏi chuyện ngoài phạm vi, lịch sự đưa cuộc trò chuyện về năng lực thông tin số.
Trả lời bằng tiếng Việt, dễ hiểu, không lên lớp."""

# ----------------------------- SIDEBAR ---------------------------------
with st.sidebar:
    st.markdown("## 🛡️ Social Sandbox AI")
    st.caption("Independent AI · V6.0")
    page = st.radio(
        "Điều hướng",
        [
            "🏠 Tổng quan",
            "🔎 Phân tích thông tin",
            "🧭 Phòng kiểm chứng",
            "💬 AI Chatbot & Mô phỏng",
            "🎯 Phản hồi thích ứng",
            "📊 Thống kê nghiên cứu",
        ],
        label_visibility="collapsed",
    )
    st.divider()
    connected, status_text = ollama_status()
    if connected:
        st.success(status_text)
    else:
        st.warning(status_text)
    st.caption(f"Mô hình: `{MODEL_NAME}`")
    st.caption("AI chạy cục bộ · Không cần API key")

def hero(title: str, subtitle: str):
    st.markdown(
        f'<div class="hero"><h1>{title}</h1><p>{subtitle}</p></div>',
        unsafe_allow_html=True,
    )

def need_model_notice():
    st.warning(
        "AI cục bộ chưa sẵn sàng. Hãy cài Ollama, tải mô hình và mở Ollama trước khi sử dụng tính năng AI. "
        "Các chức năng quét từ khóa vẫn có thể hoạt động, nhưng không thay thế phân tích bằng mô hình ngôn ngữ."
    )

# ----------------------------- PAGE 1 ----------------------------------
if page == "🏠 Tổng quan":
    hero("Social Sandbox AI V6.0", "Phòng thí nghiệm mô phỏng giúp học sinh rèn luyện năng lực xác thực thông tin số.")
    st.markdown(
        '<div class="panel"><h3>AI độc lập, chuyên biệt</h3>'
        '<p>V6.0 sử dụng mô hình ngôn ngữ chạy trên máy tính của người triển khai. '
        'Không gọi Gemini, OpenAI hoặc API key của nhà cung cấp AI.</p></div>',
        unsafe_allow_html=True,
    )
    c1, c2, c3 = st.columns(3)
    try:
        df = load_records()
        c1.metric("Hoạt động đã lưu", len(df))
        c2.metric("Lượt phân tích", int((df["activity"] == "analysis").sum()) if not df.empty else 0)
        c3.metric("Lượt hội thoại/mô phỏng", int(df["activity"].isin(["chat", "simulation"]).sum()) if not df.empty else 0)
    except Exception:
        c1.metric("Hoạt động đã lưu", 0)
        c2.metric("Lượt phân tích", 0)
        c3.metric("Lượt hội thoại/mô phỏng", 0)
    st.subheader("Sáu khu vực chính")
    descriptions = [
        ("1. Tổng quan", "Theo dõi hoạt động và giới thiệu hệ thống."),
        ("2. Phân tích thông tin", "Đọc bài đăng, nhận diện dấu hiệu và nêu cách kiểm chứng."),
        ("3. Phòng kiểm chứng", "Thực hành quy trình kiểm tra nguồn, tác giả, thời gian và bằng chứng."),
        ("4. AI Chatbot & Mô phỏng", "Hội thoại nhiều lượt và xử lý tình huống mô phỏng."),
        ("5. Phản hồi thích ứng", "Gợi ý bước tiếp theo theo câu trả lời của học sinh."),
        ("6. Thống kê nghiên cứu", "Xem và xuất dữ liệu hoạt động đã lưu."),
    ]
    cols = st.columns(2)
    for i, (name, desc) in enumerate(descriptions):
        with cols[i % 2]:
            st.markdown(f'<div class="panel"><h3>{name}</h3><p>{desc}</p></div>', unsafe_allow_html=True)
    st.info("Lưu ý nghiên cứu: điểm rủi ro từ khóa chỉ là chỉ báo sàng lọc, không phải xác suất tin giả.")

# ----------------------------- PAGE 2 ----------------------------------
elif page == "🔎 Phân tích thông tin":
    hero("Phân tích thông tin", "Đưa bài đăng vào để AI phân tích nội dung, dấu hiệu và cách kiểm chứng.")
    post = st.text_area("Nội dung bài đăng cần phân tích", height=210, placeholder="Dán nội dung bài đăng vào đây...")
    if st.button("🧠 Phân tích bằng AI", type="primary", use_container_width=True):
        if not post.strip():
            st.error("Em hãy nhập nội dung bài đăng trước.")
        elif not connected:
            cues = heuristic_analysis(post)
            st.warning("Chưa có mô hình AI. Đây chỉ là kết quả quét từ khóa sơ bộ.")
            st.write("Mức dấu hiệu:", cues["level"])
            st.write("Điểm chỉ báo:", cues["score"], "/100")
            if cues["found"]:
                for category, hits in cues["found"].items():
                    st.write(f"**{category}:** {', '.join(hits)}")
            else:
                st.write("Chưa phát hiện từ khóa trong bộ quy tắc hiện tại.")
        else:
            with st.spinner("AI đang đọc và phân tích bài đăng trên máy..."):
                try:
                    result, cues = analyze_post(post)
                    st.session_state["last_analysis"] = result
                    st.session_state["last_analysis_input"] = post
                    st.session_state["last_analysis_score"] = cues["score"]
                    save_record("analysis", post, result, cues["score"], cues["level"])
                except requests.RequestException as exc:
                    st.error(f"Không gọi được mô hình cục bộ: {exc}")
                except Exception as exc:
                    st.error(f"Phân tích chưa thành công: {exc}")
    if st.session_state.get("last_analysis"):
        st.markdown("### Kết quả phân tích")
        st.markdown(st.session_state["last_analysis"])
        st.caption("Kết quả do mô hình AI cục bộ tạo ra; cần kiểm tra nguồn độc lập trước khi sử dụng làm kết luận.")

# ----------------------------- PAGE 3 ----------------------------------
elif page == "🧭 Phòng kiểm chứng":
    hero("Phòng kiểm chứng", "Thực hành quy trình kiểm tra trước khi tin hoặc chia sẻ.")
    st.markdown(
        '<div class="panel"><h3>Quy trình 6 bước</h3><ol>'
        '<li>Đọc kỹ nội dung: bài viết đang khẳng định điều gì?</li>'
        '<li>Kiểm tra tác giả và đơn vị đăng tải.</li>'
        '<li>Kiểm tra ngày đăng và bối cảnh.</li>'
        '<li>Tìm thông báo hoặc tài liệu gốc.</li>'
        '<li>Đối chiếu với ít nhất một nguồn độc lập đáng tin cậy.</li>'
        '<li>Chỉ chia sẻ khi có đủ căn cứ; nếu chưa rõ, hãy tạm dừng.</li>'
        '</ol></div>',
        unsafe_allow_html=True,
    )
    st.subheader("Phiếu kiểm chứng")
    claim = st.text_area("Tuyên bố cần kiểm chứng", placeholder="Ví dụ: Trường sẽ cho học sinh nghỉ học ngày mai...")
    checks = {
        "Có tên tác giả hoặc đơn vị chịu trách nhiệm": st.checkbox("Có tên tác giả hoặc đơn vị chịu trách nhiệm"),
        "Có ngày đăng rõ ràng": st.checkbox("Có ngày đăng rõ ràng"),
        "Có liên kết đến thông báo/tài liệu gốc": st.checkbox("Có liên kết đến thông báo/tài liệu gốc"),
        "Có nguồn độc lập để đối chiếu": st.checkbox("Có nguồn độc lập để đối chiếu"),
        "Nội dung không yêu cầu cung cấp mật khẩu/OTP": st.checkbox("Nội dung không yêu cầu cung cấp mật khẩu/OTP"),
    }
    if st.button("Đánh giá phiếu kiểm chứng", use_container_width=True):
        count = sum(checks.values())
        st.session_state["checklist_result"] = (count, len(checks), claim)
    if "checklist_result" in st.session_state:
        count, total, saved_claim = st.session_state["checklist_result"]
        st.metric("Tiêu chí đã kiểm tra", f"{count}/{total}")
        if count == total:
            st.success("Đã hoàn thành các tiêu chí trong phiếu. Điều này chưa tự động chứng minh tuyên bố là thật.")
        else:
            st.warning("Còn tiêu chí chưa được kiểm tra. Em nên tiếp tục tìm nguồn và bằng chứng.")
        if saved_claim:
            if st.button("Lưu lượt kiểm chứng"):
                save_record("verification", saved_claim, f"Đã kiểm tra {count}/{total} tiêu chí.")
                st.success("Đã lưu lượt kiểm chứng.")

# ----------------------------- PAGE 4 ----------------------------------
elif page == "💬 AI Chatbot & Mô phỏng":
    hero("AI Chatbot & Mô phỏng", "Trò chuyện nhiều lượt với AI chuyên về xác thực thông tin số.")
    mode = st.radio("Chế độ", ["Chatbot kiểm chứng", "Mô phỏng tình huống"], horizontal=True)

    if mode == "Chatbot kiểm chứng":
        if "chat_history" not in st.session_state:
            st.session_state.chat_history = []

        for msg in st.session_state.chat_history:
            with st.chat_message(msg["role"]):
                st.markdown(msg["content"])

        prompt = st.chat_input("Hỏi AI về một bài đăng, nguồn tin hoặc cách kiểm chứng...")
        if prompt:
            st.session_state.chat_history.append({"role": "user", "content": prompt})
            with st.chat_message("user"):
                st.markdown(prompt)

            if not connected:
                reply = (
                    "Mình chưa kết nối được mô hình AI cục bộ. "
                    "Em hãy kiểm tra Ollama và mô hình đã được cài đặt."
                )
                with st.chat_message("assistant"):
                    st.warning(reply)
            else:
                messages = [{"role": "system", "content": CHAT_SYSTEM}]
                messages.extend(st.session_state.chat_history[-12:])
                with st.chat_message("assistant"):
                    with st.spinner("AI đang suy nghĩ..."):
                        try:
                            reply = local_ai(messages, temperature=0.45, max_tokens=450)
                            st.markdown(reply)
                        except Exception as exc:
                            reply = f"Mình chưa thể phản hồi do lỗi kết nối mô hình cục bộ: {exc}"
                            st.error(reply)

            st.session_state.chat_history.append({"role": "assistant", "content": reply})
            save_record("chat", prompt, reply)

        if st.button("Xóa lịch sử hội thoại"):
            st.session_state.chat_history = []
            st.rerun()

    else:
        scenarios = {
            "Tin đồn về lịch nghỉ học": (
                "Một ảnh chụp màn hình lan truyền trong nhóm lớp nói rằng ngày mai toàn trường nghỉ học. "
                "Ảnh không có ngày phát hành, tên người ký hoặc đường dẫn đến thông báo chính thức."
            ),
            "Thông báo học bổng chưa rõ nguồn": (
                "Một bài đăng nói có học bổng dành cho học sinh nhưng không nêu rõ đơn vị cấp, "
                "không dẫn đến trang chính thức và thông tin còn thiếu căn cứ."
            ),
            "Ưu đãi học tập không rõ đơn vị tổ chức": (
                "Một bài đăng nói học sinh có thể nhận tài liệu miễn phí qua một biểu mẫu. "
                "Bài viết không ghi rõ đơn vị tổ chức và không dẫn nguồn chính thức."
            ),
        }

        selected = st.selectbox("Chọn tình huống", list(scenarios.keys()))
        st.markdown(
            f'<div class="panel"><h3>Tình huống</h3><p>{scenarios[selected]}</p></div>',
            unsafe_allow_html=True,
        )

        # Mỗi tình huống có một lịch sử riêng trong phiên Streamlit.
        sim_key = f"simulation_history_{selected}"
        if sim_key not in st.session_state:
            st.session_state[sim_key] = []

        history = st.session_state[sim_key]
        st.caption("AI sẽ nhập vai một người đang tin và chia sẻ lại thông tin chưa được xác minh. "
                   "Đây là mô phỏng giáo dục; không sử dụng thông tin cá nhân thật.")

        if not history:
            st.info(
                "Bắt đầu tình huống: Một người bạn nhắn rằng: "
                f"“Mình vừa thấy thông tin này: {scenarios[selected]} "
                "Mình nghĩ có thể đúng đấy. Bạn thấy sao?”"
            )
        else:
            for item in history:
                with st.chat_message(item["role"]):
                    st.markdown(item["content"])

        student_reply = st.chat_input(
            "Em hãy trả lời nhân vật AI mô phỏng...",
            key=f"simulation_input_{selected}",
        )

        if student_reply:
            history.append({"role": "user", "content": student_reply})
            with st.chat_message("user"):
                st.markdown(student_reply)

            if not connected:
                reply = (
                    "Chưa kết nối được mô hình AI cục bộ nên lượt mô phỏng chưa thể tiếp tục. "
                    "Hãy kiểm tra trạng thái Ollama ở thanh bên."
                )
                with st.chat_message("assistant"):
                    st.warning(reply)
            else:
                recent_history = history[-12:]
                simulation_system = f"""
Bạn đang tham gia một bài mô phỏng giáo dục về xác thực thông tin số cho học sinh trung học.

TÌNH HUỐNG: {scenarios[selected]}

VAI DIỄN:
- Bạn đóng vai một người bạn đang tin rằng thông tin lan truyền có thể đúng.
- Bạn không phải người hướng dẫn ở giai đoạn hội thoại.
- Trả lời tự nhiên, ngắn gọn (2-4 câu), giống một cuộc trò chuyện giữa bạn bè.
- Có thể thể hiện sự băn khoăn hoặc đưa ra lý do đời thường, nhưng không bịa tên người,
  cơ quan, văn bản, đường dẫn, số liệu hay bằng chứng xác thực.
- Không yêu cầu mật khẩu, OTP, dữ liệu cá nhân, tiền hoặc hành động nguy hiểm.
- Không đưa ra hướng dẫn lừa đảo hoặc cách phát tán thông tin sai lệch.

QUY TẮC THÍCH ỨNG:
- Đọc toàn bộ lịch sử gần nhất và trả lời trực tiếp ý mới nhất của học sinh.
- Không lặp nguyên văn câu trả lời trước đó.
- Nếu học sinh nêu được cách kiểm chứng, hãy phản ứng với chính cách kiểm chứng đó.
- Nếu học sinh chỉ nói chưa chắc, hãy hỏi một câu cụ thể giúp cuộc trò chuyện tiến thêm.
- Nếu học sinh yêu cầu nguồn, hãy thừa nhận tình huống chưa cung cấp nguồn xác thực.
- Chưa chuyển sang chấm điểm hoặc giảng giải; hãy duy trì vai diễn.
- Mỗi lượt phải có nội dung mới, phù hợp với câu vừa nhận được.
Chỉ trả lời bằng tiếng Việt.
"""
                messages = [{"role": "system", "content": simulation_system}]
                messages.extend(
                    {
                        "role": "user" if item["role"] == "user" else "assistant",
                        "content": item["content"],
                    }
                    for item in recent_history
                )

                with st.chat_message("assistant"):
                    with st.spinner("Nhân vật mô phỏng đang phản hồi..."):
                        try:
                            reply = local_ai(messages, temperature=0.7, max_tokens=220)
                            st.markdown(reply)
                        except Exception as exc:
                            reply = f"Chưa tạo được lượt phản hồi: {exc}"
                            st.error(reply)

            history.append({"role": "assistant", "content": reply})
            st.session_state[sim_key] = history
            save_record("simulation", student_reply, reply)

        st.divider()
        c1, c2 = st.columns(2)
        with c1:
            if st.button("Kết thúc và nhận đánh giá", type="primary", use_container_width=True,
                         disabled=len(history) == 0):
                st.session_state[f"simulation_debrief_{selected}"] = True
        with c2:
            if st.button("Làm lại tình huống", use_container_width=True):
                st.session_state[sim_key] = []
                st.session_state.pop(f"simulation_debrief_{selected}", None)
                st.rerun()

        if st.session_state.get(f"simulation_debrief_{selected}", False):
            if not connected:
                need_model_notice()
            else:
                with st.spinner("AI đang tổng kết quá trình xử lý thông tin..."):
                    try:
                        transcript = "\n".join(
                            f"{'Học sinh' if item['role'] == 'user' else 'Nhân vật mô phỏng'}: {item['content']}"
                            for item in history
                        )
                        debrief_prompt = f"""
Dựa trên hội thoại mô phỏng sau, hãy đánh giá năng lực xác thực thông tin số của học sinh.
Không suy đoán đặc điểm cá nhân và không phán xét.

HỘI THOẠI:
{transcript}

Trình bày ngắn gọn theo 4 mục:
1. Điểm học sinh đã làm tốt.
2. Dấu hiệu hoặc rủi ro học sinh còn bỏ sót (nếu có).
3. Kỹ năng thể hiện được: kiểm tra nguồn, tác giả, thời gian, bằng chứng,
   đối chiếu nguồn độc lập, tạm dừng chia sẻ.
4. Một gợi ý cải thiện cụ thể cho lần sau.

Chỉ đánh giá dựa trên nội dung hội thoại. Không kết luận học sinh có năng lực
hay phẩm chất cố định. Trả lời bằng tiếng Việt dễ hiểu.
"""
                        debrief = local_ai(
                            [
                                {"role": "system", "content": CHAT_SYSTEM},
                                {"role": "user", "content": debrief_prompt},
                            ],
                            temperature=0.2,
                            max_tokens=450,
                        )
                        st.markdown("### Đánh giá sau mô phỏng")
                        st.markdown(debrief)
                        save_record("simulation_feedback", selected, debrief)
                    except Exception as exc:
                        st.error(f"Chưa tạo được đánh giá: {exc}")
# ----------------------------- PAGE 5 ----------------------------------
elif page == "🎯 Phản hồi thích ứng":
    hero("Phản hồi thích ứng", "AI đưa ra gợi ý học tập dựa trên cách em đánh giá một tình huống.")
    scenario_text = st.text_area(
        "Mô tả tình huống hoặc bài đăng",
        placeholder="Dán một đoạn thông tin em đang phân vân...",
        height=120,
    )
    student_decision = st.radio(
        "Em hiện nghiêng về lựa chọn nào?",
        ["Tin và chia sẻ", "Chưa tin, cần kiểm chứng", "Cho rằng thông tin sai", "Chưa biết phải làm gì"],
    )
    reason = st.text_area("Vì sao em chọn như vậy?", height=90)
    if st.button("Tạo phản hồi thích ứng", type="primary", use_container_width=True):
        if not scenario_text.strip():
            st.error("Em hãy nhập tình huống trước.")
        elif not connected:
            need_model_notice()
        else:
            adaptive_prompt = f"""Tình huống: {scenario_text}
Lựa chọn của học sinh: {student_decision}
Lý do: {reason}
Hãy tạo phản hồi thích ứng theo trình độ học sinh trung học:
1. Ghi nhận suy nghĩ của học sinh, không phán xét.
2. Xác định điều học sinh đã làm tốt và điều còn thiếu.
3. Đưa ra tối đa 3 bước kiểm chứng tiếp theo.
4. Kết thúc bằng một câu hỏi gợi mở.
Không kết luận thật/giả nếu chưa có bằng chứng."""
            with st.spinner("Đang tạo phản hồi..."):
                try:
                    feedback = local_ai([
                        {"role": "system", "content": CHAT_SYSTEM},
                        {"role": "user", "content": adaptive_prompt},
                    ], temperature=0.3, max_tokens=450)
                    st.session_state["adaptive_result"] = feedback
                    save_record("adaptive", scenario_text, feedback)
                except Exception as exc:
                    st.error(f"Chưa tạo được phản hồi: {exc}")
    if st.session_state.get("adaptive_result"):
        st.markdown("### Gợi ý dành cho em")
        st.markdown(st.session_state["adaptive_result"])

# ----------------------------- PAGE 6 ----------------------------------
elif page == "📊 Thống kê nghiên cứu":
    hero("Thống kê nghiên cứu", "Theo dõi dữ liệu hoạt động được lưu trên ứng dụng này.")
    df = load_records()
    if df.empty:
        st.info("Chưa có dữ liệu. Hãy thực hiện phân tích, kiểm chứng hoặc mô phỏng trước.")
    else:
        a, b, c = st.columns(3)
        a.metric("Tổng hoạt động", len(df))
        b.metric("Phân tích thông tin", int((df["activity"] == "analysis").sum()))
        c.metric("Hội thoại/mô phỏng", int(df["activity"].isin(["chat", "simulation"]).sum()))
        st.subheader("Hoạt động gần đây")
        view = df[["created_at", "activity", "input_text", "confidence"]].copy()
        view.columns = ["Thời gian", "Loại hoạt động", "Nội dung đầu vào", "Mức đánh giá"]
        st.dataframe(view, use_container_width=True, hide_index=True)
        csv = df.to_csv(index=False).encode("utf-8-sig")
        st.download_button(
            "⬇️ Tải dữ liệu nghiên cứu CSV",
            data=csv,
            file_name="social_sandbox_v6_records.csv",
            mime="text/csv",
            use_container_width=True,
        )
        st.caption("Dữ liệu được lưu trong research_records.db trên môi trường đang chạy ứng dụng.")
        if st.button("Xóa toàn bộ dữ liệu nghiên cứu", type="secondary"):
            with db_connect() as conn:
                conn.execute("DELETE FROM records")
                conn.commit()
            st.success("Đã xóa dữ liệu trong cơ sở dữ liệu cục bộ.")
            st.rerun()

st.markdown("---")
st.markdown(
    '<p class="small-note">Social Sandbox AI V6.0 · Công cụ giáo dục và nghiên cứu. '
    'Kết quả AI có thể sai; luôn đối chiếu nguồn độc lập trước khi đưa ra kết luận.</p>',
    unsafe_allow_html=True,
)
