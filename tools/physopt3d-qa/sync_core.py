# -*- coding: utf-8 -*-
# Sync the shared LAB-CSS / LAB-CORE blocks from lab/physopt/_template.html into u6..u12.html
# and the final-exam review pages final-a..final-d.html.
import re, io, sys, os
ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
D = os.path.join(ROOT, 'lab', 'physopt')
t = io.open(os.path.join(D, '_template.html'), encoding='utf-8').read()
def block(s, a, b):
    i = s.index(a); j = s.index(b, i) + len(b); return i, j
NAMES = ['u%d' % u for u in range(6, 13)] + ['final-%s' % c for c in 'abcd']
for u in NAMES:
    p = os.path.join(D, u + '.html')
    s = io.open(p, encoding='utf-8', newline='').read()
    crlf = '\r\n' in s
    s = s.replace('\r\n', '\n')
    n = 0
    for a, b in (('/* LAB-CSS-BEGIN', '/* LAB-CSS-END */'), ('/* LAB-CORE-BEGIN', '/* LAB-CORE-END */')):
        ti, tj = block(t, a, b); i, j = block(s, a, b)
        if s[i:j] != t[ti:tj]: n += 1; s = s[:i] + t[ti:tj] + s[j:]
    # 只有真的改到才寫回，並保留原本的換行（CRLF／LF）；沒改就不碰檔案（避免改掉換行、或蓋掉別人正在編輯的內容）
    if n:
        io.open(p, 'w', encoding='utf-8', newline='\r\n' if crlf else '\n').write(s)
    print(u, 'blocks changed:', n, 'crlf' if crlf else 'lf')
