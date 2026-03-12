
import customtkinter as ctk
import datetime
import os
import shutil
import json
import random
import platform
import hashlib
from functools import partial
from tkinter import filedialog, messagebox, simpledialog
import datetime
import os
from collections import defaultdict 
from tkcalendar import Calendar
# สำหรับ OverviewFrame (ถ้าจะใช้)

# --- ตรวจสอบไลบรารีรูปภาพ ---
try:
    from PIL import Image, ImageOps, ImageDraw, ImageTk
    PIL_MISSING = False
except ImportError:
    PIL_MISSING = True
    print("⚠️ ไม่พบไลบรารี Pillow (PIL) รูปภาพจะไม่แสดง (ใช้ Emoji แทน)")

# --- ตรวจสอบไลบรารี PDF ---
try:
    from reportlab.pdfgen import canvas
    from reportlab.pdfbase import pdfmetrics
    from reportlab.pdfbase.ttfonts import TTFont
    from reportlab.lib.pagesizes import A4
    REPORTLAB_MISSING = False
except ImportError:
    REPORTLAB_MISSING = True
    print("⚠️ ไม่พบไลบรารี reportlab ฟีเจอร์ PDF จะใช้งานไม่ได้")

# =========================================================
# 1. Config & Global Variables
# =========================================================
DATABASE_FILE = "shop_data.jso"
RECEIPT_DIR = "receipts"
SLIP_DIR = os.path.join(RECEIPT_DIR, "slips")
MENU_PIC_DIR = "menu_images"
PROFILE_PIC_DIR = "profile_pics"

for d in [RECEIPT_DIR, SLIP_DIR, MENU_PIC_DIR, PROFILE_PIC_DIR]:
    os.makedirs(d, exist_ok=True)

COLOR_ACCENT_ORANGE = "#FFA500"
COLOR_ACCENT_YELLOW = "#FFC107"
COLOR_BACKGROUND_DARK = "#2B2B2B"
COLOR_CARD_DARK = "#333333"
COLOR_CARD_BG = "#404040"
COLOR_BORDER_DARK = "#555555"
COLOR_BUTTON_SECONDARY = "#555555"
COLOR_ERROR = "#E91E63"
COLOR_SUCCESS = "#2ecc71"
COLOR_INFO = "#3498db"

SHOP_INFO = {
    "name": "ร้านน้ำเต้าหู้ - ปาท่องโก๋",
    "branch": "สาขาขอนแก่น (ถ.มิตรภาพ)",
    "tel": "043-123-456",
    "address": "123 ถ.มิตรภาพ ต.ในเมือง อ.เมือง จ.ขอนแก่น 40000"
}

TOPPING_OPTIONS = [
    {"name": "ลูกเดือย", "price": 5},
    {"name": "ถั่วแดง", "price": 5},
    {"name": "วุ้น", "price": 5},
    {"name": "เม็ดแมงลัก", "price": 5},
    {"name": "แปะก๊วย", "price": 10},
    {"name": "โก๋กรอบ", "price": 5} 
]

SWEETNESS_OPTIONS = ["หวานปกติ", "หวานน้อย", "ไม่หวาน", "หวาน 100%"]

USERS = {
    "admin": {
        "password": "123", 
        "security_q": "ชื่อเล่น", 
        "security_a": "admin", 
        "role": "admin",
        "phone": "000-000-0000",
        "address": "Admin Office"
    }
}

MENU = {
    "น้ำเต้าหู้": [
        {"id": 1, "name": "น้ำเต้าหู้ร้อน", "price": 15, "stock": 50, "image": None, "tags": ["best"]},
        {"id": 2, "name": "น้ำเต้าหู้เย็น", "price": 20, "stock": 50, "image": None, "tags": []},
    ],
    "ปาท่องโก๋": [
        {"id": 10, "name": "ปาท่องโก๋ (ชุดเล็ก)", "price": 20, "stock": 30, "image": None, "tags": ["best", "rec"]},
    ],
    "เครื่องดื่ม": [
        {"id": 20, "name": "ชาไทยเย็น", "price": 25, "stock": 50, "image": None, "tags": ["rec"]},
        {"id": 21, "name": "กาแฟโบราณ", "price": 25, "stock": 50, "image": None, "tags": []},
        {"id": 22, "name": "ชามะนาว", "price": 30, "stock": 50, "image": None, "tags": []},
    ]
}

# =========================================================
# 2. Helpers
# =========================================================
def hash_password(password):
    return hashlib.sha256(password.encode()).hexdigest()

def get_item_by_id(item_id):
    for cat in MENU.values():
        for item in cat:
            if item["id"] == item_id: return item
    return None

def create_circular_mask(pil_img, size):
    if PIL_MISSING: return None
    pil_img = ImageOps.fit(pil_img, (size, size), Image.Resampling.LANCZOS)
    mask = Image.new("L", (size, size), 0)
    draw = ImageDraw.Draw(mask)
    draw.ellipse((0, 0, size, size), fill=255)
    pil_img.putalpha(mask)
    return pil_img

def generate_receipt_text_for_print(data):
    WIDTH = 42
    lines = []
    def center(txt): return f"{txt:^{WIDTH}}"
    def pair(left, right):
        space = WIDTH - len(left) - len(right)
        if space < 1: space = 1
        return left + (" " * space) + right
    def line_dash(): return "-" * WIDTH
    def line_double(): return "=" * WIDTH

    lines.append(center(SHOP_INFO["name"]))
    lines.append(center(SHOP_INFO["branch"]))
    lines.append(center(f"Tel: {SHOP_INFO['tel']}"))
    lines.append(line_double())
    lines.append(center("ใบเสร็จรับเงิน / RECEIPT"))
    lines.append(line_dash())
    
    lines.append(f"Order No : {data['doc_id']}")
    lines.append(pair(f"Date: {data['date_short']}", f"Time: {data['time_short']}"))
    lines.append(pair("Cashier:", str(data.get('customer', 'Staff'))))
    lines.append(line_double())

    for item in data['items']:
        lines.append(item['name'])
        if item.get('options'):
            lines.append(f"   ({item['options']})")
        
        qty_price = f"   {item['qty']} x {item['price']:,.2f}"
        total_str = f"{item['total']:,.2f}"
        lines.append(pair(qty_price, total_str))
    
    lines.append(line_dash())
    lines.append(pair("Subtotal", f"{data['subtotal']:,.2f}"))
    lines.append(pair("VAT 7%", f"{data['vat']:,.2f}"))
    lines.append(line_double())
    lines.append(pair("TOTAL", f"{data['grand_total']:,.2f}"))
    lines.append(line_double())

    pay_method = data.get('payment_method', 'CASH')
    if pay_method == "CASH":
        lines.append(pair("CASH", f"{data.get('cash', 0):,.2f}"))
        lines.append(pair("CHANGE", f"{data.get('change', 0):,.2f}"))
    elif pay_method == "QR":
        lines.append(center("** PAID BY QR PROMPTPAY **"))
        if data.get('slip_image'):
            lines.append(center("(Slip Attached)"))

    lines.append(line_dash())
    lines.append(center("Thank you for your support!"))
    lines.append("\n\n") 
    return "\n".join(lines)

def generate_pdf(data, filename):
    if REPORTLAB_MISSING:
        messagebox.showerror("Error", "ไม่พบไลบรารี reportlab")
        return False
    
    try:
        font_name = "Helvetica" 
        thai_font_path = "C:/Windows/Fonts/tahoma.ttf" 
        
        if os.path.exists(thai_font_path):
            try:
                pdfmetrics.registerFont(TTFont('ThaiFont', thai_font_path))
                font_name = 'ThaiFont'
            except:
                pass
        
        c = canvas.Canvas(filename, pagesize=A4)
        width, height = A4
        margin = 50
        
        y = height - 50
        c.setFont(font_name, 22)
        c.drawCentredString(width/2, y, SHOP_INFO["name"])
        y -= 50
        c.setFont(font_name, 12)
        c.drawCentredString(width/2, y, SHOP_INFO["address"])
        y -= 30 
        c.drawCentredString(width/2, y, f"โทร: {SHOP_INFO['tel']}")
        y -= 40
        c.line(margin, y, width-margin, y)
        y -= 40
        
        c.setFont(font_name, 10)
        c.drawString(margin, y, f"เลขที่ใบเสร็จ: {data['doc_id']}")
        c.drawRightString(width-margin, y, f"วันที่: {data['date_short']} {data['time_short']}")
        y -= 35 
        c.drawString(margin, y, f"ลูกค้า: {data.get('customer', 'General')}")
        c.drawRightString(width-margin, y, "ใบเสร็จรับเงิน / TAX INVOICE")
        y -= 50 
        
        c.setFillColorRGB(0.9, 0.9, 0.9)
        c.rect(margin, y-8, width-2*margin, 25, fill=1, stroke=0)
        c.setFillColorRGB(0, 0, 0)
        
        c.setFont(font_name, 10)
        c.drawString(margin + 10, y, "ลำดับ")
        c.drawString(margin + 50, y, "รายการสินค้า")
        c.drawRightString(width - margin - 120, y, "จำนวน")
        c.drawRightString(width - margin - 70, y, "ราคา/หน่วย")
        c.drawRightString(width - margin - 10, y, "รวม (บาท)")
        y -= 50 
        
        c.setFont(font_name, 10)
        count = 1
        for item in data['items']:
            name = item['name']
            if item.get('options'):
                name += f" ({item['options']})"
            if len(name) > 60: name = name[:55] + "..."

            qty = item['qty']
            price = item['price']
            total = item['total']
            
            c.drawString(margin + 15, y, str(count))
            c.drawString(margin + 50, y, name)
            c.drawRightString(width - margin - 120, y, str(qty))
            c.drawRightString(width - margin - 70, y, f"{price:,.2f}")
            c.drawRightString(width - margin - 10, y, f"{total:,.2f}")
            y -= 50 
            count += 1
            if y < 150: 
                c.showPage(); y = height - 50; c.setFont(font_name, 10)

        if y < 250: c.showPage(); y = height - 50; c.setFont(font_name, 10)

        y -= 10
        c.line(margin, y, width-margin, y)
        y -= 40

        right_x = width - margin - 10
        label_x = width - margin - 240
        c.drawString(label_x, y, "รวมเป็นเงิน (Subtotal):")
        c.drawRightString(right_x, y, f"{data['subtotal']:,.2f}")
        y -= 40
        c.drawString(label_x, y, "ภาษีมูลค่าเพิ่ม (VAT 7%):")
        c.drawRightString(right_x, y, f"{data['vat']:,.2f}")
        y -= 40
        c.setFont(font_name, 12)
        c.drawString(label_x, y, "ยอดสุทธิ (Grand Total):")
        c.drawRightString(right_x, y, f"{data['grand_total']:,.2f}")
        y -= 60
        
        c.setFont(font_name, 10)
        payment_method = "เงินสด (Cash)" if data.get('payment_method') == "CASH" else "โอนเงิน (PromptPay)"
        c.drawString(margin, y, f"ชำระโดย: {payment_method}")
        if data.get('payment_method') == "CASH":
            c.drawString(margin + 200, y, f"รับเงิน: {data.get('cash',0):,.2f}  เงินทอน: {data.get('change',0):,.2f}")
        
        y = 50
        c.setFont(font_name, 8)
        c.drawCentredString(width/2, y, "ขอบคุณที่ใช้บริการ / Thank you")
        c.drawCentredString(width/2, y-15, "สินค้าซื้อแล้วไม่รับเปลี่ยนหรือคืน")
        c.save()
        return True
    except Exception as e:
        messagebox.showerror("PDF Error", f"สร้าง PDF ไม่สำเร็จ: {e}")
        return False

# =========================================================
# 3. Main Controller
# =========================================================
class TofuShopApp(ctk.CTk):
    def __init__(self):
        super().__init__()
        self.title(SHOP_INFO["name"])
        self.geometry("1280x850")
        ctk.set_appearance_mode("Dark")
        ctk.set_default_color_theme("blue")
        
        self.font_base = ctk.CTkFont(family="Arial", size=14)
        self.font_base_bold = ctk.CTkFont(family="Arial", size=14, weight="bold")
        self.font_lg = ctk.CTkFont(family="Arial", size=16)
        self.font_lg_bold = ctk.CTkFont(family="Arial", size=16, weight="bold")
        self.font_title = ctk.CTkFont(family="Arial", size=28, weight="bold")
        self.font_subtitle = ctk.CTkFont(family="Arial", size=22, weight="bold")
        self.font_small = ctk.CTkFont(family="Arial", size=12)

        self.current_username = None
        self.cart = {} 
        self.last_order_details = None
        self.all_orders = []
        self.login_logs = []
        self.load_data()

        self.container = ctk.CTkFrame(self, fg_color="transparent")
        self.container.pack(side="top", fill="both", expand=True)
        self.current_frame = None
        self.show_login_frame()

    def show_frame(self, FrameClass):
        if self.current_frame: self.current_frame.destroy()
        self.current_frame = FrameClass(self.container, self)
        self.current_frame.pack(fill="both", expand=True)

    def show_login_frame(self): self.show_frame(LoginFrame)
    def show_register_frame(self): self.show_frame(RegisterFrame)
    def show_forgot_password_frame(self): self.show_frame(ForgotPasswordFrame)
    def show_menu_frame(self): self.show_frame(MenuFrame)
    def show_cart_frame(self): self.show_frame(CartFrame)
    def show_checkout_frame(self): self.show_frame(CheckoutFrame)
    def show_receipt_frame(self): self.show_frame(ReceiptFrame)
    def show_admin_frame(self): self.show_frame(AdminFrame)

    def logout(self):
        self.current_username = None
        self.cart = {}
        self.show_login_frame()

    def add_to_cart(self, item, options_str="", final_price=0, qty=1):
        current_usage = 0
        for key, val in self.cart.items():
            if val['item']['id'] == item['id']:
                current_usage += val['qty']
        
        if current_usage + qty > item.get('stock', 0):
            messagebox.showwarning("Stock Alert", f"สินค้า '{item['name']}' เหลือเพียง {item.get('stock',0)} ชิ้น")
            return False

    def show_recommendation_frame(self): self.show_frame(RecommendationFrame)

    def logout(self):
        self.current_username = None
        self.cart = {}
        self.show_login_frame()

    def add_to_cart(self, item, options_str="", final_price=0, qty=1):
        current_usage = 0
        for key, val in self.cart.items():
            if val['item']['id'] == item['id']:
                current_usage += val['qty']
        
        if current_usage + qty > item.get('stock', 0):
            messagebox.showwarning("Stock Alert", f"สินค้า '{item['name']}' เหลือเพียง {item.get('stock',0)} ชิ้น")
            return False

        cart_key = f"{item['id']}||{options_str}"
        if cart_key in self.cart: self.cart[cart_key]['qty'] += qty
        else: self.cart[cart_key] = {'item': item, 'options': options_str, 'price': final_price, 'qty': qty}
        return True

    def load_data(self):
        global USERS, MENU
        if os.path.exists(DATABASE_FILE):
            try:
                with open(DATABASE_FILE, "r", encoding="utf-8") as f:
                    data = json.load(f)
                    USERS.update(data.get("users", {}))
                    loaded_menu = data.get("menu", {})
                    if loaded_menu: MENU.clear(); MENU.update(loaded_menu)
                    self.all_orders = data.get("orders", [])
                    self.login_logs = data.get("login_logs", [])
                    for cat in MENU:
                        for item in MENU[cat]:
                            if "stock" not in item: item["stock"] = 999
            except Exception as e: print(f"Load Error: {e}")

    def save_data(self):
        data = {"users": USERS, "menu": MENU, "orders": self.all_orders, "login_logs": self.login_logs}
        try:
            with open(DATABASE_FILE, "w", encoding="utf-8") as f:
                json.dump(data, f, ensure_ascii=False, indent=4)
        except Exception as e: print(f"Save Error: {e}")

    def on_close(self):
        self.save_data()
        self.destroy()

    # ใน TofuShopApp class

    def show_receipt_detail(self, order):
        # โค้ดสำหรับแสดงรายละเอียดใบเสร็จในหน้าต่างใหม่ (Pop-up)
        top = ctk.CTkToplevel(self)
        top.title(f"ใบเสร็จเลขที่ {order['doc_id']}")
        top.geometry("500x700")
        
        top_frame = ctk.CTkFrame(top)
        top_frame.pack(fill="both", expand=True, padx=20, pady=20)
        
        ctk.CTkLabel(top_frame, text=f"ใบเสร็จ: {order['doc_id']}", font=self.font_h2).pack(pady=10)
        ctk.CTkLabel(top_frame, text=f"วันที่: {order['timestamp']}", font=self.font_normal).pack()
        ctk.CTkLabel(top_frame, text=f"พนักงาน: {order['staff_name']}", font=self.font_normal).pack()
        
        # รายละเอียดรายการ
        scroll = ctk.CTkScrollableFrame(top_frame, label_text="รายการสินค้า", label_font=self.font_h2)
        scroll.pack(fill="both", expand=True, padx=10, pady=5)
        for item in order.get('items', []):
            f = ctk.CTkFrame(scroll, fg_color="transparent")
            f.pack(fill="x", pady=2)
            ctk.CTkLabel(f, text=f"{item['name']} x{item['qty']}", anchor="w").pack(side="left")
            ctk.CTkLabel(f, text=f"{item['price']*item['qty']:.2f}", anchor="e").pack(side="right")
        
        ctk.CTkLabel(top_frame, text=f"รวมสุทธิ: {order['total']:,.2f} บาท", font=("Arial", 18, "bold"), text_color="green").pack(pady=10)

    # ==========================================================
    # ฟังก์ชันแสดง Popup (แก้ไข: บังคับให้อยู่บนสุด + แจ้งเตือนถ้า Error)
    # ==========================================================

    def show_slip_popup(self, slip_path):
        print(f"DEBUG: กำลังเปิดรูปสลิปที่ {slip_path}") # เช็คใน Terminal
        
        if not os.path.exists(slip_path):
            messagebox.showerror("ไม่พบไฟล์", f"หาไฟล์รูปไม่เจอครับ\nPath: {slip_path}")
            return

        try:
            # สร้างหน้าต่าง Popup
            top = ctk.CTkToplevel(self)
            top.title("รูปสลิป (Slip)")
            top.geometry("450x650")
            
            # --- สูตรแก้หน้าต่างไม่ขึ้น ---
            top.attributes('-topmost', True)  # บังคับให้อยู่บนสุดเสมอ
            top.lift()                        # ดันขึ้นมาหน้าสุด
            top.focus_force()                 # บังคับให้เมาส์ไปโฟกัส
            top.grab_set()                    # ล็อกหน้าจอหลักจนกว่าจะปิดหน้านี้
            # ---------------------------

            # โหลดรูปภาพ
            img = Image.open(slip_path)
            
            # ปรับขนาดรูปให้พอดี (ไม่เกิน 400x600)
            max_w, max_h = 400, 600
            ratio = min(max_w/img.width, max_h/img.height)
            new_w = int(img.width * ratio)
            new_h = int(img.height * ratio)
            
            img_resized = img.resize((new_w, new_h), Image.Resampling.LANCZOS)
            ctk_img = ctk.CTkImage(img_resized, size=(new_w, new_h))
            
            # แสดงรูป
            lbl = ctk.CTkLabel(top, text="", image=ctk_img)
            lbl.image = ctk_img  # <--- สำคัญมาก: ต้องเก็บตัวแปรนี้ไว้ ไม่งั้นภาพขาว
            lbl.pack(expand=True, fill="both", padx=10, pady=10)
            
        except Exception as e:
            messagebox.showerror("Error", f"เปิดรูปภาพไม่ได้: {e}")

#===================================================================
            # วิธีแก้แบบสั้น: เขียนฟังก์ชันสร้าง Popup ไว้ตรงนี้เลย (วางก่อน loop for หรือใน class ก็ได้)
            # ------------------------------------------------------------------
            def open_popup(mode, data):
                # สร้างหน้าต่างเด้ง
                top = ctk.CTkToplevel(self)
                top.geometry("400x600" if mode == "bill" else "500x700")
                top.attributes("-topmost", True)
                top.title("รายละเอียด")
                
                if mode == "bill":
                    # --- กรณีดูบิล (แสดงข้อความ) ---
                    txt = f"BILL ID: {data.get('doc_id')}\n"
                    txt += f"DATE: {data.get('date_short')} {data.get('time_short')}\n"
                    txt += "-"*30 + "\n"
                    for item in data.get('items', []):
                        txt += f"{item.get('name')} x{item.get('qty')} = {item.get('total')}\n"
                    txt += "-"*30 + "\n"
                    txt += f"TOTAL: {data.get('grand_total'):.2f} THB"
                    
                    tb = ctk.CTkTextbox(top, font=("Courier", 14))
                    tb.pack(fill="both", expand=True, padx=10, pady=10)
                    tb.insert("1.0", txt)
                    tb.configure(state="disabled") # ห้ามแก้ไข
                    
                elif mode == "slip":
                    # --- กรณีดูรูป (แสดงรูป) ---
                    img_path = os.path.join(SLIP_DIR, data)
                    if os.path.exists(img_path):
                        try:
                            pil_img = Image.open(img_path)
                            # ย่อรูปนิดหน่อยเพื่อความเร็ว
                            pil_img.thumbnail((480, 800)) 
                            ctk_img = ctk.CTkImage(pil_img, size=pil_img.size)
                            ctk.CTkLabel(top, text="", image=ctk_img).pack()
                        except:
                            ctk.CTkLabel(top, text="Error loading image").pack()
                    else:
                        ctk.CTkLabel(top, text="ไม่พบไฟล์รูปภาพ").pack(pady=20)

            # ------------------------------------------------------------------
            # ส่วนสร้างปุ่มในตาราง (แก้แค่ตรง command)
            # ------------------------------------------------------------------
            
            # ช่อง 7: ปุ่มดูสลิป
            f_slip = ctk.CTkFrame(row, width=self.hist_widths[6], fg_color="transparent")
            f_slip.pack(side="left", fill="y", padx=1); f_slip.pack_propagate(False)
            
            if order.get('slip_image'):
                # เรียก open_popup แบบ 'slip'
                ctk.CTkButton(f_slip, text="📷 รูป", width=60, height=25, fg_color="#17a2b8", 
                              command=lambda d=order['slip_image']: open_popup("slip", d)).pack(expand=True)
            else:
                ctk.CTkLabel(f_slip, text="-", text_color="gray").pack(expand=True)

            # ช่อง 8: ปุ่มดูใบเสร็จ
            f_bill = ctk.CTkFrame(row, width=self.hist_widths[7], fg_color="transparent")
            f_bill.pack(side="left", fill="y", padx=1); f_bill.pack_propagate(False)
            
            # เรียก open_popup แบบ 'bill'
            ctk.CTkButton(f_bill, text="📄 บิล", width=60, height=25, fg_color=COLOR_ACCENT_ORANGE, text_color="black",
                          command=lambda d=order: open_popup("bill", d)).pack(expand=True)
# =========================================================
# วางโค้ดส่วนนี้ไว้ก่อน class LoginFrame เสมอครับ
# =========================================================
class PageFrame(ctk.CTkFrame):
    def __init__(self, parent, controller):
        super().__init__(parent, fg_color="transparent")
        self.controller = controller
        self.main = self
# ============================================================
# 2. LoginFrame (แยกปุ่ม Admin/ลูกค้า + แยกทางไปหลังบ้าน/หน้าร้าน)
# ============================================================
class LoginFrame(PageFrame):
    def __init__(self, parent, controller):
        super().__init__(parent, controller)
        
        # --- พื้นหลังกราฟิก ---
        self.bg = ctk.CTkCanvas(self, bd=0, highlightthickness=0, bg=COLOR_BACKGROUND_DARK)
        self.bg.pack(fill="both", expand=True)
        self.bg.bind("<Configure>", self.draw_bg)
        
        # --- การ์ดตรงกลาง ---
        card = ctk.CTkFrame(self, width=400, height=600, corner_radius=15, fg_color=COLOR_CARD_DARK)
        card.place(relx=0.5, rely=0.5, anchor="center")
        
        ctk.CTkLabel(card, text="เข้าสู่ระบบ", font=controller.font_title, text_color=COLOR_ACCENT_ORANGE).pack(pady=(35,20))
        
        self.u_ent = ctk.CTkEntry(card, placeholder_text="Username", width=280, height=40)
        self.u_ent.pack(pady=10)
        self.p_ent = ctk.CTkEntry(card, placeholder_text="Password", show="*", width=280, height=40)
        self.p_ent.pack(pady=10)
        self.msg = ctk.CTkLabel(card, text="", text_color=COLOR_ERROR); self.msg.pack()
        
        # --- ปุ่มแยก Admin (แดง) / ลูกค้า (เหลือง) ---
        ctk.CTkButton(card, text="เข้าสู่ระบบ (Admin Only)", 
                      command=self.login_admin, 
                      width=280, height=40, 
                      fg_color="#D32F2F", hover_color="#B71C1C", text_color="white").pack(pady=(20, 10))

        ctk.CTkButton(card, text="เข้าสู่ระบบ (ลูกค้าสมาชิก)", 
                      command=self.login_customer, 
                      width=280, height=40, 
                      fg_color=COLOR_ACCENT_YELLOW, text_color="black").pack(pady=(0, 20))

        ctk.CTkButton(card, text="สมัครสมาชิก", command=controller.show_register_frame, fg_color="transparent").pack()
        ctk.CTkButton(card, text="ลืมรหัสผ่าน?", command=controller.show_forgot_password_frame, fg_color="transparent", text_color="gray", font=("Arial", 12)).pack(pady=5)
        
        # Auto-fill สำหรับทดสอบ
        self.u_ent.insert(0, "admin"); self.p_ent.insert(0, "123")

    def draw_bg(self, e):
        self.bg.delete("all")
        self.bg.create_oval(e.width*0.6, -e.height*0.1, e.width*1.1, e.height*0.7, fill=COLOR_ACCENT_YELLOW, outline="")
        self.bg.create_oval(e.width*0.3, e.height*0.6, e.width*1.0, e.height*1.3, fill=COLOR_ACCENT_ORANGE, outline="")

    def login_admin(self): self._process_login(required_role="admin")
    def login_customer(self): self._process_login(required_role="customer")

    def _process_login(self, required_role):
        u = self.u_ent.get()
        p = self.p_ent.get()
        
        if u in USERS:
            user_role = USERS[u].get("role", "customer")
            if user_role != required_role:
                self.msg.configure(text="สิทธิ์การใช้งานไม่ถูกต้องสำหรับปุ่มนี้")
                return

            stored_pw = USERS[u]["password"]
            hashed_input = hash_password(p)
            
            if stored_pw == p or stored_pw == hashed_input:
                self.controller.current_username = u
                self.controller.login_logs.append({"username": u, "timestamp": datetime.datetime.now().strftime("%d/%m/%Y %H:%M:%S")})
                self.controller.save_data()
                
                # --- แยกทางเดิน (Routing) ---
                if required_role == "admin":
                    if hasattr(self.controller, "show_admin_frame"):
                        self.controller.show_admin_frame() # ไปหลังบ้าน
                    else:
                        self.controller.show_menu_frame()
                else:
                    self.controller.show_menu_frame() # ไปหน้าร้าน
            else: self.msg.configure(text="รหัสผ่านไม่ถูกต้อง")
        else: self.msg.configure(text="ไม่พบชื่อผู้ใช้")

# ============================================================
# 3. RegisterFrame (ปลอดภัยด้วย Master Key: money999)
# ============================================================
class RegisterFrame(PageFrame):
    def __init__(self, parent, controller):
        super().__init__(parent, controller)
        self.selected_pic_path = None
        
        # สร้างกรอบแบบเลื่อนได้ (Scrollable)
        box = ctk.CTkScrollableFrame(self, width=500, height=650, corner_radius=15, fg_color=COLOR_CARD_DARK)
        box.place(relx=0.5, rely=0.5, anchor="center")
        
        ctk.CTkLabel(box, text="สมัครสมาชิกใหม่", font=controller.font_title).pack(pady=20)
        
        # --- ส่วนเลือกรูปโปรไฟล์ ---
        pic_frame = ctk.CTkFrame(box, fg_color="transparent"); pic_frame.pack(pady=10)
        self.pic_preview = ctk.CTkLabel(pic_frame, text="รูปโปรไฟล์", width=100, height=100, fg_color=COLOR_BORDER_DARK, corner_radius=50)
        self.pic_preview.pack(side="left", padx=20)
        ctk.CTkButton(pic_frame, text="เลือกรูป...", command=self.choose_pic, width=100).pack(side="left")

        # --- ช่องกรอกข้อมูลต่างๆ ---
        self.mk_ent(box, "Username *", "u")
        self.mk_ent(box, "Password *", "p1", show="*")
        self.mk_ent(box, "Confirm Password *", "p2", show="*")
        self.mk_ent(box, "เบอร์โทรศัพท์", "tel")
        self.mk_ent(box, "คำถามความปลอดภัย *", "q", placeholder="สัตว์เลี้ยงตัวแรก?")
        self.mk_ent(box, "คำตอบ *", "a")
        
        # [ใหม่] ช่องโค้ดพิเศษ (Special Code)
        self.mk_ent(box, "Special Code (โค้ดพิเศษ)", "special_code", placeholder="กรอกโค้ดพิเศษ (ถ้ามี)")
        
        ctk.CTkButton(box, text="ลงทะเบียน", command=self.reg, fg_color=COLOR_ACCENT_YELLOW, text_color="black").pack(pady=20, fill="x", padx=40)
        ctk.CTkButton(box, text="กลับ", command=controller.show_login_frame, fg_color="transparent").pack()

    # ฟังก์ชันช่วยสร้างช่องกรอกข้อมูล
    def mk_ent(self, p, txt, attr, show="", placeholder=""):
        ctk.CTkLabel(p, text=txt).pack(anchor="w", padx=40, pady=(5,0))
        e = ctk.CTkEntry(p, show=show, placeholder_text=placeholder)
        e.pack(fill="x", padx=40)
        setattr(self, attr, e)

    def choose_pic(self):
        f = filedialog.askopenfilename(filetypes=[("Images", "*.jpg;*.png;*.jpeg")])
        if f:
            self.selected_pic_path = f
            if not PIL_MISSING:
                # หมายเหตุ: ต้องมีฟังก์ชัน create_circular_mask ในโค้ดหลัก ถ้าไม่มีให้ตัดบรรทัดนี้ออก
                try:
                    img = Image.open(f)
                    # img = create_circular_mask(img, 100) 
                    ctk_img = ctk.CTkImage(img, size=(100, 100))
                    self.pic_preview.configure(image=ctk_img, text="")
                except: pass
    def reg(self):
        u, p1, p2 = self.u.get(), self.p1.get(), self.p2.get()
        q, a = self.q.get(), self.a.get()
        if not all([u, p1, p2, q, a]): return messagebox.showerror("Error", "กรอกข้อมูลไม่ครบ")
        if u in USERS: return messagebox.showerror("Error", "มีผู้ใช้นี้แล้ว")
        if p1 != p2: return messagebox.showerror("Error", "รหัสไม่ตรงกัน")
        
        hashed_pw = hash_password(p1)
        saved_pic_name = None
        if self.selected_pic_path:
            try:
                ext = os.path.splitext(self.selected_pic_path)[1]
                saved_pic_name = f"{u}{ext}"
                shutil.copy(self.selected_pic_path, os.path.join(PROFILE_PIC_DIR, saved_pic_name))
            except: pass

        USERS[u] = {"password": hashed_pw, "role": "customer", "phone": self.tel.get(), "profile_pic": saved_pic_name, "security_q": q, "security_a": a}
        self.controller.save_data()
        messagebox.showinfo("OK", "สมัครสำเร็จ")
        self.controller.show_login_frame()
#=====================================================

        
        # บันทึกรูปภาพ
        if self.selected_pic_path:
            try:
                ext = os.path.splitext(self.selected_pic_path)[1]
                saved_pic_name = f"{u}{ext}"
                shutil.copy(self.selected_pic_path, os.path.join(PROFILE_PIC_DIR, saved_pic_name))
            except: pass

        # ตรวจสอบโค้ดพิเศษ
        role = "customer"
        if sp_code == "money999":
            role = "admin"
            messagebox.showinfo("Admin Access", "โค้ดพิเศษถูกต้อง! คุณได้รับสิทธิ์ Admin")

        # บันทึกข้อมูล
        USERS[u] = {
            "password": hashed_pw, 
            "role": role, 
            "phone": self.tel.get(), 
            "profile_pic": saved_pic_name, 
            "security_q": q, 
            "security_a": a,
            "special_code": sp_code
        }
        self.controller.save_data()
        messagebox.showinfo("OK", f"สมัครสำเร็จ! (สถานะ: {role})")
        self.controller.show_login_frame()
        
        hashed_pw = hash_password(p1)
        saved_pic_name = None
        
        # บันทึกรูปภาพ
        if self.selected_pic_path:
            try:
                ext = os.path.splitext(self.selected_pic_path)[1]
                saved_pic_name = f"{u}{ext}"
                shutil.copy(self.selected_pic_path, os.path.join(PROFILE_PIC_DIR, saved_pic_name))
            except: pass

        # --- ตรวจสอบโค้ดพิเศษเพื่อกำหนด Role --- (เพิ่มมาจ้า)
        role = "customer"
        if sp_code == "money999":  # <-- รหัสลับสำหรับเป็น Admin
            role = "admin"
            messagebox.showinfo("Admin Access", "โค้ดพิเศษถูกต้อง! คุณได้รับสิทธิ์ Admin")

        # บันทึกข้อมูล
        USERS[u] = {
            "password": hashed_pw, 
            "role": role, 
            "phone": self.tel.get(), 
            "profile_pic": saved_pic_name, 
            "security_q": q, 
            "security_a": a,
            "special_code": sp_code  # บันทึกโค้ดไว้ด้วย
        }
        self.controller.save_data()
        messagebox.showinfo("OK", f"สมัครสำเร็จ! (สถานะ: {role})")
        self.controller.show_login_frame()
#-------------------------------------------------
# [NEW] คลาสหน้าจอแนะนำสินค้า
class RecommendationFrame(PageFrame):
    def __init__(self, parent, controller):
        super().__init__(parent, controller)
        
        # ส่วนหัว (Header)
        header = ctk.CTkFrame(self, height=80, fg_color="transparent")
        header.pack(fill="x", padx=20, pady=20)
        ctk.CTkLabel(header, text="🔥 สินค้าขายดี & แนะนำ", font=controller.font_title, text_color="#FF5722").pack()
        ctk.CTkLabel(header, text="ลองทานเมนูเด็ดของเราดูไหมครับ?", font=controller.font_base).pack()

        # พื้นที่แสดงรายการสินค้า (Scrollable Area)
        scroll = ctk.CTkScrollableFrame(self, fg_color="transparent")
        scroll.pack(fill="both", expand=True, padx=20, pady=10)
        
        # วนลูปดึงสินค้าที่มี tag 'best' หรือ 'rec'
        count = 0
        for cat, items in MENU.items():
            for item in items:
                tags = item.get("tags", [])
                if "best" in tags or "rec" in tags:
                    self.create_recommend_card(scroll, item, tags)
                    count += 1
        
        # กรณีไม่มีสินค้าแนะนำเลย
        if count == 0:
            ctk.CTkLabel(scroll, text="ยังไม่มีสินค้าแนะนำในขณะนี้", text_color="gray").pack(pady=50)

        # ส่วนปุ่มด้านล่าง (Footer Button)
        btn_panel = ctk.CTkFrame(self, fg_color=COLOR_CARD_DARK, height=80)
        btn_panel.pack(fill="x", side="bottom")
        
        ctk.CTkButton(btn_panel, text="เข้าสู่หน้าเมนูหลัก ➜", 
                      command=controller.show_menu_frame, 
                      font=controller.font_lg_bold,
                      fg_color=COLOR_ACCENT_YELLOW, text_color="black", 
                      width=200, height=50).pack(pady=15)

    def create_recommend_card(self, parent, item, tags):
        # สร้างการ์ดสินค้า
        card = ctk.CTkFrame(parent, fg_color=COLOR_CARD_DARK)
        card.pack(fill="x", pady=5, padx=10)
        
        # ส่วนแสดงรูปภาพไอคอน
        icon_frame = ctk.CTkFrame(card, width=60, height=60, fg_color="transparent")
        icon_frame.pack(side="left", padx=10, pady=5)
        
        # ตรวจสอบและแสดงรูปภาพ (ถ้ามี)
        img_shown = False
        if item.get("image") and not PIL_MISSING:
            p_path = os.path.join(MENU_PIC_DIR, item["image"])
            if os.path.exists(p_path):
                try:
                    img = Image.open(p_path)
                    img = create_circular_mask(img, 50) # ฟังก์ชันตัดรูปเป็นวงกลมที่มีอยู่เดิม
                    ctk_img = ctk.CTkImage(img, size=(50, 50))
                    ctk.CTkLabel(icon_frame, text="", image=ctk_img).pack()
                    img_shown = True
                except: pass
        
        # ถ้าไม่มีรูป ให้แสดงเป็น Emoji ดาว
        if not img_shown:
            ctk.CTkLabel(icon_frame, text="⭐", font=("Arial", 30)).pack()

        # ส่วนแสดงรายละเอียดชื่อและราคา
        info_frame = ctk.CTkFrame(card, fg_color="transparent")
        info_frame.pack(side="left", fill="both", expand=True, padx=10)
        
        name_txt = item['name']
        badges = ""
        if "best" in tags: badges += "🔥 ขายดี "
        if "rec" in tags: badges += "⭐ แนะนำ"
        
        ctk.CTkLabel(info_frame, text=f"{name_txt}  {badges}", font=self.controller.font_lg_bold, text_color="white", anchor="w").pack(fill="x")
        ctk.CTkLabel(info_frame, text=f"ราคา: {item['price']} บาท", text_color=COLOR_ACCENT_YELLOW, anchor="w").pack(fill="x")

        #---------------------------------

class ToppingPopup(ctk.CTkToplevel):
    def __init__(self, parent, item, on_confirm_callback, initial_qty=1):
        super().__init__(parent)
        self.title("เลือกรายละเอียด")
        self.geometry("450x650")
        self.resizable(False, False); self.grab_set() 
        self.item = item; self.on_confirm = on_confirm_callback
        
        ctk.CTkLabel(self, text=item['name'], font=("Arial", 20, "bold"), text_color=COLOR_ACCENT_YELLOW).pack(pady=15)
        scroll = ctk.CTkScrollableFrame(self, fg_color="transparent"); scroll.pack(fill="both", expand=True, padx=20)
        
        ctk.CTkLabel(scroll, text="ความหวาน (Sweetness):", font=("Arial", 14, "bold"), anchor="w").pack(fill="x", pady=(5,5))
        self.sweet_var = ctk.StringVar(value=SWEETNESS_OPTIONS[0])
        for opt in SWEETNESS_OPTIONS: ctk.CTkRadioButton(scroll, text=opt, variable=self.sweet_var, value=opt, fg_color=COLOR_ACCENT_ORANGE).pack(anchor="w", pady=2, padx=20)
            
        ctk.CTkFrame(scroll, height=2, fg_color="gray").pack(fill="x", pady=15)
        ctk.CTkLabel(scroll, text="ท็อปปิ้งเพิ่มเติม (Toppings):", font=("Arial", 14, "bold"), anchor="w").pack(fill="x", pady=(5,5))
        self.topping_vars = {} 
        for t in TOPPING_OPTIONS:
            var = ctk.BooleanVar(value=False); self.topping_vars[t['name']] = var
            ctk.CTkCheckBox(scroll, text=f"{t['name']} (+{t['price']}บ.)", variable=var, command=self.update_price, fg_color=COLOR_ACCENT_ORANGE).pack(anchor="w", pady=2, padx=20)

        ctk.CTkFrame(scroll, height=2, fg_color="gray").pack(fill="x", pady=15)
        ctk.CTkLabel(scroll, text="จำนวน (Quantity):", font=("Arial", 14, "bold"), anchor="w").pack(fill="x", pady=(5,5))
        qty_frame = ctk.CTkFrame(scroll, fg_color="transparent"); qty_frame.pack(fill="x", padx=20)
        ctk.CTkButton(qty_frame, text="-", width=40, command=self.decrease_qty, fg_color=COLOR_BUTTON_SECONDARY).pack(side="left")
        self.qty_entry = ctk.CTkEntry(qty_frame, width=60, justify="center"); self.qty_entry.pack(side="left", padx=10); self.qty_entry.insert(0, str(initial_qty))
        ctk.CTkButton(qty_frame, text="+", width=40, command=self.increase_qty, fg_color=COLOR_BUTTON_SECONDARY).pack(side="left")

        footer = ctk.CTkFrame(self, fg_color=COLOR_CARD_DARK, height=80); footer.pack(fill="x", side="bottom")
        self.lbl_total = ctk.CTkLabel(footer, text=f"ราคา/ชิ้น: {item['price']} ฿", font=("Arial", 16, "bold"), text_color=COLOR_ACCENT_YELLOW)
        self.lbl_total.pack(side="left", padx=20)
        ctk.CTkButton(footer, text="ยืนยันลงตะกร้า", command=self.confirm, fg_color=COLOR_SUCCESS, width=150).pack(side="right", padx=20, pady=20)

    def decrease_qty(self):
        try:
            v = int(self.qty_entry.get())
            if v > 1: self.qty_entry.delete(0, "end"); self.qty_entry.insert(0, str(v-1))
        except: pass

    def increase_qty(self):
        try:
            v = int(self.qty_entry.get())
            self.qty_entry.delete(0, "end"); self.qty_entry.insert(0, str(v+1))
        except: pass

    def update_price(self):
        extra = sum(t['price'] for t in TOPPING_OPTIONS if self.topping_vars[t['name']].get())
        total = self.item['price'] + extra
        self.lbl_total.configure(text=f"ราคา/ชิ้น: {total:,.2f} ฿")

    def confirm(self):
        sweet = self.sweet_var.get()
        selected_toppings = [t['name'] for t in TOPPING_OPTIONS if self.topping_vars[t['name']].get()]
        options_list = []
        if sweet != "หวานปกติ": options_list.append(sweet)
        if selected_toppings: options_list.extend(selected_toppings)
        options_str = ", ".join(options_list) if options_list else "" 
        extra = sum(t['price'] for t in TOPPING_OPTIONS if self.topping_vars[t['name']].get())
        final_price = self.item['price'] + extra
        try: qty = int(self.qty_entry.get()); qty = 1 if qty < 1 else qty
        except: qty = 1
        self.on_confirm(self.item, options_str, final_price, qty)
        self.destroy()

class MenuFrame(PageFrame):
    def __init__(self, parent, controller):
        super().__init__(parent, controller)
        self.qty_vars = {} 
        head = ctk.CTkFrame(self, height=80, fg_color=COLOR_CARD_DARK); head.pack(fill="x", padx=10, pady=10)
        ctk.CTkLabel(head, text=f" 🏪 {SHOP_INFO['name']}", font=controller.font_title, text_color=COLOR_ACCENT_ORANGE).pack(side="left", padx=20)
        user_box = ctk.CTkFrame(head, fg_color="transparent"); user_box.pack(side="right", padx=10)
        u_data = USERS.get(controller.current_username, {})
        if u_data.get("profile_pic") and not PIL_MISSING:
            p_path = os.path.join(PROFILE_PIC_DIR, u_data["profile_pic"])
            if os.path.exists(p_path):
                img = Image.open(p_path); img = create_circular_mask(img, 40); ctk_img = ctk.CTkImage(img, size=(40,40))
                ctk.CTkLabel(user_box, text="", image=ctk_img).pack(side="left", padx=5)
        
        ctk.CTkLabel(user_box, text=controller.current_username, font=controller.font_lg_bold).pack(side="left", padx=5)
        if USERS[controller.current_username].get("role") == "admin":
            ctk.CTkButton(user_box, text="⚙️ Admin", width=80, fg_color=COLOR_BUTTON_SECONDARY, command=controller.show_admin_frame).pack(side="left", padx=5)
        self.cart_btn = ctk.CTkButton(user_box, text=f"🛒 ({sum(v['qty'] for v in controller.cart.values())})", command=controller.show_cart_frame, fg_color=COLOR_ACCENT_YELLOW, text_color="black")
        self.cart_btn.pack(side="left", padx=5)
        ctk.CTkButton(user_box, text="ออก", width=60, fg_color=COLOR_ERROR, command=controller.logout).pack(side="left", padx=5)

        search_frame = ctk.CTkFrame(self, fg_color="transparent"); search_frame.pack(fill="x", padx=20, pady=(0, 10))
        self.search_var = ctk.StringVar(); self.search_var.trace("w", self.filter_menu)
        ctk.CTkLabel(search_frame, text="🔍 ค้นหาสินค้า:", font=controller.font_base_bold).pack(side="left", padx=(0, 10))
        ctk.CTkEntry(search_frame, textvariable=self.search_var, placeholder_text="พิมพ์ชื่อสินค้า...", width=300).pack(side="left")

        self.tabs = ctk.CTkTabview(self, fg_color="transparent"); self.tabs.pack(fill="both", expand=True, padx=10)
        self.display_map = {"🔥 ขายดี (Best Seller)": [], "⭐ แนะนำ (Recommended)": []}
        for cat, items in MENU.items():
            for item in items:
                tags = item.get("tags", [])
                if "best" in tags: self.display_map["🔥 ขายดี (Best Seller)"].append(item)
                if "rec" in tags: self.display_map["⭐ แนะนำ (Recommended)"].append(item)
        self.display_map.update(MENU)
        self.grid_frames = {}
        for cat_name, items in self.display_map.items():
            if not items: continue
            self.tabs.add(cat_name)
            self.build_grid(cat_name)
        self.toast = ctk.CTkLabel(self, text="", fg_color=COLOR_SUCCESS, text_color="white", corner_radius=10)

    def build_grid(self, cat, search_text=""):
        tab = self.tabs.tab(cat)
        for w in tab.winfo_children(): w.destroy()
        scroll = ctk.CTkScrollableFrame(tab, fg_color="transparent"); scroll.pack(fill="both", expand=True)
        self.grid_frames[cat] = scroll
        for i in range(4): scroll.grid_columnconfigure(i, weight=1)
        items = self.display_map.get(cat, [])
        if search_text: items = [i for i in items if search_text.lower() in i['name'].lower()]
        if not items: ctk.CTkLabel(scroll, text="ไม่พบสินค้า", text_color="gray").pack(pady=20); return

        for i, item in enumerate(items):
            card = ctk.CTkFrame(scroll, fg_color=COLOR_CARD_BG, corner_radius=15)
            card.grid(row=i//4, column=i%4, padx=10, pady=10, sticky="nsew")
            img_show = None
            if item.get("image") and not PIL_MISSING:
                ip = os.path.join(MENU_PIC_DIR, item["image"])
                if os.path.exists(ip):
                    try: im = Image.open(ip); img_show = ctk.CTkImage(im, size=(120, 100))
                    except: pass
            if img_show: ctk.CTkLabel(card, text="", image=img_show).pack(pady=10)
            else: ctk.CTkLabel(card, text="[No Image]", height=100, fg_color="#222").pack(pady=10, fill="x", padx=10)

            ctk.CTkLabel(card, text=item["name"], font=self.controller.font_lg_bold).pack()
            ctk.CTkLabel(card, text=f"฿ {item['price']:.2f}", text_color=COLOR_ACCENT_YELLOW).pack()
            stock_qty = item.get("stock", 0)
            stock_color = COLOR_SUCCESS if stock_qty > 0 else COLOR_ERROR
            stock_text = f"เหลือ: {stock_qty}" if stock_qty > 0 else "สินค้าหมด"
            ctk.CTkLabel(card, text=stock_text, text_color=stock_color, font=self.controller.font_small).pack()
            state = "normal" if stock_qty > 0 else "disabled"
            
            qty_frame = ctk.CTkFrame(card, fg_color="transparent"); qty_frame.pack(pady=5)
            unique_key = f"{cat}_{item['id']}"
            if unique_key not in self.qty_vars: self.qty_vars[unique_key] = ctk.IntVar(value=1)
            qty_var = self.qty_vars[unique_key]
            ctk.CTkButton(qty_frame, text="-", width=30, height=30, fg_color=COLOR_BUTTON_SECONDARY, command=lambda k=unique_key: self.change_menu_qty(k, -1)).pack(side="left", padx=2)
            ctk.CTkEntry(qty_frame, textvariable=qty_var, width=40, justify="center").pack(side="left", padx=2)
            ctk.CTkButton(qty_frame, text="+", width=30, height=30, fg_color=COLOR_BUTTON_SECONDARY, command=lambda k=unique_key: self.change_menu_qty(k, 1)).pack(side="left", padx=2)
            ctk.CTkButton(card, text="เพิ่ม +", state=state, fg_color=COLOR_ACCENT_YELLOW, text_color="black", command=lambda x=item, k=unique_key: self.open_topping_popup(x, k)).pack(pady=10, padx=10)

    def change_menu_qty(self, key, delta):
        if key in self.qty_vars:
            current = self.qty_vars[key].get(); new_val = current + delta
            if new_val < 1: new_val = 1
            self.qty_vars[key].set(new_val)

    def filter_menu(self, *args):
        txt = self.search_var.get()
        for cat in self.display_map:
            if cat in self.tabs._tab_dict: self.build_grid(cat, txt)

    def open_topping_popup(self, item, key):
        qty_on_card = 1
        if key in self.qty_vars: qty_on_card = self.qty_vars[key].get()
        ToppingPopup(self, item, lambda i, o, p, q: self.add_item_to_cart_callback(i, o, p, q, key), initial_qty=qty_on_card)

    def add_item_to_cart_callback(self, item, options_str, final_price, qty=1, key=None):
        success = self.controller.add_to_cart(item, options_str, final_price, qty)
        if success:
            total_qty = sum(v['qty'] for v in self.controller.cart.values())
            self.cart_btn.configure(text=f"🛒 ({total_qty})")
            msg = f"✅ เพิ่ม {item['name']} x{qty}"
            if options_str: msg += " (+)"
            self.toast.configure(text=msg); self.toast.place(relx=0.5, rely=0.9, anchor="center")
            self.after(1500, self.toast.place_forget)
            if key and key in self.qty_vars: self.qty_vars[key].set(1)

class CartFrame(PageFrame):
    def __init__(self, parent, controller):
        super().__init__(parent, controller)
        ctk.CTkLabel(self, text="🛒 ตะกร้าสินค้า", font=controller.font_title).pack(pady=20)
        scroll = ctk.CTkScrollableFrame(self, fg_color="transparent"); scroll.pack(fill="both", expand=True, padx=50)
        total = 0
        if not controller.cart: ctk.CTkLabel(scroll, text="ว่างเปล่า...").pack(pady=50)
        for key, val in controller.cart.items():
            item = val['item']; options = val['options']; price = val['price']; qty = val['qty']
            sub = price * qty; total += sub
            r = ctk.CTkFrame(scroll, fg_color=COLOR_CARD_DARK); r.pack(fill="x", pady=5)
            info_frame = ctk.CTkFrame(r, fg_color="transparent"); info_frame.pack(side="left", padx=20, pady=10)
            ctk.CTkLabel(info_frame, text=item['name'], font=("Arial", 14, "bold"), anchor="w").pack(anchor="w")
            if options: ctk.CTkLabel(info_frame, text=options, font=("Arial", 12), text_color="gray", anchor="w").pack(anchor="w")
            ctk.CTkLabel(r, text=f"x{qty}", font=("Arial", 14)).pack(side="left", padx=10)
            ctk.CTkLabel(r, text=f"{sub:,.2f}", text_color=COLOR_ACCENT_YELLOW).pack(side="right", padx=20)
            ctk.CTkButton(r, text="X", width=40, fg_color=COLOR_ERROR, command=partial(self.rem, key)).pack(side="right")
        
        ft = ctk.CTkFrame(self, height=80, fg_color=COLOR_CARD_DARK); ft.pack(fill="x", side="bottom")
        ctk.CTkButton(ft, text="< กลับ", command=controller.show_menu_frame, fg_color="transparent").pack(side="left", padx=20)
        ctk.CTkLabel(ft, text=f"รวม: {total:,.2f} ฿", font=controller.font_title, text_color=COLOR_ACCENT_YELLOW).pack(side="left", padx=20)
        if total > 0: ctk.CTkButton(ft, text="ชำระเงิน >", command=controller.show_checkout_frame, fg_color=COLOR_ACCENT_YELLOW, text_color="black", width=150).pack(side="right", padx=20, pady=20)

    def rem(self, key): 
        del self.controller.cart[key]; self.controller.show_cart_frame()

class CheckoutFrame(PageFrame):
    def __init__(self, parent, controller):
        super().__init__(parent, controller)
        self.slip_path = None
        header = ctk.CTkFrame(self, height=50, fg_color="transparent"); header.pack(fill="x", padx=20, pady=10)
        ctk.CTkButton(header, text="< กลับ", command=controller.show_cart_frame, width=80, fg_color=COLOR_BUTTON_SECONDARY).pack(side="left")
        ctk.CTkLabel(header, text="ชำระเงิน (Checkout)", font=controller.font_title).pack(side="right")

        content = ctk.CTkFrame(self, fg_color="transparent"); content.pack(fill="both", expand=True, padx=20, pady=10)
        left = ctk.CTkFrame(content, fg_color=COLOR_CARD_DARK); left.pack(side="left", fill="both", expand=True, padx=(0,10))
        right = ctk.CTkFrame(content, fg_color="#1a3b5d"); right.pack(side="right", fill="both", expand=True, padx=(10,0))

        sub = sum(val['price'] * val['qty'] for val in controller.cart.values()); vat = sub*0.07; grand = sub+vat
        self.items = []
        for val in controller.cart.values():
            self.items.append({"name": val['item']['name'], "options": val['options'], "qty": val['qty'], "price": val['price'], "total": val['price'] * val['qty']})
        self.grand_total = grand; self.data_temp = {"subtotal": sub, "vat": vat, "grand_total": grand}

        ctk.CTkLabel(left, text="💵 เงินสด", font=controller.font_lg_bold, text_color=COLOR_ACCENT_ORANGE).pack(pady=20)
        self.row(left, "ยอดสุทธิ", f"{grand:,.2f}", True, COLOR_ACCENT_YELLOW)
        inp = ctk.CTkFrame(left, fg_color="transparent"); inp.pack(pady=30)
        ctk.CTkLabel(inp, text="รับเงิน:").pack(side="left")
        self.cash_ent = ctk.CTkEntry(inp, width=150, justify="center"); self.cash_ent.pack(side="left", padx=10); self.cash_ent.bind("<KeyRelease>", self.calc_change)
        self.chg_lbl = ctk.CTkLabel(left, text="เงินทอน: 0.00", font=controller.font_title); self.chg_lbl.pack(pady=10)
        self.pay_btn = ctk.CTkButton(left, text="รับเงินสด", state="disabled", fg_color=COLOR_SUCCESS, command=lambda: self.confirm("CASH")); self.pay_btn.pack(pady=20, fill="x", padx=40)

        ctk.CTkLabel(right, text="สแกนจ่าย (PromptPay)", font=controller.font_lg_bold, text_color="white").pack(pady=(20,10))
        qr_cv = ctk.CTkCanvas(right, width=150, height=150, bg="white", highlightthickness=0); qr_cv.pack(pady=10)
        self.draw_qr(qr_cv)
        ctk.CTkLabel(right, text=f"ยอดชำระ: {grand:,.2f} ฿", font=controller.font_lg_bold, text_color="white").pack()
        self.btn_slip = ctk.CTkButton(right, text="📎 แนบสลิปโอนเงิน (Upload)", fg_color="#555", command=self.upload_slip); self.btn_slip.pack(pady=10)
        self.lbl_slip_status = ctk.CTkLabel(right, text="ยังไม่แนบสลิป", text_color="gray", font=("Arial", 12)); self.lbl_slip_status.pack()
        ctk.CTkButton(right, text="ยืนยันการโอน ✅", fg_color="#0056b3", command=lambda: self.confirm("QR")).pack(pady=20, fill="x", padx=40)

    def draw_qr(self, cv):
        canvas_w, canvas_h = 150, 150; gs = 21; cs = 5; qr_pixel_size = gs * cs 
        offset_x = (canvas_w - qr_pixel_size) // 2; offset_y = (canvas_h - qr_pixel_size) // 2
        for y in range(gs):
            for x in range(gs):
                if random.random()>0.5: x1 = offset_x + (x * cs); y1 = offset_y + (y * cs); cv.create_rectangle(x1, y1, x1+cs, y1+cs, fill="black", outline="")
        def f(cx, cy):
            rcx = offset_x + cx; rcy = offset_y + cy
            cv.create_rectangle(rcx, rcy, rcx+7*cs, rcy+7*cs, fill="white", outline="")
            cv.create_rectangle(rcx, rcy, rcx+7*cs, rcy+7*cs, fill="black", outline="")
            cv.create_rectangle(rcx+cs, rcy+cs, rcx+6*cs, rcy+6*cs, fill="white", outline="")
            cv.create_rectangle(rcx+2*cs, rcy+2*cs, rcx+5*cs, rcy+5*cs, fill="black", outline="")
        f(0,0); f((gs-7)*cs,0); f(0,(gs-7)*cs)

    def row(self, p, l, v, b=False, c="white"):
        f = ctk.CTkFrame(p, fg_color="transparent"); f.pack(fill="x", padx=20, pady=5)
        ctk.CTkLabel(f, text=l).pack(side="left"); ctk.CTkLabel(f, text=v, text_color=c).pack(side="right")

    def upload_slip(self):
        f = filedialog.askopenfilename(filetypes=[("Image Files", "*.jpg;*.png;*.jpeg")])
        if f: self.slip_path = f; self.lbl_slip_status.configure(text=f"แนบแล้ว: {os.path.basename(f)}", text_color=COLOR_SUCCESS)

    def calc_change(self, e):
        try:
            c = float(self.cash_ent.get()); chg = c - self.grand_total
            if chg >= 0: self.chg_lbl.configure(text=f"เงินทอน: {chg:,.2f}", text_color=COLOR_SUCCESS); self.pay_btn.configure(state="normal"); self.data_temp.update({'cash':c, 'change':chg})
            else: self.chg_lbl.configure(text="เงินไม่พอ", text_color=COLOR_ERROR); self.pay_btn.configure(state="disabled")
        except: self.pay_btn.configure(state="disabled")

    def confirm(self, m):
        if m == "QR": 
            if not self.slip_path:
                if not messagebox.askyesno("Confirm", "คุณยังไม่ได้แนบสลิป ยืนยันที่จะบันทึก?"): return
            self.data_temp.update({'cash':self.grand_total, 'change':0})
        
        now = datetime.datetime.now()
        for val in self.controller.cart.values():
            item = val['item']; qty = val['qty']
            if item.get("stock", 0) >= qty: item["stock"] -= qty
            else: item["stock"] = 0

        saved_slip_name = None
        if self.slip_path:
            try: ext = os.path.splitext(self.slip_path)[1]; saved_slip_name = f"slip_{now.strftime('%Y%m%d%H%M%S')}{ext}"; shutil.copy(self.slip_path, os.path.join(SLIP_DIR, saved_slip_name))
            except Exception as ex: print(f"Error saving slip: {ex}")

        final = {
            "doc_id": f"INV-{now.strftime('%y%m%d%H%M%S')}", "timestamp": now.strftime("%d/%m/%Y %H:%M:%S"), 
            "date_short": now.strftime("%d/%m/%y"), "time_short": now.strftime("%H:%M"), "items": self.items, 
            "payment_method": m, **self.data_temp, "customer": self.controller.current_username, "slip_image": saved_slip_name 
        }
        self.controller.all_orders.append(final); self.controller.last_order_details = final; self.controller.cart = {}; self.controller.save_data(); self.controller.show_receipt_frame()

class CheckoutFrame(PageFrame):
    def __init__(self, parent, controller):
        super().__init__(parent, controller)
        self.slip_path = None
        header = ctk.CTkFrame(self, height=50, fg_color="transparent"); header.pack(fill="x", padx=20, pady=10)
        ctk.CTkButton(header, text="< กลับ", command=controller.show_cart_frame, width=80, fg_color=COLOR_BUTTON_SECONDARY).pack(side="left")
        ctk.CTkLabel(header, text="ชำระเงิน (Checkout)", font=controller.font_title).pack(side="right")

        content = ctk.CTkFrame(self, fg_color="transparent"); content.pack(fill="both", expand=True, padx=20, pady=10)
        left = ctk.CTkFrame(content, fg_color=COLOR_CARD_DARK); left.pack(side="left", fill="both", expand=True, padx=(0,10))
        right = ctk.CTkFrame(content, fg_color="#1a3b5d"); right.pack(side="right", fill="both", expand=True, padx=(10,0))

        sub = sum(val['price'] * val['qty'] for val in controller.cart.values()); vat = sub*0.07; grand = sub+vat
        self.items = []
        for val in controller.cart.values():
            self.items.append({"name": val['item']['name'], "options": val['options'], "qty": val['qty'], "price": val['price'], "total": val['price'] * val['qty']})
        self.grand_total = grand; self.data_temp = {"subtotal": sub, "vat": vat, "grand_total": grand}

        ctk.CTkLabel(left, text="💵 เงินสด", font=controller.font_lg_bold, text_color=COLOR_ACCENT_ORANGE).pack(pady=20)
        self.row(left, "ยอดสุทธิ", f"{grand:,.2f}", True, COLOR_ACCENT_YELLOW)
        inp = ctk.CTkFrame(left, fg_color="transparent"); inp.pack(pady=30)
        ctk.CTkLabel(inp, text="รับเงิน:").pack(side="left")
        self.cash_ent = ctk.CTkEntry(inp, width=150, justify="center"); self.cash_ent.pack(side="left", padx=10); self.cash_ent.bind("<KeyRelease>", self.calc_change)
        self.chg_lbl = ctk.CTkLabel(left, text="เงินทอน: 0.00", font=controller.font_title); self.chg_lbl.pack(pady=10)
        self.pay_btn = ctk.CTkButton(left, text="รับเงินสด", state="disabled", fg_color=COLOR_SUCCESS, command=lambda: self.confirm("CASH")); self.pay_btn.pack(pady=20, fill="x", padx=40)

        ctk.CTkLabel(right, text="สแกนจ่าย (PromptPay)", font=controller.font_lg_bold, text_color="white").pack(pady=(20,10))
        qr_cv = ctk.CTkCanvas(right, width=150, height=150, bg="white", highlightthickness=0); qr_cv.pack(pady=10)
        self.draw_qr(qr_cv)
        ctk.CTkLabel(right, text=f"ยอดชำระ: {grand:,.2f} ฿", font=controller.font_lg_bold, text_color="white").pack()
        self.btn_slip = ctk.CTkButton(right, text="📎 แนบสลิปโอนเงิน (Upload)", fg_color="#555", command=self.upload_slip); self.btn_slip.pack(pady=10)
        self.lbl_slip_status = ctk.CTkLabel(right, text="ยังไม่แนบสลิป", text_color="gray", font=("Arial", 12)); self.lbl_slip_status.pack()
        ctk.CTkButton(right, text="ยืนยันการโอน ✅", fg_color="#0056b3", command=lambda: self.confirm("QR")).pack(pady=20, fill="x", padx=40)

    def draw_qr(self, cv):
        canvas_w, canvas_h = 150, 150; gs = 21; cs = 5; qr_pixel_size = gs * cs 
        offset_x = (canvas_w - qr_pixel_size) // 2; offset_y = (canvas_h - qr_pixel_size) // 2
        for y in range(gs):
            for x in range(gs):
                if random.random()>0.5: x1 = offset_x + (x * cs); y1 = offset_y + (y * cs); cv.create_rectangle(x1, y1, x1+cs, y1+cs, fill="black", outline="")
        def f(cx, cy):
            rcx = offset_x + cx; rcy = offset_y + cy
            cv.create_rectangle(rcx, rcy, rcx+7*cs, rcy+7*cs, fill="white", outline="")
            cv.create_rectangle(rcx, rcy, rcx+7*cs, rcy+7*cs, fill="black", outline="")
            cv.create_rectangle(rcx+cs, rcy+cs, rcx+6*cs, rcy+6*cs, fill="white", outline="")
            cv.create_rectangle(rcx+2*cs, rcy+2*cs, rcx+5*cs, rcy+5*cs, fill="black", outline="")
        f(0,0); f((gs-7)*cs,0); f(0,(gs-7)*cs)

    def row(self, p, l, v, b=False, c="white"):
        f = ctk.CTkFrame(p, fg_color="transparent"); f.pack(fill="x", padx=20, pady=5)
        ctk.CTkLabel(f, text=l).pack(side="left"); ctk.CTkLabel(f, text=v, text_color=c).pack(side="right")

    def upload_slip(self):
        f = filedialog.askopenfilename(filetypes=[("Image Files", "*.jpg;*.png;*.jpeg")])
        if f: self.slip_path = f; self.lbl_slip_status.configure(text=f"แนบแล้ว: {os.path.basename(f)}", text_color=COLOR_SUCCESS)

    def calc_change(self, e):
        try:
            c = float(self.cash_ent.get()); chg = c - self.grand_total
            if chg >= 0: self.chg_lbl.configure(text=f"เงินทอน: {chg:,.2f}", text_color=COLOR_SUCCESS); self.pay_btn.configure(state="normal"); self.data_temp.update({'cash':c, 'change':chg})
            else: self.chg_lbl.configure(text="เงินไม่พอ", text_color=COLOR_ERROR); self.pay_btn.configure(state="disabled")
        except: self.pay_btn.configure(state="disabled")

    def confirm(self, m):
        if m == "QR": 
            if not self.slip_path:
                if not messagebox.askyesno("Confirm", "คุณยังไม่ได้แนบสลิป ยืนยันที่จะบันทึก?"): return
            self.data_temp.update({'cash':self.grand_total, 'change':0})
        
        now = datetime.datetime.now()
        for val in self.controller.cart.values():
            item = val['item']; qty = val['qty']
            if item.get("stock", 0) >= qty: item["stock"] -= qty
            else: item["stock"] = 0

        saved_slip_name = None
        if self.slip_path:
            try: ext = os.path.splitext(self.slip_path)[1]; saved_slip_name = f"slip_{now.strftime('%Y%m%d%H%M%S')}{ext}"; shutil.copy(self.slip_path, os.path.join(SLIP_DIR, saved_slip_name))
            except Exception as ex: print(f"Error saving slip: {ex}")

        final = {
            "doc_id": f"INV-{now.strftime('%y%m%d%H%M%S')}", "timestamp": now.strftime("%d/%m/%Y %H:%M:%S"), 
            "date_short": now.strftime("%d/%m/%y"), "time_short": now.strftime("%H:%M"), "items": self.items, 
            "payment_method": m, **self.data_temp, "customer": self.controller.current_username, "slip_image": saved_slip_name 
        }
        self.controller.all_orders.append(final); self.controller.last_order_details = final; self.controller.cart = {}; self.controller.save_data(); self.controller.show_receipt_frame()

class ReceiptFrame(PageFrame):
    def __init__(self, parent, controller):
        super().__init__(parent, controller)
        data = controller.last_order_details
        if not data: controller.show_menu_frame(); return
        bg = ctk.CTkFrame(self, fg_color=COLOR_BACKGROUND_DARK); bg.pack(fill="both", expand=True)
        ctk.CTkLabel(bg, text="✅ ชำระเงินเรียบร้อย", font=controller.font_title, text_color=COLOR_SUCCESS).pack(pady=(20, 10))
        paper = ctk.CTkFrame(bg, fg_color="white", corner_radius=0, width=400); paper.pack(pady=10, fill="y", expand=True); paper.pack_propagate(False) 
        txt = generate_receipt_text_for_print(data)
        tb = ctk.CTkTextbox(paper, font=("Courier New", 14), text_color="black", fg_color="white", width=380, height=500)
        tb.pack(fill="both", expand=True, padx=10, pady=10); tb.insert("1.0", txt); tb.configure(state="disabled")
        btn_box = ctk.CTkFrame(bg, fg_color="transparent"); btn_box.pack(pady=20)
        ctk.CTkButton(btn_box, text="📄 Save as PDF", command=lambda: self.save_pdf(data), fg_color="#e74c3c", text_color="white").pack(side="left", padx=10)
        ctk.CTkButton(btn_box, text="🖨️ Save Text", command=partial(self.save_file, txt, data['doc_id']), fg_color=COLOR_ACCENT_ORANGE, text_color="black").pack(side="left", padx=10)
        ctk.CTkButton(btn_box, text="🏠 กลับหน้าร้าน", command=controller.show_menu_frame, fg_color=COLOR_BUTTON_SECONDARY).pack(side="left", padx=10)

    def save_file(self, content, doc_id):
        path = filedialog.asksaveasfilename(initialfile=f"Receipt_{doc_id}.txt", defaultextension=".txt", filetypes=[("Text File", "*.txt")])
        if path:
            with open(path, "w", encoding="utf-8") as f: f.write(content)
            if platform.system() == "Windows": os.startfile(path)
            else: messagebox.showinfo("Saved", f"บันทึกไฟล์ที่: {path}")

    def save_pdf(self, data):
        path = filedialog.asksaveasfilename(initialfile=f"Receipt_{data['doc_id']}.pdf", defaultextension=".pdf", filetypes=[("PDF File", "*.pdf")])
        if path:
            if generate_pdf(data, path):
                if platform.system() == "Windows": os.startfile(path)
                else: messagebox.showinfo("Saved", f"บันทึก PDF สำเร็จที่: {path}")

class AdminFrame(PageFrame):
    def __init__(self, parent, controller):
        super().__init__(parent, controller)
        side = ctk.CTkFrame(self, width=200, corner_radius=0, fg_color=COLOR_CARD_DARK)
        side.pack(side="left", fill="y")
        ctk.CTkLabel(side, text="ADMIN PANEL", font=controller.font_subtitle, text_color=COLOR_ACCENT_ORANGE).pack(pady=30)
        self.menu_btn(side, "📊 ภาพรวม (Dashboard)", "dash")
        self.menu_btn(side, "📝 จัดการสินค้า (Menu)", "menu")
        self.menu_btn(side, "📜 ประวัติบิล (History)", "history")
# เส้นคั่น
        ctk.CTkFrame(side, height=2, fg_color="gray").pack(fill="x", pady=20, padx=10)

        # ============================================================
        # [ส่วนที่เพิ่มใหม่] ปุ่มออกจากระบบ (อยู่ล่างสุด)
        # ============================================================
        # 1. ปุ่มออกจากระบบ (Pack ก่อน เพื่อให้อยู่ติดขอบล่างสุด)
        ctk.CTkButton(side, 
                      text="ออกจากระบบ", 
                      fg_color="#D32F2F",    # สีแดง
                      hover_color="#c0392b", 
                      command=self.logout_action  # เรียกฟังก์ชัน logout
                      ).pack(side="bottom", pady=20, padx=10, fill="x")
        
        # 2. ปุ่มกลับหน้าร้าน (Pack ทีหลัง จะดันตัวขึ้นไปอยู่เหนือปุ่มออกจากระบบ)
        ctk.CTkButton(side, 
                      text="🏠 กลับหน้าร้าน", 
                      fg_color=COLOR_ACCENT_YELLOW, 
                      text_color="black", 
                      command=controller.show_menu_frame
                      ).pack(side="bottom", pady=0, padx=10, fill="x")
        # ============================================================

        # พื้นที่เนื้อหาด้านขวา
        self.main = ctk.CTkFrame(self, fg_color="transparent")
        self.main.pack(side="right", fill="both", expand=True, padx=20, pady=20)
        
        self.editing_item = None
        self.editing_cat = None
        self.history_search_var = ctk.StringVar()
        
        self.render("dash")

    # ============================================================
    # [ฟังก์ชันใหม่] สำหรับปุ่มออกจากระบบ
    # ============================================================
    def logout_action(self):
        if messagebox.askyesno("ยืนยัน", "ต้องการออกจากระบบใช่หรือไม่?"):
            self.controller.show_login_frame()
    # ============================================================

    def menu_btn(self, p, t, page):
        ctk.CTkButton(p, text=t, fg_color="transparent", anchor="w", command=lambda: self.render(page)).pack(fill="x", padx=10, pady=5)

    def render(self, page):
        for w in self.main.winfo_children(): w.destroy()
        if page == "dash": self.render_dashboard()
        elif page == "menu": self.render_menu_editor() 
        elif page == "history": self.render_history()

    def render_dashboard(self):
        ctk.CTkLabel(self.main, text="📊 สรุปยอดขาย (Sales Dashboard)", font=self.controller.font_title).pack(anchor="w", pady=(0, 20))
        periods = ["วันนี้", "สัปดาห์นี้", "เดือนนี้", "ไตรมาสนี้", "ทั้งหมด"]
        self.period_selector = ctk.CTkSegmentedButton(self.main, values=periods, command=self.update_dash_stats); self.period_selector.pack(fill="x", pady=(0, 20)); self.period_selector.set("วันนี้")
        self.stats_container = ctk.CTkFrame(self.main, fg_color="transparent"); self.stats_container.pack(fill="x"); self.stats_container.columnconfigure((0,1,2), weight=1)
        self.lbl_total_sales = self.create_card(self.stats_container, 0, "ยอดขายรวม", "0.00 ฿", COLOR_SUCCESS)
        self.lbl_total_orders = self.create_card(self.stats_container, 1, "จำนวนออเดอร์", "0", COLOR_INFO)
        self.lbl_avg_ticket = self.create_card(self.stats_container, 2, "เฉลี่ยต่อบิล", "0.00 ฿", COLOR_ACCENT_ORANGE)
        self.update_dash_stats("วันนี้")

    def create_card(self, parent, col, title, value, color):
        card = ctk.CTkFrame(parent, fg_color=COLOR_CARD_DARK); card.grid(row=0, column=col, padx=10, sticky="ew")
        ctk.CTkFrame(card, height=5, fg_color=color).pack(fill="x")
        ctk.CTkLabel(card, text=title, text_color="gray").pack(pady=(15,5))
        lbl_val = ctk.CTkLabel(card, text=value, font=("Arial", 28, "bold"), text_color="white"); lbl_val.pack(pady=(0, 20))
        return lbl_val

    def update_dash_stats(self, period):
        now = datetime.datetime.now(); filtered_orders = []
        for order in self.controller.all_orders:
            try:
                dt = datetime.datetime.strptime(order['timestamp'], "%d/%m/%Y %H:%M:%S"); include = False
                if period == "วันนี้":
                    if dt.date() == now.date(): include = True
                elif period == "สัปดาห์นี้": 
                    if dt.isocalendar()[1] == now.isocalendar()[1] and dt.year == now.year: include = True
                elif period == "เดือนนี้":
                    if dt.month == now.month and dt.year == now.year: include = True
                elif period == "ไตรมาสนี้":
                    q_dt = (dt.month - 1) // 3 + 1; q_now = (now.month - 1) // 3 + 1
                    if q_dt == q_now and dt.year == now.year: include = True
                elif period == "ทั้งหมด": include = True
                if include: filtered_orders.append(order)
            except: continue
        total_sales = sum(o['grand_total'] for o in filtered_orders)
        count = len(filtered_orders); avg = total_sales / count if count > 0 else 0
        self.lbl_total_sales.configure(text=f"{total_sales:,.2f} ฿"); self.lbl_total_orders.configure(text=f"{count} รายการ"); self.lbl_avg_ticket.configure(text=f"{avg:,.2f} ฿")

    def render_menu_editor(self):
        ctk.CTkLabel(self.main, text="📝 จัดการสินค้า (เพิ่ม / แก้ไข / สต็อก)", font=self.controller.font_title).pack(anchor="w", pady=(0,10))
        form = ctk.CTkFrame(self.main, fg_color=COLOR_CARD_DARK); form.pack(fill="x", pady=10)
        top_row = ctk.CTkFrame(form, fg_color="transparent"); top_row.pack(fill="x", padx=10, pady=5)
        ctk.CTkLabel(top_row, text="ข้อมูลสินค้า:").pack(side="left")
        self.e_n = ctk.CTkEntry(top_row, placeholder_text="ชื่อสินค้า", width=200); self.e_n.pack(side="left", padx=5)
        self.e_p = ctk.CTkEntry(top_row, placeholder_text="ราคา", width=80); self.e_p.pack(side="left", padx=5)
        self.e_s = ctk.CTkEntry(top_row, placeholder_text="สต็อก", width=80); self.e_s.pack(side="left", padx=5)
        self.e_c = ctk.CTkComboBox(top_row, values=list(MENU.keys())); self.e_c.pack(side="left", padx=5)
        ctk.CTkButton(top_row, text="+ หมวดใหม่", width=80, fg_color=COLOR_BUTTON_SECONDARY, command=self.add_new_category).pack(side="left", padx=5)
        img_row = ctk.CTkFrame(form, fg_color="transparent"); img_row.pack(fill="x", padx=10, pady=5)
        ctk.CTkButton(img_row, text="เลือกรูปภาพ...", width=100, command=self.select_image).pack(side="left")
        self.lbl_img_path = ctk.CTkLabel(img_row, text="ยังไม่เลือกรูป", text_color="gray"); self.lbl_img_path.pack(side="left", padx=10)
        self.btn_save = ctk.CTkButton(img_row, text="บันทึก (+)", command=self.save_menu, width=100, fg_color=COLOR_SUCCESS); self.btn_save.pack(side="right")
        self.btn_cancel_edit = ctk.CTkButton(img_row, text="ยกเลิกแก้ไข", command=self.cancel_edit, width=80, fg_color="gray") 
        self.current_image_path = None 
        ctk.CTkLabel(self.main, text="รายการสินค้า (กด 'แก้ไข' เพื่อปรับสต็อก/ราคา)", text_color="gray", font=self.controller.font_small).pack(anchor="w")
        self.lst = ctk.CTkScrollableFrame(self.main, fg_color="transparent"); self.lst.pack(fill="both", expand=True, pady=10)
        self.load_menu_list()

    def add_new_category(self):
        dialog = ctk.CTkInputDialog(text="กรอกชื่อหมวดหมู่ใหม่:", title="เพิ่มหมวดหมู่")
        new_cat = dialog.get_input()
        if new_cat:
            new_cat = new_cat.strip()
            if new_cat and new_cat not in MENU:
                MENU[new_cat] = []; self.controller.save_data(); self.e_c.configure(values=list(MENU.keys())); self.e_c.set(new_cat); self.load_menu_list() 
            elif new_cat in MENU: messagebox.showerror("Error", "หมวดหมู่นี้มีอยู่แล้ว")

    def select_image(self):
        file_path = filedialog.askopenfilename(filetypes=[("Image Files", "*.png;*.jpg;*.jpeg")])
        if file_path: self.current_image_path = file_path; self.lbl_img_path.configure(text=os.path.basename(file_path))

    def load_menu_list(self):
        for w in self.lst.winfo_children(): w.destroy()
        for cat, items in MENU.items():
            ctk.CTkLabel(self.lst, text=f"📂 {cat}", text_color=COLOR_ACCENT_ORANGE, anchor="w", font=self.controller.font_lg_bold).pack(fill="x", pady=(10,5))
            if not items: ctk.CTkLabel(self.lst, text="(ว่าง)", text_color="gray").pack(anchor="w", padx=20)
            for item in items:
                row = ctk.CTkFrame(self.lst, fg_color=COLOR_CARD_BG); row.pack(fill="x", pady=2)
                row.grid_columnconfigure(0, weight=1); row.grid_columnconfigure(1, weight=0); row.grid_columnconfigure(2, weight=0); row.grid_columnconfigure(3, weight=0)
                stock_status = f"📦 {item.get('stock',0)}"; txt = f"ID:{item['id']} | {item['name']} | {stock_status}"
                ctk.CTkLabel(row, text=txt, anchor="w").grid(row=0, column=0, sticky="ew", padx=10, pady=5)
                ctk.CTkLabel(row, text=f"{item['price']:.2f} บ.", width=80, anchor="e", text_color=COLOR_ACCENT_YELLOW).grid(row=0, column=1, padx=5)
                ctk.CTkButton(row, text="แก้ไข", width=60, height=28, fg_color=COLOR_ACCENT_ORANGE, text_color="black", command=partial(self.load_to_edit, cat, item)).grid(row=0, column=2, padx=5)
                ctk.CTkButton(row, text="ลบ", width=60, height=28, fg_color=COLOR_ERROR, command=partial(self.delete_menu, cat, item)).grid(row=0, column=3, padx=5)

    def load_to_edit(self, cat, item):
        self.editing_item = item; self.editing_cat = cat
        self.e_n.delete(0, "end"); self.e_n.insert(0, item['name'])
        self.e_p.delete(0, "end"); self.e_p.insert(0, str(item['price']))
        self.e_s.delete(0, "end"); self.e_s.insert(0, str(item.get('stock', 0)))
        self.e_c.set(cat); self.lbl_img_path.configure(text=item.get("image") or "ไม่มีรูปใหม่")
        self.current_image_path = None; self.btn_save.configure(text="อัปเดต (💾)", fg_color=COLOR_INFO); self.btn_cancel_edit.pack(side="right", padx=5)

    def cancel_edit(self):
        self.editing_item = None; self.editing_cat = None
        self.e_n.delete(0, "end"); self.e_p.delete(0, "end"); self.e_s.delete(0, "end")
        self.lbl_img_path.configure(text="ยังไม่เลือกรูป"); self.current_image_path = None
        self.btn_save.configure(text="บันทึก (+)", fg_color=COLOR_SUCCESS); self.btn_cancel_edit.pack_forget()

    def save_menu(self):
        name = self.e_n.get(); price_str = self.e_p.get(); stock_str = self.e_s.get(); cat = self.e_c.get()
        if not name or not price_str or not stock_str: return messagebox.showerror("Error", "กรุณากรอกให้ครบทุกช่อง")
        if not cat: return messagebox.showerror("Error", "กรุณาเลือกหมวดหมู่")
        try:
            price = float(price_str); stock = int(stock_str)
            saved_image_name = self.editing_item.get("image") if self.editing_item else None
            if self.current_image_path:
                ext = os.path.splitext(self.current_image_path)[1]; saved_image_name = f"img_{random.randint(1000,9999)}_{datetime.datetime.now().strftime('%H%M%S')}{ext}"
                shutil.copy(self.current_image_path, os.path.join(MENU_PIC_DIR, saved_image_name))
            if self.editing_item:
                self.editing_item['name'] = name; self.editing_item['price'] = price; self.editing_item['stock'] = stock; self.editing_item['image'] = saved_image_name
                if self.editing_cat != cat:
                    MENU[self.editing_cat].remove(self.editing_item)
                    if cat not in MENU: MENU[cat] = []
                    MENU[cat].append(self.editing_item)
                messagebox.showinfo("Updated", f"แก้ไข '{name}' เรียบร้อย"); self.cancel_edit()
            else:
                all_ids = [i['id'] for k in MENU for i in MENU[k]]; new_id = (max(all_ids) if all_ids else 0) + 1
                if cat not in MENU: MENU[cat] = []
                MENU[cat].append({"id": new_id, "name": name, "price": price, "stock": stock, "image": saved_image_name})
                messagebox.showinfo("Saved", f"เพิ่ม '{name}' เรียบร้อย"); self.e_n.delete(0, "end"); self.e_p.delete(0, "end"); self.e_s.delete(0, "end")
            self.controller.save_data(); self.load_menu_list()
        except ValueError: messagebox.showerror("Error", "ราคาและสต็อกต้องเป็นตัวเลข")

    def delete_menu(self, cat, item):
        if messagebox.askyesno("Confirm", f"ยืนยันลบ: {item['name']} ?"): MENU[cat].remove(item); self.controller.save_data(); self.load_menu_list()

#===================================================


    # --- [ส่วนดูสลิปเต็มจอ] ---
    def view_slip_fullscreen(self, slip_path):
        if not os.path.exists(slip_path): return
        
        top = ctk.CTkToplevel(self)
        top.title("ดูสลิปโอนเงิน (Slip Viewer)")
        
        # ตั้งขนาดให้ใหญ่เกือบเต็มจอ (80%)
        screen_w = self.winfo_screenwidth()
        screen_h = self.winfo_screenheight()
        w, h = int(screen_w * 0.5), int(screen_h * 0.85)
        top.geometry(f"{w}x{h}")
        
        try:
            img = Image.open(slip_path)
            img_w, img_h = img.size
            
            # คำนวณ Resize ให้พอดีกรอบ (Aspect Ratio)
            ratio = min(w/img_w, h/img_h)
            new_w = int(img_w * ratio)
            new_h = int(img_h * ratio)
            
            img_resized = img.resize((new_w, new_h), Image.Resampling.LANCZOS)
            ctk_img = ctk.CTkImage(img_resized, size=(new_w, new_h))
            
            lbl = ctk.CTkLabel(top, text="", image=ctk_img)
            lbl.pack(expand=True, fill="both", padx=10, pady=10)
        except Exception as e:
            messagebox.showerror("Error", f"เปิดรูปภาพไม่ได้: {e}")


    # ------------------------------------------------------------------
    
    # ------------------------------------------------------------------
    # แก้ไขใหม่: แยกฟังก์ชันกรองข้อมูลออกมา เพื่อให้เรียกใช้ได้ทั้งจากปฏิทินและช่องพิมพ์
    # ------------------------------------------------------------------
    
    # ==================================================================
    # ส่วนจัดการหน้าประวัติบิล (History) - ฉบับแก้ไขสมบูรณ์
    # ==================================================================
    def render_history(self):
        # 1. ล้างหน้าจอเก่า
        for widget in self.main.winfo_children():
            widget.destroy()

        # 2. หัวข้อ
        ctk.CTkLabel(self.main, text="📜 ประวัติบิลย้อนหลัง & ค้นหา", font=self.controller.font_title).pack(anchor="w", pady=(0,10))

        # 3. ส่วนควบคุม (Control Panel)
        control_frame = ctk.CTkFrame(self.main, fg_color=COLOR_CARD_DARK)
        control_frame.pack(fill="x", pady=10)

        # --- [โซนซ้าย] ปฏิทิน ---
        cal_box = ctk.CTkFrame(control_frame, fg_color="transparent")
        cal_box.pack(side="left", padx=15, pady=10)
        
        ctk.CTkLabel(cal_box, text="📅 จิ้มเลือกวันที่:", font=("Arial", 14, "bold")).pack(anchor="w", pady=(0,5))
        
        now = datetime.datetime.now()
        self.cal = Calendar(cal_box, selectmode='day', date_pattern='dd/mm/yy', 
                            year=now.year, month=now.month, day=now.day)
        self.cal.pack()

        btn_filter_cal = ctk.CTkButton(cal_box, text="🔎 ค้นหา (ตามปฏิทิน)", 
                                        fg_color=COLOR_ACCENT_ORANGE, text_color="black",
                                        command=self.filter_by_date)
        btn_filter_cal.pack(pady=5, fill="x")

        # --- [โซนขวา] พิมพ์ค้นหา (เพิ่มใหม่) ---
        search_box = ctk.CTkFrame(control_frame, fg_color="transparent")
        search_box.pack(side="left", padx=20, fill="y") # วางถัดจากปฏิทิน

        ctk.CTkLabel(search_box, text="⌨️ หรือพิมพ์วันที่เอง:", font=("Arial", 14, "bold")).pack(anchor="w", pady=(0,5))
        ctk.CTkLabel(search_box, text="(รูปแบบ: 03/12/25)", text_color="gray").pack(anchor="w")

        # ช่องกรอกข้อความ
        self.date_entry = ctk.CTkEntry(search_box, placeholder_text="dd/mm/yy", width=200)
        self.date_entry.pack(pady=5)

        # ปุ่มค้นหาแบบพิมพ์
        btn_search_text = ctk.CTkButton(search_box, text="🔎 ค้นหา (ตามที่พิมพ์)", 
                                        fg_color="#17a2b8", # สีฟ้าให้ต่างกันหน่อย
                                        command=self.filter_by_text_input)
        btn_search_text.pack(pady=5, fill="x")

        # เส้นคั่น
        ctk.CTkFrame(search_box, height=2, fg_color="gray").pack(pady=10, fill="x")

        # ปุ่มดูทั้งหมด (Reset)
        btn_show_all = ctk.CTkButton(search_box, text="🔄 ดูทั้งหมด (Reset)", 
                                     fg_color=COLOR_BUTTON_SECONDARY,
                                     command=self.show_all_history)
        btn_show_all.pack(pady=5, fill="x")

        # 4. พื้นที่แสดงรายการ (ตาราง)
        header_frame = ctk.CTkFrame(self.main, height=40, fg_color=COLOR_CARD_DARK)
        header_frame.pack(fill="x", pady=(10,0))
        
        columns = ["เลขที่บิล", "วันที่/เวลา", "ยอดเงิน", "ชำระโดย", "สลิป", "ใบเสร็จ"]
        weights = [2, 2, 1, 1, 1, 1]
        
        for i, col in enumerate(columns):
            header_frame.grid_columnconfigure(i, weight=weights[i])
            ctk.CTkLabel(header_frame, text=col, font=("Arial", 12, "bold")).grid(row=0, column=i, sticky="ew", pady=10)

        self.history_scroll = ctk.CTkScrollableFrame(self.main, fg_color="transparent")
        self.history_scroll.pack(fill="both", expand=True)

        self.show_all_history()

    # --- ฟังก์ชันค้นหาด้วยการพิมพ์ (เพิ่มใหม่) ---
    def filter_by_text_input(self):
        txt = self.date_entry.get().strip() # ดึงค่าจากช่องพิมพ์
        if not txt:
            messagebox.showwarning("แจ้งเตือน", "กรุณาพิมพ์วันที่ก่อนค้นหา")
            return
        
        filtered = []
        for order in self.controller.all_orders:
            # ค้นหาแบบ "มีคำนี้อยู่ในวันที่" (พิมพ์แค่ 12/25 ก็เจอ)
            if txt in order.get('date_short', ''): 
                filtered.append(order)
        
        self.update_history_list(filtered)

    # --- ฟังก์ชันค้นหาด้วยปฏิทิน ---
    def filter_by_date(self):
        selected_date = self.cal.get_date()
        filtered = [o for o in self.controller.all_orders if o.get('date_short') == selected_date]
        self.update_history_list(filtered)

    # --- แสดงทั้งหมด ---
    def show_all_history(self):
        self.date_entry.delete(0, "end") # ล้างช่องพิมพ์ด้วย
        self.update_history_list(self.controller.all_orders)

    # --- วาดตาราง ---
    def update_history_list(self, orders_data):
        for w in self.history_scroll.winfo_children(): w.destroy()

        if not orders_data:
            ctk.CTkLabel(self.history_scroll, text="ไม่พบข้อมูลที่ค้นหา", text_color="orange", font=("Arial", 16)).pack(pady=50)
            return

        orders_sorted = sorted(orders_data, key=lambda x: x['doc_id'], reverse=True)
        weights = [2, 2, 1, 1, 1, 1]

        # Popup Function
        def open_popup(mode, data):
            top = ctk.CTkToplevel(self)
            top.title("รายละเอียด")
            top.geometry("400x600" if mode == "bill" else "450x650")
            top.attributes("-topmost", True)
            
            if mode == "bill":
                txt = f"BILL ID: {data.get('doc_id')}\nDATE: {data.get('date_short')} {data.get('time_short')}\n" + "-"*35 + "\n"
                for item in data.get('items', []):
                    txt += f"{item.get('name'):<20} x{item.get('qty'):<2} {item.get('total'):>7,.2f}\n"
                txt += "-"*35 + f"\nTOTAL: {data.get('grand_total'):,.2f} THB"
                tb = ctk.CTkTextbox(top, font=("Courier New", 12)); tb.pack(fill="both", expand=True, padx=10, pady=10)
                tb.insert("1.0", txt); tb.configure(state="disabled")

            elif mode == "slip":
                img_path = os.path.join(SLIP_DIR, data)
                if os.path.exists(img_path):
                    try:
                        pil_img = Image.open(img_path)
                        base_width = 400
                        w_percent = (base_width / float(pil_img.size[0]))
                        h_size = int((float(pil_img.size[1]) * float(w_percent)))
                        pil_img = pil_img.resize((base_width, h_size), Image.Resampling.LANCZOS)
                        ctk_img = ctk.CTkImage(light_image=pil_img, dark_image=pil_img, size=(base_width, h_size))
                        lbl = ctk.CTkLabel(top, text="", image=ctk_img); lbl.image = ctk_img; lbl.pack(pady=10)
                    except Exception as e: ctk.CTkLabel(top, text=f"Error: {e}").pack(pady=20)
                else: ctk.CTkLabel(top, text="ไม่พบไฟล์รูปภาพ").pack(pady=20)

        # Loop Create Rows
        for i, order in enumerate(orders_sorted):
            row = ctk.CTkFrame(self.history_scroll, height=40, fg_color=COLOR_CARD_BG)
            row.pack(fill="x", pady=2)
            for j in range(6): row.grid_columnconfigure(j, weight=weights[j])

            ctk.CTkLabel(row, text=order.get('doc_id', '-')).grid(row=0, column=0, pady=8)
            ctk.CTkLabel(row, text=f"{order.get('date_short')} {order.get('time_short')}", text_color="gray").grid(row=0, column=1)
            ctk.CTkLabel(row, text=f"{order.get('grand_total', 0):,.2f}", text_color=COLOR_ACCENT_YELLOW).grid(row=0, column=2)
            ctk.CTkLabel(row, text=order.get('payment_method', '-')).grid(row=0, column=3)
            
            if order.get('slip_image'):
                ctk.CTkButton(row, text="📷 รูป", width=60, height=25, fg_color="#17a2b8", 
                              command=lambda d=order['slip_image']: open_popup("slip", d)).grid(row=0, column=4, padx=5)
            else: ctk.CTkLabel(row, text="-").grid(row=0, column=4)

            ctk.CTkButton(row, text="📄 บิล", width=60, height=25, fg_color=COLOR_ACCENT_ORANGE, text_color="black",
                          command=lambda d=order: open_popup("bill", d)).grid(row=0, column=5, padx=5)
# =========================================================
if __name__ == "__main__":
    app = TofuShopApp()
    app.protocol("WM_DELETE_WINDOW", app.on_close)
    app.mainloop()