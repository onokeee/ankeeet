# =============================================================
# routes/agrees.py  ─  賛成・賛成取り消し
# =============================================================

from flask import Blueprint, request, jsonify
from database import get_db
from ldap_auth import check_unified_id, ldap_error_message
from config import MAX_AGREES

bp = Blueprint('agrees', __name__)


def _check_uid_simple(uid: str) -> tuple[bool, str | None]:
    """
    IDチェックを行い、NGなら (False, エラーメッセージ) を返す。
    賛成系APIでは errors dict 形式ではなく単一 error 文字列を返すため専用ヘルパーを用意。
    """
    ok, code = check_unified_id(uid)
    if not ok:
        return False, ldap_error_message(code)
    return True, None


# ── 賛成 ─────────────────────────────────────────────────────
@bp.post('/api/opinions/<int:oid>/agree')
def agree_opinion(oid):
    body = request.get_json(force=True)
    uid  = (body.get('unified_id') or '').strip()

    ok, msg = _check_uid_simple(uid)
    if not ok:
        return jsonify({'ok': False, 'error': msg}), 400

    db  = get_db()
    row = db.execute('SELECT * FROM opinions WHERE id=?', (oid,)).fetchone()
    if not row:
        return jsonify({'ok': False, 'error': '意見が見つかりません。'}), 404
    if row['unified_id'] == uid:
        return jsonify({'ok': False, 'error': '自分の意見には賛成できません。'}), 400

    my_count = db.execute(
        'SELECT COUNT(*) AS cnt FROM agrees WHERE unified_id=?', (uid,)
    ).fetchone()['cnt']
    if my_count >= MAX_AGREES:
        return jsonify({'ok': False, 'error': f'賛成は{MAX_AGREES}回までです。'}), 400

    already = db.execute(
        'SELECT id FROM agrees WHERE opinion_id=? AND unified_id=?', (oid, uid)
    ).fetchone()
    if already:
        return jsonify({'ok': False, 'error': 'すでに賛成済みです。'}), 400

    db.execute('INSERT INTO agrees (opinion_id, unified_id) VALUES (?,?)', (oid, uid))
    db.execute('UPDATE opinions SET agree_count=agree_count+1 WHERE id=?', (oid,))
    db.commit()
    return jsonify({'ok': True})


# ── 賛成取り消し ─────────────────────────────────────────────
@bp.delete('/api/opinions/<int:oid>/agree')
def unagree_opinion(oid):
    body = request.get_json(force=True)
    uid  = (body.get('unified_id') or '').strip()

    ok, msg = _check_uid_simple(uid)
    if not ok:
        return jsonify({'ok': False, 'error': msg}), 400

    db  = get_db()
    row = db.execute('SELECT id FROM opinions WHERE id=?', (oid,)).fetchone()
    if not row:
        return jsonify({'ok': False, 'error': '意見が見つかりません。'}), 404

    already = db.execute(
        'SELECT id FROM agrees WHERE opinion_id=? AND unified_id=?', (oid, uid)
    ).fetchone()
    if not already:
        return jsonify({'ok': False, 'error': '賛成していません。'}), 400

    db.execute('DELETE FROM agrees WHERE opinion_id=? AND unified_id=?', (oid, uid))
    db.execute('UPDATE opinions SET agree_count=MAX(0, agree_count-1) WHERE id=?', (oid,))
    db.commit()
    return jsonify({'ok': True})
