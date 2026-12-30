
from datetime import date
import pandas as pd
import streamlit as st

from database.preparation_operations import (
    get_topics,
    add_topic,
    update_topic,
    get_daily_goals,
    add_study_goal,
    update_goal_status
)


def show_preparation_page():

    st.title("📚 Preparation Tracker")
    st.write("Track your subjects, topics and daily study progress.")

    student_id = st.session_state["student_id"]

    topics = get_topics(student_id) or []

    # OVERVIEW
    st.subheader("Preparation Overview")

    total_topics = len(topics)
    completed = sum(1 for t in topics if t["status"] == "Completed")
    pending = sum(1 for t in topics if t["status"] == "Pending")
    in_progress = sum(1 for t in topics if t["status"] == "In Progress")

    c1, c2, c3, c4 = st.columns(4)
    c1.metric("Total Topics", total_topics)
    c2.metric("Completed", completed)
    c3.metric("In Progress", in_progress)
    c4.metric("Pending", pending)

    if total_topics:
        progress = completed / total_topics
        st.progress(progress)
        st.caption(f"Overall Completion: {progress:.0%}")

    st.divider()

    # ADD TOPIC
    st.subheader("➕ Add Preparation Topic")

    with st.form("add_topic_form", clear_on_submit=True):

        subject = st.text_input("Subject")
        topic_name = st.text_input("Topic Name")

        col1, col2, col3 = st.columns(3)

        with col1:
            status = st.selectbox(
                "Status",
                ["Pending", "In Progress", "Completed"]
            )

        with col2:
            difficulty = st.selectbox(
                "Difficulty",
                ["Easy", "Medium", "Hard"]
            )

        with col3:
            study_minutes = st.number_input(
                "Study Minutes",
                min_value=0,
                value=0,
                step=15
            )

        notes = st.text_area("Notes")

        submitted = st.form_submit_button("Save Topic")

        if submitted:
            if not subject.strip() or not topic_name.strip():
                st.warning("Please enter both subject and topic name.")
            else:
                result = add_topic(
                    student_id,
                    subject.strip(),
                    topic_name.strip(),
                    status,
                    difficulty,
                    int(study_minutes),
                    notes.strip()
                )

                if result:
                    st.success("Topic added successfully!")
                    st.rerun()

    st.divider()

    # VIEW TOPICS
    st.subheader("📖 Your Preparation Topics")

    if topics:
        display_data = pd.DataFrame(topics)

        st.dataframe(
            display_data[
                [
                    "subject",
                    "topic_name",
                    "status",
                    "difficulty",
                    "study_minutes",
                    "notes"
                ]
            ],
            use_container_width=True,
            hide_index=True
        )

        st.divider()

        # UPDATE TOPIC
        st.subheader("✏️ Update Topic")

        topic_options = {
            f"{t['subject']} - {t['topic_name']} (#{t['topic_id']})": t
            for t in topics
        }

        selected_label = st.selectbox(
            "Select Topic to Update",
            list(topic_options.keys())
        )

        selected_topic = topic_options[selected_label]

        with st.form("update_topic_form"):

            upd_subject = st.text_input(
                "Subject",
                value=selected_topic["subject"]
            )

            upd_topic = st.text_input(
                "Topic Name",
                value=selected_topic["topic_name"]
            )

            col1, col2, col3 = st.columns(3)

            with col1:
                statuses = ["Pending", "In Progress", "Completed"]
                upd_status = st.selectbox(
                    "Status",
                    statuses,
                    index=statuses.index(selected_topic["status"])
                )

            with col2:
                difficulties = ["Easy", "Medium", "Hard"]
                upd_difficulty = st.selectbox(
                    "Difficulty",
                    difficulties,
                    index=difficulties.index(selected_topic["difficulty"])
                )

            with col3:
                upd_minutes = st.number_input(
                    "Study Minutes",
                    min_value=0,
                    value=int(selected_topic["study_minutes"]),
                    step=15
                )

            upd_notes = st.text_area(
                "Notes",
                value=selected_topic.get("notes") or ""
            )

            update_submitted = st.form_submit_button("Update Topic")

            if update_submitted:
                if not upd_subject.strip() or not upd_topic.strip():
                    st.warning("Subject and topic name are required.")
                else:
                    result = update_topic(
                        selected_topic["topic_id"],
                        student_id,
                        upd_subject.strip(),
                        upd_topic.strip(),
                        upd_status,
                        upd_difficulty,
                        int(upd_minutes),
                        upd_notes.strip()
                    )

                    if result:
                        st.success("Topic updated!")
                        st.rerun()

    else:
        st.info("No preparation topics added yet. Add your first topic above.")

    st.divider()

    # DAILY STUDY GOALS
    st.subheader("🎯 Daily Study Goals")

    goal_date = st.date_input("Select Study Date", value=date.today())

    daily_goals = get_daily_goals(student_id, goal_date) or []

    if daily_goals:
        st.dataframe(
            pd.DataFrame(daily_goals),
            use_container_width=True,
            hide_index=True
        )

        goal_options = {
            f"#{g['plan_id']} - {g['subject']} - {g['topic_name']}": g
            for g in daily_goals
        }

        selected_goal_label = st.selectbox(
            "Select Goal to Update",
            list(goal_options.keys())
        )

        selected_goal = goal_options[selected_goal_label]

        new_status = st.selectbox(
            "Update Goal Status",
            ["Pending", "In Progress", "Completed"],
            index=["Pending", "In Progress", "Completed"].index(
                selected_goal["status"]
            )
        )

        if st.button("Save Goal Status"):
            if update_goal_status(
                selected_goal["plan_id"],
                student_id,
                new_status
            ):
                st.success("Study goal updated!")
                st.rerun()

    else:
        st.info("No study goals scheduled for this date.")

    if topics:
        st.subheader("➕ Add Daily Study Goal")

        topic_options = {
            f"{t['subject']} - {t['topic_name']}": t["topic_id"]
            for t in topics
        }

        with st.form("add_goal_form"):

            selected_topic = st.selectbox(
                "Choose Topic",
                list(topic_options.keys())
            )

            goal_minutes = st.number_input(
                "Planned Study Minutes",
                min_value=10,
                max_value=720,
                value=60,
                step=10
            )

            priority = st.selectbox(
                "Priority",
                ["High", "Medium", "Low"]
            )

            goal_submitted = st.form_submit_button("Add Study Goal")

            if goal_submitted:
                result = add_study_goal(
                    student_id,
                    topic_options[selected_topic],
                    goal_date,
                    int(goal_minutes),
                    priority
                )

                if result:
                    st.success("Daily study goal added!")
                    st.rerun()


show_preparation_page()
