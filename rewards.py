"""奖励机制 v2：等级 + 达标发奖（可干跑）2026-12-06"""
import json, os
BASE = os.path.dirname(os.path.abspath(__file__))
MANIFEST = '/root/rewards_manifest.json'
STATE = '/root/astrbot-run/data/plugin_data/astrbot_plugin_vsinger_gacha/rewards_state.json'

LEVELS = [(250, 60), (100, 30), (30, 15), (10, 5), (0, 1)]

def _load(p, d):
    try: return json.load(open(p, encoding='utf-8'))
    except Exception: return d

def load_manifest(): return _load(MANIFEST, {})
def load_state(): return _load(STATE, {'users': {}, 'claimed': {}})
def save_state(st):
    os.makedirs(os.path.dirname(STATE), exist_ok=True)
    json.dump(st, open(STATE, 'w', encoding='utf-8'), ensure_ascii=False)

def level_of(points, unique):
    best = 0
    for i, (lo, need) in enumerate(reversed(LEVELS), start=1):
        if points > lo and unique >= need:
            best = i
    return best

def on_draw(uid, act_id, owned_hashes, hidden_hashes, delta=1, dry_run=True, allowed_lotteries=None, lot_count=None):
    """lot_count: {lottery_id: 本次抽到的张数}，用于按卡池精确判达标。

    2026-12-06：之前只按 act 累计抽数，抽「闪耀」也会把「信号/四重奏」的 2/5/10 抽奖励一起发；
    现在每个卡池单独计数，缺省时退回按 act 累计（兼容旧状态）。
    """
    st = load_state(); man = load_manifest()
    u = st['users'].setdefault(str(uid), {})
    a = u.setdefault(str(act_id), {'points': 0, 'level': 0})
    prev_points = int(a.get('points') or 0)
    a['points'] = prev_points + delta
    lots = a.setdefault('lots', {})
    # ★ 2026-12-06【旧状态补账】老数据只有 points、没有 lots：
    #   把历史抽数一次性记到「这次抽到的卡池」上，否则老用户过了 2/5/10 抽
    #   也永远拿不到奖励（因为新逻辑只看 lots）。
    if not lots and lot_count:
        for lid in lot_count:
            lots[str(lid)] = prev_points
    for lid, n in (lot_count or {}).items():
        lots[str(lid)] = int(lots.get(str(lid), 0)) + int(n)
    uniq = len(owned_hashes)
    new_lv = level_of(a['points'], uniq)
    old_lv = a.get('level', 0)
    a['level'] = new_lv
    done = st['claimed'].setdefault(str(uid), {})
    got = []
    for k, r in man.items():
        act, cid = k.split(':', 1)
        if act != str(act_id) or cid in done: continue
        cond = r.get('cond'); need = int(r.get('require') or 0)
        ok = False
        if cond == 'lottery_num':
            lid = str(r.get('lottery'))
            if lid in ('0', 'None', ''):
                # 系列级（1 抽必得勋章这种，lottery=0）：按整个 act 的抽数算，且不受卡池过滤
                ok = a['points'] >= need
            else:
                ok = int(lots.get(lid, 0)) >= need
                if allowed_lotteries is not None and lid not in allowed_lotteries:
                    ok = False
        elif cond == 'scarcity':
            txt = str(r.get('text') or '')
            if '隐藏' in txt: ok = bool(hidden_hashes)
            elif '不同卡牌' in txt: ok = uniq >= need
        elif cond == 'card_type_id': ok = bool(set(owned_hashes) & set(hidden_hashes))
        elif cond in (None, ''): ok = True
        if ok: got.append(dict(r, collect_id=cid, act=act))
    if not dry_run:
        save_state(st)
    return {'points': a['points'], 'unique': uniq, 'level': new_lv, 'old_level': old_lv, 'rewards': got}


def mark_claimed(uid, collect_ids):
    st = load_state()
    done = st['claimed'].setdefault(str(uid), {})
    import time as _t
    for cid in collect_ids:
        done[str(cid)] = int(_t.time())
    save_state(st)
