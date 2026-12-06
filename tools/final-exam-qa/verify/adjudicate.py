# -*- coding: utf-8 -*-
"""盲解（第二模型）與原答案不一致的 10 題：第三方獨立重算／查證後的裁定。

執行：python tools/final-exam-qa/verify/adjudicate.py
每題用和原作者驗算腳本無關的寫法重算；全部成立印 ALL OK。
裁定結果：10 題都是原答案正確、盲解者算錯或無從得知（考試規則記憶題）。
"""


def close(a, b, tol=0.006):
    return abs(a - b) <= tol


def move(F, d):
    """把度數 F 的鏡片朝光的行進方向移動 d 公尺後，等效的聚散度。"""
    return F / (1 - d * F)


# 1. L:10-info:l1:step8:check　考試時間——依《生理光學考試資訊》四-1：12/9（三）8:10–9:10，限時 1 小時 → (B)
# 2. L:10-info:l1:step9:check　題型配分——同上：25 題選擇 75 分＋非選 25 分 → (D)
#    這兩題是老師課堂規定，盲解者無從得知（它自己註明「記憶題，不確定」），以逐字稿為準。

# 3. L:22-u7u8:l3:step14:example ＝ 10. P:final-a:s5:ex2　106 師高 16
#    隱形眼鏡 +4.00 D（在角膜上）改成頂點距離 12 mm 的框架眼鏡。
#    遠點在角膜後方 1/4 = 0.25 m；框架在角膜前 0.012 m → 框架到遠點 0.262 m → 度數 1/0.262
Fs = 1 / (1 / 4.00 + 0.012)
assert close(Fs, 3.82), Fs                     # (B) +3.82；盲解的 +4.20 是把方向用反（框架→隱形才是變深）
assert close(move(4.00, 0.012), 4.20)          # 反方向的錯誤算法正好是選項 (C)
print('106 師高 16', round(Fs, 3), '-> B')

# 4. L:22-u7u8:l3:step15:check　隱形 −10.00 D → 頂點距離 12 mm 的框架
Fs = 1 / (1 / -10.00 + 0.012)
assert close(Fs, -11.36), Fs                   # (D) −11.36；盲解的 −8.93 同樣是方向用反
print('CL -10 -> 框架', round(Fs, 3), '-> D')

# 5. L:22-u7u8:l3:step16:check　是非：「遠視者由隱形改配框架，框架度數要更高」
#    由第 3 題：+4.00 → +3.82，框架比較低 → 敘述錯（否）
assert 1 / (1 / 4.00 + 0.012) < 4.00
print('遠視 隱形->框架 變低 -> 否')

# 6. L:23-u9:l4:step3:example　111 師高 37：−4.00 隱形完全矯正，看眼前 10 cm
#    隱形眼鏡在角膜上，矯正後等同正視眼；調節需求 = 遠點聚散度(0) − 近物聚散度(−1/0.10)
A = 0 - (-1 / 0.10)
assert close(A, 10.0)                          # (D) 10 D；盲解「10−4=6」把已矯正的近視又扣了一次
print('111 師高 37', A, '-> D')

# 7. L:23-u9:l4:step6:example　107 師高 38：−10.00 D 眼鏡、頂點距離 15 mm，看眼鏡前 20 cm
d = 0.015
far_at_eye = move(-10.00, d)                   # 平行光經眼鏡後到眼睛的聚散度（＝眼屈光 K）
near_at_eye = move(-1 / 0.20 + -10.00, d)      # 近物：到鏡片 −5，過鏡片 −15，再走 15 mm
A = far_at_eye - near_at_eye
assert close(A, 3.549, 0.002), A               # 精確 3.549 → 最接近 (A) +3.54；盲解的 12.24 是到眼睛的聚散度，不是調節
assert close(-near_at_eye, 12.245, 0.002)
print('107 師高 38', round(A, 3), '-> A')

# 8. L:23-u9:l4:step7:example　107 師高 7：−7.00 D 眼鏡、頂點距離 15 mm，看角膜前 20 cm
far_at_eye = move(-7.00, d)
near_at_eye = move(-1 / (0.20 - d) + -7.00, d)  # 物到鏡片 18.5 cm
A = far_at_eye - near_at_eye
assert close(A, 4.124, 0.002), A               # 最接近 (B) +4.13；盲解的 10.46 同樣是到眼睛的聚散度
assert close(-near_at_eye, 10.459, 0.002)
print('107 師高 7', round(A, 3), '-> B')

# 9. P:final-a:s6:ex2　108 師高 14：遠視完全矯正後看近物，戴隱形比戴框架所需調節？
#    取 +5.00 D 框架、頂點距離 12 mm、物在框架前 40 cm 為例實算
d = 0.012
acc_spec = move(5.00, d) - move(-1 / 0.40 + 5.00, d)
K = move(5.00, d)                              # 換成隱形眼鏡的度數＝眼屈光 K；隱形眼鏡下調節＝近物在角膜的聚散度大小
acc_cl = 1 / (0.40 + d)
assert acc_cl < acc_spec, (acc_cl, acc_spec)   # 隱形比較少 → (B) 需較少調節力
print('108 師高 14 框架', round(acc_spec, 3), '隱形', round(acc_cl, 3), '-> B（隱形較少）')

print('ALL OK')
