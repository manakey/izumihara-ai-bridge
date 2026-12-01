import os
import time
import requests
import scratchattach as sa

USERNAME = os.environ["SCRATCH_USER"]
SESSION_ID = os.environ["SESSION_ID"]
WORKER_URL = os.environ["WORKER_URL"]
PROJECT_ID = "1445948295"

CHARS = (
    "あいうえおかきくけこさしすせそたちつてとなにぬねのはひふへほまみむめもやゆよらりるれろわをん"
    "アイウエオカキクケコサシスセソタチツテトナニヌネノハヒフヘホマミムメモヤユヨラリルレロワヲン"
    "がぎぐげござじずぜぞだぢづでどばびぶべぼぱぴぷぺぽ"
    "ガギグゲゴザジズゼゾダヂヅデドバビブベボパピプペポ"
    "っゃゅょッャュョー0123456789、。！？ "
)

# 3桁統一（100〜250）
def encode_text(text):
    res = []
    for c in text:
        idx = CHARS.find(c)
        if idx != -1:
            num = idx + 100
            res.append(f"{num:03d}")
    return "".join(res)[:255]

def decode_text(num_str):
    res = []
    for i in range(0, len(num_str), 3):
        chunk = num_str[i:i+3]
        if len(chunk) == 3 and chunk.isdigit():
            idx = int(chunk) - 100
            if 0 <= idx < len(CHARS):
                res.append(CHARS[idx])
    return "".join(res)

print("1. Scratchへセッションログイン中...", flush=True)
session = sa.login_by_id(SESSION_ID, username=USERNAME)
print("2. クラウド変数サーバーへ接続中...", flush=True)
cloud = session.connect_cloud(PROJECT_ID)
print("3. 接続完了！質問を待機しています...", flush=True)

start_time = time.time()
last_q = ""

while time.time() - start_time < 19800:
    try:
        # クラウド変数の最新値を取得
        q_num = str(cloud.get_var("質問"))
        if q_num and q_num != "0" and q_num != last_q:
            last_q = q_num
            q_text = decode_text(q_num)
            print(f"【受信】数字={q_num} -> 文字={q_text}", flush=True)

            # Cloudflare Workersへ送信
            r = requests.post(WORKER_URL, json={"prompt": q_text}, timeout=15)
            ans_text = r.json().get("reply", "つうしんエラーです")
            print(f"【AI回答】{ans_text}", flush=True)

            # 回答を数値化して書き込み
            ans_num = encode_text(ans_text)
            cloud.set_var("回答", ans_num if ans_num else "100")
            time.sleep(0.3)
            cloud.set_var("質問", "0")
            last_q = "0"
            print("【送信完了】Scratchへ書き込みました", flush=True)
    except Exception as e:
        print(f"【エラー発生】{e}", flush=True)
    
    time.sleep(1.5)
