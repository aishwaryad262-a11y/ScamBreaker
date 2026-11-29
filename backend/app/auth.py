
import base64, hashlib, hmac, json, os, secrets, sqlite3, time
from fastapi import Header, HTTPException

DB = os.path.join(os.path.dirname(os.path.dirname(__file__)), "scambreaker.db")
SECRET = os.getenv("SCAMBREAKER_SECRET", "change-this-demo-secret-before-deployment").encode()

def _db():
    c = sqlite3.connect(DB)
    c.row_factory = sqlite3.Row
    c.execute("""CREATE TABLE IF NOT EXISTS users (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        name TEXT NOT NULL,
        email TEXT NOT NULL UNIQUE,
        password_hash TEXT NOT NULL,
        created_at TEXT DEFAULT CURRENT_TIMESTAMP
    )""")
    c.commit()
    return c

def _hash_password(password, salt=None):
    salt = salt or secrets.token_bytes(16)
    digest = hashlib.pbkdf2_hmac("sha256", password.encode(), salt, 310000)
    return base64.urlsafe_b64encode(salt).decode() + "." + base64.urlsafe_b64encode(digest).decode()

def _verify(password, encoded):
    try:
        salt_s, digest_s = encoded.split(".")
        salt = base64.urlsafe_b64decode(salt_s)
        expected = base64.urlsafe_b64decode(digest_s)
        actual = hashlib.pbkdf2_hmac("sha256", password.encode(), salt, 310000)
        return hmac.compare_digest(actual, expected)
    except Exception:
        return False

def register(name, email, password):
    if len(password) < 8:
        raise HTTPException(400, "Password must contain at least 8 characters")
    c = _db()
    try:
        cur = c.execute("INSERT INTO users(name,email,password_hash) VALUES(?,?,?)",
                        (name.strip(), email.lower().strip(), _hash_password(password)))
        c.commit()
        return {"id": cur.lastrowid, "name": name.strip(), "email": email.lower().strip()}
    except sqlite3.IntegrityError:
        raise HTTPException(409, "An account with this email already exists")
    finally:
        c.close()

def login(email, password):
    c = _db()
    row = c.execute("SELECT * FROM users WHERE email=?", (email.lower().strip(),)).fetchone()
    c.close()
    if not row or not _verify(password, row["password_hash"]):
        raise HTTPException(401, "Incorrect email or password")
    user = {"id": row["id"], "name": row["name"], "email": row["email"]}
    payload = base64.urlsafe_b64encode(json.dumps({
        "sub": user["id"], "email": user["email"], "exp": int(time.time()) + 60*60*12
    }).encode()).decode().rstrip("=")
    signature = hmac.new(SECRET, payload.encode(), hashlib.sha256).hexdigest()
    return {"access_token": payload + "." + signature, "token_type": "bearer", "user": user}

def get_user(token):
    try:
        payload, signature = token.split(".", 1)
        expected = hmac.new(SECRET, payload.encode(), hashlib.sha256).hexdigest()
        if not hmac.compare_digest(signature, expected):
            return None
        data = json.loads(base64.urlsafe_b64decode(payload + "=" * (-len(payload) % 4)))
        if data["exp"] < time.time(): return None
        c = _db()
        row = c.execute("SELECT id,name,email FROM users WHERE id=?", (data["sub"],)).fetchone()
        c.close()
        return dict(row) if row else None
    except Exception:
        return None

async def require_user(authorization: str | None = Header(default=None)):
    if not authorization or not authorization.startswith("Bearer "):
        raise HTTPException(401, "Please sign in to continue")
    user = get_user(authorization[7:])
    if not user:
        raise HTTPException(401, "Your session has expired. Please sign in again.")
    return user
