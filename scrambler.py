#!/usr/bin/env python
# secret radio - voice scrambler
# record -> scramble with code -> save as wav
# other side: load wav -> enter same code -> decode and play
#
# python 2.7 + pyaudio
# xor obfuscation - not real encryption but makes audio unlistenable without the key

import Tkinter as tk
import tkFileDialog
import tkMessageBox
import pyaudio
import wave
import hashlib
import threading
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
        self.rec_thread = None

        self.build_ui()

    def build_ui(self):
        # code entry
        tk.Label(self, text="code:").grid(row=0, column=0, sticky="w", padx=5, pady=5)
        self.code_var = tk.StringVar()
        tk.Entry(self, textvariable=self.code_var, show="*", width=22).grid(row=0, column=1, columnspan=2, padx=5, pady=5)

        # record
        tk.Label(self, text="-- record --").grid(row=1, column=0, columnspan=3, pady=(8,2))
        self.rec_btn = tk.Button(self, text="start recording", command=self.start_rec, width=14)
        self.rec_btn.grid(row=2, column=0, padx=5, pady=3)
        self.stop_btn = tk.Button(self, text="stop", command=self.stop_rec, width=8, state=tk.DISABLED)
        self.stop_btn.grid(row=2, column=1, padx=5, pady=3)
        self.save_btn = tk.Button(self, text="save scrambled", command=self.save_scrambled, width=14, state=tk.DISABLED)
        self.save_btn.grid(row=3, column=0, padx=5, pady=3)

        # decode
        tk.Label(self, text="-- receive --").grid(row=4, column=0, columnspan=3, pady=(8,2))
        tk.Button(self, text="load + decode", command=self.decode, width=14).grid(row=5, column=0, padx=5, pady=3)

        # status
        self.status = tk.Label(self, text="ready", fg="gray", anchor="w")
        self.status.grid(row=6, column=0, columnspan=3, padx=5, pady=6, sticky="ew")

        self.pack(padx=8, pady=8)

    def set_status(self, msg, color="blue"):
        self.status.config(text=msg, fg=color)
        self.update()

    def get_key(self):
        code = self.code_var.get()
        if not code:
            tkMessageBox.showerror("error", "enter a code first")
            return None
        return hashlib.md5(code.encode("utf-8")).digest()

    def xor_audio(self, data, key):
        out = bytearray(data)
        klen = len(key)
        for i in xrange(len(out)):
            out[i] ^= key[i % klen]
        return bytes(out)

    def start_rec(self):
        self.frames = []
        self.recording = True
        self.rec_btn.config(state=tk.DISABLED)
        self.stop_btn.config(state=tk.NORMAL)
        self.save_btn.config(state=tk.DISABLED)
        self.set_status("recording...")

        # use a thread so the ui doesnt freeze
        self.rec_thread = threading.Thread(target=self._rec_loop)
        self.rec_thread.daemon = True
        self.rec_thread.start()

    def _rec_loop(self):
        stream = self.audio.open(format=FORMAT, channels=CHANNELS,
                                 rate=RATE, input=True,
                                 frames_per_buffer=CHUNK)
        while self.recording:
            data = stream.read(CHUNK, exception_on_overflow=False)
            self.frames.append(data)
        stream.stop_stream()
        stream.close()

    def stop_rec(self):
        self.recording = False
        if self.rec_thread:
            self.rec_thread.join()
        self.rec_btn.config(state=tk.NORMAL)
        self.stop_btn.config(state=tk.DISABLED)
        if self.frames:
            secs = len(self.frames) * CHUNK / float(RATE)
            self.set_status("recorded %.1fs" % secs, "green")
            self.save_btn.config(state=tk.NORMAL)
        else:
            self.set_status("nothing recorded", "red")

    def save_scrambled(self):
        key = self.get_key()
        if key is None:
            return

        path = tkFileDialog.asksaveasfilename(
            defaultextension=".wav",
            filetypes=[("WAV", "*.wav")],
            title="save scrambled file"
        )
        if not path:
            return

        self.set_status("scrambling...")
        raw = b"".join(self.frames)
        scrambled = self.xor_audio(raw, key)

        wf = wave.open(path, "wb")
        wf.setnchannels(CHANNELS)
        wf.setsampwidth(self.audio.get_sample_size(FORMAT))
        wf.setframerate(RATE)
        wf.writeframes(scrambled)
        wf.close()
        self.set_status("saved: " + os.path.basename(path), "green")

    def decode(self):
        key = self.get_key()
        if key is None:
            return

        path = tkFileDialog.askopenfilename(
            filetypes=[("WAV", "*.wav")],
            title="load scrambled file"
        )
        if not path:
            return

        self.set_status("decoding...")
        try:
            wf = wave.open(path, "rb")
            data = wf.readframes(wf.getnframes())
            ch = wf.getnchannels()
            sw = wf.getsampwidth()
            fr = wf.getframerate()
            wf.close()
        except Exception as ex:
            tkMessageBox.showerror("error", str(ex))
            return

        audio = self.xor_audio(data, key)

        self.set_status("playing...")
        stream = self.audio.open(
            format=self.audio.get_format_from_width(sw),
            channels=ch, rate=fr, output=True
        )
        # play in chunks, playing whole thing at once caused buffer issues
        for i in xrange(0, len(audio), CHUNK):
            stream.write(audio[i:i+CHUNK])
        stream.stop_stream()
        stream.close()
        self.set_status("done", "green")

    def on_close(self):
        self.audio.terminate()
        self.master.destroy()


def main():
    root = tk.Tk()
    app = App(master=root)
    root.protocol("WM_DELETE_WINDOW", app.on_close)
    root.mainloop()

main()
