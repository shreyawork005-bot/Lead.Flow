
import os, re, csv, io, sqlite3, secrets
from datetime import datetime, date
from functools import wraps
from flask import Flask, request, redirect, url_for, session, flash, render_template_string, Response, abort
from werkzeug.security import generate_password_hash, check_password_hash
from markupsafe import escape
from dotenv import load_dotenv
load_dotenv()
app=Flask(__name__)
_secret=os.getenv("SECRET_KEY")
if os.getenv("FLASK_ENV", "development").lower() == "production" and not _secret:
 raise RuntimeError("SECRET_KEY must be set in production")
app.secret_key=_secret or secrets.token_hex(32)
app.config.update(SESSION_COOKIE_HTTPONLY=True, SESSION_COOKIE_SAMESITE="Lax", SESSION_COOKIE_SECURE=os.getenv("COOKIE_SECURE", "0").lower() in ("1", "true", "yes"), PERMANENT_SESSION_LIFETIME=60*60*12)
DB_PATH=os.getenv("DATABASE_PATH",os.path.join(os.path.dirname(__file__),"leadflow.db"))
STATUSES=["New","Contacted","Negotiating","Converted","Lost"]
def db():
 c=sqlite3.connect(DB_PATH); c.row_factory=sqlite3.Row; return c
def init_db():
 with db() as c:
  c.execute("CREATE TABLE IF NOT EXISTS businesses(id INTEGER PRIMARY KEY,name TEXT NOT NULL,slug TEXT UNIQUE,email TEXT UNIQUE,password_hash TEXT,phone TEXT DEFAULT '',website TEXT DEFAULT '',created_at TEXT)")
  c.execute("CREATE TABLE IF NOT EXISTS leads(id INTEGER PRIMARY KEY,business_id INTEGER,name TEXT,email TEXT DEFAULT '',phone TEXT DEFAULT '',source TEXT DEFAULT 'Website',message TEXT DEFAULT '',status TEXT DEFAULT 'New',follow_up TEXT DEFAULT '',created_at TEXT)")
def csrf_token():
 if "_csrf" not in session: session["_csrf"]=secrets.token_urlsafe(24)
 return session["_csrf"]
@app.context_processor
def inject(): return {"csrf_token":csrf_token}
@app.before_request
def csrf_check():
 if request.method=="POST":
  a=session.get("_csrf",""); b=request.form.get("_csrf","")
  if not a or not secrets.compare_digest(a,b): abort(400)
def current():
 if not session.get("business_id"): return None
 with db() as c: return c.execute("SELECT * FROM businesses WHERE id=?",(session["business_id"],)).fetchone()
def auth(fn):
 @wraps(fn)
 def w(*a,**k):
  if not session.get("business_id"): return redirect(url_for("login"))
  return fn(*a,**k)
 return w
def token_field(): return f'<input type="hidden" name="_csrf" value="{csrf_token()}">'
CSS="""<style>
*{box-sizing:border-box}body{margin:0;background:#f4f6fb;color:#172033;font:15px/1.5 Inter,system-ui,sans-serif}a{color:inherit;text-decoration:none}.layout{display:flex;min-height:100vh}.side{width:225px;background:#111827;color:#dbe2ef;padding:25px 17px;display:flex;flex-direction:column;gap:25px}.brand{font-size:24px;font-weight:850;color:white}.brand span{color:#a5b4fc}.nav{display:grid;gap:7px}.nav a{padding:10px;border-radius:9px;color:#cbd5e1}.nav a:hover,.nav .active{background:#293548;color:white}.sidefoot{margin-top:auto;color:#94a3b8;font-size:12px}.main{padding:32px clamp(15px,4vw,48px);flex:1;min-width:0}.top{display:flex;justify-content:space-between;align-items:center;gap:12px;margin-bottom:24px}.eyebrow{font-size:11px;letter-spacing:1.2px;color:#6b7280;font-weight:800}.h1{font-size:29px;letter-spacing:-1px;margin:3px 0}.card,.panel{background:white;border:1px solid #e7eaf1;border-radius:15px;padding:19px;margin-bottom:17px}.cards{display:grid;grid-template-columns:repeat(4,1fr);gap:13px;margin-bottom:18px}.metric{font-size:30px;font-weight:850}.metriclabel,.muted{color:#6b7280}.metriclabel{font-size:13px;font-weight:700}.btn{display:inline-block;border:0;border-radius:9px;background:#4f46e5;color:white;padding:10px 15px;font-weight:700;cursor:pointer}.secondary{background:#eef0ff;color:#3730a3}.danger{background:#fee2e2;color:#991b1b}.small{padding:7px 10px;font-size:12px}.field{display:grid;gap:6px;margin-bottom:13px}.field label{font-weight:700;font-size:13px}.field input,.field select,.field textarea,.toolbar input{width:100%;padding:10px;border:1px solid #dce1eb;border-radius:9px;font:inherit}.field textarea{min-height:90px}.grid{display:grid;grid-template-columns:1fr 1fr;gap:0 14px}.wide{grid-column:1/-1}.toolbar{display:flex;gap:9px;align-items:center;flex-wrap:wrap}.toolbar input{max-width:320px}.flash{background:#ecfdf5;color:#065f46;padding:10px;border-radius:9px;margin-bottom:12px}.empty{text-align:center;padding:28px;color:#6b7280}.tablewrap{overflow:auto}table{width:100%;border-collapse:collapse;min-width:600px}th,td{text-align:left;padding:11px;border-bottom:1px solid #edf0f4}th{font-size:11px;color:#6b7280;text-transform:uppercase}.pill{font-size:11px;font-weight:800;border-radius:20px;padding:4px 8px;background:#e0e7ff;color:#3730a3}.Contacted{background:#dbeafe;color:#1d4ed8}.Negotiating{background:#fef3c7;color:#92400e}.Converted{background:#d1fae5;color:#065f46}.Lost{background:#fee2e2;color:#991b1b}.bars{display:grid;gap:13px}.bar{display:grid;grid-template-columns:110px 1fr 25px;gap:10px;align-items:center}.track{height:10px;background:#eef0f5;border-radius:20px;overflow:hidden}.fill{height:100%;background:#6366f1}.auth,.public{max-width:540px;margin:6vh auto;padding:28px}.auth .brand,.public .brand{color:#111827}.due{border-left:3px solid #d97706;padding:8px 12px;margin:8px 0}@media(max-width:800px){.cards{grid-template-columns:1fr 1fr}.side{width:190px}}@media(max-width:600px){.layout{display:block}.side{width:100%;padding:13px}.nav{display:flex;overflow:auto}.nav a{white-space:nowrap}.sidefoot{display:none}.main{padding:18px 12px}.top{align-items:flex-start;flex-direction:column}.grid{grid-template-columns:1fr}.wide{grid-column:auto}}
</style>"""
def page(title,body,active=""):
 b=current()
 sidebar=""
 if b:
  items=[("Overview","dashboard","dashboard"),("All leads","leads","leads"),("Analytics","analytics","analytics"),("Follow-ups","followups","followups"),("Settings","settings","settings")]
  sidebar='<aside class="side"><a class="brand" href="/">Lead<span>Flow</span></a><nav class="nav">'
  for label,ep,key in items: sidebar+=f'<a class="{"active" if active==key else ""}" href="{url_for(ep)}">{label}</a>'
  sidebar+=f'</nav><div class="sidefoot">SIGNED IN AS<br><b>{escape(b["name"])}</b><br><br>LeadFlow MVP</div></aside>'
 wrap=f'<div class="layout">{sidebar}<main class="main">' if b else '<main class="main">'
 return render_template_string('<!doctype html><html><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>'+title+' · LeadFlow</title>'+CSS+'</head><body>'+wrap+'{% with ms=get_flashed_messages() %}{% for m in ms %}<div class="flash">{{m}}</div>{% endfor %}{% endwith %}'+body+('</main></div>' if b else '</main>')+'</body></html>')
def heading(k,t,act=""): return f'<div class="top"><div><div class="eyebrow">{k}</div><h1 class="h1">{t}</h1></div>{act}</div>'
def leads_for(bid,q="",status="",due=False):
 sql="SELECT * FROM leads WHERE business_id=?"; args=[bid]
 if q: sql+=" AND (name LIKE ? OR email LIKE ? OR phone LIKE ?)"; args += [f"%{q}%"]*3
 if status in STATUSES: sql+=" AND status=?"; args.append(status)
 if due: sql+=" AND follow_up<>'' AND follow_up<=? AND status NOT IN ('Converted','Lost')"; args.append(date.today().isoformat())
 sql+=" ORDER BY CASE WHEN follow_up='' THEN '9999' ELSE follow_up END,id DESC"
 with db() as c: return c.execute(sql,args).fetchall()
def table(rows):
 if not rows: return '<div class="empty">No leads found. Add your first enquiry.</div>'
 s='<div class="tablewrap"><table><tr><th>Customer</th><th>Source</th><th>Status</th><th>Follow-up</th><th>Added</th><th></th></tr>'
 for r in rows: s+=f'<tr><td><b>{escape(r["name"])}</b><br><small>{escape(r["email"] or r["phone"])}</small></td><td>{escape(r["source"])}</td><td><span class="pill {r["status"]}">{r["status"]}</span></td><td>{escape(r["follow_up"] or "—")}</td><td>{escape(r["created_at"][:10])}</td><td><a class="btn secondary small" href="{url_for("edit_lead",lid=r["id"])}">Open</a></td></tr>'
 return s+"</table></div>"
@app.route("/")
def index(): return redirect(url_for("dashboard") if session.get("business_id") else url_for("login"))
@app.route("/register",methods=["GET","POST"])
def register():
 if request.method=="POST":
  name=request.form.get("name","").strip(); email=request.form.get("email","").strip().lower(); pw=request.form.get("password","")
  if not name or not email or len(pw)<8: flash("Enter a business name, email and password of at least 8 characters.")
  else:
   slug=re.sub(r"[^a-z0-9]+","-",name.lower()).strip("-")[:40] or "business"; base=slug; n=2
   with db() as c:
    while c.execute("SELECT 1 FROM businesses WHERE slug=?",(slug,)).fetchone(): slug=f"{base}-{n}"; n+=1
    try:
     cur=c.execute("INSERT INTO businesses(name,slug,email,password_hash,created_at) VALUES(?,?,?,?,?)",(name,slug,email,generate_password_hash(pw,method="pbkdf2:sha256"),datetime.utcnow().isoformat()))
     session.clear(); session["business_id"]=cur.lastrowid; return redirect(url_for("dashboard"))
    except sqlite3.IntegrityError: flash("An account with this email already exists.")
 body=f'<div class="card auth"><div class="brand">Lead<span>Flow</span></div><h1>Create your workspace</h1><p class="muted">Organise every customer enquiry.</p><form method="post">{token_field()}<div class="field"><label>Business name</label><input name="name" required></div><div class="field"><label>Email</label><input name="email" type="email" required></div><div class="field"><label>Password (8+ characters)</label><input name="password" type="password" minlength="8" required></div><button class="btn">Create account</button></form><p class="muted">Already registered? <a href="/login">Sign in</a></p></div>'
 return page("Register",body)
@app.route("/login",methods=["GET","POST"])
def login():
 if request.method=="POST":
  with db() as c: b=c.execute("SELECT * FROM businesses WHERE email=?",(request.form.get("email","").strip().lower(),)).fetchone()
  if b and check_password_hash(b["password_hash"],request.form.get("password","")): session.clear(); session["business_id"]=b["id"]; return redirect(url_for("dashboard"))
  flash("Email or password is incorrect.")
 return page("Login",f'<div class="card auth"><div class="brand">Lead<span>Flow</span></div><h1>Welcome back</h1><form method="post">{token_field()}<div class="field"><label>Email</label><input name="email" type="email" required></div><div class="field"><label>Password</label><input name="password" type="password" required></div><button class="btn">Sign in</button></form><p class="muted">New here? <a href="/register">Create an account</a></p></div>')
@app.route("/logout",methods=["POST"])
@auth
def logout(): session.clear(); return redirect(url_for("login"))
@app.route("/dashboard")
@auth
def dashboard():
 b=current(); bid=b["id"]
 with db() as c:
  total=c.execute("SELECT COUNT(*) FROM leads WHERE business_id=?",(bid,)).fetchone()[0]
  stats={r["status"]:r["n"] for r in c.execute("SELECT status,COUNT(*) n FROM leads WHERE business_id=? GROUP BY status",(bid,))}
  recent=c.execute("SELECT * FROM leads WHERE business_id=? ORDER BY id DESC LIMIT 5",(bid,)).fetchall()
 active=sum(stats.get(s,0) for s in ["New","Contacted","Negotiating"]); conv=stats.get("Converted",0)
 business_name=escape(b["name"])
 body=heading("WORKSPACE OVERVIEW",f"Welcome, {business_name}",'<a class="btn" href="/leads/new">＋ Add lead</a>')
 body+=f'<div class="cards"><div class="card"><div class="metriclabel">Total enquiries</div><div class="metric">{total}</div></div><div class="card"><div class="metriclabel">Active leads</div><div class="metric">{active}</div></div><div class="card"><div class="metriclabel">Converted</div><div class="metric">{conv}</div><small>Conversion {round(conv/total*100) if total else 0}%</small></div><div class="card"><div class="metriclabel">Lost leads</div><div class="metric">{stats.get("Lost",0)}</div></div></div><div class="panel"><h2>Recent enquiries</h2><br>{table(recent)}</div>'
 due=leads_for(bid,due=True); body+='<div class="panel"><h2>Follow-ups needing attention</h2>'+''.join(f'<div class="due">{escape(r["name"])} · {escape(r["follow_up"])}</div>' for r in due[:5])+'</div>'
 return page("Overview",body,"dashboard")
def lead_form(v=None,editing=False,lid=None):
 v=v or {}; body=heading("CUSTOMER DETAILS","Edit lead" if editing else "Add a lead",'<a class="btn secondary" href="/leads">← Back</a>')
 body+='<div class="panel" style="max-width:760px"><form method="post">'+token_field()+'<div class="grid">'
 for label,key,typ in [("Customer name *","name","text"),("Email","email","email"),("Phone","phone","text"),("Follow-up date","follow_up","date")]:
  body+=f'<div class="field"><label>{label}</label><input name="{key}" type="{typ}" value="{escape(v.get(key,""))}" {"required" if key=="name" else ""}></div>'
 body+='<div class="field"><label>Source</label><select name="source">'
 for s in ["Website","WhatsApp","Instagram","Phone call","Referral","Walk-in","Other"]: body+=f'<option {"selected" if v.get("source","Website")==s else ""}>{s}</option>'
 body+='</select></div><div class="field"><label>Status</label><select name="status">'
 for s in STATUSES: body+=f'<option {"selected" if v.get("status","New")==s else ""}>{s}</option>'
 body+=f'</select></div><div class="field wide"><label>Enquiry / notes</label><textarea name="message">{escape(v.get("message",""))}</textarea></div></div><button class="btn">{"Save changes" if editing else "Add lead"}</button></form>'
 if editing: body+=f'<hr><form method="post" action="{url_for("delete_lead",lid=lid)}">{token_field()}<button class="btn danger small">Delete lead</button></form>'
 return body+"</div>"
@app.route("/leads")
@auth
def leads():
 q=request.args.get("q",""); st=request.args.get("status",""); rows=leads_for(session["business_id"],q,st)
 body=heading("CUSTOMER PIPELINE","All leads",'<a class="btn" href="/leads/new">＋ Add lead</a>')
 body+='<div class="panel"><form class="toolbar" method="get"><input name="q" placeholder="Search customers..." value="'+escape(q)+'"><select name="status" onchange="this.form.submit()"><option value="">All statuses</option>'
 for s in STATUSES: body+=f'<option {"selected" if st==s else ""}>{s}</option>'
 body+=f'</select><button class="btn secondary">Search</button><a class="btn secondary" href="/export.csv">Export CSV</a></form><br>{table(rows)}</div>'
 return page("All leads",body,"leads")
@app.route("/leads/new",methods=["GET","POST"])
@auth
def new_lead():
 if request.method=="POST":
  name=request.form.get("name","").strip()
  if not name: flash("Customer name is required."); return redirect(url_for("new_lead"))
  st=request.form.get("status","New"); st=st if st in STATUSES else "New"
  with db() as c: c.execute("INSERT INTO leads(business_id,name,email,phone,source,message,status,follow_up,created_at) VALUES(?,?,?,?,?,?,?,?,?)",(session["business_id"],name,request.form.get("email",""),request.form.get("phone",""),request.form.get("source","Website"),request.form.get("message",""),st,request.form.get("follow_up",""),datetime.utcnow().isoformat()))
  flash("Lead added."); return redirect(url_for("leads"))
 return page("Add lead",lead_form(), "leads")
def own(lid):
 with db() as c: r=c.execute("SELECT * FROM leads WHERE id=? AND business_id=?",(lid,session["business_id"])).fetchone()
 if not r: abort(404)
 return r
@app.route("/leads/<int:lid>/edit",methods=["GET","POST"])
@auth
def edit_lead(lid):
 r=own(lid)
 if request.method=="POST":
  name=request.form.get("name","").strip(); st=request.form.get("status","New"); st=st if st in STATUSES else "New"
  with db() as c: c.execute("UPDATE leads SET name=?,email=?,phone=?,source=?,message=?,status=?,follow_up=? WHERE id=? AND business_id=?",(name,request.form.get("email",""),request.form.get("phone",""),request.form.get("source","Website"),request.form.get("message",""),st,request.form.get("follow_up",""),lid,session["business_id"]))
  flash("Lead updated."); return redirect(url_for("leads"))
 return page("Edit lead",lead_form(dict(r),True,lid),"leads")
@app.route("/leads/<int:lid>/delete",methods=["POST"])
@auth
def delete_lead(lid):
 own(lid)
 with db() as c: c.execute("DELETE FROM leads WHERE id=? AND business_id=?",(lid,session["business_id"]))
 flash("Lead deleted."); return redirect(url_for("leads"))
@app.route("/analytics")
@auth
def analytics():
 with db() as c: rows=c.execute("SELECT status,COUNT(*) n FROM leads WHERE business_id=? GROUP BY status",(session["business_id"],)).fetchall()
 counts={s:0 for s in STATUSES}
 for r in rows: counts[r["status"]]=r["n"]
 total=sum(counts.values()); mx=max(counts.values()) or 1
 body=heading("PERFORMANCE","Analytics")+f'<div class="cards"><div class="card"><div class="metriclabel">Total leads</div><div class="metric">{total}</div></div><div class="card"><div class="metriclabel">Converted</div><div class="metric">{counts["Converted"]}</div></div><div class="card"><div class="metriclabel">Conversion rate</div><div class="metric">{round(counts["Converted"]/total*100) if total else 0}%</div></div><div class="card"><div class="metriclabel">Open pipeline</div><div class="metric">{sum(counts[s] for s in STATUSES[:3])}</div></div></div><div class="panel"><h2>Pipeline by status</h2><br><div class="bars">'
 for s in STATUSES: body+=f'<div class="bar"><b>{s}</b><div class="track"><div class="fill" style="width:{counts[s]/mx*100}%"></div></div>{counts[s]}</div>'
 return page("Analytics",body+"</div></div>","analytics")
@app.route("/followups")
@auth
def followups():
 due=leads_for(session["business_id"],due=True)
 with db() as c: upcoming=c.execute("SELECT * FROM leads WHERE business_id=? AND follow_up>? AND status NOT IN ('Converted','Lost') ORDER BY follow_up",(session["business_id"],date.today().isoformat())).fetchall()
 return page("Follow-ups",heading("STAY ON TOP OF ENQUIRIES","Follow-ups")+'<div class="panel"><h2>Due or overdue</h2>'+table(due)+'</div><div class="panel"><h2>Upcoming</h2>'+table(upcoming)+'</div>',"followups")
@app.route("/settings",methods=["GET","POST"])
@auth
def settings():
 b=current()
 if request.method=="POST":
  name=request.form.get("name","").strip()
  if name:
   with db() as c: c.execute("UPDATE businesses SET name=?,phone=?,website=? WHERE id=?",(name,request.form.get("phone",""),request.form.get("website",""),b["id"]))
   flash("Settings saved."); return redirect(url_for("settings"))
  flash("Business name is required.")
 b=current(); share=url_for("public_enquiry",slug=b["slug"],_external=True)
 body=heading("WORKSPACE CONFIGURATION","Business settings")+f'<div class="panel" style="max-width:720px"><form method="post">{token_field()}<div class="field"><label>Business name</label><input name="name" value="{escape(b["name"])}" required></div><div class="field"><label>Account email</label><input value="{escape(b["email"])}" disabled></div><div class="field"><label>Phone</label><input name="phone" value="{escape(b["phone"] or "")}"></div><div class="field"><label>Website</label><input name="website" value="{escape(b["website"] or "")}"></div><button class="btn">Save settings</button></form><hr><h2>Public enquiry link</h2><p class="muted">Share this with potential customers.</p><div class="toolbar"><input id="share" readonly value="{escape(share)}"><button class="btn secondary" type="button" onclick="navigator.clipboard.writeText(document.getElementById(&quot;share&quot;).value)">Copy link</button><a class="btn secondary" href="{url_for("public_enquiry",slug=b["slug"])}" target="_blank" rel="noopener">Preview</a></div></div>'
 return page("Settings",body,"settings")
@app.route("/business/<slug>/enquiry",methods=["GET","POST"])
def public_enquiry(slug):
 with db() as c: b=c.execute("SELECT * FROM businesses WHERE slug=?",(slug,)).fetchone()
 if not b: abort(404)
 if request.method=="POST":
  name=request.form.get("name","").strip()
  if name:
   with db() as c: c.execute("INSERT INTO leads(business_id,name,email,phone,source,message,status,created_at) VALUES(?,?,?,?,?,?,?,?)",(b["id"],name,request.form.get("email",""),request.form.get("phone",""),"Website",request.form.get("message",""),"New",datetime.utcnow().isoformat()))
   return page("Enquiry sent",f'<div class="card public"><div class="brand">Lead<span>Flow</span></div><h1>Thanks, {escape(name)}!</h1><p>Your enquiry has been sent to {escape(b["name"])}.</p></div>')
 body=f'<div class="card public"><div class="brand">Lead<span>Flow</span></div><div class="eyebrow">CONTACT {escape(b["name"]).upper()}</div><h1>How can we help?</h1><p class="muted">Leave your details and the team will get back to you.</p><form method="post">{token_field()}<div class="field"><label>Your name *</label><input name="name" required></div><div class="field"><label>Email</label><input name="email" type="email"></div><div class="field"><label>Phone</label><input name="phone"></div><div class="field"><label>Message</label><textarea name="message"></textarea></div><button class="btn">Send enquiry</button></form></div>'
 return page("Send enquiry",body)
@app.route("/export.csv")
@auth
def export_csv():
 rows=leads_for(session["business_id"]); f=io.StringIO(); w=csv.writer(f); w.writerow(["Name","Email","Phone","Source","Status","Follow-up","Notes","Created"])
 for r in rows: w.writerow([r["name"],r["email"],r["phone"],r["source"],r["status"],r["follow_up"],r["message"],r["created_at"]])
 return Response(f.getvalue(),mimetype="text/csv",headers={"Content-Disposition":"attachment; filename=leadflow-leads.csv"})
@app.route("/health")
def health(): return {"status":"ok","app":"LeadFlow"}
@app.errorhandler(400)
def bad(e): return page("Request error",'<div class="card public"><h1>Request expired</h1><p>Refresh the page and try again.</p><a class="btn" href="/">Return</a></div>'),400
@app.errorhandler(404)
def missing(e): return page("Not found",'<div class="card public"><h1>Page not found</h1><a class="btn" href="/">Return</a></div>'),404
init_db()
if __name__=="__main__": app.run(host="127.0.0.1",port=int(os.getenv("PORT",5000)),debug=False)
