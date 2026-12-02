from flask import session

TEXT = {
    "en": {
        "site_title": "Campus Lost & Found",
        "hi": "Hi, {name}",
        "post_item": "Post an item",
        "log_in": "Log in",
        "log_out": "Log out",
        "sign_up": "Sign up",
        "footer": "Student project, not an official Korea University service.",
        "no_posts": "No posts yet.",
        "lost": "LOST",
        "found": "FOUND",
        "signup_title": "Sign up",
        "name": "Name",
        "email": "Email",
        "password": "Password",
        "password_hint": "Password (6+ characters)",
        "create_account": "Create account",
        "login_title": "Log in",
        "post_title": "Post an item",
        "q_type": "Did you lose it or find it?",
        "opt_lost": "I lost something",
        "opt_found": "I found something",
        "q_category": "What type of item?",
        "q_location": "Location",
        "q_date": "Date",
        "q_details": "Details (color, brand, marks)",
        "details_placeholder": "Example: black case, small scratch on the back",
        "submit": "Submit",
        "results_saved": "Your post was saved",
        "results_heading": "Possible matches (score {threshold}+)",
        "score": "Score {score} / 100",
        "contact": "Contact: {contact}",
        "no_matches": "No matches yet. Check back later when more items are posted.",
        "back_all": "Back to all posts",
        "flash_login_first": "Please log in first.",
        "flash_signup_invalid": "Enter a name, a valid email, and a password of 6+ characters.",
        "flash_email_taken": "That email is already registered.",
        "flash_account_created": "Account created. Please log in.",
        "flash_wrong_login": "Wrong email or password.",
        "flash_form_invalid": "Please fill in the form correctly.",
    },
    "ko": {
        "site_title": "캠퍼스 분실물 센터",
        "hi": "{name}님, 안녕하세요",
        "post_item": "물건 등록하기",
        "log_in": "로그인",
        "log_out": "로그아웃",
        "sign_up": "회원가입",
        "footer": "학생 프로젝트이며 고려대학교 공식 서비스가 아닙니다.",
        "no_posts": "아직 게시글이 없습니다.",
        "lost": "분실",
        "found": "습득",
        "signup_title": "회원가입",
        "name": "이름",
        "email": "이메일",
        "password": "비밀번호",
        "password_hint": "비밀번호 (6자 이상)",
        "create_account": "계정 만들기",
        "login_title": "로그인",
        "post_title": "물건 등록하기",
        "q_type": "잃어버렸나요, 발견했나요?",
        "opt_lost": "물건을 잃어버렸어요",
        "opt_found": "물건을 발견했어요",
        "q_category": "물건 종류",
        "q_location": "장소",
        "q_date": "날짜",
        "q_details": "상세 설명 (색상, 브랜드, 특징)",
        "details_placeholder": "예: 검은색 케이스, 뒷면에 작은 흠집",
        "submit": "등록",
        "results_saved": "게시글이 저장되었습니다",
        "results_heading": "일치 가능성이 있는 게시글 (점수 {threshold}점 이상)",
        "score": "점수 {score} / 100",
        "contact": "연락처: {contact}",
        "no_matches": "아직 일치하는 게시글이 없습니다. 다른 게시글이 올라오면 다시 확인해 주세요.",
        "back_all": "전체 게시글 보기",
        "flash_login_first": "먼저 로그인해 주세요.",
        "flash_signup_invalid": "이름, 올바른 이메일, 6자 이상의 비밀번호를 입력해 주세요.",
        "flash_email_taken": "이미 등록된 이메일입니다.",
        "flash_account_created": "계정이 만들어졌습니다. 로그인해 주세요.",
        "flash_wrong_login": "이메일 또는 비밀번호가 올바르지 않습니다.",
        "flash_form_invalid": "양식을 올바르게 작성해 주세요.",
    },
}

# Korean names for item types, campuses and buildings (display only).
# Add real building names here once your teammate updates PLACES in matching.py.
NAMES_KO = {
    "Accessories": "액세서리",
    "Electronic devices": "전자기기",
    "Bags": "가방",
    "Clothing": "의류",
    "Keys": "열쇠",
    "Wallet / cards": "지갑/카드",
    "Others": "기타",
}


def t(key, **kwargs):
    """Return the text for `key` in the current language (English if missing)."""
    lang = session.get("lang", "en")
    text = TEXT.get(lang, TEXT["en"]).get(key) or TEXT["en"].get(key, key)
    return text.format(**kwargs) if kwargs else text


def tc(name):
    """Translate an item type, campus or building name for display."""
    if session.get("lang") == "ko":
        return NAMES_KO.get(name, name)
    return name
