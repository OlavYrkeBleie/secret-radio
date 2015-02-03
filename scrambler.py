#!/usr/bin/env python
# secret radio
# trying to make a voice scrambler where u need a code to hear it
# - olavyb 2015

import Tkinter as tk

# todo: add recording
# todo: scramble audio with passphrase
# todo: send file to someone with same program

root = tk.Tk()
root.title("secret radio")
root.geometry("300x200")

tk.Label(root, text="secret radio", font=("Arial", 14)).pack(pady=20)
tk.Label(root, text="(not working yet)").pack()

root.mainloop()
