"""Bill Splitter - โปรแกรมหารบิลกลุ่มเพื่อน (CSS 111)
ผู้จัดทำ: ณัฐภัทร วิชยภิญโญ   รหัสนักศึกษา: 69090500435"""


def new_bill():
    # items เก็บ tuple (ชื่อรายการ, ราคา, คนที่หาร) / paid เก็บ ชื่อ -> เงินที่จ่าย
    return {"people": [], "items": [], "service": 0.0, "vat": 0.0, "paid": {}}


def to_number(text):
    """แปลงเป็นตัวเลข ถ้าแปลงไม่ได้คืน -1"""
    try:
        return float(text)
    except ValueError:
        return -1


def parse_sharers(text, people):
    """แปลง 'A, B' หรือ 'all' เป็น list ถ้ามีชื่อผิดคืน list ว่าง"""
    if text.strip().lower() == "all":
        return people.copy()
    sharers = []
    for name in text.split(","):
        name = name.strip()
        if name not in people:
            return []
        if name not in sharers:
            sharers.append(name)
    return sharers


def calc_shares(bill):
    """คืน dict ชื่อ -> เงินที่ต้องจ่าย รวมค่าบริการและ VAT"""
    shares = {}
    for person in bill["people"]:
        shares[person] = 0
    for name, price, sharers in bill["items"]:
        for person in sharers:
            shares[person] += price / len(sharers)
    for person in shares:
        shares[person] *= (1 + bill["service"] / 100) * (1 + bill["vat"] / 100)
    return shares


def settle(balances):
    """recursion หาว่าใครโอนให้ใคร (บวก = รอรับเงิน, ลบ = ต้องโอน)"""
    if not balances:
        return []
    debtor = min(balances, key=balances.get)
    creditor = max(balances, key=balances.get)
    if balances[debtor] > -0.005 or balances[creditor] < 0.005:    # base case
        return []
    amount = min(-balances[debtor], balances[creditor])
    rest = balances.copy()
    rest[debtor] += amount
    rest[creditor] -= amount
    return [(debtor, creditor, amount)] + settle(rest)


def check_bill(bill, check_paid=True):
    """คืนข้อความปัญหา ถ้าบิลถูกต้องคืนข้อความว่าง"""
    people = set(bill["people"])
    if len(people) < 2 or not bill["items"]:
        return "ต้องมีคนอย่างน้อย 2 คน และมีรายการอาหาร"
    for name, price, sharers in bill["items"]:
        if not set(sharers) <= people:
            return f"รายการ {name} มีชื่อที่ไม่รู้จัก"
    if check_paid:
        difference = sum(bill["paid"].values()) - sum(calc_shares(bill).values())
        if not set(bill["paid"]) <= people or abs(difference) > 0.01:
            return "ยอดคนจ่ายไม่ถูกต้อง (ตั้งที่เมนู 5)"
    return ""


def save_bill(bill, filename):
    with open(filename, "w") as f:
        for person in bill["people"]:
            f.write(f"PERSON,{person}\n")
        f.write(f"SERVICE,{bill['service']}\nVAT,{bill['vat']}\n")
        for name, price, sharers in bill["items"]:
            f.write(f"ITEM,{name},{price:.2f},{';'.join(sharers)}\n")
        for person, amount in bill["paid"].items():
            f.write(f"PAID,{person},{amount:.2f}\n")


def load_bill(filename):
    """คืน (บิล, list บรรทัดที่ผิดรูปแบบ)"""
    bill = new_bill()
    bad_lines = []
    with open(filename) as f:
        for line in f:
            parts = line.strip().split(",")
            kind, size = parts[0], len(parts)
            try:
                if kind == "PERSON" and size == 2:
                    bill["people"].append(parts[1])
                elif kind in ("SERVICE", "VAT") and size == 2:
                    bill[kind.lower()] = float(parts[1])
                elif kind == "ITEM" and size == 4:
                    bill["items"].append((parts[1], float(parts[2]), parts[3].split(";")))
                elif kind == "PAID" and size == 3:
                    bill["paid"][parts[1]] = float(parts[2])
                elif line.strip():
                    bad_lines.append(line.strip())
            except ValueError:
                bad_lines.append(line.strip())
    return bill, bad_lines


def ask_name(prompt):
    """รับชื่อ ถ้าว่างหรือมี , ; คืนข้อความว่าง"""
    name = input(prompt).strip()
    if "," in name or ";" in name:
        return ""
    return name


def add_item(bill):
    name = ask_name("ชื่อรายการ: ")
    price = to_number(input("ราคา: "))
    sharers = parse_sharers(input("ใครหาร (คั่นด้วย , หรือ all): "), bill["people"])
    if name and 0 < price < 1000000 and sharers:
        bill["items"].append((name, price, sharers))
        bill["paid"] = {}                       # ยอดเปลี่ยน ต้องระบุคนจ่ายใหม่
        print("เพิ่มแล้ว")
    else:
        print("ข้อมูลไม่ถูกต้อง")


def set_fees(bill):
    service = to_number(input("ค่าบริการ %: "))
    vat = to_number(input("VAT %: "))
    if 0 <= service <= 100 and 0 <= vat <= 100:
        bill.update(service=service, vat=vat, paid={})
        print("ตั้งค่าแล้ว")
    else:
        print("ต้องเป็นตัวเลข 0 ถึง 100")


def set_paid(bill):
    problem = check_bill(bill, check_paid=False)
    if problem:
        print(problem)
        return
    total = sum(calc_shares(bill).values())
    print(f"ยอดบิล {total:,.2f} บาท (เว้นชื่อว่าง = เสร็จ)")
    paid = {}
    while True:
        person = input("ชื่อคนจ่าย: ").strip()
        if not person:
            break
        text = input("จำนวนเงิน (all = ทั้งบิล): ").strip().lower()
        amount = total if text == "all" else to_number(text)
        if person in bill["people"] and 0 < amount < 1000000:
            paid[person] = amount
        else:
            print("ข้อมูลไม่ถูกต้อง")
    if paid:
        bill["paid"] = paid


def show_summary(bill):
    problem = check_bill(bill)
    if problem:
        print(problem)
        return
    shares = calc_shares(bill)
    print("----- สรุปบิล -----")
    for name, price, sharers in bill["items"]:
        print(f"{name:<12}{price:>10,.2f}  หาร: {', '.join(sharers)}")
    print(f"ยอดรวม (ค่าบริการ {bill['service']}%, VAT {bill['vat']}%): {sum(shares.values()):,.2f}")
    print("----- แต่ละคนต้องจ่าย -----")
    balances = {}
    for person, share in shares.items():
        print(f"{person:<12}{share:>10,.2f}")
        balances[person] = bill["paid"].get(person, 0) - share
    print("----- ใครโอนให้ใคร -----")
    transfers = settle(balances)
    if not transfers:
        print("ไม่ต้องโอนกัน")
    for debtor, creditor, amount in transfers:
        print(f"{debtor} -> {creditor}  {amount:,.2f} บาท")


def main():
    bill = new_bill()
    while True:
        print("\n1)เพิ่มคน  2)เพิ่มรายการ  3)ลบรายการล่าสุด  4)ค่าบริการ/VAT")
        print("5)คนจ่าย  6)สรุป  7)บันทึก  8)โหลด  0)ออก")
        choice = input("เลือกเมนู: ").strip()
        if choice == "1":
            name = ask_name("ชื่อ: ")
            if name and name not in bill["people"]:
                bill["people"].append(name)
                print("เพิ่มแล้ว")
            else:
                print("ชื่อไม่ถูกต้องหรือซ้ำ")
        elif choice == "2":
            add_item(bill)
        elif choice == "3" and bill["items"]:
            print("ลบ", bill["items"].pop()[0])
            bill["paid"] = {}
        elif choice == "4":
            set_fees(bill)
        elif choice == "5":
            set_paid(bill)
        elif choice == "6":
            show_summary(bill)
        elif choice in ("7", "8"):
            filename = input("ชื่อไฟล์ (Enter = bill.txt): ").strip() or "bill.txt"
            if choice == "7":
                save_bill(bill, filename)
                print("บันทึกแล้ว")
                continue
            try:
                bill, bad_lines = load_bill(filename)
                print("โหลดแล้ว บรรทัดที่ข้าม:", bad_lines)
            except FileNotFoundError:
                print("ไม่พบไฟล์")
        elif choice == "0":
            break
        else:
            print("ทำรายการไม่ได้")


if __name__ == "__main__":
    main()
