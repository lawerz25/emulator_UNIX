import os
import argparse
import shlex


class terminal:
    def __init__(self):
        # получаем имя пользователя
        self.user = os.popen('whoami').read().strip()
        # вывод в консоль user + что-то
        self.command_string = self.user + "@VFS ~ % "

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

        if command_name == "ls":
            if not args:
                print('ls executed with no args')
            else:
                print(f'ls executed with args: {args}')

        if command_name == "cd":
            if not args:
                print('cd executed with no args')
            else:
                print(f'cd executed with args: {args}')

        if command_name == "exit":
            exit()

        if command_name == "VFS":
            print('...')
        else:
            print("command not found")

    # непрерывное считывание команд
    def run(self):
        while True:
            command = str(input(self.command_string)).strip()
            self.get_command(command)


if __name__ == "__main__":
    term = terminal()
    term.run()