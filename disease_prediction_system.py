import os
import re
import hashlib
import tkinter as tk
from tkinter import ttk, messagebox
from datetime import datetime

import pandas as pd
from sklearn.ensemble import RandomForestClassifier
import mysql.connector


DB_CONFIG = {
    "host": "localhost",
    "user": "root",
    "password": "root@123",      
    "database": "disease_prediction",
}

TRAIN_CSV = r"C:\Users\shrey\Documents\datasets\Training.csv"
TEST_CSV = r"C:\Users\shrey\Documents\datasets\Testing.csv"

#  THEME

MAROON = "#6E0D25"
MAROON_DARK = "#3F0715"
GOLD = "#C9A227"
LIGHT = "#FBF0EE"
WHITE = "#FFFFFF"
TEXT = "#2A1015"
MUTED = "#7A5F63"
FONT = "Segoe UI"

# ======================================================================
#  HEALTH GUIDANCE  (general information only - not medical advice)
# ======================================================================
EMERGENCY = {"Heart attack", "Paralysis (brain hemorrhage)"}

GUIDANCE = {
    "AIDS": "Consult a doctor or HIV clinic for testing and treatment; antiretroviral therapy is effective. Avoid sharing needles and practise safe sex.",
    "Acne": "Wash your face gently twice a day, avoid squeezing pimples and oily cosmetics. See a dermatologist if it is severe or persistent.",
    "Alcoholic hepatitis": "Stop alcohol completely, eat a nutritious diet and see a doctor soon for a liver evaluation.",
    "Allergy": "Identify and avoid your triggers, keep surroundings dust-free and ask a doctor about antihistamines. Seek urgent help for breathing difficulty or facial swelling.",
    "Arthritis": "Gentle exercise, warm compresses and a healthy weight can help. See a doctor for proper diagnosis and treatment.",
    "Bronchial Asthma": "Avoid triggers like dust, smoke and cold air and keep your prescribed inhaler handy. Seek urgent care if breathing becomes difficult.",
    "Cervical spondylosis": "Maintain good posture, avoid long hours of neck strain and do neck exercises as advised. Consult an orthopaedic doctor.",
    "Chicken pox": "Rest, drink fluids and avoid scratching. Stay away from others (especially pregnant women and newborns) until blisters crust over. Consult a doctor.",
    "Chronic cholestasis": "See a doctor for liver tests. Avoid alcohol and fatty foods until you are evaluated.",
    "Common Cold": "Rest, drink warm fluids and try steam inhalation. It usually settles within a week; see a doctor if fever is high or symptoms last long.",
    "Dengue": "Drink plenty of fluids, rest and get a blood test promptly. Use paracetamol for fever (avoid aspirin/ibuprofen). Seek emergency care for bleeding, severe stomach pain or persistent vomiting.",
    "Diabetes": "Get your blood sugar tested (fasting / HbA1c), cut down sugar and refined carbs, exercise regularly and consult a doctor for management.",
    "Dimorphic hemorrhoids(piles)": "Eat high-fibre food, drink plenty of water and avoid straining. Consult a doctor if bleeding or pain persists.",
    "Drug Reaction": "Contact a doctor promptly about the medicine you took. Seek emergency care for swelling, breathing trouble or a widespread rash.",
    "Fungal infection": "Keep the area clean and dry, wear loose cotton clothes and do not share towels. A doctor or pharmacist can suggest an antifungal treatment.",
    "GERD": "Eat smaller meals, avoid spicy/oily food and late-night meals, and keep your head raised while sleeping. See a doctor if it persists.",
    "Gastroenteritis": "Drink ORS and plenty of fluids, eat light food and wash hands well. See a doctor for blood in stool, high fever or signs of dehydration.",
    "Heart attack": "THIS CAN BE A MEDICAL EMERGENCY. Call emergency services (112 in India) immediately, sit down and stay calm, and do not drive yourself to the hospital.",
    "Hepatitis A": "Rest, drink fluids, avoid alcohol and fatty foods and maintain hygiene. Consult a doctor for liver tests; a vaccine is available.",
    "Hepatitis B": "Consult a doctor for blood tests and monitoring. Avoid alcohol and sharing needles or razors. Vaccination prevents infection.",
    "Hepatitis C": "See a doctor for blood tests; effective antiviral treatment is available. Avoid sharing needles or razors.",
    "Hepatitis D": "This occurs together with Hepatitis B. See a liver specialist soon; Hepatitis B vaccination helps prevent it.",
    "Hepatitis E": "Rest, drink safe water and maintain hygiene. It often settles on its own, but consult a doctor, especially if pregnant.",
    "Hypertension": "Reduce salt, exercise regularly, manage stress and monitor your blood pressure. Consult a doctor for confirmation and treatment.",
    "Hyperthyroidism": "See a doctor for a thyroid function test and avoid excess caffeine and iodine until you are evaluated.",
    "Hypoglycemia": "If symptoms occur, take fast-acting sugar (juice or glucose) and recheck. Eat regular meals and consult a doctor to find the cause.",
    "Hypothyroidism": "Get a thyroid function test (TSH). Doctor-prescribed medicine is usually effective; keep up regular exercise and a balanced diet.",
    "Impetigo": "Keep sores clean, avoid scratching and do not share towels. A doctor may prescribe an antibiotic ointment. It is contagious.",
    "Jaundice": "Rest, drink plenty of clean fluids, avoid alcohol and oily food, and see a doctor for liver function tests.",
    "Malaria": "See a doctor immediately for a blood test and do not self-medicate. Use mosquito nets and repellents.",
    "Migraine": "Rest in a dark, quiet room, stay hydrated and note your triggers (stress, lack of sleep, certain foods). Consult a doctor if frequent or severe.",
    "Osteoarthritis": "Low-impact exercise, weight management and hot/cold packs help. See an orthopaedic doctor for treatment options.",
    "Paralysis (brain hemorrhage)": "THIS CAN BE A MEDICAL EMERGENCY. Call emergency services (112 in India) immediately - sudden weakness, speech trouble or a severe headache need urgent hospital care.",
    "Peptic ulcer disease": "Avoid spicy food, alcohol, smoking and painkillers (NSAIDs) unless advised. See a doctor for tests and treatment.",
    "Pneumonia": "See a doctor promptly; rest and drink fluids. Antibiotics may be needed. Seek urgent care for breathing difficulty.",
    "Psoriasis": "Moisturise regularly, avoid skin injury and stress, and see a dermatologist for treatment.",
    "Tuberculosis": "See a doctor for a chest X-ray and sputum tests. TB is curable with a full course of medicines. Cover your mouth when coughing.",
    "Typhoid": "Drink boiled/safe water, eat light food and see a doctor for blood tests and antibiotics. Maintain hand hygiene.",
    "Urinary tract infection": "Drink plenty of water, do not hold urine and maintain hygiene. See a doctor for a urine test and antibiotics.",
    "Varicose veins": "Raise your legs when resting, walk regularly and avoid standing for long. Compression stockings may help; consult a doctor if painful.",
    "(vertigo) Paroxysmal Positional Vertigo": "Move slowly when changing position, avoid sudden head movements and sit down when dizzy. See a doctor/ENT; repositioning exercises can help.",
}

DEFAULT_GUIDANCE = "Rest, stay hydrated and consult a qualified doctor for proper diagnosis and treatment."
DISCLAIMER = ("This is an AI-based prediction for educational purposes only. "
              "It is NOT a medical diagnosis. Please consult a qualified doctor.")


def get_guidance(disease):
    return GUIDANCE.get(disease, DEFAULT_GUIDANCE)


# ======================================================================
#  DATABASE LAYER  (MySQL)
# ======================================================================
def get_conn():
    return mysql.connector.connect(**DB_CONFIG)


def db_execute(sql, params=(), fetch="none"):
    """Run one SQL statement. fetch = 'one' | 'all' | 'none' (returns lastrowid)."""
    conn = get_conn()
    try:
        cur = conn.cursor(dictionary=True)
        cur.execute(sql, params)
        if fetch == "one":
            result = cur.fetchone()
        elif fetch == "all":
            result = cur.fetchall()
        else:
            result = cur.lastrowid
        conn.commit()
        cur.close()
        return result
    finally:
        conn.close()


def init_db():
    """Create the tables if they do not exist yet."""
    db_execute("""
        CREATE TABLE IF NOT EXISTS users (
            id INT AUTO_INCREMENT PRIMARY KEY,
            full_name VARCHAR(100) NOT NULL,
            age INT NOT NULL,
            gender VARCHAR(10) NOT NULL,
            email VARCHAR(100) NOT NULL UNIQUE,
            password_hash VARCHAR(200) NOT NULL,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        )
    """)
    db_execute("""
        CREATE TABLE IF NOT EXISTS predictions (
            id INT AUTO_INCREMENT PRIMARY KEY,
            user_id INT NOT NULL,
            symptoms TEXT NOT NULL,
            predicted_disease VARCHAR(100) NOT NULL,
            confidence DECIMAL(5,2) NOT NULL,
            predicted_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE
        )
    """)


def hash_password(password, salt=None):
    salt = salt or os.urandom(16).hex()
    digest = hashlib.pbkdf2_hmac("sha256", password.encode("utf-8"),
                                 bytes.fromhex(salt), 100000).hex()
    return salt + "$" + digest


def check_password(password, stored):
    try:
        salt, _ = stored.split("$")
    except ValueError:
        return False
    return hash_password(password, salt) == stored


def register_user(full_name, age, gender, email, password):
    """Returns (True, msg) or (False, msg)."""
    try:
        db_execute(
            "INSERT INTO users (full_name, age, gender, email, password_hash) "
            "VALUES (%s, %s, %s, %s, %s)",
            (full_name, age, gender, email, hash_password(password)))
        return True, "Registration successful! You can now log in."
    except mysql.connector.IntegrityError:
        return False, "This email is already registered. Please log in."


def login_user(email, password):
    row = db_execute("SELECT * FROM users WHERE email = %s", (email,), fetch="one")
    if row and check_password(password, row["password_hash"]):
        return row
    return None


def update_user(user_id, full_name, age, gender):
    db_execute("UPDATE users SET full_name=%s, age=%s, gender=%s WHERE id=%s",
               (full_name, age, gender, user_id))


def save_prediction(user_id, symptoms_text, disease, confidence):
    db_execute(
        "INSERT INTO predictions (user_id, symptoms, predicted_disease, confidence) "
        "VALUES (%s, %s, %s, %s)",
        (user_id, symptoms_text, disease, round(confidence, 2)))


def get_history(user_id):
    return db_execute(
        "SELECT * FROM predictions WHERE user_id=%s ORDER BY predicted_at DESC, id DESC",
        (user_id,), fetch="all")


def count_predictions(user_id):
    row = db_execute("SELECT COUNT(*) AS c FROM predictions WHERE user_id=%s",
                     (user_id,), fetch="one")
    return int(row["c"])


# ======================================================================
#  MACHINE LEARNING MODEL
# ======================================================================
def clean_name(name):
    """Fix spacing / spelling mistakes in disease names of the dataset."""
    name = " ".join(str(name).split())
    for wrong, right in (("Paroymsal", "Paroxysmal"), ("Osteoarthristis", "Osteoarthritis"),
                         ("hemmorhoids", "hemorrhoids"), ("diseae", "disease")):
        name = name.replace(wrong, right)
    return name[0].upper() + name[1:] if name else name


def pretty(column):
    return " ".join(column.replace("_", " ").split()).title()


class DiseaseModel:
    def __init__(self):
        df = pd.read_csv(TRAIN_CSV)
        df = df.loc[:, ~df.columns.str.startswith("Unnamed")]          # empty column
        df = df.drop(columns=[c for c in df.columns if c.endswith(".1")])  # duplicate column
        df["prognosis"] = df["prognosis"].map(clean_name)

        self.features = [c for c in df.columns if c != "prognosis"]
        self.clf = RandomForestClassifier(n_estimators=100, random_state=42)
        self.clf.fit(df[self.features], df["prognosis"])

        # Accuracy on the separate Testing.csv (optional)
        self.accuracy = None
        try:
            te = pd.read_csv(TEST_CSV)
            te["prognosis"] = te["prognosis"].map(clean_name)
            X_test = te.reindex(columns=self.features, fill_value=0).fillna(0)
            self.accuracy = round(self.clf.score(X_test, te["prognosis"]) * 100, 2)
        except Exception:
            pass

        self.display = {c: pretty(c) for c in self.features}          # column -> nice name
        self.column_of = {v: k for k, v in self.display.items()}      # nice name -> column

    def predict(self, symptom_columns, top_n=3):
        """Returns [(disease, confidence_percent), ...] best first."""
        row = [1 if f in symptom_columns else 0 for f in self.features]
        frame = pd.DataFrame([row], columns=self.features)
        probs = self.clf.predict_proba(frame)[0]
        order = probs.argsort()[::-1][:top_n]
        return [(self.clf.classes_[i], float(probs[i]) * 100) for i in order]


# ======================================================================
#  SMALL UI HELPERS
# ======================================================================
def make_button(parent, text, command, bg=MAROON, fg=WHITE, size=11, **kw):
    return tk.Button(parent, text=text, command=command, bg=bg, fg=fg,
                     activebackground=MAROON_DARK, activeforeground=WHITE,
                     font=(FONT, size, "bold"), relief="flat", cursor="hand2",
                     padx=14, pady=6, bd=0, **kw)


def make_header(parent, title, back_command=None):
    bar = tk.Frame(parent, bg=MAROON, height=60)
    bar.pack(fill="x")
    bar.pack_propagate(False)
    tk.Label(bar, text=title, bg=MAROON, fg=WHITE,
             font=("Cambria", 18, "bold")).pack(side="left", padx=20)
    if back_command:
        make_button(bar, "< Back to Dashboard", back_command, bg=GOLD, fg=MAROON_DARK,
                    size=10).pack(side="right", padx=20, pady=12)
    return bar


def labelled_entry(parent, label, show=None, width=34):
    tk.Label(parent, text=label, bg=WHITE, fg=TEXT, font=(FONT, 10),
             anchor="w").pack(fill="x", pady=(8, 2))
    entry = tk.Entry(parent, font=(FONT, 11), width=width, show=show, relief="solid", bd=1)
    entry.pack(fill="x", ipady=4)
    return entry


EMAIL_RE = re.compile(r"^[\w.+-]+@[\w-]+\.[\w.-]+$")


def valid_age(text):
    return text.isdigit() and 1 <= int(text) <= 120


# ======================================================================
#  PAGE 1: LOGIN
# ======================================================================
def add_brand(page):
    """MediSense logo + tagline at the top of a page."""
    brand = tk.Frame(page, bg=MAROON)
    brand.place(relx=0.5, y=18, anchor="n")

    row = tk.Frame(brand, bg=MAROON)
    row.pack()
    tk.Label(row, text="Medi", bg=MAROON, fg=WHITE,
             font=("Cambria", 44, "bold")).pack(side="left")
    tk.Label(row, text="Sense", bg=MAROON, fg=GOLD,
             font=("Cambria", 44, "bold italic")).pack(side="left")

    tk.Label(brand, text="S M A R T   D I S E A S E   P R E D I C T I O N",
             bg=MAROON, fg="#F4E3D7", font=("Segoe UI", 10, "bold")).pack()

class LoginPage(tk.Frame):
    def __init__(self, parent, app):
        super().__init__(parent, bg=MAROON)
        self.app = app
        add_brand(self)

        card = tk.Frame(self, bg=WHITE, padx=45, pady=35)
        card.place(relx=0.5, rely=0.5, anchor="center")

        tk.Label(card, text="AI-Based Disease\nPrediction System", bg=WHITE, fg=MAROON,
                 font=("Cambria", 22, "bold")).pack()
        tk.Label(card, text="Login to continue", bg=WHITE, fg=MUTED,
                 font=(FONT, 10)).pack(pady=(4, 12))

        self.user_entry = labelled_entry(card, "Username (your registered Email)")
        self.pass_entry = labelled_entry(card, "Password", show="*")
        self.user_entry.bind("<Return>", lambda e: self.login())
        self.pass_entry.bind("<Return>", lambda e: self.login())

        make_button(card, "LOGIN", self.login).pack(fill="x", pady=(20, 8))

        row = tk.Frame(card, bg=WHITE)
        row.pack(pady=(6, 0))
        tk.Label(row, text="New user?", bg=WHITE, fg=MUTED, font=(FONT, 10)).pack(side="left")
        link = tk.Label(row, text=" Register here", bg=WHITE, fg=MAROON, cursor="hand2",
                        font=(FONT, 10, "bold underline"))
        link.pack(side="left")
        link.bind("<Button-1>", lambda e: self.app.show("register"))

    def on_show(self):
        self.user_entry.delete(0, "end")
        self.pass_entry.delete(0, "end")
        self.user_entry.focus_set()

    def login(self):
        email = self.user_entry.get().strip().lower()
        password = self.pass_entry.get()
        if not email or not password:
            messagebox.showwarning("Missing details", "Please enter username and password.")
            return
        try:
            user = login_user(email, password)
        except mysql.connector.Error as err:
            messagebox.showerror("Database error", str(err))
            return
        if user:
            self.app.user = user
            self.app.show("dashboard")
        else:
            messagebox.showerror("Login failed", "Incorrect username or password.")


# ======================================================================
#  PAGE 2: REGISTRATION
# ======================================================================
class RegisterPage(tk.Frame):
    def __init__(self, parent, app):
        super().__init__(parent, bg=MAROON)
        self.app = app

        card = tk.Frame(self, bg=WHITE, padx=45, pady=25)
        card.place(relx=0.5, rely=0.5, anchor="center")

        tk.Label(card, text="Create Account", bg=WHITE, fg=MAROON,
                 font=("Cambria", 22, "bold")).pack(pady=(0, 4))

        self.name_entry = labelled_entry(card, "Full Name")
        self.age_entry = labelled_entry(card, "Age")

        tk.Label(card, text="Gender", bg=WHITE, fg=TEXT, font=(FONT, 10),
                 anchor="w").pack(fill="x", pady=(8, 2))
        self.gender_box = ttk.Combobox(card, values=["Male", "Female", "Other"],
                                       state="readonly", font=(FONT, 11))
        self.gender_box.pack(fill="x", ipady=3)

        self.email_entry = labelled_entry(card, "Email (this will be your username)")
        self.pass_entry = labelled_entry(card, "Password (min 6 characters)", show="*")

        make_button(card, "REGISTER", self.register).pack(fill="x", pady=(18, 6))
        make_button(card, "Back to Login", lambda: self.app.show("login"),
                    bg=GOLD, fg=MAROON_DARK, size=10).pack(fill="x")

    def on_show(self):
        for e in (self.name_entry, self.age_entry, self.email_entry, self.pass_entry):
            e.delete(0, "end")
        self.gender_box.set("")
        self.name_entry.focus_set()

    def register(self):
        name = self.name_entry.get().strip()
        age = self.age_entry.get().strip()
        gender = self.gender_box.get()
        email = self.email_entry.get().strip().lower()
        password = self.pass_entry.get()

        if not name:
            messagebox.showwarning("Invalid", "Please enter your full name.")
        elif not valid_age(age):
            messagebox.showwarning("Invalid", "Please enter a valid age (1 - 120).")
        elif not gender:
            messagebox.showwarning("Invalid", "Please select your gender.")
        elif not EMAIL_RE.match(email):
            messagebox.showwarning("Invalid", "Please enter a valid email address.")
        elif len(password) < 6:
            messagebox.showwarning("Invalid", "Password must be at least 6 characters.")
        else:
            try:
                ok, msg = register_user(name, int(age), gender, email, password)
            except mysql.connector.Error as err:
                messagebox.showerror("Database error", str(err))
                return
            if ok:
                messagebox.showinfo("Success", msg)
                self.app.show("login")
            else:
                messagebox.showerror("Registration failed", msg)


# ======================================================================
#  PAGE 3: DASHBOARD
# ======================================================================
class DashboardPage(tk.Frame):
    def __init__(self, parent, app):
        super().__init__(parent, bg=LIGHT)
        self.app = app

        bar = tk.Frame(self, bg=MAROON, height=80)
        bar.pack(fill="x")
        bar.pack_propagate(False)
        self.welcome = tk.Label(bar, text="", bg=MAROON, fg=WHITE, font=("Cambria", 22, "bold"))
        self.welcome.pack(side="left", padx=30)

        tk.Label(self, text="What would you like to do?", bg=LIGHT, fg=MAROON_DARK,
                 font=("Cambria", 16, "bold")).pack(pady=(35, 15))

        grid = tk.Frame(self, bg=LIGHT)
        grid.pack()
        items = [
            ("Disease Prediction", "Select symptoms and get a prediction", lambda: app.show("predict")),
            ("Prediction History", "View your previous predictions", lambda: app.show("history")),
            ("User Profile", "View and update your details", lambda: app.show("profile")),
            ("Logout", "Sign out of your account", self.logout),
        ]
        for i, (title, sub, cmd) in enumerate(items):
            dark = (i != 3)
            card = tk.Frame(grid, bg=MAROON if dark else GOLD, cursor="hand2", padx=10, pady=10)
            card.grid(row=i // 2, column=i % 2, padx=18, pady=18)
            t = tk.Label(card, text=title, bg=card["bg"], fg=WHITE if dark else MAROON_DARK,
                         font=("Cambria", 16, "bold"), width=22, pady=10)
            t.pack()
            s = tk.Label(card, text=sub, bg=card["bg"], fg="#F4E3D7" if dark else MAROON_DARK,
                         font=(FONT, 10), pady=6)
            s.pack()
            for w in (card, t, s):
                w.bind("<Button-1>", lambda e, c=cmd: c())

        self.info = tk.Label(self, text="", bg=LIGHT, fg=MUTED, font=(FONT, 9))
        self.info.pack(side="bottom", pady=(0, 12))
        tk.Label(self, text=DISCLAIMER, bg=LIGHT, fg=MUTED, font=(FONT, 9, "italic")
                 ).pack(side="bottom", pady=(0, 2))

    def on_show(self):
        self.welcome.config(text="Welcome, " + self.app.user["full_name"] + "!")
        acc = self.app.model.accuracy
        text = "Model: Random Forest  |  " + str(len(self.app.model.features)) + " symptoms"
        if acc is not None:
            text += "  |  Test accuracy: " + str(acc) + "%"
        self.info.config(text=text)

    def logout(self):
        if messagebox.askyesno("Logout", "Are you sure you want to log out?"):
            self.app.user = None
            self.app.show("login")


# ======================================================================
#  PAGE 4: DISEASE PREDICTION
# ======================================================================
class PredictionPage(tk.Frame):
    def __init__(self, parent, app):
        super().__init__(parent, bg=LIGHT)
        self.app = app
        self.selected = set()          # set of dataset column names

        make_header(self, "Disease Prediction", lambda: app.show("dashboard"))

        body = tk.Frame(self, bg=LIGHT)
        body.pack(fill="both", expand=True, padx=18, pady=12)
        body.columnconfigure(0, weight=3)
        body.columnconfigure(1, weight=2)
        body.rowconfigure(0, weight=1)

        # ---------------- LEFT: symptom selection ----------------
        left = tk.LabelFrame(body, text=" Step 1: Select your symptoms ", bg=WHITE, fg=MAROON,
                             font=(FONT, 11, "bold"), padx=10, pady=8)
        left.grid(row=0, column=0, sticky="nsew", padx=(0, 10))
        left.columnconfigure(0, weight=1)
        left.columnconfigure(2, weight=1)
        left.rowconfigure(2, weight=1)

        tk.Label(left, text="Search symptom:", bg=WHITE, fg=TEXT,
                 font=(FONT, 10)).grid(row=0, column=0, sticky="w")
        self.search_var = tk.StringVar()
        self.search_var.trace_add("write", lambda *a: self.filter_symptoms())
        tk.Entry(left, textvariable=self.search_var, font=(FONT, 11), relief="solid",
                 bd=1).grid(row=1, column=0, columnspan=3, sticky="ew", pady=(2, 8), ipady=3)

        # available list
        av = tk.Frame(left, bg=WHITE)
        av.grid(row=2, column=0, sticky="nsew")
        tk.Label(av, text="Available (double-click to add)", bg=WHITE, fg=MUTED,
                 font=(FONT, 9)).pack(anchor="w")
        self.avail_list = tk.Listbox(av, selectmode="extended", font=(FONT, 10), exportselection=False,
                                     activestyle="none", selectbackground=MAROON, selectforeground=WHITE)
        sb1 = ttk.Scrollbar(av, orient="vertical", command=self.avail_list.yview)
        self.avail_list.config(yscrollcommand=sb1.set)
        sb1.pack(side="right", fill="y")
        self.avail_list.pack(side="left", fill="both", expand=True)
        self.avail_list.bind("<Double-Button-1>", lambda e: self.add_selected())

        # middle buttons
        mid = tk.Frame(left, bg=WHITE)
        mid.grid(row=2, column=1, padx=8)
        make_button(mid, "Add >>", self.add_selected, size=9).pack(pady=4)
        make_button(mid, "<< Remove", self.remove_selected, bg=GOLD, fg=MAROON_DARK,
                    size=9).pack(pady=4)

        # selected list
        sel = tk.Frame(left, bg=WHITE)
        sel.grid(row=2, column=2, sticky="nsew")
        self.count_label = tk.Label(sel, text="Selected symptoms: 0", bg=WHITE, fg=MUTED,
                                    font=(FONT, 9))
        self.count_label.pack(anchor="w")
        self.sel_list = tk.Listbox(sel, selectmode="extended", font=(FONT, 10), exportselection=False,
                                   activestyle="none", selectbackground=MAROON, selectforeground=WHITE)
        sb2 = ttk.Scrollbar(sel, orient="vertical", command=self.sel_list.yview)
        self.sel_list.config(yscrollcommand=sb2.set)
        sb2.pack(side="right", fill="y")
        self.sel_list.pack(side="left", fill="both", expand=True)
        self.sel_list.bind("<Double-Button-1>", lambda e: self.remove_selected())

        btns = tk.Frame(left, bg=WHITE)
        btns.grid(row=3, column=0, columnspan=3, sticky="ew", pady=(10, 0))
        make_button(btns, "PREDICT DISEASE", self.predict, bg=MAROON).pack(side="left", padx=(0, 8))
        make_button(btns, "Clear All", self.clear_all, bg=GOLD, fg=MAROON_DARK).pack(side="left")

        # ---------------- RIGHT: result ----------------
        right = tk.LabelFrame(body, text=" Step 2: Prediction result ", bg=WHITE, fg=MAROON,
                              font=(FONT, 11, "bold"), padx=14, pady=10)
        right.grid(row=0, column=1, sticky="nsew")

        tk.Label(right, text="Predicted disease:", bg=WHITE, fg=MUTED,
                 font=(FONT, 10)).pack(anchor="w")
        self.result_label = tk.Label(right, text="-", bg=WHITE, fg=MAROON, justify="left",
                                     wraplength=330, font=("Cambria", 20, "bold"))
        self.result_label.pack(anchor="w", pady=(0, 2))
        self.conf_label = tk.Label(right, text="", bg=WHITE, fg=TEXT, font=(FONT, 11, "bold"))
        self.conf_label.pack(anchor="w")
        self.other_label = tk.Label(right, text="", bg=WHITE, fg=MUTED, justify="left",
                                    wraplength=330, font=(FONT, 9))
        self.other_label.pack(anchor="w", pady=(2, 8))

        tk.Frame(right, bg=GOLD, height=2).pack(fill="x", pady=4)
        tk.Label(right, text="Basic health guidance:", bg=WHITE, fg=MAROON,
                 font=(FONT, 11, "bold")).pack(anchor="w", pady=(4, 2))
        self.guide_label = tk.Label(right, text="Select symptoms and click 'PREDICT DISEASE'.",
                                    bg=WHITE, fg=TEXT, justify="left", wraplength=330,
                                    font=(FONT, 10))
        self.guide_label.pack(anchor="w")

        tk.Label(right, text=DISCLAIMER, bg=WHITE, fg=MUTED, justify="left", wraplength=330,
                 font=(FONT, 8, "italic")).pack(side="bottom", anchor="w", pady=(10, 0))

    # ---- helpers ----
    def on_show(self):
        self.clear_all()

    def filter_symptoms(self):
        text = self.search_var.get().strip().lower()
        names = sorted(self.app.model.display[c] for c in self.app.model.features
                       if c not in self.selected)
        self.avail_list.delete(0, "end")
        for n in names:
            if text in n.lower():
                self.avail_list.insert("end", n)

    def refresh_selected(self):
        self.sel_list.delete(0, "end")
        for c in sorted(self.selected, key=lambda x: self.app.model.display[x]):
            self.sel_list.insert("end", self.app.model.display[c])
        self.count_label.config(text="Selected symptoms: " + str(len(self.selected)))
        self.filter_symptoms()

    def add_selected(self):
        for i in self.avail_list.curselection():
            self.selected.add(self.app.model.column_of[self.avail_list.get(i)])
        self.refresh_selected()

    def remove_selected(self):
        for i in self.sel_list.curselection():
            self.selected.discard(self.app.model.column_of[self.sel_list.get(i)])
        self.refresh_selected()

    def clear_all(self):
        self.selected.clear()
        self.search_var.set("")
        self.refresh_selected()
        self.result_label.config(text="-", fg=MAROON)
        self.conf_label.config(text="")
        self.other_label.config(text="")
        self.guide_label.config(text="Select symptoms and click 'PREDICT DISEASE'.", fg=TEXT)

    def predict(self):
        if not self.selected:
            messagebox.showwarning("No symptoms", "Please select at least one symptom.")
            return
        top = self.app.model.predict(self.selected)
        disease, conf = top[0]

        self.result_label.config(text=disease, fg="#B00020" if disease in EMERGENCY else MAROON)
        self.conf_label.config(text="Confidence: " + format(conf, ".1f") + "%")
        others = ["{} ({}%)".format(d, format(c, ".1f")) for d, c in top[1:] if c > 0]
        self.other_label.config(text=("Other possibilities: " + ", ".join(others)) if others else "")

        guide = get_guidance(disease)
        if len(self.selected) < 3:
            guide += "\n\nNote: you selected very few symptoms, so this result may be less reliable. Add more symptoms for a better prediction."
        self.guide_label.config(text=guide, fg="#B00020" if disease in EMERGENCY else TEXT)

        symptoms_text = ", ".join(sorted(self.app.model.display[c] for c in self.selected))
        try:
            save_prediction(self.app.user["id"], symptoms_text, disease, conf)
        except mysql.connector.Error as err:
            messagebox.showerror("Database error", "Prediction done, but could not be saved:\n" + str(err))


# ======================================================================
#  PAGE 5: PREDICTION HISTORY
# ======================================================================
class HistoryPage(tk.Frame):
    def __init__(self, parent, app):
        super().__init__(parent, bg=LIGHT)
        self.app = app
        self.rows = {}

        make_header(self, "Prediction History", lambda: app.show("dashboard"))

        top = tk.Frame(self, bg=LIGHT)
        top.pack(fill="x", padx=20, pady=(12, 4))
        self.summary = tk.Label(top, text="", bg=LIGHT, fg=MUTED, font=(FONT, 10))
        self.summary.pack(side="left")
        make_button(top, "Refresh", self.load, size=9).pack(side="right")

        frame = tk.Frame(self, bg=LIGHT)
        frame.pack(fill="both", expand=True, padx=20, pady=(0, 6))

        cols = ("no", "date", "symptoms", "disease", "conf")
        self.tree = ttk.Treeview(frame, columns=cols, show="headings", selectmode="browse")
        for c, text, w, anchor in (("no", "No.", 50, "center"), ("date", "Date & Time", 150, "center"),
                                   ("symptoms", "Symptoms", 380, "w"),
                                   ("disease", "Predicted Disease", 190, "w"),
                                   ("conf", "Confidence", 85, "center")):
            self.tree.heading(c, text=text)
            self.tree.column(c, width=w, anchor=anchor, stretch=(c == "symptoms"))
        sb = ttk.Scrollbar(frame, orient="vertical", command=self.tree.yview)
        self.tree.configure(yscrollcommand=sb.set)
        sb.pack(side="right", fill="y")
        self.tree.pack(side="left", fill="both", expand=True)
        self.tree.bind("<Double-Button-1>", self.show_details)

        tk.Label(self, text="Tip: double-click a row to see full details and guidance.",
                 bg=LIGHT, fg=MUTED, font=(FONT, 9, "italic")).pack(pady=(0, 8))

    def on_show(self):
        self.load()

    def load(self):
        self.tree.delete(*self.tree.get_children())
        self.rows = {}
        try:
            data = get_history(self.app.user["id"])
        except mysql.connector.Error as err:
            messagebox.showerror("Database error", str(err))
            return
        for n, r in enumerate(data, start=1):
            when = r["predicted_at"].strftime("%d-%m-%Y %I:%M %p")
            iid = self.tree.insert("", "end", values=(
                n, when, r["symptoms"], r["predicted_disease"], format(float(r["confidence"]), ".1f") + "%"))
            self.rows[iid] = (r, when)
        self.summary.config(text="Total predictions: " + str(len(data)))

    def show_details(self, event):
        sel = self.tree.selection()
        if not sel:
            return
        r, when = self.rows[sel[0]]
        msg = ("Date: {}\n\nSymptoms:\n{}\n\nPredicted disease: {}\nConfidence: {}%\n\n"
               "Guidance:\n{}\n\n{}").format(when, r["symptoms"], r["predicted_disease"],
                                            format(float(r["confidence"]), ".1f"),
                                            get_guidance(r["predicted_disease"]), DISCLAIMER)
        messagebox.showinfo("Prediction details", msg)


# ======================================================================
#  PAGE 6: USER PROFILE
# ======================================================================
class ProfilePage(tk.Frame):
    def __init__(self, parent, app):
        super().__init__(parent, bg=LIGHT)
        self.app = app

        make_header(self, "User Profile", lambda: app.show("dashboard"))

        card = tk.Frame(self, bg=WHITE, padx=40, pady=25)
        card.pack(pady=30)

        self.name_entry = labelled_entry(card, "Full Name", width=40)
        self.age_entry = labelled_entry(card, "Age", width=40)

        tk.Label(card, text="Gender", bg=WHITE, fg=TEXT, font=(FONT, 10),
                 anchor="w").pack(fill="x", pady=(8, 2))
        self.gender_box = ttk.Combobox(card, values=["Male", "Female", "Other"],
                                       state="readonly", font=(FONT, 11))
        self.gender_box.pack(fill="x", ipady=3)

        tk.Label(card, text="Email (username - cannot be changed)", bg=WHITE, fg=TEXT,
                 font=(FONT, 10), anchor="w").pack(fill="x", pady=(8, 2))
        self.email_label = tk.Label(card, text="", bg="#F1E7E5", fg=TEXT, font=(FONT, 11),
                                    anchor="w", padx=6, pady=5)
        self.email_label.pack(fill="x")

        self.stats = tk.Label(card, text="", bg=WHITE, fg=MUTED, font=(FONT, 10), justify="left")
        self.stats.pack(anchor="w", pady=(12, 0))

        make_button(card, "UPDATE PROFILE", self.update_profile).pack(fill="x", pady=(18, 0))

    def on_show(self):
        u = self.app.user
        self.name_entry.delete(0, "end")
        self.name_entry.insert(0, u["full_name"])
        self.age_entry.delete(0, "end")
        self.age_entry.insert(0, str(u["age"]))
        self.gender_box.set(u["gender"])
        self.email_label.config(text=u["email"])
        try:
            total = count_predictions(u["id"])
        except mysql.connector.Error:
            total = "-"
        since = u["created_at"].strftime("%d-%m-%Y") if u.get("created_at") else "-"
        self.stats.config(text="Member since: " + since + "\nTotal predictions made: " + str(total))

    def update_profile(self):
        name = self.name_entry.get().strip()
        age = self.age_entry.get().strip()
        gender = self.gender_box.get()
        if not name:
            messagebox.showwarning("Invalid", "Full name cannot be empty.")
            return
        if not valid_age(age):
            messagebox.showwarning("Invalid", "Please enter a valid age (1 - 120).")
            return
        try:
            update_user(self.app.user["id"], name, int(age), gender)
        except mysql.connector.Error as err:
            messagebox.showerror("Database error", str(err))
            return
        self.app.user.update({"full_name": name, "age": int(age), "gender": gender})
        messagebox.showinfo("Updated", "Your profile has been updated.")


# ======================================================================
#  MAIN APPLICATION WINDOW
# ======================================================================
class App(tk.Tk):
    def __init__(self):
        super().__init__()
        self.title("MediSense - AI-Based Disease Prediction System")
        w, h = 1050, 720
        x = (self.winfo_screenwidth() - w) // 2
        y = max(0, (self.winfo_screenheight() - h) // 2 - 20)
        self.geometry("{}x{}+{}+{}".format(w, h, x, y))
        self.minsize(960, 660)
        self.configure(bg=MAROON)

        self.user = None
        self.model = None
        self.frames = {}

        self.loading = tk.Label(self, text="Loading model, please wait...", bg=MAROON,
                                fg=WHITE, font=("Cambria", 18, "bold"))
        self.loading.pack(expand=True)
        self.after(200, self.startup)

    def startup(self):
        try:
            init_db()
        except mysql.connector.Error as err:
            messagebox.showerror(
                "Database connection failed",
                "Could not connect to MySQL.\n\nCheck DB_CONFIG at the top of the file "
                "(user / password / database name) and make sure the MySQL server is running.\n\n"
                "Details: " + str(err))
            self.destroy()
            return
        try:
            self.model = DiseaseModel()
        except Exception as err:
            messagebox.showerror(
                "Dataset error",
                "Could not load the dataset.\n\nCheck TRAIN_CSV / TEST_CSV paths at the top "
                "of the file.\n\nDetails: " + str(err))
            self.destroy()
            return

        self.loading.destroy()
        style = ttk.Style(self)
        style.theme_use("clam")
        style.configure("Treeview", rowheight=28, font=(FONT, 10), background=WHITE,
                        fieldbackground=WHITE, foreground=TEXT)
        style.configure("Treeview.Heading", background=MAROON, foreground=WHITE,
                        font=(FONT, 10, "bold"))
        style.map("Treeview.Heading", background=[("active", MAROON_DARK)])
        style.map("Treeview", background=[("selected", GOLD)], foreground=[("selected", MAROON_DARK)])

        container = tk.Frame(self)
        container.pack(fill="both", expand=True)
        container.rowconfigure(0, weight=1)
        container.columnconfigure(0, weight=1)

        pages = {"login": LoginPage, "register": RegisterPage, "dashboard": DashboardPage,
                 "predict": PredictionPage, "history": HistoryPage, "profile": ProfilePage}
        for name, cls in pages.items():
            frame = cls(container, self)
            frame.grid(row=0, column=0, sticky="nsew")
            self.frames[name] = frame
        self.show("login")

    def show(self, name):
        frame = self.frames[name]
        if hasattr(frame, "on_show"):
            frame.on_show()
        frame.tkraise()


if __name__ == "__main__":
    App().mainloop()
