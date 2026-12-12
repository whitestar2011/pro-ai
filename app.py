import os, random, json, urllib.request
from flask import Flask, render_template, request, session, redirect, url_for, jsonify
app = Flask(__name__, template_folder='template')
app.secret_key = os.environ.get("SECRET_KEY", "pro-ai-secret")
GENAI_API = os.environ.get("GENAI_API", "")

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

@app.route('/')
def home():
    return render_template('index.html', games=GAMES)

@app.route('/games')
def games():
    return render_template('games.html', games=GAMES)

@app.route('/games/<game_id>')
def game_page(game_id):
    ids=[g['id'] for g in GAMES]
    if game_id not in ids:
        return redirect('/games')
    return render_template(f'games/{game_id}.html')

@app.route('/stats')
def stats():
    return render_template('stats.html')

@app.route('/chat', methods=['GET','POST'])
def chat():
    if 'messages' not in session:
        session['messages']=[{"role":"ai","text":"Hello Victor! I am Pro AI. How can I help?"}]
    if request.method=='POST':
        msg=request.form.get('message','')
        if msg:
            session['messages'].append({"role":"user","text":msg})
            reply = get_ai_reply(msg)
            session['messages'].append({"role":"ai","text":reply})
            session.modified=True
    return render_template('chat.html', messages=session.get('messages',[]))

def get_ai_reply(msg):
    # If no key, use fallback
    if not GENAI_API:
        return f"I hear you: {msg}. I am Pro AI, your Naija assistant. Ask me about games, code, or anything! (Add GENAI_API key in Render to unlock smart AI)"
    try:
        url = f"https://generativelanguage.googleapis.com/v1beta/models/gemini-1.5-flash:generateContent?key={GENAI_API}"
        data = json.dumps({"contents":[{"parts":[{"text": f"You are Pro AI, Victor's friendly Naija assistant. Answer simply and helpfully. User: {msg}"}]}]}).encode()
        req = urllib.request.Request(url, data=data, headers={"Content-Type":"application/json"})
        with urllib.request.urlopen(req, timeout=15) as res:
            j = json.loads(res.read().decode())
            return j['candidates'][0]['content']['parts'][0]['text']
    except Exception as e:
        print("Gemini error:", e)
        return f"I hear you: {msg}. My smart brain is having small network wahala, but I'm still here! Try again in a minute."

@app.route('/dashboard')
def dashboard():
    return render_template('dashboard.html', games=GAMES)

@app.route('/clear-chat')
def clear_chat():
    session.pop('messages',None)
    return redirect('/chat')

if __name__=='__main__':
    port=int(os.environ.get("PORT",5000))
    app.run(host='0.0.0.0', port=port)
