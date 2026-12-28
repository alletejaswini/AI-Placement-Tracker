import streamlit as st
import pandas as pd
import plotly.express as px
import runpy
import time

from pathlib import Path

from services.mock_ai import (
    generate_mock_questions,
    evaluate_mock_interview
)

from database.mock_operations import (
    create_mock_interview,
    get_mock_interview,
    get_mock_questions,
    save_mock_answer,
    submit_mock_interview,
    save_mock_evaluation,
    get_mock_history
)


# ==============================
# CONFIGURATION
# ==============================

student_id = st.session_state["student_id"]

topics = [
    "Python",
    "Java",
    "SQL",
    "DBMS",
    "Operating Systems",
    "Computer Networks",
    "DSA",
    "Artificial Intelligence",
    "Machine Learning",
    "Deep Learning",
    "Generative AI",
    "Natural Language Processing",
    "OOP",
    "Projects",
    "Communication",
    "Teamwork",
    "Leadership",
    "Problem Solving"
]


# ==============================
# SESSION STATE
# ==============================

if "mock_id" not in st.session_state:
    st.session_state.mock_id = None

if "question_index" not in st.session_state:
    st.session_state.question_index = 0

if "mock_notice" in st.session_state:
    st.info(st.session_state.pop("mock_notice"))


# ==============================
# TIMER
# ==============================

@st.fragment(run_every="1s")
def display_timer(mock_id, end_time):

    remaining = max(
        0,
        int(end_time - time.monotonic())
    )

    minutes, seconds = divmod(remaining, 60)

    if remaining > 300:

        st.info(
            f"⏳ Time Remaining: "
            f"{minutes:02d}:{seconds:02d}"
        )

    elif remaining > 0:

        st.warning(
            f"⏳ Time Remaining: "
            f"{minutes:02d}:{seconds:02d}"
        )

    else:

        st.error("Time is up!")

        interview = get_mock_interview(
            mock_id,
            student_id
        )

        if interview is None:
            return

        if interview["status"] != "In Progress":
            st.rerun()

        elif int(interview["remaining_seconds"]) <= 0:

            success = submit_mock_interview(
                mock_id,
                student_id
            )

            if success:

                st.session_state.mock_notice = (
                    "Time expired. Your saved answers "
                    "have been submitted."
                )

                st.rerun()


# ==============================
# DOWNLOAD REPORT
# ==============================

def generate_report(interview, questions):

    report = f"""
AI PLACEMENT TRACKER
MOCK INTERVIEW REPORT

Job Role: {interview['job_role']}
Company: {interview['company_name'] or 'General Practice'}
Interview Type: {interview['interview_type']}
Difficulty: {interview['difficulty']}
Total Questions: {interview['total_questions']}
Duration: {interview['duration_minutes']} minutes

Overall Score: {interview['total_score']}/100

OVERALL FEEDBACK

{interview['overall_feedback']}

STRENGTHS

{interview['strengths']}

AREAS FOR IMPROVEMENT

{interview['weaknesses']}

QUESTION-WISE REPORT

"""

    for question in questions:

        report += f"""
Question {question['question_number']}

Topic: {question['topic']}

{question['question_text']}

Your Answer:
{question['student_answer'] or 'Not Answered'}

Score: {question['score']}/10

Feedback:
{question['feedback']}

Sample Answer:
{question['sample_answer']}

Improvement Suggestions:
{question['improvement_suggestions']}

----------------------------------------

"""

    return report


# ==============================
# DISPLAY FINAL RESULTS
# ==============================

def display_results(interview, questions):

    st.header("🏆 Mock Interview Results")

    score = float(interview["total_score"])

    answered = sum(
        1 for question in questions
        if question["student_answer"]
    )

    total = len(questions)

    col1, col2, col3 = st.columns(3)

    col1.metric(
        "Overall Score",
        f"{score:.2f}/100",
        border=True
    )

    col2.metric(
        "Answered",
        f"{answered}/{total}",
        border=True
    )

    col3.metric(
        "Unanswered",
        total - answered,
        border=True
    )

    st.progress(
        score / 100,
        text=f"Performance: {score:.2f}%"
    )

    if score >= 85:

        st.success("Excellent performance!")

    elif score >= 65:

        st.info(
            "Good performance. Keep improving!"
        )

    else:

        st.warning(
            "Review your weaker topics and practice again."
        )

    st.divider()

    st.subheader("🤖 Overall AI Feedback")

    st.write(interview["overall_feedback"])

    col1, col2 = st.columns(2)

    with col1:

        st.subheader("💪 Strengths")

        st.success(interview["strengths"])

    with col2:

        st.subheader("📈 Areas to Improve")

        st.warning(interview["weaknesses"])

    st.divider()


    # QUESTION-WISE CHART

    st.subheader("📊 Question-wise Performance")

    df = pd.DataFrame(questions)

    df["score"] = pd.to_numeric(
        df["score"],
        errors="coerce"
    )

    df["Question"] = (
        "Q" + df["question_number"].astype(str)
    )

    fig = px.bar(
        df,
        x="Question",
        y="score",
        text="score",
        color="score",
        color_continuous_scale="RdYlGn",
        range_color=[0, 10],
        labels={
            "score": "Score out of 10"
        }
    )

    fig.update_yaxes(range=[0, 11])

    fig.update_layout(
        height=350,
        showlegend=False
    )

    st.plotly_chart(
        fig,
        width="stretch"
    )


    # INDIVIDUAL FEEDBACK

    st.divider()

    st.subheader("📝 Detailed Answer Review")

    for question in questions:

        number = question["question_number"]

        marks = question["score"]

        with st.expander(
            f"Question {number} — {marks}/10"
        ):

            st.write("**Question**")

            st.info(question["question_text"])

            st.write("**Your Answer**")

            st.write(
                question["student_answer"]
                or "Not Answered"
            )

            st.write("**AI Feedback**")

            st.write(question["feedback"])

            st.write("**Improvement Suggestions**")

            st.write(
                question["improvement_suggestions"]
            )

            st.write("**Sample Answer**")

            st.success(question["sample_answer"])


    # DOWNLOAD REPORT

    report = generate_report(
        interview,
        questions
    )

    st.download_button(
        "📥 Download Interview Report",
        data=report,
        file_name=(
            f"mock_interview_"
            f"{interview['mock_id']}.txt"
        ),
        mime="text/plain"
    )

    st.caption(
        "AI-generated scores are intended for practice. "
        "They do not predict actual hiring outcomes."
    )

    if st.button("Start Another Interview"):

        st.session_state.mock_id = None
        st.session_state.question_index = 0

        st.rerun()


# ==============================
# CONFIGURE MOCK INTERVIEW
# ==============================

def configure_interview():

    st.header("🎯 Start Mock Interview")

    st.caption(
        "Choose your interview preferences "
        "and test your preparation."
    )

    col1, col2 = st.columns(2)

    with col1:

        company = st.text_input(
            "Target Company (Optional)",
            max_chars=150,
            placeholder="Enter company name"
        )

        role = st.text_input(
            "Target Job Role",
            max_chars=150,
            placeholder="AI Engineer"
        )

        interview_type = st.selectbox(
            "Interview Type",
            [
                "Technical",
                "HR",
                "Behavioral",
                "Mixed"
            ]
        )

    with col2:

        difficulty = st.selectbox(
            "Difficulty",
            ["Easy", "Medium", "Hard"]
        )

        total_questions = st.selectbox(
            "Number of Questions",
            [5, 10, 15]
        )

        duration = st.selectbox(
            "Interview Duration",
            [10, 15, 20, 30, 45, 60],
            format_func=lambda x: f"{x} minutes"
        )

    selected_topics = st.multiselect(
        "Preferred Topics",
        topics,
        default=["Python", "SQL"]
    )

    st.divider()

    st.subheader("📋 Interview Instructions")

    st.write("• Questions appear one at a time.")
    st.write("• Previous and Next save your current answer.")
    st.write("• You can skip questions and return later.")
    st.write("• Unanswered questions receive zero marks.")
    st.write("• Feedback is available after submission.")
    st.write("• The timer continues if you leave the page.")
    st.write("• Save answers regularly before time expires.")

    st.caption(
        "Interview preferences and submitted answers "
        "are sent to Gemini. Avoid confidential information."
    )

    st.caption(
        "Questions are AI-generated practice material, "
        "not verified company interview questions."
    )

    if st.button(
        "🚀 Start Interview",
        type="primary"
    ):

        if not role.strip():

            st.warning("Enter your target job role.")
            return

        if (
            interview_type in ["Technical", "Mixed"]
            and not selected_topics
        ):

            st.warning("Select at least one topic.")
            return

        with st.spinner(
            "Gemini is preparing your interview..."
        ):

            questions = generate_mock_questions(
                company.strip(),
                role.strip(),
                interview_type,
                difficulty,
                total_questions,
                selected_topics
            )

            if questions:

                mock_id = create_mock_interview(
                    student_id,
                    company.strip(),
                    role.strip(),
                    interview_type,
                    difficulty,
                    total_questions,
                    duration,
                    questions
                )

                if mock_id is not None:

                    st.session_state.mock_id = mock_id

                    st.session_state.question_index = 0

                    st.rerun()


# ==============================
# ACTIVE INTERVIEW
# ==============================

def conduct_interview(interview, questions):

    mock_id = interview["mock_id"]

    remaining = int(
        interview["remaining_seconds"]
    )

    if remaining <= 0:

        success = submit_mock_interview(
            mock_id,
            student_id
        )

        if success:

            st.session_state.mock_notice = (
                "Time expired. Saved answers submitted."
            )

            st.rerun()

        return

    st.header("🎤 Interview in Progress")

    st.caption(
        f"{interview['job_role']} | "
        f"{interview['interview_type']} | "
        f"{interview['difficulty']}"
    )

    end_time = time.monotonic() + remaining

    display_timer(mock_id, end_time)

    total = len(questions)

    index = min(
        st.session_state.question_index,
        total - 1
    )

    current = questions[index]

    answered = sum(
        1 for q in questions
        if q["student_answer"]
    )

    st.progress(
        (index + 1) / total,
        text=f"Question {index + 1} of {total}"
    )

    col1, col2, col3 = st.columns(3)

    col1.metric(
        "Total Questions",
        total
    )

    col2.metric(
        "Saved Answers",
        answered
    )

    col3.metric(
        "Remaining",
        total - answered
    )

    st.divider()

    st.subheader(
        f"Question {index + 1}"
    )

    st.caption(
        f"{current['question_type']} | "
        f"{current['topic']}"
    )

    st.info(current["question_text"])

    answer_key = (
        f"mock_answer_{mock_id}_"
        f"{current['question_number']}"
    )

    answer = st.text_area(
        "Your Answer",
        value=current["student_answer"] or "",
        height=220,
        max_chars=5000,
        key=answer_key,
        placeholder="Type your answer here..."
    )


    # SAVE CURRENT ANSWER

    def save_current_answer():

        return save_mock_answer(
            mock_id,
            student_id,
            current["question_number"],
            answer
        )


    # NAVIGATION BUTTONS

    col1, col2, col3 = st.columns(3)

    with col1:

        if st.button(
            "⬅️ Previous",
            disabled=index == 0
        ):

            if save_current_answer():

                st.session_state.question_index -= 1

                st.rerun()

    with col2:

        if st.button("💾 Save Answer"):

            if save_current_answer():

                st.session_state.mock_notice = (
                    "Answer saved successfully."
                )

                st.rerun()

    with col3:

        if index < total - 1:

            if st.button(
                "Next ➡️",
                type="primary"
            ):

                if save_current_answer():

                    st.session_state.question_index += 1

                    st.rerun()

        else:

            st.caption("Final question")


    # SUBMIT INTERVIEW

    if index == total - 1:

        st.divider()

        st.warning(
            "After submission, answers cannot be changed."
        )

        confirm = st.checkbox(
            "I am ready to submit my interview.",
            key=f"confirm_mock_{mock_id}"
        )

        if st.button(
            "✅ Submit Interview",
            type="primary",
            disabled=not confirm
        ):

            if save_current_answer():

                success = submit_mock_interview(
                    mock_id,
                    student_id
                )

                if success:
                    st.rerun()

    st.divider()

    if st.button("Save and Exit"):

        if save_current_answer():

            st.session_state.mock_id = None
            st.session_state.question_index = 0

            st.rerun()


# ==============================
# FINAL AI EVALUATION
# ==============================

def evaluate_interview(interview, questions):

    st.header("✅ Interview Submitted")

    st.success("Your saved answers are ready for evaluation.")

    answered = sum(
        1 for question in questions
        if question["student_answer"]
    )

    st.write(
        f"Questions answered: {answered}/{len(questions)}"
    )

    if st.button(
        "🤖 Evaluate Complete Interview",
        type="primary"
    ):

        with st.spinner(
            "Gemini is evaluating your answers..."
        ):

            result = evaluate_mock_interview(
                interview["job_role"],
                interview["difficulty"],
                questions
            )

            if result:

                success = save_mock_evaluation(
                    interview["mock_id"],
                    student_id,
                    result
                )

                if success:
                    st.rerun()

    st.caption(
        "If AI evaluation fails, you can retry "
        "without answering the questions again."
    )

    if st.button("Back to Interview Setup"):

        st.session_state.mock_id = None
        st.rerun()


# ==============================
# MOCK INTERVIEW HISTORY
# ==============================

def display_mock_history():

    st.header("📊 Mock Interview History")

    history = get_mock_history(student_id)

    if history is None:

        st.warning("Unable to retrieve history.")
        return

    if not history:

        st.info("No mock interviews available.")
        return

    df = pd.DataFrame(history)

    evaluated = df[
        df["status"] == "Evaluated"
    ].copy()

    col1, col2, col3 = st.columns(3)

    col1.metric(
        "Total Interviews",
        len(df),
        border=True
    )

    if not evaluated.empty:

        evaluated["total_score"] = pd.to_numeric(
            evaluated["total_score"]
        )

        col2.metric(
            "Average Score",
            f"{evaluated['total_score'].mean():.2f}%",
            border=True
        )

        col3.metric(
            "Best Score",
            f"{evaluated['total_score'].max():.2f}%",
            border=True
        )

        chart_data = evaluated.sort_values("mock_id")

        fig = px.line(
            chart_data,
            x="mock_id",
            y="total_score",
            markers=True,
            title="Performance Progress",
            labels={
                "mock_id": "Interview ID",
                "total_score": "Score"
            }
        )

        fig.update_yaxes(range=[0, 100])

        st.plotly_chart(
            fig,
            width="stretch"
        )

    else:

        col2.metric("Average Score", "—", border=True)
        col3.metric("Best Score", "—", border=True)

    st.dataframe(
        df[
            [
                "mock_id",
                "job_role",
                "interview_type",
                "difficulty",
                "total_questions",
                "total_score",
                "status",
                "started_at"
            ]
        ],
        width="stretch",
        hide_index=True
    )

    choices = {
        item["mock_id"]:
        f'Interview {item["mock_id"]} - '
        f'{item["job_role"]} - '
        f'{item["status"]}'
        for item in history
    }

    selected_id = st.selectbox(
        "Select Interview",
        list(choices.keys()),
        format_func=lambda x: choices[x]
    )

    selected = get_mock_interview(
        selected_id,
        student_id
    )

    if selected is None:
        return

    if selected["status"] == "Evaluated":

        questions = get_mock_questions(
            selected_id,
            student_id
        )

        if questions:
            display_results(selected, questions)

    else:

        st.info(
            "Open Mock Interview Mode to resume "
            "or evaluate this interview."
        )


# ==============================
# MAIN MOCK INTERVIEW PAGE
# ==============================

def mock_interview_page():

    mock_id = st.session_state.mock_id

    if mock_id is None:

        history = get_mock_history(student_id)

        if history:

            unfinished = [
                item for item in history
                if item["status"] in [
                    "In Progress",
                    "Submitted"
                ]
            ]

            if unfinished:

                with st.expander(
                    "📂 Resume Previous Interviews"
                ):

                    for item in unfinished:

                        col1, col2 = st.columns([3, 1])

                        col1.write(
                            f"**{item['job_role']}** — "
                            f"{item['status']} "
                            f"(ID: {item['mock_id']})"
                        )

                        if col2.button(
                            "Open",
                            key=f"resume_{item['mock_id']}"
                        ):

                            st.session_state.mock_id = (
                                item["mock_id"]
                            )

                            st.session_state.question_index = 0

                            st.rerun()

        configure_interview()

        return

    interview = get_mock_interview(
        mock_id,
        student_id
    )

    questions = get_mock_questions(
        mock_id,
        student_id
    )

    if interview is None or not questions:

        st.error("Interview could not be loaded.")

        if st.button("Return to Setup"):

            st.session_state.mock_id = None
            st.rerun()

        return

    if interview["status"] == "In Progress":

        conduct_interview(interview, questions)

    elif interview["status"] == "Submitted":

        evaluate_interview(interview, questions)

    elif interview["status"] == "Evaluated":

        display_results(interview, questions)


# ==============================
# INTERVIEW MODE SELECTION
# ==============================

mode = st.radio(
    "Choose Interview Mode",
    [
        "🎯 Practice Mode",
        "🎤 Mock Interview",
        "📊 Mock History"
    ],
    horizontal=True
)

st.divider()


if mode == "🎯 Practice Mode":

    practice_file = Path(__file__).with_name(
        "practice_mode.py"
    )

    runpy.run_path(str(practice_file))


elif mode == "🎤 Mock Interview":

    mock_interview_page()


elif mode == "📊 Mock History":

    display_mock_history()