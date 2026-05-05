import json
import os
import requests
from datetime import datetime
from tkinter import *
from tkinter import ttk, messagebox

class CurrencyConverter:
    def __init__(self, root):
        self.root = root
        self.root.title("Currency Converter - Конвертер валют")
        self.root.geometry("900x650")
        self.root.resizable(True, True)

        # API настройки (бесплатный API от exchangerate-api.com)
        self.api_key = "ВАШ_API_КЛЮЧ"  # Замените на свой API ключ
        self.base_url = "https://v6.exchangerate-api.com/v6/"
        
        # Файл для хранения истории
        self.history_file = "conversion_history.json"
        self.history = self.load_history()
        
        # Доступные валюты
        self.currencies = [
            "USD", "EUR", "RUB", "GBP", "CNY", "JPY", "CAD", "AUD", "CHF", 
            "TRY", "UAH", "KZT", "BYN", "PLN", "INR", "BRL", "MXN", "SGD",
            "NZD", "NOK", "SEK", "DKK", "HKD", "KRW", "ZAR", "AED", "SAR"
        ]
        
        # Кэш для курсов валют
        self.exchange_rates = {}
        self.last_update = None
        
        self.create_widgets()
        self.update_status()

    def create_widgets(self):
        # Рамка для конвертации
        conv_frame = LabelFrame(self.root, text="💱 Конвертация валют", padx=15, pady=15, 
                                 font=("Arial", 12, "bold"))
        conv_frame.pack(fill="x", padx=10, pady=5)

        # Выбор исходной валюты
        Label(conv_frame, text="Из валюты:", font=("Arial", 10)).grid(row=0, column=0, sticky="e", padx=5, pady=8)
        self.from_currency = ttk.Combobox(conv_frame, values=self.currencies, width=10, font=("Arial", 10))
        self.from_currency.grid(row=0, column=1, padx=5, pady=8)
        self.from_currency.set("USD")

        # Выбор целевой валюты
        Label(conv_frame, text="В валюту:", font=("Arial", 10)).grid(row=0, column=2, sticky="e", padx=5, pady=8)
        self.to_currency = ttk.Combobox(conv_frame, values=self.currencies, width=10, font=("Arial", 10))
        self.to_currency.grid(row=0, column=3, padx=5, pady=8)
        self.to_currency.set("EUR")

        # Сумма для конвертации
        Label(conv_frame, text="Сумма:", font=("Arial", 10)).grid(row=1, column=0, sticky="e", padx=5, pady=8)
        self.amount_entry = Entry(conv_frame, width=20, font=("Arial", 10))
        self.amount_entry.grid(row=1, column=1, padx=5, pady=8)

        # Кнопка конвертации
        self.convert_btn = Button(conv_frame, text="🔄 Конвертировать", command=self.convert_currency,
                                  bg="#4CAF50", fg="white", font=("Arial", 10, "bold"), padx=20, pady=5)
        self.convert_btn.grid(row=1, column=2, columnspan=2, pady=8)

        # Результат конвертации
        Label(conv_frame, text="Результат:", font=("Arial", 10, "bold")).grid(row=2, column=0, sticky="e", padx=5, pady=8)
        self.result_label = Label(conv_frame, text="", font=("Arial", 12, "bold"), fg="blue")
        self.result_label.grid(row=2, column=1, columnspan=3, sticky="w", padx=5, pady=8)

        # Курс валюты
        self.rate_label = Label(conv_frame, text="", font=("Arial", 9), fg="gray")
        self.rate_label.grid(row=3, column=0, columnspan=4, pady=5)

        # Рамка для истории
        history_frame = LabelFrame(self.root, text="📜 История конвертаций", padx=10, pady=10, 
                                    font=("Arial", 12, "bold"))
        history_frame.pack(fill="both", expand=True, padx=10, pady=5)

        # Таблица истории с прокруткой
        scroll_y = Scrollbar(history_frame)
        scroll_y.pack(side="right", fill="y")

        scroll_x = Scrollbar(history_frame, orient="horizontal")
        scroll_x.pack(side="bottom", fill="x")

        self.tree = ttk.Treeview(history_frame, yscrollcommand=scroll_y.set, xscrollcommand=scroll_x.set,
                                 columns=("ID", "Дата", "Из", "В", "Сумма", "Результат", "Курс"), 
                                 show="headings", height=12)

        scroll_y.config(command=self.tree.yview)
        scroll_x.config(command=self.tree.xview)

        # Настройка колонок
        self.tree.heading("ID", text="№")
        self.tree.heading("Дата", text="Дата и время")
        self.tree.heading("Из", text="Из валюты")
        self.tree.heading("В", text="В валюту")
        self.tree.heading("Сумма", text="Сумма")
        self.tree.heading("Результат", text="Результат")
        self.tree.heading("Курс", text="Курс")

        self.tree.column("ID", width=50, anchor="center")
        self.tree.column("Дата", width=150, anchor="center")
        self.tree.column("Из", width=80, anchor="center")
        self.tree.column("В", width=80, anchor="center")
        self.tree.column("Сумма", width=120, anchor="center")
        self.tree.column("Результат", width=120, anchor="center")
        self.tree.column("Курс", width=100, anchor="center")

        self.tree.pack(fill="both", expand=True)

        # Рамка для кнопок управления
        control_frame = Frame(self.root)
        control_frame.pack(fill="x", padx=10, pady=10)

        Button(control_frame, text="🗑 Очистить историю", command=self.clear_history,
               bg="#f44336", fg="white", font=("Arial", 9, "bold"), padx=10).pack(side="left", padx=5)
        
        Button(control_frame, text="💾 Сохранить историю", command=self.save_history_manual,
               bg="#2196F3", fg="white", font=("Arial", 9, "bold"), padx=10).pack(side="left", padx=5)
        
        Button(control_frame, text="🔄 Обновить курсы", command=self.update_rates_manual,
               bg="#FF9800", fg="white", font=("Arial", 9, "bold"), padx=10).pack(side="left", padx=5)
        
        Button(control_frame, text="📊 Статистика", command=self.show_statistics,
               bg="#9C27B0", fg="white", font=("Arial", 9, "bold"), padx=10).pack(side="left", padx=5)

        # Статусная строка
        self.status_label = Label(self.root, text="✅ Готово", bd=1, relief=SUNKEN, anchor=W, 
                                   font=("Arial", 9), bg="#f0f0f0")
        self.status_label.pack(side="bottom", fill="x")

        # Информация о курсах
        self.info_label = Label(self.root, text="", font=("Arial", 9), fg="#666")
        self.info_label.pack(side="bottom", fill="x", pady=2)

    def get_exchange_rate(self, from_currency, to_currency):
        """Получение курса валюты через API"""
        # Проверяем кэш (обновляем раз в час)
        if self.last_update and (datetime.now() - self.last_update).seconds < 3600:
            cache_key = f"{from_currency}_{to_currency}"
            if cache_key in self.exchange_rates:
                return self.exchange_rates[cache_key]
        
        try:
            # Запрос к API
            url = f"{self.base_url}{self.api_key}/pair/{from_currency}/{to_currency}"
            response = requests.get(url, timeout=10)
            data = response.json()
            
            if response.status_code == 200 and data.get('result') == 'success':
                rate = data.get('conversion_rate')
                if rate:
                    # Сохраняем в кэш
                    cache_key = f"{from_currency}_{to_currency}"
                    self.exchange_rates[cache_key] = rate
                    
                    # Также сохраняем обратный курс
                    reverse_key = f"{to_currency}_{from_currency}"
                    self.exchange_rates[reverse_key] = 1 / rate
                    
                    self.last_update = datetime.now()
                    self.update_status()
                    return rate
            else:
                error_msg = data.get('error-type', 'Неизвестная ошибка')
                self.status_label.config(text=f"❌ Ошибка API: {error_msg}")
                return None
                
        except requests.exceptions.RequestException as e:
            messagebox.showerror("Ошибка", f"Не удалось连接到 API:\n{str(e)}")
            return None
        except Exception as e:
            messagebox.showerror("Ошибка", f"Произошла ошибка:\n{str(e)}")
            return None

    def convert_currency(self):
        """Конвертация валюты"""
        # Проверка API ключа
        if self.api_key == "ВАШ_API_КЛЮЧ":
            messagebox.showerror("Ошибка", "Пожалуйста, укажите API ключ в коде!\n\n"
                                          "Получите бесплатный ключ на:\nhttps://app.exchangerate-api.com/sign-up")
            return
        
        # Получаем данные
        from_curr = self.from_currency.get()
        to_curr = self.to_currency.get()
        amount_str = self.amount_entry.get().strip()
        
        # Проверка суммы
        if not amount_str:
            messagebox.showerror("Ошибка", "Введите сумму для конвертации!")
            return
        
        try:
            amount = float(amount_str)
            if amount <= 0:
                messagebox.showerror("Ошибка", "Сумма должна быть положительным числом!")
                return
        except ValueError:
            messagebox.showerror("Ошибка", "Сумма должна быть числом!")
            return
        
        # Проверка валют
        if from_curr == to_curr:
            messagebox.showwarning("Предупреждение", "Вы выбрали одинаковые валюты!")
            result = amount
            rate = 1
            self.result_label.config(text=f"{amount:.2f} {from_curr} = {result:.2f} {to_curr}")
            self.rate_label.config(text=f"Курс: 1 {from_curr} = {rate:.4f} {to_curr}")
        else:
            # Получаем курс
            self.status_label.config(text="⏳ Получение курса валют...")
            self.root.update()
            
            rate = self.get_exchange_rate(from_curr, to_curr)
            if rate is None:
                self.result_label.config(text="❌ Ошибка получения курса")
                self.status_label.config(text="❌ Не удалось получить курс валюты")
                return
            
            result = amount * rate
            self.result_label.config(text=f"{amount:.2f} {from_curr} = {result:.2f} {to_curr}")
            self.rate_label.config(text=f"Курс: 1 {from_curr} = {rate:.4f} {to_curr}")
        
        # Сохраняем в историю
        history_entry = {
            "id": self.get_next_id(),
            "datetime": datetime.now().strftime("%d.%m.%Y %H:%M:%S"),
            "from_currency": from_curr,
            "to_currency": to_curr,
            "amount": round(amount, 2),
            "result": round(result, 2),
            "rate": round(rate, 4) if rate else 1
        }
        
        self.history.append(history_entry)
        self.save_history()
        self.update_history_table()
        self.status_label.config(text=f"✅ Конвертация выполнена: {amount:.2f} {from_curr} → {result:.2f} {to_curr}")

    def update_history_table(self):
        """Обновление таблицы истории"""
        # Очищаем таблицу
        for item in self.tree.get_children():
            self.tree.delete(item)
        
        # Отображаем историю в обратном порядке (новые сверху)
        for entry in reversed(self.history):
            self.tree.insert("", "end", values=(
                entry['id'],
                entry['datetime'],
                entry['from_currency'],
                entry['to_currency'],
                f"{entry['amount']:.2f}",
                f"{entry['result']:.2f}",
                f"{entry['rate']:.4f}"
            ))
        
        self.update_info()

    def clear_history(self):
        """Очистка истории"""
        if messagebox.askyesno("Подтверждение", "Вы уверены, что хотите очистить всю историю конвертаций?"):
            self.history = []
            self.save_history()
            self.update_history_table()
            self.status_label.config(text="🗑 История очищена")

    def save_history(self):
        """Автоматическое сохранение истории в JSON"""
        try:
            with open(self.history_file, 'w', encoding='utf-8') as f:
                json.dump(self.history, f, ensure_ascii=False, indent=2)
        except Exception as e:
            messagebox.showerror("Ошибка", f"Не удалось сохранить историю: {e}")

    def save_history_manual(self):
        """Ручное сохранение истории"""
        self.save_history()
        messagebox.showinfo("Успех", "История сохранена в файл conversion_history.json")
        self.status_label.config(text="💾 История сохранена")

    def load_history(self):
        """Загрузка истории из JSON файла"""
        if os.path.exists(self.history_file):
            try:
                with open(self.history_file, 'r', encoding='utf-8') as f:
                    return json.load(f)
            except:
                return []
        return []

    def get_next_id(self):
        """Получение следующего ID для истории"""
        if not self.history:
            return 1
        return max(entry['id'] for entry in self.history) + 1

    def update_rates_manual(self):
        """Ручное обновление курсов валют"""
        if messagebox.askyesno("Обновление курсов", "Обновить курсы валют? Это сбросит кэш."):
            self.exchange_rates = {}
            self.last_update = None
            self.status_label.config(text="🔄 Кэш курсов очищен. При следующей конвертации курсы обновятся.")
            messagebox.showinfo("Успех", "Кэш курсов очищен")

    def show_statistics(self):
        """Показывает статистику по конвертациям"""
        if not self.history:
            messagebox.showinfo("Статистика", "История конвертаций пуста. Выполните несколько конвертаций.")
            return
        
        total_conversions = len(self.history)
        total_amount_usd = 0
        total_amount_rub = 0
        
        # Считаем статистику по валютам
        from_stats = {}
        to_stats = {}
        
        for entry in self.history:
            from_curr = entry['from_currency']
            to_curr = entry['to_currency']
            
            from_stats[from_curr] = from_stats.get(from_curr, 0) + 1
            to_stats[to_curr] = to_stats.get(to_curr, 0) + 1
            
            # Приблизительная статистика по суммам (в USD и RUB)
            if from_curr == "USD" and entry['to_currency'] == "RUB":
                total_amount_usd += entry['amount']
                total_amount_rub += entry['result']
            elif from_curr == "RUB" and entry['to_currency'] == "USD":
                total_amount_rub += entry['amount']
                total_amount_usd += entry['result']
        
        most_converted_from = max(from_stats.items(), key=lambda x: x[1]) if from_stats else ("Нет", 0)
        most_converted_to = max(to_stats.items(), key=lambda x: x[1]) if to_stats else ("Нет", 0)
        
        # Последние 5 конвертаций
        last_5 = "\n".join([f"  • {entry['amount']:.2f} {entry['from_currency']} → {entry['result']:.2f} {entry['to_currency']} ({entry['datetime']})" 
                            for entry in self.history[-5:]])
        
        stats_text = f"""📊 СТАТИСТИКА КОНВЕРТАЦИЙ

🔄 Всего конвертаций: {total_conversions}
💱 Чаще всего конвертируют из: {most_converted_from[0]} ({most_converted_from[1]} раз)
💵 Чаще всего конвертируют в: {most_converted_to[0]} ({most_converted_to[1]} раз)

💲 Конвертации USD ↔ RUB:
   Всего USD: ~{total_amount_usd:.2f}
   Всего RUB: ~{total_amount_rub:.2f}

🆕 Последние 5 конвертаций:
{last_5}

📅 Первая конвертация: {self.history[0]['datetime']}
📅 Последняя конвертация: {self.history[-1]['datetime']}"""
        
        messagebox.showinfo("📊 Статистика", stats_text)

    def update_status(self):
        """Обновление статуса курсов"""
        if self.last_update:
            time_diff = (datetime.now() - self.last_update).seconds // 60
            self.info_label.config(text=f"ℹ️ Курсы обновлены {time_diff} минут назад | Всего операций: {len(self.history)}")
        else:
            self.info_label.config(text=f"ℹ️ Курсы не обновлены | Всего операций: {len(self.history)}")

    def update_info(self):
        """Обновление информационной строки"""
        self.update_status()

if __name__ == "__main__":
    root = Tk()
    app = CurrencyConverter(root)
    root.mainloop()