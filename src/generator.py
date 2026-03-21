import requests
import re
import random
import pandas as pd
import os
from bs4 import BeautifulSoup

# 基本的なひっかけ辞書
BASE_TRICKS = {
    "10日": "7日",
    "14日": "10日",
    "30日": "14日",
    "5日": "10日",
    "20日": "14日",
    "しなければならない": "することができる",
    "することができる": "しなければならない",
    "遅滞なく": "直ちに",
    "直ちに": "速やかに"
}

def kanji_to_int(text):
    """漢数字を算用数字に変換（十、百、千対応）"""
    kanji = {'一':1, '二':2, '三':3, '四':4, '五':5, '六':6, '七':7, '八':8, '九':9}
    units = {'十':10, '百':100, '千':1000}
    
    def replace_match(match):
        s = match.group(0)
        res, tmp = 0, 0
        for char in s:
            if char in kanji: tmp = kanji[char]
            elif char in units:
                unit = units[char]
                if tmp == 0: tmp = 1
                res += tmp * unit
                tmp = 0
        res += tmp
        return str(res)
    return re.sub(r'[一二三四五六七八九十百千]+', replace_match, text)

def normalize_text(text):
    """全角数字・漢数字の正規化と整形"""
    if not text: return ""
    text = text.translate(str.maketrans('０１２３４５６７８９', '0123456789'))
    text = kanji_to_int(text)
    # 不要な改行を消し、スペースを整える
    return text.replace('\n', '').replace('\r', '').replace(' ', '').strip()

def load_custom_tricks():
    """CSVからカスタムひっかけを読み込む（Tipsカラム対応版）"""
    path = "data/past_tricks.csv"
    if not os.path.exists(path): return {}
    try:
        df = pd.read_csv(path)
        # correctをキーに、wrong, note, tipsを辞書化
        return df.set_index('correct').to_dict('index')
    except: return {}

def generate_dynamic_tips(text, custom_info=None):
    """条文の内容から動的にTipsを生成する"""
    if custom_info and 'tips' in custom_info and pd.notna(custom_info['tips']):
        return custom_info['tips']
    
    if "厚生労働大臣" in text:
        return "💡 権限の主体（大臣、局長、署長）の入れ替えに注意してください。"
    if "届出" in text:
        return "💡 「届出」か「許可・認可」か、事前か事後かを区別しましょう。"
    if any(x in text for x in ["日", "月", "年"]):
        return "💡 数字（期間）のひっかけが予想されます。正確な数字を思い出しましょう。"
    return "💡 条文の語尾（〜できる、〜ねばならない）まで精読しましょう。"

def fetch_and_process_true_false(hourei_no, law_name, difficulty="B"):
    """◯×問題の生成（Tips対応）"""
    articles = _get_articles_from_egov(hourei_no)
    custom_tricks = load_custom_tricks()
    questions = []

    for art in articles:
        title, text = _extract_text(art)
        if len(text) < 30: continue

        q_text, is_correct, exp = text, "◯", "条文通りの正しい記述です。"
        applied_custom_info = None
        applied = False

        # ひっかけロジック
        for kor, info in custom_tricks.items():
            if kor in text and random.random() > 0.4:
                q_text = text.replace(kor, info['wrong'], 1)
                is_correct = "×"
                note = info['explanation_note'] if pd.notna(info['explanation_note']) else ""
                exp = f"正しくは「{kor}」ですが、「{info['wrong']}」とされています。{note}"
                applied_custom_info = info
                applied = True
                break
        
        # カスタムが適用されなかった場合、基本辞書を適用
        if not applied:
            for kor, wrg in BASE_TRICKS.items():
                if kor in text and random.random() > 0.5:
                    q_text = text.replace(kor, wrg, 1)
                    is_correct = "×"
                    exp = f"正しくは「{kor}」ですが、「{wrg}」とされています。"
                    applied = True
                    break

        questions.append({
            "law_name": law_name, 
            "article_title": title, 
            "quiz_type": "true_false",
            "question_text": q_text, 
            "answer_data": {
                "correct_answer": is_correct, 
                "explanation": exp,
                "tips": generate_dynamic_tips(text, applied_custom_info)
            },
            "difficulty_rank": difficulty, 
            "is_past_exam": applied
        })
    return questions

def fetch_and_process_selection(hourei_no, law_name, difficulty="B"):
    """選択式（穴埋め）問題の生成（Tips対応）"""
    articles = _get_articles_from_egov(hourei_no)
    custom_tricks = load_custom_tricks()
    questions = []

    for art in articles:
        title, text = _extract_text(art)
        if len(text) < 50: continue

        keys = list(custom_tricks.keys()) + list(BASE_TRICKS.keys())
        pattern = r"(\d+(?:日|ヶ月|年|回|%)|" + "|".join(re.escape(k) for k in keys) + ")"
        matches = list(dict.fromkeys(re.findall(pattern, text)))

        if matches:
            target = random.choice(matches)
            applied_custom_info = custom_tricks.get(target)
            
            choices = [target]
            if target in custom_tricks:
                choices.append(custom_tricks[target]['wrong'])
            
            # 汎用ダミー
            dummies = ["7日", "10日", "14日", "30日", "厚生労働大臣", "労働基準監督署長", "することができる", "しなければならない"]
            random.shuffle(dummies)
            for d in dummies:
                if d != target and d not in choices and len(choices) < 4:
                    choices.append(d)
            
            random.shuffle(choices)
            masked_text = text.replace(target, " 【 A 】 ", 1)
            
            questions.append({
                "law_name": law_name, 
                "article_title": title, 
                "quiz_type": "selection",
                "question_text": masked_text, 
                "answer_data": {
                    "holes": [{"label": "A", "answer": target, "choices": choices}],
                    "tips": generate_dynamic_tips(text, applied_custom_info)
                },
                "difficulty_rank": difficulty, 
                "is_past_exam": (target in custom_tricks)
            })
    return questions

def _get_articles_from_egov(hourei_no):
    url = f"https://elaws.e-gov.go.jp/api/1/lawdata/{hourei_no}"
    try:
        res = requests.get(url, timeout=10)
        res.raise_for_status()
        return BeautifulSoup(res.content, "xml").find_all("Article")[:40]
    except Exception as e:
        print(f"e-Gov API Error: {e}")
        return []

def _extract_text(article_tag):
    title = article_tag.find("ArticleTitle").text if article_tag.find("ArticleTitle") else ""
    # 項(Paragraph)や号(Item)も含めてテキストを統合
    text_elements = article_tag.find_all(["Sentence", "ItemSentence"])
    raw = "".join([el.text for el in text_elements])
    return normalize_text(title), normalize_text(raw)
