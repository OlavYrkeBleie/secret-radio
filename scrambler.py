#!/usr/bin/env python
# secret radio - voice scrambler
# record voice, scramble with a passphrase, send to someone, they decode it
#
# needs python 2.7 and pyaudio
# pip install pyaudio

import Tkinter as tk
import tkMessageBox
import pyaudio

CHUNK = 1024
FORMAT = pyaudio.paInt16
CHANNELS = 1
RATE = 44100

class App(tk.Frame):

    def __init__(self, master=None):
        tk.Frame.__init__(self, master)
        self.master = master
        self.master.title("secret radio")

        # passphrase / code
        tk.Label(self, text="code:").grid(row=0, column=0, sticky="w", padx=5, pady=5)
        self.code_var = tk.StringVar()
        tk.Entry(self, textvariable=self.code_var, show="*", width=22).grid(row=0, column=1, padx=5, pady=5)

        # record buttons
        tk.Button(self, text="start recording", command=self.start_rec, width=14).grid(row=1, column=0, padx=5, pady=3)
        tk.Button(self, text="stop", command=self.stop_rec, width=8).grid(row=1, column=1, padx=5, pady=3)

        # scramble/save
        tk.Button(self, text="save scrambled", command=self.save, width=14).grid(row=2, column=0, padx=5, pady=3)

        # decode
        tk.Button(self, text="load + decode", command=self.decode, width=14).grid(row=3, column=0, padx=5, pady=3)

        self.pack(padx=8, pady=8)

    def start_rec(self):
        # todo
        tkMessageBox.showinfo("not done", "recording not done yet")

    def stop_rec(self):
        pass

    def save(self):
        pass

    def decode(self):
        pass


def main():
    root = tk.Tk()
    app = App(master=root)
    root.mainloop()

main()
