import streamlit as st
import pandas as pd
import re
import html
from datetime import datetime
from collections import Counter

# Optional ML dependency (included in requirements.txt)
try:
    from sklearn.feature_extraction.text import CountVectorizer
    from sklearn.naive_bayes import MultinomialNB
    SKLEARN_AVAILABLE = True
except Exception:
    SKLEARN_AVAILABLE = False

# ============================================================
# SOCIAL SANDBOX AI - OFFLINE HYBRID ENGINE
# No Gemini / OpenAI / external AI API.
# Hybrid = expanded linguistic signals + local Naive Bayes ML
#           + intent detection + context-aware response rules.
# ============================================================

st.set_page_config(
    page_title="Social Sandbox AI",
    page_icon="🌐",
    layout="wide",
    initial_sidebar_state="expanded"
)

NAVY = "#00246B"
ICE = "#CADCFC"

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
    "records": [], "analysis_count": 0, "verified_count": 0,
    "reflection_count": 0, "scenario_done": 0,
    "chat_history": [], "chat_memory": [],
    "sim_messages": [], "sim_topic": "", "sim_started": False,
    "sim_finished": False, "sim_report": None, "sim_turns": 0,
    "last_analysis": None
}
for key, value in DEFAULTS.items():
    if key not in st.session_state:
        st.session_state[key] = value

def card(title, content):
    safe_title = html.escape(str(title))
    safe_content = html.escape(str(content)).replace("\n", "<br>")
    st.markdown(
        f'<div class="light-card"><div class="card-title">{safe_title}</div><div>{safe_content}</div></div>',
        unsafe_allow_html=True
    )

def save_record(content, score="", activity=""):
    st.session_state.records.append({
        "Thời gian": datetime.now().strftime("%d/%m/%Y %H:%M"),
        "Nội dung": str(content)[:220],
        "Điểm dấu hiệu": score,
        "Hoạt động": activity
    })

def normalize(text):
    return re.sub(r"\s+", " ", str(text).lower()).strip()

# ============================================================
# 1. LOCAL MACHINE LEARNING: SMALL, TRANSPARENT TRAINING SET
# ============================================================
INTENT_DATA = {
    "greeting": [
        "xin chào", "chào bạn", "hello", "hi", "bạn ơi", "chào AI",
        "có ai ở đây không", "xin chào chatbot", "alo"
    ],
    "verify": [
        "làm sao kiểm chứng thông tin", "cách xác minh tin trên mạng",
        "kiểm tra thông tin như thế nào", "làm sao biết bài viết đúng",
        "cần kiểm tra nguồn và bằng chứng", "đối chiếu thông tin ở đâu",
        "cách nhận biết thông tin đáng tin cậy", "các bước kiểm chứng tin tức"
    ],
    "source": [
        "nguồn tin là gì", "làm sao biết nguồn đáng tin", "ai là tác giả",
        "kiểm tra trang đăng bài", "nguồn chính thức ở đâu",
        "bài viết không ghi nguồn", "tác giả của thông tin là ai",
        "làm thế nào tìm bài đăng gốc"
    ],
    "misinformation": [
        "tin giả là gì", "thông tin sai lệch là gì", "deepfake là gì",
        "dấu hiệu của tin giả", "nhận diện tin sai sự thật",
        "bài đăng gây sốc có phải tin giả không",
        "thông tin chưa được xác minh", "tin sai lệch trên mạng"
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
        "Chào em! Mình là Social Sandbox AI, chatbot nội bộ hỗ trợ rèn luyện năng lực xác thực thông tin số. Em muốn tìm hiểu điều gì?",
        "Xin chào! Em có thể hỏi mình về tin giả, nguồn tin, kiểm chứng và an toàn thông tin."
    ],
    "verify": [
        "Em có thể áp dụng quy trình 5 bước: (1) xác định nguồn đăng, (2) kiểm tra tác giả hoặc đơn vị chịu trách nhiệm, (3) tìm bằng chứng gốc, (4) đối chiếu nguồn độc lập, (5) đánh giá lại trước khi chia sẻ. Em đang muốn kiểm chứng loại thông tin nào?",
        "Đừng chỉ dựa vào tiêu đề hoặc lượt chia sẻ. Hãy tìm bài đăng gốc, thời điểm đăng, bằng chứng và ít nhất một nguồn độc lập để đối chiếu."
    ],
    "source": [
        "Một nguồn đáng tin thường công khai đơn vị chịu trách nhiệm, tác giả, thời điểm đăng và bằng chứng. Hãy truy ngược về nguồn đầu tiên thay vì chỉ đọc bài chia sẻ lại.",
        "Nếu không tìm thấy nguồn gốc, hãy ghi nhận rằng thông tin vẫn chưa được xác minh. Kiểm tra tên miền, trang giới thiệu, tác giả và đường dẫn đến tài liệu gốc."
    ],
    "misinformation": [
        "Thông tin sai lệch là nội dung không chính xác hoặc gây hiểu lầm. Dấu hiệu cần chú ý gồm tiêu đề giật gân, nguồn mơ hồ, thiếu bằng chứng, hình ảnh thiếu bối cảnh và lời thúc giục chia sẻ. Dấu hiệu nghi vấn chưa đủ để kết luận bài viết là tin giả.",
        "Tin giả có thể bắt chước cách trình bày của tin thật. Vì vậy, cần xem xét nguồn gốc và bằng chứng thay vì chỉ đánh giá qua cách viết."
    ],
    "sharing": [
        "Trước khi chia sẻ, em nên kiểm tra nguồn, ngày đăng, bằng chứng và đối chiếu với nguồn độc lập. Nếu chưa đủ căn cứ, lựa chọn an toàn là chưa chia sẻ.",
        "Số lượt tương tác không tự chứng minh nội dung chính xác. Em hãy tạm dừng, tìm nguồn gốc và kiểm tra bối cảnh."
    ],
    "privacy": [
        "Không cung cấp mật khẩu, mã OTP, thông tin đăng nhập, địa chỉ nhà hoặc dữ liệu riêng tư cho người lạ. Nếu ai đó yêu cầu những thông tin này, hãy dừng trao đổi và báo cho người lớn đáng tin cậy.",
        "Chatbot này không cần thông tin cá nhân để hỗ trợ em. Hãy chỉ nhập nội dung giả lập hoặc câu hỏi học tập."
    ],
    "emotion": [
        "Khi một bài đăng làm em lo lắng hoặc tức giận, em có thể tạm dừng trước khi phản hồi. Cảm xúc mạnh đôi khi khiến chúng ta đánh giá thông tin vội vàng. Hãy quay lại kiểm tra nguồn và bằng chứng.",
        "Em không cần quyết định ngay. Hãy phân biệt điều bài viết khẳng định với điều đã có bằng chứng xác nhận."
    ],
    "school": [
        "Với thông báo liên quan đến trường học, hãy tìm kênh thông tin chính thức của nhà trường hoặc hỏi giáo viên phụ trách. Đừng chỉ dựa vào ảnh chụp màn hình hoặc tin nhắn chuyển tiếp.",
        "Kiểm tra người ban hành, ngày đăng, nội dung và kênh công bố. Không tự suy luận từ một tin nhắn chưa rõ nguồn."
    ],
    "thanks": [
        "Không có gì! Hãy tiếp tục đặt câu hỏi và kiểm tra bằng chứng trước khi tin hoặc chia sẻ nhé.",
        "Rất vui vì phần giải thích hữu ích. Tư duy phản biện bắt đầu từ việc biết đặt câu hỏi."
    ],
    "about": [
        "Mình là chatbot nội bộ của Social Sandbox AI. Mình dùng bộ dữ liệu mẫu, bộ phân loại ý định Machine Learning, bộ quy tắc an toàn và bộ nhớ hội thoại trong phiên. Mình không kết nối Gemini, ChatGPT hay dịch vụ AI bên ngoài.",
        "Mình hỗ trợ học sinh học về xác thực thông tin số. Mình không truy cập Internet và không tự xác minh sự kiện ngoài đời thực."
    ]
}

def train_intent_model():
    texts, labels = [], []
    for label, examples in INTENT_DATA.items():
        texts.extend(examples)
        labels.extend([label] * len(examples))
    if not SKLEARN_AVAILABLE:
        return None, None
    vectorizer = CountVectorizer(ngram_range=(1, 2), token_pattern=r"(?u)\b\w+\b")
    matrix = vectorizer.fit_transform(texts)
    model = MultinomialNB(alpha=0.35)
    model.fit(matrix, labels)
    return vectorizer, model

VECTORIZER, INTENT_MODEL = train_intent_model()

def classify_intent(text):
    if INTENT_MODEL is None:
        return "fallback", 0.0
    probabilities = INTENT_MODEL.predict_proba(VECTORIZER.transform([text]))[0]
    best_index = probabilities.argmax()
    confidence = float(probabilities[best_index])
    if confidence < 0.24:
        return "fallback", confidence
    return str(INTENT_MODEL.classes_[best_index]), confidence

# ============================================================
# 2. EXPANDED SIGNAL LIBRARY + HYBRID CONTENT ANALYSIS
# ============================================================
SIGNAL_GROUPS = {
    "Ngôn ngữ giật gân": [
        "sốc", "kinh hoàng", "chấn động", "không thể tin", "bí mật động trời",
        "gây choáng", "rúng động", "cực sốc", "sự thật kinh hoàng",
        "tin nóng", "động trời", "không ai ngờ", "cú lừa thế kỷ",
        "sự thật bị che giấu", "hé lộ bí mật"
    ],
    "Thúc giục hành động hoặc chia sẻ": [
        "chia sẻ ngay", "share ngay", "gửi cho mọi người", "đừng bỏ lỡ",
        "nhanh tay", "đăng ký ngay", "làm ngay", "hành động ngay",
        "chuyển tiếp ngay", "gửi ngay cho bạn bè", "phải xem ngay",
        "trước khi quá muộn", "cơ hội cuối cùng", "chỉ hôm nay"
    ],
    "Nguồn tin mơ hồ": [
        "nghe nói", "người ta bảo", "theo nguồn tin", "có người nói",
        "một người quen", "nguồn nội bộ", "tin hành lang", "được tiết lộ",
        "theo thông tin lan truyền", "nhiều người cho biết",
        "một tài khoản chia sẻ", "không tiện tiết lộ nguồn"
    ],
    "Khẳng định tuyệt đối hoặc thiếu điều kiện": [
        "100% đúng", "chắc chắn", "không bao giờ sai", "tất cả đều",
        "ai cũng biết", "luôn luôn đúng", "đảm bảo tuyệt đối",
        "không cần kiểm chứng", "chính xác tuyệt đối", "không thể sai",
        "hoàn toàn chắc chắn", "sự thật duy nhất"
    ],
    "Tạo áp lực và sợ hãi": [
        "nguy hiểm", "khẩn cấp", "cảnh báo ngay", "nếu không sẽ",
        "bạn sẽ phải hối hận", "đe dọa", "rất đáng sợ",
        "mọi người đang gặp nguy", "không làm sẽ mất",
        "sắp quá muộn", "hãy coi chừng", "cực kỳ nguy hiểm"
    ],
    "Hứa hẹn lợi ích bất thường": [
        "nhận quà miễn phí", "trúng thưởng", "kiếm tiền dễ dàng",
        "thu nhập khủng", "lợi nhuận chắc chắn", "không cần làm vẫn có tiền",
        "quà tặng giá trị", "nhận tiền ngay", "trúng giải lớn",
        "cam kết sinh lời", "ưu đãi độc quyền", "miễn phí 100%"
    ],
    "Yêu cầu dữ liệu cá nhân hoặc tài khoản": [
        "mã otp", "mật khẩu", "số căn cước", "cccd",
        "thông tin ngân hàng", "số tài khoản", "mã xác thực",
        "đăng nhập để nhận", "gửi ảnh giấy tờ", "địa chỉ nhà",
        "số điện thoại cá nhân", "tài khoản ngân hàng"
    ],
    "Thiếu bằng chứng hoặc tài liệu gốc": [
        "không có bằng chứng", "chưa có nguồn", "không dẫn nguồn",
        "không kèm tài liệu", "ảnh chụp màn hình", "không rõ tác giả",
        "không ghi ngày đăng", "không có đường dẫn gốc",
        "chưa được xác nhận", "chưa kiểm chứng", "không công bố tài liệu"
    ],
    "Mạo danh hoặc tạo vẻ chính thức": [
        "tài khoản chính thức" ,"đại diện chính thức", "ban tổ chức thông báo",
        "theo chỉ đạo", "cơ quan xác nhận", "nhà trường yêu cầu",
        "thông báo nội bộ", "được xác nhận bởi", "đơn vị bảo trợ"
    ],
    "Kích động cảm xúc hoặc chia rẽ": [
        "đừng im lặng", "hãy phẫn nộ", "tẩy chay ngay",
        "không thể tha thứ", "mọi người phải lên án",
        "họ đang che giấu", "đừng tin bất kỳ ai",
        "ai không chia sẻ là", "chúng ta chống lại"
    ],
    "Dấu hiệu nội dung thiếu bối cảnh": [
        "ảnh này chứng minh", "video này chứng minh",
        "không rõ thời gian", "không rõ địa điểm",
        "hình ảnh được chia sẻ lại", "video cắt ghép",
        "không có bối cảnh", "không rõ nguồn gốc hình ảnh"
    ]
}

RISK_EXAMPLES = [
    "chia sẻ ngay tin nóng này trước khi quá muộn",
    "nhập mã otp để nhận quà miễn phí",
    "nghe nói nhà trường đã thông báo nhưng không có nguồn",
    "đảm bảo trúng thưởng chỉ cần đăng ký ngay",
    "bí mật động trời mọi người phải xem ngay",
    "không cần kiểm chứng đây là sự thật tuyệt đối",
    "gửi thông tin ngân hàng để nhận tiền",
    "ảnh chụp màn hình không ghi tác giả và ngày đăng",
    "cơ hội cuối cùng nhận quà giá trị miễn phí",
    "nếu không chuyển tiếp bạn sẽ phải hối hận",
    "một tài khoản ẩn danh nói rằng thông tin này chắc chắn đúng"
]
SAFE_EXAMPLES = [
    "thông báo được đăng trên website chính thức có ngày tháng và người phụ trách",
    "bài viết dẫn liên kết đến báo cáo gốc và nêu rõ tác giả",
    "tôi chưa biết thông tin đúng hay sai nên đang tìm nguồn",
    "hãy đối chiếu thông tin với tài liệu từ cơ quan có trách nhiệm",
    "bài viết nêu rõ điều kiện và nguồn dữ liệu để người đọc kiểm tra",
    "đây là ý kiến cá nhân và không phải kết luận đã được xác minh",
    "tài liệu có ngày phát hành và thông tin đơn vị công bố",
    "tôi sẽ chờ xác nhận trước khi chia sẻ"
]

def train_risk_model():
    if not SKLEARN_AVAILABLE:
        return None, None
    texts = RISK_EXAMPLES + SAFE_EXAMPLES
    labels = ["có_dấu_hiệu"] * len(RISK_EXAMPLES) + ["ít_dấu_hiệu"] * len(SAFE_EXAMPLES)
    vectorizer = CountVectorizer(ngram_range=(1, 2), token_pattern=r"(?u)\b\w+\b")
    matrix = vectorizer.fit_transform(texts)
    model = MultinomialNB(alpha=0.5)
    model.fit(matrix, labels)
    return vectorizer, model

RISK_VECTORIZER, RISK_MODEL = train_risk_model()

def detect_signals(content):
    text = normalize(content)
    found = []
    for category, keywords in SIGNAL_GROUPS.items():
        matches = [word for word in keywords if word in text]
        if matches:
            found.append({"category": category, "keywords": matches})
    return found

def analyze_content(content):
    found = detect_signals(content)
    # Transparent heuristic: each distinct signal group contributes 9 points,
    # repeated matching phrases add a small amount; this is NOT a probability.
    group_points = min(len(found) * 9, 63)
    match_count = sum(len(item["keywords"]) for item in found)
    phrase_points = min(max(match_count - len(found), 0) * 3, 18)
    keyword_score = min(group_points + phrase_points, 81)

    ml_score = None
    ml_label = "Chưa có mô hình ML"
    if RISK_MODEL is not None:
        probabilities = RISK_MODEL.predict_proba(RISK_VECTORIZER.transform([content]))[0]
        classes = list(RISK_MODEL.classes_)
        risk_index = classes.index("có_dấu_hiệu")
        ml_score = float(probabilities[risk_index] * 100)
        ml_label = "Mô hình ML nhận diện nhiều đặc trưng đáng chú ý" if ml_score >= 50 else "Mô hình ML nhận diện ít đặc trưng rủi ro"

    # Hybrid score combines rule signals and the local ML model.
    if ml_score is not None:
        score = round(keyword_score * 0.65 + ml_score * 0.35)
    else:
        score = keyword_score
    score = max(0, min(100, score))

    if score >= 65:
        level = "Nhiều dấu hiệu cần kiểm tra"
        color = "#D62828"
    elif score >= 35:
        level = "Có một số dấu hiệu đáng chú ý"
        color = "#B77900"
    elif score >= 15:
        level = "Có ít dấu hiệu cần xem xét"
        color = "#B77900"
    else:
        level = "Ít dấu hiệu theo hệ thống hiện tại"
        color = "#16834A"

    if found:
        explanations = {
            "Ngôn ngữ giật gân": "Cách diễn đạt gây sốc có thể tác động đến cảm xúc và làm người đọc ít chú ý đến bằng chứng.",
            "Thúc giục hành động hoặc chia sẻ": "Lời thúc giục làm giảm thời gian cân nhắc và kiểm chứng.",
            "Nguồn tin mơ hồ": "Cụm từ không xác định tác giả hoặc nguồn gốc khiến thông tin khó truy xuất.",
            "Khẳng định tuyệt đối hoặc thiếu điều kiện": "Khẳng định tuyệt đối cần được kiểm tra bằng dữ liệu và điều kiện cụ thể.",
            "Tạo áp lực và sợ hãi": "Nội dung tạo áp lực có thể khiến người đọc phản ứng vội.",
            "Hứa hẹn lợi ích bất thường": "Lời hứa lợi ích cần được kiểm tra về đơn vị tổ chức, điều kiện và tính xác thực.",
            "Yêu cầu dữ liệu cá nhân hoặc tài khoản": "Yêu cầu mật khẩu, OTP hoặc dữ liệu riêng tư là dấu hiệu cần đặc biệt thận trọng.",
            "Thiếu bằng chứng hoặc tài liệu gốc": "Thiếu nguồn và tài liệu gốc làm giảm khả năng kiểm chứng.",
            "Mạo danh hoặc tạo vẻ chính thức": "Cách tự nhận là đại diện không thay thế được xác nhận từ kênh chính thức.",
            "Kích động cảm xúc hoặc chia rẽ": "Ngôn ngữ kích động có thể thúc đẩy phản ứng thay vì đánh giá bằng chứng.",
            "Dấu hiệu nội dung thiếu bối cảnh": "Hình ảnh hoặc video thiếu thời gian, địa điểm và nguồn gốc có thể bị hiểu sai."
        }
    else:
        explanations = {}

    return {
        "score": score, "keyword_score": keyword_score,
        "ml_score": ml_score, "ml_label": ml_label,
        "level": level, "color": color,
        "signals": found, "explanations": explanations,
        "match_count": match_count
    }

# ============================================================
# 3. INTERNAL CHATBOT RESPONSE ENGINE
# ============================================================
def offline_chat_reply(user_text):
    text = user_text.strip()
    lowered = normalize(text)

    # Privacy protection
    if re.search(r"\b\d{8,}\b", text) or any(
        phrase in lowered for phrase in
        ["mật khẩu của tôi", "otp của tôi", "địa chỉ nhà tôi", "số thẻ của tôi"]
    ):
        return "Em không cần gửi thông tin cá nhân, mật khẩu hoặc mã OTP ở đây. Hãy xóa dữ liệu riêng tư và chỉ gửi ví dụ giả lập nhé."

    # Follow-up context
    if any(x in lowered for x in ["nói rõ hơn", "giải thích thêm", "ví dụ", "cụ thể hơn"]):
        previous = st.session_state.chat_memory[-1]["intent"] if st.session_state.chat_memory else ""
        followups = {
            "verify": "Ví dụ: nếu thấy thông báo được chuyển tiếp, hãy tìm thông báo gốc trên kênh chính thức, kiểm tra ngày đăng và người ban hành, rồi đối chiếu với nguồn độc lập.",
            "source": "Ví dụ: ảnh chụp màn hình không ghi tác giả hoặc ngày đăng chưa đủ để xác định nguồn. Hãy tìm trang đăng ban đầu và đơn vị chịu trách nhiệm.",
            "misinformation": "Ví dụ: tiêu đề yêu cầu 'chia sẻ ngay' là dấu hiệu tạo áp lực. Nó đáng để kiểm tra, nhưng chưa tự chứng minh nội dung sai."
        }
        return followups.get(previous, "Em có thể gửi một ví dụ hư cấu hoặc mô tả câu hỏi cụ thể hơn; mình sẽ phân tích theo từng bước.")

    intent, confidence = classify_intent(text)
    if intent == "fallback":
        # A direct signal-analysis response for questions containing a post
        result = analyze_content(text)
        if result["signals"]:
            names = ", ".join(x["category"] for x in result["signals"][:4])
            return (
                f"Mình nhận thấy nội dung có một số dấu hiệu cần xem xét: {names}. "
                "Đây chưa phải kết luận đúng hoặc sai. Em hãy kiểm tra nguồn gốc, tác giả, thời điểm và bằng chứng độc lập. "
                "Nếu muốn, em có thể dán nội dung vào mục Phân tích thông tin để xem báo cáo chi tiết."
            )
        return ("Mình chưa hiểu thật chắc ý em. Mình hiện tập trung vào tin giả, nguồn tin, kiểm chứng thông tin và an toàn dữ liệu. "
                "Em thử diễn đạt lại bằng một câu cụ thể hơn nhé.")

    answers = INTENT_RESPONSES.get(intent, INTENT_RESPONSES["about"])
    answer = answers[len(st.session_state.chat_history) % len(answers)]
    st.session_state.chat_memory.append({"intent": intent, "user": text, "confidence": confidence})
    st.session_state.chat_memory = st.session_state.chat_memory[-10:]
    return answer

# ============================================================
# 4. FICTIONAL SCENARIO ENGINE
# ============================================================
SCENARIOS = {
    "Thông báo trường học hư cấu chưa xác minh":
        "Một tài khoản học sinh hư cấu đăng thông báo rằng lịch sinh hoạt câu lạc bộ sẽ thay đổi, nhưng không đính kèm thông báo gốc.",
    "Bài đăng ưu đãi hư cấu":
        "Một bài đăng hư cấu giới thiệu ưu đãi hấp dẫn nhưng không nêu rõ đơn vị tổ chức hoặc điều kiện áp dụng.",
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
            "Mình thấy một bài đăng giới thiệu ưu đãi rất hấp dẫn. Bài viết không ghi rõ đơn vị tổ chức, nhưng bình luận có vẻ hào hứng. Bạn nghĩ thông tin này có đáng tin không?",
        "Tin đồn hư cấu trên mạng":
            "Có một bài đăng đang thuật lại lời đồn trong một cộng đồng hoàn toàn hư cấu. Bài viết không đưa bằng chứng, nhưng có nhiều bình luận. Bạn sẽ đánh giá thế nào?",
        "Hình ảnh hư cấu thiếu bối cảnh":
            "Mình thấy một hình ảnh được chia sẻ với chú thích rằng nó vừa được chụp gần đây. Bài đăng không ghi thời gian, địa điểm hay nguồn ảnh. Bạn nghĩ cần làm rõ điều gì?"
    }
    st.session_state.sim_topic = topic
    st.session_state.sim_messages = [{"role": "assistant", "content": openings[topic]}]
    st.session_state.sim_started = True
    st.session_state.sim_finished = False
    st.session_state.sim_report = None
    st.session_state.sim_turns = 0

def simulation_reply(student_text):
    text = normalize(student_text)
    if any(k in text for k in ["nguồn", "bằng chứng", "ai đăng", "tác giả", "thông báo gốc"]):
        answer = "Mình chưa thấy bài đăng gốc hoặc tài liệu đi kèm. Mình chỉ đọc nội dung đang được chia sẻ lại nên chưa xác định được ai chịu trách nhiệm. Bạn nghĩ còn cần biết điều gì?"
    elif any(k in text for k in ["kiểm tra", "xác minh", "đối chiếu", "chính thức", "nguồn độc lập"]):
        answer = "Mình chưa đối chiếu với nguồn độc lập nào. Có lẽ mình đang dựa quá nhiều vào nội dung được chuyển tiếp. Bạn sẽ ưu tiên kiểm tra yếu tố nào trước?"
    elif any(k in text for k in ["không tin", "chưa tin", "không chia sẻ", "chưa chia sẻ", "nghi ngờ"]):
        answer = "Đó là lựa chọn thận trọng. Dấu hiệu cụ thể nào khiến bạn chưa muốn tin nội dung này?"
    elif any(k in text for k in ["nhiều người", "đám đông", "bình luận", "lượt chia sẻ"]):
        answer = "Có nhiều người nhắc đến, nhưng số lượt tương tác không cho biết thông tin có bằng chứng hay không. Mức độ phổ biến có đủ để xác nhận nội dung không?"
    else:
        answer = "Mình chưa có thêm bằng chứng ngoài nội dung bài đăng. Bạn có thể nêu câu hỏi mà bạn muốn người đăng phải trả lời trước khi đánh giá thông tin này không?"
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
    lines, total = [], 0
    for name, words in criteria.items():
        hits = [w for w in words if w in transcript]
        score = min(4, len(hits) + (1 if len(hits) >= 2 else 0))
        total += score
        lines.append(f"- **{name}: {score}/4** — Dấu hiệu ghi nhận: {', '.join(hits) if hits else 'Chưa thể hiện rõ'}.")
    level = "Cần rèn luyện thêm" if total <= 5 else "Đang hình thành" if total <= 10 else "Khá tốt" if total <= 15 else "Rất tốt"
    st.session_state.sim_report = (
        f"**ĐIỂM TỔNG: {total}/20**\n\n**MỨC ĐỘ: {level}**\n\n"
        "**ĐÁNH GIÁ TỪNG TIÊU CHÍ**\n" + "\n".join(lines) +
        "\n\n**GỢI Ý LUYỆN TẬP**\n"
        "- Truy ngược về bài đăng hoặc tài liệu gốc.\n"
        "- Phân biệt mức độ phổ biến với bằng chứng xác thực.\n"
        "- Nêu rõ điều gì đã biết, chưa biết và cần kiểm tra.\n\n"
        "**LƯU Ý:** Đây là phản hồi thử nghiệm dựa trên nội dung hội thoại, không phải thang đo đã chuẩn hóa."
    )
    st.session_state.sim_finished = True
    st.session_state.scenario_done += 1
    save_record("Mô phỏng: " + st.session_state.sim_topic, "", "Mô phỏng hội thoại nội bộ")

# ============================================================
# 5. SIDEBAR - SIX MAIN SECTIONS
# ============================================================
with st.sidebar:
    st.markdown("""
    <div style="text-align:center;padding:18px 5px;">
      <div style="font-size:42px;">🌐</div>
      <div style="font-size:22px;font-weight:900;">SOCIAL SANDBOX</div>
      <div style="font-size:11px;font-weight:700;">OFFLINE HYBRID AI</div>
    </div>
    """, unsafe_allow_html=True)
    st.divider()
    page = st.radio("ĐIỀU HƯỚNG", [
        "🏠 Tổng quan",
        "🔍 Phân tích thông tin",
        "🛡️ Phòng kiểm chứng",
        "🤖 AI Chatbot & Mô phỏng",
        "🧠 Phản hồi thích ứng",
        "📊 Thống kê nghiên cứu"
    ])
    st.divider()
    st.markdown("### 🎓 Đối tượng sử dụng")
    st.caption("Học sinh trung học")
    st.markdown("### 🎯 Mục tiêu")
    st.caption("Phát triển năng lực số, tư duy phản biện và kỹ năng xác thực thông tin.")
    st.divider()
    st.caption("SOCIAL SANDBOX AI • OFFLINE ENGINE V4.0")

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
        card("NLP Engine", "Chuẩn hóa văn bản, phân tích cụm từ và nhận diện ý định.")
        card("Machine Learning", "Naive Bayes được huấn luyện từ tập ví dụ tiếng Việt tích hợp.")
    with c2:
        card("Signal Detection", "Bộ từ khóa mở rộng nhận diện 11 nhóm dấu hiệu nội dung.")
        card("Conversation Memory", "Lưu lịch sử và một phần ngữ cảnh trong phiên Streamlit.")
    if SKLEARN_AVAILABLE:
        st.success("Machine Learning đang hoạt động: scikit-learn đã được tải.")
    else:
        st.warning("Chưa tìm thấy scikit-learn. Hãy thêm scikit-learn vào requirements.txt rồi khởi động lại ứng dụng.")
    st.info("AI chạy nội bộ bằng Python; không cần API key và không gửi nội dung đến Gemini hoặc dịch vụ AI bên ngoài.")
    st.caption("Mô hình tích hợp là mô hình ML nhỏ được huấn luyện từ dữ liệu mẫu, không phải mô hình ngôn ngữ lớn và không tự truy cập Internet.")

# ============================================================
# PAGE 2 - INFORMATION ANALYSIS
# ============================================================
elif page == "🔍 Phân tích thông tin":
    st.markdown('<div class="section-title">🔍 Phân tích thông tin bằng Hybrid AI</div>', unsafe_allow_html=True)
    card("Hướng dẫn", "Dán bài viết hoặc thông báo cần xem xét. AI kết hợp bộ nhận diện từ khóa và mô hình Machine Learning nội bộ để phát hiện dấu hiệu đáng chú ý.")
    content = st.text_area("NỘI DUNG CẦN PHÂN TÍCH", height=230, placeholder="Dán nội dung giả lập hoặc bài viết cần xem xét...")
    if st.button("🚀 PHÂN TÍCH BẰNG AI NỘI BỘ", use_container_width=True):
        if len(content.strip()) < 10:
            st.warning("Vui lòng nhập nội dung dài hơn 10 ký tự.")
        else:
            with st.spinner("Hybrid AI đang phân tích nội dung..."):
                result = analyze_content(content)
            st.session_state.analysis_count += 1
            st.session_state.last_analysis = {"content": content, **result}
            st.markdown("### 📊 Kết quả phân tích")
            st.markdown(f"""
            <div class="light-card">
              <div class="card-title">Mức độ dấu hiệu cần xem xét</div>
              <div style="font-size:42px;font-weight:900;color:{result['color']};">{result['score']}/100</div>
              <b style="color:{result['color']};">{html.escape(result['level'])}</b>
              <p>Điểm tổng hợp từ bộ quy tắc và mô hình ML; không phải xác suất bài viết là tin giả.</p>
            </div>
            """, unsafe_allow_html=True)
            a, b, c = st.columns(3)
            a.metric("Điểm từ khóa", f"{result['keyword_score']}/100")
            b.metric("Số nhóm dấu hiệu", len(result["signals"]))
            c.metric("Cụm từ khớp", result["match_count"])
            if result["ml_score"] is not None:
                st.markdown("### 🧠 Nhận định của mô hình Machine Learning")
                st.write(result["ml_label"])
                st.caption(f"Điểm đặc trưng do mô hình nội bộ ước lượng: {result['ml_score']:.1f}/100. Đây không phải xác suất đã hiệu chuẩn.")
            else:
                st.warning("ML chưa hoạt động do thiếu scikit-learn. Bộ từ khóa vẫn có thể chạy.")
            st.markdown("### 🔎 Các nhóm dấu hiệu phát hiện")
            if result["signals"]:
                for item in result["signals"]:
                    with st.expander(f"⚠️ {item['category']} — {len(item['keywords'])} cụm từ"):
                        st.write("**Cụm từ khớp:** " + ", ".join(item["keywords"]))
                        st.write(result["explanations"][item["category"]])
            else:
                st.info("Không phát hiện cụm từ thuộc bộ từ khóa hiện tại. Điều này không chứng minh nội dung chính xác.")
            st.markdown("### ✅ Gợi ý kiểm chứng")
            for step in [
                "Tìm nguồn đăng tải ban đầu và kiểm tra tài khoản/trang đăng.",
                "Kiểm tra tác giả, đơn vị chịu trách nhiệm và thời điểm đăng.",
                "Tìm tài liệu, dữ liệu hoặc bằng chứng gốc.",
                "Đối chiếu với ít nhất một nguồn độc lập, đáng tin cậy.",
                "Chưa chia sẻ nếu chưa đủ căn cứ; không cung cấp dữ liệu cá nhân."
            ]:
                st.write("• " + step)
            save_record(content, result["score"], "Phân tích Hybrid AI")
    if st.session_state.last_analysis:
        with st.expander("Xem nội dung phân tích gần nhất"):
            st.write(st.session_state.last_analysis["content"])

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
# PAGE 4 - CHATBOT + SIMULATION
# ============================================================
elif page == "🤖 AI Chatbot & Mô phỏng":
    st.markdown('<div class="section-title">🤖 Social Sandbox AI – Chatbot nội bộ</div>', unsafe_allow_html=True)
    st.caption("Hybrid AI • NLP + Naive Bayes + Conversation Memory + Response Rules")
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
            if st.button("🧹 XÓA HỘI THOẠI", use_container_width=True):
                st.session_state.chat_history = []
                st.session_state.chat_memory = []
                st.rerun()
        with col_b:
            transcript = "\n\n".join(
                ("Học sinh: " if m["role"] == "user" else "Social Sandbox AI: ") + m["content"]
                for m in st.session_state.chat_history
            )
            st.download_button("📥 TẢI HỘI THOẠI", transcript, "social_sandbox_chat.txt", mime="text/plain", use_container_width=True)
        with st.expander("AI nội bộ hoạt động như thế nào?"):
            st.write("- NLP: chuẩn hóa và phân tích từ/cụm từ tiếng Việt.")
            st.write("- Machine Learning: Naive Bayes phân loại ý định và đặc trưng nội dung.")
            st.write("- Memory: lưu ý định và lịch sử gần đây trong phiên.")
            st.write("- Response Engine: kết hợp kết quả phân loại với quy tắc phản hồi.")
            st.caption("Mô hình không tự học từ mọi cuộc trò chuyện; cần bổ sung dữ liệu gán nhãn và đánh giá trước khi cập nhật.")

    with tab_sim:
        card("Trải nghiệm mô phỏng", "Em sẽ trao đổi với một nhân vật hư cấu trong tình huống thông tin chưa được xác minh. Tình huống chỉ phục vụ học tập.")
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
                st.download_button("⬇️ TẢI BÁO CÁO", st.session_state.sim_report.encode("utf-8"),
                                   "social_sandbox_bao_cao.txt", mime="text/plain", use_container_width=True)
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
    question = st.radio("Khi gặp thông tin chưa rõ nguồn trên mạng, em thường:", [
        "Tin ngay nếu nội dung có vẻ hợp lý.",
        "Đọc bình luận để xem mọi người nghĩ gì.",
        "Kiểm tra nguồn và tìm thêm bằng chứng.",
        "Chia sẻ để hỏi ý kiến bạn bè."
    ])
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
            st.session_state.analysis_count, st.session_state.verified_count,
            st.session_state.reflection_count, st.session_state.scenario_done
        ]
    })
    st.markdown("### 📈 Biểu đồ hoạt động")
    st.bar_chart(activity.set_index("Hoạt động"))
    st.markdown("### 📋 Lịch sử hoạt động")
    if st.session_state.records:
        df = pd.DataFrame(st.session_state.records)
        st.dataframe(df, use_container_width=True, hide_index=True)
        csv = df.to_csv(index=False, encoding="utf-8-sig").encode("utf-8-sig")
        st.download_button("⬇️ TẢI DỮ LIỆU CSV", csv, "social_sandbox_data.csv",
                           mime="text/csv", use_container_width=True)
    else:
        card("Chưa có dữ liệu", "Các hoạt động sẽ được ghi nhận trong phiên sử dụng hiện tại.")
    st.warning("Dữ liệu hiện được lưu trong session của Streamlit. Khi ứng dụng khởi động lại hoặc phiên kết thúc, dữ liệu có thể bị mất.")
    st.caption("Số liệu trong phiên thử nghiệm không phải kết quả đánh giá đã chuẩn hóa.")

# ---------------------------- FOOTER ------------------------
st.markdown("""
<div class="footer">
  SOCIAL SANDBOX AI • OFFLINE HYBRID ENGINE V4.0<br>
  Nền tảng hỗ trợ học tập, tư duy phản biện và năng lực số<br>
  Phiên bản thử nghiệm giáo dục – không thay thế hoạt động xác minh độc lập
</div>
""", unsafe_allow_html=True)
