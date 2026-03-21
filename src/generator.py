import requests
import re
from bs4 import BeautifulSoup

def fetch_and_process_law(hourei_no, law_name):
    """
    e-Gov APIから法令XMLを取得し、数値箇所をマスキングして問題データを生成する。
    """
    url = f"https://elaws.e-gov.go.jp/api/1/lawdata/{hourei_no}"
    
    try:
        response = requests.get(url, timeout=10)
        response.raise_for_status()
    except Exception as e:
        raise Exception(f"APIリクエスト失敗: {e}")

    soup = BeautifulSoup(response.content, "xml")
    
    # 法令が取得できているか確認
    if not soup.find("LawTitle"):
        raise Exception("法令データが見つかりませんでした。法令番号を確認してください。")

    questions = []

    # 法令の各条文（Article）をループ
    articles = soup.find_all("Article")
    
    for art in articles:
        # 条番号（例：第一条）を取得
        article_title_tag = art.find("ArticleTitle")
        article_title = article_title_tag.text if article_title_tag else ""
        
        # 条文内の全てのテキスト要素（Sentence, Column等）を抽出して結合
        # 項目（Item）や表（Table）の中身も拾うように設計
        text_elements = art.find_all(["Sentence", "Column", "ItemSentence"])
        full_text = "".join([el.text for el in text_elements])
        
        if not full_text:
            continue

        # --- 正規表現による数値抽出ロジック ---
        # 1. 半角数字・全角数字・漢数字に対応
        # 2. 日、ヶ月、箇月、年、パーセント、割、分（分数）を対象
        # 3. 前後の文脈を考慮して、単なる「1」などは拾わないように調整
        pattern = r"([0-9０-９一二三四五六七八九十百千万]+(?:日|ヶ月|箇月|年|分の[0-9０-９一二三四五六七八九十百千万]+|割|パーセント))"
        
        # 重複を排除しつつ出現順にリスト化
        raw_matches = re.findall(pattern, full_text)
        matches = list(dict.fromkeys(raw_matches))

        # 条番号（第一条など）自体がマッチしてしまった場合は除外するガード
        matches = [m for m in matches if m != article_title]

        if matches:
            masked_text = full_text
            answer_json = {}
            
            for i, match in enumerate(matches):
                label = f"【空欄{i+1}】"
                # 文中の該当箇所をラベル（【空欄1】等）に置換
                # 1番目のマッチのみ置換することで、同じ数字が複数あっても個別対応可能にする
                masked_text = masked_text.replace(match, label, 1)
                answer_json[label] = match
            
            questions.append({
                "law_name": law_name,
                "article_title": article_title,
                "question_text": masked_text,
                "answer_json": answer_json
            })

    return questions

def clean_text(text):
    """
    必要に応じて改行や余計な空白を削除する補助関数
    """
    return text.replace('\n', '').replace(' ', '').strip()