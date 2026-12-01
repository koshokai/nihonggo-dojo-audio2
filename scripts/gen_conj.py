"""日语变形的录音（単語の活用）：scripts/conj-forms.json（[写法, 读音]，主站 tools/conj_forms.js --all 生成）里还没有录音的形式。
VOICEVOX:冥鳴ひまり（和站内其他日语录音同一个声音），合成方法和 gen_ja.py 完全一样（先用写法，读音对不上再用假名；统一响度；40 kbps）。

文件名由读音决定：ja-c/<sha1(读音)[:16]>.mp3；同音不同写法的形式共用一个录音。索引 index-conj2.json（读音 → 文件）由 merge_conj.py 按现有文件重建。
主站已经有的（nihonggo-dojo-audio 的 ja/index-conj.json、index-words.json）不再生成。

    python3 scripts/gen_conj.py --shard 3 --shards 8 --out out --max-minutes 300 [--limit 5] [--have have.txt]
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


def file_for(reading):
    return 'ja-c/' + hashlib.sha1(reading.encode()).hexdigest()[:16] + '.mp3'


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
    forms = json.loads((HERE / 'conj-forms.json').read_text(encoding='utf-8'))
    main_have = {}
    for n in ('index-conj.json', 'index-words.json'):
        main_have.update(fetch(n))
    have = set(Path(a.have).read_text().split()) if a.have and Path(a.have).exists() else set()
    # 会员录音（N3 以上的词等）在私有存储里，不能生成到这个公开仓库：index-conj2.c.json 的 m 列出了它们
    ci = HERE.parent / 'index-conj2.c.json'
    mem = json.loads(ci.read_text(encoding='utf-8')).get('m', '') if ci.exists() else ''
    mem = {mem[i:i + 8] for i in range(0, len(mem), 8)}
    seen, todo = set(), []
    for w, r in forms:
        if r in seen or r in main_have or hashlib.sha1(r.encode()).hexdigest()[:8] in mem:
            continue
        seen.add(r)
        f = file_for(r)
        if f in have or int(hashlib.sha1(r.encode()).hexdigest(), 16) % a.shards != a.shard:
            continue
        todo.append((w, r, f))
    if a.limit:
        todo = todo[:a.limit]
    print(f'forms {len(forms)}, already on the main site {sum(1 for _, r in forms if r in main_have)}, this shard to do {len(todo)}', flush=True)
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
    print(f'conj: {ok} new files, {by_kana} synthesised from kana, {bad} failed, {(time.time() - t0) / 60:.0f} min')


if __name__ == '__main__':
    main()
