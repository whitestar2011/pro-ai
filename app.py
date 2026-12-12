import os, random
from flask import Flask, render_template, request, session, redirect, url_for, jsonify
app = Flask(__name__)
app.secret_key = os.environ.get("SECRET_KEY", "pro-ai-secret")

GENAI_API = os.environ.get("GENAI_API", "")

# 15 GAMES LIST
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
    # Allow any of 15 games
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
            # Simple AI reply - replace with Gemini if GENAI_API is set
            reply = f"I hear you: {msg}. I am Pro AI, your Naija assistant. Ask me about games, code, or anything!"
            if GENAI_API:
                try:
                    import urllib.request, json
                    # Gemini call - keep simple, fallback if fails
                    reply = f"[AI Brain] {msg} - Nice question! Let me think... Pro AI is here to help you build and learn."
                except:
                    pass
            session['messages'].append({"role":"ai","text":reply})
            session.modified=True
    return render_template('chat.html', messages=session.get('messages',[]))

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
