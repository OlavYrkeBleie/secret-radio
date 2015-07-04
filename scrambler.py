#!/usr/bin/env python
# secret radio - voice scrambler / descrambler
# record voice, scramble with passphrase, send wav to someone, they decode it
#
# python 2.7
# requires: pyaudio  (pip install pyaudio)
#
# how it works:
#   take raw pcm audio bytes from mic
#   xor every byte with repeating key = sha256(passphrase) truncated
#   save as wav - sounds like static without the key
#   other side xors with same key, gets original audio back
#
# note: obfuscation only. good enough to keep casual listeners out, not real encryption.
# dont rely on this for anything actually sensitive.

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

class SecretRadio(tk.Frame):

    def __init__(self, master=None):
        tk.Frame.__init__(self, master)
        self.master = master
        self.master.title("secret radio v0.7")

        self.audio = pyaudio.PyAudio()
        self.recording = False
        self.frames = []
        self.rec_thread = None

        self.build_ui()

    def build_ui(self):
        # passphrase row
        tk.Label(self, text="passphrase:").grid(row=0, column=0, sticky="w", padx=5, pady=5)
        self.code_var = tk.StringVar()
        self.code_entry = tk.Entry(self, textvariable=self.code_var, show="*", width=20)
        self.code_entry.grid(row=0, column=1, columnspan=2, padx=5, pady=5, sticky="ew")
        self.show_var = tk.BooleanVar()
        tk.Checkbutton(self, text="show", variable=self.show_var, command=self.toggle_show).grid(row=0, column=3, padx=3)

        # record section
        tk.Label(self, text="--- send ---").grid(row=1, column=0, columnspan=4, pady=(8,2))
        self.rec_btn = tk.Button(self, text="start recording", command=self.start_rec, width=14)
        self.rec_btn.grid(row=2, column=0, columnspan=2, padx=5, pady=3)
        self.stop_btn = tk.Button(self, text="stop", command=self.stop_rec, width=8, state=tk.DISABLED)
        self.stop_btn.grid(row=2, column=2, padx=5, pady=3)
        self.save_btn = tk.Button(self, text="scramble + save", command=self.save_scrambled, width=14, state=tk.DISABLED)
        self.save_btn.grid(row=3, column=0, columnspan=2, padx=5, pady=3)

        # receive section
        tk.Label(self, text="--- receive ---").grid(row=4, column=0, columnspan=4, pady=(8,2))
        tk.Button(self, text="load + decode", command=self.load_decode, width=14).grid(row=5, column=0, columnspan=2, padx=5, pady=3)

        # status
        self.status_var = tk.StringVar()
        self.status_var.set("ready")
        self.status_lbl = tk.Label(self, textvariable=self.status_var, fg="gray", anchor="w")
        self.status_lbl.grid(row=6, column=0, columnspan=4, padx=5, pady=6, sticky="ew")

        self.pack(padx=10, pady=10)

    def toggle_show(self):
        self.code_entry.config(show="" if self.show_var.get() else "*")

    def set_status(self, msg, color="blue"):
        self.status_var.set(msg)
        self.status_lbl.config(fg=color)
        self.update()

    def get_key(self):
        code = self.code_var.get().strip()
        if not code:
            tkMessageBox.showerror("error", "enter a passphrase first")
            return None
        # sha256 gives 32 bytes - more key material than md5 was giving
        return hashlib.sha256(code.encode("utf-8")).digest()

    def xor_audio(self, data, key):
        # xor every byte of audio data with repeating key
        # same function used for scramble AND unscramble (xor is its own inverse)
        out = bytearray(data)
        klen = len(key)
        # loop over every byte, xor with key byte at same position (wrapping)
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
            self.set_status("recorded %.1f seconds" % secs, "green")
            self.save_btn.config(state=tk.NORMAL)
        else:
            self.set_status("nothing recorded", "red")

    def save_scrambled(self):
        key = self.get_key()
        if key is None:
            return
        if not self.frames:
            tkMessageBox.showerror("error", "nothing recorded")
            return

        path = tkFileDialog.asksaveasfilename(
            defaultextension=".wav",
            filetypes=[("WAV file", "*.wav")],
            title="save scrambled file"
        )
        if not path:
            return

        self.set_status("scrambling...")
        raw = b"".join(self.frames)

        if not raw:
            tkMessageBox.showerror("error", "recording is empty")
            return

        scrambled = self.xor_audio(raw, key)

        wf = wave.open(path, "wb")
        wf.setnchannels(CHANNELS)
        wf.setsampwidth(self.audio.get_sample_size(FORMAT))
        wf.setframerate(RATE)
        wf.writeframes(scrambled)
        wf.close()

        self.set_status("saved: " + os.path.basename(path), "green")

    def load_decode(self):
        key = self.get_key()
        if key is None:
            return

        path = tkFileDialog.askopenfilename(
            filetypes=[("WAV file", "*.wav")],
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
            tkMessageBox.showerror("error", "could not open: " + str(ex))
            self.set_status("error", "red")
            return

        audio = self.xor_audio(data, key)

        self.set_status("playing...")
        stream = self.audio.open(
            format=self.audio.get_format_from_width(sw),
            channels=ch, rate=fr, output=True
        )
        for i in xrange(0, len(audio), CHUNK):
            stream.write(audio[i:i+CHUNK])
        stream.stop_stream()
        stream.close()
        fname = os.path.basename(path)
        self.set_status("decoded " + fname + " ok", "green")

    def on_close(self):
        self.audio.terminate()
        self.master.destroy()


def main():
    root = tk.Tk()
    app = SecretRadio(master=root)
    root.protocol("WM_DELETE_WINDOW", app.on_close)
    root.mainloop()

main()
