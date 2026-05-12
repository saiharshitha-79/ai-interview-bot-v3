import streamlit as st
import pandas as pd
import os
import time
from datetime import datetime
import matplotlib.pyplot as plt
from gtts import gTTS

# Custom Modules
from chatbot import ChatbotManager
from resume_parser import parse_resume
from question_generator import QuestionGenerator
from evaluator import AnswerEvaluator
from database import init_db, save_record, get_all_records

# -- Initialize Session State Variables --
if 'chatbot' not in st.session_state:
    st.session_state.chatbot = ChatbotManager()
if 'q_gen_v3' not in st.session_state:
    st.session_state.q_gen_v3 = QuestionGenerator()
if 'evaluator' not in st.session_state:
    st.session_state.evaluator = AnswerEvaluator()
if 'messages' not in st.session_state:
    st.session_state.messages = [{"role": "bot", "content": "Hello! I'm your AI Interview Assistant. Let's get started!"}]
if 'extracted_skills' not in st.session_state:
    st.session_state.extracted_skills = []

# V3 Enterprise Session State Variables
if 'total_q' not in st.session_state:
    st.session_state.total_q = 0
if 'current_q_num' not in st.session_state:
    st.session_state.current_q_num = 0
if 'asked_ids' not in st.session_state:
    st.session_state.asked_ids = []
if 'current_q' not in st.session_state:
    st.session_state.current_q = None
if 'target_difficulty' not in st.session_state:
    st.session_state.target_difficulty = "Easy"
if 'target_category' not in st.session_state:
    st.session_state.target_category = "HR"
if 'q_start_time' not in st.session_state:
    st.session_state.q_start_time = None
if 'is_evaluating' not in st.session_state:
    st.session_state.is_evaluating = False
if 'last_eval_res' not in st.session_state:
    st.session_state.last_eval_res = None

# Initialize database
init_db()

# -- UI Configuration & Styling --
st.set_page_config(page_title="AI PrepBot V3 Enterprise", page_icon="📈", layout="wide")

st.markdown("""
<style>
    .stApp {
        background-color: #0E1117;
        color: #FAFAFA;
    }
    .main-header {
        font-size: 2.5rem;
        font-weight: 800;
        color: #00E676;
        text-align: center;
        margin-bottom: 30px;
    }
    .feedback-box {
        background-color: #1A1C23;
        border-left: 5px solid #00E676;
        padding: 15px;
        border-radius: 5px;
        margin-top: 15px;
    }
    .cheat-box {
        background-color: #3f1010;
        border-left: 5px solid #ff4b4b;
        padding: 15px;
        border-radius: 5px;
        margin-top: 15px;
    }
    .study-guide {
        background-color: #2D3748;
        border: 1px solid #4A5568;
        padding: 20px;
        border-radius: 10px;
        margin-top: 20px;
    }
</style>
""", unsafe_allow_html=True)

# -- Navigation Sidebar --
st.sidebar.title("🧠 Navigation (V3)")
app_mode = st.sidebar.radio("Go to:", ["General Chat", "Setup Interview", "Active Interview", "Analytics & Study Guide"])

# -----------------
# 1. General Chat
# -----------------
if app_mode == "General Chat":
    st.markdown("<div class='main-header'>💬 General AI Assistant</div>", unsafe_allow_html=True)
    st.write("Ask me anything about how this app works, or small talk before the interview!")
    
    for msg in st.session_state.messages:
        with st.chat_message(msg["role"]):
            st.markdown(msg["content"])
            
    user_input = st.chat_input("Say something...")
    if user_input:
        st.session_state.messages.append({"role": "user", "content": user_input})
        with st.chat_message("user"):
            st.markdown(user_input)
            
        bot_response = st.session_state.chatbot.get_response(user_input)
        st.session_state.messages.append({"role": "bot", "content": bot_response})
        with st.chat_message("bot"):
            st.markdown(bot_response)

# -----------------
# 2. Setup Interview
# -----------------
elif app_mode == "Setup Interview":
    st.markdown("<div class='main-header'>⚙️ Interview Configuration (V3)</div>", unsafe_allow_html=True)
    
    col1, col2 = st.columns(2)
    with col1:
        st.subheader("1. Resume Upload (ATS Engine)")
        uploaded_file = st.file_uploader("Upload your PDF resume", type=['pdf'])
        if uploaded_file is not None:
            with st.spinner("Analyzing Resume with NLP..."):
                skills, orgs, dates = parse_resume(uploaded_file)
                st.session_state.extracted_skills = skills
                
            st.success("Analysis Complete!")
            if skills:
                st.write(f"**Technical Skills Found:** {', '.join(skills)}")
            if orgs:
                st.write(f"**Organizations (NER):** {', '.join(orgs)}")
            if dates:
                st.write(f"**Experience/Dates (NER):** {', '.join(dates)}")
                
    with col2:
        st.subheader("2. Interview Mode")
        mode = st.selectbox("Select Focus Area", ["HR & Behavioral", "Technical"])
        question_count = st.slider("Total Questions to Ask", 1, 5, 3)
        st.info("💡 **V3 Note:** The difficulty is now dynamic. You will start at 'Easy'. If you perform well, the AI will dynamically fetch harder questions to challenge you.")
        
        if st.button("Start Interview Session", use_container_width=True):
            st.session_state.total_q = question_count
            st.session_state.current_q_num = 1
            st.session_state.asked_ids = []
            st.session_state.target_difficulty = "Easy"
            
            if mode == "HR & Behavioral":
                st.session_state.target_category = "HR"
            else:
                st.session_state.target_category = "Technical"
                
            # Fetch the first question
            st.session_state.current_q = st.session_state.q_gen_v3.get_single_dynamic_question(
                st.session_state.target_category, 
                st.session_state.target_difficulty, 
                st.session_state.asked_ids
            )
            
            st.session_state.q_start_time = time.time()
            st.session_state.is_evaluating = False
            
            if st.session_state.current_q:
                st.session_state.asked_ids.append(st.session_state.current_q['id'])
                st.success("Session configured. Go to 'Active Interview' to begin!")
            else:
                st.error("No questions found for the selected criteria.")

# -----------------
# 3. Active Interview
# -----------------
elif app_mode == "Active Interview":
    st.markdown("<div class='main-header'>🎤 Mock Interview</div>", unsafe_allow_html=True)
    
    if st.session_state.total_q == 0:
        st.info("No active interview. Please go to 'Setup Interview' first.")
    elif st.session_state.current_q_num > st.session_state.total_q:
        st.success("Interview Completed! Check the Analytics Dashboard for your full performance.")
        if st.button("Start New Session"):
            st.session_state.total_q = 0
            st.rerun()
    else:
        current_q = st.session_state.current_q
        progress = (st.session_state.current_q_num - 1) / st.session_state.total_q
        st.progress(progress)
        
        st.write(f"**Question {st.session_state.current_q_num} of {st.session_state.total_q}** | Category: {current_q['category']} | Active Difficulty: {current_q['difficulty']}")
        st.markdown(f"### {current_q['question']}")
        
        # Audio TTS Feature
        audio_file = f"temp_audio_v3_{current_q['id']}.mp3"
        if not os.path.exists(audio_file):
            try:
                tts = gTTS(current_q['question'], lang='en', slow=False)
                tts.save(audio_file)
            except Exception:
                pass
                
        if os.path.exists(audio_file):
            st.audio(audio_file, format='audio/mp3')
            
        user_answer = st.text_area("Your Answer:", height=150, disabled=st.session_state.is_evaluating)
        
        if not st.session_state.is_evaluating:
            if st.button("Submit Answer", type="primary"):
                time_taken = time.time() - st.session_state.q_start_time
                
                with st.spinner("Analyzing semantics and calculating WPM..."):
                    eval_res = st.session_state.evaluator.evaluate(
                        user_answer, 
                        current_q['expected_answer'], 
                        current_q['keywords'],
                        time_taken_sec=time_taken
                    )
                    
                    st.session_state.last_eval_res = eval_res
                    st.session_state.is_evaluating = True
                    
                    if not eval_res['is_cheat']:
                        save_record(current_q['question'], current_q['category'], eval_res['score'])
                st.rerun()
                
        else:
            # Show Evaluation
            eval_res = st.session_state.last_eval_res
            
            if eval_res['is_cheat']:
                st.markdown(f"<div class='cheat-box'>", unsafe_allow_html=True)
                st.metric(label="Score", value=eval_res['score_text'])
                st.write("**Violation:**", eval_res['feedback'])
                st.markdown("</div>", unsafe_allow_html=True)
            else:
                st.markdown(f"<div class='feedback-box'>", unsafe_allow_html=True)
                col1, col2 = st.columns([1, 4])
                with col1:
                    st.metric(label="IRQ Score", value=eval_res['score_text'])
                with col2:
                    st.write("**Feedback:**", eval_res['feedback'])
                    if eval_res['missing_keywords']:
                        st.write(f"**Missed Keywords:** {', '.join(eval_res['missing_keywords'])}")
                st.markdown("</div>", unsafe_allow_html=True)
                
            # Next Question Logic (Ontology Mapping)
            if st.button("Proceed to Next Question"):
                if not eval_res['is_cheat']:
                    if eval_res['score'] >= 7:
                        if st.session_state.target_difficulty == "Easy":
                            st.session_state.target_difficulty = "Medium"
                        elif st.session_state.target_difficulty == "Medium":
                            st.session_state.target_difficulty = "Hard"
                    elif eval_res['score'] <= 4:
                        if st.session_state.target_difficulty == "Hard":
                            st.session_state.target_difficulty = "Medium"
                        elif st.session_state.target_difficulty == "Medium":
                            st.session_state.target_difficulty = "Easy"
                
                st.session_state.current_q_num += 1
                if st.session_state.current_q_num <= st.session_state.total_q:
                    # Fetch Next
                    next_q = st.session_state.q_gen_v3.get_single_dynamic_question(
                        st.session_state.target_category, 
                        st.session_state.target_difficulty, 
                        st.session_state.asked_ids
                    )
                    if next_q:
                        st.session_state.current_q = next_q
                        st.session_state.asked_ids.append(next_q['id'])
                    else:
                        st.error("Ran out of questions in the database for this track.")
                        st.session_state.total_q = st.session_state.current_q_num - 1 # force end
                        
                st.session_state.is_evaluating = False
                st.session_state.q_start_time = time.time()
                st.rerun()

# -----------------
# 4. Analytics & Study Guide
# -----------------
elif app_mode == "Analytics & Study Guide":
    st.markdown("<div class='main-header'>📈 Performance & Study Guides</div>", unsafe_allow_html=True)
    
    records = get_all_records()
    
    if not records:
        st.info("No interview data available yet in the database. Complete an interview to see your stats.")
    else:
        df = pd.DataFrame(records)
        overall_avg = df['score'].mean()
        
        c1, c2, c3 = st.columns(3)
        with c1:
            st.metric("Total Answers Evaluated", len(df))
        with c2:
            st.metric("Overall Average Score", f"{overall_avg:.1f} / 10")
        with c3:
            cat_avg = df.groupby('category')['score'].mean()
            st.metric("Highest Category Score", cat_avg.idxmax() if not df.empty else "N/A")
            
        st.divider()
        col_c, col_t = st.columns(2)
        with col_c:
            st.subheader("Scores by Category")
            if not df.empty:
                st.bar_chart(cat_avg)
                
        with col_t:
            st.subheader("Recent History")
            st.dataframe(df[['timestamp', 'category', 'score']].tail(10), use_container_width=True)
            
        # V2 Automated Study Guide
        st.markdown("<div class='study-guide'>", unsafe_allow_html=True)
        st.markdown("### 📚 Automated Study Guide")
        if not cat_avg.empty:
            weakest_cat = cat_avg.idxmin()
            weakest_score = cat_avg.min()
            st.write(f"Your weakest category is **{weakest_cat}** with an average score of **{weakest_score:.1f}/10**.")
            st.write("#### Recommended Focus Areas:")
            if "HR" in weakest_cat:
                st.write("- Practice the **STAR method** (Situation, Task, Action, Result) for behavioral questions.")
                st.write("- Focus on framing weaknesses as areas of active improvement.")
            elif "Python" in weakest_cat:
                st.write("- Review Core Data Structures (Dictionaries, Tuples, Sets).")
                st.write("- Understand Object-Oriented concepts like Inheritance and Polymorphism in Python.")
            elif "DBMS" in weakest_cat:
                st.write("- Brush up on SQL Joins and Normalization forms.")
                st.write("- Review Indexing and query optimization techniques.")
            else:
                st.write("- Review fundamentals for this role and ensure your answers include industry-standard keywords.")
        st.markdown("</div>", unsafe_allow_html=True)
