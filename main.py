import flet as ft
import json
import datetime
import threading
import time

class TaskManager(ft.UserControl):
    def build(self):
        self.tasks = []
        self.load_tasks()

        # Поля ввода
        self.new_task_name = ft.TextField(hint_text="Что нужно сделать?", expand=True)
        self.deadline_input = ft.TextField(hint_text="ГГГГ-ММ-ДД ЧЧ:ММ", width=180)
        self.search_field = ft.TextField(hint_text="Поиск...", prefix_icon=ft.icons.SEARCH, on_change=self.search_tasks)
        
        # Статистика
        self.stats_text = ft.Text(value="Всего: 0 | Выполнено: 0", weight=ft.FontWeight.BOLD)
        
        # Список задач
        self.tasks_column = ft.Column()

        # Запуск потока для проверки дедлайнов
        threading.Thread(target=self.check_deadlines, daemon=True).start()

        self.update_view()

        return ft.Column([
            ft.Text("Мои Задачи", size=30, weight=ft.FontWeight.BOLD),
            ft.Row([self.new_task_name, self.deadline_input, ft.FloatingActionButton(icon=ft.icons.ADD, on_click=self.add_task)]),
            self.search_field,
            self.stats_text,
            ft.Divider(),
            self.tasks_column,
            ft.ElevatedButton("Сохранить в файл", icon=ft.icons.SAVE, on_click=self.save_tasks_to_file)
        ])

    def add_task(self, e):
        if self.new_task_name.value:
            task = {
                "id": str(time.time()),
                "name": self.new_task_name.value,
                "deadline": self.deadline_input.value,
                "completed": False,
                "notified": False
            }
            self.tasks.append(task)
            self.new_task_name.value = ""
            self.deadline_input.value = ""
            self.update_view()

    def update_view(self, filter_text=""):
        self.tasks_column.controls.clear()
        completed_count = 0
        
        for task in self.tasks:
            if task["completed"]:
                completed_count += 1
            
            if filter_text.lower() in task["name"].lower():
                self.tasks_column.controls.append(
                    ft.Checkbox(
                        label=f"{task['name']} (Дедлайн: {task['deadline']})",
                        value=task["completed"],
                        on_change=lambda e, t=task: self.toggle_task(e, t)
                    )
                )
        
        self.stats_text.value = f"Всего: {len(self.tasks)} | Выполнено: {completed_count}"
        self.update()

    def toggle_task(self, e, task):
        task["completed"] = e.control.value
        self.update_view()

    def search_tasks(self, e):
        self.update_view(self.search_field.value)

    def save_tasks_to_file(self, e):
        with open("tasks.json", "w", encoding="utf-8") as f:
            json.dump(self.tasks, f, ensure_ascii=False, indent=4)
        self.page.snack_bar = ft.SnackBar(ft.Text("Сохранено в tasks.json"))
        self.page.snack_bar.open = True
        self.page.update()

    def load_tasks(self):
        try:
            with open("tasks.json", "r", encoding="utf-8") as f:
                self.tasks = json.load(f)
        except FileNotFoundError:
            self.tasks = []

    def check_deadlines(self):
        while True:
            now = datetime.datetime.now()
            for task in self.tasks:
                if task["deadline"] and not task["notified"] and not task["completed"]:
                    try:
                        deadline_dt = datetime.datetime.strptime(task["deadline"], "%Y-%m-%d %H:%M")
                        if now >= deadline_dt:
                            task["notified"] = True
                            self.show_deadline_alert(task["name"])
                    except ValueError:
                        pass # Некорректный формат даты игнорируем
            time.sleep(10)

    def show_deadline_alert(self, task_name):
        def close_dlg(e):
            alert_dialog.open = False
            self.page.update()

        alert_dialog = ft.AlertDialog(
            title=ft.Text("Дедлайн вышел!"),
            content=ft.Text(f"Время выполнения задачи '{task_name}' истекло."),
            actions=[ft.TextButton("ОК", on_click=close_dlg)],
        )
        self.page.dialog = alert_dialog
        alert_dialog.open = True
        self.page.update()

def main(page: ft.Page):
    page.title = "Flet Task Manager"
    page.theme_mode = ft.ThemeMode.LIGHT
    page.window_width = 500
    page.window_height = 700
    page.scroll = "adaptive"
    
    manager = TaskManager()
    page.add(manager)

ft.app(target=main)