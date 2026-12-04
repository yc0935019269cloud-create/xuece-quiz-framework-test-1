# -*- coding: utf-8 -*-
# Sync the shared LAB-CSS / LAB-CORE blocks from lab/physopt/_template.html into u6..u12.html.
import re, io, sys, os
ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
D = os.path.join(ROOT, 'lab', 'physopt')
t = io.open(os.path.join(D, '_template.html'), encoding='utf-8').read()
def block(s, a, b):
    i = s.index(a); j = s.index(b, i) + len(b); return i, j
for u in range(6, 13):
    p = os.path.join(D, 'u%d.html' % u)
    s = io.open(p, encoding='utf-8', newline='').read()
    crlf = '\r\n' in s
    s = s.replace('\r\n', '\n')
    n = 0
    for a, b in (('/* LAB-CSS-BEGIN', '/* LAB-CSS-END */'), ('/* LAB-CORE-BEGIN', '/* LAB-CORE-END */')):
        ti, tj = block(t, a, b); i, j = block(s, a, b)
        if s[i:j] != t[ti:tj]: n += 1; s = s[:i] + t[ti:tj] + s[j:]
    io.open(p, 'w', encoding='utf-8', newline='\n').write(s)
    print('u%d' % u, 'blocks changed:', n, 'crlf' if crlf else 'lf')
