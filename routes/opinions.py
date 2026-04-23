# =============================================================
# routes/opinions.py  ─  意見の投稿・編集・削除・一覧・履歴
# =============================================================

from flask import Blueprint, request, jsonify
from database import get_db
from ldap_auth import check_unified_id, ldap_error_message
from config import AGE_GROUPS, CATEGORIES, MAX_POSTS, MAX_AGREES

bp = Blueprint('opinions', __name__)


# ── ヘルパー：統一IDチェック → errors dict に追記 ────────────
def _check_uid(uid: str, errors: dict) -> bool:
    """
    IDを検証し、NGなら errors['unified_id'] にメッセージを設定。
    戻り値: True=OK / False=NG
    """
    ok, code = check_unified_id(uid)
    if not ok:
        errors['unified_id'] = ldap_error_message(code)
    return ok


# ── 意見一覧取得 ──────────────────────────────────────────────
@bp.get('/api/opinions')
def get_opinions():
    uid = request.args.get('unified_id', '').strip()
    db  = get_db()

    rows = db.execute("""
        SELECT id, unified_id, age_group, category, content,
               agree_count, created_at, updated_at
        FROM opinions
        ORDER BY agree_count DESC, created_at DESC
    """).fetchall()

    agreed_ids     = set()
    my_agree_count = 0
    if uid:
        agreed_rows    = db.execute(
            'SELECT opinion_id FROM agrees WHERE unified_id=?', (uid,)
        ).fetchall()
        agreed_ids     = {r['opinion_id'] for r in agreed_rows}
        my_agree_count = len(agreed_ids)

    pc_row        = db.execute(
        'SELECT post_count FROM user_post_count WHERE unified_id=?', (uid,)
    ).fetchone()
    my_post_count = pc_row['post_count'] if pc_row else 0

    opinions = [
        {
            'id':          r['id'],
            'unified_id':  r['unified_id'],
            'age_group':   r['age_group'],
            'category':    r['category'],
            'content':     r['content'],
            'agree_count': r['agree_count'],
            'created_at':  r['created_at'],
            'updated_at':  r['updated_at'],
            'is_mine':     bool(uid and r['unified_id'] == uid),
            'agreed':      r['id'] in agreed_ids,
        }
        for r in rows
    ]

    return jsonify({
        'opinions':       opinions,
        'my_post_count':  my_post_count,
        'my_agree_count': my_agree_count,
        'max_posts':      MAX_POSTS,
        'max_agrees':     MAX_AGREES,
    })


# ── 意見投稿 ─────────────────────────────────────────────────
@bp.post('/api/opinions')
def post_opinion():
    body      = request.get_json(force=True)
    uid       = (body.get('unified_id') or '').strip()
    age_group = (body.get('age_group')  or '').strip()
    category  = (body.get('category')   or '').strip()
    content   = (body.get('content')    or '').strip()

    errors = {}
    _check_uid(uid, errors)
    if not age_group or age_group not in AGE_GROUPS:
        errors['age_group'] = '年代を選択してください。'
    if not category or category not in CATEGORIES:
        errors['category'] = 'カテゴリを選択してください。'
    if not content:
        errors['content'] = '意見を入力してください。'
    if errors:
        return jsonify({'ok': False, 'errors': errors}), 400

    db     = get_db()
    pc_row = db.execute(
        'SELECT post_count FROM user_post_count WHERE unified_id=?', (uid,)
    ).fetchone()
    if (pc_row['post_count'] if pc_row else 0) >= MAX_POSTS:
        return jsonify({'ok': False, 'errors': {
            'content': f'投稿は{MAX_POSTS}回までです。'
        }}), 400

    db.execute(
        'INSERT INTO opinions (unified_id, age_group, category, content) VALUES (?,?,?,?)',
        (uid, age_group, category, content),
    )
    if pc_row:
        db.execute(
            'UPDATE user_post_count SET post_count=post_count+1 WHERE unified_id=?', (uid,)
        )
    else:
        db.execute(
            'INSERT INTO user_post_count (unified_id, post_count) VALUES (?,1)', (uid,)
        )
    db.commit()
    return jsonify({'ok': True})


# ── 意見編集 ─────────────────────────────────────────────────
@bp.put('/api/opinions/<int:oid>')
def edit_opinion(oid):
    body    = request.get_json(force=True)
    uid     = (body.get('unified_id') or '').strip()
    content = (body.get('content')    or '').strip()

    errors = {}
    _check_uid(uid, errors)
    if not content:
        errors['content'] = '意見を入力してください。'
    if errors:
        return jsonify({'ok': False, 'errors': errors}), 400

    db  = get_db()
    row = db.execute('SELECT * FROM opinions WHERE id=?', (oid,)).fetchone()
    if not row:
        return jsonify({'ok': False, 'errors': {'global': '意見が見つかりません。'}}), 404
    if row['unified_id'] != uid:
        return jsonify({'ok': False, 'errors': {'global': '編集権限がありません。'}}), 403

    # 変更前を履歴へ
    db.execute("""
        INSERT INTO opinion_history (opinion_id, unified_id, category, content, agree_count, action)
        VALUES (?,?,?,?,?,'edit')
    """, (oid, row['unified_id'], row['category'], row['content'], row['agree_count']))

    # 賛成数リセット・内容更新
    db.execute("""
        UPDATE opinions
        SET content=?, agree_count=0, updated_at=datetime('now','localtime')
        WHERE id=?
    """, (content, oid))
    db.execute('DELETE FROM agrees WHERE opinion_id=?', (oid,))
    db.commit()
    return jsonify({'ok': True})


# ── 意見削除 ─────────────────────────────────────────────────
@bp.delete('/api/opinions/<int:oid>')
def delete_opinion(oid):
    body = request.get_json(force=True)
    uid  = (body.get('unified_id') or '').strip()

    errors = {}
    if not _check_uid(uid, errors):
        return jsonify({'ok': False, 'errors': errors}), 400

    db  = get_db()
    row = db.execute('SELECT * FROM opinions WHERE id=?', (oid,)).fetchone()
    if not row:
        return jsonify({'ok': False, 'errors': {'global': '意見が見つかりません。'}}), 404
    if row['unified_id'] != uid:
        return jsonify({'ok': False, 'errors': {'global': '削除権限がありません。'}}), 403

    # 削除前を履歴へ
    db.execute("""
        INSERT INTO opinion_history (opinion_id, unified_id, category, content, agree_count, action)
        VALUES (?,?,?,?,?,'delete')
    """, (oid, row['unified_id'], row['category'], row['content'], row['agree_count']))

    db.execute('DELETE FROM opinions WHERE id=?', (oid,))
    db.execute('DELETE FROM agrees   WHERE opinion_id=?', (oid,))
    db.execute(
        'UPDATE user_post_count SET post_count=MAX(0, post_count-1) WHERE unified_id=?',
        (uid,),
    )
    db.commit()
    return jsonify({'ok': True})


# ── 変更履歴取得 ─────────────────────────────────────────────
@bp.get('/api/opinions/<int:oid>/history')
def get_history(oid):
    uid = request.args.get('unified_id', '').strip()
    db  = get_db()

    row = db.execute('SELECT unified_id FROM opinions WHERE id=?', (oid,)).fetchone()
    owner = row['unified_id'] if row else None

    # 現存意見：本人以外はアクセス不可
    if owner and owner != uid:
        return jsonify({'ok': False, 'error': '権限がありません。'}), 403

    # 削除済み意見：履歴から本人確認
    if not owner:
        hist = db.execute(
            'SELECT unified_id FROM opinion_history WHERE opinion_id=? LIMIT 1', (oid,)
        ).fetchone()
        if hist and hist['unified_id'] != uid:
            return jsonify({'ok': False, 'error': '権限がありません。'}), 403

    rows = db.execute("""
        SELECT category, content, agree_count, action, recorded_at
        FROM opinion_history
        WHERE opinion_id=?
        ORDER BY recorded_at DESC
    """, (oid,)).fetchall()

    return jsonify({'ok': True, 'history': [dict(r) for r in rows]})
