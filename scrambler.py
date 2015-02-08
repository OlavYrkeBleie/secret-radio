#!/usr/bin/env python
# secret radio - voice scrambler
# record voice, scramble with passphrase, save as wav
# other side loads wav, enters same passphrase, hears the original
#
# python 2.7 + pyaudio
# xor on the audio bytes with md5 of passphrase as key

import Tkinter as tk
import tkMessageBox
import pyaudio
import wave
import hashlib
import os

CHUNK = 1024
FORMAT = pyaudio.paInt16
CHANNELS = 1
RATE = 44100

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

        self.rec_btn = tk.Button(self, text="start recording", command=self.start_rec, width=14)
        self.rec_btn.grid(row=1, column=0, padx=5, pady=3)
        tk.Button(self, text="stop", command=self.stop_rec, width=8).grid(row=1, column=1, padx=5, pady=3)
        tk.Button(self, text="save scrambled", command=self.save_scrambled, width=14).grid(row=2, column=0, padx=5, pady=3)
        tk.Button(self, text="load + decode", command=self.decode, width=14).grid(row=3, column=0, padx=5, pady=3)

        self.pack(padx=8, pady=8)

    def get_key(self):
        code = self.code_var.get()
        if not code:
            tkMessageBox.showerror("error", "enter a code first")
            return None
        # md5 gives 16 bytes, use as repeating xor key
        return hashlib.md5(code.encode("utf-8")).digest()

    def xor_audio(self, data, key):
        # xor every byte with repeating key
        # same function works for both scramble and unscramble
        # xor(xor(x, k), k) == x always
        out = bytearray(data)
        klen = len(key)
        for i in xrange(len(out)):
            out[i] ^= key[i % klen]
        return bytes(out)

    def start_rec(self):
        self.frames = []
        self.recording = True
        stream = self.audio.open(format=FORMAT, channels=CHANNELS,
                                 rate=RATE, input=True,
                                 frames_per_buffer=CHUNK)
        while self.recording:
            data = stream.read(CHUNK, exception_on_overflow=False)
            self.frames.append(data)
            self.update()
        stream.stop_stream()
        stream.close()

    def stop_rec(self):
        self.recording = False

    def save_scrambled(self):
        key = self.get_key()
        if key is None:
            return
        if not self.frames:
            tkMessageBox.showerror("error", "nothing recorded yet")
            return

        raw = b"".join(self.frames)
        scrambled = self.xor_audio(raw, key)

        # save wav with scrambled audio data
        # wav header stays normal, only the audio bytes are scrambled
        wf = wave.open("scrambled.wav", "wb")
        wf.setnchannels(CHANNELS)
        wf.setsampwidth(self.audio.get_sample_size(FORMAT))
        wf.setframerate(RATE)
        wf.writeframes(scrambled)
        wf.close()
        tkMessageBox.showinfo("saved", "saved as scrambled.wav\nsend this to the other person")

    def decode(self):
        key = self.get_key()
        if key is None:
            return

        try:
            wf = wave.open("scrambled.wav", "rb")
            data = wf.readframes(wf.getnframes())
            ch = wf.getnchannels()
            sw = wf.getsampwidth()
            fr = wf.getframerate()
            wf.close()
        except Exception as ex:
            tkMessageBox.showerror("error", "couldnt open scrambled.wav: " + str(ex))
            return

        # xor to unscramble - same operation as scramble
        audio = self.xor_audio(data, key)

        # play it
        stream = self.audio.open(format=self.audio.get_format_from_width(sw),
                                 channels=ch, rate=fr, output=True)
        # play in chunks so it doesnt hang
        for i in xrange(0, len(audio), CHUNK):
            stream.write(audio[i:i+CHUNK])
        stream.stop_stream()
        stream.close()

    def on_close(self):
        self.audio.terminate()
        self.master.destroy()


def main():
    root = tk.Tk()
    app = App(master=root)
    root.protocol("WM_DELETE_WINDOW", app.on_close)
    root.mainloop()

main()
