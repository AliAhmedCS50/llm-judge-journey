import json
import time
from bot import ask_bot             # the app under test
from judge import judge, verdict    # the QA judge

with open("data/eval_questions.json", encoding="utf-8") as f:
    test_cases = json.load(f)

passed = 0
error_count = 0
for case in test_cases:
    try:
        answer = ask_bot(case["question"])                             # 1. bot answers LIVE
        result = judge(case["question"], case["reference"], answer)    # 2. judge grades it
    except RuntimeError as e:                                          # Gemini too busy
        error_count += 1
        print(f"[{case['id']}] {case['category']}: ERROR ({e})\n")
        continue                                                       # skip to the next case

    v = verdict(result["score"])                                       # 3. our code decides
    if v == "PASS":
        passed += 1
    print(f"[{case['id']}] {case['category']}: {v} (score {result['score']})")
    print(f"   Q:     {case['question']}")
    print(f"   Bot:   {answer.strip()}")
    print(f"   Judge: {result['reasoning']}\n")
    time.sleep(4)   # small pause to stay inside free-tier limits

ran = len(test_cases) - error_count
print(f"Chatbot passed {passed} of {ran} questions ({error_count} could not run)")