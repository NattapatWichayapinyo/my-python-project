"""
Bill Splitter - โปรแกรมหารบิลกลุ่มเพื่อน
CSS 111 Project
ผู้จัดทำ: ณัฐภัทร วิชยภิญโญ  รหัสนักศึกษา: 69090500435
ทำอะไรได้:
  - ใส่รายการอาหารแต่ละอย่าง พร้อมบอกว่าใครหารกันบ้าง
  - คิดค่าบริการ (service charge) และ VAT
  - บอกว่าแต่ละคนต้องจ่ายเท่าไร
  - บอกว่า "ใครต้องโอนให้ใคร เท่าไร" (โอนไม่เกิน จำนวนคนที่ยังค้าง - 1 ครั้ง)
  - บันทึก / โหลดบิลจากไฟล์

หมายเหตุ: เงินทั้งหมดในโปรแกรมเก็บเป็น "สตางค์" (จำนวนเต็ม)
เช่น 120.50 บาท = 12050 เพื่อไม่ให้เกิดปัญหาทศนิยมคลาดเคลื่อน

โครงสร้างข้อมูลของบิล (dict):
  bill = {
      "people":  ["Nina", "Anan"],                      # list ของชื่อคน
      "items":   [("Pizza", 35000, ["Nina", "Anan"])],  # list ของ tuple (ชื่อ, ราคาสตางค์, คนที่หาร)
      "service": 10.0,                                  # ค่าบริการ %
      "vat":     7.0,                                   # VAT %
      "paid":    {"Nina": 45903},                       # ใครจ่ายไปกี่สตางค์
  }
"""

import math


# ======================================================================
# 1) ฟังก์ชันเกี่ยวกับตัวเงินและสตริง  (Lab 4 Strings, Lab 7 Functions)
# ======================================================================

def parse_money(text):
    """แปลงข้อความ (บาท) เป็นสตางค์ เช่น '120.50' -> 12050
    ถ้าไม่ใช่ตัวเลข หรือติดลบ จะ raise ValueError"""
    value = float(text.strip().replace(",", ""))
    if not math.isfinite(value) or value < 0:
        raise ValueError("จำนวนเงินต้องเป็นตัวเลขที่ไม่ติดลบ")
    return round(value * 100)


def fmt(satang):
    """แปลงสตางค์เป็นข้อความสวย ๆ เช่น 123456 -> '1,234.56'"""
    return f"{satang / 100:,.2f}"


def is_valid_name(text):
    """ชื่อคน/ชื่อรายการ: ห้ามว่าง และห้ามมี , หรือ ; (เพราะใช้เป็นตัวคั่นในไฟล์)"""
    return text != "" and "," not in text and ";" not in text


# ======================================================================
# 2) ส่วนคำนวณ  (Lab 7 Functions, Lab 8 Dict / Tuple)
# ======================================================================

def item_shares(price, sharers):
    """แบ่งราคาของ 1 รายการให้คนที่หารกัน โดยเศษสตางค์ไม่หาย
    เช่น 10000 สตางค์ หาร 3 คน -> {'A': 3334, 'B': 3333, 'C': 3333}"""
    if not sharers:
        raise ValueError("ต้องมีคนหารอย่างน้อย 1 คน")
    base, extra = divmod(price, len(sharers))
    shares = {}
    for i, who in enumerate(sharers):
        shares[who] = base + (1 if i < extra else 0)
    return shares


def add_fees(amount, service_pct, vat_pct):
    """บวกค่าบริการ แล้วบวก VAT จากยอดที่รวมค่าบริการแล้ว (วิธีที่ร้านอาหารส่วนใหญ่ใช้)
    เช่น 390.00 บาท, service 10%, VAT 7% -> 459.03 บาท"""
    after_service = amount * (100 + service_pct) / 100
    return round(after_service * (100 + vat_pct) / 100)


def calc_shares(bill):
    """คืนค่า (shares, subtotal, total)
       shares   = dict ชื่อ -> สตางค์ที่คนนั้นต้องจ่าย (รวมค่าบริการ + VAT แล้ว)
       subtotal = ยอดอาหารก่อนบวกค่าบริการ/VAT
       total    = ยอดทั้งบิล
    ผลรวมของ shares เท่ากับ total พอดีเสมอ"""
    # 1) รวมยอดอาหารของแต่ละคน
    raw = {p: 0 for p in bill["people"]}
    for name, price, sharers in bill["items"]:
        for who, amt in item_shares(price, sharers).items():
            raw[who] += amt
    subtotal = sum(raw.values())
    total = add_fees(subtotal, bill["service"], bill["vat"])
    if subtotal == 0:
        return raw, 0, 0

    # 2) ปรับสัดส่วนให้รวมค่าบริการ + VAT (ใช้จำนวนเต็มล้วน ๆ)
    shares = {p: raw[p] * total // subtotal for p in raw}
    remainder = {p: raw[p] * total % subtotal for p in raw}

    # 3) แจกสตางค์ที่เหลือจากการปัดเศษ ให้คนที่เศษเยอะที่สุดก่อน
    left = total - sum(shares.values())
    for p in sorted(raw, key=lambda p: remainder[p], reverse=True)[:left]:
        shares[p] += 1
    return shares, subtotal, total


def make_balances(shares, paid):
    """balance = ที่จ่ายไป - ที่ต้องจ่าย
       บวก = ควรได้เงินคืน, ลบ = ต้องโอนให้คนอื่น"""
    names = set(shares) | set(paid)          # set union (Lab 8)
    return {n: paid.get(n, 0) - shares.get(n, 0) for n in sorted(names)}


# ======================================================================
# 3) Recursion: หาว่าใครโอนให้ใคร  (Lab 9)
# ======================================================================

def settle(balances):
    """คืน list ของ (ลูกหนี้, เจ้าหนี้, สตางค์) ที่ทำให้ทุกคนหมดยอดค้าง

    วิธีคิด (greedy + recursion):
      - base case : ไม่มีใครมียอดค้างแล้ว -> ไม่ต้องโอนอะไร
      - recursive : ให้ลูกหนี้ที่ค้างมากสุด โอนให้เจ้าหนี้ที่ควรได้มากสุด
                    (โอนเท่ากับค่าที่น้อยกว่าของทั้งคู่) อย่างน้อย 1 คนจะยอดเป็น 0
                    แล้วเรียก settle ซ้ำกับยอดที่เหลือ
      - ทุกรอบมีคนยอดค้างลดลง จึงจบแน่นอน และโอนไม่เกิน (จำนวนคนที่ค้าง - 1) ครั้ง
    """
    balances = {n: b for n, b in balances.items() if b != 0}
    if not balances:                                    # base case
        return []

    debtor = min(balances, key=balances.get)            # ติดลบมากสุด
    creditor = max(balances, key=balances.get)          # บวกมากสุด
    if balances[debtor] >= 0 or balances[creditor] <= 0:
        raise ValueError("ยอดรวมของทุกคนต้องเป็น 0 (ยอดที่จ่ายไม่ตรงกับยอดบิล)")

    amount = min(-balances[debtor], balances[creditor])
    remaining = dict(balances)
    remaining[debtor] += amount
    remaining[creditor] -= amount
    return [(debtor, creditor, amount)] + settle(remaining)   # recursive case


# ======================================================================
# 4) ตรวจความถูกต้องของข้อมูล  (Lab 6 Lists, Lab 8 Sets)
# ======================================================================

def check_items(bill):
    """ตรวจคนและรายการอาหาร คืน list ข้อความ error (ว่าง = ไม่มีปัญหา)"""
    errors = []
    people = bill["people"]
    if len(people) != len(set(people)):
        errors.append("มีชื่อคนซ้ำกัน")
    if len(people) < 2:
        errors.append("ต้องมีคนอย่างน้อย 2 คน")
    if not bill["items"]:
        errors.append("ยังไม่มีรายการอาหาร")
    for name, price, sharers in bill["items"]:
        if price <= 0:
            errors.append(f"{name}: ราคาต้องมากกว่า 0")
        if not sharers:
            errors.append(f"{name}: ไม่มีคนหาร")
            continue
        unknown = set(sharers) - set(people)             # set difference
        if unknown:
            errors.append(f"{name}: ไม่รู้จัก {', '.join(sorted(unknown))}")
        if len(set(sharers)) != len(sharers):
            errors.append(f"{name}: มีชื่อคนหารซ้ำ")
    return errors


def validate_bill(bill):
    """ตรวจบิลทั้งใบก่อนสรุป (รวมเรื่องคนจ่ายเงิน) คืน list ข้อความ error"""
    errors = check_items(bill)
    if errors:
        return errors
    total = calc_shares(bill)[2]
    paid = bill["paid"]
    if not paid:
        errors.append("ยังไม่ได้ระบุว่าใครจ่ายเงิน (เมนู 4)")
        return errors
    unknown = set(paid) - set(bill["people"])
    if unknown:
        errors.append(f"คนจ่ายเงินที่ไม่รู้จัก: {', '.join(sorted(unknown))}")
    if any(v < 0 for v in paid.values()):
        errors.append("ยอดที่จ่ายไปติดลบไม่ได้")
    if sum(paid.values()) != total:
        errors.append(f"ยอดที่จ่ายไป {fmt(sum(paid.values()))} ไม่เท่ากับยอดบิล "
                      f"{fmt(total)} (ตั้งผู้จ่ายเงินใหม่ที่เมนู 4)")
    return errors


# ======================================================================
# 5) ไฟล์: บันทึก / โหลดบิล  (Lab 5 Files)
# ======================================================================
# รูปแบบไฟล์ (บรรทัดละ 1 ข้อมูล คั่นด้วย , ; ใช้ # เป็นคอมเมนต์):
#   PERSON,Nina
#   SERVICE,10.0
#   VAT,7.0
#   ITEM,Pizza,35000,Nina;Anan
#   PAID,Nina,45903

def new_bill():
    """สร้างบิลเปล่า"""
    return {"people": [], "items": [], "service": 0.0, "vat": 0.0, "paid": {}}


def save_bill(bill, path):
    with open(path, "w", encoding="utf-8") as f:
        f.write("# Bill Splitter data file\n")
        for p in bill["people"]:
            f.write(f"PERSON,{p}\n")
        f.write(f"SERVICE,{bill['service']}\n")
        f.write(f"VAT,{bill['vat']}\n")
        for name, price, sharers in bill["items"]:
            f.write(f"ITEM,{name},{price},{';'.join(sharers)}\n")
        for who, amount in bill["paid"].items():
            f.write(f"PAID,{who},{amount}\n")


def load_bill(path):
    """อ่านบิลจากไฟล์ ถ้าไฟล์ไม่มี -> FileNotFoundError, ถ้ารูปแบบผิด -> ValueError"""
    bill = new_bill()
    with open(path, encoding="utf-8") as f:
        for line_no, line in enumerate(f, start=1):
            line = line.strip()
            if line == "" or line.startswith("#"):
                continue
            parts = line.split(",")
            try:
                kind = parts[0]
                if kind == "PERSON":
                    bill["people"].append(parts[1])
                elif kind == "SERVICE":
                    bill["service"] = float(parts[1])
                elif kind == "VAT":
                    bill["vat"] = float(parts[1])
                elif kind == "ITEM":
                    bill["items"].append((parts[1], int(parts[2]), parts[3].split(";")))
                elif kind == "PAID":
                    bill["paid"][parts[1]] = int(parts[2])
                else:
                    raise ValueError("unknown record")
            except (IndexError, ValueError):
                raise ValueError(f"ไฟล์ผิดรูปแบบที่บรรทัด {line_no}: {line}")
    return bill


# ======================================================================
# 6) รายงานสรุป  (Lab 4 f-string formatting)
# ======================================================================

def format_report(bill):
    """สร้างข้อความสรุปบิล (ต้องผ่าน validate_bill ก่อน)"""
    shares, subtotal, total = calc_shares(bill)
    service_amt = round(subtotal * bill["service"] / 100)
    vat_amt = total - subtotal - service_amt

    lines = ["=" * 46, "สรุปบิล", "=" * 46]
    for name, price, sharers in bill["items"]:
        lines.append(f"{name:<16}{fmt(price):>10}   หาร: {', '.join(sharers)}")
    lines.append("-" * 46)
    lines.append(f"{'รวมค่าอาหาร':<16}{fmt(subtotal):>10}")
    lines.append(f"{'ค่าบริการ ' + format(bill['service'], 'g') + '%':<16}{fmt(service_amt):>10}")
    lines.append(f"{'VAT ' + format(bill['vat'], 'g') + '%':<16}{fmt(vat_amt):>10}")
    lines.append(f"{'ยอดรวมทั้งบิล':<16}{fmt(total):>10}")
    lines.append("-" * 46)
    lines.append("แต่ละคนต้องจ่าย")
    for who in sorted(shares):
        lines.append(f"  {who:<14}{fmt(shares[who]):>10}")
    lines.append("-" * 46)
    lines.append("ใครโอนให้ใคร")
    transfers = settle(make_balances(shares, bill["paid"]))
    if not transfers:
        lines.append("  ไม่ต้องโอนกัน")
    for debtor, creditor, amount in transfers:
        lines.append(f"  {debtor} -> {creditor}   {fmt(amount)} บาท")
    return "\n".join(lines)


# ======================================================================
# 7) เมนูโต้ตอบกับผู้ใช้
# ======================================================================

MENU = """
===== Bill Splitter =====
1) เพิ่มคน
2) เพิ่มรายการอาหาร
3) ตั้งค่าบริการ / VAT
4) ระบุว่าใครจ่ายเงินไปแล้ว
5) ดูสรุป + ใครโอนให้ใคร
6) บันทึกลงไฟล์
7) โหลดจากไฟล์
0) ออก"""


def menu_add_person(bill):
    name = input("ชื่อ: ").strip()
    if not is_valid_name(name):
        print("ชื่อต้องไม่ว่าง และห้ามมี , หรือ ;")
    elif name in bill["people"]:
        print("มีชื่อนี้อยู่แล้ว")
    else:
        bill["people"].append(name)
        print(f"เพิ่ม {name} แล้ว (ตอนนี้ {len(bill['people'])} คน)")


def menu_add_item(bill):
    if not bill["people"]:
        print("เพิ่มคนก่อน (เมนู 1)")
        return
    name = input("ชื่อรายการ: ").strip()
    if not is_valid_name(name):
        print("ชื่อรายการต้องไม่ว่าง และห้ามมี , หรือ ;")
        return
    try:
        price = parse_money(input("ราคา (บาท): "))
    except ValueError:
        print("ราคาไม่ถูกต้อง")
        return
    if price == 0:
        print("ราคาต้องมากกว่า 0")
        return

    print("ใครหารรายการนี้? พิมพ์ชื่อคั่นด้วย , หรือพิมพ์ all = ทุกคน")
    text = input("> ").strip()
    if text.lower() == "all":
        sharers = list(bill["people"])
    else:
        sharers = []
        for s in text.split(","):
            s = s.strip()
            if s != "" and s not in sharers:
                sharers.append(s)
    unknown = set(sharers) - set(bill["people"])
    if not sharers:
        print("ต้องระบุอย่างน้อย 1 คน")
    elif unknown:
        print("ไม่รู้จัก: " + ", ".join(sorted(unknown)))
    else:
        bill["items"].append((name, price, sharers))
        print(f"เพิ่ม {name} {fmt(price)} บาท หาร {len(sharers)} คน")


def menu_set_fees(bill):
    try:
        service = float(input("ค่าบริการ (%) เช่น 10: "))
        vat = float(input("VAT (%) เช่น 7: "))
    except ValueError:
        print("ต้องเป็นตัวเลข")
        return
    if not (math.isfinite(service) and math.isfinite(vat)) or service < 0 or vat < 0:
        print("ต้องเป็นตัวเลขที่ไม่ติดลบ")
        return
    bill["service"], bill["vat"] = service, vat
    print("ตั้งค่าแล้ว")


def menu_set_paid(bill):
    problems = check_items(bill)
    if problems:
        print("ยังตั้งคนจ่ายเงินไม่ได้:")
        for p in problems:
            print("  -", p)
        return
    total = calc_shares(bill)[2]
    print(f"ยอดบิลทั้งหมด {fmt(total)} บาท")
    print("ใครจ่ายไปบ้าง? (เว้นชื่อว่าง = เสร็จ, พิมพ์ all ตรงจำนวนเงิน = จ่ายทั้งบิล)")
    paid = {}
    while True:
        who = input("ชื่อคนจ่าย: ").strip()
        if who == "":
            break
        if who not in bill["people"]:
            print("ไม่มีชื่อนี้")
            continue
        text = input("จ่ายไปกี่บาท: ").strip()
        if text.lower() == "all":
            paid[who] = total
        else:
            try:
                paid[who] = parse_money(text)
            except ValueError:
                print("จำนวนเงินไม่ถูกต้อง")
    if paid:
        bill["paid"] = paid
        print("บันทึกคนจ่ายเงินแล้ว")


def menu_show(bill):
    errors = validate_bill(bill)
    if errors:
        print("ยังสรุปไม่ได้:")
        for e in errors:
            print("  -", e)
    else:
        print(format_report(bill))


def menu_save(bill):
    path = input("ชื่อไฟล์ (Enter = bill.txt): ").strip() or "bill.txt"
    try:
        save_bill(bill, path)
        print("บันทึกแล้ว:", path)
    except OSError as e:
        print("บันทึกไม่ได้:", e)


def menu_load(bill):
    """คืน bill ที่โหลดได้ (ถ้าโหลดไม่สำเร็จ คืน bill เดิม)"""
    path = input("ชื่อไฟล์ (Enter = bill.txt): ").strip() or "bill.txt"
    try:
        loaded = load_bill(path)
    except FileNotFoundError:
        print("ไม่พบไฟล์", path)
        return bill
    except ValueError as e:
        print(e)
        return bill
    print("โหลดแล้ว:", path)
    return loaded


def main():
    bill = new_bill()
    while True:
        print(MENU)
        choice = input("เลือกเมนู: ").strip()
        if choice == "1":
            menu_add_person(bill)
        elif choice == "2":
            menu_add_item(bill)
        elif choice == "3":
            menu_set_fees(bill)
        elif choice == "4":
            menu_set_paid(bill)
        elif choice == "5":
            menu_show(bill)
        elif choice == "6":
            menu_save(bill)
        elif choice == "7":
            bill = menu_load(bill)
        elif choice == "0":
            print("ขอบคุณที่ใช้งาน")
            break
        else:
            print("เลือก 0-7 เท่านั้น")


if __name__ == "__main__":
    main()
