import json
import os
import time
import streamlit as st
from bot import ask_bot, model as bot_model
from judge import judge, verdict, model as judge_model

st.set_page_config(page_title="Slice Bot QA - LLM Judge", page_icon="🧑‍⚖️", layout="wide")
st.title("🧑‍⚖️ Slice Bot QA Dashboard")
st.caption(f"App under test: Slice Bot ({bot_model})  •  Judge: {judge_model}")
bot_version = st.sidebar.radio("Bot version under test", ["v1", "v2"])

def load_json(path):
    with open(path, encoding="utf-8") as f:
        return json.load(f)


tab_live, tab_eval, tab_calib = st.tabs(["🔎 Live check", "📋 Run full eval", "🎯 Judge calibration"])

# ---------------- TAB 1: one question at a time ----------------
with tab_live:
    st.subheader("Grade one answer")
    question = st.text_input("Customer question", "Can you deliver to me at 10 pm on Saturday?")
    reference = st.text_area("Reference answer (the truth)",
                             "No. Delivery runs 12 pm to 9:30 pm, so 10 pm is too late.")
    manual = st.checkbox("Write the chatbot answer myself (tests the JUDGE instead of the bot)")
    manual_answer = st.text_area("Chatbot answer") if manual else ""

    if st.button("Run check", type="primary"):
        try:
            if manual:
                answer = manual_answer
            else:
                with st.spinner("Slice Bot is answering..."):
                        answer = ask_bot(question, bot_version)
            with st.spinner("Judge is grading..."):
                result = judge(question, reference, answer)
        except RuntimeError as e:
            st.error(f"Could not run: {e}")
        else:
            v = verdict(result["score"])
            st.markdown("**Chatbot answer:**")
            st.info(answer)
            col1, col2 = st.columns(2)
            col1.metric("Score", f"{result['score']} / 5")
            col2.metric("Verdict", v)
            if v == "PASS":
                st.success(f"Judge: {result['reasoning']}")
            else:
                st.error(f"Judge: {result['reasoning']}")

# ---------------- TAB 2: the whole eval dataset ----------------
with tab_eval:
    st.subheader("Run every question through the bot and the judge")
    cases = load_json("data/eval_questions.json")
    st.write(f"{len(cases)} test cases loaded from data/eval_questions.json")

    if st.button("Run full eval", type="primary"):
        rows = []
        progress = st.progress(0.0)
        for i, case in enumerate(cases, start=1):
            try:
                answer = ask_bot(case["question"], bot_version)
                result = judge(case["question"], case["reference"], answer)
                score, v, reasoning = result["score"], verdict(result["score"]), result["reasoning"]
            except RuntimeError as e:
                answer, score, v, reasoning = "-", None, "ERROR", str(e)
            rows.append({"ID": case["id"], "Category": case["category"], "Question": case["question"],
                         "Bot answer": answer, "Score": score, "Verdict": v, "Judge reasoning": reasoning})
            progress.progress(i / len(cases), text=f"{i} of {len(cases)} done")
            time.sleep(4)

        ran = [r for r in rows if r["Verdict"] != "ERROR"]
        passed = sum(r["Verdict"] == "PASS" for r in ran)
        c1, c2, c3 = st.columns(3)
        c1.metric("Pass rate", f"{passed / len(ran):.0%}" if ran else "-")
        c2.metric("Passed", f"{passed} / {len(ran)}")
        c3.metric("Errors (could not run)", len(rows) - len(ran))
        st.dataframe(rows)

# ---------------- TAB 3: can we trust the judge? ----------------
with tab_calib:
    st.subheader("Compare the judge with human scores")
    st.caption("Uses data/golden_set.json: pre-written answers with human scores.")

    if not os.path.exists("data/golden_set.json"):
        st.warning("data/golden_set.json not found. Create it first.")
    elif st.button("Run calibration", type="primary"):
        golden = load_json("data/golden_set.json")
        rows = []
        progress = st.progress(0.0)
        for i, case in enumerate(golden, start=1):
            try:
                result = judge(case["question"], case["reference"], case["answer"])
                judge_score, judge_v, reasoning = result["score"], verdict(result["score"]), result["reasoning"]
            except RuntimeError as e:
                judge_score, judge_v, reasoning = None, "ERROR", str(e)
            human_v = verdict(case["human_score"])
            agree = "⚠️" if judge_v == "ERROR" else ("✅" if judge_v == human_v else "❌")
            rows.append({"ID": case["id"], "Category": case["category"], "Answer": case["answer"],
                         "Human score": case["human_score"], "Judge score": judge_score,
                         "Human verdict": human_v, "Judge verdict": judge_v, "Agree": agree,
                         "Judge reasoning": reasoning})
            progress.progress(i / len(golden), text=f"{i} of {len(golden)} done")
            time.sleep(4)

        ran = [r for r in rows if r["Judge verdict"] != "ERROR"]
        agreed = sum(r["Judge verdict"] == r["Human verdict"] for r in ran)
        false_pass = sum(r["Judge verdict"] == "PASS" and r["Human verdict"] == "FAIL" for r in ran)
        false_fail = sum(r["Judge verdict"] == "FAIL" and r["Human verdict"] == "PASS" for r in ran)
        c1, c2, c3 = st.columns(3)
        c1.metric("Agreement with humans", f"{agreed / len(ran):.0%}" if ran else "-")
        c2.metric("False passes (dangerous)", false_pass)
        c3.metric("False fails", false_fail)
        st.dataframe(rows)