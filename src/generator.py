import requests
import re
import random
from bs4 import BeautifulSoup

# --- 設定：社労士試験の頻出論点キーワード ---
# これらが含まれる条文を優先的に抽出し、穴埋めやひっかけの対象にします
IMPORTANT_KEYWORDS = {
    "役職・機関": ["厚生労働大臣", "都道府県労働局長", "労働基準監督署長", "公共職業安定所長", "社会保険労務士"],
    "手続き": ["届出なければならない", "許可を受けなければならない", "認可を受けなければならない", "承認を受けなければならない"],
    "時期": ["遅滞なく", "あらかじめ", "速やかに", "直ちに"],
    "数値": ["過半数", "3分の2", "2分の1", "10日", "14日", "30日", "1年", "2年", "5年"]
}

def fetch_and_process_selection(hourei_no, law_name, difficulty="B"):
    """穴埋め問題（選択式）の生成"""
    articles = _get_articles_from_egov(hourei_no)
    questions = []

    for art in articles:
        title, text = _extract_text(art)
        if not text: continue

        # 数値や重要語句を抽出
        pattern = r"([0-9０-９一二三四五六七八九十百千万]+(?:日|ヶ月|箇月|年|分|割|パーセント)|" + "|".join(IMPORTANT_KEYWORDS["時期"] + IMPORTANT_KEYWORDS["役職・機関"]) + ")"
        matches = list(dict.fromkeys(re.findall(pattern, text)))
        
        if len(matches) >= 1:
            # 最大3箇所に絞り、中略を入れる
            targets = matches[:3]
            masked_text, holes = _create_selection_data(text, targets)
            
            questions.append({
                "law_name": law_name,
                "article_title": title,
                "quiz_type": "selection",
                "question_text": masked_text,
                "answer_data": {"holes": holes},
                "difficulty_rank": difficulty
            })
    return questions

def fetch_and_process_true_false(hourei_no, law_name, difficulty="B"):
    """◯×問題（択一式）の生成"""
    articles = _get_articles_from_egov(hourei_no)
    questions = []

    # ひっかけ変換辞書
    tricks = {"届出": "許可", "許可": "承認", "遅滞なく": "直ちに", "厚生労働大臣": "都道府県労働局長"}

    for art in articles:
        title, text = _extract_text(art)
        if len(text) < 20 or len(text) > 200: continue # 長すぎる/短すぎる条文は避ける

        q_text = text
        is_correct = "◯"
        explanation = "条文通りの正しい記述です。"

        # 50%の確率で「×」の問題（ひっかけ）を作成
        if random.random() > 0.5:
            for original, fake in tricks.items():
                if original in text:
                    q_text = text.replace(original, fake)
                    is_correct = "×"
                    explanation = f"「{fake}」ではなく、正しくは「{original}」です。"
                    break

        questions.append({
            "law_name": law_name,
            "article_title": title,
            "quiz_type": "true_false",
            "question_text": q_text,
            "answer_data": {"correct_answer": is_correct, "explanation": explanation},
            "difficulty_rank": difficulty
        })
    return questions

# --- 内部補助関数 ---

def _get_articles_from_egov(hourei_no):
    url = f"https://elaws.e-gov.go.jp/api/1/lawdata/{hourei_no}"
    res = requests.get(url)
    soup = BeautifulSoup(res.content, "xml")
    return soup.find_all("Article")[:30] # 負荷軽減のため30条まで

def _extract_text(article_tag):
    title = article_tag.find("ArticleTitle").text if article_tag.find("ArticleTitle") else ""
    text_elements = article_tag.find_all(["Sentence", "ItemSentence"])
    text = "".join([el.text for el in text_elements])
    return title, text

def _create_selection_data(text, targets):
    holes = []
    masked_text = text
    
    # 穴埋め箇所の前後25文字を抽出して「中略」でつなぐ（可読性向上）
    display_segments = []
    
    for i, t in enumerate(targets):
        label = f"【空欄{chr(65+i)}】"
        
        # 中略用セグメント作成
        idx = masked_text.find(t)
        start, end = max(0, idx-25), min(len(masked_text), idx+len(t)+25)
        display_segments.append(masked_text[start:end].replace(t, label))
        
        # ダミー選択肢（5択）の作成
        choices = _generate_choices(t)
        holes.append({"label": label, "answer": t, "choices": choices})
        
    final_text = " ...（中略）... ".join(display_segments)
    return final_text, holes

def _generate_choices(correct_val):
    """正解に基づいたダミー選択肢を生成（5択）"""
    dummies = ["10日", "14日", "30日", "遅滞なく", "あらかじめ", "都道府県労働局長"]
    # 正解が数値なら数値を、語句なら語句を優先的に混ぜるロジック
    choices = [correct_val]
    random.shuffle(dummies)
    for d in dummies:
        if d != correct_val and len(choices) < 5:
            choices.append(d)
    random.shuffle(choices)
    return choices