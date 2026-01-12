import streamlit as st
import pandas as pd
from sklearn.feature_extraction.text import CountVectorizer
from sklearn.naive_bayes import MultinomialNB
from sklearn.model_selection import train_test_split
from sklearn.pipeline import Pipeline
import pymongo
from datetime import datetime
import os

# --- PAGE CONFIGURATION ---
st.set_page_config(page_title="SafeMail AI", page_icon="🛡️", layout="wide")

# --- SESSION STATE (Memory) ---
if 'analyzed' not in st.session_state:
    st.session_state['analyzed'] = False
if 'prediction' not in st.session_state:
    st.session_state['prediction'] = None
if 'probs' not in st.session_state:
    st.session_state['probs'] = None

# --- 1. MODEL LOADING ---
@st.cache_resource
def load_model():
    try:
        url = "https://raw.githubusercontent.com/mohitgupta-omg/Kaggle-SMS-Spam-Collection-Dataset-/master/spam.csv"
        df = pd.read_csv(url, encoding='latin-1')
        
        # CLEANUP: Keep only first 2 columns (Label and Message)
        df = df.iloc[:, :2]
        df.columns = ['label', 'message']
        
        # TRAIN
        X_train, X_test, y_train, y_test = train_test_split(df['message'], df['label'], test_size=0.2, random_state=42)
        model = Pipeline([('vectorizer', CountVectorizer()), ('classifier', MultinomialNB())])
        model.fit(X_train, y_train)
        return model
    except Exception as e:
        st.error(f"Model Error: {e}")
        return None

model = load_model()

# --- 2. DATABASE SAVING ---
def save_to_db(text, label):
    try:
        # Try MongoDB
        client = pymongo.MongoClient("mongodb://localhost:27017/", serverSelectionTimeoutMS=2000)
        client.server_info() # Force check
        db = client["spam_detection_db"]
        db.user_reports.insert_one({"text": text, "label": label, "time": datetime.now()})
        return "✅ Report Saved to Database!"
    except:
        # Fallback to Text File
        with open("backup_reports.txt", "a") as f:
            f.write(f"{datetime.now()} | {label} | {text}\n")
        return "⚠️ Database offline. Saved to local backup file."

# --- 3. MAIN UI ---
col_1, col_2 = st.columns([1, 5])
with col_1:
    st.image("https://cdn-icons-png.flaticon.com/512/2092/2092663.png", width=80)
with col_2:
    st.title("SafeMail AI Detector")
    st.write("Secure your inbox with Machine Learning.")

email_input = st.text_area("Paste the suspicious email text here:", height=150)

if st.button("🔍 Check Email"):
    if model and email_input:
        st.session_state['analyzed'] = True
        st.session_state['prediction'] = model.predict([email_input])[0]
        st.session_state['probs'] = model.predict_proba([email_input])[0]
    elif not email_input:
        st.warning("Please paste some text first.")

# --- 4. RESULTS & ACTION PLAN ---
if st.session_state['analyzed']:
    pred = st.session_state['prediction']
    probs = st.session_state['probs']
    
    st.markdown("---")
    
    if pred == 'spam':
        # === SPAM RESULT ===
        st.error(f"🚨 **DANGER: SPAM DETECTED!** (Confidence: {probs[1]*100:.1f}%)")
        
        # === ACTION PLAN (The New Feature) ===
        st.subheader("🛡️ Recommended Actions")
        
        col_act1, col_act2 = st.columns(2)
        
        with col_act1:
            st.warning("⚠️ **Immediate Steps:**")
            st.write("1. **Do NOT Click** any links.")
            st.write("2. **Do NOT Reply** to the sender.")
            st.write("3. **Block** the email address immediately.")
        
        with col_act2:
            st.info("👮 **Report to Authorities:**")
            st.write("If you lost money or data, report it here:")
            # Official Links
            st.link_button("🇮🇳 Report Cyber Crime (India)", "https://cybercrime.gov.in/")
            st.link_button("🌐 Report Phishing to Google", "https://safebrowsing.google.com/safebrowsing/report_phish/")

    else:
        # === SAFE RESULT ===
        st.success(f"✅ **SAFE: This looks like a normal email.** (Confidence: {probs[0]*100:.1f}%)")
        st.write("However, always be careful with sensitive information.")

    # === REPORTING BUTTONS ===
    st.markdown("---")
    st.write("**Help us improve the AI:**")
    c1, c2 = st.columns(2)
    if c1.button("This was actually SPAM"):
        st.toast(save_to_db(email_input, "spam"))
    if c2.button("This was actually SAFE"):
        st.toast(save_to_db(email_input, "ham"))

# --- 5. SECURE ADMIN PANEL ---
st.sidebar.markdown("---")
st.sidebar.header("🔐 Admin Access")

# Password Field
admin_pass = st.sidebar.text_input("Enter Password", type="password")

if admin_pass == "admin123":  # <--- YOUR PASSWORD
    st.sidebar.success("Access Granted")
    st.header("📊 Admin Database View")
    
    # Try to show MongoDB
    try:
        client = pymongo.MongoClient("mongodb://localhost:27017/", serverSelectionTimeoutMS=1000)
        client.server_info()
        data = list(client["spam_detection_db"]["user_reports"].find())
        st.subheader("Live Database Records")
        if data:
            st.dataframe(pd.DataFrame(data).astype(str))
        else:
            st.info("Database is empty.")
    except:
        st.error("MongoDB is offline.")
    
    # Show Backup File
    if os.path.exists("backup_reports.txt"):
        with st.expander("📂 View Backup Text File"):
            with open("backup_reports.txt", "r") as f:
                st.text(f.read())
elif admin_pass:
    st.sidebar.error("Wrong Password!")