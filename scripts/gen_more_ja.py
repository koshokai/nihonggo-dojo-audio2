"""（已完成，不要再在这个公开仓库里运行：这些词的录音是会员内容，2026-12 已搬到私有存储 member-audio/ja/dict/，见主仓库 docs/SUPABASE_SETUP.md 第 28 节）
扩展词典（dict-more）里次常用的词（JMdict 有频度标记、但不在常用词典 dict.json 里）：scripts/more-ja.json（[写法, 读音]）。
VOICEVOX:冥鳴ひまり（和站内其他日语录音同一个声音），合成方法和 gen_ja.py 完全一样（先用写法，读音对不上再用假名；统一响度；40 kbps）。

文件名和词典录音一样由「写法|读音」决定：ja-d2/<sha1(写法|读音)[:16]>.mp3（同音词各自一个录音）。网页用的小索引 index-dict-ja2.c.json 由 merge_more.py 按现有文件重建。

    python3 scripts/gen_more_ja.py --shard 3 --shards 8 --out out --max-minutes 300 [--limit 5] [--have have.txt]
"""
import argparse
import hashlib
import json
import time
import urllib.request
from pathlib import Path

import gen_ja as G

HERE = Path(__file__).resolve().parent
MAIN = 'https://koshokai.github.io/nihonggo-dojo-audio/ja/'


def file_for(key):
    return 'ja-d2/' + hashlib.sha1(key.encode()).hexdigest()[:16] + '.mp3'


def fetch(name):
    for k in range(4):
        try:
            with urllib.request.urlopen(MAIN + name, timeout=120) as r:
                return json.loads(r.read())
        except Exception as e:
            print('fetch retry', name, k, type(e).__name__, flush=True)
            time.sleep(5 * (k + 1))
    raise SystemExit('cannot fetch ' + name)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--shard', type=int, default=0)
    ap.add_argument('--shards', type=int, default=1)
    ap.add_argument('--out', default='out')
    ap.add_argument('--max-minutes', type=float, default=300)
    ap.add_argument('--limit', type=int, default=0)
    ap.add_argument('--have', default='')
    ap.add_argument('--engine', default=G.ENGINE)
    ap.add_argument('--speaker', type=int, default=G.SPEAKER)
    ap.add_argument('--dry-run', action='store_true')
    a = ap.parse_args()
    words = json.loads((HERE / 'more-ja.json').read_text(encoding='utf-8'))
    have = set(Path(a.have).read_text().split()) if a.have and Path(a.have).exists() else set()
    todo = []
    for w, r in words:
        key = f'{w}|{r}'
        f = file_for(key)
        if f in have or int(hashlib.sha1(key.encode()).hexdigest(), 16) % a.shards != a.shard:
            continue
        todo.append((w, r, f))
    if a.limit:
        todo = todo[:a.limit]
    print(f'words {len(words)}, this shard to do {len(todo)}', flush=True)
    if a.dry_run:
        return
    G.wait_engine(a.engine)
    out, t0, ok, bad, by_kana = Path(a.out), time.time(), 0, 0, 0
    for w, r, f in todo:
        if time.time() - t0 > a.max_minutes * 60:
            print('time budget reached', flush=True)
            break
        try:
            wav, used = G.synth(a.engine, a.speaker, w, r, 1.0, word=True)
            G.to_mp3(G.norm_wav(wav), out / f)
        except Exception:
            bad += 1
            continue
        ok += 1
        by_kana += used == 'kana'
        if ok % 500 == 0:
            print(f'{ok} / {len(todo)}  {(time.time() - t0) / 60:.0f} min', flush=True)
    print(f'more-ja: {ok} new files, {by_kana} synthesised from kana, {bad} failed, {(time.time() - t0) / 60:.0f} min')


if __name__ == '__main__':
    main()
