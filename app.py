
import streamlit as st
import sqlite3
import hashlib
import os

st.set_page_config(
    page_title="CareerMate AI",
    page_icon="🎓",
    layout="wide",
    initial_sidebar_state="expanded"
)

# ---------------- PREMIUM DESIGN ----------------

st.markdown("""
<style>
@import url('https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600;700;800&display=swap');

html, body, [class*="css"] {
    font-family: 'Inter', sans-serif;
}

.stApp {
    background: linear-gradient(135deg, #f8f6fc, #eee8f8);
}

.block-container {
    padding-top: 2rem;
    padding-bottom: 3rem;
    max-width: 1200px;
}

[data-testid="stSidebar"] {
    background: linear-gradient(180deg, #201432, #392454);
}

[data-testid="stSidebar"] * {
    color: white !important;
}

[data-testid="stSidebar"] [role="radiogroup"] label {
    background: rgba(255,255,255,0.07);
    padding: 11px 13px;
    border-radius: 11px;
    margin-bottom: 7px;
}

[data-testid="stSidebar"] [role="radiogroup"] label:hover {
    background: rgba(190,155,255,0.25);
}

h1 {
    color: #35204f !important;
    font-weight: 800 !important;
}

h2, h3 {
    color: #624481 !important;
    font-weight: 700 !important;
}

p, label {
    color: #51465f;
}

.stButton > button,
.stDownloadButton > button {
    background: linear-gradient(120deg, #7551b5, #a17bd5);
    color: white;
    border: none;
    border-radius: 12px;
    padding: 0.65rem 1.2rem;
    font-weight: 700;
    transition: 0.2s;
}

.stButton > button:hover,
.stDownloadButton > button:hover {
    background: #563887;
    color: white;
    transform: translateY(-2px);
    box-shadow: 0 5px 15px rgba(85,56,135,0.2);
}

.stTextInput input,
.stTextArea textarea {
    border-radius: 10px;
    border: 1px solid #d8cbe9;
    background: white;
}

[data-testid="stVerticalBlockBorderWrapper"] {
    background: rgba(255,255,255,0.88);
    border: 1px solid #e6dcf2;
    border-radius: 16px;
    box-shadow: 0 4px 16px rgba(50,30,75,0.05);
}

[data-testid="stAlert"] {
    border-radius: 12px;
}

[data-testid="stChatMessage"] {
    background: white;
    border: 1px solid #e8def2;
    border-radius: 16px;
    padding: 15px;
    margin-bottom: 12px;
}

[data-testid="stChatInput"] {
    border-radius: 15px;
}

hr {
    border-color: #e4d9f0;
}

.metric-card {
    background: white;
    padding: 22px;
    border-radius: 16px;
    border: 1px solid #e7dcf2;
    box-shadow: 0 4px 15px rgba(50,30,75,0.05);
    min-height: 115px;
}

.metric-title {
    color: #806b99;
    font-size: 14px;
    font-weight: 600;
}

.metric-value {
    color: #38234f;
    font-size: 27px;
    font-weight: 800;
}

.hero {
    background: linear-gradient(120deg, #29183f, #7953ae);
    color: white;
    padding: 32px;
    border-radius: 20px;
    margin-bottom: 25px;
}

.hero h2 {
    color: white !important;
}

.hero p {
    color: #eee5ff;
}

.feature-card {
    background: white;
    padding: 22px;
    border-radius: 16px;
    border: 1px solid #e7dcf2;
    min-height: 135px;
    box-shadow: 0 4px 15px rgba(50,30,75,0.05);
}

.feature-card h3 {
    margin-top: 8px;
}

footer {
    visibility: hidden;
}
</style>
""", unsafe_allow_html=True)


# ---------------- DATABASE ----------------

DB = "careermate_v2.db"

def connect():
    return sqlite3.connect(DB, check_same_thread=False)

def setup_database():
    con = connect()
    cur = con.cursor()

    cur.execute("""
    CREATE TABLE IF NOT EXISTS users (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        name TEXT,
        email TEXT UNIQUE,
        password TEXT
    )
    """)

    cur.execute("""
    CREATE TABLE IF NOT EXISTS profiles (
        user_id INTEGER PRIMARY KEY,
        course TEXT,
        year TEXT,
        interest TEXT,
        goal TEXT,
        skills TEXT
    )
    """)

    cur.execute("""
    CREATE TABLE IF NOT EXISTS assessments (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        user_id INTEGER,
        skill TEXT,
        score INTEGER
    )
    """)

    cur.execute("""
    CREATE TABLE IF NOT EXISTS applications (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        user_id INTEGER,
        company TEXT,
        role TEXT,
        status TEXT
    )
    """)

    cur.execute("""
    CREATE TABLE IF NOT EXISTS resumes (
        user_id INTEGER PRIMARY KEY,
        content TEXT
    )
    """)

    cur.execute("""
    CREATE TABLE IF NOT EXISTS chats (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        user_id INTEGER,
        role TEXT,
        message TEXT
    )
    """)

    con.commit()
    con.close()

setup_database()


# ---------------- LOGIN ----------------

def hash_password(password):
    return hashlib.sha256(password.encode()).hexdigest()

def login():
    st.markdown("""
    <div class="hero">
        <h2>🎓 CareerMate AI</h2>
        <p>Discover Your Career. Build Your Future.</p>
        <p>Your personal AI-powered student career companion.</p>
    </div>
    """, unsafe_allow_html=True)

    st.markdown("## 🔐 Student Login")
    st.caption("Enter your details to access your personal career dashboard.")

    name = st.text_input("Your name")
    email = st.text_input("Email address")
    password = st.text_input(
        "Password (minimum 8 characters)",
        type="password"
    )

    if st.button("Login / Continue", use_container_width=True):
        if not name.strip() or not email.strip() or not password:
            st.error("Please enter all details.")
        elif len(password) < 8:
            st.error("Password must contain at least 8 characters.")
        else:
            con = connect()
            cur = con.cursor()

            cur.execute(
                "SELECT id, name, password FROM users WHERE email=?",
                (email.strip().lower(),)
            )
            user = cur.fetchone()

            if user:
                if user[2] == hash_password(password):
                    st.session_state.user_id = user[0]
                    st.session_state.student_name = user[1]
                    st.rerun()
                else:
                    st.error("Incorrect password.")
            else:
                try:
                    cur.execute(
                        "INSERT INTO users (name,email,password) VALUES (?,?,?)",
                        (name.strip(), email.strip().lower(),
                         hash_password(password))
                    )
                    con.commit()
                    st.session_state.user_id = cur.lastrowid
                    st.session_state.student_name = name.strip()
                    st.rerun()
                except sqlite3.Error as e:
                    st.error(str(e))

            con.close()


# ---------------- PROFILE DATA ----------------

def get_profile():
    con = connect()
    cur = con.cursor()

    cur.execute(
        "SELECT * FROM profiles WHERE user_id=?",
        (st.session_state.user_id,)
    )

    result = cur.fetchone()
    con.close()
    return result


def save_profile(course, year, interest, goal, skills):
    con = connect()
    cur = con.cursor()

    cur.execute("""
    INSERT OR REPLACE INTO profiles
    (user_id,course,year,interest,goal,skills)
    VALUES (?,?,?,?,?,?)
    """, (
        st.session_state.user_id,
        course, year, interest, goal, skills
    ))

    con.commit()
    con.close()


# ---------------- HOME ----------------

def home():
    st.markdown("""
    <div class="hero">
        <h2>Welcome to CareerMate AI ✨</h2>
        <p>Your future begins with the right career decision.</p>
        <p>Discover opportunities, improve your skills and prepare for success.</p>
    </div>
    """, unsafe_allow_html=True)

    st.markdown("## Your Career Dashboard")

    profile = get_profile()

    con = connect()
    cur = con.cursor()

    cur.execute(
        "SELECT COUNT(*) FROM applications WHERE user_id=?",
        (st.session_state.user_id,)
    )
    application_count = cur.fetchone()[0]

    cur.execute(
        "SELECT COUNT(*) FROM assessments WHERE user_id=?",
        (st.session_state.user_id,)
    )
    assessment_count = cur.fetchone()[0]

    cur.execute(
        "SELECT COUNT(*) FROM chats WHERE user_id=? AND role='user'",
        (st.session_state.user_id,)
    )
    chat_count = cur.fetchone()[0]

    con.close()

    a, b, c, d = st.columns(4)

    metrics = [
        (a, "📄 Applications", application_count),
        (b, "🧠 Assessments", assessment_count),
        (c, "🤖 AI Questions", chat_count),
        (d, "🎓 Profile", "Complete" if profile else "Pending")
    ]

    for col, label, value in metrics:
        with col:
            st.markdown(f"""
            <div class="metric-card">
                <div class="metric-title">{label}</div>
                <div class="metric-value">{value}</div>
            </div>
            """, unsafe_allow_html=True)

    st.markdown("## Explore CareerMate AI")

    features = [
        ("👨‍🎓", "Student Profile", "Manage your student information."),
        ("🧠", "Skill Assessment", "Understand your current strengths."),
        ("🚀", "Career Guidance", "Explore suitable career paths."),
        ("💼", "Job Opportunities", "Track your applications."),
        ("📄", "Resume Builder", "Create your professional resume."),
        ("🎤", "Interview Preparation", "Practise interview questions."),
        ("📚", "Learning Resources", "Discover useful learning materials."),
        ("🤖", "AI Chatbot", "Ask questions and receive guidance.")
    ]

    cols = st.columns(2)

    for i, (emoji, title, description) in enumerate(features):
        with cols[i % 2]:
            st.markdown(f"""
            <div class="feature-card">
                <h3>{emoji} {title}</h3>
                <p>{description}</p>
            </div>
            """, unsafe_allow_html=True)


# ---------------- STUDENT PROFILE ----------------

def student_profile():
    st.title("👨‍🎓 Student Profile")
    st.caption("Your personal academic and career information.")

    old = get_profile()

    courses = [
        "BE / BTech", "BCA", "BSc", "BCom",
        "BBA", "MBA", "MCA", "BA", "MA", "Other"
    ]

    years = [
        "1st Year", "2nd Year", "3rd Year",
        "4th Year", "Graduate", "Postgraduate"
    ]

    interests = [
        "Artificial Intelligence", "Finance",
        "Marketing", "Human Resources",
        "Data Analytics", "Programming",
        "Business", "Design", "Other"
    ]

    goals = [
        "Private Job", "Government Job",
        "Higher Studies", "Entrepreneurship"
    ]

    course = st.selectbox(
        "Which course are you studying?",
        courses,
        index=courses.index(old[1]) if old and old[1] in courses else 0
    )

    year = st.selectbox(
        "Which year are you in?",
        years,
        index=years.index(old[2]) if old and old[2] in years else 0
    )

    interest = st.selectbox(
        "Main area of interest",
        interests,
        index=interests.index(old[3]) if old and old[3] in interests else 0
    )

    goal = st.selectbox("Career goal", goals)

    skills = st.text_area(
        "Your skills (separate with commas)",
        value=old[5] if old else "",
        placeholder="Excel, Python, Communication, Accounting"
    )

    if st.button("💾 Save Profile"):
        save_profile(course, year, interest, goal, skills)
        st.success("Your profile has been saved successfully!")


# ---------------- SKILL ASSESSMENT ----------------

def skill_assessment():
    st.title("🧠 Skill Assessment")
    st.write("Rate your current abilities from 1 to 10.")

    skills = [
        "Communication",
        "Problem Solving",
        "Technical Skills",
        "Teamwork",
        "Leadership",
        "Analytical Thinking"
    ]

    scores = {}

    for skill in skills:
        scores[skill] = st.slider(
            skill, 1, 10, 5, key="assessment_" + skill
        )

    if st.button("Submit Assessment"):
        con = connect()
        cur = con.cursor()

        for skill, score in scores.items():
            cur.execute(
                "INSERT INTO assessments (user_id,skill,score) VALUES (?,?,?)",
                (st.session_state.user_id, skill, score)
            )

        con.commit()
        con.close()

        average = sum(scores.values()) / len(scores)

        st.success(
            f"Assessment completed! Your average score is {average:.1f}/10."
        )


# ---------------- CAREER RECOMMENDATIONS ----------------

def career_recommendations():
    st.title("🚀 Career Recommendations")

    profile = get_profile()

    if not profile:
        st.warning("Please complete your Student Profile first.")
        return

    interest = profile[3]

    recommendations = {
        "Finance": [
            "Financial Analyst",
            "Investment Banking Analyst",
            "Accountant",
            "Credit Analyst",
            "Risk Analyst"
        ],
        "Data Analytics": [
            "Data Analyst",
            "Business Analyst",
            "Data Scientist",
            "MIS Analyst"
        ],
        "Artificial Intelligence": [
            "AI Engineer",
            "Machine Learning Engineer",
            "AI Research Assistant"
        ],
        "Programming": [
            "Software Developer",
            "Python Developer",
            "Web Developer",
            "Software Tester"
        ],
        "Marketing": [
            "Marketing Executive",
            "Digital Marketing Analyst",
            "Brand Manager"
        ],
        "Human Resources": [
            "HR Executive",
            "Talent Acquisition Specialist",
            "HR Analyst"
        ],
        "Business": [
            "Business Analyst",
            "Management Trainee",
            "Operations Analyst"
        ],
        "Design": [
            "UI/UX Designer",
            "Graphic Designer"
        ]
    }

    st.markdown("### Your Student Information")

    st.write("**Course:**", profile[1])
    st.write("**Interest:**", interest)
    st.write("**Career Goal:**", profile[4])

    st.markdown("### Recommended Careers")

    for career in recommendations.get(
        interest, ["Business Associate", "Research Assistant"]
    ):
        st.markdown(f"""
        <div class="feature-card" style="margin-bottom:12px;">
            <h3>🎯 {career}</h3>
            <p>Explore the skills and qualifications needed for this career.</p>
        </div>
        """, unsafe_allow_html=True)


# ---------------- INTERNSHIPS ----------------

def internships():
    st.title("🎓 Internship Opportunities")
    st.write("Explore internship opportunities through these platforms.")

    links = {
        "Internshala": "https://internshala.com/",
        "LinkedIn Jobs": "https://www.linkedin.com/jobs/",
        "Naukri": "https://www.naukri.com/",
        "Indeed": "https://in.indeed.com/"
    }

    for name, url in links.items():
        st.markdown(f"- [{name}]({url})")

    st.info(
        "Check eligibility, stipend, location and application deadlines before applying."
    )


# ---------------- JOBS AND APPLICATIONS ----------------

def jobs():
    st.title("💼 Jobs & Applications")

    st.subheader("Explore Job Opportunities")

    st.markdown("- [LinkedIn Jobs](https://www.linkedin.com/jobs/)")
    st.markdown("- [Naukri](https://www.naukri.com/)")
    st.markdown("- [Indeed](https://in.indeed.com/)")

    st.divider()

    st.subheader("Track Your Applications")

    company = st.text_input("Company name")
    role = st.text_input("Job role")

    status = st.selectbox(
        "Application status",
        ["Applied", "Interview", "Selected", "Offer", "Rejected"]
    )

    if st.button("Save Application"):
        if company.strip() and role.strip():
            con = connect()
            cur = con.cursor()

            cur.execute(
                """
                INSERT INTO applications
                (user_id,company,role,status)
                VALUES (?,?,?,?)
                """,
                (
                    st.session_state.user_id,
                    company,
                    role,
                    status
                )
            )

            con.commit()
            con.close()

            st.success("Application saved!")
        else:
            st.warning("Enter the company and job role.")

    con = connect()
    cur = con.cursor()

    cur.execute(
        "SELECT company,role,status FROM applications WHERE user_id=?",
        (st.session_state.user_id,)
    )

    records = cur.fetchall()
    con.close()

    st.subheader("Your Applications")

    if records:
        for record in records:
            with st.container(border=True):
                st.markdown(f"**🏢 {record[0]}**")
                st.write("Role:", record[1])
                st.write("Status:", record[2])
    else:
        st.info("No applications added yet.")


# ---------------- RESUME BUILDER ----------------

def resume_builder():
    st.title("📄 Resume Builder")
    st.caption("Create your professional resume.")

    name = st.text_input("Full name")
    email = st.text_input("Email")
    phone = st.text_input("Phone number")
    education = st.text_area("Education")
    skills = st.text_area("Skills")
    projects = st.text_area("Projects")
    experience = st.text_area("Internship / Experience")
    certifications = st.text_area("Certifications")

    if st.button("Generate Resume"):
        resume = f"""
{name}
Email: {email}
Phone: {phone}

EDUCATION
{education}

SKILLS
{skills}

PROJECTS
{projects}

INTERNSHIP / EXPERIENCE
{experience}

CERTIFICATIONS
{certifications}
"""

        con = connect()
        cur = con.cursor()

        cur.execute(
            "INSERT OR REPLACE INTO resumes (user_id,content) VALUES (?,?)",
            (st.session_state.user_id, resume)
        )

        con.commit()
        con.close()

        st.success("Resume generated successfully!")

        st.text(resume)

        st.download_button(
            "⬇️ Download Resume",
            resume,
            file_name="My_Resume.txt",
            mime="text/plain"
        )


# ---------------- INTERVIEW PREPARATION ----------------

def interview_preparation():
    st.title("🎤 Interview Preparation")

    category = st.selectbox(
        "Choose interview category",
        [
            "HR Interview",
            "Finance Interview",
            "Data Analytics",
            "Technical Interview",
            "General Interview"
        ]
    )

    questions = {
        "HR Interview": [
            "Tell me about yourself.",
            "What are your strengths and weaknesses?",
            "Why should we hire you?",
            "Where do you see yourself in five years?"
        ],
        "Finance Interview": [
            "What is working capital?",
            "What is a balance sheet?",
            "Explain the difference between assets and liabilities.",
            "What is ROI?"
        ],
        "Data Analytics": [
            "What is data analytics?",
            "What is the difference between Excel and SQL?",
            "What is a dashboard?",
            "What is Python used for in data analysis?"
        ],
        "Technical Interview": [
            "Explain your favourite programming language.",
            "What is a database?",
            "What is debugging?",
            "What is an algorithm?"
        ],
        "General Interview": [
            "Introduce yourself.",
            "Why do you want this job?",
            "What motivates you?",
            "Describe a challenge you overcame."
        ]
    }

    for i, question in enumerate(questions[category], 1):
        st.markdown(f"**{i}. {question}**")
        st.text_area(
            "Your answer",
            key=f"answer_{category}_{i}"
        )


# ---------------- LEARNING RESOURCES ----------------

def learning_resources():
    st.title("📚 Learning Resources")

    resources = {
        "Python": "https://www.w3schools.com/python/",
        "Excel": "https://support.microsoft.com/excel",
        "SQL": "https://www.w3schools.com/sql/",
        "Power BI": "https://learn.microsoft.com/power-bi/",
        "Data Analytics": "https://www.coursera.org/",
        "Finance": "https://www.investopedia.com/",
        "Communication": "https://www.coursera.org/"
    }

    st.write("Choose a subject to improve your knowledge.")

    for topic, url in resources.items():
        with st.container(border=True):
            st.markdown(f"### 📖 {topic}")
            st.markdown(f"[Start Learning →]({url})")


# ---------------- AI CAREER CHATBOT ----------------

def ai_chatbot():
    st.title("🤖 AI Career Chatbot")
    st.caption("Your personal AI-powered career guidance assistant.")

    try:
        api_key = st.secrets["GEMINI_API_KEY"]
    except Exception:
        api_key = os.getenv("GEMINI_API_KEY")

    if not api_key:
        st.error(
            "Gemini API key not found. Check .streamlit/secrets.toml."
        )
        return

    try:
        from google import genai
        client = genai.Client(api_key=api_key)
    except Exception as e:
        st.error(f"Gemini setup error: {e}")
        return

    con = connect()
    cur = con.cursor()

    cur.execute(
        """
        SELECT role,message FROM chats
        WHERE user_id=?
        ORDER BY id DESC LIMIT 12
        """,
        (st.session_state.user_id,)
    )

    history = cur.fetchall()
    con.close()

    for role, message in reversed(history):
        with st.chat_message(role):
            st.write(message)

    question = st.chat_input("Ask your career question...")

    if question:
        with st.chat_message("user"):
            st.write(question)

        profile = get_profile()

        context = ""

        if profile:
            context = f"""
            Course: {profile[1]}
            Year: {profile[2]}
            Interest: {profile[3]}
            Career Goal: {profile[4]}
            Skills: {profile[5]}
            """

        con = connect()
        cur = con.cursor()

        cur.execute(
            "INSERT INTO chats (user_id,role,message) VALUES (?,?,?)",
            (st.session_state.user_id, "user", question)
        )

        con.commit()
        con.close()

        prompt = f"""
        You are CareerMate AI, a friendly professional career guidance assistant.

        Help students with:
        - Career guidance
        - Job opportunities
        - Internships
        - Resume preparation
        - Interview preparation
        - Skill development
        - Certifications
        - Career planning

        Give accurate, practical and easy-to-understand answers.
        Personalize the answer using this student profile when relevant:

        {context}

        Student question:
        {question}
        """

        try:
            with st.chat_message("assistant"):
                with st.spinner("CareerMate AI is thinking..."):
                    response = client.models.generate_content(
                        model="gemini-3.5-flash-lite",
                        contents=prompt
                    )

                    answer = response.text or "Sorry, I could not generate an answer."

                    st.write(answer)

            con = connect()
            cur = con.cursor()

            cur.execute(
                "INSERT INTO chats (user_id,role,message) VALUES (?,?,?)",
                (st.session_state.user_id, "assistant", answer)
            )

            con.commit()
            con.close()

        except Exception as e:
            st.error(f"AI response error: {e}")


# ---------------- MAIN APPLICATION ----------------

if "user_id" not in st.session_state:

    login()

else:

    st.sidebar.markdown("""
    <div style="text-align:center; padding:15px 5px;">
        <h1 style="color:white !important;">🎓</h1>
        <h2 style="color:white !important;">CareerMate AI</h2>
        <p style="color:#d9c9ef;">YOUR CAREER COMPANION</p>
    </div>
    """, unsafe_allow_html=True)

    st.sidebar.markdown(
        f"Welcome, **{st.session_state.student_name}**!"
    )

    st.sidebar.divider()

    pages = [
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

    page = st.sidebar.radio("NAVIGATION", pages)

    st.sidebar.divider()

    if st.sidebar.button("🚪 Logout", use_container_width=True):
        st.session_state.clear()
        st.rerun()

    st.sidebar.markdown(
        "<p style='text-align:center;color:#d9c9ef;'>Made for your future ✨</p>",
        unsafe_allow_html=True
    )

    if page == "Home":
        home()

    elif page == "AI Career Chatbot":
        ai_chatbot()

    elif page == "Student Profile":
        student_profile()

    elif page == "Skill Assessment":
        skill_assessment()

    elif page == "Career Recommendations":
        career_recommendations()

    elif page == "Internships":
        internships()

    elif page == "Jobs & Applications":
        jobs()

    elif page == "Resume Builder":
        resume_builder()

    elif page == "Interview Preparation":
        interview_preparation()

    elif page == "Learning Resources":
        learning_resources()
