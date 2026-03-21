import requests
import re
import random
import pandas as pd
import os
from bs4 import BeautifulSoup

# --- 基本的なひっかけ辞書（CSVがない場合のフォールバック） ---
BASE_TRICKS = {
    "しなければならない": "することができる",
    "することができる": "しなければならない",
    "遅滞なく": "直ちに",
    "直ちに": "速やかに"
}

def load_custom_tricks():
    """CSVからカスタムひっかけ辞書を読み込む"""
    path = "data/past_tricks.csv"
    if not os.path.exists(path):
        return {}
    try:
        df = pd.read_csv(path)
        # correct列をキー、wrong列と説明を値にした辞書を作成
        return df.set_index('correct')[['wrong', 'explanation_note']].to_dict('index')
    except Exception:
        return {}

def fetch_and_process_true_false(hourei_no, law_name, difficulty="B"):
    """◯×問題（過去問ひっかけ重視）の生成"""
    articles = _get_articles_from_egov(hourei_no)
    custom_tricks = load_custom_tricks()
    questions = []

    for art in articles:
        title, text = _extract_text(art)
        if len(text) < 30 or len(text) > 300: continue

        q_text = text
        is_correct = "◯"
        explanation = "条文通りの正しい記述です。"

        # --- ひっかけ生成ロジック ---
        applied_trick = False
        
        # 1. まずCSVのカスタム辞書（過去問論点）を優先チェック
        for correct, data in custom_tricks.items():
            if correct in text and random.random() > 0.3:
                q_text = text.replace(correct, data['wrong'], 1)
                is_correct = "×"
                explanation = f"【過去問論点】正しくは「{correct}」ですが、「{data['wrong']}」とされています。({data['explanation_note']})"
                applied_trick = True
                break
        
        # 2. カスタム辞書に該当がない場合、基本辞書を適用
        if not applied_trick:
            for correct, wrong in BASE_TRICKS.items():
                if correct in text and random.random() > 0.5:
                    q_text = text.replace(correct, wrong, 1)
                    is_correct = "×"
                    explanation = f"「{wrong}」ではなく、正しくは「{correct}」です。"
                    applied_trick = True
                    break

        questions.append({
            "law_name": law_name,
            "article_title": title,
            "quiz_type": "true_false",
            "question_text": q_text,
            "answer_data": {"correct_answer": is_correct, "explanation": explanation},
            "difficulty_rank": difficulty,
            "is_past_exam": applied_trick # ひっかけが適用されたら過去問類似フラグを立てる
        })
    return questions

# --- 共通補助関数 ---
def _get_articles_from_egov(hourei_no):
    url = f"https://elaws.e-gov.go.jp/api/1/lawdata/{hourei_no}"
    res = requests.get(url)
    soup = BeautifulSoup(res.content, "xml")
    return soup.find_all("Article")[:40]

def _extract_text(article_tag):
    title = article_tag.find("ArticleTitle").text if article_tag.find("ArticleTitle") else ""
    text = "".join([el.text for el in article_tag.find_all(["Sentence", "ItemSentence"])])
    return title, text

# (fetch_and_process_selection もここに同様に実装...)
def fetch_and_process_selection(hourei_no, law_name, difficulty="B"):
    """穴埋め問題（選択式）の生成"""
    articles = _get_articles_from_egov(hourei_no)
    custom_tricks = load_custom_tricks()
    questions = []

    for art in articles:
        title, text = _extract_text(art)
        if len(text) < 50: continue

        # 1. 穴埋め候補の抽出
        # CSVにある重要語句、または数値表現をマッチさせる
        custom_keys = list(custom_tricks.keys())
        pattern = r"([0-9０-９一二三四五六七八九十百千万]+(?:日|ヶ月|箇月|年|分|割|パーセント)|" + "|".join(custom_keys + list(BASE_TRICKS.keys())) + ")"
        
        matches = list(dict.fromkeys(re.findall(pattern, text)))
        
        if len(matches) >= 1:
            # 重要語句（CSVにあるもの）を優先してターゲットにする
            priority_matches = [m for m in matches if m in custom_keys]
            other_matches = [m for m in matches if m not in custom_keys]
            targets = (priority_matches + other_matches)[:3] # 最大3箇所

            # 穴埋めデータと中略テキストの生成
            masked_text, holes = _create_selection_data(text, targets, custom_tricks)
            
            questions.append({
                "law_name": law_name,
                "article_title": title,
                "quiz_type": "selection",
                "question_text": masked_text,
                "answer_data": {"holes": holes},
                "difficulty_rank": difficulty,
                "is_past_exam": any(t in custom_keys for t in targets)
            })
    return questions

def _create_selection_data(text, targets, custom_tricks):
    """中略テキストと穴埋め詳細（選択肢含む）を生成"""
    holes = []
    display_segments = []
    
    for i, t in enumerate(targets):
        label = f"【空欄{chr(65+i)}】"
        
        # 文脈の切り出し（前後30文字）
        idx = text.find(t)
        start, end = max(0, idx-30), min(len(text), idx+len(t)+30)
        segment = text[start:end].replace(t, label, 1)
        display_segments.append(segment)
        
        # --- 選択肢の生成ロジック ---
        choices = [t] # 正解を入れる
        
        # 過去問辞書に「誤りの語」があれば優先的にダミーに入れる
        if t in custom_tricks:
            choices.append(custom_tricks[t]['wrong'])
            
        # 残りの枠を汎用ダミーで埋める（5択にする）
        generic_dummies = ["7日", "14日", "30日", "遅滞なく", "速やかに", "厚生労働大臣", "労働基準監督署長"]
        random.shuffle(generic_dummies)
        for d in generic_dummies:
            if d != t and d not in choices and len(choices) < 5:
                choices.append(d)
        
        random.shuffle(choices)
        holes.append({"label": label, "answer": t, "choices": choices})
        
    final_text = " ...（中略）... ".join(display_segments)
    return final_text, holes
