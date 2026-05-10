import customtkinter as ctk
import tkinter as tk
from tkinter import messagebox, filedialog
import sqlite3
from datetime import datetime
import calendar
import os
from PIL import Image

# استيراد مكتبات الـ PDF
from reportlab.lib.pagesizes import A4, landscape
from reportlab.lib import colors
from reportlab.platypus import SimpleDocTemplate, Table, TableStyle, Paragraph, Spacer, Image as RLImage
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.pdfbase import pdfmetrics

try:
    import arabic_reshaper
    from bidi.algorithm import get_display
    ARABIC_SUPPORT = True
except ImportError:
    ARABIC_SUPPORT = False

ctk.set_appearance_mode("dark")

# وظيفة لإصلاح النصوص العربية لتظهر بشكل صحيح في الـ PDF
def fix_arabic(text):
    if not ARABIC_SUPPORT or not text:
        return text
    try:
        reshaped_text = arabic_reshaper.reshape(str(text))
        return get_display(reshaped_text)
    except Exception:
        return text

# تسجيل الخطوط العربية بطريقة آمنة لتفادي أخطاء استخراج الـ PDF
FONT_REGULAR = 'Helvetica'
FONT_BOLD = 'Helvetica-Bold'
try:
    arial_path = 'C:\\Windows\\Fonts\\arial.ttf'
    arial_bold_path = 'C:\\Windows\\Fonts\\arialbd.ttf'
    if os.path.exists(arial_path) and os.path.exists(arial_bold_path):
        pdfmetrics.registerFont(TTFont('ArabicFont', arial_path))
        pdfmetrics.registerFont(TTFont('ArabicFont-Bold', arial_bold_path))
        FONT_REGULAR = 'ArabicFont'
        FONT_BOLD = 'ArabicFont-Bold'
except Exception:
    pass 

class PointageApp(ctk.CTk):
    def __init__(self):
        super().__init__()
        
        self.title("UNITÉ TREFAL REGHAIA - نظام توثيق الحضور")
        self.geometry("1300x850")
        
        self.logo_path = "lOGO-trefal.png"
        self.logo1_pdf = "logo 1.png"
        self.logo2_pdf = "logo 2.png"
        
        self.leaders = {
            "aissa": {"name": "عيسى حمادي - Aissa Hammadi", "team": "Equipe A", "atelier": "Tréfilage"},
            "faycel": {"name": "فيصل صالحي - Faycel Salhi", "team": "Equipe A", "atelier": "TS"},
            "morad": {"name": "مراد علوان - Morad Alouan", "team": "Equipe B", "atelier": "Tréfilage"},
            "mustapha": {"name": "مصطفى مقران - Mustapha Mokrane", "team": "Equipe B", "atelier": "TS"}
        }

        self.status_codes = {
            "X": {"label": "حاضر (X)", "color": "#27ae60"},
            "AA": {"label": "غياب مبرر (AA)", "color": "#f39c12"},
            "ANA": {"label": "غياب غير مبرر (ANA)", "color": "#e74c3c"},
            "AM": {"label": "عطلة مرضية (AM)", "color": "#8e44ad"},
            "AT": {"label": "حادث عمل (AT)", "color": "#c0392b"},
            "CL": {"label": "عطلة قانونية (CL)", "color": "#2980b9"},
            "RK": {"label": "استرجاع (RK)", "color": "#16a085"}
        }

        self.init_db()
        self.show_login_screen()

    def init_db(self):
        self.conn = sqlite3.connect('pointage_trefal.db', check_same_thread=False)
        self.cursor = self.conn.cursor()
        self.cursor.execute('''CREATE TABLE IF NOT EXISTS workers (id INTEGER PRIMARY KEY, name TEXT, leader_id TEXT)''')
        self.cursor.execute('''CREATE TABLE IF NOT EXISTS attendance (worker_id INTEGER, year INTEGER, month INTEGER, day INTEGER, status TEXT, PRIMARY KEY (worker_id, year, month, day))''')
        self.cursor.execute('''CREATE TABLE IF NOT EXISTS settings (key TEXT PRIMARY KEY, value TEXT)''')
        
        self.cursor.execute("SELECT value FROM settings WHERE key='password'")
        res = self.cursor.fetchone()
        if not res:
            self.cursor.execute("INSERT INTO settings (key, value) VALUES ('password', '1234')")
            self.password = "1234"
        else:
            self.password = res[0]

        # 🔥 حذف أسماء الرؤساء من قائمة العمال إذا تم حفظهم بالخطأ في الجلسات السابقة
        self.cursor.execute("DELETE FROM workers WHERE name IN ('Faycel Salhi', 'Mustapha Mokrane')")
            
        # --- إضافة العمال تلقائياً ---
        default_workers = {
            "aissa": [
                "Kouicem Azeddine", "Berkoune Mustapha", "Mezioudane Rabah", "Ouargli Raouf", 
                "Sadaoui Youcef", "Tagaoumanane Krimo", "Birem Khaled", "Benouadah Amir", 
                "Salhi Mohamed", "Hanniche Abdelkader", "Boucena Karim", "Kaci Yacine"
            ],
            "faycel": [
                "Rafik Ghoumrassi", "Rabie Guendou", "Imad Nadji", 
                "Ahmed Bounoughaz", "Amine Hassani", "Sidali Amara", "Ryad Mekidich", 
                "Hichem Rouba", "Abdelallah Asaal", "Azzedine Alouane", "Wahid", 
                "Karim Boudris", "Youssef Gernoumieh"
            ],
            "morad": [
                "Cherief Amar", "Boutarfa Mohamed", "Touhami Youcef", "Boudissa Fodil", 
                "Tlemcani Ali", "Lazib Yacine", "Rahmoun Mohamed", "Sellam Abdelmoula", 
                "Hammoudi Lakhder", "Haouache Fouad", "Hirache Billel", "Gharbi Mohamed", 
                "Bouazouni Zakaria"
            ],
            "mustapha": [
                "Atman Ammari", "Khemici Boualem", "Nasrdin Lazaar",
                "Aziz Bodhos", "Kamel Bahri", "Smail Tahmi", "Omar bin Amer",
                "Mourad Cherief", "Mohamed Cheta", "Mohamed Borabaa", "Sidali Nasri",
                "Abdelhak Draoui", "Said Lalouch", "Djamel Louans"
            ]
        }
        
        for leader_id, workers_list in default_workers.items():
            for worker_name in workers_list:
                self.cursor.execute("SELECT id FROM workers WHERE name=? AND leader_id=?", (worker_name, leader_id))
                if not self.cursor.fetchone():
                    self.cursor.execute("INSERT INTO workers (name, leader_id) VALUES (?, ?)", (worker_name, leader_id))
        # -----------------------------------
        
        self.conn.commit()

    def show_login_screen(self):
        self.login_frame = ctk.CTkFrame(self, fg_color="#0F0F0F")
        self.login_frame.pack(expand=True, fill="both")
        
        box = ctk.CTkFrame(self.login_frame, width=450, height=550, corner_radius=25, border_width=2, border_color="#E67E22", fg_color="#1A1A1A")
        box.place(relx=0.5, rely=0.5, anchor="center")
        
        try:
            img = Image.open(self.logo_path)
            logo = ctk.CTkImage(img, size=(130, 130))
            ctk.CTkLabel(box, image=logo, text="").pack(pady=(30, 10))
        except: pass
        
        ctk.CTkLabel(box, text="UNITÉ TREFAL", font=("Arial", 28, "bold"), text_color="#FFFFFF").pack()
        ctk.CTkLabel(box, text="Système de Pointage", font=("Arial", 16), text_color="#E67E22").pack(pady=(0, 20))
        
        self.pass_entry = ctk.CTkEntry(box, show="*", width=280, height=45, placeholder_text="كلمة المرور", justify="center", font=("Arial", 18), corner_radius=10)
        self.pass_entry.pack(pady=15)
        
        ctk.CTkButton(box, text="تسجيل الدخول", fg_color="#E67E22", hover_color="#D35400", width=280, height=45, font=("Arial", 18, "bold"), command=self.check_login, corner_radius=10).pack(pady=10)
        ctk.CTkButton(box, text="⚙️ تغيير كلمة المرور", fg_color="transparent", text_color="#95A5A6", hover_color="#2C3E50", command=self.change_password_dialog).pack(pady=10)

    def change_password_dialog(self):
        pwd_window = ctk.CTkToplevel(self)
        pwd_window.title("تغيير كلمة المرور")
        pwd_window.geometry("400x450")
        pwd_window.transient(self) 
        pwd_window.grab_set() 

        ctk.CTkLabel(pwd_window, text="تغيير كلمة المرور", font=("Arial", 22, "bold"), text_color="#E67E22").pack(pady=(30, 20))

        old_pass_entry = ctk.CTkEntry(pwd_window, show="*", placeholder_text="كلمة المرور الحالية", width=300, height=40, justify="center")
        old_pass_entry.pack(pady=10)

        new_pass_entry = ctk.CTkEntry(pwd_window, show="*", placeholder_text="كلمة المرور الجديدة", width=300, height=40, justify="center")
        new_pass_entry.pack(pady=10)

        confirm_pass_entry = ctk.CTkEntry(pwd_window, show="*", placeholder_text="تأكيد كلمة المرور الجديدة", width=300, height=40, justify="center")
        confirm_pass_entry.pack(pady=10)

        def save_new_password():
            if old_pass_entry.get() != self.password:
                messagebox.showerror("خطأ", "كلمة المرور الحالية غير صحيحة!", parent=pwd_window)
                return
            if new_pass_entry.get() != confirm_pass_entry.get():
                messagebox.showerror("خطأ", "كلمات المرور الجديدة غير متطابقة!", parent=pwd_window)
                return
            if len(new_pass_entry.get()) < 1:
                messagebox.showerror("خطأ", "لا يمكن ترك كلمة المرور فارغة!", parent=pwd_window)
                return

            self.password = new_pass_entry.get()
            self.cursor.execute("UPDATE settings SET value=? WHERE key='password'", (self.password,))
            self.conn.commit()
            messagebox.showinfo("نجاح", "تم تغيير كلمة المرور بنجاح!", parent=pwd_window)
            pwd_window.destroy()

        ctk.CTkButton(pwd_window, text="حفظ التغييرات", fg_color="#27ae60", hover_color="#2ecc71", font=("Arial", 16, "bold"), height=40, width=300, command=save_new_password).pack(pady=20)

    def check_login(self):
        if self.pass_entry.get() == self.password:
            self.login_frame.destroy()
            self.setup_main_interface()
        else:
            messagebox.showerror("خطأ", "كلمة المرور غير صحيحة!")

    def setup_main_interface(self):
        self.main_view = ctk.CTkFrame(self, fg_color="#121212")
        self.main_view.pack(expand=True, fill="both")
        self.show_dashboard()
        ctk.CTkLabel(self, text="Brahim Lazaar — بـراهـيـم لـزعـر", font=("Garamond", 28, "bold"), text_color="#E67E22").place(relx=0.98, rely=0.98, anchor="se")

    def show_dashboard(self):
        for widget in self.main_view.winfo_children(): widget.destroy()
        
        header = ctk.CTkFrame(self.main_view, fg_color="#E67E22", height=80, corner_radius=0)
        header.pack(fill="x")
        ctk.CTkLabel(header, text="لوحة تحكم رؤساء الفرق - Tableaux de Bord", font=("Arial", 26, "bold"), text_color="#FFFFFF").pack(pady=20)

        chef_frame = ctk.CTkFrame(self.main_view, fg_color="transparent")
        chef_frame.pack(fill="x", pady=(25, 0))
        ctk.CTkLabel(chef_frame, text="👨‍💼 Chef de Section : Brahim Lazaar", font=("Arial", 24, "bold"), text_color="#E67E22").pack()
        ctk.CTkFrame(chef_frame, height=2, width=400, fg_color="#E67E22").pack(pady=5)

        container = ctk.CTkFrame(self.main_view, fg_color="transparent")
        container.pack(expand=True, fill="both", padx=60, pady=20)

        frame_a = ctk.CTkFrame(container, fg_color="#2C3E50", corner_radius=20, border_width=2, border_color="#E67E22")
        frame_a.pack(side="right", expand=True, fill="both", padx=20, pady=10)
        ctk.CTkLabel(frame_a, text="Equipe A (الفرقة أ)", font=("Arial", 22, "bold"), text_color="#F1C40F").pack(pady=20)
        self.create_leader_card(frame_a, "aissa")
        self.create_leader_card(frame_a, "faycel")

        frame_b = ctk.CTkFrame(container, fg_color="#2C3E50", corner_radius=20, border_width=2, border_color="#E67E22")
        frame_b.pack(side="left", expand=True, fill="both", padx=20, pady=10)
        ctk.CTkLabel(frame_b, text="Equipe B (الفرقة ب)", font=("Arial", 22, "bold"), text_color="#F1C40F").pack(pady=20)
        self.create_leader_card(frame_b, "morad")
        self.create_leader_card(frame_b, "mustapha")

    def create_leader_card(self, parent, leader_id):
        info = self.leaders[leader_id]
        card = ctk.CTkFrame(parent, fg_color="#34495E", corner_radius=15, border_width=1, border_color="#7F8C8D")
        card.pack(fill="x", padx=35, pady=15)
        
        ctk.CTkLabel(card, text=f"👤 {info['name']}", font=("Arial", 18, "bold"), text_color="#ECF0F1").pack(pady=(15, 5))
        ctk.CTkLabel(card, text=f"Atelier: {info['atelier']}", font=("Arial", 15), text_color="#BDC3C7").pack(pady=(0, 15))
        
        ctk.CTkButton(card, text="فتح سجل الحضور ➔", fg_color="#E67E22", hover_color="#D35400", 
                      font=("Arial", 15, "bold"), height=42, corner_radius=10, 
                      command=lambda: self.open_attendance_sheet(leader_id)).pack(pady=(0, 20), padx=20, fill="x")

    def open_attendance_sheet(self, leader_id):
        self.current_leader = leader_id
        now = datetime.now()
        self.sel_year = ctk.StringVar(value=str(now.year))
        self.sel_month = ctk.StringVar(value=str(now.month))
        self.build_attendance_ui()

    def build_attendance_ui(self):
        for widget in self.main_view.winfo_children(): widget.destroy()
        info = self.leaders[self.current_leader]
        
        header = ctk.CTkFrame(self.main_view, fg_color="#E67E22", height=80, corner_radius=0)
        header.pack(fill="x")
        
        ctk.CTkButton(header, text="🔙 عودة للرئيسية", command=self.show_dashboard, fg_color="#1A1A1A", hover_color="#333333", font=("Arial", 14, "bold")).pack(side="right", padx=20, pady=20)
        ctk.CTkLabel(header, text=f"سجل حضور: {info['name']}", font=("Arial", 22, "bold"), text_color="#FFFFFF").pack(side="left", padx=30, pady=20)
        
        toolbar = ctk.CTkFrame(self.main_view, fg_color="#111827", corner_radius=10)
        toolbar.pack(fill="x", padx=20, pady=15, ipady=5)
        
        date_frame = ctk.CTkFrame(toolbar, fg_color="transparent")
        date_frame.pack(side="right", padx=20)
        ctk.CTkLabel(date_frame, text="التاريخ:", font=("Arial", 16, "bold")).pack(side="right", padx=10)
        
        years = [str(y) for y in range(2024, 2035)]
        ctk.CTkOptionMenu(date_frame, values=years, variable=self.sel_year, width=100, command=lambda _: self.refresh_grid()).pack(side="right", padx=5)
        
        months = [str(m) for m in range(1, 13)]
        ctk.CTkOptionMenu(date_frame, values=months, variable=self.sel_month, width=80, command=lambda _: self.refresh_grid()).pack(side="right", padx=5)

        ctk.CTkButton(toolbar, text="🖨️ طباعة الورقة (PDF)", fg_color="#2980b9", hover_color="#2471A3", font=("Arial", 14, "bold"), command=self.export_attendance_pdf).pack(side="left", padx=15)
        ctk.CTkButton(toolbar, text="🗑️ تصفير كل الشهر", fg_color="#C0392B", hover_color="#A93226", font=("Arial", 14, "bold"), command=self.clear_all_month).pack(side="left", padx=15)

        # 🔥 إنشاء حاوية مخصصة للسكرول العمودي والأفقي معاً باستخدام Canvas
        self.grid_container = ctk.CTkFrame(self.main_view, fg_color="#1A1A1A", corner_radius=10)
        self.grid_container.pack(expand=True, fill="both", padx=20, pady=10)
        
        self.canvas = tk.Canvas(self.grid_container, bg="#1A1A1A", highlightthickness=0)
        self.v_scrollbar = ctk.CTkScrollbar(self.grid_container, orientation="vertical", command=self.canvas.yview)
        self.h_scrollbar = ctk.CTkScrollbar(self.grid_container, orientation="horizontal", command=self.canvas.xview)
        
        self.inner_grid = ctk.CTkFrame(self.canvas, fg_color="#1A1A1A")
        self.canvas.create_window((0, 0), window=self.inner_grid, anchor="nw")
        
        # تحديث منطقة السكرول عند تغير حجم الإطار الداخلي
        self.inner_grid.bind("<Configure>", lambda e: self.canvas.configure(scrollregion=self.canvas.bbox("all")))
        self.canvas.configure(yscrollcommand=self.v_scrollbar.set, xscrollcommand=self.h_scrollbar.set)
        
        self.h_scrollbar.pack(side="bottom", fill="x")
        self.v_scrollbar.pack(side="left", fill="y") # نقلته لليسار كما في التطبيقات العربية، يمكنك إرجاعه لـ right إذا أردت
        self.canvas.pack(side="left", fill="both", expand=True)
        
        # ربط عجلة الماوس لتسهيل النزول والصعود
        self.canvas.bind_all("<MouseWheel>", self._on_mousewheel)

        self.refresh_grid()

    def _on_mousewheel(self, event):
        if self.canvas.winfo_ismapped():
            self.canvas.yview_scroll(int(-1*(event.delta/120)), "units")

    def refresh_grid(self):
        for widget in self.inner_grid.winfo_children(): widget.destroy()

        y = int(self.sel_year.get())
        m = int(self.sel_month.get())
        days_in_month = calendar.monthrange(y, m)[1]

        font_header = ("Arial", 14, "bold")
        font_worker = ("Arial", 14)
        font_cell = ("Arial", 12, "bold")

        ctk.CTkLabel(self.inner_grid, text="الإجراء", width=50, font=font_header, text_color="#E67E22").grid(row=0, column=0, padx=5, pady=10)
        ctk.CTkLabel(self.inner_grid, text="الاسم واللقب / Nom et Prénom", width=250, anchor="w", font=font_header, text_color="#E67E22").grid(row=0, column=1, padx=5, pady=10)
        
        for d in range(1, days_in_month + 1):
            ctk.CTkLabel(self.inner_grid, text=str(d), width=38, height=30, font=font_cell, fg_color="#374151", text_color="#FFFFFF", corner_radius=5).grid(row=0, column=d+1, padx=2, pady=10)

        self.cursor.execute("SELECT id, name FROM workers WHERE leader_id=?", (self.current_leader,))
        workers = self.cursor.fetchall()

        self.cursor.execute("""
            SELECT worker_id, day, status FROM attendance 
            WHERE year=? AND month=? AND worker_id IN (SELECT id FROM workers WHERE leader_id=?)
        """, (y, m, self.current_leader))
        
        attendance_map = {(row[0], row[1]): row[2] for row in self.cursor.fetchall()}

        for row_idx, worker in enumerate(workers, start=1):
            w_id, w_name = worker
            ctk.CTkButton(self.inner_grid, text="🧹", width=40, fg_color="#7F8C8D", hover_color="#E74C3C", command=lambda w=w_id: self.clear_worker_month(w)).grid(row=row_idx, column=0, padx=5, pady=2)
            ctk.CTkLabel(self.inner_grid, text=w_name, width=250, anchor="w", font=font_worker, text_color="#E5E7EB").grid(row=row_idx, column=1, padx=5, pady=2)
            
            for d in range(1, days_in_month + 1):
                current_status = attendance_map.get((w_id, d), "")
                
                btn_color = self.status_codes[current_status]["color"] if current_status in self.status_codes else "#374151"
                btn_text = current_status if current_status else "-"
                
                btn = ctk.CTkButton(self.inner_grid, text=btn_text, width=38, height=35, fg_color=btn_color, hover_color="#95A5A6", font=font_cell, corner_radius=5)
                btn.configure(command=lambda w=w_id, day=d, b=btn: self.quick_present(w, day, b))
                
                # ربط الزر الأيمن بالنافذة المنبثقة المخصصة
                btn.bind("<Button-3>", lambda event, w=w_id, day=d, b=btn: self.open_status_popup(event, w, day, b))
                
                btn.grid(row=row_idx, column=d+1, padx=2, pady=3)

    # ----------------------------------------------------
    # النافذة المنبثقة الجديدة لتحديد الأعذار
    # ----------------------------------------------------
    def open_status_popup(self, event, worker_id, day, button_widget):
        if hasattr(self, "current_popup") and self.current_popup is not None and self.current_popup.winfo_exists():
            self.current_popup.destroy()

        popup = ctk.CTkToplevel(self)
        self.current_popup = popup
        popup.title("تحديد العذر")
        popup.geometry("300x450") # تقليص الحجم قليلاً بعد إزالة زر المسح
        popup.transient(self)
        popup.grab_set() 

        x = popup.winfo_pointerx()
        y = popup.winfo_pointery()
        popup.geometry(f"+{x}+{y}")

        ctk.CTkLabel(popup, text=f"تسجيل حالة يوم {day}", font=("Arial", 22, "bold"), text_color="#FFFFFF").pack(pady=(20, 15))

        for code, info in self.status_codes.items():
            if code == "X": continue 
            btn = ctk.CTkButton(popup, text=info["label"], fg_color=info["color"], 
                                hover_color="#34495E", font=("Arial", 16, "bold"), height=42,
                                command=lambda c=code: self.apply_status_from_popup(worker_id, day, c, button_widget, popup))
            btn.pack(pady=7, padx=20, fill="x")

    def apply_status_from_popup(self, worker_id, day, code, button_widget, popup):
        self.update_db_and_ui(worker_id, day, code, button_widget)
        popup.destroy()
    # ----------------------------------------------------

    def quick_present(self, worker_id, day, button_widget):
        if button_widget.cget("text") == "X":
            self.update_db_and_ui(worker_id, day, "", button_widget)
        else:
            self.update_db_and_ui(worker_id, day, "X", button_widget)

    def update_db_and_ui(self, worker_id, day, code, button_widget):
        y = int(self.sel_year.get())
        m = int(self.sel_month.get())
        if code == "":
            self.cursor.execute("DELETE FROM attendance WHERE worker_id=? AND year=? AND month=? AND day=?", (worker_id, y, m, day))
            btn_text = "-"
            btn_color = "#374151"
        else:
            self.cursor.execute("INSERT OR REPLACE INTO attendance (worker_id, year, month, day, status) VALUES (?, ?, ?, ?, ?)", (worker_id, y, m, day, code))
            btn_text = code
            btn_color = self.status_codes[code]["color"]
        self.conn.commit()
        button_widget.configure(text=btn_text, fg_color=btn_color)

    def clear_worker_month(self, worker_id):
        if messagebox.askyesno("تأكيد", "هل أنت متأكد من تصفير هذا العامل في هذا الشهر؟"):
            y = int(self.sel_year.get())
            m = int(self.sel_month.get())
            self.cursor.execute("DELETE FROM attendance WHERE worker_id=? AND year=? AND month=?", (worker_id, y, m))
            self.conn.commit()
            self.refresh_grid()

    def clear_all_month(self):
        if messagebox.askyesno("تأكيد خطير", "هل أنت متأكد من مسح جميع الحضور لكل العمال في هذا الشهر؟"):
            y = int(self.sel_year.get())
            m = int(self.sel_month.get())
            self.cursor.execute("DELETE FROM attendance WHERE year=? AND month=? AND worker_id IN (SELECT id FROM workers WHERE leader_id=?)", (y, m, self.current_leader))
            self.conn.commit()
            self.refresh_grid()

    def export_attendance_pdf(self):
        leader_id = self.current_leader
        info = self.leaders[leader_id]
        y = int(self.sel_year.get())
        m = int(self.sel_month.get())
        month_str = f"{m:02d}-{y}"
        
        path = filedialog.asksaveasfilename(defaultextension=".pdf", initialfile=f"Pointage_{leader_id}_{month_str}.pdf")
        if not path: return

        try:
            doc = SimpleDocTemplate(path, pagesize=landscape(A4), rightMargin=15, leftMargin=15, topMargin=20, bottomMargin=20)
            elements = []
            
            title_style = ParagraphStyle(name='Title', fontName=FONT_BOLD, fontSize=13, alignment=1, textColor=colors.HexColor("#2C3E50"))
            norm_style = ParagraphStyle(name='Norm', fontName=FONT_REGULAR, fontSize=10, alignment=1)
            
            safe_leader_name = fix_arabic(info['name'])
            safe_atelier = fix_arabic(info['atelier'])
            
            header_text = f"<b>UNITÉ TREFAL REGHAIA</b><br/>RELEVE DES HEURES DE TRAVAIL EFFECTUEES<br/>Atelier: {safe_atelier} | Equipe: {info['team']} | Chef: {safe_leader_name}<br/>Mois: {month_str}"
            
            img1 = RLImage(self.logo1_pdf, width=100, height=100) if os.path.exists(self.logo1_pdf) else ""
            img2 = RLImage(self.logo2_pdf, width=100, height=100) if os.path.exists(self.logo2_pdf) else ""
            
            header_data = [[img1, Paragraph(header_text, title_style), img2]]
            ht = Table(header_data, colWidths=[130, 540, 130]) 
            ht.setStyle(TableStyle([('ALIGN', (0,0), (-1,-1), 'CENTER'), ('VALIGN', (0,0), (-1,-1), 'MIDDLE')]))
            elements.append(ht)
            elements.append(Spacer(1, 15))

            days_in_month = calendar.monthrange(y, m)[1]
            header_row = ['N°', 'Nom et Prénom'] + [str(d) for d in range(1, days_in_month + 1)] + ['AM', 'AT', 'CL', 'RK', 'Obs']
            table_data = [header_row]

            self.cursor.execute("SELECT id, name FROM workers WHERE leader_id=?", (leader_id,))
            workers = self.cursor.fetchall()

            for idx, worker in enumerate(workers, start=1):
                safe_worker_name = fix_arabic(worker[1])
                row = [str(idx), safe_worker_name]
                stats = {k: 0 for k in ['AM', 'AT', 'CL', 'RK']}
                for d in range(1, days_in_month + 1):
                    self.cursor.execute("SELECT status FROM attendance WHERE worker_id=? AND year=? AND month=? AND day=?", (worker[0], y, m, d))
                    res = self.cursor.fetchone()
                    status = res[0] if res and res[0] else ""
                    row.append(status)
                    if status in stats: stats[status] += 1
                row.extend([str(stats['AM']) if stats['AM']>0 else "", str(stats['AT']) if stats['AT']>0 else "", 
                            str(stats['CL']) if stats['CL']>0 else "", str(stats['RK']) if stats['RK']>0 else "", ""])
                table_data.append(row)

            col_widths = [20, 120] + [16] * days_in_month + [20, 20, 20, 20, 30]
            t = Table(table_data, colWidths=col_widths)
            
            t.setStyle(TableStyle([
                ('ALIGN', (0, 0), (-1, -1), 'CENTER'),
                ('VALIGN', (0, 0), (-1, -1), 'MIDDLE'),
                ('FONTNAME', (0, 0), (-1, -1), FONT_REGULAR),
                ('FONTSIZE', (0, 0), (-1, -1), 8),
                ('GRID', (0, 0), (-1, -1), 0.5, colors.HexColor("#34495E")),
                ('BACKGROUND', (0, 0), (-1, 0), colors.HexColor("#2C3E50")),
                ('TEXTCOLOR', (0, 0), (-1, 0), colors.white),
                ('FONTNAME', (0, 0), (-1, 0), FONT_BOLD),
                ('BACKGROUND', (0, 1), (1, -1), colors.HexColor("#F8F9F9")),
                ('TEXTCOLOR', (0, 1), (1, -1), colors.black),
            ]))
            elements.append(t)
            elements.append(Spacer(1, 20))

            legend_text = fix_arabic("AA: Abs. Autorisée | ANA: Abs. Non Autorisée | AM: Arrêt Maladie | AT: Acc. Travail | CL: Congé légal | RK: Récupération")
            
            visa_text = f"<b>Visa du Chef d'équipe:</b><br/>{safe_leader_name}"
            footer_data = [[Paragraph(legend_text, norm_style), Paragraph(visa_text, title_style)]]
            ft = Table(footer_data, colWidths=[550, 250])
            elements.append(ft)

            doc.build(elements)
            messagebox.showinfo("نجاح", "تم تصدير ورقة الحضور بنجاح مع إصلاح الخط العربي وتكبير الشعارات!")
            os.startfile(path)
            
        except Exception as e:
            error_msg = str(e)
            if "latin-1" in error_msg or "Unicode" in error_msg:
                messagebox.showerror("خطأ في ترميز اللغة", "حدث خطأ في الطباعة بسبب الحروف العربية. الرجاء التأكد من تثبيت مكتبات (arabic-reshaper و python-bidi) وتوفر خط Arial في النظام.")
            else:
                messagebox.showerror("خطأ", f"حدث خطأ أثناء الطباعة:\n{e}")

if __name__ == "__main__":
    app = PointageApp()
    app.mainloop()