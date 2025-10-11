import os
import argparse
import shlex
import json
import zipfile
import datetime
import calendar

class terminal:
    def __init__(self, args = None):
        # получаем имя пользователя
        self.user = os.popen('whoami').read().strip()
        # вывод в консоль user + что-то
        self.command_string = self.user + "@VFS ~ % "
        self.current_dir = 'test_vfs/'
        self.vfs_meta = {}  # ключ: имя файла, значение: владелец
        # настройка из аргументов

        self.args = self.parser_arguments() if args is None else args

        self.vfs_path = None
        self.script_path = None
        self.config_path = None

        if self.args is not None:
            self.vfs_path = self.args.vfs_path
            self.script_path = self.args.script_path
            self.config_path = self.args.config_path

        if self.config_path:
            try:
                with open(self.config_path, "r", encoding="utf-8") as f:
                    config_data = json.load(f)

                # подтягиваем значения из JSON, если они есть
                if "vfs_path" in config_data and not self.vfs_path:
                    self.vfs_path = config_data["vfs_path"]

                if "script_path" in config_data and not self.script_path:
                    self.script_path = config_data["script_path"]

            except FileNotFoundError:
                print(f"[ERROR] Конфигурационный файл '{self.config_path}' не найден")
            except json.JSONDecodeError:
                print(f"[ERROR] Ошибка в формате JSON файла '{self.config_path}'")

        print("=== Emulator configuration ===")
        print(f"vfs_path   : {self.vfs_path}")
        print(f"script_path: {self.script_path}")
        print(f"config_path: {self.config_path}")
        print("==============================")
        self.vfs_files = []
        self.load_vfs()

    def execute_script(self):
        if not self.script_path:
            print("[INFO] Стартовый скрипт не указан.")
            return
        try:
            with open(self.script_path, "r", encoding="utf-8") as f:
                lines = f.readlines()
            for line in lines:
                line = line.strip()
                if not line or line.startswith("#"):
                    continue
                print(f"$ {line}")
                self.get_command(line)
        except FileNotFoundError:
            print(f"[ERROR] Стартовый скрипт '{self.script_path}' не найден.")

    # обработка команд
    def get_command(self, command):
        # разбиваем команду с учетом ковычек
        parts = shlex.split(command)

        if not parts:
            return ""

        command_name = parts[0]
        args = parts[1:]

        if command_name[0] == "$":
            try:
                print(os.environ[command_name[1:]])
            except:
                print("не найдено")

        if command_name == "vfs-init":
            self.vfs_files = []
            print("[OK] VFS сброшена и инициализирована по умолчанию (пустая).")
            return

        if command_name == "ls":
            if not self.vfs_files:
                print('[EMPTY] Виртуальная ФС пуста.')
                return
            for name in self.vfs_files:
                if name.startswith(self.current_dir):
                    print(name.replace(self.current_dir, '', 1))
            return

        if command_name == "cd":
            if not args:
                self.current_dir = "test_vfs/"
            else:
                path = args[0]
                if path == "..":
                    self.current_dir = os.path.dirname(self.current_dir.rstrip("/")) + "/"
                elif any(f.startswith(self.current_dir + path + "/") for f in self.vfs_files):
                    self.current_dir = self.current_dir + path + "/"
                else:
                    print(f"[ERROR] Папка '{path}' не найдена")
            return
        if command_name == "exit":
            exit()

        if command_name == "cal":
            now = datetime.datetime.now()
            print(calendar.month(now.year, now.month))
            return

        if command_name == "head":
            if not args:
                print(f"ERROR укажите путь к файлу")
                return

            target = args[0];
            try:
                # открываем ZIP-архив с виртуальной ФС
                with zipfile.ZipFile(self.vfs_path, "r") as zip_ref:
                    # открываем файл внутри архива
                    with zip_ref.open(target) as f:
                        # читаем и выводим первые 5 строк
                        for i, line in enumerate(f):
                            if i >= 5:  # ограничение: 5 строк
                                break
                            print(line.decode("utf-8").rstrip())  # декодируем байты и убираем \n
            except KeyError:
                print(f"[ERROR] Файл '{target}' не найден в VFS.")
            return

        if command_name == "cp":
            if len(args) != 2:
                print("[ERROR] Использование: cp <источник> <назначение>")
                return

            src, dst = args

            # проверяем, существует ли источник
            if src not in self.vfs_files:
                print(f"[ERROR] Файл '{src}' не найден в VFS.")
                return

            # копируем файл в список
            if dst in self.vfs_files:
                print(f"[ERROR] Файл '{dst}' уже существует.")
                return

            self.vfs_files.append(dst)
            # копируем метаданные, если есть
            if src in self.vfs_meta:
                self.vfs_meta[dst] = self.vfs_meta[src]

            print(f"[OK] Файл '{src}' скопирован в '{dst}'.")
            return

        if command_name == "chown":
            if len(args) != 2:
                print("[ERROR] Использование: chown <владелец> <файл>")
                return

            owner, filename = args
            if filename not in self.vfs_files:
                print(f"[ERROR] Файл '{filename}' не найден.")
                return

            self.vfs_meta[filename] = owner
            print(f"[OK] Владелец файла '{filename}' изменён на '{owner}'.")
            return

        if command_name == "meta":
            if not self.vfs_meta:
                print("[INFO] Метаданные пусты.")
                return
            for file, owner in self.vfs_meta.items():
                print(f"{file}: {owner}")
            return

        if command_name == "VFS":
            print('...')
        else:
            print("command not found")


    def parser_arguments(self):
        parser = argparse.ArgumentParser(description="Эмулятор UNIX-подобный командной строке")

        parser.add_argument('--vfs-path', type=str, default=None, help='Путь к VFS (папка/файл)')
        parser.add_argument('--script-path', type=str, default=None, help='Путь к стартовому скрипту')
        parser.add_argument('--config-path', type=str, default=None, help='Путь к JSON конфигурационному файлу')

        return parser.parse_args()

    # непрерывное считывание команд
    def run(self):
        while True:
            command = str(input(self.command_string)).strip()
            self.get_command(command)

    def load_vfs(self):
        if not self.vfs_path:
            print("[INFO] Путь к VFS не указан.")
            return

        try:
            with zipfile.ZipFile(self.vfs_path, "r") as zip_ref:
                self.vfs_files = zip_ref.namelist()
            print(f"[OK] VFS загружена: {self.vfs_path}")
            print(f"Содержимое ({len(self.vfs_files)} элементов):")
            for name in self.vfs_files:
                print(" -", name)
        except FileNotFoundError:
            print(f"[ERROR] Файл VFS '{self.vfs_path}' не найден.")
            self.vfs_files = []
        except zipfile.BadZipFile:
            print(f"[ERROR] Файл '{self.vfs_path}' не является корректным ZIP-архивом.")
            self.vfs_files = []


if __name__ == "__main__":

    # создаем терминал с аргументами
    term = terminal()
    term.execute_script()
    term.run()