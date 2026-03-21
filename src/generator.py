import requests
import re
import random
import pandas as pd
import os
from bs4 import BeautifulSoup

# 基本的なひっかけ（CSVがない場合のフォールバック）
BASE_TRICKS = {
    "10日": "7日",
    "14日": "10日",
    "30日": "14日",
    "しなければならない": "することができる",
    "することができる": "しなければならない"
}

def kanji_to_int(text):
    """漢数字を算用数字に変換（十、百、千の位を考慮）"""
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
    """テキスト全体の正規化（数字・空白・改行）"""
    if not text: return ""
    text = text.translate(str.maketrans('０１２３４５６７８９', '0123456789'))
    text = kanji_to_int(text)
    return text.replace('\n', '').replace('\r', '').strip()

def load_custom_tricks():
    path = "data/past_tricks.csv"
    if not os.path.exists(path): return {}
    try:
        df = pd.read_csv(path)
        return df.set_index('correct')[['wrong', 'explanation_note']].to_dict('index')
    except: return {}

def fetch_and_process_true_false(hourei_no, law_name, difficulty="B"):
    articles = _get_articles_from_egov(hourei_no)
    custom_tricks = load_custom_tricks()
    questions = []

    for art in articles:
        title, text = _extract_text(art)
        if len(text) < 30: continue

        q_text, is_correct, exp = text, "◯", "条文通りの正しい記述です。"
        applied = False

        # ひっかけロジック（カスタム優先）
        target_tricks = {**BASE_TRICKS, **{k: v['wrong'] for k, v in custom_tricks.items()}}
        for kor, wrg in target_tricks.items():
            if kor in text and random.random() > 0.4:
                q_text = text.replace(kor, wrg, 1)
                is_correct = "×"
                note = custom_tricks[kor]['explanation_note'] if kor in custom_tricks else ""
                exp = f"正しくは「{kor}」ですが、「{wrg}」とされています。{note}"
                applied = True
                break

        questions.append({
            "law_name": law_name, "article_title": title, "quiz_type": "true_false",
            "question_text": q_text, "answer_data": {"correct_answer": is_correct, "explanation": exp},
            "difficulty_rank": difficulty, "is_past_exam": applied
        })
    return questions

def _get_articles_from_egov(hourei_no):
    url = f"https://elaws.e-gov.go.jp/api/1/lawdata/{hourei_no}"
    res = requests.get(url)
    return BeautifulSoup(res.content, "xml").find_all("Article")[:50]

def _extract_text(article_tag):
    title = article_tag.find("ArticleTitle").text if article_tag.find("ArticleTitle") else ""
    raw = "".join([el.text for el in article_tag.find_all(["Sentence", "ItemSentence"])])
    return normalize_text(title), normalize_text(raw)