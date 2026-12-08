import os, random, smtplib, requests, re, base64, time, json
from flask import Flask, render_template, request, redirect, url_for, session, jsonify
from werkzeug.security import generate_password_hash, check_password_hash
from werkzeug.utils import secure_filename
from datetime import timedelta, datetime, date
from email.mime.text import MIMEText
app = Flask(__name__, template_folder='template')
app.secret_key = os.environ.get("SECRET_KEY", "pro-ai-v5-5-final")
app.permanent_session_lifetime = timedelta(minutes=30)
UPLOAD_FOLDER = os.path.join("static", "uploads")
os.makedirs(UPLOAD_FOLDER, exist_ok=True)
os.makedirs(os.path.join("template","games"), exist_ok=True)
os.makedirs("data", exist_ok=True)
app.config["UPLOAD_FOLDER"] = UPLOAD_FOLDER
EMAIL_USER = os.environ.get("EMAIL_USER", "")
EMAIL_PASS = os.environ.get("EMAIL_PASS", "")
VIRUSTOTAL_API = os.environ.get("VIRUSTOTAL_API", "")
GENAI_API = os.environ.get("GENAI_API", "")
ADMIN_PASSWORD = os.environ.get("ADMIN_PASSWORD", "admin123")
ALLOWED = {"png","jpg","jpeg","gif","pdf","txt","mp4","mp3","doc","docx","webp"}
EMOJI_LIST = ["😀","😂","❤️","🔥","👍","😊","🤖","🎮","😍","🥺","🙏","😎","💀","✨","🎉","😭","🤣","😅","🥰","😇","🤔","😐","😴","🤩","😋","🤐","🤯","🥳","😡","🤬","👏","🙌","💪","👌","😁","🤝","💯","💔","💎","🚀","⚡","🌟","🎯","🎲"]
def load_json(path, default):
    try:
        if os.path.exists(path):
            with open(path, "r") as f: return json.load(f)
    except: pass
    return default
def save_json(path, data):
    try:
        with open(path, "w") as f: json.dump(data, f)
    except Exception as e: print("save error", e)
users = load_json("data/users.json", {})
chat_history = load_json("data/chats.json", {})
lock_otps = {}
admin_stats_data = load_json("data/admin.json", {"total_visits": 0, "today": "", "today_visits": 0})
admin_stats = {"total_visits": admin_stats_data.get("total_visits",0), "today": admin_stats_data.get("today",""), "today_visits": admin_stats_data.get("today_visits",0), "online": set()}
def save_all():
    save_json("data/users.json", users)
    save_json("data/chats.json", chat_history)
    save_json("data/admin.json", {"total_visits": admin_stats["total_visits"], "today": admin_stats["today"], "today_visits": admin_stats["today_visits"]})
def allowed_file(f): return "." in f and f.rsplit(".",1)[1].lower() in ALLOWED
def send_email(to_email, code):
    if not EMAIL_USER or not EMAIL_PASS:
        print(f"DEBUG {to_email}: {code}"); return True
    try:
        msg = MIMEText(f"Your Pro AI reset code is: {code}\nExpires in 10 min.")
        msg["Subject"]="Pro AI - Reset Code"; msg["From"]=EMAIL_USER; msg["To"]=to_email
        server=smtplib.SMTP("smtp.gmail.com",587); server.starttls()
        server.login(EMAIL_USER,EMAIL_PASS); server.sendmail(EMAIL_USER,to_email,msg.as_string()); server.quit()
        return True
    except Exception as e: print(e); return False
def scan_with_virustotal(url):
    if not VIRUSTOTAL_API: return {"error":"VIRUSTOTAL_API not set","safe":None}
    try:
        url_id=base64.urlsafe_b64encode(url.encode()).decode().strip("=")
        headers={"x-apikey":VIRUSTOTAL_API}
        requests.post("https://www.virustotal.com/api/v3/urls",headers=headers,data={"url":url})
        time.sleep(3)
        r2=requests.get(f"https://www.virustotal.com/api/v3/urls/{url_id}",headers=headers)
        data=r2.json()
        stats=data.get("data",{}).get("attributes",{}).get("last_analysis_stats",{})
        safe=(stats.get("malicious",0)==0 and stats.get("suspicious",0)==0)
        return {"safe":safe,"malicious":stats.get("malicious",0),"suspicious":stats.get("suspicious",0),"harmless":stats.get("harmless",0),"undetected":stats.get("undetected",0),"url":url,"link":f"https://www.virustotal.com/gui/url/{url_id}"}
    except Exception as e: return {"error":str(e),"safe":None}
def get_ai_reply(message):
    if not GENAI_API:
        return f"Pro AI v5.5: Got '{message}' (Add GENAI_API in Render to make me smart)"
    try:
        url = f"https://generativelanguage.googleapis.com/v1beta/models/gemini-1.5-flash:generateContent?key={GENAI_API}"
        payload = {"contents": [{"parts": [{"text": f"You are Pro AI, a helpful friendly AI assistant for Victor's app. Answer simply, clearly, in a friendly way. User: {message}"}]}]}
        r = requests.post(url, json=payload, timeout=20)
        data = r.json()
        return data["candidates"][0]["content"]["parts"][0]["text"]
    except Exception as e:
        print("AI error", e)
        return f"Pro AI v5.5: Got '{message}' - AI is sleeping, try again"
@app.before_request
def count_visit():
    today = str(date.today())
    if admin_stats["today"] != today:
        admin_stats["today"] = today
        admin_stats["today_visits"] = 0
        admin_stats["online"] = set()
    admin_stats["total_visits"] += 1
    admin_stats["today_visits"] += 1
    if "user" in session:
        admin_stats["online"].add(session["user"])
    save_all()
@app.route("/")
def home(): return redirect(url_for("splash"))
@app.route("/splash")
def splash(): return render_template("splash.html")
@app.route("/login", methods=["GET","POST"])
def login():
    if request.method=="POST":
        e=request.form.get("email"); p=request.form.get("password")
        if e in users and check_password_hash(users[e]["password"], p):
            session["user"]=e; session.permanent=True
            if e not in chat_history: chat_history[e]=[]
            save_all()
            return redirect(url_for("chats_page"))
        return render_template("login.html", error="Invalid email or password")
    return render_template("login.html")
@app.route("/login_password", methods=["GET","POST"])
def login_password():
    if request.method=="POST":
        e=session.get("temp_email") or request.form.get("email") or ""
        p=request.form.get("password","")
        if e in users and check_password_hash(users[e]["password"], p):
            session["user"]=e; session.pop("temp_email",None); session.permanent=True
            return redirect(url_for("chats_page"))
        return render_template("login_password.html", error="Wrong password")
    return render_template("login_password.html")
@app.route("/register", methods=["GET","POST"])
def register():
    if request.method=="POST":
        fn=request.form.get("fullname"); e=request.form.get("email"); p=request.form.get("password"); c=request.form.get("confirm")
        if p!=c: return render_template("register.html", error="Passwords do not match")
        if len(p)<6: return render_template("register.html", error="Password min 6 chars")
        if e in users: return render_template("register.html", error="User exists")
        users[e]={"password":generate_password_hash(p),"fullname":fn}
        chat_history[e]=[]; chat_history[f"{e}_sessions"]=[]
        save_all()
        session["user"]=e; return redirect(url_for("chats_page"))
    return render_template("register.html")
@app.route("/forgot_password", methods=["GET","POST"])
def forgot_password():
    if request.method=="POST":
        e=request.form.get("email","").strip()
        if e not in users:
            return render_template("forgot_password.html", error="No account with that email")
        code=str(random.randint(100000,999999))
        lock_otps[e]={"code":code,"expiry":datetime.now()+timedelta(minutes=10)}
        send_email(e, code)
        session["reset_email"]=e
        return redirect(url_for("verify_otp"))
    return render_template("forgot_password.html")
@app.route("/verify_otp", methods=["GET","POST"])
def verify_otp():
    e=session.get("reset_email","")
    if not e: return redirect(url_for("forgot_password"))
    if request.method=="POST":
        code=request.form.get("code","").strip()
        entry=lock_otps.get(e)
        if not entry: return render_template("verify_otp.html", error="No code, request again")
        if datetime.now()>entry["expiry"]: return render_template("verify_otp.html", error="Code expired")
        if entry["code"]==code:
            session["otp_verified"]=True
            return redirect(url_for("reset_password"))
        return render_template("verify_otp.html", error="Wrong code")
    return render_template("verify_otp.html")
@app.route("/reset_password", methods=["GET","POST"])
def reset_password():
    if not session.get("otp_verified"): return redirect(url_for("forgot_password"))
    e=session.get("reset_email","")
    if request.method=="POST":
        p=request.form.get("password",""); c=request.form.get("confirm","")
        if p!=c: return render_template("reset_password.html", error="Passwords do not match")
        if len(p)<6: return render_template("reset_password.html", error="Password min 6 chars")
        users[e]["password"]=generate_password_hash(p)
        save_all()
        lock_otps.pop(e,None); session.pop("reset_email",None); session.pop("otp_verified",None)
        return redirect(url_for("login"))
    return render_template("reset_password.html")
@app.route("/set_password", methods=["GET","POST"])
def set_password():
    if "user" not in session: return redirect(url_for("login"))
    u=session["user"]
    if request.method=="POST":
        p=request.form.get("password","")
        if len(p)<6: return render_template("set_password.html", error="Password min 6 chars")
        users[u]["password"]=generate_password_hash(p)
        save_all()
        return redirect(url_for("chats_page"))
    return render_template("set_password.html")
@app.route("/edit_profile", methods=["GET","POST"])
def edit_profile():
    if "user" not in session: return redirect(url_for("login"))
    u=session["user"]
    if request.method=="POST":
        fn=request.form.get("fullname","").strip()
        if fn:
            users[u]["fullname"]=fn; save_all()
        return redirect(url_for("chats_page"))
    return render_template("edit_profile.html", fullname=users[u].get("fullname",""), user=u)
@app.route("/profile")
def profile():
    if "user" not in session: return redirect(url_for("login"))
    u=session["user"]
    return render_template("profile.html", fullname=users[u].get("fullname",u), user=u, total_chats=len(chat_history.get(u,[])))
@app.route("/chats")
def chats_page():
    if "user" not in session: return redirect(url_for("login"))
    u=session["user"]; hist=chat_history.get(u,[]); sess=chat_history.get(f"{u}_sessions",[])
    return render_template("chats.html", history=hist, sessions=sess, fullname=users[u].get("fullname",u), user=u, incognito=session.get("incognito", False))
@app.route("/dashboard")
def dashboard():
    if "user" not in session: return redirect(url_for("login"))
    u=session["user"]; hist=chat_history.get(u,[]); fn=users[u].get("fullname",u)
    return render_template("dashboard.html", user=u, fullname=fn, history=hist, emojis=EMOJI_LIST)
@app.route("/api/chat", methods=["POST"])
def chat_api():
    if "user" not in session: return jsonify({"reply":"Please login"}),401
    d=request.json; msg=d.get("message",""); reply_to=d.get("reply_to"); u=session["user"]
    now=datetime.now().strftime("%I:%M %p")
    urls=re.findall(r'https?://[^\s]+', msg)
    if u not in chat_history: chat_history[u]=[]
    chat_history[u].append({"type":"user","text":msg,"reply_to":reply_to,"time":now})
    if urls:
        reply=f"Link detected: {urls[0]} - Scan it in Features"
    elif reply_to:
        reply=get_ai_reply(f"Replying to '{reply_to}'. User said: {msg}")
    else:
        reply=get_ai_reply(msg)
    chat_history[u].append({"type":"ai","text":reply,"reply_to":msg if reply_to else None,"time":now})
    if not session.get("incognito"):
        save_all()
    return jsonify({"reply":reply,"time":now})
@app.route("/api/scan_link", methods=["POST"])
def api_scan_link():
    if "user" not in session: return jsonify({"error":"Not logged"}),401
    url=request.json.get("url","").strip()
    if not url: return jsonify({"error":"No URL"}),400
    if not url.startswith("http"): url="https://"+url
    result=scan_with_virustotal(url)
    u=session["user"]; now=datetime.now().strftime("%I:%M %p")
    status="SAFE ✅" if result.get("safe") else "UNSAFE ❌" if result.get("safe")==False else "UNKNOWN"
    if u not in chat_history: chat_history[u]=[]
    chat_history[u].append({"type":"ai","text":f"Scan {url}: {status}","time":now})
    if not session.get("incognito"): save_all()
    return jsonify(result)
@app.route("/api/new_session", methods=["POST"])
def new_session():
    if "user" in session:
        u=session["user"]
        if chat_history.get(u) and not session.get("incognito"):
            old=chat_history.get(f"{u}_sessions",[])
            old.append({"id":f"s{len(old)+1}_{datetime.now().strftime('%H%M%S')}","date":datetime.now().strftime("%Y-%m-%d %H:%M"),"preview":chat_history[u][-1]["text"][:40],"count":len(chat_history[u]),"time":datetime.now().strftime("%I:%M %p")})
            chat_history[f"{u}_sessions"]=old
        chat_history[u]=[]
        if not session.get("incognito"): save_all()
    return jsonify({"success":True})
@app.route("/api/clear_chat", methods=["POST"])
def clear_chat():
    if "user" in session: u=session["user"]; chat_history[u]=[]; chat_history[f"{u}_sessions"]=[]; save_all()
    return jsonify({"success":True})
@app.route("/api/toggle_incognito", methods=["POST"])
def toggle_incognito():
    if "user" not in session: return jsonify({"error":"Not logged"}),401
    inc = not session.get("incognito", False)
    session["incognito"] = inc
    return jsonify({"incognito": inc})
@app.route("/api/edit_message", methods=["POST"])
def edit_message():
    if "user" not in session: return jsonify({"error":"Not logged"}),401
    u=session["user"]; idx=request.json.get("index"); new_text=request.json.get("text","")
    if u in chat_history and 0 <= idx < len(chat_history[u]):
        chat_history[u][idx]["text"] = new_text
        if not session.get("incognito"): save_all()
    return jsonify({"success":True})
@app.route("/api/delete_message", methods=["POST"])
def delete_message():
    if "user" not in session: return jsonify({"error":"Not logged"}),401
    u=session["user"]; idx=request.json.get("index")
    if u in chat_history and 0 <= idx < len(chat_history[u]):
        del chat_history[u][idx]
        if not session.get("incognito"): save_all()
    return jsonify({"success":True})
@app.route("/api/send_reset_code", methods=["POST"])
def send_reset_code():
    if "user" not in session: return jsonify({"error":"Not logged"}),401
    email=session["user"]; code=str(random.randint(100000,999999))
    lock_otps[email]={"code":code,"expiry":datetime.now()+timedelta(minutes=10)}
    ok=send_email(email,code)
    return jsonify({"success":True,"message":f"Code sent to {email}"}) if ok else (jsonify({"success":False}),500)
@app.route("/api/verify_reset_code", methods=["POST"])
def verify_reset_code():
    if "user" not in session: return jsonify({"error":"Not logged"}),401
    email=session["user"]; code=request.json.get("code","").strip()
    entry=lock_otps.get(email)
    if not entry: return jsonify({"success":False,"message":"No code"}),400
    if datetime.now()>entry["expiry"]: return jsonify({"success":False,"message":"Expired"}),400
    if entry["code"]==code: lock_otps.pop(email,None); return jsonify({"success":True})
    return jsonify({"success":False,"message":"Wrong"}),400
@app.route("/upload", methods=["POST"])
def upload():
    if "user" not in session: return jsonify({"error":"Not logged"}),401
    if "file" not in request.files: return jsonify({"error":"No file"}),400
    f=request.files["file"]
    if f.filename=="" or not allowed_file(f.filename): return jsonify({"error":"Not allowed"}),400
    fn=secure_filename(f.filename); fp=os.path.join(app.config["UPLOAD_FOLDER"], fn); f.save(fp)
    if session["user"] not in chat_history: chat_history[session["user"]]=[]
    chat_history[session["user"]].append({"type":"file","name":fn,"path":f"/{fp}","is_user":True,"time":datetime.now().strftime("%I:%M %p")})
    if not session.get("incognito"): save_all()
    return jsonify({"success":True,"filename":fn,"path":f"/{fp}"})
@app.route("/features")
def features_page():
    if "user" not in session: return redirect(url_for("login"))
    return render_template("features.html", vt_set=bool(VIRUSTOTAL_API))
@app.route("/security")
def security():
    if "user" not in session: return redirect(url_for("login"))
    return render_template("security.html", user=session["user"])
@app.route("/lock")
def lock():
    if "user" not in session: return redirect(url_for("login"))
    return render_template("lock.html", user=session["user"])
@app.route("/games")
def games():
    if "user" not in session: return redirect(url_for("login"))
    return render_template("games.html")
@app.route("/games/<game_name>")
def game_page(game_name):
    if "user" not in session: return redirect(url_for("login"))
    try: return render_template(f"games/{game_name}.html", game_name=game_name)
    except: return redirect(url_for("games"))
@app.route("/admin", methods=["GET","POST"])
def admin_page():
    if request.method=="POST":
        pw=request.form.get("password","")
        if pw==ADMIN_PASSWORD:
            session["is_admin"]=True
        else:
            return render_template("admin.html", error="Wrong password", stats=None)
    if not session.get("is_admin"):
        return render_template("admin.html", stats=None)
    stats={"total_users":len(users),"total_visits":admin_stats["total_visits"],"today_visits":admin_stats["today_visits"],"today":admin_stats["today"],"online_now":len(admin_stats["online"]),"user_list":list(users.keys())}
    return render_template("admin.html", stats=stats)
@app.route("/logout")
def logout(): session.clear(); return redirect(url_for("login"))
if __name__=="__main__":
    port=int(os.environ.get("PORT",5000))
    app.run(host="0.0.0.0", port=port)
