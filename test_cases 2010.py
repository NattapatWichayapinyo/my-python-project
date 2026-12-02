"""ชุดทดสอบ Bill Splitter  วิธีรัน: python test_cases.py"""
import os
from bill_splitter import (new_bill, parse_sharers, calc_shares, settle,
                           check_bill, save_bill, load_bill)

results = []


def check(case_id, description, condition):
    results.append(condition)
    print(case_id, "PASS" if condition else "FAIL", description)


bill = new_bill()
bill["people"] = ["A", "B", "C"]
bill["items"] = [("Pizza", 300.0, ["A", "B", "C"]), ("Beer", 90.0, ["A"])]
people = bill["people"]

check("TC01", "all = ทุกคน", parse_sharers("all", people) == people)
check("TC02", "ตัดช่องว่างและชื่อซ้ำ", parse_sharers(" A , B ,A", people) == ["A", "B"])
check("TC03", "ชื่อที่ไม่รู้จัก", parse_sharers("A, Z", people) == [])
check("TC04", "ไม่พิมพ์ชื่อ", parse_sharers("  ", people) == [])
check("TC05", "ยอดแต่ละคน", calc_shares(bill) == {"A": 190, "B": 100, "C": 100})

with_fees = dict(bill, service=10, vat=7)
check("TC06", "ค่าบริการ 10% + VAT 7%", round(sum(calc_shares(with_fees).values()), 2) == 459.03)

check("TC07", "A จ่ายคนเดียว",
      settle({"A": 200, "B": -100, "C": -100}) == [("B", "A", 100), ("C", "A", 100)])
check("TC08", "หลายคนจ่าย",
      settle({"A": 110, "B": -10, "C": -100}) == [("C", "A", 100), ("B", "A", 10)])
check("TC09", "ไม่ต้องโอน", settle({"A": 0, "B": 0}) == [])
check("TC10", "ไม่มีข้อมูล", settle({}) == [])

check("TC11", "ยังไม่ระบุคนจ่าย", check_bill(bill) != "")
bill["paid"] = {"A": 390.0}
check("TC12", "บิลถูกต้อง", check_bill(bill) == "")
check("TC13", "มีชื่อไม่รู้จักในรายการ",
      check_bill(dict(bill, items=[("Fries", 50.0, ["Z"])])) != "")

TEMP = "_temp_bill.txt"
save_bill(bill, TEMP)
check("TC14", "บันทึกแล้วโหลดได้ข้อมูลเดิม", load_bill(TEMP) == (bill, []))
with open(TEMP, "w") as f:
    f.write("PERSON,A\n\nITEM,Pizza\nVAT,abc\n")
loaded, bad_lines = load_bill(TEMP)
check("TC15", "ข้ามบรรทัดที่ผิด",
      loaded["people"] == ["A"] and bad_lines == ["ITEM,Pizza", "VAT,abc"])
os.remove(TEMP)

print(f"ผ่าน {sum(results)} / {len(results)} ข้อ")
