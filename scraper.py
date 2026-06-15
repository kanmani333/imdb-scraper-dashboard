"""
IMDb Top 250 Movie Scraper
GUI built with Tkinter | Scraping with Selenium | Data saved as CSV
"""

import os
import time
import threading
import csv
import tkinter as tk
from tkinter import ttk, filedialog, messagebox
from datetime import datetime

import pandas as pd
from selenium import webdriver
from selenium.webdriver.chrome.service import Service
from selenium.webdriver.chrome.options import Options
from selenium.webdriver.common.by import By
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC
from webdriver_manager.chrome import ChromeDriverManager


# ─── Constants ────────────────────────────────────────────────────────────────

IMDB_URL  = "https://www.imdb.com/chart/top/"
APP_TITLE = "IMDb Top 250 Movie Scraper"
BG        = "#0f1117"
SURFACE   = "#1a1d2e"
ACCENT    = "#f5c518"   # IMDb yellow
TEXT      = "#e8eaf0"
MUTED     = "#5a6282"
GREEN     = "#00d4aa"
RED       = "#f04b5a"


# ─── Scraper ──────────────────────────────────────────────────────────────────

def scrape_imdb(status_callback, progress_callback) -> list[dict]:
    """Scrape IMDb Top 250 and return list of movie dicts."""
    status_callback("Setting up browser...")

    options = Options()
    options.add_argument("--headless=new")
    options.add_argument("--no-sandbox")
    options.add_argument("--disable-dev-shm-usage")
    options.add_argument("--disable-gpu")
    options.add_argument("--window-size=1920,1080")
    options.add_argument(
        "user-agent=Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
        "AppleWebKit/537.36 (KHTML, like Gecko) "
        "Chrome/124.0.0.0 Safari/537.36"
    )

    service = Service(ChromeDriverManager().install())
    driver  = webdriver.Chrome(service=service, options=options)

    movies = []
    try:
        status_callback("Loading IMDb Top 250...")
        driver.get(IMDB_URL)

        WebDriverWait(driver, 15).until(
            EC.presence_of_element_located((By.CSS_SELECTOR, "li.ipc-metadata-list-summary-item"))
        )
        time.sleep(2)

        status_callback("Extracting movie data...")
        items = driver.find_elements(By.CSS_SELECTOR, "li.ipc-metadata-list-summary-item")
        total = len(items)

        for i, item in enumerate(items, 1):
            try:
                rank = str(i)

                try:
                    title = item.find_element(
                        By.CSS_SELECTOR, "h3.ipc-title__text"
                    ).text.strip()
                    if title and title[0].isdigit():
                        title = title.split(". ", 1)[-1]
                except Exception:
                    title = "N/A"

                try:
                    meta = item.find_elements(
                        By.CSS_SELECTOR, "span.cli-title-metadata-item"
                    )
                    year = meta[0].text.strip() if meta else "N/A"
                except Exception:
                    year = "N/A"

                try:
                    duration = meta[1].text.strip() if len(meta) > 1 else "N/A"
                except Exception:
                    duration = "N/A"

                try:
                    rating = item.find_element(
                        By.CSS_SELECTOR, "span.ipc-rating-star--rating"
                    ).text.strip()
                except Exception:
                    rating = "N/A"

                try:
                    votes = item.find_element(
                        By.CSS_SELECTOR, "span.ipc-rating-star--voteCount"
                    ).text.strip().strip("()")
                except Exception:
                    votes = "N/A"

                movies.append({
                    "Rank":     rank,
                    "Title":    title,
                    "Year":     year,
                    "Duration": duration,
                    "Rating":   rating,
                    "Votes":    votes,
                })

                progress_callback(int((i / total) * 100))
                status_callback(f"Scraping... {i}/{total}")

            except Exception as e:
                print(f"  [!] Row {i} error: {e}")
                continue

    finally:
        driver.quit()

    return movies


# ─── GUI ──────────────────────────────────────────────────────────────────────

class IMDbScraperApp(tk.Tk):
    def __init__(self):
        super().__init__()
        self.title(APP_TITLE)
        self.geometry("1000x680")
        self.resizable(True, True)
        self.configure(bg=BG)

        self.folder_path = tk.StringVar(value=os.path.expanduser("~\\Desktop"))
        self.status_var  = tk.StringVar(value="Ready")
        self.movies_data = []

        self._build_ui()

    def _build_ui(self):
        header = tk.Frame(self, bg=ACCENT, height=56)
        header.pack(fill="x")
        header.pack_propagate(False)

        tk.Label(
            header, text="🎬  IMDb Top 250 Movie Scraper",
            bg=ACCENT, fg="#000000",
            font=("Segoe UI", 16, "bold")
        ).pack(side="left", padx=20, pady=12)

        tk.Label(
            header, text="Selenium · Pandas · Tkinter",
            bg=ACCENT, fg="#333333",
            font=("Segoe UI", 9)
        ).pack(side="right", padx=20)

        ctrl = tk.Frame(self, bg=SURFACE, pady=16)
        ctrl.pack(fill="x", padx=0)

        tk.Label(ctrl, text="Save Folder:", bg=SURFACE, fg=TEXT,
                 font=("Segoe UI", 10)).pack(side="left", padx=(20, 6))

        tk.Entry(
            ctrl, textvariable=self.folder_path,
            bg="#252840", fg=TEXT, insertbackground=TEXT,
            font=("Consolas", 10), width=42, relief="flat", bd=6
        ).pack(side="left", padx=(0, 8))

        tk.Button(
            ctrl, text="Browse", command=self._browse,
            bg="#2e3250", fg=TEXT, activebackground=ACCENT,
            font=("Segoe UI", 9), relief="flat", padx=12, pady=4,
            cursor="hand2"
        ).pack(side="left", padx=(0, 16))

        self.scrape_btn = tk.Button(
            ctrl, text="▶  Scrape & Save CSV",
            command=self._start_scrape,
            bg=ACCENT, fg="#000000", activebackground="#e0b015",
            font=("Segoe UI", 10, "bold"), relief="flat",
            padx=18, pady=6, cursor="hand2"
        )
        self.scrape_btn.pack(side="left")

        self.export_btn = tk.Button(
            ctrl, text="💾  Export CSV",
            command=self._export_csv,
            bg=GREEN, fg="#000000", activebackground="#00b894",
            font=("Segoe UI", 10, "bold"), relief="flat",
            padx=18, pady=6, cursor="hand2", state="disabled"
        )
        self.export_btn.pack(side="left", padx=10)

        prog_frame = tk.Frame(self, bg=BG)
        prog_frame.pack(fill="x", padx=20, pady=(10, 0))

        self.progress = ttk.Progressbar(
            prog_frame, orient="horizontal",
            mode="determinate", length=100
        )
        self.progress.pack(fill="x")

        status_frame = tk.Frame(self, bg=BG)
        status_frame.pack(fill="x", padx=20, pady=(4, 8))

        self.status_dot = tk.Label(status_frame, text="●", bg=BG, fg=GREEN,
                                   font=("Segoe UI", 10))
        self.status_dot.pack(side="left")

        tk.Label(
            status_frame, textvariable=self.status_var,
            bg=BG, fg=MUTED, font=("Consolas", 9)
        ).pack(side="left", padx=6)

        self.count_label = tk.Label(
            status_frame, text="",
            bg=BG, fg=ACCENT, font=("Segoe UI", 9, "bold")
        )
        self.count_label.pack(side="right")

        table_frame = tk.Frame(self, bg=BG)
        table_frame.pack(fill="both", expand=True, padx=20, pady=(0, 20))

        style = ttk.Style()
        style.theme_use("clam")
        style.configure("Treeview",
                        background=SURFACE, foreground=TEXT,
                        fieldbackground=SURFACE, rowheight=28,
                        font=("Segoe UI", 9))
        style.configure("Treeview.Heading",
                        background="#252840", foreground=ACCENT,
                        font=("Segoe UI", 9, "bold"), relief="flat")
        style.map("Treeview", background=[("selected", "#2e3a6e")])

        cols = ("Rank", "Title", "Year", "Duration", "Rating", "Votes")
        self.tree = ttk.Treeview(table_frame, columns=cols, show="headings",
                                  selectmode="browse")

        widths = {"Rank": 50, "Title": 360, "Year": 70,
                  "Duration": 80, "Rating": 70, "Votes": 120}
        for col in cols:
            self.tree.heading(col, text=col,
                              command=lambda c=col: self._sort_col(c))
            self.tree.column(col, width=widths[col],
                             anchor="center" if col != "Title" else "w")

        self.tree.tag_configure("odd",  background=SURFACE)
        self.tree.tag_configure("even", background="#1e2235")

        vsb = ttk.Scrollbar(table_frame, orient="vertical",
                             command=self.tree.yview)
        self.tree.configure(yscrollcommand=vsb.set)
        self.tree.pack(side="left", fill="both", expand=True)
        vsb.pack(side="right", fill="y")

    def _browse(self):
        path = filedialog.askdirectory()
        if path:
            self.folder_path.set(path)

    def _set_status(self, msg):
        self.status_var.set(msg)
        self.update_idletasks()

    def _set_progress(self, val):
        self.progress["value"] = val
        self.update_idletasks()

    def _sort_col(self, col):
        data = [(self.tree.set(k, col), k) for k in self.tree.get_children("")]
        try:
            data.sort(key=lambda x: float(x[0]))
        except ValueError:
            data.sort()
        for i, (_, k) in enumerate(data):
            self.tree.move(k, "", i)
            tag = "odd" if i % 2 else "even"
            self.tree.item(k, tags=(tag,))

    def _populate_table(self, movies):
        for row in self.tree.get_children():
            self.tree.delete(row)
        for i, m in enumerate(movies):
            tag = "odd" if i % 2 else "even"
            self.tree.insert("", "end", values=(
                m["Rank"], m["Title"], m["Year"],
                m["Duration"], m["Rating"], m["Votes"]
            ), tags=(tag,))
        self.count_label.config(text=f"{len(movies)} movies loaded")

    def _start_scrape(self):
        self.scrape_btn.config(state="disabled", text="⏳  Scraping...")
        self.export_btn.config(state="disabled")
        self.progress["value"] = 0
        self.status_dot.config(fg=ACCENT)

        def run():
            try:
                movies = scrape_imdb(
                    status_callback=self._set_status,
                    progress_callback=self._set_progress
                )
                self.movies_data = movies
                self.after(0, lambda: self._on_scrape_done(movies))
            except Exception as e:
                self.after(0, lambda: self._on_scrape_error(str(e)))

        threading.Thread(target=run, daemon=True).start()

    def _on_scrape_done(self, movies):
        self._populate_table(movies)
        self._set_status(f"✅  Completed — {len(movies)} movies scraped")
        self._set_progress(100)
        self.status_dot.config(fg=GREEN)
        self.scrape_btn.config(state="normal", text="▶  Scrape & Save CSV")
        self.export_btn.config(state="normal")
        self._export_csv(auto=True)

    def _on_scrape_error(self, err):
        self._set_status(f"❌  Error: {err}")
        self.status_dot.config(fg=RED)
        self.scrape_btn.config(state="normal", text="▶  Scrape & Save CSV")
        messagebox.showerror("Scraping Error", err)

    def _export_csv(self, auto=False):
        if not self.movies_data:
            messagebox.showwarning("No Data", "Scrape data first!")
            return

        folder    = self.folder_path.get()
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        filename  = f"imdb_top250_{timestamp}.csv"
        filepath  = os.path.join(folder, filename)

        try:
            df = pd.DataFrame(self.movies_data)
            df.to_csv(filepath, index=False, encoding="utf-8-sig")
            if not auto:
                messagebox.showinfo("Saved!", f"CSV saved to:\n{filepath}")
            self._set_status(f"💾  Saved → {filename}")
        except Exception as e:
            messagebox.showerror("Save Error", str(e))


if __name__ == "__main__":
    app = IMDbScraperApp()
    app.mainloop()