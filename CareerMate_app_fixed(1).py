
import streamlit as st
import sqlite3
import hashlib
import secrets
import hmac
import os
from datetime import datetime
from google import genai
from google.genai import types

# ==========================================
# CONFIGURATION
# ==========================================

st.set_page_config(
    page_title="CareerMate AI",
    page_icon="🎓",
    layout="wide"
)

DB_NAME = "careermate.db"
MODEL_NAME = os.getenv("GEMINI_MODEL", "gemini-4-hydrogen")


# ==========================================
# DATABASE
# ==========================================

def get_connection():
    return sqlite3.connect(DB_NAME)


def create_database():

    conn = get_connection()
    cursor = conn.cursor()

    cursor.execute("""
        CREATE TABLE IF NOT EXISTS users (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT NOT NULL,
            email TEXT UNIQUE NOT NULL,
            password_hash TEXT NOT NULL,
            salt TEXT NOT NULL
        )
    """)

    cursor.execute("""
        CREATE TABLE IF NOT EXISTS profiles (
            user_id INTEGER PRIMARY KEY,
            course TEXT,
            year TEXT,
            interest TEXT,
            goal TEXT,
            skills TEXT
        )
    """)

    cursor.execute("""
        CREATE TABLE IF NOT EXISTS assessments (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            user_id INTEGER,
            communication INTEGER,
            technical INTEGER,
            analytical INTEGER,
            teamwork INTEGER,
            problem_solving INTEGER,
            average REAL,
            created_at TEXT
        )
    """)

    cursor.execute("""
        CREATE TABLE IF NOT EXISTS resumes (
            user_id INTEGER PRIMARY KEY,
            full_name TEXT,
            email TEXT,
            phone TEXT,
            objective TEXT,
            education TEXT,
            skills TEXT,
            experience TEXT,
            projects TEXT
        )
    """)

    cursor.execute("""
        CREATE TABLE IF NOT EXISTS applications (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            user_id INTEGER,
            application_type TEXT,
            role TEXT,
            company TEXT,
            status TEXT,
            notes TEXT,
            created_at TEXT
        )
    """)

    cursor.execute("""
        CREATE TABLE IF NOT EXISTS interview_answers (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            user_id INTEGER,
            question TEXT,
            answer TEXT,
            created_at TEXT
        )
    """)

    cursor.execute("""
        CREATE TABLE IF NOT EXISTS learning_progress (
            user_id INTEGER,
            resource TEXT,
            completed INTEGER DEFAULT 0,
            PRIMARY KEY (user_id, resource)
        )
    """)

    # New table for individual chatbot conversations
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS chat_history (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            user_id INTEGER NOT NULL,
            role TEXT NOT NULL,
            message TEXT NOT NULL,
            created_at TEXT
        )
    """)

    conn.commit()
    conn.close()


create_database()


# ==========================================
# PASSWORD SECURITY
# ==========================================

def create_password_hash(password, salt):

    return hashlib.pbkdf2_hmac(
        "sha256",
        password.encode(),
        bytes.fromhex(salt),
        200000
    ).hex()


# ==========================================
# LOGIN
# ==========================================

def authenticate(name, email, password):

    conn = get_connection()
    cursor = conn.cursor()

    cursor.execute("""
        SELECT id, name, password_hash, salt
        FROM users
        WHERE email = ?
    """, (email.lower(),))

    user = cursor.fetchone()

    if user:

        user_id, saved_name, saved_hash, salt = user

        entered_hash = create_password_hash(password, salt)

        if hmac.compare_digest(entered_hash, saved_hash):

            conn.close()
            return True, user_id, saved_name

        conn.close()
        return False, None, "Incorrect password."

    salt = secrets.token_bytes(16).hex()

    password_hash = create_password_hash(password, salt)

    cursor.execute("""
        INSERT INTO users (name, email, password_hash, salt)
        VALUES (?, ?, ?, ?)
    """, (name.strip(), email.lower(), password_hash, salt))

    user_id = cursor.lastrowid

    conn.commit()
    conn.close()

    return True, user_id, name.strip()


# ==========================================
# SESSION STATE
# ==========================================

if "logged_in" not in st.session_state:
    st.session_state.logged_in = False

if "user_id" not in st.session_state:
    st.session_state.user_id = None

if "student_name" not in st.session_state:
    st.session_state.student_name = ""

if "student_email" not in st.session_state:
    st.session_state.student_email = ""


# ==========================================
# LOGIN PAGE
# ==========================================

if not st.session_state.logged_in:

    st.title("🎓 CareerMate AI")

    st.subheader("Discover Your Career. Build Your Future.")

    st.write(
        "Career guidance, skill development and job preparation "
        "for students from all courses."
    )

    st.divider()

    st.subheader("🔐 Student Login")

    st.info(
        "New students: Enter your details to create an account automatically. "
        "Returning students: Use your existing email and password."
    )

    with st.form("login_form"):

        name = st.text_input("Student Name")

        email = st.text_input("Email Address")

        password = st.text_input(
            "Password",
            type="password"
        )

        login_button = st.form_submit_button(
            "Login",
            use_container_width=True
        )

        if login_button:

            if not name.strip() or not email.strip() or not password:
                st.error("Please fill in all fields.")

            elif "@" not in email or "." not in email:
                st.error("Enter a valid email address.")

            elif len(password) < 8:
                st.error("Password must contain at least 8 characters.")

            else:

                success, user_id, result = authenticate(
                    name, email, password
                )

                if success:

                    st.session_state.logged_in = True
                    st.session_state.user_id = user_id
                    st.session_state.student_name = result
                    st.session_state.student_email = email.lower()

                    st.rerun()

                else:
                    st.error(result)

    st.stop()


# ==========================================
# CURRENT STUDENT
# ==========================================

USER_ID = st.session_state.user_id
STUDENT_NAME = st.session_state.student_name
STUDENT_EMAIL = st.session_state.student_email


# ==========================================
# GEMINI CONNECTION
# ==========================================

def get_gemini_client():

    # Render uses Environment Variables. Streamlit secrets are supported
    # as a fallback for local development.
    api_key = os.getenv("GEMINI_API_KEY", "").strip()

    if not api_key:
        try:
            api_key = str(st.secrets.get("GEMINI_API_KEY", "")).strip()
        except Exception:
            api_key = ""

    if not api_key:
        raise ValueError(
            "GEMINI_API_KEY is missing. Add it under Render > "
            "your service > Environment, then redeploy."
        )

    return genai.Client(api_key=api_key)


# ==========================================
# CHATBOT PROFILE CONTEXT
# ==========================================

def get_student_context():

    conn = get_connection()

    profile = conn.execute("""
        SELECT course, year, interest, goal, skills
        FROM profiles
        WHERE user_id = ?
    """, (USER_ID,)).fetchone()

    conn.close()

    if profile:

        return f"""
        Student name: {STUDENT_NAME}
        Course: {profile[0]}
        Year: {profile[1]}
        Main interest: {profile[2]}
        Career goal: {profile[3]}
        Skills: {profile[4]}
        """

    return f"""
    Student name: {STUDENT_NAME}
    Course, interests and skills have not been added yet.
    Ask the student to complete their profile when relevant.
    """


# ==========================================
# CHAT HISTORY FUNCTIONS
# ==========================================

def get_chat_history():

    conn = get_connection()

    messages = conn.execute("""
        SELECT role, message
        FROM chat_history
        WHERE user_id = ?
        ORDER BY id ASC
    """, (USER_ID,)).fetchall()

    conn.close()

    return messages


def save_chat_message(role, message):

    conn = get_connection()

    conn.execute("""
        INSERT INTO chat_history
        (user_id, role, message, created_at)
        VALUES (?, ?, ?, ?)
    """, (
        USER_ID,
        role,
        message,
        datetime.now().strftime("%Y-%m-%d %H:%M")
    ))

    conn.commit()
    conn.close()


def clear_chat_history():

    conn = get_connection()

    conn.execute("""
        DELETE FROM chat_history
        WHERE user_id = ?
    """, (USER_ID,))

    conn.commit()
    conn.close()


# ==========================================
# GEMINI RESPONSE
# ==========================================

def generate_ai_response(question):

    history = get_chat_history()

    # The latest user question was already saved before this function
    # is called, so exclude it here to avoid sending it twice.
    recent_history = history[:-1][-12:] if history else []

    conversation = []

    for role, message in recent_history:

        gemini_role = "model" if role == "assistant" else "user"

        conversation.append(
            types.Content(
                role=gemini_role,
                parts=[types.Part.from_text(text=message)]
            )
        )

    # Add the latest question
    conversation.append(
        types.Content(
            role="user",
            parts=[types.Part.from_text(text=question)]
        )
    )

    system_prompt = f"""
    You are CareerMate AI, a friendly and knowledgeable
    career guidance assistant for students.

    STUDENT INFORMATION:
    {get_student_context()}

    YOUR RESPONSIBILITIES:

    1. Provide career guidance to students.
    2. Suggest suitable career opportunities.
    3. Explain the skills needed for different careers.
    4. Help students prepare resumes.
    5. Help students prepare for interviews.
    6. Suggest internships and job search strategies.
    7. Recommend useful courses and certifications.
    8. Help students prepare learning roadmaps.
    9. Explain academic and professional concepts simply.

    PERSONALISATION:
    Use the student's course, interests, skills and career goal
    when relevant.

    RESPONSE STYLE:
    - Use simple and understandable English.
    - Give practical examples.
    - Use headings and bullet points when helpful.
    - Be friendly and encouraging.
    - Avoid unnecessarily long answers.
    - If information is missing, ask relevant questions.

    IMPORTANT:
    - Do not invent job vacancies or guaranteed job offers.
    - Do not claim that a student is hired by a company.
    - Explain when information needs to be verified.
    - Stay focused on education, careers and professional development.
    """

    client = get_gemini_client()

    response = client.models.generate_content(
        model=MODEL_NAME,
        contents=conversation,
        config=types.GenerateContentConfig(
            system_instruction=system_prompt,
            max_output_tokens=1500
        )
    )

    if not response.text:
        raise ValueError("The AI returned an empty response.")

    return response.text


# ==========================================
# PAGE TITLE
# ==========================================

st.title("🎓 CareerMate AI")

st.caption("Discover Your Career. Build Your Future.")

st.write(f"Welcome, {STUDENT_NAME}!")

st.divider()


# ==========================================
# SIDEBAR
# ==========================================

st.sidebar.title("🎓 CareerMate AI")

st.sidebar.write(f"Student: {STUDENT_NAME}")

page = st.sidebar.radio(
    "Navigation",
    [
        "Home",
        "AI Career Chatbot",
        "Student Profile",
        "Skill Assessment",
        "Career Recommendations",
        "Internships",
        "Jobs & Applications",
        "Resume Builder",
        "Interview Preparation",
        "Learning Resources"
    ]
)

st.sidebar.divider()

if st.sidebar.button("Logout", use_container_width=True):

    st.session_state.logged_in = False
    st.session_state.user_id = None
    st.session_state.student_name = ""
    st.session_state.student_email = ""

    st.rerun()


# ==========================================
# HOME
# ==========================================

if page == "Home":

    st.header("🏠 Welcome to CareerMate AI")

    st.write(
        "Your personal career guidance platform helps you "
        "understand your skills and prepare for your future."
    )

    col1, col2, col3 = st.columns(3)

    col1.metric("Career Guidance", "Available")
    col2.metric("Resume Builder", "Available")
    col3.metric("Interview Practice", "Available")

    st.subheader("🚀 Explore Your Career")

    st.write("""
    - Chat with the AI career assistant.
    - Create and update your student profile.
    - Evaluate your skills.
    - Discover suitable career opportunities.
    - Explore internships and jobs.
    - Build and download your resume.
    - Practise interview questions.
    - Track your learning progress.
    """)


# ==========================================
# AI CAREER CHATBOT
# ==========================================

elif page == "AI Career Chatbot":

    st.header("🤖 AI Career Chatbot")

    st.write(
        f"Hello {STUDENT_NAME}! Ask me anything about your "
        "education, career, skills, resume or interviews."
    )

    st.caption(
        "Powered by Google Gemini. Your conversation is saved "
        "separately in your student account."
    )

    st.divider()

    # Display previous messages
    messages = get_chat_history()

    if not messages:

        with st.chat_message("assistant"):

            st.write(
                f"Hello {STUDENT_NAME}! 👋 I'm your CareerMate AI assistant."
            )

            st.write(
                "How can I help you with your career today?"
            )

            st.write("You can ask me questions such as:")

            st.write("""
            - What career options are suitable for my course?
            - Which skills should I learn?
            - How can I prepare for interviews?
            - Help me create a professional resume.
            - Suggest a learning roadmap.
            """)

    else:

        for role, message in messages:

            with st.chat_message(role):
                st.markdown(message)

    st.divider()

    # Clear chat button
    col1, col2 = st.columns([3, 1])

    with col2:

        if st.button("🗑️ Clear Chat", use_container_width=True):

            clear_chat_history()
            st.rerun()

    # Chat input
    user_question = st.chat_input(
        "Ask CareerMate AI a question..."
    )

    if user_question:

        # Save student's question
        save_chat_message("user", user_question)

        with st.chat_message("user"):
            st.markdown(user_question)

        with st.chat_message("assistant"):

            with st.spinner("CareerMate AI is thinking..."):

                try:

                    answer = generate_ai_response(user_question)

                    st.markdown(answer)

                    save_chat_message("assistant", answer)

                except Exception as error:

                    st.error(
                        "Sorry, I could not connect to Gemini right now."
                    )

                    st.caption(
                        "Check your API key, internet connection and "
                        "available Gemini model access."
                    )

                    st.code(str(error)[:1000])


# ==========================================
# STUDENT PROFILE
# ==========================================

elif page == "Student Profile":

    st.header("👨‍🎓 Student Profile")

    conn = get_connection()

    profile = conn.execute("""
        SELECT course, year, interest, goal, skills
        FROM profiles
        WHERE user_id = ?
    """, (USER_ID,)).fetchone()

    conn.close()

    if profile:
        old_course, old_year, old_interest, old_goal, old_skills = profile
    else:
        old_course = "MBA"
        old_year = "2nd Year"
        old_interest = "Finance"
        old_goal = "Private Job"
        old_skills = ""

    courses = [
        "MBA", "BBA", "B.Com", "BCA", "MCA",
        "BE / BTech", "BA", "B.Sc", "Other"
    ]

    years = [
        "1st Year", "2nd Year", "3rd Year",
        "4th Year", "Completed"
    ]

    interests = [
        "Finance", "Marketing", "Human Resources",
        "Business Analytics", "Artificial Intelligence",
        "Data Science", "Information Technology",
        "Accounting", "Other"
    ]

    goals = [
        "Private Job", "Government Job",
        "Higher Studies", "Entrepreneurship", "Internship"
    ]

    with st.form("profile_form"):

        course = st.selectbox(
            "Which course are you studying?",
            courses,
            index=courses.index(old_course) if old_course in courses else 0
        )

        year = st.selectbox(
            "Which year are you in?",
            years,
            index=years.index(old_year) if old_year in years else 0
        )

        interest = st.selectbox(
            "What is your main area of interest?",
            interests,
            index=interests.index(old_interest) if old_interest in interests else 0
        )

        goal = st.selectbox(
            "What is your career goal?",
            goals,
            index=goals.index(old_goal) if old_goal in goals else 0
        )

        skills = st.text_area(
            "Enter your skills",
            value=old_skills or ""
        )

        if st.form_submit_button("Save Profile"):

            conn = get_connection()

            conn.execute("""
                INSERT OR REPLACE INTO profiles
                (user_id, course, year, interest, goal, skills)
                VALUES (?, ?, ?, ?, ?, ?)
            """, (USER_ID, course, year, interest, goal, skills))

            conn.commit()
            conn.close()

            st.success("Your profile has been saved!")


# ==========================================
# SKILL ASSESSMENT
# ==========================================

elif page == "Skill Assessment":

    st.header("🧠 Skill Assessment")

    st.write("Rate your current skills from 1 to 10.")

    with st.form("assessment_form"):

        communication = st.slider("Communication Skills", 1, 10, 5)
        technical = st.slider("Technical Skills", 1, 10, 5)
        analytical = st.slider("Analytical Skills", 1, 10, 5)
        teamwork = st.slider("Teamwork", 1, 10, 5)
        problem_solving = st.slider("Problem Solving", 1, 10, 5)

        if st.form_submit_button("Submit Assessment"):

            average = (
                communication + technical + analytical
                + teamwork + problem_solving
            ) / 5

            conn = get_connection()

            conn.execute("""
                INSERT INTO assessments
                (user_id, communication, technical, analytical,
                 teamwork, problem_solving, average, created_at)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?)
            """, (
                USER_ID, communication, technical,
                analytical, teamwork, problem_solving,
                average, datetime.now().strftime("%Y-%m-%d %H:%M")
            ))

            conn.commit()
            conn.close()

            st.success("Assessment saved successfully!")
            st.metric("Average Skill Score", f"{average:.1f}/10")

    st.divider()

    st.subheader("Previous Assessment Results")

    conn = get_connection()

    results = conn.execute("""
        SELECT communication, technical, analytical,
               teamwork, problem_solving, average, created_at
        FROM assessments
        WHERE user_id = ?
        ORDER BY id DESC
    """, (USER_ID,)).fetchall()

    conn.close()

    if results:

        for result in results:

            st.write(f"**Date:** {result[6]}")
            st.write(f"Communication: {result[0]}/10")
            st.write(f"Technical: {result[1]}/10")
            st.write(f"Analytical: {result[2]}/10")
            st.write(f"Teamwork: {result[3]}/10")
            st.write(f"Problem Solving: {result[4]}/10")
            st.write(f"**Average: {result[5]:.1f}/10**")
            st.divider()

    else:
        st.info("No assessments completed yet.")


# ==========================================
# CAREER RECOMMENDATIONS
# ==========================================

elif page == "Career Recommendations":

    st.header("🎯 Career Recommendations")

    conn = get_connection()

    profile = conn.execute("""
        SELECT course, interest, goal, skills
        FROM profiles
        WHERE user_id = ?
    """, (USER_ID,)).fetchone()

    conn.close()

    if not profile:

        st.warning("Please complete your Student Profile first.")

    else:

        course, interest, goal, skills = profile

        st.write(f"**Course:** {course}")
        st.write(f"**Interest:** {interest}")
        st.write(f"**Career Goal:** {goal}")
        st.write(f"**Skills:** {skills or 'Not added'}")

        career_options = {
            "Finance": [
                "Financial Analyst",
                "Investment Banking Analyst",
                "Accounts Executive",
                "Financial Planning Analyst"
            ],
            "Marketing": [
                "Marketing Executive",
                "Digital Marketing Analyst",
                "Brand Manager",
                "Market Research Analyst"
            ],
            "Human Resources": [
                "HR Executive",
                "Recruitment Specialist",
                "HR Analyst",
                "Talent Acquisition Executive"
            ],
            "Business Analytics": [
                "Business Analyst",
                "Data Analyst",
                "Business Intelligence Analyst",
                "Operations Analyst"
            ],
            "Artificial Intelligence": [
                "AI Engineer",
                "Machine Learning Engineer",
                "AI Research Assistant",
                "Data Analyst"
            ],
            "Data Science": [
                "Data Scientist",
                "Data Analyst",
                "Data Engineer",
                "Machine Learning Analyst"
            ],
            "Information Technology": [
                "Software Developer",
                "IT Support Analyst",
                "System Analyst",
                "Cloud Associate"
            ],
            "Accounting": [
                "Accountant",
                "Tax Associate",
                "Audit Assistant",
                "Accounts Analyst"
            ]
        }

        recommendations = career_options.get(
            interest,
            ["Business Executive", "Management Trainee", "Research Associate"]
        )

        st.subheader("Suggested Careers")

        for career in recommendations:
            st.write(f"🎯 {career}")

        st.info(
            "For personalised career questions, open the AI Career Chatbot."
        )


# ==========================================
# INTERNSHIPS
# ==========================================

elif page == "Internships":

    st.header("💼 Internship Opportunities")

    st.markdown("""
    - [Internshala](https://internshala.com/)
    - [LinkedIn Jobs](https://www.linkedin.com/jobs/)
    - [AICTE Internship Portal](https://internship.aicte-india.org/)
    - [National Career Service](https://www.ncs.gov.in/)
    """)

    st.info(
        "Save the internships you apply for in Jobs & Applications."
    )


# ==========================================
# JOBS AND APPLICATIONS
# ==========================================

elif page == "Jobs & Applications":

    st.header("💼 Jobs & Applications")

    st.subheader("Find Job Opportunities")

    st.markdown("""
    - [LinkedIn Jobs](https://www.linkedin.com/jobs/)
    - [Naukri](https://www.naukri.com/)
    - [Indeed India](https://in.indeed.com/)
    - [Foundit](https://www.foundit.in/)
    - [National Career Service](https://www.ncs.gov.in/)
    """)

    st.divider()

    with st.form("application_form"):

        application_type = st.selectbox(
            "Application Type",
            ["Internship", "Full-time Job", "Part-time Job"]
        )

        role = st.text_input("Job Role / Internship Position")
        company = st.text_input("Company Name")

        status = st.selectbox(
            "Application Status",
            ["Interested", "Applied", "Interview", "Offer", "Rejected"]
        )

        notes = st.text_area("Additional Notes")

        if st.form_submit_button("Save Application"):

            if role.strip() and company.strip():

                conn = get_connection()

                conn.execute("""
                    INSERT INTO applications
                    (user_id, application_type, role, company,
                     status, notes, created_at)
                    VALUES (?, ?, ?, ?, ?, ?, ?)
                """, (
                    USER_ID, application_type, role, company,
                    status, notes, datetime.now().strftime("%Y-%m-%d")
                ))

                conn.commit()
                conn.close()

                st.success("Application saved successfully!")

            else:
                st.error("Please enter the role and company name.")

    st.divider()

    st.subheader("Your Applications")

    conn = get_connection()

    applications = conn.execute("""
        SELECT id, application_type, role, company,
               status, notes, created_at
        FROM applications
        WHERE user_id = ?
        ORDER BY id DESC
    """, (USER_ID,)).fetchall()

    conn.close()

    if applications:

        for app in applications:

            with st.expander(f"{app[2]} - {app[3]}"):

                st.write(f"**Type:** {app[1]}")
                st.write(f"**Status:** {app[4]}")
                st.write(f"**Notes:** {app[5]}")
                st.write(f"**Date:** {app[6]}")

                if st.button("Delete Application", key=f"delete_{app[0]}"):

                    conn = get_connection()

                    conn.execute("""
                        DELETE FROM applications
                        WHERE id = ? AND user_id = ?
                    """, (app[0], USER_ID))

                    conn.commit()
                    conn.close()

                    st.rerun()

    else:
        st.info("No applications saved yet.")


# ==========================================
# RESUME BUILDER
# ==========================================

elif page == "Resume Builder":

    st.header("📄 Resume Builder")

    conn = get_connection()

    saved_resume = conn.execute("""
        SELECT full_name, email, phone, objective,
               education, skills, experience, projects
        FROM resumes
        WHERE user_id = ?
    """, (USER_ID,)).fetchone()

    conn.close()

    if saved_resume:
        old = saved_resume
    else:
        old = (STUDENT_NAME, STUDENT_EMAIL, "", "", "", "", "", "")

    with st.form("resume_form"):

        full_name = st.text_input("Full Name", value=old[0] or "")
        resume_email = st.text_input("Email", value=old[1] or "")
        phone = st.text_input("Phone Number", value=old[2] or "")

        objective = st.text_area("Career Objective", value=old[3] or "")
        education = st.text_area("Education Details", value=old[4] or "")
        resume_skills = st.text_area("Skills", value=old[5] or "")
        experience = st.text_area(
            "Work Experience / Internship", value=old[6] or ""
        )
        projects = st.text_area("Academic Projects", value=old[7] or "")

        if st.form_submit_button("Save Resume"):

            conn = get_connection()

            conn.execute("""
                INSERT OR REPLACE INTO resumes
                (user_id, full_name, email, phone, objective,
                 education, skills, experience, projects)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
            """, (
                USER_ID, full_name, resume_email, phone,
                objective, education, resume_skills,
                experience, projects
            ))

            conn.commit()
            conn.close()

            st.success("Your resume has been saved!")

    conn = get_connection()

    latest = conn.execute("""
        SELECT full_name, email, phone, objective,
               education, skills, experience, projects
        FROM resumes
        WHERE user_id = ?
    """, (USER_ID,)).fetchone()

    conn.close()

    if latest:

        resume_text = f"""
{latest[0]}

Email: {latest[1]}
Phone: {latest[2]}

CAREER OBJECTIVE
{latest[3]}

EDUCATION
{latest[4]}

SKILLS
{latest[5]}

EXPERIENCE
{latest[6]}

PROJECTS
{latest[7]}
"""

        st.download_button(
            "⬇️ Download Resume",
            data=resume_text,
            file_name="My_Resume.txt",
            mime="text/plain"
        )


# ==========================================
# INTERVIEW PREPARATION
# ==========================================

elif page == "Interview Preparation":

    st.header("🎤 Interview Preparation")

    questions = [
        "Tell me about yourself.",
        "What are your strengths and weaknesses?",
        "Why should we hire you?",
        "Where do you see yourself in five years?",
        "Why are you interested in this position?",
        "Describe a challenge you faced.",
        "What do you know about our company?",
        "Why did you choose your course?"
    ]

    selected_question = st.selectbox(
        "Choose an Interview Question",
        questions
    )

    with st.form("interview_form"):

        answer = st.text_area(
            "Write your answer",
            height=150
        )

        if st.form_submit_button("Save Answer"):

            if answer.strip():

                conn = get_connection()

                conn.execute("""
                    INSERT INTO interview_answers
                    (user_id, question, answer, created_at)
                    VALUES (?, ?, ?, ?)
                """, (
                    USER_ID,
                    selected_question,
                    answer,
                    datetime.now().strftime("%Y-%m-%d")
                ))

                conn.commit()
                conn.close()

                st.success("Your answer has been saved!")

            else:
                st.warning("Please write your answer first.")

    st.divider()

    st.subheader("Your Saved Answers")

    conn = get_connection()

    answers = conn.execute("""
        SELECT question, answer, created_at
        FROM interview_answers
        WHERE user_id = ?
        ORDER BY id DESC
    """, (USER_ID,)).fetchall()

    conn.close()

    if answers:

        for question, answer, date in answers:

            with st.expander(question):

                st.write(answer)
                st.caption(f"Saved on: {date}")

    else:
        st.info("No interview answers saved yet.")


# ==========================================
# LEARNING RESOURCES
# ==========================================

elif page == "Learning Resources":

    st.header("📚 Free Learning Resources")

    resources = {
        "SWAYAM": "https://swayam.gov.in/",
        "NPTEL": "https://nptel.ac.in/",
        "freeCodeCamp": "https://www.freecodecamp.org/",
        "Microsoft Learn": "https://learn.microsoft.com/",
        "YouTube Learning": "https://www.youtube.com/"
    }

    for resource, url in resources.items():
        st.markdown(f"- [{resource}]({url})")

    st.divider()

    st.subheader("📈 Track Learning Progress")

    conn = get_connection()

    completed_resources = conn.execute("""
        SELECT resource
        FROM learning_progress
        WHERE user_id = ? AND completed = 1
    """, (USER_ID,)).fetchall()

    conn.close()

    completed_names = [item[0] for item in completed_resources]

    with st.form("learning_form"):

        selected_resources = st.multiselect(
            "Select completed resources",
            list(resources.keys()),
            default=completed_names
        )

        if st.form_submit_button("Save Learning Progress"):

            conn = get_connection()

            for resource in resources:

                completed = 1 if resource in selected_resources else 0

                conn.execute("""
                    INSERT OR REPLACE INTO learning_progress
                    (user_id, resource, completed)
                    VALUES (?, ?, ?)
                """, (USER_ID, resource, completed))

            conn.commit()
            conn.close()

            st.success("Learning progress saved!")
            st.rerun()

    st.write(
        f"Completed: {len(completed_names)} / {len(resources)} resources"
    )

    st.progress(len(completed_names) / len(resources))


# ==========================================
# FOOTER
# ==========================================

st.divider()

st.caption(
    "© CareerMate AI | Your Personal AI Career Guidance Platform"
)
