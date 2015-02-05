#!/usr/bin/env python
# secret radio - voice scrambler
# record voice with a passphrase, other side decodes with same passphrase
#
# python 2.7 + pyaudio

import Tkinter as tk
import tkMessageBox
import pyaudio
import wave
import os

CHUNK = 1024
FORMAT = pyaudio.paInt16
CHANNELS = 1
RATE = 44100
TMPFILE = "recording_tmp.wav"

class App(tk.Frame):

    def __init__(self, master=None):
        tk.Frame.__init__(self, master)
        self.master = master
        self.master.title("secret radio")

        self.audio = pyaudio.PyAudio()
        self.recording = False
        self.frames = []

        # code field
        tk.Label(self, text="code:").grid(row=0, column=0, sticky="w", padx=5, pady=5)
        self.code_var = tk.StringVar()
        tk.Entry(self, textvariable=self.code_var, show="*", width=22).grid(row=0, column=1, padx=5, pady=5)

        # record buttons
        self.rec_btn = tk.Button(self, text="start recording", command=self.start_rec, width=14)
        self.rec_btn.grid(row=1, column=0, padx=5, pady=3)
        self.stop_btn = tk.Button(self, text="stop", command=self.stop_rec, width=8)
        self.stop_btn.grid(row=1, column=1, padx=5, pady=3)

        tk.Button(self, text="save scrambled", command=self.save, width=14).grid(row=2, column=0, padx=5, pady=3)
        tk.Button(self, text="load + decode", command=self.decode, width=14).grid(row=3, column=0, padx=5, pady=3)

        self.pack(padx=8, pady=8)

    def start_rec(self):
        if not self.code_var.get():
            tkMessageBox.showerror("error", "enter a code first")
            return
        self.frames = []
        self.recording = True

        # open stream and record - this blocks the ui but works for now
        stream = self.audio.open(format=FORMAT, channels=CHANNELS,
                                 rate=RATE, input=True,
                                 frames_per_buffer=CHUNK)
        # record until stop is clicked - todo: this doesnt work because of blocking
        # need to fix this with threading
        while self.recording:
            data = stream.read(CHUNK)
            self.frames.append(data)
            self.update()  # try to keep ui responsive
        stream.stop_stream()
        stream.close()

    def stop_rec(self):
        self.recording = False

    def save(self):
        if not self.frames:
            tkMessageBox.showerror("error", "nothing recorded")
            return
        # just save raw for now, scramble coming soon
        wf = wave.open("output.wav", "wb")
        wf.setnchannels(CHANNELS)
        wf.setsampwidth(self.audio.get_sample_size(FORMAT))
        wf.setframerate(RATE)
        wf.writeframes(b"".join(self.frames))
        wf.close()
        tkMessageBox.showinfo("saved", "saved to output.wav")

    def decode(self):
        # todo
        tkMessageBox.showinfo("todo", "decode not done yet")

    def on_close(self):
        self.audio.terminate()
        self.master.destroy()


def main():
    root = tk.Tk()
    app = App(master=root)
    root.protocol("WM_DELETE_WINDOW", app.on_close)
    root.mainloop()

main()
