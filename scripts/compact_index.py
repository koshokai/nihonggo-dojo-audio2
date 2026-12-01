"""录音目录的「编号表」：文件名 = 前缀 + sha1(文字)[:16] + .mp3 的目录，只存每条 sha1 的前 8 位，体积约为原来的 1/5。
网页（lang.js）先下载编号表，查不到的句子再下载完整目录，所以编号表旧了也不会缺录音。
用法：python3 tools/compact_index.py <index-xx.json> [...]   → 在旁边写 index-xx.c.json
不符合规律的条目放进 x（原样保留）。"""
import hashlib, json, re, sys
from pathlib import Path

def compact(path):
    p = Path(path)
    d = json.loads(p.read_text(encoding='utf-8'))
    pre, hs, x = None, [], {}
    for k, v in d.items():
        m = re.match(r'^(.*/)([0-9a-f]{16})\.mp3$', v)
        h = hashlib.sha1(k.encode('utf-8')).hexdigest()
        if m and m.group(2) == h[:16] and (pre is None or pre == m.group(1)):
            pre = m.group(1); hs.append(h[:8])
        else:
            x[k] = v
    out = {'v': 1, 'p': pre or '', 'n': len(d), 'h': ''.join(sorted(set(hs))), 'x': x}
    q = p.with_name(p.name.replace('.json', '.c.json'))
    q.write_text(json.dumps(out, ensure_ascii=False, separators=(',', ':')), encoding='utf-8')
    print(f'{p.name}: {len(d)} → {len(hs)} hashed, {len(x)} kept; {p.stat().st_size} → {q.stat().st_size} bytes')

if __name__ == '__main__':
    for f in sys.argv[1:]:
        compact(f)
