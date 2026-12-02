"""
test_cases.py - ชุดทดสอบของ Bill Splitter
วิธีรัน:  python test_cases.py
ผลลัพธ์: แสดง PASS / FAIL ของแต่ละ Test Case และสรุปจำนวนที่ผ่าน
"""

import os

from bill_splitter import (
    parse_money, fmt, item_shares, add_fees, calc_shares, make_balances,
    settle, validate_bill, new_bill, save_bill, load_bill, format_report,
)

results = []


def check(case_id, description, actual, expected):
    ok = (actual == expected)
    results.append(ok)
    print(f"{case_id}  {'PASS' if ok else 'FAIL'}  {description}")
    if not ok:
        print(f"        expected: {expected!r}")
        print(f"        actual  : {actual!r}")


def raises(exc, func, *args):
    """True ถ้าเรียก func(*args) แล้วเกิด exception ชนิด exc"""
    try:
        func(*args)
    except exc:
        return True
    return False


def make_bill(service=0, vat=0):
    """บิลตัวอย่าง: A, B, C หารพิซซ่า 300 บาท และ A ดื่มเบียร์ 90 บาทคนเดียว"""
    bill = new_bill()
    bill["people"] = ["A", "B", "C"]
    bill["items"] = [("Pizza", 30000, ["A", "B", "C"]), ("Beer", 9000, ["A"])]
    bill["service"] = service
    bill["vat"] = vat
    return bill


print("--- ตัวเงินและข้อความ ---")
check("TC01", "parse_money('120') = 12000 สตางค์", parse_money("120"), 12000)
check("TC02", "parse_money('19.99') = 1999 (ไม่คลาดเคลื่อนจากทศนิยม)", parse_money("19.99"), 1999)
check("TC03", "parse_money('1,250.50') รองรับเครื่องหมายจุลภาค", parse_money("1,250.50"), 125050)
check("TC04", "parse_money('-5') ต้องเกิด ValueError", raises(ValueError, parse_money, "-5"), True)
check("TC05", "parse_money('abc') ต้องเกิด ValueError", raises(ValueError, parse_money, "abc"), True)
check("TC06", "fmt(123456) = '1,234.56'", fmt(123456), "1,234.56")

print("--- แบ่งราคาและค่าบริการ/VAT ---")
check("TC07", "หาร 100.00 บาท 3 คน เศษสตางค์ไม่หาย",
      item_shares(10000, ["A", "B", "C"]), {"A": 3334, "B": 3333, "C": 3333})
check("TC08", "หาร 99.99 บาท 7 คน ผลรวมเท่าราคาเดิม",
      sum(item_shares(9999, list("ABCDEFG")).values()), 9999)
check("TC09", "ไม่มีคนหาร ต้องเกิด ValueError",
      raises(ValueError, item_shares, 10000, []), True)
check("TC10", "add_fees(390 บาท, service 10%, VAT 7%) = 459.03 บาท",
      add_fees(39000, 10, 7), 45903)
check("TC11", "add_fees ไม่มีค่าบริการ/VAT = ราคาเดิม", add_fees(39000, 0, 0), 39000)

print("--- ยอดที่แต่ละคนต้องจ่าย ---")
check("TC12", "ไม่มีค่าบริการ/VAT: A=190, B=100, C=100 รวม 390",
      calc_shares(make_bill()), ({"A": 19000, "B": 10000, "C": 10000}, 39000, 39000))
shares, subtotal, total = calc_shares(make_bill(10, 7))
check("TC13", "service 10% + VAT 7%: ยอดรวม 459.03 บาท", total, 45903)
check("TC14", "ผลรวมที่ทุกคนจ่าย = ยอดบิลพอดี", sum(shares.values()), total)

odd = new_bill()
odd["people"] = ["A", "B", "C"]
odd["items"] = [("Salad", 10000, ["A", "B", "C"])]
odd["service"], odd["vat"] = 10, 7
odd_shares, _, odd_total = calc_shares(odd)
check("TC15", "หารเศษ (100 บาท 3 คน + ค่าบริการ/VAT) ผลรวมยังตรงยอดบิล",
      sum(odd_shares.values()), odd_total)

lazy = make_bill()
lazy["people"] = ["A", "B", "C"]
lazy["items"] = [("Pizza", 30000, ["A", "B"])]
check("TC16", "คนที่ไม่ได้กินอะไรเลย (C) ต้องจ่าย 0",
      calc_shares(lazy)[0]["C"], 0)

empty = new_bill()
empty["people"] = ["A", "B"]
check("TC17", "ยังไม่มีรายการอาหาร ทุกคนจ่าย 0",
      calc_shares(empty), ({"A": 0, "B": 0}, 0, 0))

print("--- ใครโอนให้ใคร (recursion) ---")
base_shares = {"A": 19000, "B": 10000, "C": 10000}
check("TC18", "A จ่ายคนเดียว: B และ C โอนให้ A คนละ 100 บาท",
      settle(make_balances(base_shares, {"A": 39000})),
      [("B", "A", 10000), ("C", "A", 10000)])
check("TC19", "หลายคนจ่าย (A=300, B=90): C->A 100, B->A 10",
      settle(make_balances(base_shares, {"A": 30000, "B": 9000})),
      [("C", "A", 10000), ("B", "A", 1000)])
check("TC20", "ทุกคนจ่ายพอดีส่วนตัวเอง ไม่ต้องโอน",
      settle(make_balances(base_shares, base_shares)), [])
check("TC21", "ยอดรวมไม่เป็น 0 ต้องเกิด ValueError",
      raises(ValueError, settle, {"A": -100, "B": -50}), True)

five = {"A": 5000, "B": -2000, "C": -1500, "D": -3000, "E": 1500}
moves = settle(five)
after = dict(five)
for debtor, creditor, amount in moves:
    after[debtor] += amount
    after[creditor] -= amount
check("TC22", "5 คน: หลังโอนครบ ทุกคนยอดเป็น 0", set(after.values()), {0})
check("TC23", "5 คน: โอนไม่เกิน 4 ครั้ง (จำนวนคน - 1)", len(moves) <= 4, True)

print("--- ตรวจความถูกต้องของข้อมูล ---")
good = make_bill()
good["paid"] = {"A": 39000}
check("TC24", "บิลที่ถูกต้อง ไม่มี error", validate_bill(good), [])

bad_name = make_bill()
bad_name["items"].append(("Fries", 5000, ["A", "Z"]))
check("TC25", "รายการที่มีคนที่ไม่รู้จัก (Z) ต้องแจ้ง error",
      len(validate_bill(bad_name)), 1)

bad_paid = make_bill()
bad_paid["paid"] = {"A": 1000}
check("TC26", "ยอดที่จ่ายไม่ตรงยอดบิล ต้องแจ้ง error",
      len(validate_bill(bad_paid)), 1)

alone = new_bill()
alone["people"] = ["A"]
alone["items"] = [("Pizza", 30000, ["A"])]
check("TC27", "มีคนน้อยกว่า 2 คน ต้องแจ้ง error", len(validate_bill(alone)) >= 1, True)

print("--- ไฟล์ ---")
TMP = "_test_bill_tmp.txt"
try:
    saved = make_bill(10, 7)
    saved["people"][2] = "นนท์"                       # ชื่อภาษาไทย
    saved["items"][0] = ("Pizza", 30000, ["A", "B", "นนท์"])
    saved["paid"] = {"A": 45903}
    save_bill(saved, TMP)
    check("TC28", "บันทึกแล้วโหลดกลับมา ได้ข้อมูลเดิมครบ (รวมชื่อภาษาไทย)",
          load_bill(TMP), saved)

    with open(TMP, "w", encoding="utf-8") as f:
        f.write("PERSON,A\nITEM,Pizza\n")             # ITEM ขาดข้อมูล
    check("TC29", "ไฟล์รูปแบบผิด ต้องเกิด ValueError", raises(ValueError, load_bill, TMP), True)
finally:
    if os.path.exists(TMP):
        os.remove(TMP)
check("TC30", "ไฟล์ที่ไม่มีอยู่ ต้องเกิด FileNotFoundError",
      raises(FileNotFoundError, load_bill, "no_such_file.txt"), True)

print("--- รายงานสรุป ---")
report_bill = make_bill(10, 7)
report_bill["paid"] = {"A": 45903}
report = format_report(report_bill)
check("TC31", "รายงานแสดงยอดรวม 459.03 และการโอน B -> A", ("459.03" in report) and ("B -> A" in report), True)

print()
print(f"ผ่าน {sum(results)} / {len(results)} ข้อ")
raise SystemExit(0 if all(results) else 1)
