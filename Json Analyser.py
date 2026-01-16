#file main.py
import json
import tkinter as tk
from tkinter import ttk, filedialog, messagebox, simpledialog
import copy
from tkinter.font import Font

class JSONTableEditor:
    def __init__(self, root):
        self.root = root
        self.root.title("JSON Table Editor")
        self.root.geometry("1200x700")
        
        screen_width = root.winfo_screenwidth()
        screen_height = root.winfo_screenheight()
        
        window_width = int(screen_width * 0.5)
        window_height = int(screen_height * 0.5)
        x = (screen_width - window_width) // 2
        y = (screen_height - window_height) // 2
        
        self.root.geometry(f"{window_width}x{window_height}+{x}+{y}")
        
        self.headers = []
        self.table_data = []
        self.filtered_data = []
        self.filtered_to_original = []
        self.original_structure = None
        self.current_filename = ''
        self.search_results = []
        self.current_search_index = -1
        
        self.filters = {}
        self.current_filter_column = None
        self.copied_value = None
        self.copied_column = None
        self.last_clicked_cell = None
        
        self.history = []
        self.history_index = -1
        self.max_history = 10
        
        self.dark_mode = True
        
        self.setup_ui()
        self.apply_dark_theme()

    def show_edit_dialog(self, row_index, col_index, current_value):
        dialog = tk.Toplevel(self.root)
        dialog.title(f"Редактировать: {self.headers[col_index]}")
        dialog.geometry("500x200")
        
        screen_width = dialog.winfo_screenwidth()
        screen_height = dialog.winfo_screenheight()
        x = (screen_width - 500) // 2
        y = (screen_height - 200) // 2
        dialog.geometry(f"500x200+{x}+{y}")
        
        dialog.transient(self.root)
        dialog.grab_set()
        
        if self.dark_mode:
            dialog.configure(bg='#2b2b2b')
            text_color = '#ffffff'
            bg_color = '#2b2b2b'
            entry_bg = '#3c3c3c'
            button_bg = '#3c3c3c'
        else:
            dialog.configure(bg='#f0f0f0')
            text_color = '#000000'
            bg_color = '#f0f0f0'
            entry_bg = '#ffffff'
            button_bg = '#e0e0e0'
        
        dialog.columnconfigure(0, weight=1)
        dialog.rowconfigure(0, weight=1)
        
        main_frame = tk.Frame(dialog, bg=bg_color)
        main_frame.grid(row=0, column=0, sticky=(tk.W, tk.E, tk.N, tk.S), padx=10, pady=10)
        main_frame.columnconfigure(0, weight=1)
        main_frame.rowconfigure(0, weight=1)
        main_frame.rowconfigure(1, weight=0)
        
        text_frame = tk.Frame(main_frame, bg=bg_color)
        text_frame.grid(row=0, column=0, sticky=(tk.W, tk.E, tk.N, tk.S), pady=(0, 10))
        text_frame.columnconfigure(0, weight=1)
        text_frame.rowconfigure(0, weight=1)
        
        label_text = f"Значение для '{self.headers[col_index]}':"
        label = tk.Label(text_frame, text=label_text, 
                        fg=text_color, bg=bg_color,
                        font=("Arial", 10))
        label.grid(row=0, column=0, sticky=tk.W)
        
        text_widget = tk.Text(text_frame, bg=entry_bg, fg=text_color, 
                             insertbackground=text_color,
                             font=("Arial", 10),
                             wrap=tk.WORD,
                             height=6)
        text_widget.grid(row=1, column=0, sticky=(tk.W, tk.E, tk.N, tk.S), pady=(5, 0))
        text_widget.insert('1.0', str(current_value) if current_value is not None else "")
        text_widget.tag_add('sel', '1.0', 'end')
        text_widget.focus()
        
        vsb = tk.Scrollbar(text_frame, orient="vertical", command=text_widget.yview)
        vsb.grid(row=1, column=1, sticky=(tk.N, tk.S))
        text_widget.configure(yscrollcommand=vsb.set)
        
        button_frame = tk.Frame(main_frame, bg=bg_color)
        button_frame.grid(row=1, column=0, sticky=tk.E)
        
        def save_and_close():
            new_value = text_widget.get('1.0', tk.END).strip()
            if new_value != str(current_value):
                self.save_to_history()
                self.table_data[row_index][col_index] = new_value
                self.update_table()
            dialog.destroy()
        
        save_btn = tk.Button(button_frame, text="Сохранить", 
                           command=save_and_close,
                           width=10, bg=button_bg, fg=text_color)
        save_btn.pack(side=tk.RIGHT, padx=(5, 0))
        
        cancel_btn = tk.Button(button_frame, text="Отмена", 
                             command=dialog.destroy,
                             width=10, bg=button_bg, fg=text_color)
        cancel_btn.pack(side=tk.RIGHT)
        
        dialog.bind('<Return>', lambda e: save_and_close())
        dialog.bind('<Escape>', lambda e: dialog.destroy())

    def on_cell_double_click(self, event):
        item = self.tree.identify_row(event.y)
        column = self.tree.identify_column(event.x)
        
        if item and column:
            filtered_index = int(item)
            col_index = int(column.replace('#', '')) - 1
            
            if (0 <= filtered_index < len(self.filtered_to_original) and 
                0 <= col_index < len(self.headers)):
                
                original_index = self.filtered_to_original[filtered_index]
                current_value = self.table_data[original_index][col_index]
                
                self.show_edit_dialog(original_index, col_index, current_value)

    def show_filter_dialog(self, x, y):
        if not self.current_filter_column:
            return
        
        dialog = tk.Toplevel(self.root)
        dialog.title(f"Фильтр и сортировка: {self.current_filter_column}")
        dialog.geometry(f"300x200+{x}+{y}")
        dialog.transient(self.root)
        dialog.grab_set()
        
        if self.dark_mode:
            dialog.configure(bg='#2b2b2b')
            text_color = '#ffffff'
            bg_color = '#2b2b2b'
            entry_bg = '#3c3c3c'
            button_bg = '#3c3c3c'
        else:
            dialog.configure(bg='#f0f0f0')
            text_color = '#000000'
            bg_color = '#f0f0f0'
            entry_bg = '#ffffff'
            button_bg = '#e0e0e0'
        
        title_label = tk.Label(dialog, text=f"Столбец: {self.current_filter_column}", 
                              font=("Arial", 10, "bold"),
                              fg=text_color, bg=bg_color)
        title_label.pack(pady=(10, 5))
        
        button_frame = tk.Frame(dialog, bg=bg_color)
        button_frame.pack(pady=(0, 10))
        
        sort_asc_btn = tk.Button(button_frame, text="Сортировка А-Я", 
                                 command=lambda: [self.sort_column_asc(), dialog.destroy()], 
                                 width=15, bg=button_bg, fg=text_color)
        sort_asc_btn.pack(side=tk.LEFT, padx=(0, 5))
        
        sort_desc_btn = tk.Button(button_frame, text="Сортировка Я-А", 
                                  command=lambda: [self.sort_column_desc(), dialog.destroy()], 
                                  width=15, bg=button_bg, fg=text_color)
        sort_desc_btn.pack(side=tk.LEFT)
        
        filter_frame = tk.Frame(dialog, bg=bg_color)
        filter_frame.pack(fill=tk.X, padx=10, pady=(10, 5))
        
        filter_label = tk.Label(filter_frame, text="Фильтр (текст):", 
                               fg=text_color, bg=bg_color)
        filter_label.pack(anchor=tk.W)
        
        current_filter = self.filters.get(self.current_filter_column, "")
        filter_var = tk.StringVar(value=current_filter)
        filter_entry = tk.Entry(filter_frame, textvariable=filter_var, width=30,
                               bg=entry_bg, fg=text_color, insertbackground=text_color)
        filter_entry.pack(fill=tk.X, pady=(5, 0))
        filter_entry.focus()
        
        def apply_filter():
            filter_text = filter_var.get().strip()
            if filter_text:
                self.filters[self.current_filter_column] = filter_text
            elif self.current_filter_column in self.filters:
                del self.filters[self.current_filter_column]
            self.update_table()
            dialog.destroy()
        
        def reset_filter():
            if self.current_filter_column in self.filters:
                del self.filters[self.current_filter_column]
            self.update_table()
            dialog.destroy()
        
        action_frame = tk.Frame(dialog, bg=bg_color)
        action_frame.pack(fill=tk.X, padx=10, pady=(10, 5))
        
        apply_btn = tk.Button(action_frame, text="Применить фильтр", 
                             command=apply_filter, width=15, 
                             bg=button_bg, fg=text_color)
        apply_btn.pack(side=tk.LEFT, padx=(0, 5))
        
        reset_btn = tk.Button(action_frame, text="Сбросить фильтр", 
                             command=reset_filter, width=15,
                             bg=button_bg, fg=text_color)
        reset_btn.pack(side=tk.LEFT)
        
        dialog.bind('<Return>', lambda e: apply_filter())
        dialog.bind('<Escape>', lambda e: dialog.destroy())

    def show_cell_context_menu(self, x, y, original_index, col_index):
        menu = tk.Menu(self.root, tearoff=0)
        
        if self.dark_mode:
            menu.configure(bg='#3c3c3c', fg='#ffffff', activebackground='#4c4c4c', activeforeground='#ffffff')
        else:
            menu.configure(bg='#e0e0e0', fg='#000000', activebackground='#d0d0d0', activeforeground='#000000')
        
        cell_value = self.table_data[original_index][col_index]
        cell_str = str(cell_value) if cell_value is not None else ""
        col_name = self.headers[col_index]
        
        display_text = cell_str[:30] + ('...' if len(cell_str) > 30 else '')
        
        menu.add_command(label=f"Копировать '{display_text}'", 
                        command=lambda: self.copy_cell_value(original_index, col_index))
        
        if self.copied_value is not None:
            copied_str = str(self.copied_value) if self.copied_value is not None else ""
            copied_display = copied_str[:30] + ('...' if len(copied_str) > 30 else '')
            
            menu.add_command(label=f"Вставить '{copied_display}'", 
                           command=lambda: self.paste_cell_value(original_index, col_index))
            
            selected_items = self.tree.selection()
            if len(selected_items) > 1:
                menu.add_command(label=f"Вставить во все выделенные ({len(selected_items)} строк)", 
                               command=lambda: self.paste_to_all_selected(col_index))
        
        menu.tk_popup(x, y)

    def setup_ui(self):
        main_frame = ttk.Frame(self.root, padding="5")
        main_frame.grid(row=0, column=0, sticky=(tk.W, tk.E, tk.N, tk.S))
        
        self.root.columnconfigure(0, weight=1)
        self.root.rowconfigure(0, weight=1)
        
        main_frame.columnconfigure(0, weight=1)
        main_frame.rowconfigure(1, weight=1)
        
        top_frame = ttk.Frame(main_frame)
        top_frame.grid(row=0, column=0, sticky=(tk.W, tk.E), pady=(0, 5))
        
        file_frame = ttk.Frame(top_frame)
        file_frame.pack(side=tk.LEFT, padx=(0, 10))
        
        ttk.Label(file_frame, text="JSON:").pack(side=tk.LEFT)
        self.file_entry = ttk.Entry(file_frame, width=35)
        self.file_entry.pack(side=tk.LEFT, padx=(5, 0))
        ttk.Button(file_frame, text="Обзор", command=self.browse_file, width=8).pack(side=tk.LEFT, padx=(5, 0))
        
        ttk.Button(top_frame, text="Сохранить", command=self.save_file, width=10).pack(side=tk.LEFT, padx=(0, 5))
        ttk.Button(top_frame, text="Добавить", command=self.add_row, width=10).pack(side=tk.LEFT, padx=(0, 5))
        ttk.Button(top_frame, text="Удалить", command=self.delete_row, width=10).pack(side=tk.LEFT, padx=(0, 5))
        ttk.Button(top_frame, text="Сбросить", command=self.reset_all_filters, width=10).pack(side=tk.LEFT, padx=(0, 10))
        
        self.theme_button = ttk.Button(top_frame, text="🌙", command=self.toggle_theme, width=3)
        self.theme_button.pack(side=tk.LEFT, padx=(0, 10))
        
        search_frame = ttk.Frame(top_frame)
        search_frame.pack(side=tk.LEFT)
        
        ttk.Label(search_frame, text="Поиск:").pack(side=tk.LEFT)
        self.search_entry = ttk.Entry(search_frame, width=20)
        self.search_entry.pack(side=tk.LEFT, padx=(5, 0))
        self.search_entry.bind('<KeyRelease>', self.on_search_change)
        ttk.Button(search_frame, text="Найти", command=self.find_next, width=8).pack(side=tk.LEFT, padx=(5, 0))
        self.search_result_label = ttk.Label(search_frame, text="")
        self.search_result_label.pack(side=tk.LEFT, padx=(5, 0))
        
        table_container = ttk.Frame(main_frame)
        table_container.grid(row=1, column=0, sticky=(tk.W, tk.E, tk.N, tk.S))
        
        table_container.columnconfigure(0, weight=1)
        table_container.rowconfigure(0, weight=1)
        
        self.tree = ttk.Treeview(table_container, columns=[], show="headings", selectmode="extended")
        self.tree.grid(row=0, column=0, sticky=(tk.W, tk.E, tk.N, tk.S))
        
        vsb = ttk.Scrollbar(table_container, orient="vertical", command=self.tree.yview)
        vsb.grid(row=0, column=1, sticky=(tk.N, tk.S))
        hsb = ttk.Scrollbar(table_container, orient="horizontal", command=self.tree.xview)
        hsb.grid(row=1, column=0, sticky=(tk.W, tk.E))
        
        self.tree.configure(yscrollcommand=vsb.set, xscrollcommand=hsb.set)
        
        self.status_label = ttk.Label(main_frame, text="")
        self.status_label.grid(row=2, column=0, sticky=tk.W, pady=(5, 0))
        
        self.tree.bind('<Double-1>', self.on_cell_double_click)
        self.tree.bind('<Button-1>', self.on_tree_click)
        self.tree.bind('<Button-3>', self.on_tree_right_click)
        self.root.bind('<Control-s>', lambda e: self.save_file())
        self.root.bind('<Control-f>', lambda e: self.search_entry.focus())
        self.root.bind('<Control-c>', self.copy_selection)
        self.root.bind('<Control-v>', self.paste_selection)
        self.root.bind('<Control-z>', self.undo)
        self.root.bind('<Control-y>', self.redo)
        
        self.filters = {}
        self.current_filter_column = None
        self.copied_value = None
        self.copied_column = None
        self.last_clicked_cell = None
        
        self.history = []
        self.history_index = -1
        self.max_history = 10
        
        self.root.minsize(1000, 600)

    def apply_dark_theme(self):
        style = ttk.Style()
        style.theme_use('clam')
        
        style.configure('TFrame', background="#1B1B1B")
        style.configure('TLabel', background="#1B1B1B", foreground='#ffffff')
        style.configure('TButton', background="#1B1B1B", foreground='#ffffff', borderwidth=1)
        style.map('TButton', background=[('active', "#1B1B1B")])
        style.configure('TEntry', fieldbackground="#1B1B1B", foreground='#ffffff', insertcolor='white')
        style.configure('Treeview', background="#1B1B1B", foreground='#ffffff', fieldbackground="#1B1B1B")
        style.configure('Treeview.Heading', background="#1B1B1B", foreground='#ffffff')
        style.map('Treeview', background=[('selected', "#4D4D4D")])
        style.configure('Vertical.TScrollbar', background="#1B1B1B", troughcolor="#1B1B1B")
        style.configure('Horizontal.TScrollbar', background="#1B1B1B", troughcolor="#1B1B1B")
        
        self.root.configure(bg="#1B1B1B")
        self.theme_button.configure(text="🌙")

    def apply_light_theme(self):
        style = ttk.Style()
        style.theme_use('clam')
        
        style.configure('TFrame', background='#f0f0f0')
        style.configure('TLabel', background='#f0f0f0', foreground='#000000')
        style.configure('TButton', background='#e0e0e0', foreground='#000000', borderwidth=1)
        style.map('TButton', background=[('active', '#d0d0d0')])
        style.configure('TEntry', fieldbackground='#ffffff', foreground='#000000', insertcolor='black')
        style.configure('Treeview', background='#ffffff', foreground='#000000', fieldbackground='#ffffff')
        style.configure('Treeview.Heading', background='#e0e0e0', foreground='#000000')
        style.map('Treeview', background=[('selected', '#d0d0d0')])
        style.configure('Vertical.TScrollbar', background='#e0e0e0', troughcolor='#f0f0f0')
        style.configure('Horizontal.TScrollbar', background='#e0e0e0', troughcolor='#f0f0f0')
        
        self.root.configure(bg='#f0f0f0')
        self.theme_button.configure(text="☀️")

    def toggle_theme(self):
        if self.dark_mode:
            self.dark_mode = False
            self.apply_light_theme()
        else:
            self.dark_mode = True
            self.apply_dark_theme()

    def update_table(self):
        for col in self.tree.get_children():
            self.tree.delete(col)
        
        self.tree['columns'] = self.headers
        for header in self.headers:
            display_text = header
            if header in self.filters:
                display_text = f"{header} [F]"
            self.tree.heading(header, text=display_text)
            self.tree.column(header, width=150, minwidth=50, stretch=False)
        
        if not self.table_data:
            return
        
        self.filtered_data = []
        self.filtered_to_original = []
        
        for original_idx, row in enumerate(self.table_data):
            include = True
            
            for col_name, filter_text in self.filters.items():
                if col_name in self.headers:
                    col_index = self.headers.index(col_name)
                    cell_value = str(row[col_index])
                    
                    if filter_text and filter_text.strip():
                        filter_text_lower = filter_text.lower().strip()
                        cell_value_lower = cell_value.lower()
                        
                        if filter_text_lower not in cell_value_lower:
                            include = False
                            break
            
            if include:
                self.filtered_data.append(row)
                self.filtered_to_original.append(original_idx)
        
        for i, row in enumerate(self.filtered_data):
            values = [str(cell) for cell in row]
            self.tree.insert('', 'end', iid=i, values=values)

    def paste_to_all_selected(self, col_index):
        if self.copied_value is None or col_index >= len(self.headers):
            return
        
        self.save_to_history()
        selected_items = self.tree.selection()
        
        for item in selected_items:
            filtered_index = int(item)
            if 0 <= filtered_index < len(self.filtered_to_original):
                original_index = self.filtered_to_original[filtered_index]
                if 0 <= original_index < len(self.table_data):
                    self.table_data[original_index][col_index] = self.copied_value
        
        self.update_table()
        self.status_label.config(text=f"Вставлено в {len(selected_items)} строк в столбце {self.headers[col_index]}")

    def on_tree_right_click(self, event):
        region = self.tree.identify_region(event.x, event.y)
        
        if region == "heading":
            column = self.tree.identify_column(event.x)
            if column:
                col_index = int(column.replace('#', '')) - 1
                if 0 <= col_index < len(self.headers):
                    self.current_filter_column = self.headers[col_index]
                    self.show_filter_dialog(event.x_root, event.y_root)
        
        elif region == "cell":
            item = self.tree.identify_row(event.y)
            column = self.tree.identify_column(event.x)
            
            if item and column:
                filtered_index = int(item)
                col_index = int(column.replace('#', '')) - 1
                
                if (0 <= filtered_index < len(self.filtered_to_original) and 
                    0 <= col_index < len(self.headers)):
                    
                    original_index = self.filtered_to_original[filtered_index]
                    self.last_clicked_cell = (original_index, col_index)
                    self.show_cell_context_menu(event.x_root, event.y_root, original_index, col_index)

    def save_to_history(self):
        if self.table_data:
            state = copy.deepcopy(self.table_data)
            
            if self.history_index < len(self.history) - 1:
                self.history = self.history[:self.history_index + 1]
            
            self.history.append(state)
            
            if len(self.history) > self.max_history:
                self.history.pop(0)
            
            self.history_index = len(self.history) - 1

    def undo(self, event=None):
        if self.history_index > 0:
            self.history_index -= 1
            self.table_data = copy.deepcopy(self.history[self.history_index])
            self.update_table()
            self.status_label.config(text=f"Отменено (состояние {self.history_index + 1}/{len(self.history)})")

    def redo(self, event=None):
        if self.history_index < len(self.history) - 1:
            self.history_index += 1
            self.table_data = copy.deepcopy(self.history[self.history_index])
            self.update_table()
            self.status_label.config(text=f"Повторено (состояние {self.history_index + 1}/{len(self.history)})")                                    

    def add_row(self):
        self.save_to_history()
        self.table_data.append(['' for _ in self.headers])
        self.update_table()

    def delete_row(self):
        selected_items = self.tree.selection()
        if not selected_items:
            messagebox.showinfo("Информация", "Выберите строки для удаления")
            return
        
        self.save_to_history()
        rows_to_delete = sorted([int(item) for item in selected_items], reverse=True)
        for row in rows_to_delete:
            if 0 <= row < len(self.table_data):
                self.table_data.pop(row)
        
        self.update_table()

    def paste_selection(self, event=None):
        try:
            clipboard_text = self.root.clipboard_get()
            if clipboard_text:
                rows = clipboard_text.split('\n')
                selected_items = self.tree.selection()
                
                if selected_items:
                    self.save_to_history()
                    start_row = int(selected_items[0])
                    for i, row_text in enumerate(rows):
                        if start_row + i < len(self.table_data):
                            cells = row_text.split('\t')
                            for j, cell in enumerate(cells):
                                if j < len(self.headers):
                                    self.table_data[start_row + i][j] = cell
                    
                    self.update_table()
        except:
            pass

    def paste_cell_value(self, row_index, col_index):
        if (self.copied_value is not None and 
            0 <= row_index < len(self.table_data) and 
            0 <= col_index < len(self.headers)):
            
            self.save_to_history()
            self.table_data[row_index][col_index] = self.copied_value
            self.update_table()
            self.status_label.config(text=f"Вставлено в {self.headers[col_index]}")

    def on_tree_click(self, event):
        region = self.tree.identify_region(event.x, event.y)
        if region == "heading":
            column = self.tree.identify_column(event.x)
            if column:
                col_index = int(column.replace('#', '')) - 1
                if 0 <= col_index < len(self.headers):
                    self.current_filter_column = self.headers[col_index]
                    self.show_filter_dialog(event.x_root, event.y_root)

    def on_cell_right_click(self, event):
        item = self.tree.identify_row(event.y)
        column = self.tree.identify_column(event.x)
        
        if item and column:
            row_index = int(item)
            col_index = int(column.replace('#', '')) - 1
            
            if 0 <= row_index < len(self.table_data) and 0 <= col_index < len(self.headers):
                self.last_clicked_cell = (row_index, col_index)
                self.show_cell_context_menu(event.x_root, event.y_root, row_index, col_index)

    def copy_cell_value(self, row_index, col_index):
        if 0 <= row_index < len(self.table_data) and 0 <= col_index < len(self.headers):
            self.copied_value = self.table_data[row_index][col_index]
            self.copied_column = self.headers[col_index]
            self.status_label.config(text=f"Скопировано: {self.copied_column} = {self.copied_value}")

    def on_header_right_click(self, event):
        region = self.tree.identify_region(event.x, event.y)
        if region == "heading":
            column = self.tree.identify_column(event.x)
            if column:
                col_index = int(column.replace('#', '')) - 1
                if 0 <= col_index < len(self.headers):
                    self.current_filter_column = self.headers[col_index]
                    self.show_filter_dialog(event.x_root, event.y_root)

    def sort_column_asc(self):
        if not self.current_filter_column or not self.table_data:
            return
        
        col_index = self.headers.index(self.current_filter_column)
        
        try:
            def sort_key(row):
                val = row[col_index]
                try:
                    return float(val) if val != '' else float('-inf')
                except:
                    return str(val).lower()
            
            self.table_data.sort(key=sort_key)
            self.update_table()
        except Exception as e:
            messagebox.showerror("Ошибка", f"Ошибка сортировки: {str(e)}")

    def sort_column_desc(self):
        if not self.current_filter_column or not self.table_data:
            return
        
        col_index = self.headers.index(self.current_filter_column)
        
        try:
            def sort_key(row):
                val = row[col_index]
                try:
                    return float(val) if val != '' else float('-inf')
                except:
                    return str(val).lower()
            
            self.table_data.sort(key=sort_key, reverse=True)
            self.update_table()
        except Exception as e:
            messagebox.showerror("Ошибка", f"Ошибка сортировки: {str(e)}")

    def reset_all_filters(self):
        self.filters.clear()
        self.update_table()

    def save_json_file(self):
        if isinstance(self.original_structure, list):
            new_data = []
            for i, row in enumerate(self.table_data):
                if i < len(self.original_structure):
                    item = copy.deepcopy(self.original_structure[i])
                else:
                    item = {}
                
                for j, header in enumerate(self.headers):
                    value = row[j]
                    if value == '':
                        continue
                    
                    keys = header.split('.')
                    current = item
                    for k in keys[:-1]:
                        if k.startswith('[') and k.endswith(']'):
                            idx = int(k[1:-1])
                            if isinstance(current, list):
                                while len(current) <= idx:
                                    current.append({})
                                current = current[idx]
                        else:
                            if k not in current:
                                current[k] = {}
                            current = current[k]
                    
                    last_key = keys[-1]
                    try:
                        parsed = json.loads(value)
                        current[last_key] = parsed
                    except:
                        current[last_key] = value
                
                new_data.append(item)
            return new_data
        else:
            new_data = copy.deepcopy(self.original_structure)
            for j, header in enumerate(self.headers):
                value = self.table_data[0][j] if self.table_data else ''
                if value == '':
                    continue
                
                keys = header.split('.')
                current = new_data
                for k in keys[:-1]:
                    if k.startswith('[') and k.endswith(']'):
                        idx = int(k[1:-1])
                        if isinstance(current, list):
                            while len(current) <= idx:
                                current.append({})
                            current = current[idx]
                    else:
                        if k not in current:
                            current[k] = {}
                        current = current[k]
                
                last_key = keys[-1]
                try:
                    parsed = json.loads(value)
                    current[last_key] = parsed
                except:
                    current[last_key] = value
            
            return new_data

    def on_header_click(self, event):
        region = self.tree.identify_region(event.x, event.y)
        if region == "heading":
            column = self.tree.identify_column(event.x)
            if column:
                col_index = int(column.replace('#', '')) - 1
                if 0 <= col_index < len(self.headers):
                    header = self.headers[col_index]
                    self.sort_by_column(header)

    def flatten_json(self, obj, parent_key='', sep='.'):
        items = {}
        if isinstance(obj, dict):
            for k, v in obj.items():
                new_key = f"{parent_key}{sep}{k}" if parent_key else k
                if isinstance(v, (dict, list)):
                    items[new_key] = json.dumps(v, ensure_ascii=False)
                else:
                    items[new_key] = v
        elif isinstance(obj, list) and parent_key == '':
            for i, item in enumerate(obj):
                if isinstance(item, dict):
                    items.update(self.flatten_json(item, parent_key=f"[{i}]", sep='.'))
        else:
            items[parent_key] = json.dumps(obj, ensure_ascii=False)
        return items
    
    def flatten_json_with_order(self, obj, parent_key='', sep='.', keys_order=None):
        if keys_order is None:
            keys_order = []
        items = {}
        
        if isinstance(obj, dict):
            for k, v in obj.items():
                new_key = f"{parent_key}{sep}{k}" if parent_key else k
                keys_order.append(new_key)
                if isinstance(v, (dict, list)):
                    items[new_key] = json.dumps(v, ensure_ascii=False)
                else:
                    items[new_key] = v
        elif isinstance(obj, list) and parent_key == '':
            for i, item in enumerate(obj):
                if isinstance(item, dict):
                    sub_items, sub_order = self.flatten_json_with_order(item, parent_key=f"[{i}]", sep='.', keys_order=[])
                    items.update(sub_items)
                    keys_order.extend(sub_order)
        else:
            keys_order.append(parent_key)
            items[parent_key] = json.dumps(obj, ensure_ascii=False)
        
        return items, keys_order

    def load_json_file(self, filename):
        with open(filename, 'r', encoding='utf-8') as f:
            data = json.load(f)
        
        if isinstance(data, list):
            flattened_data = []
            order_keys = []
            for item in data:
                flattened, keys_order = self.flatten_json_with_order(item)
                flattened_data.append(flattened)
                if not order_keys:
                    order_keys = keys_order
        else:
            flattened_data = []
            flattened, order_keys = self.flatten_json_with_order(data)
            flattened_data.append(flattened)
        
        all_keys = set()
        for item in flattened_data:
            all_keys.update(item.keys())
        
        self.headers = []
        for key in order_keys:
            if key in all_keys:
                self.headers.append(key)
        
        for key in sorted(all_keys - set(order_keys)):
            self.headers.append(key)
        
        self.table_data = []
        for item in flattened_data:
            row = [item.get(header, '') for header in self.headers]
            self.table_data.append(row)
        
        self.original_structure = data
        self.current_filename = filename
        
        self.update_table()
        self.status_label.config(text=f"Загружено: {filename}")

    def sort_by_column(self, column):
        if not self.table_data:
            return
        
        col_index = self.headers.index(column)
        
        try:
            def sort_key(row):
                val = row[col_index]
                try:
                    return float(val) if val != '' else float('-inf')
                except:
                    return str(val).lower()
            
            self.table_data.sort(key=sort_key)
            
            if hasattr(self, 'sort_reverse') and self.sort_reverse.get(column, False):
                self.table_data.reverse()
                self.sort_reverse[column] = False
            else:
                self.sort_reverse = {column: True}
            
            self.update_table()
        except Exception as e:
            messagebox.showerror("Ошибка", f"Ошибка сортировки: {str(e)}")

    def browse_file(self):
        filename = filedialog.askopenfilename(filetypes=[("JSON files", "*.json")])
        if filename:
            self.file_entry.delete(0, tk.END)
            self.file_entry.insert(0, filename)
            try:
                self.load_json_file(filename)
            except Exception as e:
                messagebox.showerror("Ошибка", f"Ошибка загрузки: {str(e)}")
    
    def on_search_change(self, event=None):
        search_text = self.search_entry.get().lower()
        if search_text:
            self.search_results = []
            for r, row in enumerate(self.table_data):
                for c, cell in enumerate(row):
                    if search_text in str(cell).lower():
                        self.search_results.append((r, c))
            
            if self.search_results:
                self.current_search_index = 0
                self.search_result_label.config(text=f"Найдено: {len(self.search_results)}")
                self.highlight_search_result()
            else:
                self.search_result_label.config(text="Не найдено")
        else:
            self.search_result_label.config(text="")
    
    def find_next(self):
        if self.search_results:
            self.current_search_index = (self.current_search_index + 1) % len(self.search_results)
            self.highlight_search_result()
    
    def highlight_search_result(self):
        if self.search_results and 0 <= self.current_search_index < len(self.search_results):
            r, c = self.search_results[self.current_search_index]
            self.tree.selection_set(r)
            self.tree.see(r)
    
    def save_file(self):
        if not self.current_filename:
            messagebox.showwarning("Внимание", "Сначала загрузите файл")
            return
        
        if not self.original_structure:
            messagebox.showwarning("Внимание", "Нет данных для сохранения")
            return
        
        try:
            new_structure = self.save_json_file()
            self.original_structure = new_structure
            
            with open(self.current_filename, 'w', encoding='utf-8') as f:
                json.dump(new_structure if isinstance(new_structure, list) else [new_structure], 
                         f, ensure_ascii=False, indent=2)
            
            self.status_label.config(text=f"Сохранено: {self.current_filename}")
        except Exception as e:
            messagebox.showerror("Ошибка", f"Ошибка сохранения: {str(e)}")
        
    def copy_selection(self, event=None):
        selected_items = self.tree.selection()
        if selected_items:
            copy_text = []
            for item in selected_items:
                row_index = int(item)
                if 0 <= row_index < len(self.table_data):
                    row_data = self.table_data[row_index]
                    copy_text.append('\t'.join(str(cell) for cell in row_data))
            
            if copy_text:
                self.root.clipboard_clear()
                self.root.clipboard_append('\n'.join(copy_text))
    
def main():
    root = tk.Tk()
    app = JSONTableEditor(root)
    root.mainloop()

if __name__ == "__main__":
    main()