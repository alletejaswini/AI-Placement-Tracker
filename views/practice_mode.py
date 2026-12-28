import streamlit as st
import pandas as pd
import plotly.express as px

from database.interview_operations import (
    save_question,
    save_practice,
    get_interview_history,
    get_interview_questions
)

from services.interview_ai import (
    generate_interview_question,
    evaluate_interview_answer
)


# ==============================
# CONFIGURATION
# ==============================

student_id = st.session_state["student_id"]

question_types = [
    "Technical",
    "HR",
    "Behavioral"
]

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
    "Problem Solving",
    "Leadership",
    "Self Introduction"
]

difficulties = [
    "Easy",
    "Medium",
    "Hard"
]


# ==============================
# PAGE HEADER
# ==============================

st.title("🎤 AI Interview Preparation")

st.caption(
    "Practice interviews, receive AI feedback "
    "and improve your performance."
)

st.divider()


# ==============================
# SESSION STATE
# ==============================

if "active_question" not in st.session_state:
    st.session_state.active_question = None

if "evaluation" not in st.session_state:
    st.session_state.evaluation = None

if "attempt_number" not in st.session_state:
    st.session_state.attempt_number = 0


# ==============================
# START NEW PRACTICE
# ==============================

def start_practice(question):

    st.session_state.active_question = question

    st.session_state.evaluation = None

    st.session_state.attempt_number += 1


# ==============================
# DISPLAY AI FEEDBACK
# ==============================

def display_evaluation(result):

    st.divider()

    st.subheader("📊 Interview Evaluation")

    score = result["score"]

    st.metric(
        "Your Practice Score",
        f"{score:.2f} / 10",
        border=True
    )

    st.progress(
        score / 10,
        text=f"{score * 10:.1f}%"
    )

    if score >= 8:

        st.success(
            "Excellent performance! Keep practicing."
        )

    elif score >= 6:

        st.info(
            "Good attempt. Review the suggestions."
        )

    else:

        st.warning(
            "Revise the concepts and try again."
        )

    st.subheader("💬 AI Feedback")

    st.write(result["feedback"])

    st.subheader("📈 Improvement Suggestions")

    st.write(
        result["improvement_suggestions"]
    )

    st.subheader("📝 Sample Answer")

    st.write(result["sample_answer"])

    st.caption(
        "AI-generated scores are for practice "
        "and may not reflect actual hiring decisions."
    )


# ==============================
# LOAD INTERVIEW HISTORY
# ==============================

history = get_interview_history(student_id)

questions = get_interview_questions(student_id)


# ==============================
# PERFORMANCE METRICS
# ==============================

if history is not None:

    scored_attempts = [
        float(item["score"])
        for item in history
        if item["score"] is not None
    ]

    average_score = (
        sum(scored_attempts) / len(scored_attempts)
        if scored_attempts else None
    )

    best_score = (
        max(scored_attempts)
        if scored_attempts else None
    )

    col1, col2, col3 = st.columns(3)

    col1.metric(
        "🎤 Total Attempts",
        len(history),
        border=True
    )

    col2.metric(
        "📈 Average Score",
        f"{average_score:.2f}/10"
        if average_score is not None
        else "—",
        border=True
    )

    col3.metric(
        "🏆 Best Score",
        f"{best_score:.2f}/10"
        if best_score is not None
        else "—",
        border=True
    )

else:

    st.warning("Interview history is unavailable.")


st.divider()


# ==============================
# INTERVIEW TABS
# ==============================

tab1, tab2, tab3 = st.tabs(
    [
        "🎤 Mock Interview",
        "📚 Question Bank",
        "📊 Practice History"
    ]
)


# ==============================
# TAB 1 - MOCK INTERVIEW
# ==============================

with tab1:

    st.subheader("Configure Your Interview")

    col1, col2 = st.columns(2)

    with col1:

        company_name = st.text_input(
            "Target Company (Optional)",
            placeholder="Enter company name",
            max_chars=150
        )

        job_role = st.text_input(
            "Target Job Role",
            placeholder="AI Engineer",
            max_chars=150
        )

        question_type = st.selectbox(
            "Interview Type",
            question_types
        )

    with col2:

        topic = st.selectbox(
            "Interview Topic",
            topics
        )

        difficulty = st.selectbox(
            "Difficulty Level",
            difficulties,
            index=1
        )

    st.caption(
        "AI-generated practice questions are not verified "
        "past interview questions from a company."
    )


    # GENERATE QUESTION

    if st.button(
        "✨ Generate Interview Question",
        type="primary"
    ):

        if not job_role.strip():

            st.warning("Please enter a job role.")

        else:

            with st.spinner(
                "Preparing your interview question..."
            ):

                question_text = generate_interview_question(
                    company_name.strip(),
                    job_role.strip(),
                    question_type,
                    topic,
                    difficulty
                )

                if question_text:

                    question_id = save_question(
                        student_id,
                        company_name.strip() or None,
                        job_role.strip(),
                        question_type,
                        topic,
                        question_text,
                        difficulty
                    )

                    if question_id is not None:

                        start_practice(
                            {
                                "question_id": question_id,
                                "company_name": company_name.strip(),
                                "job_role": job_role.strip(),
                                "question_type": question_type,
                                "topic": topic,
                                "difficulty": difficulty,
                                "question_text": question_text
                            }
                        )

                        st.rerun()


    # DISPLAY CURRENT QUESTION

    current = st.session_state.active_question

    if current is not None:

        st.divider()

        st.subheader("🧑‍💼 Interview Question")

        st.caption(
            f"{current['job_role']} | "
            f"{current['question_type']} | "
            f"{current['topic']} | "
            f"{current['difficulty']}"
        )

        st.info(current["question_text"])

        answer_key = (
            f"answer_{current['question_id']}_"
            f"{st.session_state.attempt_number}"
        )

        student_answer = st.text_area(
            "Your Answer",
            height=200,
            max_chars=5000,
            placeholder="Type your answer here...",
            key=answer_key,
            disabled=st.session_state.evaluation is not None
        )

        st.caption(
            "Your answer will be sent to Gemini for evaluation. "
            "Avoid entering passwords or confidential details."
        )


        # EVALUATE ANSWER

        if st.button(
            "🤖 Evaluate My Answer",
            type="primary",
            disabled=st.session_state.evaluation is not None
        ):

            if not student_answer.strip():

                st.warning(
                    "Please enter your answer first."
                )

            else:

                with st.spinner(
                    "Gemini is evaluating your answer..."
                ):

                    result = evaluate_interview_answer(
                        current["question_text"],
                        student_answer,
                        current["question_type"],
                        current["difficulty"],
                        current["job_role"]
                    )

                    if result is not None:

                        practice_id = save_practice(
                            student_id=student_id,
                            question_id=current["question_id"],
                            student_answer=student_answer,
                            ai_feedback=result["feedback"],
                            sample_answer=result["sample_answer"],
                            improvement_suggestions=(
                                result["improvement_suggestions"]
                            ),
                            score=result["score"]
                        )

                        if practice_id is not None:

                            st.session_state.evaluation = result

                            st.rerun()

                        else:

                            st.warning(
                                "Evaluation completed, but "
                                "the attempt could not be saved."
                            )

                            display_evaluation(result)


        # DISPLAY RESULT

        if st.session_state.evaluation is not None:

            display_evaluation(
                st.session_state.evaluation
            )

            if st.button("🔄 Practice Again"):

                start_practice(current)

                st.rerun()


    else:

        st.info(
            "Generate a question or choose one "
            "from the Question Bank."
        )


# ==============================
# TAB 2 - QUESTION BANK
# ==============================

with tab2:

    st.subheader("📚 Saved Interview Questions")

    if questions is None:

        st.warning("Unable to load questions.")

    elif not questions:

        st.info("No saved questions available.")

    else:

        question_df = pd.DataFrame(questions)

        col1, col2 = st.columns(2)

        with col1:

            filter_type = st.selectbox(
                "Filter by Interview Type",
                ["All"] + question_types
            )

        with col2:

            filter_difficulty = st.selectbox(
                "Filter by Difficulty",
                ["All"] + difficulties
            )

        filtered_questions = question_df.copy()

        if filter_type != "All":

            filtered_questions = filtered_questions[
                filtered_questions["question_type"]
                == filter_type
            ]

        if filter_difficulty != "All":

            filtered_questions = filtered_questions[
                filtered_questions["difficulty"]
                == filter_difficulty
            ]

        st.metric(
            "Available Questions",
            len(filtered_questions)
        )

        st.dataframe(
            filtered_questions[
                [
                    "question_id",
                    "job_role",
                    "question_type",
                    "topic",
                    "difficulty",
                    "question_text",
                    "source"
                ]
            ],
            width="stretch",
            hide_index=True,
            column_config={
                "question_id": "ID",
                "job_role": "Job Role",
                "question_type": "Type",
                "topic": "Topic",
                "difficulty": "Difficulty",
                "question_text": "Question",
                "source": "Source"
            }
        )

        if not filtered_questions.empty:

            question_options = {
                row["question_id"]:
                f'{row["topic"]} - {row["question_text"][:80]}'
                for row in filtered_questions.to_dict("records")
            }

            selected_question = st.selectbox(
                "Choose a question to practice",
                options=list(question_options.keys()),
                format_func=lambda x: question_options[x],
                index=None,
                placeholder="Choose a question"
            )

            if selected_question is not None:

                chosen = next(
                    question for question in questions
                    if question["question_id"] == selected_question
                )

                st.info(chosen["question_text"])

                if st.button("Practice This Question"):

                    start_practice(chosen)

                    st.session_state["practice_loaded"] = True

                    st.rerun()

        if st.session_state.pop("practice_loaded", False):

            st.success(
                "Question loaded! Open the Mock Interview tab."
            )


# ==============================
# TAB 3 - PRACTICE HISTORY
# ==============================

with tab3:

    st.subheader("📊 Interview Performance")

    if history is None:

        st.warning("Unable to load practice history.")

    elif not history:

        st.info(
            "Complete your first mock interview "
            "to view your performance."
        )

    else:

        history_df = pd.DataFrame(history)

        history_df["score"] = pd.to_numeric(
            history_df["score"],
            errors="coerce"
        )

        history_df["attempted_at"] = pd.to_datetime(
            history_df["attempted_at"]
        )

        chart_data = history_df.dropna(
            subset=["score"]
        ).sort_values(
            ["attempted_at", "practice_id"]
        ).copy()

        if not chart_data.empty:

            chart_data["Attempt"] = range(
                1,
                len(chart_data) + 1
            )

            fig = px.line(
                chart_data,
                x="Attempt",
                y="score",
                markers=True,
                title="Interview Score Progress",
                labels={
                    "score": "Score out of 10"
                },
                color_discrete_sequence=["#6366F1"]
            )

            fig.update_yaxes(
                range=[0, 10]
            )

            fig.update_xaxes(
                dtick=1
            )

            st.plotly_chart(
                fig,
                width="stretch"
            )


        # HISTORY TABLE

        st.subheader("Previous Attempts")

        st.dataframe(
            history_df[
                [
                    "practice_id",
                    "job_role",
                    "topic",
                    "difficulty",
                    "score",
                    "attempted_at"
                ]
            ],
            width="stretch",
            hide_index=True,
            column_config={
                "practice_id": "ID",
                "job_role": "Job Role",
                "topic": "Topic",
                "difficulty": "Difficulty",
                "score": "Score",
                "attempted_at": "Attempted At"
            }
        )


        # DETAILED FEEDBACK

        st.divider()

        st.subheader("Review Previous Answers")

        history_options = {
            item["practice_id"]:
            f'Attempt {item["practice_id"]} - '
            f'{item["topic"]} - '
            f'{item["attempted_at"]}'
            for item in history
        }

        selected_attempt = st.selectbox(
            "Select Previous Attempt",
            options=list(history_options.keys()),
            format_func=lambda x: history_options[x]
        )

        attempt = next(
            item for item in history
            if item["practice_id"] == selected_attempt
        )

        st.write("**Interview Question**")

        st.info(attempt["question_text"])

        st.write("**Your Answer**")

        st.write(attempt["student_answer"])

        st.write("**AI Feedback**")

        st.write(
            attempt["ai_feedback"] or "Not evaluated"
        )

        st.write("**Improvement Suggestions**")

        st.write(
            attempt["improvement_suggestions"]
            or "Not available"
        )

        st.write("**Sample Answer**")

        st.write(
            attempt["sample_answer"] or "Not available"
        )