import requests
import re
from bs4 import BeautifulSoup

def fetch_and_process_law(hourei_no, law_name):
    url = f"https://elaws.e-gov.go.jp/api/1/lawdata/{hourei_no}"
    res = requests.get(url)
    soup = BeautifulSoup(res.content, "xml")
    
    questions = []
    # 実際は全条文ループさせるが、ここではサンプルとして20条まで
    for art in soup.find_all("Article")[:20]:
        title = art.find("ArticleTitle").text if art.find("ArticleTitle") else ""
        text = "".join([s.text for s in art.find_all("Sentence")])
        
        # 数値抽出パターン
        pattern = r"(\d+日|\d+ヶ月|\d+年|\d+分の\d+|\d+割|\d+パーセント)"
        matches = list(dict.fromkeys(re.findall(pattern, text)))
        
        if matches:
            masked = text
            ans = {}
            for i, m in enumerate(matches):
                label = f"【空欄{i+1}】"
                masked = masked.replace(m, label)
                ans[label] = m
            questions.append({
                "law_name": law_name, "article_title": title,
                "question_text": masked, "answer_json": ans
            })
    return questions
