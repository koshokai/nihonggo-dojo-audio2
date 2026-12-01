"""扩展词典次常用词的录音：把各分片生成的（<art>/*/ja-d2/*.mp3）拷进仓库的 ja-d2/，再按现有文件重建网页用的小索引 index-dict-ja2.c.json
（scripts/more-ja.json 里有录音的词，每个文件名的前 8 位连在一起；文件名 = sha1(写法|读音) 的前 16 位）。只增加、不删除。

    python3 scripts/merge_more.py /tmp/art
"""
import json
import shutil
import sys
from pathlib import Path

from gen_more_ja import file_for

REPO = Path(__file__).resolve().parent.parent


def main():
    art = Path(sys.argv[1]) if len(sys.argv) > 1 else None
    copied = 0
    if art and art.is_dir():
        for f in art.glob('*/ja-d2/*.mp3'):
            shutil.copy2(f, REPO / 'ja-d2' / f.name)
            copied += 1
    have = {p.name for p in (REPO / 'ja-d2').glob('*.mp3')}
    words = json.loads((REPO / 'scripts' / 'more-ja.json').read_text(encoding='utf-8'))
    h8 = sorted({file_for(f'{w}|{r}').split('/')[1][:8] for w, r in words if file_for(f'{w}|{r}').split('/')[1] in have})
    (REPO / 'index-dict-ja2.c.json').write_text(json.dumps({'v': 1, 'p': 'ja-d2/', 'n': len(h8), 'h': ''.join(h8)}, separators=(',', ':')), encoding='utf-8')
    print(f'more-ja: copied {copied}, words with audio {len(h8)} of {len(words)}')


if __name__ == '__main__':
    main()
