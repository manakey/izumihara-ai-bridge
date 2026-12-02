import os
import time
import requests
import scratchattach as sa

USERNAME = os.environ["SCRATCH_USER"]
SESSION_ID = os.environ["SESSION_ID"]
WORKER_URL = os.environ["WORKER_URL"]
PROJECT_ID = "1445948295"

# Scratch側の「文字表」リスト（100番目〜250番目）と完全一致する文字一覧
CHARS = (
    "あいうえおかきくけこさしすせそたちつてとなにぬねのはひふへほまみむめもやゆよらりるれろわをん"
    "アイウエオカキクケコサシスセソタチツテトナニヌネノハヒフヘホマミムメモヤユヨラリルレロワヲン"
    "がぎぐげござじずぜぞだぢづでどばびぶべぼぱぴぷぺぽ"
    "ガギグゲゴザジズゼゾダヂヅデドバビブベボパピプペポ"
    "っゃゅょッャュョー0123456789、。！？ "
)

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
cloud.set_var("質問", "0")
cloud.set_var("回答", "0")
time.sleep(2.0) # Scratchサーバーに0が完全に反映されるまで2秒待つ
processed_q = "0"

# 5時間30分（19800秒）稼働して次の定期実行へバトンタッチ
while time.time() - start_time < 19800:
    try:
        q_num = str(cloud.get_var("質問"))
        if q_num == "0":
            processed_q = "0"
        elif q_num and q_num != processed_q:
            processed_q = q_num
            q_text = decode_text(q_num)
            print(f"【受信】{q_text}", flush=True)

            r = requests.post(WORKER_URL, json={"prompt": q_text}, timeout=60)
            ans_text = r.json().get("reply", "つうしんエラーです")
            print(f"【AI回答】{ans_text}", flush=True)

            ans_num = encode_text(ans_text)
            if not ans_num:
                ans_num = "100"
            print(f"【送信数値】{ans_num}", flush=True)
            cloud.set_var("回答", ans_num)
            time.sleep(1.0)
            cloud.set_var("質問", "0")
            print("【送信完了】次の質問を待機します", flush=True)
    except Exception as e:
        print(f"【エラー発生】{e}", flush=True)
    
    time.sleep(1.0)
