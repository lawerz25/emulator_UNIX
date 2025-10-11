import os              # работа с операционной системой (пути, команды и т.д.)
import argparse        # для обработки аргументов командной строки
import shlex           # разбивает введённые команды с учётом кавычек
import json            # для чтения конфигурационного файла config.json
import zipfile         # для работы с ZIP-архивом
import datetime        # для даты и времени
import calendar        # для вывода календаря

# основной класс
class terminal:
    def __init__(self, args=None):
        # получаем имя пользователя из системы
        self.user = os.popen('whoami').read().strip()
        # формируем строку приглашения (prompt), как в UNIX
        self.command_string = self.user + "@VFS ~ % "
        # текущая директория в VFS
        self.current_dir = 'test_vfs/'
        # словарь метаданных: файл -> владелец (используется в chown)
        self.vfs_meta = {}

        # парсим аргументы командной строки (если они переданы)
        self.args = self.parser_arguments() if args is None else args

        # инициализация переменных путей
        self.vfs_path = None
        self.script_path = None
        self.config_path = None

        # сохраняем пути, если переданы через аргументы
        if self.args is not None:
            self.vfs_path = self.args.vfs_path
            self.script_path = self.args.script_path
            self.config_path = self.args.config_path

        # если указан конфигурационный файл — читаем его
        if self.config_path:
            try:
                with open(self.config_path, "r", encoding="utf-8") as f:
                    config_data = json.load(f)

                # подставляем пути из JSON, если их не было в аргументах
                if "vfs_path" in config_data and not self.vfs_path:
                    self.vfs_path = config_data["vfs_path"]

                if "script_path" in config_data and not self.script_path:
                    self.script_path = config_data["script_path"]

            # обработка ошибок
            except FileNotFoundError:
                print(f"Конфигурационный файл '{self.config_path}' не найден")
            except json.JSONDecodeError:
                print(f"Ошибка в формате JSON файла '{self.config_path}'")

        # вывод конфигурации эмулятора
        print(f"vfs_path   : {self.vfs_path}")
        print(f"script_path: {self.script_path}")
        print(f"config_path: {self.config_path}")

        # список файлов виртуальной ФС
        self.vfs_files = []
        # загружаем содержимое VFS
        self.load_vfs()

    # Выполнение стартового скрипта команд
    def execute_script(self):
        if not self.script_path:
            print("Стартовый скрипт не указан.")
            return
        try:
            # читаем файл построчно
            with open(self.script_path, "r", encoding="utf-8") as f:
                lines = f.readlines()
            for line in lines:
                line = line.strip()
                # пропускаем пустые строки и комментарии
                if not line or line.startswith("#"):
                    continue
                print(f"$ {line}")
                self.get_command(line)  # выполняем команду
        except FileNotFoundError:
            print(f"Стартовый скрипт '{self.script_path}' не найден.")


    # обработка команд
    def get_command(self, command):
        # разбиваем команду с учётом кавычек и аргументов
        parts = shlex.split(command)

        if not parts:
            return ""

        command_name = parts[0]   # сама команда (например, ls)
        args = parts[1:]          # список аргументов

        # поддержка переменных окружения ($PATH и т.п.)
        if command_name[0] == "$":
            try:
                print(os.environ[command_name[1:]])
            except:
                print("не найдено")

        # команда ls
        if command_name == "ls":
            if not self.vfs_files:
                print('Виртуальная ФС пуста.')
                return
            # выводим только те файлы, которые находятся в текущей директории
            for name in self.vfs_files:
                if name.startswith(self.current_dir):
                    print(name.replace(self.current_dir, '', 1))
            return

        # команда cd
        if command_name == "cd":
            if not args:
                # если без аргументов — возвращаемся в корень
                self.current_dir = "test_vfs/"
            else:
                path = args[0]
                if path == "..":
                    # переход на уровень выше
                    self.current_dir = os.path.dirname(self.current_dir.rstrip("/")) + "/"
                elif any(f.startswith(self.current_dir + path + "/") for f in self.vfs_files):
                    # если директория существует — заходим в неё
                    self.current_dir = self.current_dir + path + "/"
                else:
                    print(f"Папка '{path}' не найдена")
            return

        # команда exit
        if command_name == "exit":
            exit()

        # команда cal
        if command_name == "cal":
            now = datetime.datetime.now()
            # вывод календаря текущего месяца
            print(calendar.month(now.year, now.month))
            return

        # команда head
        if command_name == "head":
            if not args:
                print(f"укажите путь к файлу")
                return

            target = args[0]
            try:
                # открываем ZIP-архив с виртуальной ФС
                with zipfile.ZipFile(self.vfs_path, "r") as zip_ref:
                    # открываем файл внутри архива
                    with zip_ref.open(target) as f:
                        # читаем и выводим первые 5 строк файла
                        for i, line in enumerate(f):
                            if i >= 5:
                                break
                            print(line.decode("utf-8").rstrip())
            except KeyError:
                print(f"Файл '{target}' не найден в VFS.")
            return

        # команда cp
        if command_name == "cp":
            if len(args) != 2:
                print("Использование: cp <источник> <назначение>")
                return

            src, dst = args
            if src not in self.vfs_files:
                print(f"Файл '{src}' не найден в VFS.")
                return
            if dst in self.vfs_files:
                print(f"Файл '{dst}' уже существует.")
                return

            # добавляем копию файла в список
            self.vfs_files.append(dst)
            # копируем метаданные владельца, если есть
            if src in self.vfs_meta:
                self.vfs_meta[dst] = self.vfs_meta[src]

            print(f"Файл '{src}' скопирован в '{dst}'.")
            return

         # команда vfs-init
        if command_name == "vfs-init":
            self.vfs_files = []  # очищаем список файлов
            print("VFS сброшена и инициализирована по умолчанию (пустая).")
            return

        # команда chown
        if command_name == "chown":
            if len(args) != 2:
                print("Использование: chown <владелец> <файл>")
                return

            owner, filename = args
            if filename not in self.vfs_files:
                print(f"Файл '{filename}' не найден.")
                return

            # записываем нового владельца в метаданные
            self.vfs_meta[filename] = owner
            print(f"Владелец файла '{filename}' изменён на '{owner}'.")
            return

        # команда meta
        if command_name == "meta":
            if not self.vfs_meta:
                print("Метаданные пусты.")
                return
            # выводим список владельцев всех файлов
            for file, owner in self.vfs_meta.items():
                print(f"{file}: {owner}")
            return

        # заглушка на будущее
        if command_name == "VFS":
            print('...')
        else:
            # если команда не найдена
            print("command not found")

    # Парсер аргументов командной строки
    def parser_arguments(self):
        parser = argparse.ArgumentParser(description="Эмулятор UNIX-подобный командной строки")
        parser.add_argument('--vfs-path', type=str, default=None, help='Путь к VFS (папка/файл)')
        parser.add_argument('--script-path', type=str, default=None, help='Путь к стартовому скрипту')
        parser.add_argument('--config-path', type=str, default=None, help='Путь к JSON конфигурационному файлу')
        return parser.parse_args()

    # ручной ввод команд
    def run(self):
        while True:
            command = str(input(self.command_string)).strip()
            self.get_command(command)

    # Загрузка виртуальной файловой системы из ZIP-архива
    def load_vfs(self):
        if not self.vfs_path:
            print("Путь к VFS не указан.")
            return

        try:
            # открываем ZIP и читаем список файлов
            with zipfile.ZipFile(self.vfs_path, "r") as zip_ref:
                self.vfs_files = zip_ref.namelist()
            print(f"VFS загружена: {self.vfs_path}")
            print(f"Содержимое ({len(self.vfs_files)} элементов):")
            for name in self.vfs_files:
                print(" -", name)
        except FileNotFoundError:
            print(f"Файл VFS '{self.vfs_path}' не найден.")
            self.vfs_files = []
        except zipfile.BadZipFile:
            print(f"Файл '{self.vfs_path}' не является корректным ZIP-архивом.")
            self.vfs_files = []

# запуск программы
if __name__ == "__main__":
    term = terminal()         # создаём экземпляр эмулятора
    term.execute_script()     # выполняем стартовый скрипт если есть
    term.run()                # запускаем ручной ввод команд