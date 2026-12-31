import os, sqlite3, secrets, json, re
from pathlib import Path
from flask import Flask, request, session, jsonify, render_template, redirect, url_for, abort
from werkzeug.security import generate_password_hash, check_password_hash

app=Flask(__name__)
app.config.update(SECRET_KEY=os.environ.get("SECRET_KEY") or secrets.token_hex(32),
 SESSION_COOKIE_HTTPONLY=True, SESSION_COOKIE_SAMESITE="Lax",
 SESSION_COOKIE_SECURE=os.environ.get("COOKIE_SECURE","0")=="1",
 MAX_CONTENT_LENGTH=2*1024*1024)
DB=Path(os.environ.get("DATABASE_PATH",str(Path(__file__).with_name("studio.sqlite3"))))
def db():
    c=sqlite3.connect(DB,timeout=10); c.row_factory=sqlite3.Row; return c
with db() as c:
    c.executescript("""CREATE TABLE IF NOT EXISTS users(id INTEGER PRIMARY KEY,email TEXT UNIQUE NOT NULL,password TEXT NOT NULL);
    CREATE TABLE IF NOT EXISTS workspaces(user_id INTEGER PRIMARY KEY REFERENCES users(id),data TEXT,version INTEGER NOT NULL DEFAULT 0,share TEXT UNIQUE);""")
def csrf():
    if not session.get("csrf"): session["csrf"]=secrets.token_urlsafe(32)
    return session["csrf"]
def protect():
    token=request.headers.get("X-CSRF-Token") or request.form.get("csrf","")
    if not secrets.compare_digest(str(token),str(session.get("csrf",""))) or not session.get("csrf"): abort(403)
def user():
    if not session.get("uid"): abort(401)
    return session["uid"]
@app.after_request
def headers(r):
    r.headers["Cache-Control"]="no-store"
    r.headers["X-Content-Type-Options"]="nosniff"
    r.headers["Referrer-Policy"]="no-referrer"
    r.headers["X-Frame-Options"]="DENY"
    return r
@app.route("/auth",methods=["GET","POST"])
def auth():
    error=""
    if request.method=="POST":
        protect()
        email=request.form.get("email","").strip().lower()
        password=request.form.get("password","")
        if not re.fullmatch(r"[^@\s]+@[^@\s]+\.[^@\s]+",email) or len(email)>254 or not 10<=len(password)<=128:
            error="请输入有效邮箱及 10–128 位密码。"
        else:
            with db() as c:
                if request.form.get("mode")=="register":
                    try:
                        uid=c.execute("INSERT INTO users(email,password) VALUES (?,?)",(email,generate_password_hash(password))).lastrowid
                        c.execute("INSERT INTO workspaces(user_id) VALUES (?)",(uid,))
                    except sqlite3.IntegrityError: uid=None; error="无法注册，请尝试登录。"
                else:
                    row=c.execute("SELECT * FROM users WHERE email=?",(email,)).fetchone()
                    uid=row["id"] if row and check_password_hash(row["password"],password) else None
                    if not uid: error="邮箱或密码不正确。"
            if uid:
                session.clear();session["uid"]=uid;csrf()
                return redirect(url_for("index"))
    return render_template("auth.html",csrf=csrf(),error=error)
@app.get("/")
def index():
    if not session.get("uid"): return redirect(url_for("auth"))
    return render_template("studio.html",csrf=csrf(),shared=False,initial=None,version=0)
@app.post("/logout")
def logout():
    protect();session.clear();return redirect(url_for("auth"))
@app.get("/api/workspace")
def get_workspace():
    with db() as c: r=c.execute("SELECT data,version,share FROM workspaces WHERE user_id=?",(user(),)).fetchone()
    return jsonify(data=json.loads(r["data"]) if r["data"] else None,version=r["version"],share=r["share"])
def valid_data(d):
    if not isinstance(d,dict) or not isinstance(d.get("profile"),dict) or not isinstance(d.get("cap"),dict): return False
    for k in ("categories","courses","meetings"):
        if not isinstance(d.get(k),list) or len(d[k])>2000: return False
        for item in d[k]:
            if not isinstance(item,dict) or not re.fullmatch(r"[A-Za-z0-9_-]{1,80}",str(item.get("id",""))): return False
    # Restrict fields that are interpolated directly into markup by the existing UI.
    def number(v): return isinstance(v,(int,float)) and not isinstance(v,bool) and 0<=v<=10000
    if not all(number(d.get(k)) for k in ("minimum","advanced")): return False
    if not all(number(v) for v in d["cap"].values()): return False
    if not all(number(x.get("req")) and number(x.get("ex")) for x in d["categories"]): return False
    if not all(number(x.get("units")) for x in d["courses"]): return False
    for m in d["meetings"]:
        if m.get("day") not in ("Mon","Tue","Wed","Thu","Fri","Sat","Sun"): return False
        if not all(re.fullmatch(r"\d{1,2}:\d{2}",str(m.get(k,""))) for k in ("start","end")): return False
    return True
@app.put("/api/workspace")
def put_workspace():
    uid=user();protect(); body=request.get_json(silent=True) or {}; d=body.get("data")
    if not valid_data(d) or not isinstance(body.get("version"),int): return jsonify(error="Invalid workspace"),400
    with db() as c:
        r=c.execute("UPDATE workspaces SET data=?,version=version+1 WHERE user_id=? AND version=?",(json.dumps(d,ensure_ascii=False),uid,body["version"]))
        if not r.rowcount: return jsonify(error="Version conflict"),409
    return jsonify(version=body["version"]+1)
@app.post("/api/share")
def share():
    uid=user();protect(); enabled=(request.get_json(silent=True) or {}).get("enabled")
    token=secrets.token_urlsafe(24) if enabled else None
    with db() as c: c.execute("UPDATE workspaces SET share=? WHERE user_id=?",(token,uid))
    return jsonify(share=token)
@app.get("/s/<token>")
def shared(token):
    with db() as c: r=c.execute("SELECT data FROM workspaces WHERE share=?",(token,)).fetchone()
    if not r or not r["data"]: abort(404)
    d=json.loads(r["data"]);d["profile"]["student"]=""
    for x in d["courses"]: x["grade"]="";x["note"]=""
    return render_template("studio.html",csrf="",shared=True,initial=d,version=0)
if __name__=="__main__": app.run(host="127.0.0.1",port=8000,debug=False)
