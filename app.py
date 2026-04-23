# =============================================================
# app.py  ─  Flaskアプリ エントリーポイント
# =============================================================

from flask import Flask, render_template
from database import init_db, close_db
from config import AGE_GROUPS, CATEGORIES
from routes.opinions import bp as opinions_bp
from routes.agrees   import bp as agrees_bp

app = Flask(__name__)

# Blueprint 登録
app.register_blueprint(opinions_bp)
app.register_blueprint(agrees_bp)

# リクエスト終了時にDB接続をクローズ
app.teardown_appcontext(close_db)


# ── メインページ ─────────────────────────────────────────────
@app.route('/')
def index():
    return render_template('index.html', age_groups=AGE_GROUPS, categories=CATEGORIES)


# ── 起動 ─────────────────────────────────────────────────────
if __name__ == '__main__':
    init_db()
    app.run(debug=True, port=5000)
