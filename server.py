"""Local-first ReachPilot server. No external delivery unless explicitly configured."""
import base64, io, json, os, re, secrets, sqlite3, smtplib, ssl
from contextlib import contextmanager
from datetime import datetime, timezone
from email.message import EmailMessage
from email.policy import SMTP
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import urlparse
from engine import clean, extract, rank, draft, startups

ROOT=Path(__file__).parent
DB=Path(os.getenv("REACHPILOT_DB", str(ROOT/"data"/"reachpilot.sqlite3")))
FIELDS=("name","education","experience","skills","interests","project","goal","city")
STATUSES={"Draft","Test captured","Test sent","Contacted manually","Replied","Interview","Closed"}
@contextmanager
def connect():
    db=sqlite3.connect(DB,timeout=10)
    db.row_factory=sqlite3.Row
    try:
        with db:
            yield db
    finally:
        db.close()
def init():
    DB.parent.mkdir(parents=True,exist_ok=True)
    with connect() as db:
        db.executescript("""CREATE TABLE IF NOT EXISTS profiles(session TEXT PRIMARY KEY, data TEXT);
        CREATE TABLE IF NOT EXISTS outreach(id INTEGER PRIMARY KEY, session TEXT, person INTEGER, subject TEXT, body TEXT, status TEXT, updated TEXT, eml BLOB, UNIQUE(session,person));""")
def now(): return datetime.now(timezone.utc).isoformat(timespec="seconds")
def get_profile(db,session):
    row=db.execute("SELECT data FROM profiles WHERE session=?",(session,)).fetchone()
    return json.loads(row["data"]) if row else {}
def get_outreach(db,session):
    return [dict(r) for r in db.execute("SELECT id,person,subject,body,status,updated,eml IS NOT NULL AS has_eml FROM outreach WHERE session=? ORDER BY updated DESC,id DESC",(session,))]
def person_for(id):
    return next((p for p in startups() if p["id"]==int(id)),None)
def capture_email(subject,body,do_send=False):
    own=os.getenv("TEST_EMAIL","").strip()
    if do_send and (not re.fullmatch(r"[^\s@,;<>]+@[^\s@,;<>]+\.[^\s@,;<>]+",own) or os.getenv("SMTP_USER","").strip().lower()!=own.lower()):
        raise ValueError("Set TEST_EMAIL and SMTP_USER to your own identical email address before SMTP testing.")
    recipient=own if do_send else "self@reachpilot.test"
    msg=EmailMessage(policy=SMTP)
    msg["From"]=recipient;msg["To"]=recipient;msg["Subject"]=subject
    msg["X-ReachPilot-Test"]="true"
    msg.set_content(body)
    if do_send:
        host=os.getenv("SMTP_HOST","")
        password=os.getenv("SMTP_PASSWORD","")
        if not host or not password: raise ValueError("SMTP_HOST and SMTP_PASSWORD are required.")
        with smtplib.SMTP_SSL(host,int(os.getenv("SMTP_PORT","465")),context=ssl.create_default_context(),timeout=15) as smtp:
            smtp.login(own,password)
            smtp.send_message(msg)
    return msg.as_bytes()
class Handler(BaseHTTPRequestHandler):
    def session(self):
        raw=self.headers.get("Cookie","")
        m=re.search(r"(?:^|;\s*)rp_session=([a-f0-9]{48})(?:;|$)",raw)
        self.sid=m.group(1) if m else secrets.token_hex(24)
        self.new_cookie=not m
    def respond(self,code,content,ctype="application/json; charset=utf-8",extra=None):
        data=content if isinstance(content,bytes) else json.dumps(content,ensure_ascii=False).encode()
        self.send_response(code)
        self.send_header("Content-Type",ctype);self.send_header("Content-Length",str(len(data)))
        self.send_header("X-Content-Type-Options","nosniff");self.send_header("Cache-Control","no-store")
        self.send_header("Content-Security-Policy","default-src 'self'; style-src 'self'; script-src 'self'; img-src 'self' data:; frame-ancestors 'none'; base-uri 'none'")
        if getattr(self,"new_cookie",False):self.send_header("Set-Cookie",f"rp_session={self.sid}; Path=/; HttpOnly; SameSite=Strict")
        for k,v in (extra or {}).items():self.send_header(k,v)
        self.end_headers();self.wfile.write(data)
    def do_GET(self):
        self.session();path=urlparse(self.path).path
        try:
            if path in ("/","/app.js","/style.css"):
                file=ROOT/"static"/({"/":"index.html","/app.js":"app.js","/style.css":"style.css"}[path])
                return self.respond(200,file.read_bytes(),{"/":"text/html","/app.js":"application/javascript","/style.css":"text/css"}[path]+"; charset=utf-8")
            with connect() as db:
                if path=="/api/state":
                    p=get_profile(db,self.sid)
                    return self.respond(200,{"profile":p,"people":rank(p),"outreach":get_outreach(db,self.sid),"smtp":bool(os.getenv("SMTP_HOST") and os.getenv("SMTP_PASSWORD") and os.getenv("TEST_EMAIL") and os.getenv("TEST_EMAIL")==os.getenv("SMTP_USER"))})
                if path.startswith("/api/eml/"):
                    row=db.execute("SELECT eml FROM outreach WHERE id=? AND session=?",(int(path.split("/")[-1]),self.sid)).fetchone()
                    if row and row["eml"]:return self.respond(200,row["eml"],"message/rfc822",{"Content-Disposition":'attachment; filename="reachpilot-test.eml"'})
            self.respond(404,{"error":"Not found"})
        except (ValueError,TypeError):self.respond(400,{"error":"Invalid request"})
    def do_POST(self):
        self.session()
        try:
            if not self.headers.get("Content-Type","").startswith("application/json"):raise ValueError("JSON content required")
            if self.headers.get("Origin") and urlparse(self.headers["Origin"]).netloc!=self.headers.get("Host"):raise ValueError("Cross-origin request blocked")
            length=int(self.headers.get("Content-Length",0))
            if length<1 or length>8_000_000:raise ValueError("Request too large or empty")
            d=json.loads(self.rfile.read(length))
            if not isinstance(d,dict):raise ValueError("Expected JSON object")
            path=urlparse(self.path).path
            with connect() as db:
                if path=="/api/extract":
                    raw=clean(d.get("text"),40000)
                    if d.get("pdf"):
                        try:
                            from pypdf import PdfReader
                        except ImportError:raise ValueError("Install pypdf for PDF extraction, or paste your resume text.")
                        try:
                            doc=PdfReader(io.BytesIO(base64.b64decode(d["pdf"],validate=True)))
                            if len(doc.pages)>30:raise ValueError("PDF must have 30 pages or fewer.")
                            raw="\n".join(p.extract_text() or "" for p in doc.pages)[:40000]
                        except Exception as e:raise ValueError("Unable to extract PDF text. Use a text-based PDF or paste text.") from e
                    if not raw.strip():raise ValueError("Add resume text first.")
                    return self.respond(200,{"profile":extract(raw)})
                if path=="/api/profile":
                    p={k:clean(d.get(k),1000) for k in FIELDS}
                    if not p["name"] or not p["skills"]:raise ValueError("Name and skills are required.")
                    db.execute("INSERT INTO profiles VALUES(?,?) ON CONFLICT(session) DO UPDATE SET data=excluded.data",(self.sid,json.dumps(p))); db.commit()
                    return self.respond(200,{"profile":p,"people":rank(p)})
                if path=="/api/draft":
                    p=get_profile(db,self.sid)
                    if not p:raise ValueError("Save a profile before composing.")
                    person=next((p for p in rank(p) if p["id"]==int(d.get("person",0))),None)
                    if not person:raise ValueError("Unknown founder.")
                    return self.respond(200,draft(p,person,d.get("tone","direct"),d.get("ai") is True))
                if path in ("/api/outreach","/api/test"):
                    person=int(d.get("person",0))
                    if not person_for(person):raise ValueError("Unknown founder.")
                    subject=clean(d.get("subject"),200);body=clean(d.get("body"),12000)
                    if not subject or not body or "\n" in subject or "\r" in subject:raise ValueError("Valid subject and body required.")
                    status="Draft";eml=None
                    if path=="/api/test":
                        if d.get("approved") is not True:raise ValueError("Review and approve the message first.")
                        actual=d.get("smtp") is True
                        try:eml=capture_email(subject,body,actual)
                        except (OSError,smtplib.SMTPException):raise ValueError("SMTP test failed; check your own account settings. No success recorded.")
                        status="Test sent" if actual else "Test captured"
                    db.execute("INSERT INTO outreach(session,person,subject,body,status,updated,eml) VALUES(?,?,?,?,?,?,?) ON CONFLICT(session,person) DO UPDATE SET subject=excluded.subject,body=excluded.body,status=excluded.status,updated=excluded.updated,eml=excluded.eml",(self.sid,person,subject,body,status,now(),eml))
                    db.commit(); return self.respond(200,{"status":status,"outreach":get_outreach(db,self.sid)})
                if path=="/api/status":
                    status=d.get("status")
                    if status not in {"Contacted manually","Replied","Interview","Closed"}:raise ValueError("Choose a valid manual outcome.")
                    cur=db.execute("UPDATE outreach SET status=?,updated=? WHERE id=? AND session=?",(status,now(),int(d.get("id",0)),self.sid))
                    if not cur.rowcount:raise ValueError("Outreach entry not found.")
                    db.commit(); return self.respond(200,{"outreach":get_outreach(db,self.sid)})
                if path=="/api/reset":
                    db.execute("DELETE FROM profiles WHERE session=?",(self.sid,));db.execute("DELETE FROM outreach WHERE session=?",(self.sid,))
                    db.commit(); return self.respond(200,{"ok":True})
            self.respond(404,{"error":"Not found"})
        except (ValueError,TypeError,KeyError,json.JSONDecodeError) as e:self.respond(400,{"error":str(e)})
        except Exception as e:
            print(type(e).__name__,str(e));self.respond(500,{"error":"Internal error. Please retry."})
if __name__=="__main__":
    init(); port=int(os.getenv("PORT","8000"));host=os.getenv("HOST","127.0.0.1")
    print(f"ReachPilot: http://{host}:{port}",flush=True)
    ThreadingHTTPServer((host,port),Handler).serve_forever()
