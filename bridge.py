import os
import time
import requests
import scratchattach as sa

USERNAME = os.environ["SCRATCH_USER"]
PASSWORD = os.environ["SCRATCH_PASS"]
WORKER_URL = os.environ["WORKER_URL"]
PROJECT_ID = "1445948295"

# Scratch側の「文字表」リストと完全に一致させる文字一覧（10番目〜99番目に対応）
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
            # 2桁の数字（10〜99）に変換。256桁制限のため最大120文字まで
            num = idx + 10
            if num <= 99:
                res.append(f"{num:02d}")
    return "".join(res)[:250]

def decode_text(num_str):
    res = []
    for i in range(0, len(num_str), 2):
        chunk = num_str[i:i+2]
        if len(chunk) == 2 and chunk.isdigit():
            idx = int(chunk) - 10
            if 0 <= idx < len(CHARS):
                res.append(CHARS[idx])
    return "".join(res)

session = sa.login(USERNAME, PASSWORD)
cloud = session.connect_cloud(PROJECT_ID)
print("泉原AI ブリッジ起動完了")

start_time = time.time()
last_q = ""

# 5時間30分（19800秒）稼働して自動終了
while time.time() - start_time < 19800:
    try:
        q_num = str(cloud.get_var("質問"))
        if q_num and q_num != "0" and q_num != last_q:
            last_q = q_num
            q_text = decode_text(q_num)
            print(f"質問受信: {q_text}")

            # Cloudflare Workersへ送信
            r = requests.post(WORKER_URL, json={"prompt": q_text}, timeout=15)
            ans_text = r.json().get("reply", "つうしんエラーです")
            print(f"AI回答: {ans_text}")

            # 回答を数値化して書き込み
            ans_num = encode_text(ans_text)
            cloud.set_var("回答", ans_num if ans_num else "10")
            time.sleep(0.2)
            cloud.set_var("質問", "0")
            last_q = "0"
    except Exception as e:
        print(f"エラー: {e}")
    
    time.sleep(1.5)
