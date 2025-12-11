import tkinter as tk
from tkinter import ttk, messagebox, simpledialog
import sqlite3
import os
from datetime import datetime

DB_PATH = "devlog.db"

def init_db():
    if not os.path.exists(DB_PATH):
        conn = sqlite3.connect(DB_PATH)
        conn.execute("""
            CREATE TABLE projects (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                title TEXT NOT NULL,
                description TEXT,
                project_type TEXT CHECK(project_type IN ('personal','academic','freelance','open_source','other')),
                status TEXT CHECK(status IN ('planning','in_progress','completed','paused')),
                tags TEXT,
                started_at DATE,
                completed_at DATE,
                github_url TEXT,
                demo_url TEXT,
                created_at DATETIME DEFAULT CURRENT_TIMESTAMP
            )
        """)
        conn.commit()
        conn.close()

class DevLogApp:
    def __init__(self, root):
        self.root = root
        self.root.title("🧠 DevLog – Twoje projekty")
        self.root.geometry("900x600")
        self.root.minsize(800, 500)

        
        style = ttk.Style()
        style.theme_use("clam")
        style.configure("Treeview", rowheight=25, font=("Segoe UI", 10))
        style.configure("Treeview.Heading", font=("Segoe UI", 10, "bold"))

        
        main_frame = ttk.Frame(root)
        main_frame.pack(fill=tk.BOTH, expand=True, padx=10, pady=10)

       
        btn_frame = ttk.Frame(main_frame)
        btn_frame.pack(fill=tk.X, pady=(0, 10))
        ttk.Button(btn_frame, text="➕ Dodaj projekt", command=self.add_project).pack(side=tk.LEFT)
        ttk.Button(btn_frame, text="✏️ Edytuj", command=self.edit_project).pack(side=tk.LEFT, padx=(5, 0))
        ttk.Button(btn_frame, text="🗑️ Usuń", command=self.delete_project).pack(side=tk.LEFT, padx=(5, 0))
        ttk.Button(btn_frame, text="🔄 Odśwież", command=self.load_projects).pack(side=tk.LEFT, padx=(5, 0))

       
        columns = ("ID", "Tytuł", "Typ", "Status", "Tagi")
        self.tree = ttk.Treeview(main_frame, columns=columns, show="headings", selectmode="browse")
        for col in columns:
            self.tree.heading(col, text=col)
            self.tree.column(col, width=120)
        self.tree.column("Tytuł", width=250)
        self.tree.column("Tagi", width=180)

      
        scrollbar = ttk.Scrollbar(main_frame, orient=tk.VERTICAL, command=self.tree.yview)
        self.tree.configure(yscroll=scrollbar.set)

        self.tree.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)
        scrollbar.pack(side=tk.RIGHT, fill=tk.Y)

        
        self.load_projects()

       
        self.tree.bind("<Double-1>", lambda e: self.edit_project())

    def get_connection(self):
        return sqlite3.connect(DB_PATH)

    def load_projects(self):
        for item in self.tree.get_children():
            self.tree.delete(item)

        conn = self.get_connection()
        rows = conn.execute("SELECT id, title, project_type, status, tags FROM projects ORDER BY created_at DESC").fetchall()
        conn.close()

        status_labels = {
            "completed": "✅ Zakończony",
            "in_progress": "🚧 W toku",
            "planning": "💡 Planowanie",
            "paused": "⏸️ Wstrzymany"
        }

        type_labels = {
            "personal": "Osobisty",
            "academic": "Uczelniany",
            "freelance": "Freelance",
            "open_source": "Open Source",
            "other": "Inny"
        }

        for row in rows:
            display_row = (
                row[0],
                row[1],
                type_labels.get(row[2], row[2]),
                status_labels.get(row[3], row[3]),
                row[4] or ""
            )
            self.tree.insert("", tk.END, values=display_row)

    def add_project(self):
        dialog = ProjectDialog(self.root, "Dodaj nowy projekt")
        if dialog.result:
            data = dialog.result
            conn = self.get_connection()
            conn.execute("""
                INSERT INTO projects (title, description, project_type, status, tags, started_at, github_url)
                VALUES (?, ?, ?, ?, ?, ?, ?)
            """, (
                data["title"],
                data["description"],
                data["project_type"],
                data["status"],
                data["tags"],
                data["started_at"],
                data["github_url"]
            ))
            conn.commit()
            conn.close()
            self.load_projects()

    def edit_project(self):
        selected = self.tree.selection()
        if not selected:
            messagebox.showinfo("Info", "Wybierz projekt do edycji.")
            return

        item = self.tree.item(selected[0])
        project_id = item["values"][0]

        conn = self.get_connection()
        row = conn.execute("SELECT * FROM projects WHERE id = ?", (project_id,)).fetchone()
        conn.close()

        if not row:
            return

     
        current = {
            "id": row[0],
            "title": row[1],
            "description": row[2],
            "project_type": row[3],
            "status": row[4],
            "tags": row[5],
            "started_at": row[6],
            "github_url": row[8]
        }

        dialog = ProjectDialog(self.root, "Edytuj projekt", current)
        if dialog.result:
            data = dialog.result
            conn = self.get_connection()
            conn.execute("""
                UPDATE projects SET
                    title = ?, description = ?, project_type = ?, status = ?,
                    tags = ?, started_at = ?, github_url = ?
                WHERE id = ?
            """, (
                data["title"],
                data["description"],
                data["project_type"],
                data["status"],
                data["tags"],
                data["started_at"],
                data["github_url"],
                data["id"]
            ))
            conn.commit()
            conn.close()
            self.load_projects()

    def delete_project(self):
        selected = self.tree.selection()
        if not selected:
            messagebox.showinfo("Info", "Wybierz projekt do usunięcia.")
            return

        if not messagebox.askyesno("Potwierdź", "Na pewno usunąć ten projekt?"):
            return

        item = self.tree.item(selected[0])
        project_id = item["values"][0]

        conn = self.get_connection()
        conn.execute("DELETE FROM projects WHERE id = ?", (project_id,))
        conn.commit()
        conn.close()
        self.load_projects()

class ProjectDialog:
    def __init__(self, parent, title, project=None):
        self.result = None
        self.window = tk.Toplevel(parent)
        self.window.title(title)
        self.window.geometry("500x500")
        self.window.transient(parent)
        self.window.grab_set()

    
        frame = ttk.Frame(self.window, padding=15)
        frame.pack(fill=tk.BOTH, expand=True)

    
        ttk.Label(frame, text="Tytuł*").pack(anchor=tk.W, pady=(0, 5))
        self.title_var = tk.StringVar(value=project["title"] if project else "")
        ttk.Entry(frame, textvariable=self.title_var, width=50).pack(fill=tk.X, pady=(0, 15))


        ttk.Label(frame, text="Opis").pack(anchor=tk.W, pady=(0, 5))
        self.desc_var = tk.StringVar(value=project["description"] if project else "")
        ttk.Entry(frame, textvariable=self.desc_var, width=50).pack(fill=tk.X, pady=(0, 15))

       
        ttk.Label(frame, text="Typ projektu").pack(anchor=tk.W, pady=(0, 5))
        self.type_var = tk.StringVar(value=project["project_type"] if project else "personal")
        type_frame = ttk.Frame(frame)
        type_frame.pack(fill=tk.X, pady=(0, 15))
        types = [("Osobisty", "personal"), ("Uczelniany", "academic"), ("Freelance", "freelance"),
                 ("Open Source", "open_source"), ("Inny", "other")]
        for text, val in types:
            ttk.Radiobutton(type_frame, text=text, variable=self.type_var, value=val).pack(side=tk.LEFT, padx=(0, 10))

        ttk.Label(frame, text="Status").pack(anchor=tk.W, pady=(0, 5))
        self.status_var = tk.StringVar(value=project["status"] if project else "planning")
        status_frame = ttk.Frame(frame)
        status_frame.pack(fill=tk.X, pady=(0, 15))
        statuses = [("Planowanie", "planning"), ("W toku", "in_progress"), ("Zakończony", "completed"), ("Wstrzymany", "paused")]
        for text, val in statuses:
            ttk.Radiobutton(status_frame, text=text, variable=self.status_var, value=val).pack(side=tk.LEFT, padx=(0, 10))

        ttk.Label(frame, text="Tagi (oddziel przecinkami)").pack(anchor=tk.W, pady=(0, 5))
        self.tags_var = tk.StringVar(value=project["tags"] if project else "")
        ttk.Entry(frame, textvariable=self.tags_var, width=50).pack(fill=tk.X, pady=(0, 15))

        ttk.Label(frame, text="GitHub URL").pack(anchor=tk.W, pady=(0, 5))
        self.github_var = tk.StringVar(value=project["github_url"] if project else "")
        ttk.Entry(frame, textvariable=self.github_var, width=50).pack(fill=tk.X, pady=(0, 15))

        ttk.Label(frame, text="Data rozpoczęcia (YYYY-MM-DD)").pack(anchor=tk.W, pady=(0, 5))
        self.date_var = tk.StringVar(value=project["started_at"] if project and project["started_at"] else datetime.now().strftime("%Y-%m-%d"))
        ttk.Entry(frame, textvariable=self.date_var, width=20).pack(anchor=tk.W, pady=(0, 20))

        btn_frame = ttk.Frame(frame)
        btn_frame.pack(fill=tk.X)
        ttk.Button(btn_frame, text="Zapisz", command=self.save).pack(side=tk.RIGHT)
        ttk.Button(btn_frame, text="Anuluj", command=self.window.destroy).pack(side=tk.RIGHT, padx=(0, 10))

        self.window.wait_window()

    def save(self):
        title = self.title_var.get().strip()
        if not title:
            messagebox.showerror("Błąd", "Tytuł jest wymagany.")
            return

        self.result = {
            "title": title,
            "description": self.desc_var.get().strip(),
            "project_type": self.type_var.get(),
            "status": self.status_var.get(),
            "tags": self.tags_var.get().strip(),
            "started_at": self.date_var.get().strip(),
            "github_url": self.github_var.get().strip(),
        }
        if hasattr(self, 'id'):
            self.result["id"] = self.id
        self.window.destroy()

if __name__ == "__main__":
    init_db()
    root = tk.Tk()
    app = DevLogApp(root)
    root.mainloop()