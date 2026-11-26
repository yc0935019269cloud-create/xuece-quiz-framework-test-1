# 由 img/oslo/live 的實機截圖裁出課程用圖（表格只留該視窗、圖形保留全彩原圖）
import glob,os,re
from PIL import Image
R=os.path.dirname(os.path.abspath(__file__))+'/../../img/oslo/'
for f in glob.glob(R+'live-crop/*.*'):
    n=os.path.splitext(os.path.basename(f))[0]
    s=R+'live/'+n+'.png'
    if not os.path.exists(s): print('no source',n);continue
    m=Image.open(s).convert('RGB')
    if m.size==(1500,960):
        b=None
        if re.search('template|operands',n): b=(0,75,830,575) if 'after_iterate' in n else (0,75,712,578)
        elif re.search('surface_data|spreadsheet|after_iterate|after_optimize',n): b=(0,75,712,360)
        elif 'wavelength' in n: b=(0,75,712,340)
        elif 'variables' in n: b=(0,75,712,300)
        elif 'drawing_conditions' in n: b=(0,75,735,420)
        if b: m=m.crop(b)
    m.save(f)
