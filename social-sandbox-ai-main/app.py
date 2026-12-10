import streamlit as st
import pandas as pd
import re
import html
import requests
import xml.etree.ElementTree as ET
from urllib.parse import quote_plus, urlparse
from datetime import datetime
from collections import Counter

# ============================================================
# SOCIAL SANDBOX AI V5.0
# Contextual NLP + expanded signals + web evidence retrieval
# Educational decision-support tool; not an autonomous truth oracle.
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
    text = str(text).lower()
    text = re.sub(r"https?://\S+", " ", text)
    return re.sub(r"\s+", " ", text).strip()


# ============================================================
# 1. EXPANDED SIGNAL LIBRARY
# Signals are prompts for investigation, NOT proof of falsity.
# ============================================================
SIGNAL_GROUPS = {
    "Ngôn ngữ giật gân": [
        "sốc", "kinh hoàng", "chấn động", "không thể tin", "bí mật động trời",
        "gây choáng", "rúng động", "cực sốc", "sự thật kinh hoàng",
        "tin nóng", "động trời", "không ai ngờ", "cú lừa thế kỷ",
        "sự thật bị che giấu", "hé lộ bí mật", "gây bão", "rúng động dư luận",
        "cực kỳ bất ngờ", "sự thật gây sốc", "không thể tưởng tượng"
    ],
    "Thúc giục hành động hoặc chia sẻ": [
        "chia sẻ ngay", "share ngay", "gửi cho mọi người", "đừng bỏ lỡ",
        "nhanh tay", "đăng ký ngay", "làm ngay", "hành động ngay",
        "chuyển tiếp ngay", "gửi ngay cho bạn bè", "phải xem ngay",
        "trước khi quá muộn", "cơ hội cuối cùng", "chỉ hôm nay",
        "lan truyền", "phổ biến ngay", "gửi càng nhanh càng tốt",
        "đừng chần chừ", "bấm vào ngay", "xác nhận ngay"
    ],
    "Nguồn tin mơ hồ": [
        "nghe nói", "người ta bảo", "theo nguồn tin", "có người nói",
        "một người quen", "nguồn nội bộ", "tin hành lang", "được tiết lộ",
        "theo thông tin lan truyền", "nhiều người cho biết",
        "một tài khoản chia sẻ", "không tiện tiết lộ nguồn",
        "nguồn tin riêng", "người trong cuộc", "có tin cho rằng",
        "được truyền tai", "một nguồn đáng tin", "theo lời đồn"
    ],
    "Khẳng định tuyệt đối hoặc thiếu điều kiện": [
        "100% đúng", "chắc chắn", "không bao giờ sai", "tất cả đều",
        "ai cũng biết", "luôn luôn đúng", "đảm bảo tuyệt đối",
        "không cần kiểm chứng", "chính xác tuyệt đối", "không thể sai",
        "hoàn toàn chắc chắn", "sự thật duy nhất", "cam kết đúng",
        "không có ngoại lệ", "đúng trong mọi trường hợp"
    ],
    "Tạo áp lực và sợ hãi": [
        "nguy hiểm", "khẩn cấp", "cảnh báo ngay", "nếu không sẽ",
        "bạn sẽ phải hối hận", "đe dọa", "rất đáng sợ",
        "mọi người đang gặp nguy", "không làm sẽ mất",
        "sắp quá muộn", "hãy coi chừng", "cực kỳ nguy hiểm",
        "tình huống khẩn cấp", "nguy cơ nghiêm trọng", "đang bị che giấu"
    ],
    "Hứa hẹn lợi ích bất thường": [
        "nhận quà miễn phí", "trúng thưởng", "kiếm tiền dễ dàng",
        "thu nhập khủng", "lợi nhuận chắc chắn", "không cần làm vẫn có tiền",
        "quà tặng giá trị", "nhận tiền ngay", "trúng giải lớn",
        "cam kết sinh lời", "ưu đãi độc quyền", "miễn phí 100%",
        "lãi suất cao bất thường", "làm giàu nhanh", "thu nhập thụ động chắc chắn"
    ],
    "Yêu cầu dữ liệu cá nhân hoặc tài khoản": [
        "mã otp", "mật khẩu", "số căn cước", "cccd",
        "thông tin ngân hàng", "số tài khoản", "mã xác thực",
        "đăng nhập để nhận", "gửi ảnh giấy tờ", "địa chỉ nhà",
        "số điện thoại cá nhân", "tài khoản ngân hàng",
        "mã pin", "mã bảo mật", "thông tin đăng nhập", "ảnh căn cước"
    ],
    "Thiếu bằng chứng hoặc tài liệu gốc": [
        "không có bằng chứng", "chưa có nguồn", "không dẫn nguồn",
        "không kèm tài liệu", "ảnh chụp màn hình", "không rõ tác giả",
        "không ghi ngày đăng", "không có đường dẫn gốc",
        "chưa được xác nhận", "chưa kiểm chứng", "không công bố tài liệu",
        "không trích dẫn", "không có số liệu", "không dẫn nghiên cứu"
    ],
    "Mạo danh hoặc tạo vẻ chính thức": [
        "tài khoản chính thức", "đại diện chính thức", "ban tổ chức thông báo",
        "theo chỉ đạo", "cơ quan xác nhận", "nhà trường yêu cầu",
        "thông báo nội bộ", "được xác nhận bởi", "đơn vị bảo trợ",
        "thông báo của bộ", "công văn khẩn", "theo yêu cầu của chính phủ",
        "đại diện nhà trường", "cơ quan chức năng thông báo"
    ],
    "Kích động cảm xúc hoặc chia rẽ": [
        "đừng im lặng", "hãy phẫn nộ", "tẩy chay ngay",
        "không thể tha thứ", "mọi người phải lên án",
        "họ đang che giấu", "đừng tin bất kỳ ai",
        "ai không chia sẻ là", "chúng ta chống lại",
        "hãy đứng lên", "kẻ thù", "phải trừng phạt"
    ],
    "Dấu hiệu nội dung thiếu bối cảnh": [
        "ảnh này chứng minh", "video này chứng minh",
        "không rõ thời gian", "không rõ địa điểm",
        "hình ảnh được chia sẻ lại", "video cắt ghép",
        "không có bối cảnh", "không rõ nguồn gốc hình ảnh",
        "ảnh minh họa", "video cũ", "ảnh từ năm trước"
    ],
    "Y tế và sức khỏe cần kiểm chứng": [
        "chữa khỏi hoàn toàn", "khỏi bệnh 100%", "thuốc thần kỳ",
        "không cần bác sĩ", "bài thuốc bí truyền", "đào thải độc tố",
        "cam kết khỏi bệnh", "điều trị dứt điểm mọi bệnh",
        "thay thế thuốc", "không có tác dụng phụ"
    ],
    "Tài chính và đầu tư": [
        "lợi nhuận đảm bảo", "không có rủi ro", "đầu tư chắc thắng",
        "nhân đôi tài khoản", "lãi mỗi ngày", "cam kết hoàn vốn",
        "kiếm tiền không cần vốn", "mời gọi góp vốn", "hoa hồng khủng"
    ],
    "Dấu hiệu giả mạo tài khoản hoặc liên kết": [
        "link nhận quà", "đường link xác minh", "tài khoản bị khóa",
        "xác minh danh tính ngay", "nhấn vào liên kết", "truy cập đường link",
        "tài khoản của bạn sẽ bị khóa", "xác nhận thông tin cá nhân"
    ]
}

EXPLANATIONS = {
    "Ngôn ngữ giật gân": "Cách diễn đạt gây sốc có thể tác động đến cảm xúc và làm người đọc ít chú ý đến bằng chứng.",
    "Thúc giục hành động hoặc chia sẻ": "Lời thúc giục có thể làm giảm thời gian cân nhắc và kiểm chứng.",
    "Nguồn tin mơ hồ": "Cụm từ không xác định tác giả hoặc nguồn gốc khiến thông tin khó truy xuất.",
    "Khẳng định tuyệt đối hoặc thiếu điều kiện": "Khẳng định tuyệt đối cần được kiểm tra bằng dữ liệu và điều kiện cụ thể.",
    "Tạo áp lực và sợ hãi": "Nội dung tạo áp lực có thể khiến người đọc phản ứng vội.",
    "Hứa hẹn lợi ích bất thường": "Lời hứa lợi ích cần được kiểm tra về đơn vị tổ chức, điều kiện và tính xác thực.",
    "Yêu cầu dữ liệu cá nhân hoặc tài khoản": "Yêu cầu mật khẩu, OTP hoặc dữ liệu riêng tư là dấu hiệu cần đặc biệt thận trọng.",
    "Thiếu bằng chứng hoặc tài liệu gốc": "Thiếu nguồn và tài liệu gốc làm giảm khả năng kiểm chứng.",
    "Mạo danh hoặc tạo vẻ chính thức": "Cách tự nhận là đại diện không thay thế được xác nhận từ kênh chính thức.",
    "Kích động cảm xúc hoặc chia rẽ": "Ngôn ngữ kích động có thể thúc đẩy phản ứng thay vì đánh giá bằng chứng.",
    "Dấu hiệu nội dung thiếu bối cảnh": "Hình ảnh hoặc video thiếu thời gian, địa điểm và nguồn gốc có thể bị hiểu sai.",
    "Y tế và sức khỏe cần kiểm chứng": "Khẳng định y tế cần đối chiếu với cơ quan y tế và nghiên cứu có phương pháp rõ ràng.",
    "Tài chính và đầu tư": "Lời hứa lợi nhuận chắc chắn cần được kiểm tra kỹ; lợi nhuận cao luôn cần xem xét rủi ro và điều kiện.",
    "Dấu hiệu giả mạo tài khoản hoặc liên kết": "Yêu cầu đăng nhập hoặc xác minh qua liên kết lạ có thể là dấu hiệu lừa đảo."
}


def detect_signals(content):
    text = normalize(content)
    found = []
    for category, keywords in SIGNAL_GROUPS.items():
        matches = [word for word in keywords if word in text]
        if matches:
            found.append({"category": category, "keywords": matches})
    return found


def split_sentences(text):
    parts = re.split(r"(?<=[.!?。])\s+|\n+", str(text))
    return [p.strip() for p in parts if len(p.strip()) >= 18]


def extract_claims(content, limit=8):
    """Extract candidate factual sentences for human/source review; not truth labels."""
    candidates = split_sentences(content)
    claim_markers = [
        "là", "đã", "sẽ", "có", "không", "theo", "cho biết", "xác nhận",
        "tăng", "giảm", "chiếm", "đạt", "xảy ra", "bắt đầu", "ngừng",
        "nghỉ học", "cấm", "yêu cầu", "thông báo", "phát hiện"
    ]
    selected = []
    for sentence in candidates:
        low = normalize(sentence)
        if any(marker in low for marker in claim_markers):
            selected.append(sentence)
    if not selected:
        selected = candidates[:]
    return selected[:limit]


def contextual_analysis(content, signals):
    """Transparent linguistic/context checks, not a generative language model."""
    text = normalize(content)
    sentences = split_sentences(content)
    findings = []

    if len(sentences) >= 2:
        findings.append(f"Nội dung có {len(sentences)} câu để xem xét quan hệ giữa các ý.")
    else:
        findings.append("Văn bản ngắn; khả năng đánh giá ngữ cảnh và mối liên hệ giữa các ý còn hạn chế.")

    contrast_words = ["tuy nhiên", "nhưng", "mặc dù", "trong khi", "ngược lại"]
    if any(w in text for w in contrast_words):
        findings.append("Có từ/cụm từ thể hiện quan hệ tương phản; nên đọc cả câu trước và sau để tránh tách ý khỏi ngữ cảnh.")

    attribution = ["theo", "cho biết", "phát biểu", "thông cáo", "báo cáo", "nghiên cứu", "công bố"]
    if any(w in text for w in attribution):
        findings.append("Có dấu hiệu dẫn lời hoặc viện dẫn nguồn. Cần xác định chính xác tên nguồn và mở tài liệu gốc.")
    else:
        findings.append("Chưa nhận diện rõ cách dẫn nguồn trong văn bản được nhập.")

    dates = re.findall(r"\b(?:\d{1,2}[/-]\d{1,2}[/-]\d{2,4}|\d{1,2}\s+tháng\s+\d{1,2}(?:\s+năm\s+\d{4})?)\b", content, re.I)
    if dates:
        findings.append("Phát hiện mốc thời gian: " + ", ".join(dates[:4]) + ". Cần kiểm tra thông tin còn hiệu lực hay không.")
    else:
        findings.append("Không nhận diện được ngày tháng cụ thể; cần kiểm tra thời điểm sự kiện và thời điểm đăng.")

    entities = re.findall(r"\b(?:Bộ [A-ZÀ-ỸĐ][\wÀ-ỹĐđ]+(?:\s+[A-ZÀ-ỸĐ][\wÀ-ỹĐđ]+){0,4}|[A-ZÀ-ỸĐ][a-zà-ỹđ]+(?:\s+[A-ZÀ-ỸĐ][a-zà-ỹđ]+){1,3})\b", content)
    if entities:
        findings.append("Một số tên riêng có thể cần xác minh: " + ", ".join(list(dict.fromkeys(entities))[:6]) + ".")

    if len(signals) >= 3:
        findings.append("Có nhiều nhóm tín hiệu ngôn ngữ cùng xuất hiện; nên ưu tiên kiểm tra nguồn và bằng chứng.")
    elif not signals:
        findings.append("Không phát hiện tín hiệu thuộc thư viện hiện tại; điều này không chứng minh nội dung đúng.")

    return findings


def analyze_content(content):
    found = detect_signals(content)
    match_count = sum(len(item["keywords"]) for item in found)
    group_points = min(len(found) * 7, 70)
    phrase_points = min(max(match_count - len(found), 0) * 2, 20)
    keyword_score = min(group_points + phrase_points, 90)
    context = contextual_analysis(content, found)

    if keyword_score >= 55:
        level = "Nhiều tín hiệu cần kiểm tra"
        color = "#D62828"
    elif keyword_score >= 25:
        level = "Có một số tín hiệu đáng chú ý"
        color = "#B77900"
    elif keyword_score > 0:
        level = "Có ít tín hiệu cần xem xét"
        color = "#B77900"
    else:
        level = "Ít tín hiệu trong thư viện hiện tại"
        color = "#16834A"

    return {
        "score": keyword_score, "keyword_score": keyword_score,
        "level": level, "color": color, "signals": found,
        "explanations": EXPLANATIONS, "match_count": match_count,
        "context": context, "claims": extract_claims(content)
    }


# ============================================================
# 2. WEB EVIDENCE SEARCH
# Uses Google News RSS public search endpoint; no AI API key.
# Network access must be enabled on the deployed Streamlit host.
# ============================================================
TRUSTED_DOMAIN_HINTS = [
    "chinhphu.vn", "moet.gov.vn", "moh.gov.vn", "mps.gov.vn",
    "mic.gov.vn", "quochoi.vn", "baochinhphu.vn", "vietnamplus.vn",
    "vnanet.vn", "nhandan.vn", "tuoitre.vn", "thanhnien.vn",
    "vnexpress.net", " dantri.com.vn"
]


def domain_of(url):
    try:
        return urlparse(url).netloc.lower().replace("www.", "")
    except Exception:
        return ""


def source_priority(url):
    domain = domain_of(url)
    if any(h.strip() in domain for h in TRUSTED_DOMAIN_HINTS):
        return 0
    return 1


def search_web_evidence(query, max_results=8):
    query = re.sub(r"\s+", " ", str(query)).strip()
    if len(query) < 4:
        return [], "Từ khóa tìm kiếm quá ngắn."
    rss_url = (
        "https://news.google.com/rss/search?q=" + quote_plus(query) +
        "&hl=vi&gl=VN&ceid=VN:vi"
    )
    headers = {"User-Agent": "Mozilla/5.0 SocialSandboxAI/5.0"}
    try:
        response = requests.get(rss_url, headers=headers, timeout=12)
        response.raise_for_status()
        root = ET.fromstring(response.content)
        items = []
        for item in root.findall(".//item"):
            title = item.findtext("title", default="").strip()
            link = item.findtext("link", default="").strip()
            pubdate = item.findtext("pubDate", default="").strip()
            source_el = item.find("source")
            source = source_el.text.strip() if source_el is not None and source_el.text else domain_of(link)
            description = item.findtext("description", default="")
            description = re.sub(r"<[^>]+>", " ", description)
            description = html.unescape(re.sub(r"\s+", " ", description)).strip()
            if title and link:
                items.append({
                    "title": title, "url": link, "date": pubdate,
                    "source": source, "snippet": description[:500],
                    "priority": source_priority(link)
                })
        items.sort(key=lambda x: x["priority"])
        return items[:max_results], None
    except requests.exceptions.Timeout:
        return [], "Kết nối tìm kiếm quá thời gian chờ. Em có thể thử lại sau."
    except requests.exceptions.RequestException:
        return [], "Máy chủ không truy cập được dịch vụ tìm kiếm. Kiểm tra kết nối Internet của ứng dụng."
    except ET.ParseError:
        return [], "Dịch vụ tìm kiếm trả về dữ liệu không đọc được."
    except Exception:
        return [], "Đã xảy ra lỗi khi tìm kiếm. Hãy thử từ khóa ngắn và cụ thể hơn."


def make_search_query(content):
    claims = extract_claims(content, limit=3)
    if claims:
        return claims[0][:180]
    words = re.findall(r"[\wÀ-ỹĐđ]+", content)
    return " ".join(words[:18])


# ============================================================
# 3. LOCAL CHATBOT / INTENT ENGINE
# ============================================================
INTENT_PATTERNS = {
    "greeting": ["xin chào", "chào bạn", "hello", "hi", "alo", "bạn ơi"],
    "verify": ["kiểm chứng", "xác minh", "kiểm tra thông tin", "đối chiếu", "tin đúng"],
    "source": ["nguồn tin", "nguồn đáng tin", "tác giả", "nguồn chính thức", "bài gốc"],
    "misinformation": ["tin giả", "sai lệch", "deepfake", "thông tin sai", "tin sai sự thật"],
    "sharing": ["có nên chia sẻ", "đăng lại", "share", "chuyển tiếp"],
    "privacy": ["mật khẩu", "otp", "thông tin cá nhân", "địa chỉ nhà", "số căn cước"],
    "emotion": ["lo lắng", "hoang mang", "sợ", "tức giận", "không biết nên tin"],
    "school": ["nhà trường", "lịch học", "nghỉ học", "thông báo trường", "nhóm lớp"],
    "about": ["bạn là ai", "social sandbox", "bạn làm được gì", "hoạt động thế nào"]
}

INTENT_RESPONSES = {
    "greeting": "Chào em! Mình là Social Sandbox AI. Mình hỗ trợ phân tích dấu hiệu ngôn ngữ, đặt câu hỏi về nguồn và hướng dẫn đối chiếu bằng chứng.",
    "verify": "Hãy xác định khẳng định chính, tìm nguồn gốc, kiểm tra ngày đăng, tìm tài liệu gốc và đối chiếu với nguồn độc lập. Dấu hiệu ngôn ngữ chỉ là điểm bắt đầu, không phải kết luận.",
    "source": "Một nguồn cần được xem xét qua đơn vị chịu trách nhiệm, tác giả, ngày đăng, tài liệu gốc và khả năng kiểm tra độc lập. Hãy truy ngược về nguồn ban đầu thay vì chỉ đọc bài chia sẻ lại.",
    "misinformation": "Thông tin sai lệch là nội dung không chính xác hoặc gây hiểu lầm. Tiêu đề giật gân hay lời thúc giục chia sẻ là tín hiệu cần xem xét, nhưng chưa tự chứng minh nội dung sai.",
    "sharing": "Nếu chưa tìm được nguồn gốc hoặc bằng chứng đủ mạnh, lựa chọn thận trọng là chưa chia sẻ. Số lượt tương tác không chứng minh nội dung chính xác.",
    "privacy": "Không cung cấp mật khẩu, OTP, thông tin đăng nhập, địa chỉ nhà hoặc dữ liệu riêng tư cho người lạ. Chỉ dùng dữ liệu giả lập trong hoạt động này.",
    "emotion": "Khi nội dung khiến em lo lắng hoặc tức giận, hãy tạm dừng trước khi phản hồi. Tách điều bài viết khẳng định khỏi điều đã có bằng chứng xác nhận.",
    "school": "Với thông báo trường học, hãy kiểm tra kênh chính thức của nhà trường hoặc hỏi giáo viên phụ trách. Ảnh chụp màn hình và tin nhắn chuyển tiếp chưa đủ để xác nhận.",
    "about": "Mình là chatbot nội bộ của Social Sandbox AI. Mình dùng quy tắc ngôn ngữ, phân tích văn bản và hướng dẫn kiểm chứng. Tìm kiếm Internet được thực hiện ở mục Phân tích thông tin khi em bật chức năng này."
}


def detect_intent(text):
    low = normalize(text)
    scores = {}
    for intent, patterns in INTENT_PATTERNS.items():
        scores[intent] = sum(1 for p in patterns if p in low)
    best = max(scores, key=scores.get)
    return best if scores[best] else "fallback"


def offline_chat_reply(user_text):
    text = user_text.strip()
    lowered = normalize(text)
    if re.search(r"\b\d{8,}\b", text) or any(
        phrase in lowered for phrase in ["mật khẩu của tôi", "otp của tôi", "địa chỉ nhà tôi", "số thẻ của tôi"]
    ):
        return "Em không cần gửi thông tin cá nhân, mật khẩu hoặc mã OTP ở đây. Hãy chỉ gửi nội dung giả lập nhé."

    intent = detect_intent(text)
    if intent != "fallback":
        answer = INTENT_RESPONSES[intent]
        st.session_state.chat_memory.append({"intent": intent, "user": text})
        st.session_state.chat_memory = st.session_state.chat_memory[-12:]
        return answer

    result = analyze_content(text)
    if result["signals"]:
        names = ", ".join(x["category"] for x in result["signals"][:5])
        return (
            f"Mình nhận thấy một số tín hiệu cần xem xét: {names}. "
            "Đây chưa phải kết luận đúng hoặc sai. Em hãy xác định khẳng định chính, truy tìm nguồn gốc "
            "và đối chiếu bằng chứng độc lập. Em có thể dùng mục Phân tích thông tin để xem báo cáo."
        )
    return (
        "Mình chưa xác định rõ câu hỏi thuộc nhóm nào. Em có thể hỏi về nguồn tin, kiểm chứng, "
        "tin sai lệch hoặc gửi một đoạn văn bản giả lập để mình phân tích tín hiệu ngôn ngữ."
    )


# ============================================================
# 4. FICTIONAL ADAPTIVE SCENARIO ENGINE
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
    replies = []
    if any(k in text for k in ["nguồn", "bằng chứng", "ai đăng", "tác giả", "thông báo gốc"]):
        replies.append("Mình chưa thấy bài đăng gốc hoặc tài liệu đi kèm. Mình chỉ đọc nội dung được chia sẻ lại nên chưa xác định ai chịu trách nhiệm. Bạn nghĩ cần tìm tài liệu nào?")
    if any(k in text for k in ["kiểm tra", "xác minh", "đối chiếu", "chính thức", "nguồn độc lập"]):
        replies.append("Mình chưa đối chiếu với nguồn độc lập nào. Bạn sẽ ưu tiên kiểm tra kênh chính thức hay tìm bài đăng gốc trước?")
    if any(k in text for k in ["không tin", "chưa tin", "không chia sẻ", "chưa chia sẻ", "nghi ngờ"]):
        replies.append("Đó là lựa chọn thận trọng. Dấu hiệu cụ thể nào khiến bạn chưa muốn tin nội dung này?")
    if any(k in text for k in ["nhiều người", "đám đông", "bình luận", "lượt chia sẻ"]):
        replies.append("Có nhiều người nhắc đến, nhưng số lượt tương tác không chứng minh thông tin có bằng chứng. Em sẽ kiểm tra điều gì tiếp theo?")
    if any(k in text for k in ["ngày", "thời gian", "địa điểm", "hình ảnh", "video"]):
        replies.append("Bối cảnh thời gian, địa điểm và nguồn gốc rất quan trọng. Bạn có thể tìm bản đăng đầu tiên hoặc dữ liệu gốc không?")
    if not replies:
        replies.append("Mình chưa có thêm bằng chứng ngoài nội dung bài đăng. Bạn sẽ đặt câu hỏi nào cho người đăng trước khi đánh giá?")
    answer = replies[st.session_state.sim_turns % len(replies)]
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
        "**LƯU Ý:** Đây là phản hồi thử nghiệm dựa trên từ/cụm từ trong hội thoại, không phải thang đo đã chuẩn hóa."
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
      <div style="font-size:11px;font-weight:700;">CONTEXTUAL AI V5.0</div>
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
    st.caption("SOCIAL SANDBOX AI • CONTEXTUAL V5.0")

st.markdown("""
<div class="main-title">SOCIAL SANDBOX AI</div>
<div class="main-subtitle">CONTEXTUAL UNDERSTANDING • FACT CHECKING • DIGITAL LITERACY</div>
""", unsafe_allow_html=True)

# ============================================================
# PAGE 1 - OVERVIEW
# ============================================================
if page == "🏠 Tổng quan":
    st.markdown("""
    <div class="hero">
      <div style="font-size:13px;font-weight:800;">DIGITAL LITERACY LAB • V5.0</div>
      <h1>Hiểu ngữ cảnh – Kiểm chứng bằng chứng – Chia sẻ có trách nhiệm</h1>
      <p>Môi trường học tập mô phỏng giúp học sinh nhận diện tín hiệu bất thường,
      phân tích nội dung, tìm nguồn tham khảo và hình thành thói quen xác thực thông tin.</p>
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
    st.markdown('<div class="section-title">🧠 Các thành phần của hệ thống</div>', unsafe_allow_html=True)
    c1, c2 = st.columns(2)
    with c1:
        card("Contextual NLP", "Phân tách câu, trích xuất khẳng định, nhận diện dẫn nguồn, thời gian và tín hiệu ngôn ngữ.")
        card("Expanded Signal Engine", f"Thư viện {len(SIGNAL_GROUPS)} nhóm tín hiệu, dùng để gợi ý điểm cần kiểm tra.")
    with c2:
        card("Evidence Search", "Tìm kết quả tin tức liên quan qua Google News RSS, hiển thị nguồn, ngày đăng và liên kết.")
        card("Adaptive Learning", "Chatbot nội bộ, mô phỏng hội thoại và phản hồi kỹ năng xác thực thông tin.")
    st.info("Tìm kiếm Internet chỉ hoạt động khi máy chủ Streamlit có kết nối mạng. Nội dung bài đăng được gửi đến dịch vụ tìm kiếm khi em bật tính năng này.")
    st.warning("Hệ thống hỗ trợ sàng lọc và học tập; không tự động xác nhận một bài viết là thật hoặc giả. Cần đọc nguồn gốc và bằng chứng.")

# ============================================================
# PAGE 2 - INFORMATION ANALYSIS
# ============================================================
elif page == "🔍 Phân tích thông tin":
    st.markdown('<div class="section-title">🔍 Phân tích thông tin bằng Contextual AI</div>', unsafe_allow_html=True)
    card("Hướng dẫn", "Dán nội dung bài đăng. Hệ thống sẽ phân tích tín hiệu ngôn ngữ, cấu trúc câu, khẳng định có thể kiểm chứng và gợi ý truy tìm nguồn.")
    content = st.text_area("NỘI DUNG CẦN PHÂN TÍCH", height=230, placeholder="Dán nội dung giả lập hoặc bài viết cần xem xét...")
    col1, col2 = st.columns([1, 1])
    with col1:
        enable_web = st.checkbox("🌐 Tìm nguồn tham khảo trên Internet", value=True)
    with col2:
        max_sources = st.selectbox("Số kết quả tối đa", [5, 8, 10], index=1)
    custom_query = st.text_input("Từ khóa tìm kiếm (không bắt buộc)", placeholder="Để trống để hệ thống tự trích xuất khẳng định")
    if st.button("🚀 PHÂN TÍCH & KIỂM CHỨNG", use_container_width=True):
        if len(content.strip()) < 10:
            st.warning("Vui lòng nhập nội dung dài hơn 10 ký tự.")
        else:
            with st.spinner("Contextual AI đang phân tích văn bản..."):
                result = analyze_content(content)
            sources, search_error = [], None
            query = custom_query.strip() or make_search_query(content)
            if enable_web:
                with st.spinner("Đang tìm kiếm nguồn tham khảo trên Internet..."):
                    sources, search_error = search_web_evidence(query, max_sources)
            result["sources"] = sources
            result["search_query"] = query
            st.session_state.analysis_count += 1
            st.session_state.last_analysis = {"content": content, **result}
            st.markdown("### 📊 Kết quả phân tích")
            st.markdown(f"""
            <div class="light-card">
              <div class="card-title">Mức độ tín hiệu cần xem xét</div>
              <div style="font-size:42px;font-weight:900;color:{result['color']};">{result['score']}/100</div>
              <b style="color:{result['color']};">{html.escape(result['level'])}</b>
              <p>Điểm tín hiệu ngôn ngữ, không phải xác suất bài viết là tin giả.</p>
            </div>
            """, unsafe_allow_html=True)
            a, b, c = st.columns(3)
            a.metric("Điểm tín hiệu", f"{result['keyword_score']}/100")
            b.metric("Nhóm dấu hiệu", len(result["signals"]))
            c.metric("Cụm từ khớp", result["match_count"])

            st.markdown("### 🧠 Phân tích ngữ cảnh")
            for finding in result["context"]:
                st.write("• " + finding)

            st.markdown("### 🧾 Các khẳng định có thể kiểm chứng")
            if result["claims"]:
                for i, claim in enumerate(result["claims"], 1):
                    st.markdown(f"**{i}.** {claim}")
            else:
                st.info("Chưa trích xuất được câu có dạng khẳng định rõ ràng. Hãy kiểm tra thủ công.")

            st.markdown("### 🔎 Các nhóm tín hiệu phát hiện")
            if result["signals"]:
                for item in result["signals"]:
                    with st.expander(f"⚠️ {item['category']} — {len(item['keywords'])} cụm từ"):
                        st.write("**Cụm từ khớp:** " + ", ".join(item["keywords"]))
                        st.write(result["explanations"][item["category"]])
            else:
                st.info("Không phát hiện cụm từ thuộc thư viện hiện tại. Điều này không chứng minh nội dung chính xác.")

            st.markdown("### 🌐 Đối chiếu nguồn trên Internet")
            if enable_web:
                st.caption(f"Từ khóa tìm kiếm: {query}")
                if search_error:
                    st.warning(search_error)
                elif sources:
                    st.info("Các kết quả dưới đây là tài liệu tham khảo để đọc và đối chiếu, không phải bằng chứng tự động xác nhận bài đăng.")
                    for idx, item in enumerate(sources, 1):
                        priority_label = "Gợi ý ưu tiên kiểm tra" if item["priority"] == 0 else "Nguồn tham khảo"
                        with st.expander(f"{idx}. {item['title']}"):
                            st.write(f"**Nguồn:** {item['source']}")
                            st.write(f"**Ngày đăng:** {item['date'] or 'Không rõ'}")
                            st.write(f"**Phân loại:** {priority_label}")
                            if item["snippet"]:
                                st.write(item["snippet"])
                            st.markdown(f"[Mở bài viết gốc]({item['url']})")
                    st.caption("Ưu tiên nguồn cơ quan nhà nước, tài liệu gốc và báo chí có trách nhiệm. Luôn mở liên kết để kiểm tra nội dung đầy đủ, ngày đăng và bối cảnh.")
                else:
                    st.warning("Không tìm thấy kết quả phù hợp. Thử rút gọn từ khóa hoặc tìm bằng tên cơ quan/sự kiện cụ thể.")
            else:
                st.info("Em chưa bật tìm kiếm Internet. Phân tích hiện tại chỉ dựa trên văn bản được nhập và thư viện nội bộ.")

            st.markdown("### 🧭 Hướng dẫn kết luận")
            st.write("Hệ thống chưa tự kết luận đúng/sai. Sau khi đọc nguồn, hãy chọn một trạng thái phù hợp:")
            verdict = st.radio(
                "ĐÁNH GIÁ SAU KHI TỰ ĐỐI CHIẾU",
                ["Chưa đủ căn cứ", "Được nguồn đáng tin cậy hỗ trợ", "Đúng một phần", "Có dấu hiệu sai lệch", "Đã có bằng chứng bác bỏ"],
                key="analysis_verdict"
            )
            note = st.text_area("Ghi chú bằng chứng (không nhập dữ liệu cá nhân)", key="analysis_note", height=90)
            if st.button("💾 LƯU KẾT QUẢ PHÂN TÍCH", use_container_width=True):
                save_record(content, result["score"], "Phân tích: " + verdict + (" | " + note[:120] if note else ""))
                st.success("Đã lưu hoạt động vào thống kê phiên hiện tại.")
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
        "Xác định khẳng định chính mà bài đăng muốn người đọc tin.",
        "Truy tìm bài đăng gốc, tác giả và đơn vị chịu trách nhiệm.",
        "Kiểm tra ngày đăng, bối cảnh, tài liệu và bằng chứng gốc.",
        "Đối chiếu với nguồn độc lập hoặc cơ quan có thẩm quyền.",
        "Ghi lại điều đã biết, chưa biết và quyết định có chia sẻ hay không."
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
    st.caption("Contextual rules • Vietnamese text analysis • Conversation memory")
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
            st.write("- NLP quy tắc: tách câu, nhận diện tín hiệu và trích xuất câu khẳng định.")
            st.write("- Intent Engine: phân loại câu hỏi theo nhóm chủ đề.")
            st.write("- Contextual Engine: xem xét dẫn nguồn, thời gian, tương phản và ngữ cảnh.")
            st.write("- Evidence Search: tìm tài liệu tham khảo qua Google News RSS ở mục phân tích.")
            st.caption("Đây là hệ thống NLP/luật và tìm kiếm, chưa phải mô hình ngôn ngữ lớn có khả năng suy luận tổng quát.")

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
        reason_result = analyze_content(reason) if reason.strip() else None
        if question == "Kiểm tra nguồn và tìm thêm bằng chứng.":
            card("🌟 Phản hồi tích cực", "Em đã thể hiện thói quen tiếp nhận thông tin có trách nhiệm. Hãy tiếp tục đối chiếu nguồn và bằng chứng.")
        else:
            card("💡 Gợi ý cải thiện", "Em nên kiểm tra nguồn đăng tải, tác giả và bằng chứng trước khi đưa ra kết luận hoặc chia sẻ.")
        if reason.strip():
            card("Phân tích suy nghĩ", "Hệ thống đã nhận diện " + str(len(reason_result["signals"])) + " nhóm tín hiệu trong phần giải thích. Hãy tập trung vào lập luận và bằng chứng, không chỉ từ khóa.")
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
  SOCIAL SANDBOX AI • CONTEXTUAL AI & FACT VERIFICATION V5.0<br>
  Nền tảng hỗ trợ học tập, tư duy phản biện và năng lực số<br>
  Phiên bản thử nghiệm giáo dục – không thay thế hoạt động xác minh độc lập
</div>
""", unsafe_allow_html=True)
