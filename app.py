import os, json, urllib.request
from flask import Flask, render_template, request, session, redirect, url_for, jsonify

app = Flask(__name__, template_folder='template', static_folder='static')
app.secret_key = os.environ.get("SECRET_KEY", "pro-ai-secret")
GENAI_API = os.environ.get("GENAI_API", "")
ADMIN_PASSWORD = os.environ.get("ADMIN_PASSWORD", "admin123")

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

# --- HOME / SPLASH / INDEX ---
@app.route('/')
def splash():
    return render_template('splash.html')

@app.route('/index')
def index():
    return render_template('index.html', games=GAMES)

@app.route('/home')
def home():
    return render_template('index.html', games=GAMES)

# --- GAMES ---
@app.route('/games')
def games():
    return render_template('games.html', games=GAMES)

@app.route('/games/<game_id>')
def game_page(game_id):
    ids=[g['id'] for g in GAMES]
    if game_id not in ids:
        return redirect('/games')
    return render_template(f'games/{game_id}.html', games=GAMES)

# --- FEATURES / STATS / DASHBOARD ---
@app.route('/features')
def features():
    return render_template('features.html', games=GAMES)

@app.route('/stats')
def stats():
    return render_template('stats.html', games=GAMES)

@app.route('/dashboard')
def dashboard():
    return render_template('dashboard.html', games=GAMES)

@app.route('/admin')
def admin():
    if not session.get('is_admin'):
        return redirect('/login_password')
    return render_template('admin.html', games=GAMES)

# --- CHAT / AI ---
@app.route('/chat', methods=['GET','POST'])
def chat():
    if 'messages' not in session:
        session['messages']=[{"role":"ai","text":"Hello Victor! I am Pro AI. How can I help?"}]
    if request.method=='POST':
        msg=request.form.get('message','')
        if msg:
            session['messages'].append({"role":"user","text":msg})
            session['messages'].append({"role":"ai","text":get_ai_reply(msg)})
            session.modified=True
    return render_template('chat.html', messages=session.get('messages',[]))

def get_ai_reply(msg):
    if not GENAI_API:
        return f"I hear you: {msg}. I am Pro AI, your Naija assistant!"
    try:
        url = f"https://generativelanguage.googleapis.com/v1beta/models/gemini-1.5-flash:generateContent?key={GENAI_API}"
        data = json.dumps({"contents":[{"parts":[{"text": f"You are Pro AI, Victor's friendly Naija assistant. User: {msg}"}]}]}).encode()
        req = urllib.request.Request(url, data=data, headers={"Content-Type":"application/json"})
        with urllib.request.urlopen(req, timeout=15) as res:
            j = json.loads(res.read().decode())
            return j['candidates'][0]['content']['parts'][0]['text']
    except Exception as e:
        print("Gemini error:", e)
        return f"I hear you: {msg}. My smart brain is having small wahala, try again!"

@app.route('/clear-chat')
def clear_chat():
    session.pop('messages',None)
    return redirect('/chat')

# --- AUTH / LOGIN / REGISTER / PASSWORDS ---
@app.route('/login', methods=['GET','POST'])
def login():
    if request.method=='POST':
        session['user']=request.form.get('email','Victor')
        return redirect('/index')
    return render_template('login.html')

@app.route('/register', methods=['GET','POST'])
def register():
    if request.method=='POST':
        session['user']=request.form.get('name','Victor')
        return redirect('/verify_otp')
    return render_template('register.html')

@app.route('/verify_otp', methods=['GET','POST'])
def verify_otp():
    if request.method=='POST':
        return redirect('/index')
    return render_template('verify_otp.html')

@app.route('/forgot_password', methods=['GET','POST'])
def forgot_password():
    if request.method=='POST':
        return redirect('/verify_otp')
    return render_template('forgot_password.html')

@app.route('/reset_password', methods=['GET','POST'])
def reset_password():
    if request.method=='POST':
        return redirect('/login')
    return render_template('reset_password.html')

@app.route('/set_password', methods=['GET','POST'])
def set_password():
    if request.method=='POST':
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

# --- PROFILE / SETTINGS / SECURITY ---
@app.route('/profile')
def profile():
    return render_template('profile.html', user=session.get('user','Victor'))

@app.route('/edit_profile', methods=['GET','POST'])
def edit_profile():
    if request.method=='POST':
        session['user']=request.form.get('name','Victor')
        return redirect('/profile')
    return render_template('edit_profile.html', user=session.get('user','Victor'))

@app.route('/settings', methods=['GET','POST'])
def settings():
    return render_template('settings.html')

@app.route('/security')
def security():
    return render_template('security.html')

@app.route('/lock')
def lock():
    return render_template('lock.html')

@app.route('/error')
def error_page():
    return render_template('error.html')

# --- ERROR HANDLER ---
@app.errorhandler(404)
def not_found(e):
    return render_template('error.html'), 404

@app.errorhandler(500)
def server_error(e):
    return render_template('error.html'), 500

if __name__=='__main__':
    port=int(os.environ.get("PORT",5000))
    app.run(host='0.0.0.0', port=port)
