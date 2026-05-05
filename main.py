import tkinter as tk
from tkinter import ttk, messagebox
import urllib.request
import urllib.parse
import json
import os
import webbrowser

FAV_FILE = "favorites.json"

class GitHubFinderApp:
    def __init__(self, root):
        self.root = root
        self.root.title("GitHub User Finder")
        self.root.geometry("480x600")
        self.root.resizable(False, False)

        self.favorites = []
        self.search_results = []
        self.selected_user = None

        self.load_favorites()
        self._build_ui()
        # Автосохранение при закрытии окна
        self.root.protocol("WM_DELETE_WINDOW", self.on_closing)

    def _build_ui(self):
        # 🔍 1. Поле ввода и кнопка поиска
        top_frame = ttk.Frame(self.root)
        top_frame.pack(fill=tk.X, padx=15, pady=10)
        ttk.Label(top_frame, text="Поиск:").pack(side=tk.LEFT)
        
        self.search_var = tk.StringVar()
        self.search_entry = ttk.Entry(top_frame, textvariable=self.search_var)
        self.search_entry.pack(side=tk.LEFT, fill=tk.X, expand=True, padx=5)
        self.search_entry.bind("<Return>", lambda e: self.search_user())
        
        ttk.Button(top_frame, text="🔍 Найти", command=self.search_user).pack(side=tk.RIGHT)

        # 2. Список результатов
        ttk.Label(self.root, text="Результаты поиска:").pack(anchor=tk.W, padx=15, pady=(5, 0))
        self.results_list = tk.Listbox(self.root, height=6, font=("Consolas", 11), activestyle="none")
        self.results_list.pack(fill=tk.X, padx=15, pady=5)
        self.results_list.bind("<<ListboxSelect>>", self._on_result_select)

        # 3. Кнопка добавления в избранное
        self.add_btn = ttk.Button(self.root, text="⭐ Добавить в избранное", command=self.add_to_favorites, state=tk.DISABLED)
        self.add_btn.pack(pady=5)

        # Список избранного
        ttk.Label(self.root, text="⭐ Избранное:").pack(anchor=tk.W, padx=15, pady=(5, 0))
        fav_frame = ttk.Frame(self.root)
        fav_frame.pack(fill=tk.BOTH, expand=True, padx=15, pady=5)
        
        self.fav_list = tk.Listbox(fav_frame, font=("Consolas", 11), activestyle="none")
        self.fav_list.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)
        self.fav_list.bind("<Double-1>", self._open_profile)
        
        scrollbar = ttk.Scrollbar(fav_frame, orient=tk.VERTICAL, command=self.fav_list.yview)
        scrollbar.pack(side=tk.RIGHT, fill=tk.Y)
        self.fav_list.config(yscrollcommand=scrollbar.set)
        
        ttk.Button(fav_frame, text="🗑 Удалить", command=self.remove_from_favorites).pack(anchor=tk.E, pady=5)
        self._update_fav_list()

    def search_user(self):
        # 5. Проверка корректности ввода
        query = self.search_var.get().strip()
        if not query:
            messagebox.showwarning("Внимание", "Поле поиска не должно быть пустым!")
            self.search_entry.focus()
            return

        self.results_list.delete(0, tk.END)
        self.search_results.clear()
        self.selected_user = None
        self.add_btn.config(state=tk.DISABLED)

        try:
            # Используем GitHub Search API
            url = f"https://api.github.com/search/users?q={urllib.parse.quote(query)}"
            # GitHub требует User-Agent для API-запросов
            req = urllib.request.Request(url, headers={"User-Agent": "Python-GitHub-Finder/1.0"})
            with urllib.request.urlopen(req, timeout=10) as resp:
                data = json.loads(resp.read().decode())
                items = data.get("items", [])
                
                if not items:
                    self.results_list.insert(tk.END, "❌ Пользователи не найдены")
                    return

                for u in items:
                    # Сохраняем полные данные для последующего добавления
                    self.search_results.append({
                        "login": u["login"],
                        "url": u["html_url"],
                        "avatar": u.get("avatar_url", "")
                    })
                    self.results_list.insert(tk.END, u["login"])
        except urllib.error.HTTPError as e:
            if e.code == 403:
                messagebox.showerror("Лимит API", "Превышен лимит запросов (10/мин без токена). Подождите минуту.")
            else:
                messagebox.showerror("Ошибка HTTP", f"{e.code}: {e.reason}")
        except Exception as e:
            messagebox.showerror("Ошибка сети", f"Не удалось подключиться:\n{e}")

    def _on_result_select(self, event):
        idx = self.results_list.curselection()
        if idx:
            self.selected_user = self.search_results[idx[0]]
            self.add_btn.config(state=tk.NORMAL)

    def add_to_favorites(self):
        if not self.selected_user:
            return
        if any(u["login"] == self.selected_user["login"] for u in self.favorites):
            messagebox.showinfo("Избранное", "Этот пользователь уже добавлен!")
            return
        self.favorites.append(self.selected_user)
        self._update_fav_list()
        self.save_favorites()

    def _update_fav_list(self):
        self.fav_list.delete(0, tk.END)
        for u in self.favorites:
            self.fav_list.insert(tk.END, u["login"])

    def remove_from_favorites(self):
        idx = self.fav_list.curselection()
        if not idx:
            return
        if messagebox.askyesno("Подтверждение", "Удалить пользователя из избранного?"):
            del self.favorites[idx[0]]
            self._update_fav_list()
            self.save_favorites()

    def _open_profile(self, event):
        idx = self.fav_list.curselection()
        if idx:
            webbrowser.open(self.favorites[idx[0]]["url"])

    # 4. Сохранение и загрузка JSON
    def save_favorites(self):
        try:
            with open(FAV_FILE, "w", encoding="utf-8") as f:
                json.dump(self.favorites, f, ensure_ascii=False, indent=2)
        except Exception as e:
            messagebox.showerror("Сохранение", f"Ошибка записи файла:\n{e}")

    def load_favorites(self):
        if os.path.exists(FAV_FILE):
            try:
                with open(FAV_FILE, "r", encoding="utf-8") as f:
                    self.favorites = json.load(f)
            except json.JSONDecodeError:
                self.favorites = []
        else:
            self.favorites = []

    def on_closing(self):
        self.save_favorites()
        self.root.destroy()

if __name__ == "__main__":
    root = tk.Tk()
    app = GitHubFinderApp(root)
    root.mainloop()