import os, json, urllib.request, random, smtplib, time, re
from datetime import datetime
from email.mime.text import MIMEText
from flask import Flask, render_template, request, session, redirect, url_for, jsonify
from functools import wraps

app = Flask(__name__, template_folder='template', static_folder='static')
app.secret_key = os.environ.get("SECRET_KEY", "pro-ai-secret")
GENAI_API = os.environ.get("GENAI_API", "")
ADMIN_PASSWORD = os.environ.get("ADMIN_PASSWORD", "admin123")
EMAIL_USER = os.environ.get("EMAIL_USER", "")
EMAIL_PASS = os.environ.get("EMAIL_PASS", "")

# --- USERS SAVED TO FILE ---
USERS_FILE = "users.json"
def load_users():
    try:
        with open(USERS_FILE) as f:
            return json.load(f)
    except:
        return {}
def save_users():
    try:
        with open(USERS_FILE, "w") as f:
            json.dump(USERS, f)
    except Exception as e:
        print("Save users error:", e)
USERS = load_users()

GAMES = [
  {"id":"chess","name":"Chess","emoji":"♟️","desc":"You vs AI"},
  {"id":"ludo","name":"Ludo King","emoji":"🎲","desc":"Computer / Local 2-4"},
  {"id":"snake","name":"Snake","emoji":"🐍","desc":"Real Snake"},
  {"id":"rps","name":"Rock Paper Scissors","emoji":"✂️","desc":"Turns + Spin"},
  {"id":"whot","name":"Whot","emoji":"🃏","desc":"Naija Whot vs Computer"},
  {"id":"tictactoe","name":"Tic Tac Toe","emoji":"❌","desc":"You vs Computer"},
  {"id":"memory","name":"Memory Match","emoji":"🧠","desc":"Find pairs"},
  {"id":"flappy","name":"Flappy Bird","emoji":"🐦","desc":"Tap to fly"},
  {"id":"breakout","name":"Breakout","emoji":"🧱","desc":"Break bricks"},
  {"id":"minesweeper","name":"Minesweeper","emoji":"💣","desc":"Avoid bombs"},
  {"id":"game2048","name":"2048","emoji":"🔢","desc":"Merge numbers"},
  {"id":"simon","name":"Simon Says","emoji":"🔴","desc":"Repeat colors"},
  {"id":"guess","name":"Guess Number","emoji":"🔢","desc":"Guess 1-100"},
  {"id":"trivia","name":"Trivia Quiz","emoji":"❓","desc":"Naija Quiz"},
  {"id":"hangman","name":"Hangman","emoji":"🔤","desc":"Guess word"},
]

def is_valid_email(email):
    return re.match(r'^[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}$', email) is not None

# --- LOGIN REQUIRED - FIXES Get Started SKIPPING LOGIN ---
def login_required(f):
    @wraps(f)
    def decorated(*args, **kwargs):
        if 'user' not in session and 'user_email' not in session and 'user_id' not in session:
            return redirect(url_for('login'))
        return f(*args, **kwargs)
    return decorated

# --- OTP SYSTEM ---
def generate_otp():
    return str(random.randint(100000, 999999))
def send_otp_email(to_email, otp, purpose):
    subject = f"Pro AI - Your {purpose} Code: {otp}"
    body = f"Hello,\n\nYour Pro AI {purpose} code is: {otp}\n\nExpires in 10 minutes. One-time use only. If you request a new code, old one dies.\n\n- Pro AI Team"
    if EMAIL_USER and EMAIL_PASS:
        try:
            msg = MIMEText(body)
            msg['Subject'] = subject
            msg['From'] = EMAIL_USER
            msg['To'] = to_email
            with smtplib.SMTP_SSL('smtp.gmail.com', 465, timeout=15) as server:
                server.login(EMAIL_USER, EMAIL_PASS)
                server.sendmail(EMAIL_USER, [to_email], msg.as_string())
            return True
        except Exception as e:
            print("Email error:", e)
            return False
    else:
        print(f"=== TEST OTP for {to_email} ({purpose}): {otp} ===")
        return False
def create_otp(email, purpose):
    otp = generate_otp()
    session['otp_code'] = otp
    session['otp_email'] = email
    session['otp_purpose'] = purpose
    session['otp_expires'] = time.time() + 600
    session['otp_used'] = False
    session['otp_attempts'] = 0
    sent = send_otp_email(email, otp, purpose)
    session['otp_debug'] = otp if not sent else None
    session.modified = True
    return otp
def check_otp(entered):
    if session.get('otp_used'):
        return False, "This code has already been used. Request a new one."
    if time.time() > session.get('otp_expires', 0):
        return False, "Code expired after 10 minutes. Request a new one."
    if entered != session.get('otp_code'):
        session['otp_attempts'] = session.get('otp_attempts', 0) + 1
        session.modified = True
        return False, f"Wrong code. {3 - session['otp_attempts']} tries left."
    session['otp_used'] = True
    session.modified = True
    return True, "Verified!"

# --- AI BRAIN - PLAIN AMERICAN ENGLISH ONLY, NO SLANG, NEVER SLEEPS ---
def get_offline_reply(msg):
    m = msg.lower().strip()
    now = datetime.now()
    if any(w in m for w in ['hello','hi','hey']):
        return "Hello. I am Pro AI. How can I help you today?"
    if 'time' in m:
        return f"The current time is {now.strftime('%I:%M %p')}."
    if 'date' in m or 'today' in m:
        return f"Today is {now.strftime('%A, %B %d, %Y')}."
    if 'who are you' in m or 'your name' in m:
        return "I am Pro AI, your personal assistant. I can answer questions, help with tasks, and provide information."
    if 'thank' in m:
        return "You are welcome. Let me know if you need anything else."
    if 'bye' in m:
        return "Goodbye. Have a great day."
    if 'help' in m:
        return "I can help you with questions, writing, planning, and information. What do you need help with?"
    return "I understand your message. Could you please provide more details so I can help you accurately?"

def get_ai_reply(msg):
    # Try Gemini first, with professional American English prompt
    if GENAI_API:
        try:
            url = f"https://generativelanguage.googleapis.com/v1beta/models/gemini-1.5-flash:generateContent?key={GENAI_API}"
            prompt = f"You are Pro AI, a professional personal assistant. Respond only in plain American English. Use clear, professional language. Do not use slang. User: {msg}"
            data = json.dumps({"contents":[{"parts":[{"text": prompt}]}]}).encode()
            req = urllib.request.Request(url, data=data, headers={"Content-Type":"application/json"})
            with urllib.request.urlopen(req, timeout=15) as res:
                j = json.loads(res.read().decode())
                text = j['candidates'][0]['content']['parts'][0]['text']
                if text and len(text.strip()) > 2:
                    return text.strip()
        except Exception as e:
            print("Gemini error, using offline brain:", e)
    # Fallback NEVER says sleeping / wahala - always answers
    return get_offline_reply(msg)

@app.route('/')
def splash():
    return render_template('splash.html')
@app.route('/index')
@login_required
def index():
    return render_template('index.html', games=GAMES)
@app.route('/home')
@login_required
def home():
    return render_template('index.html', games=GAMES)
@app.route('/games')
@login_required
def games():
    return render_template('games.html', games=GAMES)
@app.route('/games/<game_id>')
@login_required
def game_page(game_id):
    ids=[g['id'] for g in GAMES]
    if game_id not in ids:
        return redirect('/games')
    return render_template(f'games/{game_id}.html', games=GAMES)
@app.route('/features')
@login_required
def features():
    return render_template('features.html', games=GAMES)
@app.route('/stats')
@login_required
def stats():
    return render_template('stats.html', games=GAMES)
@app.route('/dashboard')
@login_required
def dashboard():
    return render_template('dashboard.html', games=GAMES)
@app.route('/admin')
def admin():
    if not session.get('is_admin'):
        return redirect('/login_password')
    return render_template('admin.html', games=GAMES)

# --- CHAT - FIXED: Date once per day handled in frontend, same session, no new chat on wake word ---
@app.route('/chat', methods=['GET','POST'])
@login_required
def chat():
    if 'messages' not in session:
        session['messages']=[{"role":"ai","text":"Hello. I am Pro AI. How can I help you today?","time":datetime.now().strftime("%I:%M %p"),"date":datetime.now().strftime("%B %d, %Y"),"status":"seen"}]
        session.modified=True
    if request.method=='POST':
        # Support both form (from chat.html) and JSON (from wake word)
        msg = request.form.get('message','')
        if not msg:
            j = request.get_json(silent=True) or {}
            msg = j.get('message','')
        # Wake word: "Professor, what is the time?" -> strip Professor, answer in SAME chat
        clean_msg = re.sub(r'^professor[,.]?\s*', '', msg, flags=re.I).strip() or msg
        if clean_msg:
            now=datetime.now()
            session['messages'].append({"role":"user","text":clean_msg,"time":now.strftime("%I:%M %p"),"date":now.strftime("%B %d, %Y"),"status":"sent"})
            reply = get_ai_reply(clean_msg)
            for m in session['messages']:
                if m.get('role')=='user':
                    m['status']='seen'
            session['messages'].append({"role":"ai","text":reply,"time":datetime.now().strftime("%I:%M %p"),"date":datetime.now().strftime("%B %d, %Y"),"status":"seen"})
            session.modified=True
            # If AJAX / fetch, return JSON so frontend does NOT reload and does NOT create new chat
            if request.headers.get('Content-Type','').startswith('application/x-www-form-urlencoded') or request.is_json or 'fetch' in request.headers.get('X-Requested-With','').lower() or request.args.get('ajax')=='1':
                return jsonify({'reply': reply, 'messages': session['messages']})
            # If normal form post from old template, return JSON too
            if request.form.get('message') is not None and request.headers.get('Accept','').find('application/json')!=-1:
                return jsonify({'reply': reply})
    # GET: render chat, frontend will group dates (show date once per day)
    return render_template('chat.html', messages=session.get('messages',[]))

@app.route('/clear-chat')
@login_required
def clear_chat():
    session.pop('messages',None)
    return redirect('/chat')

@app.route('/login', methods=['GET','POST'])
def login():
    error=None
    if request.method=='POST':
        email=request.form.get('email','').strip().lower()
        pwd=request.form.get('password','')
        if not is_valid_email(email):
            error="That email is not valid. Example: victor@gmail.com"
        else:
            user=USERS.get(email)
            if user and user['password']==pwd:
                session['user']=user['name'];session['user_email']=email
                return redirect('/index')
            else:
                error="Account not found or wrong password. Register first or use Forgot Password."
    return render_template('login.html', error=error)

@app.route('/register', methods=['GET','POST'])
def register():
    error=None
    if request.method=='POST':
        name=request.form.get('name','').strip()
        email=request.form.get('email','').strip().lower()
        pwd=request.form.get('password','')
        if not is_valid_email(email):
            error="That email is not valid. Check it - e.g. victor@gmail.com"
        elif email in USERS:
            error="This email already has an account. Please Login."
        else:
            session['pending_name']=name;session['pending_email']=email;session['pending_password']=pwd
            create_otp(email, "Registration")
            return redirect('/verify_otp')
    return render_template('register.html', error=error)

@app.route('/verify_otp', methods=['GET','POST'])
def verify_otp():
    error=None;success=None
    remaining=int(session.get('otp_expires',0)-time.time())
    if remaining<0: remaining=0
    if request.method=='POST':
        if request.form.get('action')=='resend':
            email=session.get('otp_email') or session.get('pending_email')
            purpose=session.get('otp_purpose','Verification')
            if email:
                create_otp(email, purpose)
                success="New code sent! Old code is now dead. Check your email."
                remaining=600
            return render_template('verify_otp.html', error=error, success=success, remaining=remaining, debug_code=session.get('otp_debug'), email=session.get('otp_email'))
        entered=request.form.get('otp','').strip()
        ok,msg=check_otp(entered)
        if not ok:
            error=msg
        else:
            purpose=session.get('otp_purpose')
            if purpose=="Registration":
                email=session.get('pending_email')
                USERS[email]={"name":session.get('pending_name','Victor'),"password":session.get('pending_password','')}
                save_users()
                session['user']=session.get('pending_name','Victor');session['user_email']=email
                session.pop('pending_name',None);session.pop('pending_email',None);session.pop('pending_password',None)
                return redirect('/index')
            elif purpose in ["Forgot Password","Reset Password"]:
                return redirect('/reset_password')
            elif purpose in ["Set Password","Change Password"]:
                return redirect('/set_password')
            elif purpose=="App Lock":
                return redirect('/index')
            else:
                return redirect('/index')
    return render_template('verify_otp.html', error=error, success=success, remaining=remaining, debug_code=session.get('otp_debug'), email=session.get('otp_email'))

@app.route('/forgot_password', methods=['GET','POST'])
def forgot_password():
    error=None
    if request.method=='POST':
        email=request.form.get('email','').strip().lower()
        if not is_valid_email(email):
            error="That email is not valid."
            return render_template('forgot_password.html', error=error)
        session['pending_email']=email
        create_otp(email, "Forgot Password")
        return redirect('/verify_otp')
    return render_template('forgot_password.html', error=error)

@app.route('/reset_password', methods=['GET','POST'])
def reset_password():
    if request.method=='POST':
        pwd=request.form.get('password','')
        email=session.get('pending_email') or session.get('user_email')
        if email:
            if email in USERS:
                USERS[email]['password']=pwd
            else:
                USERS[email]={"name":session.get('user','Victor'),"password":pwd}
            save_users()
        session.pop('otp_code',None);session['otp_used']=True
        return redirect('/login')
    return render_template('reset_password.html')

@app.route('/set_password', methods=['GET','POST'])
def set_password():
    if request.method=='POST':
        if not session.get('otp_used'):
            email=session.get('user_email') or session.get('pending_email','')
            if email and is_valid_email(email):
                create_otp(email, "Set Password")
                return redirect('/verify_otp')
        pwd=request.form.get('password','')
        email=session.get('user_email') or session.get('pending_email')
        if email:
            if email in USERS:
                USERS[email]['password']=pwd
            else:
                USERS[email]={"name":session.get('user','Victor'),"password":pwd}
            save_users()
        session.pop('otp_code',None);session['otp_used']=True
        return redirect('/login')
    return render_template('set_password.html')

@app.route('/login_password', methods=['GET','POST'])
def login_password():
    if request.method=='POST':
        if request.form.get('password')==ADMIN_PASSWORD:
            session['is_admin']=True
            return redirect('/admin')
    return render_template('login_password.html')
@app.route('/logout')
def logout():
    session.clear()
    return redirect('/login')

@app.route('/profile')
@login_required
def profile():
    return render_template('profile.html', user=session.get('user','Victor'))
@app.route('/edit_profile', methods=['GET','POST'])
@login_required
def edit_profile():
    if request.method=='POST':
        session['user']=request.form.get('name','Victor')
        return redirect('/profile')
    return render_template('edit_profile.html', user=session.get('user','Victor'))
@app.route('/settings', methods=['GET','POST'])
@login_required
def settings():
    return render_template('settings.html')
@app.route('/security')
@login_required
def security():
    return render_template('security.html')
@app.route('/lock', methods=['GET','POST'])
def lock():
    error=None
    if request.method=='POST':
        email=request.form.get('email','').strip().lower() or session.get('user_email','')
        if not is_valid_email(email):
            error="Enter a valid email to receive OTP."
            return render_template('lock.html', error=error)
        create_otp(email, "App Lock")
        return redirect('/verify_otp')
    return render_template('lock.html')
@app.route('/error')
def error_page():
    return render_template('error.html')
@app.errorhandler(404)
def not_found(e):
    return render_template('error.html'), 404
@app.errorhandler(500)
def server_error(e):
    return render_template('error.html'), 500

if __name__=='__main__':
    port=int(os.environ.get("PORT",5000))
    app.run(host='0.0.0.0', port=port)
