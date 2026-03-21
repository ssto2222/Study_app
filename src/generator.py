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
    return text.replace('\n', '').replace('\r', '').strip()

def load_custom_tricks():
    """CSVからカスタムひっかけを読み込む"""
    path = "data/past_tricks.csv"
    if not os.path.exists(path): return {}
    try:
        df = pd.read_csv(path)
        return df.set_index('correct')[['wrong', 'explanation_note']].to_dict('index')
    except: return {}

def fetch_and_process_true_false(hourei_no, law_name, difficulty="B"):
    """◯×問題の生成"""
    articles = _get_articles_from_egov(hourei_no)
    custom_tricks = load_custom_tricks()
    questions = []

    for art in articles:
        title, text = _extract_text(art)
        if len(text) < 30: continue

        q_text, is_correct, exp = text, "◯", "条文通りの正しい記述です。"
        applied = False

        # ひっかけロジック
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

def fetch_and_process_selection(hourei_no, law_name, difficulty="B"):
    """選択式（穴埋め）問題の生成"""
    articles = _get_articles_from_egov(hourei_no)
    custom_tricks = load_custom_tricks()
    questions = []

    for art in articles:
        title, text = _extract_text(art)
        if len(text) < 50: continue

        # 穴埋め候補（数字、重要語句）を探す
        keys = list(custom_tricks.keys()) + list(BASE_TRICKS.keys())
        pattern = r"(\d+(?:日|ヶ月|年|回|%)|" + "|".join(keys) + ")"
        matches = list(dict.fromkeys(re.findall(pattern, text)))

        if matches:
            target = random.choice(matches)
            # 選択肢の生成
            choices = [target]
            if target in custom_tricks:
                choices.append(custom_tricks[target]['wrong'])
            
            # 汎用ダミーの追加
            dummies = ["7日", "10日", "14日", "30日", "厚生労働大臣", "労働基準監督署長"]
            random.shuffle(dummies)
            for d in dummies:
                if d != target and d not in choices and len(choices) < 4:
                    choices.append(d)
            
            random.shuffle(choices)
            
            # 問題文の加工
            masked_text = text.replace(target, " 【 A 】 ", 1)
            
            questions.append({
                "law_name": law_name, "article_title": title, "quiz_type": "selection",
                "question_text": masked_text, 
                "answer_data": {"holes": [{"label": "A", "answer": target, "choices": choices}]},
                "difficulty_rank": difficulty, "is_past_exam": (target in custom_tricks)
            })
    return questions

def _get_articles_from_egov(hourei_no):
    url = f"https://elaws.e-gov.go.jp/api/1/lawdata/{hourei_no}"
    try:
        res = requests.get(url, timeout=10)
        return BeautifulSoup(res.content, "xml").find_all("Article")[:40]
    except: return []

def _extract_text(article_tag):
    title = article_tag.find("ArticleTitle").text if article_tag.find("ArticleTitle") else ""
    raw = "".join([el.text for el in article_tag.find_all(["Sentence", "ItemSentence"])])
    return normalize_text(title), normalize_text(raw)
