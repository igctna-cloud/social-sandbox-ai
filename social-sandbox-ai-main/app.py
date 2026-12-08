import streamlit as st
import pandas as pd
import re
import math
import html
from collections import Counter, defaultdict
from datetime import datetime

# ============================================================
# SOCIAL SANDBOX AI - OFFLINE HYBRID ENGINE
# No Gemini, OpenAI, external AI API, or network inference.
# ============================================================

st.set_page_config(
    page_title="Social Sandbox AI",
    page_icon="🌐",
    layout="wide",
    initial_sidebar_state="expanded"
)

NAVY = "#00246B"
ICE = "#CADCFC"
WHITE = "#FFFFFF"
DARK = "#00143D"

# ------------------------- DESIGN ---------------------------

st.markdown("""
<style>
@import url('https://fonts.googleapis.com/css2?family=Be+Vietnam+Pro:wght@400;500;600;700;800;900&display=swap');
.stApp {
    background:
      radial-gradient(circle at 12% 18%, rgba(202,220,252,.16), transparent 25%),
      radial-gradient(circle at 88% 78%, rgba(202,220,252,.12), transparent 27%),
      linear-gradient(135deg,#00143D,#00246B,#00143D);
    font-family:'Be Vietnam Pro',sans-serif;
}
.main .block-container {max-width:1450px;padding:2rem 2.2rem 3rem;}
.stApp h1,.stApp h2,.stApp h3,.stApp h4,.stApp p,.stApp li,
.stApp label,.stApp .stMarkdown,.stApp .stCaption,
.stApp [data-testid="stMetricLabel"] {color:#FFFFFF;}
section[data-testid="stSidebar"] {background:linear-gradient(180deg,#CADCFC,#FFFFFF);}
section[data-testid="stSidebar"] * {color:#000000 !important;}
.main-title {font-size:36px;font-weight:900;color:#FFFFFF;letter-spacing:-1px;}
.main-subtitle {color:#CADCFC;font-size:12px;font-weight:700;letter-spacing:1px;margin-bottom:24px;}
.hero {background:linear-gradient(120deg,#FFFFFF,#CADCFC);padding:28px;border-radius:22px;margin-bottom:22px;box-shadow:0 10px 30px rgba(0,0,0,.2);}
.hero * {color:#00246B !important;}
.light-card {background:linear-gradient(145deg,#FFFFFF,#EDF4FF);border:1px solid #CADCFC;border-radius:17px;padding:20px;margin:10px 0;box-shadow:0 6px 20px rgba(0,0,0,.12);color:#000000;}
.light-card * {color:#000000 !important;}
.card-title {font-size:17px;font-weight:800;margin-bottom:8px;}
.section-title {color:#FFFFFF;font-size:24px;font-weight:850;margin:18px 0 12px;}
.stTextInput input,.stTextArea textarea,.stNumberInput input,
.stSelectbox div[data-baseweb="select"] {background:#FFFFFF !important;color:#000000 !important;border-radius:10px !important;}
.stTextArea textarea::placeholder,.stTextInput input::placeholder {color:#666666 !important;}
div[data-baseweb="popover"],div[data-baseweb="menu"] {background:#FFFFFF !important;}
div[data-baseweb="popover"] * {color:#000000 !important;}
.stButton button,.stDownloadButton button {background:linear-gradient(120deg,#CADCFC,#FFFFFF);color:#00246B !important;border:1px solid #CADCFC;border-radius:11px;font-weight:800;transition:.2s;}
.stButton button:hover,.stDownloadButton button:hover {transform:translateY(-2px);box-shadow:0 5px 18px rgba(202,220,252,.35);}
[data-testid="stMetric"] {background:linear-gradient(145deg,#FFFFFF,#EDF4FF);border-radius:15px;padding:16px;border:1px solid #CADCFC;}
[data-testid="stMetric"] * {color:#00246B !important;}
.stAlert {background:#FFFFFF !important;border-radius:12px;}
.stAlert * {color:#000000 !important;}
.stRadio label,.stCheckbox label {color:#FFFFFF !important;}
[data-testid="stDataFrame"] {background:#FFFFFF;border-radius:12px;}
hr {border-color:rgba(202,220,252,.4);}
.footer {text-align:center;color:#CADCFC;font-size:12px;padding:24px 0 8px;}
div[data-testid="stChatMessage"] {background:rgba(255,255,255,.08);border:1px solid rgba(202,220,252,.25);border-radius:14px;padding:8px;}
.small-note {font-size:12px;color:#CADCFC;}
</style>
""", unsafe_allow_html=True)


# ---------------------- SESSION STATE -----------------------

DEFAULTS = {
    "records": [],
    "analysis_count": 0,
    "verified_count": 0,
    "reflection_count": 0,
    "scenario_done": 0,
    "chat_history": [],
    "chat_memory": [],
    "sim_messages": [],
    "sim_topic": "",
    "sim_started": False,
    "sim_finished": False,
    "sim_report": None,
    "sim_turns": 0,
    "last_analysis": None,
    "last_feedback": None
}
for key, value in DEFAULTS.items():
    if key not in st.session_state:
        st.session_state[key] = value


# ---------------------- UI HELPERS --------------------------

def card(title, content):
    safe_title = html.escape(str(title))
    safe_content = html.escape(str(content)).replace("\n", "<br>")
    st.markdown(
        f'<div class="light-card"><div class="card-title">{safe_title}</div><div>{safe_content}</div></div>',
        unsafe_allow_html=True
    )


def save_record(content, score, activity):
    st.session_state.records.append({
        "Thời gian": datetime.now().strftime("%d/%m/%Y %H:%M"),
        "Nội dung": str(content)[:180],
        "Điểm dấu hiệu": score,
        "Hoạt động": activity
    })


# ============================================================
# 1. OFFLINE NLP + LIGHTWEIGHT MACHINE LEARNING
# ============================================================

def tokenize(text):
    """Vietnamese-friendly basic tokenizer; keeps words and numbers."""
    return re.findall(r"[a-zA-ZÀ-ỹ0-9_]+", str(text).lower())


# Small built-in training corpus. This is a starter dataset, not a
# scientifically validated or comprehensive Vietnamese language model.
TRAINING_DATA = {
    "greeting": [
        "xin chào", "chào bạn", "hello", "hi", "bạn ơi", "chào AI",
        "có ai ở đây không", "xin chào chatbot"
    ],
    "verify": [
        "làm sao kiểm chứng thông tin", "cách xác minh tin trên mạng",
        "kiểm tra thông tin như thế nào", "làm sao biết bài viết đúng",
        "cần kiểm tra nguồn và bằng chứng", "đối chiếu thông tin ở đâu",
        "cách nhận biết thông tin đáng tin cậy"
    ],
    "source": [
        "nguồn tin là gì", "làm sao biết nguồn đáng tin", "ai là tác giả",
        "kiểm tra trang đăng bài", "nguồn chính thức ở đâu",
        "bài viết không ghi nguồn", "tác giả của thông tin là ai"
    ],
    "misinformation": [
        "tin giả là gì", "thông tin sai lệch là gì", "deepfake là gì",
        "dấu hiệu của tin giả", "nhận diện tin sai sự thật",
        "bài đăng gây sốc có phải tin giả không",
        "thông tin chưa được xác minh"
    ],
    "sharing": [
        "có nên chia sẻ bài viết này không", "có nên đăng lại không",
        "bạn bè gửi tin này thì làm gì", "trước khi share cần làm gì",
        "có nên gửi thông tin cho mọi người", "chia sẻ thông tin chưa rõ nguồn"
    ],
    "privacy": [
        "có nên gửi mật khẩu không", "người lạ hỏi otp",
        "bảo vệ thông tin cá nhân", "không muốn cung cấp số điện thoại",
        "an toàn dữ liệu cá nhân", "có nên gửi địa chỉ cho người lạ"
    ],
    "emotion": [
        "bài viết làm tôi sợ", "thông tin khiến em lo lắng",
        "em đang hoang mang", "nội dung gây tức giận",
        "bài đăng làm em lo", "em không biết nên tin ai"
    ],
    "school": [
        "thông báo của trường có đúng không", "lịch học thay đổi",
        "tin về trường học", "thông tin trong nhóm lớp",
        "có người gửi thông báo học sinh"
    ],
    "thanks": [
        "cảm ơn", "cảm ơn bạn", "thanks", "rất hữu ích",
        "mình hiểu rồi", "em hiểu rồi"
    ],
    "about": [
        "bạn là ai", "bạn làm được gì", "social sandbox là gì",
        "giới thiệu về bạn", "chatbot hoạt động thế nào",
        "bạn có dùng internet không"
    ]
}

INTENT_RESPONSES = {
    "greeting": [
        "Chào em! Mình là Social Sandbox AI, chatbot nội bộ hỗ trợ học sinh rèn luyện năng lực xác thực thông tin số. Em muốn tìm hiểu điều gì?",
        "Xin chào! Em có thể hỏi mình về tin giả, nguồn tin, kiểm chứng và an toàn thông tin."
    ],
    "verify": [
        "Em có thể áp dụng quy trình 5 bước: (1) xác định nguồn đăng, (2) kiểm tra tác giả hoặc đơn vị chịu trách nhiệm, (3) tìm bằng chứng gốc, (4) đối chiếu với nguồn độc lập, (5) đánh giá lại trước khi chia sẻ. Em đang muốn kiểm chứng loại thông tin nào?",
        "Đừng chỉ dựa vào tiêu đề hoặc lượt chia sẻ. Hãy tìm bài đăng gốc, thời điểm đăng, bằng chứng và ít nhất một nguồn độc lập để đối chiếu."
    ],
    "source": [
        "Một nguồn đáng tin thường công khai đơn vị chịu trách nhiệm, tác giả, thời điểm đăng và bằng chứng. Em cũng nên kiểm tra xem nguồn đó có liên quan trực tiếp đến sự việc hay chỉ đang thuật lại lời người khác.",
        "Hãy truy ngược về nguồn đầu tiên thay vì chỉ đọc các bài đăng chia sẻ lại. Nếu không tìm thấy nguồn gốc, hãy ghi nhận rằng thông tin vẫn chưa được xác minh."
    ],
    "misinformation": [
        "Thông tin sai lệch là nội dung không chính xác hoặc gây hiểu lầm. Một số dấu hiệu cần chú ý gồm tiêu đề giật gân, nguồn mơ hồ, thiếu bằng chứng, hình ảnh thiếu bối cảnh và lời thúc giục chia sẻ. Tuy nhiên, chỉ có dấu hiệu nghi vấn chưa đủ để kết luận một bài viết là tin giả.",
        "Tin giả có thể bắt chước cách trình bày của tin thật. Vì vậy, cần xem xét nguồn gốc và bằng chứng thay vì chỉ đánh giá qua cách viết."
    ],
    "sharing": [
        "Trước khi chia sẻ, em nên kiểm tra nguồn, ngày đăng, bằng chứng và đối chiếu với nguồn độc lập. Nếu chưa đủ căn cứ, lựa chọn an toàn là chưa chia sẻ và không biến suy đoán thành sự thật.",
        "Em có thể tạm dừng, tìm nguồn gốc và kiểm tra bối cảnh. Việc một bài đăng được nhiều người chia sẻ không tự chứng minh nội dung đó chính xác."
    ],
    "privacy": [
        "Không cung cấp mật khẩu, mã OTP, thông tin đăng nhập, địa chỉ nhà hoặc dữ liệu riêng tư cho người lạ hay trong một cuộc trò chuyện mô phỏng. Nếu ai đó yêu cầu những thông tin này, hãy dừng trao đổi và báo cho người lớn đáng tin cậy.",
        "Chatbot này không cần thông tin cá nhân để hỗ trợ em. Hãy chỉ nhập nội dung giả lập hoặc câu hỏi học tập."
    ],
    "emotion": [
        "Khi một bài đăng làm em lo lắng hoặc tức giận, em có thể tạm dừng trước khi phản hồi. Cảm xúc mạnh đôi khi khiến chúng ta đánh giá thông tin vội vàng. Hãy quay lại kiểm tra nguồn và bằng chứng khi bình tĩnh hơn.",
        "Em không cần quyết định ngay. Hãy phân biệt điều bài viết khẳng định với điều đã có bằng chứng xác nhận."
    ],
    "school": [
        "Với thông báo liên quan đến trường học, hãy tìm kênh thông tin chính thức của nhà trường hoặc hỏi giáo viên phụ trách. Đừng chỉ dựa vào ảnh chụp màn hình hoặc tin nhắn được chuyển tiếp.",
        "Em nên kiểm tra thông báo trên kênh chính thức của trường và xác nhận thời gian, người ban hành, nội dung. Không tự suy luận từ một tin nhắn chưa rõ nguồn."
    ],
    "thanks": [
        "Không có gì! Hãy tiếp tục đặt câu hỏi và kiểm tra bằng chứng trước khi tin hoặc chia sẻ nhé.",
        "Rất vui vì phần giải thích hữu ích. Tư duy phản biện bắt đầu từ việc biết đặt câu hỏi."
    ],
    "about": [
        "Mình là chatbot nội bộ của Social Sandbox AI. Mình dùng bộ dữ liệu mẫu, bộ phân loại ý định NLP, bộ quy tắc an toàn và bộ nhớ hội thoại trong phiên. Mình không kết nối Gemini, ChatGPT hay dịch vụ AI bên ngoài.",
        "Mình được thiết kế để hỗ trợ học sinh học về xác thực thông tin số. Mình không truy cập Internet và không tự xác minh sự kiện ngoài đời thực."
    ]
}

# Training the built-in Multinomial Naive Bayes classifier.
VOCAB = set()
WORD_COUNTS = defaultdict(Counter)
CLASS_COUNTS = Counter()
TOTAL_WORDS = Counter()

for intent, examples in TRAINING_DATA.items():
    for example in examples:
        tokens = tokenize(example)
        CLASS_COUNTS[intent] += 1
        for token in tokens:
            VOCAB.add(token)
            WORD_COUNTS[intent][token] += 1
            TOTAL_WORDS[intent] += 1


def classify_intent(text):
    tokens = tokenize(text)
    if not tokens:
        return "fallback", 0.0

    total_examples = sum(CLASS_COUNTS.values())
    scores = {}
    vocab_size = max(len(VOCAB), 1)

    for intent, count in CLASS_COUNTS.items():
        score = math.log((count + 1) / (total_examples + len(CLASS_COUNTS)))
        denominator = TOTAL_WORDS[intent] + vocab_size
        for token in tokens:
            score += math.log((WORD_COUNTS[intent][token] + 1) / denominator)
        scores[intent] = score

    ranked = sorted(scores.items(), key=lambda item: item[1], reverse=True)
    best_intent, best_score = ranked[0]
    # A margin check reduces confident-looking guesses for unrelated text.
    if len(ranked) > 1:
        margin = best_score - ranked[1][1]
    else:
        margin = 0
    confidence = 1 / (1 + math.exp(-max(min(margin, 20), -20)))
    if confidence < 0.53:
        return "fallback", confidence
    return best_intent, confidence


def detect_signals(content):
    groups = {
        "Ngôn ngữ giật gân": ["sốc", "kinh hoàng", "chấn động", "không thể tin", "bí mật động trời"],
        "Thúc giục chia sẻ": ["chia sẻ ngay", "share ngay", "gửi cho mọi người", "đừng bỏ lỡ"],
        "Nguồn không rõ ràng": ["nghe nói", "người ta bảo", "theo nguồn tin", "có người nói"],
        "Khẳng định tuyệt đối": ["100% đúng", "chắc chắn", "không bao giờ sai", "tất cả đều"],
        "Tạo áp lực và sợ hãi": ["nguy hiểm", "khẩn cấp", "cảnh báo ngay", "nếu không sẽ"]
    }
    found = []
    lowered = str(content).lower()
    for category, keywords in groups.items():
        matches = [word for word in keywords if word in lowered]
        if matches:
            found.append({"category": category, "keywords": matches})
    score = min(len(found) * 20, 100)
    return score, found


def risk_label(score):
    if score >= 60:
        return "Nhiều dấu hiệu cần kiểm tra", "#D62828"
    if score >= 20:
        return "Có dấu hiệu cần chú ý", "#B77900"
    return "Ít dấu hiệu theo bộ lọc từ khóa", "#16834A"


def offline_chat_reply(user_text):
    """Internal response pipeline: intent classifier + context + rules + response templates."""
    text = user_text.strip()
    lowered = text.lower()
    intent, confidence = classify_intent(text)

    # Context-aware follow-up rules.
    if any(x in lowered for x in ["nói rõ hơn", "giải thích thêm", "ví dụ", "cụ thể hơn"]):
        previous = st.session_state.chat_memory[-1]["intent"] if st.session_state.chat_memory else ""
        if previous == "verify":
            return ("Ví dụ: nếu em thấy một thông báo được chuyển tiếp, hãy tìm thông báo gốc trên kênh chính thức, "
                    "kiểm tra ngày đăng và người ban hành, rồi đối chiếu với một nguồn độc lập.")
        if previous == "source":
            return ("Ví dụ: một ảnh chụp màn hình không ghi tác giả hoặc ngày đăng chưa đủ để xác định nguồn. "
                    "Em cần tìm trang đăng ban đầu và kiểm tra đơn vị chịu trách nhiệm.")
        if previous == "misinformation":
            return ("Ví dụ: tiêu đề viết 'mọi người phải chia sẻ ngay' là dấu hiệu tạo áp lực. "
                    "Nó đáng để kiểm tra, nhưng chưa tự chứng minh nội dung sai.")
        return "Em có thể gửi một ví dụ hư cấu hoặc mô tả câu hỏi cụ thể hơn; mình sẽ phân tích theo từng bước."

    # Personal-data guard.
    if re.search(r"\b\d{8,}\b", text) or any(word in lowered for word in ["mật khẩu của tôi", "otp của tôi", "địa chỉ nhà tôi"]):
        return "Em không cần gửi thông tin cá nhân, mật khẩu hoặc mã OTP ở đây. Hãy xóa những dữ liệu riêng tư khỏi nội dung và chỉ gửi ví dụ giả lập nhé."

    if intent == "fallback":
        return ("Mình chưa hiểu thật chắc ý em. Mình hiện tập trung vào năng lực số, tin giả, nguồn tin, "
                "kiểm chứng thông tin và an toàn dữ liệu. Em thử diễn đạt lại bằng một câu cụ thể hơn nhé.")
    answers = INTENT_RESPONSES.get(intent, INTENT_RESPONSES["about"])
    answer = answers[len(st.session_state.chat_history) % len(answers)]
    st.session_state.chat_memory.append({"intent": intent, "user": text})
    st.session_state.chat_memory = st.session_state.chat_memory[-10:]
    return answer


# ============================================================
# 2. ADAPTIVE FICTIONAL SCENARIO ENGINE (OFFLINE)
# ============================================================

SCENARIOS = {
    "Thông báo trường học hư cấu chưa xác minh":
        "Một tài khoản học sinh hư cấu đăng thông báo rằng lịch sinh hoạt của một câu lạc bộ sẽ thay đổi, nhưng không đính kèm thông báo gốc.",
    "Bài đăng ưu đãi hư cấu":
        "Một bài đăng hư cấu giới thiệu ưu đãi rất hấp dẫn nhưng không nêu rõ đơn vị tổ chức hoặc điều kiện áp dụng.",
    "Tin đồn hư cấu trên mạng":
        "Một bài đăng hư cấu thuật lại lời đồn không có nguồn độc lập hoặc bằng chứng đi kèm.",
    "Hình ảnh hư cấu thiếu bối cảnh":
        "Một bài đăng hư cấu sử dụng hình ảnh không có thông tin về thời gian, địa điểm và nguồn gốc."
}


def start_simulation(topic):
    openings = {
        "Thông báo trường học hư cấu chưa xác minh":
            "Mình vừa thấy một bài đăng nói lịch sinh hoạt của câu lạc bộ tuần tới sẽ thay đổi. Bài đăng chưa kèm thông báo gốc, nhưng vài tài khoản đã chia sẻ lại. Theo bạn, mình có nên tin ngay không?",
        "Bài đăng ưu đãi hư cấu":
            "Mình thấy một bài đăng giới thiệu ưu đãi rất hấp dẫn. Bài viết không ghi rõ đơn vị tổ chức, nhưng bình luận có vẻ rất hào hứng. Bạn nghĩ thông tin này có đáng tin không?",
        "Tin đồn hư cấu trên mạng":
            "Có một bài đăng đang thuật lại lời đồn trong một cộng đồng hoàn toàn hư cấu. Bài viết không đưa bằng chứng, nhưng có nhiều lượt bình luận. Bạn sẽ đánh giá thế nào?",
        "Hình ảnh hư cấu thiếu bối cảnh":
            "Mình thấy một hình ảnh được chia sẻ với lời chú thích rằng nó vừa được chụp gần đây. Bài đăng không ghi thời gian, địa điểm hay nguồn ảnh. Bạn nghĩ cần làm rõ điều gì?"
    }
    st.session_state.sim_topic = topic
    st.session_state.sim_messages = [{"role": "assistant", "content": openings[topic]}]
    st.session_state.sim_started = True
    st.session_state.sim_finished = False
    st.session_state.sim_report = None
    st.session_state.sim_turns = 0


def simulation_reply(student_text):
    """Bounded offline dialogue; never asks the student to share anything externally."""
    text = student_text.lower()
    if any(k in text for k in ["nguồn", "bằng chứng", "ai đăng", "tác giả", "thông báo gốc"]):
        answer = ("Mình chưa thấy bài đăng gốc hoặc tài liệu đi kèm. Mình chỉ đọc được nội dung đang được chia sẻ lại, "
                  "nên chưa thể chỉ ra ai chịu trách nhiệm về thông tin này. Bạn nghĩ còn cần biết điều gì?")
    elif any(k in text for k in ["kiểm tra", "xác minh", "đối chiếu", "chính thức", "nguồn độc lập"]):
        answer = ("Mình chưa đối chiếu với nguồn độc lập nào. Có lẽ mình đang dựa quá nhiều vào nội dung được chuyển tiếp. "
                  "Bạn sẽ ưu tiên kiểm tra yếu tố nào trước?")
    elif any(k in text for k in ["không tin", "chưa tin", "không chia sẻ", "chưa chia sẻ", "nghi ngờ"]):
        answer = ("Đó là một lựa chọn thận trọng. Mình vẫn tò mò: dấu hiệu cụ thể nào khiến bạn chưa muốn tin nội dung này?")
    elif any(k in text for k in ["nhiều người", "đám đông", "bình luận", "lượt chia sẻ"]):
        answer = ("Đúng là có nhiều người đang nhắc đến, nhưng số lượt tương tác không cho mình biết thông tin có bằng chứng hay không. "
                  "Bạn nghĩ mức độ phổ biến có đủ để xác nhận nội dung không?")
    else:
        answer = ("Mình chưa có thêm bằng chứng ngoài nội dung bài đăng. Bạn có thể nêu câu hỏi mà bạn muốn người đăng phải trả lời "
                  "trước khi đánh giá thông tin này không?")
    st.session_state.sim_messages.append({"role": "user", "content": student_text})
    st.session_state.sim_messages.append({"role": "assistant", "content": answer})
    st.session_state.sim_turns += 1
    if st.session_state.sim_turns >= 6:
        st.session_state.sim_finished = True


def evaluate_simulation():
    transcript = " ".join(m["content"].lower() for m in st.session_state.sim_messages if m["role"] == "user")
    criteria = {
        "Nhận diện dấu hiệu đáng ngờ": ["nghi", "đáng ngờ", "chưa rõ", "thiếu", "không đủ"],
        "Đặt câu hỏi về nguồn": ["nguồn", "ai đăng", "tác giả", "bài gốc", "đơn vị"],
        "Yêu cầu bằng chứng": ["bằng chứng", "đối chiếu", "xác minh", "kiểm tra", "thông báo gốc"],
        "Nhận diện áp lực đám đông": ["nhiều người", "lượt chia sẻ", "bình luận", "đám đông", "phổ biến"],
        "Quyết định thận trọng": ["không chia sẻ", "chưa chia sẻ", "chưa tin", "chờ", "xác nhận"]
    }
    lines = []
    total = 0
    for name, words in criteria.items():
        hits = [w for w in words if w in transcript]
        score = min(4, len(hits) + (1 if len(hits) >= 2 else 0))
        total += score
        evidence = ", ".join(hits) if hits else "Chưa thể hiện rõ trong câu trả lời"
        lines.append(f"- **{name}: {score}/4** — Dấu hiệu ghi nhận: {evidence}.")
    if total <= 5:
        level = "Cần rèn luyện thêm"
    elif total <= 10:
        level = "Đang hình thành"
    elif total <= 15:
        level = "Khá tốt"
    else:
        level = "Rất tốt"
    report = (
        f"**ĐIỂM TỔNG: {total}/20**\n\n**MỨC ĐỘ: {level}**\n\n"
        "**ĐÁNH GIÁ TỪNG TIÊU CHÍ**\n" + "\n".join(lines) +
        "\n\n**GỢI Ý LUYỆN TẬP**\n"
        "- Tập truy ngược về bài đăng hoặc tài liệu gốc.\n"
        "- Phân biệt mức độ phổ biến với bằng chứng xác thực.\n"
        "- Nêu rõ điều gì đã biết, điều gì chưa biết và điều gì cần kiểm tra.\n\n"
        "**LƯU Ý KHOA HỌC:** Đây là phản hồi thử nghiệm dựa trên từ khóa trong một phiên hội thoại, "
        "không phải thang đo đã chuẩn hóa và không đại diện cho năng lực cố định của học sinh."
    )
    st.session_state.sim_report = report
    st.session_state.sim_finished = True
    st.session_state.scenario_done += 1
    save_record("Mô phỏng: " + st.session_state.sim_topic, "", "Mô phỏng hội thoại nội bộ")


# ============================================================
# 3. SIDEBAR - SIX MAIN SECTIONS
# ============================================================

with st.sidebar:
    st.markdown("""
    <div style="text-align:center;padding:18px 5px;">
      <div style="font-size:42px;">🌐</div>
      <div style="font-size:22px;font-weight:900;">SOCIAL SANDBOX</div>
      <div style="font-size:11px;font-weight:700;">OFFLINE DIGITAL LEARNING AI</div>
    </div>
    """, unsafe_allow_html=True)
    st.divider()
    page = st.radio(
        "ĐIỀU HƯỚNG",
        [
            "🏠 Tổng quan",
            "🔍 Phân tích thông tin",
            "🛡️ Phòng kiểm chứng",
            "🤖 AI Chatbot & Mô phỏng",
            "🧠 Phản hồi thích ứng",
            "📊 Thống kê nghiên cứu"
        ]
    )
    st.divider()
    st.markdown("### 🎓 Đối tượng sử dụng")
    st.caption("Học sinh trung học")
    st.markdown("### 🎯 Mục tiêu")
    st.caption("Phát triển năng lực số, tư duy phản biện và kỹ năng xác thực thông tin.")
    st.divider()
    st.caption("SOCIAL SANDBOX AI • OFFLINE ENGINE V3.0")


# --------------------------- HEADER -------------------------

st.markdown("""
<div class="main-title">SOCIAL SANDBOX AI</div>
<div class="main-subtitle">DIGITAL LITERACY • CRITICAL THINKING • RESPONSIBLE SHARING</div>
""", unsafe_allow_html=True)


# ============================================================
# PAGE 1 - OVERVIEW
# ============================================================

if page == "🏠 Tổng quan":
    st.markdown("""
    <div class="hero">
      <div style="font-size:13px;font-weight:800;">DIGITAL LITERACY LAB</div>
      <h1>Học cách kiểm chứng trước khi chia sẻ</h1>
      <p>Môi trường học tập mô phỏng giúp học sinh nhận diện dấu hiệu bất thường,
      đánh giá nguồn tin và hình thành thói quen sử dụng thông tin có trách nhiệm.</p>
    </div>
    """, unsafe_allow_html=True)

    st.markdown('<div class="section-title">📌 Tổng quan hoạt động</div>', unsafe_allow_html=True)
    cols = st.columns(4)
    metrics = [
        ("Lượt phân tích", st.session_state.analysis_count),
        ("Lượt kiểm chứng", st.session_state.verified_count),
        ("Lượt phản hồi", st.session_state.reflection_count),
        ("Kịch bản hoàn thành", st.session_state.scenario_done)
    ]
    for col, (label, value) in zip(cols, metrics):
        with col:
            st.metric(label, value)

    st.markdown('<div class="section-title">🧩 Các thành phần AI nội bộ</div>', unsafe_allow_html=True)
    c1, c2 = st.columns(2)
    with c1:
        card("NLP Engine", "Tách từ cơ bản và nhận diện ý định câu hỏi tiếng Việt.")
        card("Machine Learning nhẹ", "Bộ phân loại Naive Bayes được huấn luyện từ tập ví dụ tích hợp trong mã nguồn.")
    with c2:
        card("Conversation Memory", "Lưu một phần lịch sử hội thoại trong phiên Streamlit để hiểu câu hỏi tiếp nối.")
        card("Response Engine", "Kết hợp ý định, ngữ cảnh và quy tắc an toàn để tạo phản hồi.")
    st.info("AI hiện chạy hoàn toàn nội bộ bằng Python. Không cần API key và không gửi nội dung trò chuyện đến nhà cung cấp AI bên ngoài.")


# ============================================================
# PAGE 2 - INFORMATION ANALYSIS
# ============================================================

elif page == "🔍 Phân tích thông tin":
    st.markdown('<div class="section-title">🔍 Phân tích thông tin bằng AI nội bộ</div>', unsafe_allow_html=True)
    card("Hướng dẫn", "Nhập bài viết hoặc thông báo. Hệ thống sẽ tìm dấu hiệu ngôn ngữ và đưa ra gợi ý kiểm chứng. Đây không phải công cụ xác minh sự thật tự động.")
    content = st.text_area("NỘI DUNG CẦN PHÂN TÍCH", height=220, placeholder="Dán nội dung giả lập hoặc bài viết cần xem xét...")
    if st.button("🚀 BẮT ĐẦU PHÂN TÍCH", use_container_width=True):
        if len(content.strip()) < 10:
            st.warning("Vui lòng nhập nội dung dài hơn 10 ký tự.")
        else:
            st.session_state.analysis_count += 1
            score, detected = detect_signals(content)
            label, color = risk_label(score)
            st.session_state.last_analysis = {"content": content, "score": score, "detected": detected}
            st.markdown(f"""
            <div class="light-card">
              <div class="card-title">Điểm dấu hiệu theo bộ lọc từ khóa</div>
              <div style="font-size:38px;font-weight:900;color:{color};">{score}/100</div>
              <b style="color:{color};">{label}</b>
              <p style="color:#000">Đây là chỉ số heuristic, không phải xác suất nội dung sai lệch.</p>
            </div>
            """, unsafe_allow_html=True)
            if detected:
                st.markdown("### Các dấu hiệu phát hiện được")
                for item in detected:
                    card(item["category"], "Từ khóa liên quan: " + ", ".join(item["keywords"]))
            else:
                st.info("Không phát hiện từ khóa thuộc các nhóm đã thiết lập. Điều này không chứng minh nội dung chính xác.")
            intent, confidence = classify_intent(content)
            card("Nhận diện chủ đề bằng NLP", f"Nhóm gần nhất: {intent} · Độ tin cậy tương đối của bộ phân loại: {confidence:.2f}")
            st.markdown("### Gợi ý kiểm chứng")
            st.write("1. Tìm nguồn đăng tải ban đầu.")
            st.write("2. Kiểm tra tác giả, đơn vị và thời điểm.")
            st.write("3. Tìm tài liệu hoặc bằng chứng gốc.")
            st.write("4. Đối chiếu với nguồn độc lập.")
            st.write("5. Chưa chia sẻ nếu chưa đủ căn cứ.")
            save_record(content, score, "Phân tích thông tin nội bộ")


# ============================================================
# PAGE 3 - VERIFICATION ROOM
# ============================================================

elif page == "🛡️ Phòng kiểm chứng":
    st.markdown('<div class="section-title">🛡️ Phòng kiểm chứng thông tin</div>', unsafe_allow_html=True)
    card("Nhiệm vụ học tập", "Thực hiện quy trình 5 bước trước khi tin tưởng hoặc chia sẻ thông tin trên môi trường số.")
    steps = [
        "Xác định nguồn đăng tải thông tin.",
        "Kiểm tra tác giả hoặc đơn vị chịu trách nhiệm.",
        "Tìm bằng chứng và dữ liệu hỗ trợ.",
        "Đối chiếu với nguồn độc lập, đáng tin cậy.",
        "Đánh giá lại trước khi chia sẻ."
    ]
    checked = [st.checkbox(step, key=f"verify_{i}") for i, step in enumerate(steps)]
    progress = sum(checked) / 5
    st.progress(progress)
    st.write(f"Tiến độ: {sum(checked)}/5 bước")
    if st.button("✅ HOÀN THÀNH KIỂM CHỨNG", use_container_width=True):
        if all(checked):
            st.session_state.verified_count += 1
            st.success("Em đã hoàn thành quy trình kiểm chứng.")
            card("Kết luận", "Hãy lưu lại bằng chứng và chỉ chia sẻ thông tin khi có căn cứ phù hợp.")
            save_record("Hoàn thành quy trình 5 bước", "", "Phòng kiểm chứng")
        else:
            st.warning("Em hãy hoàn thành các bước còn lại.")


# ============================================================
# PAGE 4 - INTERNAL CHATBOT + SIMULATION
# ============================================================

elif page == "🤖 AI Chatbot & Mô phỏng":
    st.markdown('<div class="section-title">🤖 Social Sandbox AI – Chatbot nội bộ</div>', unsafe_allow_html=True)
    st.caption("Hybrid AI • NLP + Naive Bayes + Conversation Memory + Rule-based Response")
    tab_chat, tab_sim = st.tabs(["💬 Trò chuyện với AI", "🎭 Mô phỏng mạng xã hội"])

    with tab_chat:
        card("Xin chào!", "Mình là chatbot nội bộ của Social Sandbox. Em có thể hỏi về tin giả, nguồn tin, kiểm chứng thông tin, chia sẻ có trách nhiệm và an toàn dữ liệu.")
        for message in st.session_state.chat_history:
            with st.chat_message(message["role"]):
                st.write(message["content"])
        user_prompt = st.chat_input("Nhập câu hỏi cho Social Sandbox AI...")
        if user_prompt:
            if len(user_prompt.strip()) > 1000:
                st.warning("Em hãy rút gọn câu hỏi dưới 1.000 ký tự.")
            else:
                st.session_state.chat_history.append({"role": "user", "content": user_prompt.strip()})
                with st.spinner("AI nội bộ đang phân tích câu hỏi..."):
                    answer = offline_chat_reply(user_prompt.strip())
                st.session_state.chat_history.append({"role": "assistant", "content": answer})
                st.rerun()

        col_a, col_b = st.columns(2)
        with col_a:
            if st.button("🧹 Xóa hội thoại", use_container_width=True):
                st.session_state.chat_history = []
                st.session_state.chat_memory = []
                st.rerun()
        with col_b:
            if st.button("📥 Tải hội thoại", use_container_width=True):
                transcript = "\n\n".join(
                    ("Học sinh: " if m["role"] == "user" else "Social Sandbox AI: ") + m["content"]
                    for m in st.session_state.chat_history
                )
                st.download_button("Tải tệp TXT", transcript, "social_sandbox_chat.txt", mime="text/plain", use_container_width=True)

        with st.expander("AI nội bộ hoạt động như thế nào?"):
            st.write("- NLP: tách từ tiếng Việt ở mức cơ bản.")
            st.write("- Machine Learning: phân loại ý định bằng Multinomial Naive Bayes.")
            st.write("- Memory: lưu ý định và lịch sử gần đây trong phiên.")
            st.write("- Response: chọn phản hồi theo ý định và ngữ cảnh.")
            st.caption("Phiên bản này không tự học trọng số từ từng cuộc trò chuyện; muốn huấn luyện tốt hơn cần bổ sung và kiểm thử tập dữ liệu có gán nhãn.")

    with tab_sim:
        card("Trải nghiệm mô phỏng", "Em sẽ trao đổi với một nhân vật hư cấu trong tình huống thông tin chưa được xác minh. Tình huống chỉ phục vụ học tập, không liên quan đến người hoặc tổ chức có thật.")
        st.warning("Không nhập họ tên, số điện thoại, địa chỉ, mật khẩu, OTP hoặc dữ liệu riêng tư.")
        if not st.session_state.sim_started:
            selected_topic = st.selectbox("CHỌN CHỦ ĐỀ MÔ PHỎNG", list(SCENARIOS.keys()))
            st.caption(SCENARIOS[selected_topic])
            if st.button("🚀 BẮT ĐẦU MÔ PHỎNG", use_container_width=True):
                start_simulation(selected_topic)
                st.rerun()
        else:
            st.caption(f"Chủ đề: {st.session_state.sim_topic} · Lượt học sinh: {st.session_state.sim_turns}/6")
            for message in st.session_state.sim_messages:
                with st.chat_message("assistant" if message["role"] == "assistant" else "user"):
                    st.caption("NHÂN VẬT MÔ PHỎNG" if message["role"] == "assistant" else "HỌC SINH")
                    st.write(message["content"])
            if not st.session_state.sim_finished:
                reply = st.chat_input("Nhập phản hồi của em trong tình huống...")
                if reply:
                    if len(reply.strip()) > 1000:
                        st.warning("Vui lòng rút gọn câu trả lời dưới 1.000 ký tự.")
                    else:
                        simulation_reply(reply.strip())
                        st.rerun()
            col1, col2 = st.columns(2)
            with col1:
                if not st.session_state.sim_finished and st.button("🏁 KẾT THÚC & ĐÁNH GIÁ", use_container_width=True):
                    evaluate_simulation()
                    st.rerun()
            with col2:
                if st.button("↻ HỦY / LÀM LẠI", use_container_width=True):
                    st.session_state.sim_started = False
                    st.session_state.sim_finished = False
                    st.session_state.sim_messages = []
                    st.session_state.sim_report = None
                    st.session_state.sim_turns = 0
                    st.rerun()
            if st.session_state.sim_finished and st.session_state.sim_report is None:
                if st.button("📊 TẠO BÁO CÁO", use_container_width=True):
                    evaluate_simulation()
                    st.rerun()
            if st.session_state.sim_report:
                st.markdown("### 📊 BÁO CÁO CUỐI PHIÊN")
                st.markdown(st.session_state.sim_report)
                st.download_button(
                    "⬇️ TẢI BÁO CÁO",
                    st.session_state.sim_report.encode("utf-8"),
                    "social_sandbox_bao_cao.txt",
                    mime="text/plain",
                    use_container_width=True
                )
                if st.button("➕ BẮT ĐẦU PHIÊN MỚI", use_container_width=True):
                    st.session_state.sim_started = False
                    st.session_state.sim_finished = False
                    st.session_state.sim_messages = []
                    st.session_state.sim_report = None
                    st.session_state.sim_turns = 0
                    st.rerun()


# ============================================================
# PAGE 5 - ADAPTIVE FEEDBACK
# ============================================================

elif page == "🧠 Phản hồi thích ứng":
    st.markdown('<div class="section-title">🧠 Phản hồi thích ứng</div>', unsafe_allow_html=True)
    card("Mục tiêu", "Giúp học sinh tự đánh giá cách tiếp nhận thông tin và lựa chọn hành động phù hợp.")
    question = st.radio(
        "Khi gặp thông tin chưa rõ nguồn trên mạng, em thường:",
        [
            "Tin ngay nếu nội dung có vẻ hợp lý.",
            "Đọc bình luận để xem mọi người nghĩ gì.",
            "Kiểm tra nguồn và tìm thêm bằng chứng.",
            "Chia sẻ để hỏi ý kiến bạn bè."
        ]
    )
    reason = st.text_area("Vì sao em lựa chọn như vậy?", placeholder="Viết suy nghĩ của em...")
    if st.button("📩 NHẬN PHẢN HỒI", use_container_width=True):
        st.session_state.reflection_count += 1
        if question == "Kiểm tra nguồn và tìm thêm bằng chứng.":
            card("🌟 Phản hồi tích cực", "Em đã thể hiện thói quen tiếp nhận thông tin có trách nhiệm. Hãy tiếp tục đối chiếu nguồn và bằng chứng.")
        else:
            card("💡 Gợi ý cải thiện", "Em nên kiểm tra nguồn đăng tải, tác giả và bằng chứng trước khi đưa ra kết luận hoặc chia sẻ.")
        if reason.strip():
            card("Suy nghĩ của em", reason)
        st.success("Đã ghi nhận hoạt động phản hồi.")
        save_record(question + " | " + reason, "", "Phản hồi thích ứng")


# ============================================================
# PAGE 6 - RESEARCH STATISTICS
# ============================================================

elif page == "📊 Thống kê nghiên cứu":
    st.markdown('<div class="section-title">📊 Thống kê nghiên cứu</div>', unsafe_allow_html=True)
    cols = st.columns(4)
    metrics = [
        ("Lượt phân tích", st.session_state.analysis_count),
        ("Lượt kiểm chứng", st.session_state.verified_count),
        ("Lượt phản hồi", st.session_state.reflection_count),
        ("Mô phỏng hoàn thành", st.session_state.scenario_done)
    ]
    for col, (label, value) in zip(cols, metrics):
        with col:
            st.metric(label, value)

    activity = pd.DataFrame({
        "Hoạt động": ["Phân tích thông tin", "Kiểm chứng", "Phản hồi thích ứng", "Mô phỏng tình huống"],
        "Số lượt": [
            st.session_state.analysis_count,
            st.session_state.verified_count,
            st.session_state.reflection_count,
            st.session_state.scenario_done
        ]
    })
    st.markdown("### 📈 Biểu đồ hoạt động")
    st.bar_chart(activity.set_index("Hoạt động"))
    st.markdown("### 📋 Lịch sử hoạt động")
    if st.session_state.records:
        df = pd.DataFrame(st.session_state.records)
        st.dataframe(df, use_container_width=True, hide_index=True)
        csv = df.to_csv(index=False, encoding="utf-8-sig").encode("utf-8-sig")
        st.download_button("⬇️ TẢI DỮ LIỆU CSV", csv, "social_sandbox_data.csv", mime="text/csv", use_container_width=True)
    else:
        card("Chưa có dữ liệu", "Các hoạt động sẽ được ghi nhận trong phiên sử dụng hiện tại.")
    st.warning("Dữ liệu hiện được lưu trong session của Streamlit. Khi ứng dụng khởi động lại hoặc phiên kết thúc, dữ liệu có thể bị mất.")
    st.caption("Lưu ý nghiên cứu: số liệu trong phiên thử nghiệm không phải kết quả đánh giá đã chuẩn hóa.")


# ---------------------------- FOOTER ------------------------

st.markdown("""
<div class="footer">
  SOCIAL SANDBOX AI • OFFLINE HYBRID ENGINE<br>
  Nền tảng hỗ trợ học tập, tư duy phản biện và năng lực số<br>
  Phiên bản thử nghiệm giáo dục – không thay thế hoạt động xác minh độc lập
</div>
""", unsafe_allow_html=True)
