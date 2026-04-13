from flask import Flask, request, redirect, render_template
from flask_limiter import Limiter
from apscheduler.schedulers.background import BackgroundScheduler
from werkzeug.middleware.proxy_fix import ProxyFix
from flask_limiter.util import get_remote_address
import requests
import urllib.parse
import uuid
import sqlite3

app = Flask(__name__)
app.wsgi_app = ProxyFix(app.wsgi_app, x_for=1, x_proto=1, x_host=1, x_prefix=1)

limiter = Limiter(
    get_remote_address,
    app=app,
    default_limits=["300 per day", "50 per hour"],
    storage_uri="memory://" 
)

# database setup
def init_db():
    conn = sqlite3.connect('/app/data/graffiti.db')
    c = conn.cursor()
    c.execute('CREATE TABLE IF NOT EXISTS renders (id TEXT PRIMARY KEY, content TEXT, created_at DATETIME DEFAULT CURRENT_TIMESTAMP)')
    conn.commit()
    conn.close()

init_db()

# connect ke db
def get_db_connection():
    conn = sqlite3.connect('/app/data/graffiti.db')
    conn.row_factory = sqlite3.Row
    return conn

def db_cleanup():
    try:
        conn = get_db_connection()
        conn.execute("DELETE FROM renders WHERE created_at <= datetime('now', '-1 hour')")
        conn.commit()
        conn.close()
        print("Routine DB cleanup executed.")
    except Exception as e:
        print(f"Cleanup error: {e}")


scheduler = BackgroundScheduler(daemon=True)
scheduler.add_job(func=db_cleanup, trigger="interval", minutes=10)
scheduler.start()

@app.route('/', methods=['GET', 'POST'])
@limiter.limit("20 per minute")
def index():
    if request.method == 'POST':
        user_text = request.form.get('text')
        if not user_text:
            return "Input something...", 400
            
        render_id = str(uuid.uuid4())
        
        # save to db
        conn = get_db_connection()
        conn.execute('INSERT INTO renders (id, content) VALUES (?, ?)', (render_id, user_text))
        conn.commit()
        conn.close()
        
        return redirect(f'/view/{render_id}')

    return render_template('index.html')

@app.route('/view/<render_id>')
def view_text(render_id):
    conn = get_db_connection()
    render = conn.execute('SELECT content FROM renders WHERE id = ?', (render_id,)).fetchone()
    conn.close()

    if render is None:
        return "Page not found", 404
    return render_template('view.html', teks=render['content'])

@app.route('/report', methods=['GET', 'POST'])
@limiter.limit("20 per minute")
def report():
    message = None
    if request.method == 'POST':
        url = request.form.get('url')
        if not url:
            message = "Enter a URL"
        else:
            try:
                parsed_url = urllib.parse.urlparse(url)
                if parsed_url.scheme != 'http' or parsed_url.netloc != 'web:5000' or not parsed_url.path.startswith('/view/'):
                    message = "Invalid URL format. Admin only visits internal /view/ links."
                else:
                    requests.post('http://bot:3000/visit', json={'url': url}, timeout=3)
                    message = "URL visited successfully"
            except Exception as e:
                message = "Something is wrong"

    return render_template('report.html', message=message)

if __name__ == '__main__':
    app.run(host='0.0.0.0', port=5000)