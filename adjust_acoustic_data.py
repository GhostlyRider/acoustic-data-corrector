#!/usr/bin/env python3
"""
Скрипт для корректировки акустических данных в табличных файлах.
Применяет процентную корректировку ко всем числовым значениям формата XX.XX,
исключая заголовки и метки.
"""

import re
import sys
from pathlib import Path
from typing import List, Tuple
import tkinter as tk
from tkinter import ttk, filedialog, messagebox


# Паттерны для заголовков частот (строки, которые НЕ нужно корректировать)
FREQUENCY_HEADER_PATTERNS = [
    r'^1/1окт\.',
    r'^1/3окт\.',
]

# Паттерны для меток строк (Slow, Fast и т.д.) - их нужно обрабатывать
ROW_LABEL_PATTERNS = [
    r'Slow\b',
    r'Slow min\b',
    r'Slow max\b',
    r'Fast\b',
    r'Fast min\b',
    r'Fast max\b',
    r'Leq\b',
    r'Imp\b',
    r'Imp min\b',
    r'Imp max\b',
    r'Peak\b',
    r'LE\b',
]

# Паттерн для поиска чисел с плавающей точкой (формат XX.XX)
NUMBER_PATTERN = re.compile(r'\b\d+\.\d+\b')


def is_frequency_header(line: str) -> bool:
    """Проверяет, является ли строка заголовком частот (не корректируется)."""
    line_lower = line.lower()
    for pattern in FREQUENCY_HEADER_PATTERNS:
        if re.search(pattern, line_lower, re.IGNORECASE):
            return True
    return False


def has_row_label(line: str) -> bool:
    """Проверяет, содержит ли строка метку строки (Slow, Fast и т.д.)."""
    line_lower = line.lower()
    for pattern in ROW_LABEL_PATTERNS:
        if re.search(pattern, line_lower, re.IGNORECASE):
            return True
    return False


def adjust_number(match: re.Match, adjustment_percent: float) -> str:
    """Применяет корректировку к найденному числу."""
    value = float(match.group())
    adjusted = value * (1 + adjustment_percent / 100)
    return f"{adjusted:.2f}"


def process_file(input_path: Path, output_path: Path, adjustment_percent: float) -> None:
    """Обрабатывает файл: читает, корректирует, сохраняет."""
    with open(input_path, 'r', encoding='utf-8') as infile:
        lines = infile.readlines()

    processed_lines = []
    for line in lines:
        line_stripped = line.strip()
        
        # Пропускаем заголовки частот (строки с 1/1окт., 1/3окт.)
        if is_frequency_header(line):
            processed_lines.append(line)
        # Обрабатываем строки с метками (Slow, Fast, Leq и т.д.)
        elif has_row_label(line) or not line_stripped:
            # Применяем корректировку ко всем числам в строке
            adjusted_line = NUMBER_PATTERN.sub(
                lambda m: adjust_number(m, adjustment_percent), line
            )
            processed_lines.append(adjusted_line)
        # Все остальные строки (например, "корр.ур.") оставляем без изменений
        else:
            processed_lines.append(line)

    with open(output_path, 'w', encoding='utf-8') as outfile:
        outfile.writelines(processed_lines)

    print(f"Обработан файл: {input_path} -> {output_path}")
    print(f"Корректировка: {adjustment_percent:+.1f}%")


class AcousticDataAdjusterGUI:
    """Графический интерфейс для корректировки акустических данных."""
    
    def __init__(self, root):
        self.root = root
        self.root.title("Корректировка акустических данных")
        self.root.geometry("600x250")
        self.root.resizable(False, False)
        
        # Переменные для хранения данных
        self.input_file_var = tk.StringVar()
        self.adjustment_var = tk.DoubleVar(value=0.0)
        
        self._create_widgets()
    
    def _create_widgets(self):
        """Создает элементы интерфейса."""
        # Настраиваем веса колонок для правильного растяжения
        self.root.columnconfigure(0, weight=1)
        
        # Основной фрейм с отступами
        main_frame = ttk.Frame(self.root, padding="20")
        main_frame.grid(row=0, column=0, sticky=(tk.W, tk.E, tk.N, tk.S))
        main_frame.columnconfigure(1, weight=1)
        
        # Заголовок
        title_label = ttk.Label(main_frame, text="Корректировка акустических данных", font=("Arial", 12, "bold"))
        title_label.grid(row=0, column=0, columnspan=3, pady=(0, 20))
        
        # Поле выбора файла
        ttk.Label(main_frame, text="Файл для обработки:").grid(row=1, column=0, sticky=tk.W, pady=5)
        
        file_entry = ttk.Entry(main_frame, textvariable=self.input_file_var, width=50)
        file_entry.grid(row=1, column=1, padx=5, pady=5, sticky=(tk.W, tk.E))
        
        browse_btn = tk.Button(main_frame, text="Обзор...", command=self._browse_file, width=15,
                              bg='#f0f0f0', fg='black', activebackground='#0078d4', activeforeground='white')
        browse_btn.grid(row=1, column=2, pady=5)
        
        # Поле ввода процента со стрелочками (Spinbox)
        ttk.Label(main_frame, text="Процент коррекции:").grid(row=2, column=0, sticky=tk.W, pady=5)
        
        adjustment_spinbox = ttk.Spinbox(
            main_frame,
            from_=-100.0,
            to=100.0,
            increment=0.5,
            textvariable=self.adjustment_var,
            width=20,
            format="%.1f"
        )
        adjustment_spinbox.grid(row=2, column=1, sticky=tk.W, padx=5, pady=5)
        
        ttk.Label(main_frame, text="% (от -100% до +100%)").grid(row=2, column=2, sticky=tk.W, pady=5)
        
        # Кнопка запуска - делаем ее более заметной
        run_btn = tk.Button(main_frame, text="Выполнить корректировку", command=self._run_adjustment, width=30,
                           bg='#f0f0f0', fg='black', activebackground='#0078d4', activeforeground='white')
        run_btn.grid(row=3, column=0, columnspan=3, pady=25)
        
        # Статус
        self.status_label = ttk.Label(main_frame, text="", foreground="blue", font=("Arial", 10))
        self.status_label.grid(row=4, column=0, columnspan=3, pady=5)
    
    def _browse_file(self):
        """Открывает диалог выбора файла."""
        self.root.lift()  # Поднимаем окно на передний план
        self.root.focus_force()  # Фокусируемся на нем
        
        file_path = filedialog.askopenfilename(
            title="Выберите файл для обработки",
            filetypes=[("Text files", "*.txt"), ("All files", "*.*")],
            parent=self.root
        )
        if file_path:
            self.input_file_var.set(file_path)
    
    def _run_adjustment(self):
        """Запускает процесс корректировки."""
        input_path = self.input_file_var.get().strip()
        adjustment_percent = self.adjustment_var.get()
        
        # Валидация
        if not input_path:
            messagebox.showerror("Ошибка", "Выберите файл для обработки")
            return
        
        input_file = Path(input_path)
        if not input_file.exists():
            messagebox.showerror("Ошибка", f"Файл '{input_path}' не найден")
            return
        
        # Создаем имя выходного файла
        output_file = input_file.parent / f"{input_file.stem}_adjusted{input_file.suffix}"
        
        # Выполняем корректировку
        try:
            self.status_label.config(text="Обработка...", foreground="blue")
            self.root.update()
            
            process_file(input_file, output_file, adjustment_percent)
            
            self.status_label.config(text=f"Готово! Результат: {output_file.name}", foreground="green")
            messagebox.showinfo("Успех", f"Файл успешно обработан!\nРезультат сохранен в:\n{output_file}")
        except Exception as e:
            self.status_label.config(text="Ошибка!", foreground="red")
            messagebox.showerror("Ошибка", f"Ошибка при обработке файла:\n{e}")


def main():
    """Основная функция - запускает GUI."""
    root = tk.Tk()
    app = AcousticDataAdjusterGUI(root)
    root.mainloop()


if __name__ == "__main__":
    main()
