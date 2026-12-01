"""把各分片生成的变形录音（<art>/*/ja-c/*.mp3）拷进仓库的 ja-c/，再按现有文件重建 index-conj2.json（读音 → 文件）和网页用的小索引 index-conj2.c.json。
只增加、不删除；索引里只有文件确实存在的形式。

    python3 scripts/merge_conj.py /tmp/art
"""
import json
import shutil
import sys
from pathlib import Path

from gen_conj import file_for

REPO = Path(__file__).resolve().parent.parent


def main():
    art = Path(sys.argv[1]) if len(sys.argv) > 1 else None
    copied = 0
    (REPO / 'ja-c').mkdir(exist_ok=True)
    if art and art.is_dir():
        for f in art.glob('*/ja-c/*.mp3'):
            shutil.copy2(f, REPO / 'ja-c' / f.name)
            copied += 1
    have = {p.name for p in (REPO / 'ja-c').glob('*.mp3')}
    forms = json.loads((REPO / 'scripts' / 'conj-forms.json').read_text(encoding='utf-8'))
    idx = {}
    for _w, r in forms:
        f = file_for(r)
        if f.split('/')[1] in have:
            idx[r] = f
    (REPO / 'index-conj2.json').write_text(json.dumps(idx, ensure_ascii=False, separators=(',', ':')), encoding='utf-8')
    # 网页用的小索引：文件名就是 sha1(读音) 的前 16 位，所以只要告诉网页「哪些有」——每个文件名的前 8 位连在一起（约 180 KB，完整索引 1.1 MB）
    h8 = sorted({f.split('/')[1][:8] for f in idx.values()})
    # m：会员录音（私有存储 member-audio/ja/conj/，不在这个公开仓库里）的文件名前 8 位，原样保留
    old = REPO / 'index-conj2.c.json'
    m = json.loads(old.read_text(encoding='utf-8')).get('m', '') if old.exists() else ''
    old.write_text(json.dumps({'v': 2, 'p': 'ja-c/', 'n': len(h8), 'h': ''.join(h8), 'm': m}, separators=(',', ':')), encoding='utf-8')
    print(f'conj: copied {copied}, files {len(have)}, index {len(idx)} readings')


if __name__ == '__main__':
    main()
