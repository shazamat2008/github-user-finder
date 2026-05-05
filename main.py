import tkinter as tk
from tkinter import ttk, messagebox
import json
import requests
import webbrowser
from pathlib import Path
from io import BytesIO
import base64

FAVORITES_FILE = Path("favorites.json")
API_SEARCH_URL = "https://api.github.com/search/users"
API_USER_URL = "https://api.github.com/users/"

class GitHubUserFinder:
    def __init__(self, root):
        self.root = root
        self.root.title("GitHub User Finder")
        self.root.geometry("800x500")
        self.root.resizable(True, True)

        self.favorites = self.load_favorites()
        self.current_results = []

        self._create_widgets()
        self._update_favorites_listbox()

    def _create_widgets(self):
        # Панель поиска
        search_frame = ttk.Frame(self.root, padding="5")
        search_frame.pack(fill=tk.X)

        self.search_var = tk.StringVar()
        self.search_entry = ttk.Entry(search_frame, textvariable=self.search_var, width=40)
        self.search_entry.pack(side=tk.LEFT, padx=5)
        self.search_entry.bind("<Return>", lambda e: self.search_users())

        search_btn = ttk.Button(search_frame, text="Поиск", command=self.search_users)
        search_btn.pack(side=tk.LEFT, padx=5)

        # Основная панель с результатами и избранным
        paned_window = ttk.PanedWindow(self.root, orient=tk.HORIZONTAL)
        paned_window.pack(fill=tk.BOTH, expand=True, padx=5, pady=5)

        # Левая панель: Результаты поиска
        result_frame = ttk.LabelFrame(paned_window, text="Результаты поиска", padding="5")
        paned_window.add(result_frame, weight=1)

        self.results_listbox = tk.Listbox(result_frame, height=15)
        self.results_listbox.pack(fill=tk.BOTH, expand=True)
        self.results_listbox.bind("<<ListboxSelect>>", self.on_result_select)

        # Детали пользователя
        detail_frame = ttk.LabelFrame(result_frame, text="Детали пользователя", padding="5")
        detail_frame.pack(fill=tk.BOTH, expand=True, pady=(5, 0))

        self.avatar_label = ttk.Label(detail_frame)
        self.avatar_label.pack(pady=5)

        self.url_label = ttk.Label(detail_frame, text="Выберите пользователя", foreground="blue", cursor="hand2")
        self.url_label.pack()
        self.url_label.bind("<Button-1>", self.open_profile_url)

        add_fav_btn = ttk.Button(detail_frame, text="★ В избранное", command=self.add_to_favorites)
        add_fav_btn.pack(pady=5)

        # Правая панель: Избранное
        fav_frame = ttk.LabelFrame(paned_window, text="Избранное", padding="5")
        paned_window.add(fav_frame, weight=1)

        self.fav_listbox = tk.Listbox(fav_frame, height=15)
        self.fav_listbox.pack(fill=tk.BOTH, expand=True)

        remove_fav_btn = ttk.Button(fav_frame, text="Удалить из избранного", command=self.remove_from_favorites)
        remove_fav_btn.pack(pady=5)

        # Статус-бар
        self.status_var = tk.StringVar()
        status_bar = ttk.Label(self.root, textvariable=self.status_var, relief=tk.SUNKEN, anchor=tk.W)
        status_bar.pack(fill=tk.X, side=tk.BOTTOM)

        # Кэш для изображений PhotoImage, чтобы не очищались сборщиком мусора
        self._photo_cache = None

    def load_favorites(self):
        try:
            if FAVORITES_FILE.exists():
                with open(FAVORITES_FILE, "r", encoding="utf-8") as f:
                    return json.load(f)
        except (json.JSONDecodeError, IOError):
            messagebox.showwarning("Ошибка", "Не удалось загрузить избранное. Будет создан новый файл.")
        return {}

    def save_favorites(self):
        with open(FAVORITES_FILE, "w", encoding="utf-8") as f:
            json.dump(self.favorites, f, indent=2, ensure_ascii=False)

    def search_users(self):
        query = self.search_var.get().strip()
        if not query:
            messagebox.showwarning("Валидация", "Введите имя пользователя для поиска.")
            return
        if len(query) > 256:
            messagebox.showwarning("Валидация", "Слишком длинный поисковый запрос (макс. 256 символов).")
            return

        self.status_var.set("Поиск...")
        self.root.update_idletasks()

        try:
            response = requests.get(API_SEARCH_URL, params={"q": query, "per_page": 10}, timeout=10)
            response.raise_for_status()
            data = response.json()
            self.current_results = data.get("items", [])

            self.results_listbox.delete(0, tk.END)
            for user in self.current_results:
                self.results_listbox.insert(tk.END, user["login"])

            if not self.current_results:
                self.status_var.set("Пользователи не найдены.")
            else:
                self.status_var.set(f"Найдено: {len(self.current_results)}")
        except requests.exceptions.RequestException as e:
            messagebox.showerror("Ошибка сети", f"Не удалось выполнить поиск.\n{e}")
            self.status_var.set("Ошибка соединения")

    def on_result_select(self, event):
        selection = self.results_listbox.curselection()
        if not selection:
            return

        index = selection[0]
        if 0 <= index < len(self.current_results):
            user = self.current_results[index]
            self._show_user_details(user)

    def _create_photo_from_url(self, url, size=(100, 100)):
        """Создаёт PhotoImage из URL и масштабирует до указанного размера."""
        try:
            response = requests.get(url, timeout=10)
            response.raise_for_status()
            img_data = response.content

            # Создаём PhotoImage напрямую из данных (поддерживает PNG, GIF, PPM/PGM)
            photo = tk.PhotoImage(data=img_data)

            # Если изображение больше нужного размера, уменьшаем через subsample
            w, h = photo.width(), photo.height()
            if w > size[0] or h > size[1]:
                factor_x = max(1, w // size[0])
                factor_y = max(1, h // size[1])
                factor = max(factor_x, factor_y)
                photo = photo.subsample(factor, factor)

            return photo
        except Exception:
            return None

    def _show_user_details(self, user):
        self.status_var.set(f"Загрузка профиля {user['login']}...")
        self.root.update_idletasks()

        try:
            profile_url = user["url"]
            response = requests.get(profile_url, timeout=10)
            response.raise_for_status()
            profile = response.json()

            avatar_url = profile.get("avatar_url", "")
            html_url = profile.get("html_url", "")
            self.url_label.config(text=html_url if html_url else "URL не найден")

            if avatar_url:
                # GitHub аватарки в формате PNG, отлично работают с tk.PhotoImage
                photo = self._create_photo_from_url(avatar_url)
                if photo:
                    self._photo_cache = photo
                    self.avatar_label.config(image=photo)
                else:
                    self.avatar_label.config(image="")
                    self.status_var.set("Не удалось загрузить аватар")
            else:
                self.avatar_label.config(image="")
            self.status_var.set(f"Профиль: {user['login']}")
        except requests.exceptions.RequestException:
            self.url_label.config(text="Ошибка загрузки")
            self.status_var.set("Не удалось загрузить профиль")

    def open_profile_url(self, event):
        url = self.url_label.cget("text")
        if url and url.startswith("http"):
            webbrowser.open_new(url)

    def add_to_favorites(self):
        selection = self.results_listbox.curselection()
        if not selection:
            messagebox.showinfo("Выбор", "Сначала выберите пользователя из результатов поиска.")
            return

        index = selection[0]
        if 0 <= index < len(self.current_results):
            user = self.current_results[index]
            login = user["login"]

            if login in self.favorites:
                messagebox.showinfo("Дубликат", f"Пользователь {login} уже в избранном.")
                return

            self.favorites[login] = {
                "avatar_url": user["avatar_url"],
                "html_url": user["html_url"]
            }
            self.save_favorites()
            self._update_favorites_listbox()
            self.status_var.set(f"{login} добавлен в избранное")

    def remove_from_favorites(self):
        selection = self.fav_listbox.curselection()
        if not selection:
            messagebox.showinfo("Выбор", "Выберите пользователя в списке избранных для удаления.")
            return

        login = self.fav_listbox.get(selection[0])
        if login in self.favorites:
            del self.favorites[login]
            self.save_favorites()
            self._update_favorites_listbox()
            self.status_var.set(f"{login} удалён из избранного")

    def _update_favorites_listbox(self):
        self.fav_listbox.delete(0, tk.END)
        for login in sorted(self.favorites.keys()):
            self.fav_listbox.insert(tk.END, login)

if __name__ == "__main__":
    root = tk.Tk()
    app = GitHubUserFinder(root)
    root.mainloop()