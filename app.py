import os, json, urllib.request, random, smtplib, time, re
from datetime import datetime
from email.mime.text import MIMEText
from flask import Flask, render_template, request, session, redirect, url_for, jsonify
from functools import wraps
from zoneinfo import ZoneInfo

app = Flask(__name__, template_folder='template', static_folder='static')
app.secret_key = os.environ.get("SECRET_KEY", "pro-ai-secret")
GENAI_API = os.environ.get("GENAI_API", "")
ADMIN_PASSWORD = os.environ.get("ADMIN_PASSWORD", "admin123")
EMAIL_USER = os.environ.get("EMAIL_USER", "")
EMAIL_PASS = os.environ.get("EMAIL_PASS", "")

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
  {"id":"whot","name":"Whot","emoji":"🃏","desc":"Whot vs Computer"},
  {"id":"tictactoe","name":"Tic Tac Toe","emoji":"❌","desc":"You vs Computer"},
  {"id":"memory","name":"Memory Match","emoji":"🧠","desc":"Find pairs"},
  {"id":"flappy","name":"Flappy Bird","emoji":"🐦","desc":"Tap to fly"},
  {"id":"breakout","name":"Breakout","emoji":"🧱","desc":"Break bricks"},
  {"id":"minesweeper","name":"Minesweeper","emoji":"💣","desc":"Avoid bombs"},
  {"id":"2048","name":"2048","emoji":"🔢","desc":"Merge numbers"},
  {"id":"simon","name":"Simon Says","emoji":"🔴","desc":"Repeat colors"},
  {"id":"guess","name":"Guess Number","emoji":"🔢","desc":"Guess 1-100"},
  {"id":"trivia","name":"Trivia Quiz","emoji":"❓","desc":"General Knowledge Quiz"},
  {"id":"hangman","name":"Hangman","emoji":"🔤","desc":"Guess word"},
  {"id":"whack","name":"Whack-a-Mole","emoji":"🔨","desc":"Tap the mole fast"},
  {"id":"puzzle","name":"Puzzle Slider","emoji":"🧩","desc":"Levels 3x3, 4x4, 5x5"},
  {"id":"deadash","name":"Dead Ash 3D","emoji":"🧟","desc":"Minecraft x Free Fire - Survival 3D"},
]

def is_valid_email(email):
    return re.match(r'^[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}$', email) is not None

def login_required(f):
    @wraps(f)
    def decorated(*args, **kwargs):
        if 'user' not in session and 'user_email' not in session and 'user_id' not in session:
            return redirect(url_for('login'))
        return f(*args, **kwargs)
    return decorated

def admin_required(f):
    @wraps(f)
    def decorated(*args, **kwargs):
        if not session.get('is_admin'):
            return redirect('/login_password')
        return f(*args, **kwargs)
    return decorated

def get_user_now(user_timezone):
    try:
        if user_timezone:
            tz = ZoneInfo(user_timezone)
            return datetime.now(tz)
    except Exception:
        pass
    return datetime.now()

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
    if session.get('otp_attempts', 0) >= 3:
        return False, "Too many wrong tries. Request a new code."
    if session.get('otp_used'):
        return False, "This code has already been used. Request a new one."
    if time.time() > session.get('otp_expires', 0):
        return False, "Code expired after 10 minutes. Request a new one."
    if entered != session.get('otp_code'):
        session['otp_attempts'] = session.get('otp_attempts', 0) + 1
        session.modified = True
        left = max(0, 3 - session['otp_attempts'])
        if left == 0:
            return False, "Too many wrong tries. Request a new code."
        return False, f"Wrong code. {left} tries left."
    session['otp_used'] = True
    session.modified = True
    return True, "Verified!"

def get_offline_reply(msg, user_timezone="UTC"):
    now = get_user_now(user_timezone)
    m = msg.lower().strip()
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

def get_ai_reply(msg, user_timezone="UTC"):
    if GENAI_API:
        try:
            url = f"https://generativelanguage.googleapis.com/v1beta/models/gemini-1.5-flash:generateContent?key={GENAI_API}"
            now = get_user_now(user_timezone)
            prompt = f"You are Pro AI, a professional personal assistant. Respond only in plain American English. Use clear, professional language. Do not use slang. The user's local time is {now.strftime('%I:%M %p')} on {now.strftime('%A, %B %d, %Y')}. User: {msg}"
            data = json.dumps({"contents":[{"parts":[{"text": prompt}]}]}).encode()
            req = urllib.request.Request(url, data=data, headers={"Content-Type":"application/json"})
            with urllib.request.urlopen(req, timeout=15) as res:
                j = json.loads(res.read().decode())
                text = j['candidates'][0]['content']['parts'][0]['text']
                if text and len(text.strip()) > 2:
                    return text.strip()
        except Exception as e:
            print("Gemini error, using offline brain:", e)
    return get_offline_reply(msg, user_timezone)

# PWA - Serve sw.js from root so scope is / not /static/
@app.route('/sw.js')
def sw():
    return app.send_static_file('sw.js'), 200, {'Content-Type': 'application/javascript', 'Service-Worker-Allowed': '/'}
@app.route('/.well-known/assetlinks.json')
def assetlinks():
    try:
        return app.send_static_file('.well-known/assetlinks.json'), 200, {'Content-Type': 'application/json'}
    except Exception:
        return jsonify([]), 200

@app.route('/')
def splash():
    return render_template('splash.html')
@app.route('/index')
@login_required
def index():
    return render_template('index.html', games=GAMES, user=session.get('user','User'))
@app.route('/home')
@login_required
def home():
    return render_template('index.html', games=GAMES, user=session.get('user','User'))
@app.route('/games')
@login_required
def games():
    return render_template('games.html', games=GAMES, user=session.get('user','User'))
@app.route('/games/<game_id>')
@login_required
def game_page(game_id):
    ids=[g['id'] for g in GAMES]
    if game_id not in ids:
        return redirect('/games')
    try:
        return render_template(f'games/{game_id}.html', games=GAMES, user=session.get('user','User'))
    except Exception:
        return redirect('/games')
@app.route('/features')
@login_required
def features():
    return render_template('features.html', games=GAMES, user=session.get('user','User'))
@app.route('/stats')
@login_required
def stats():
    return render_template('stats.html', games=GAMES, user=session.get('user','User'))
@app.route('/dashboard')
@login_required
def dashboard():
    return render_template('dashboard.html', games=GAMES, user=session.get('user','User'))

@app.route('/admin')
def admin():
    if not session.get('is_admin'):
        return redirect('/login_password')
    return render_template('admin.html', games=GAMES, users=USERS, total_users=len(USERS), total_games=len(GAMES))
@app.route('/admin/users')
@admin_required
def admin_users():
    return render_template('admin.html', games=GAMES, users=USERS, total_users=len(USERS), total_games=len(GAMES))
@app.route('/admin/delete_user/<email>')
@admin_required
def admin_delete_user(email):
    if email in USERS:
        del USERS[email]
        save_users()
    return redirect('/admin')
@app.route('/admin/settings', methods=['GET','POST'])
@admin_required
def admin_settings():
    if request.method=='POST':
        session['app_name'] = request.form.get('app_name','Pro AI')
        session['admin_announcement'] = request.form.get('announcement','')
        session.modified = True
        return redirect('/admin')
    return render_template('admin.html', games=GAMES, users=USERS, total_users=len(USERS), total_games=len(GAMES))
@app.route('/login_password', methods=['GET','POST'])
def login_password():
    if request.method=='POST':
        if request.form.get('password')==ADMIN_PASSWORD:
            session['is_admin']=True
            return redirect('/admin')
    return render_template('login_password.html')

@app.route('/chat', methods=['GET','POST'])
@login_required
def chat():
    if 'messages' not in session:
        tz = request.form.get('timezone','UTC') if request.method=='POST' else 'UTC'
        now = get_user_now(tz)
        session['messages']=[{"role":"ai","text":"Hello. I am Pro AI. How can I help you today?","time":now.strftime("%I:%M %p"),"date":now.strftime("%B %d, %Y"),"status":"seen"}]
        session.modified=True
    if request.method=='POST':
        msg = request.form.get('message','')
        if not msg:
            j = request.get_json(silent=True) or {}
            msg = j.get('message','')
            user_tz = j.get('timezone','UTC')
        else:
            user_tz = request.form.get('timezone','UTC')
        clean_msg = re.sub(r'^professor[,.]?\s*', '', msg, flags=re.I).strip() or msg
        if clean_msg:
            now = get_user_now(user_tz)
            session['messages'].append({"role":"user","text":clean_msg,"time":now.strftime("%I:%M %p"),"date":now.strftime("%B %d, %Y"),"status":"sent"})
            reply = get_ai_reply(clean_msg, user_tz)
            for m in session['messages']:
                if m.get('role')=='user':
                    m['status']='seen'
            now2 = get_user_now(user_tz)
            session['messages'].append({"role":"ai","text":reply,"time":now2.strftime("%I:%M %p"),"date":now2.strftime("%B %d, %Y"),"status":"seen"})
            if len(session['messages']) > 20:
                session['messages'] = session['messages'][-20:]
            session.modified=True
            return jsonify({'reply': reply, 'messages': session['messages']})
    return render_template('chat.html', messages=session.get('messages',[]), user=session.get('user','User'))

@app.route('/clear-chat')
@login_required
def clear_chat():
    session.pop('messages',None)
    return redirect('/chat')

@app.route('/login', methods=['GET','POST'])
def login():
    error=None; show_register=False; show_forgot=False
    typed_email = ''
    if request.method=='POST':
        typed_email = request.form.get('email','').strip().lower()
        email = typed_email
        pwd=request.form.get('password','')
        if not is_valid_email(email):
            error="That email is not valid. Example: you@example.com"
        elif email not in USERS:
            error=f"No account found for {email}. You have not registered with this email before. Please create an account first."
            show_register=True
        elif USERS[email]['password'] != pwd:
            error="Wrong password for this email. Please try again or reset your password."
            show_forgot=True
        else:
            session['user']=USERS[email]['name']; session['user_email']=email
            return redirect('/index')
    return render_template('login.html', error=error, show_register=show_register, show_forgot=show_forgot, email=typed_email)

@app.route('/register', methods=['GET','POST'])
def register():
    error=None; show_login=False
    typed_name=''; typed_email=''
    if request.method=='POST':
        typed_name=request.form.get('name','').strip()
        typed_email=request.form.get('email','').strip().lower()
        name=typed_name; email=typed_email
        pwd=request.form.get('password','')
        if not is_valid_email(email):
            error="That email is not valid. Check it - e.g. you@example.com"
        elif email in USERS:
            error=f"This email {email} already has an account. Please Login instead, do not register again."
            show_login=True
        else:
            session['pending_name']=name; session['pending_email']=email; session['pending_password']=pwd
            create_otp(email, "Registration")
            return redirect('/verify_otp')
    return render_template('register.html', error=error, show_login=show_login, name=typed_name, email=typed_email)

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
                USERS[email]={"name":session.get('pending_name','User'),"password":session.get('pending_password','')}
                save_users()
                session['user']=session.get('pending_name','User');session['user_email']=email
                session.pop('pending_name',None);session.pop('pending_email',None);session.pop('pending_password',None)
                return redirect('/index')
            elif purpose in ["Forgot Password","Reset Password"]:
                return redirect('/reset_password')
            elif purpose in ["Set Password","Change Password"]:
                pending_pwd = session.pop('pending_new_password', None)
                if pending_pwd:
                    email2 = session.get('pending_email') or session.get('user_email')
                    if email2:
                        if email2 in USERS:
                            USERS[email2]['password'] = pending_pwd
                        else:
                            USERS[email2] = {"name": session.get('user','User'), "password": pending_pwd}
                        save_users()
                    session.pop('otp_code', None)
                    session['otp_used']=False
                    return redirect('/login')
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
        if email not in USERS:
            error=f"No account found for {email}. Please register first."
            return render_template('forgot_password.html', error=error)
        session['pending_email']=email
        create_otp(email, "Forgot Password")
        return redirect('/verify_otp')
    return render_template('forgot_password.html', error=error)

@app.route('/reset_password', methods=['GET','POST'])
def reset_password():
    if not session.get('otp_used'):
        return redirect('/forgot_password')
    error=None
    if request.method=='POST':
        pwd=request.form.get('password','')
        confirm=request.form.get('confirm','')
        if confirm and pwd != confirm:
            error="Passwords do not match!"
            return render_template('reset_password.html', error=error)
        if pwd and len(pwd) < 6:
            error="Password must be at least 6 characters."
            return render_template('reset_password.html', error=error)
        email=session.get('pending_email') or session.get('user_email')
        if email and pwd:
            if email in USERS:
                USERS[email]['password']=pwd
            else:
                USERS[email]={"name":session.get('user','User'),"password":pwd}
            save_users()
        session.pop('otp_code',None);session['otp_used']=False
        session.pop('pending_email',None)
        return redirect('/login')
    return render_template('reset_password.html', error=error)

@app.route('/set_password', methods=['GET','POST'])
def set_password():
    error=None
    if request.method=='POST':
        typed=request.form.get('password','')
        confirm=request.form.get('confirm','')
        if typed and confirm and typed != confirm:
            error="Passwords do not match!"
            return render_template('set_password.html', error=error)
        if typed and len(typed) < 6:
            error="Password must be at least 6 characters."
            return render_template('set_password.html', error=error)
        if typed:
            session['pending_new_password']=typed
        if not session.get('otp_used'):
            email=session.get('user_email') or session.get('pending_email','')
            if email and is_valid_email(email):
                create_otp(email, "Set Password")
                return redirect('/verify_otp')
        pwd = session.pop('pending_new_password', None) or typed
        email=session.get('user_email') or session.get('pending_email')
        if email and pwd:
            if email in USERS:
                USERS[email]['password']=pwd
            else:
                USERS[email]={"name":session.get('user','User'),"password":pwd}
            save_users()
        session.pop('otp_code',None);session['otp_used']=False
        session.pop('pending_new_password',None)
        return redirect('/login')
    return render_template('set_password.html', error=error)

@app.route('/logout')
def logout():
    session.clear()
    return redirect('/login')

@app.route('/profile')
@login_required
def profile():
    return render_template('profile.html', user=session.get('user','User'))
@app.route('/edit_profile', methods=['GET','POST'])
@login_required
def edit_profile():
    if request.method=='POST':
        new_name=request.form.get('name','User').strip()
        session['user']=new_name
        email=session.get('user_email')
        if email and email in USERS:
            USERS[email]['name']=new_name
            save_users()
        return redirect('/profile')
    return render_template('edit_profile.html', user=session.get('user','User'))
@app.route('/settings', methods=['GET','POST'])
@login_required
def settings():
    if request.method=='POST':
        session['dark_mode'] = request.form.get('dark_mode','on')
        session['notifications'] = request.form.get('notifications','on')
        session.modified = True
    return render_template('settings.html', user=session.get('user','User'))
@app.route('/security')
@login_required
def security():
    return render_template('security.html', user=session.get('user','User'))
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
