import tkinter as tk
from tkinter import ttk, messagebox
import time

# --- Helper Functions ---
def to_bin(n, width):
    return format(n & ((1 << width) - 1), f'0{width}b')

def parse_input(s):
    s = s.strip()
    if s.startswith('0b'):
        return int(s, 2)
    return int(s)

def signed(n, width):
    msb = 1 << (width - 1)
    return n - (1 << width) if n & msb else n

def mask(x, width):
    return x & ((1 << width) - 1)

# --- Main Class ---
class DivisionSimulator:
    def __init__(self, root):
        self.root = root
        self.root.title("Restoring vs Non-Restoring Division Simulator")
        self.root.geometry("880x720")
        self.root.resizable(False, False)
        self.create_widgets()

    def create_widgets(self):
        frame = ttk.Frame(self.root, padding=12)
        frame.pack(fill='both', expand=True)

        ttk.Label(frame, text="Dividend (Q):").grid(row=0, column=0, sticky='w')
        self.dividend_entry = ttk.Entry(frame, width=15)
        self.dividend_entry.insert(0, "27")
        self.dividend_entry.grid(row=0, column=1)

        ttk.Label(frame, text="Divisor (M):").grid(row=1, column=0, sticky='w')
        self.divisor_entry = ttk.Entry(frame, width=15)
        self.divisor_entry.insert(0, "4")
        self.divisor_entry.grid(row=1, column=1)

        ttk.Label(frame, text="Bit width (optional):").grid(row=2, column=0, sticky='w')
        self.bitwidth_entry = ttk.Entry(frame, width=15)
        self.bitwidth_entry.grid(row=2, column=1)

        ttk.Label(frame, text="Algorithm:").grid(row=3, column=0, sticky='w')
        self.algorithm = ttk.Combobox(frame, values=["restoring", "nonrestoring"], state="readonly", width=17)
        self.algorithm.current(0)
        self.algorithm.grid(row=3, column=1)

        # Buttons
        btn_frame = ttk.Frame(frame)
        btn_frame.grid(row=4, column=0, columnspan=2, pady=10)
        ttk.Button(btn_frame, text="Initialize", command=self.initialize).grid(row=0, column=0, padx=5)
        ttk.Button(btn_frame, text="Step", command=self.step_once).grid(row=0, column=1, padx=5)
        ttk.Button(btn_frame, text="Run", command=self.run_all).grid(row=0, column=2, padx=5)
        ttk.Button(btn_frame, text="Reset", command=self.reset).grid(row=0, column=3, padx=5)

        # Animation speed controls
        self.slow_mode = tk.BooleanVar(value=False)
        speed_frame = ttk.Frame(frame)
        speed_frame.grid(row=5, column=0, columnspan=2, pady=(0, 10))

        ttk.Checkbutton(speed_frame, text="Enable Slow Mode", variable=self.slow_mode).grid(row=0, column=0, padx=5)
        ttk.Label(speed_frame, text="Animation Speed (sec per step):").grid(row=0, column=1)
        self.speed_slider = ttk.Scale(speed_frame, from_=0.1, to=1.5, orient='horizontal', length=180)
        self.speed_slider.set(0.7)
        self.speed_slider.grid(row=0, column=2, padx=5)

        # Registers display
        reg_frame = ttk.LabelFrame(frame, text="Registers", padding=10)
        reg_frame.grid(row=6, column=0, columnspan=2, pady=8, sticky='we')

        self.labelA = tk.Label(reg_frame, text="A: 0", font=("Courier", 14), bg="#f8fafc", fg="black", width=40)
        self.labelA.pack(anchor='w', pady=2)
        self.labelQ = tk.Label(reg_frame, text="Q: 0", font=("Courier", 14), bg="#f8fafc", fg="black", width=40)
        self.labelQ.pack(anchor='w', pady=2)
        self.labelM = tk.Label(reg_frame, text="M: 0", font=("Courier", 14), bg="#f8fafc", fg="black", width=40)
        self.labelM.pack(anchor='w', pady=2)

        self.step_label = ttk.Label(frame, text="Step: 0")
        self.step_label.grid(row=7, column=0, sticky='w', pady=4)

        # Log area
        self.log = tk.Text(frame, height=16, width=90, font=("Courier", 10))
        self.log.grid(row=8, column=0, columnspan=2, pady=8)
        self.log.insert('end', "Welcome! Enter values and click Initialize.\n")

        # Explanation area
        self.explain = tk.Label(frame, text="", justify='left', wraplength=820)
        self.explain.grid(row=9, column=0, columnspan=2, pady=4)

        # Internal variables
        self.A = self.Q = self.M = self.bw = self.step = self.n = 0
        self.algo = "restoring"
        self.running = False

    def log_msg(self, msg):
        self.log.insert('end', msg + "\n")
        self.log.see('end')

    def render_regs(self):
        self.labelA.config(text=f"A: {to_bin(self.A, self.bw)}")
        self.labelQ.config(text=f"Q: {to_bin(self.Q, self.bw)}")
        self.labelM.config(text=f"M: {to_bin(self.M, self.bw)}")
        self.step_label.config(text=f"Step: {self.step}/{self.n}")

    def flash_label(self, label, color, duration=300):
        old_bg = label.cget("bg")
        label.config(bg=color)
        label.after(duration, lambda: label.config(bg=old_bg))

    def animate_shift(self, oldA, oldQ):
        concat_old = to_bin(oldA, self.bw) + "|" + to_bin(oldQ, self.bw)
        concat_new = to_bin(self.A, self.bw) + "|" + to_bin(self.Q, self.bw)
        self.explain.config(text=f"Shifting left...\n{concat_old}  →  {concat_new}")
        self.flash_label(self.labelA, '#facc15', 400)
        self.flash_label(self.labelQ, '#facc15', 400)
        self.root.update()
        delay = self.speed_slider.get() if self.slow_mode.get() else 0.1
        time.sleep(delay)

    def initialize(self):
        try:
            Q = parse_input(self.dividend_entry.get())
            M = parse_input(self.divisor_entry.get())
            if M == 0:
                raise ValueError("Divisor cannot be 0.")
            bw_in = self.bitwidth_entry.get().strip()
            self.bw = int(bw_in) if bw_in else max(Q.bit_length(), M.bit_length()) + 1

            self.A = 0
            self.Q = Q
            self.M = M
            self.step = 0
            self.n = self.bw
            self.algo = self.algorithm.get()

            self.log.delete('1.0', 'end')
            self.log_msg(f"Initialized: Q={Q}, M={M}, bw={self.bw}, algo={self.algo}")
            self.render_regs()
            self.explain.config(text="Click Step or Run to start simulation.")

        except Exception as e:
            messagebox.showerror("Error", str(e))

    def step_once(self):
        if self.step >= self.n:
            self.explain.config(text="Done. Quotient in Q, remainder in A.")
            return

        oldA, oldQ = self.A, self.Q
        self.log_msg(f"--- Step {self.step + 1} ---")
        concat = ((self.A << self.bw) | self.Q) << 1
        self.A = mask(concat >> self.bw, self.bw)
        self.Q = mask(concat, self.bw)
        self.animate_shift(oldA, oldQ)

        if self.algo == 'restoring':
            self.A = mask(self.A - self.M, self.bw)
            self.flash_label(self.labelA, '#22c55e', 300)
            if signed(self.A, self.bw) < 0:
                self.A = mask(self.A + self.M, self.bw)
                self.Q = mask(self.Q & (~1), self.bw)
                self.flash_label(self.labelA, '#ef4444', 400)
                self.log_msg("A<0: Restore A, set Q0=0")
            else:
                self.Q = mask(self.Q | 1, self.bw)
                self.flash_label(self.labelQ, '#22c55e', 300)
                self.log_msg("A>=0: Set Q0=1")
        else:
            if signed(self.A, self.bw) >= 0:
                self.A = mask(self.A - self.M, self.bw)
                self.flash_label(self.labelA, '#22c55e', 300)
                self.log_msg("A>=0: A=A-M")
            else:
                self.A = mask(self.A + self.M, self.bw)
                self.flash_label(self.labelA, '#ef4444', 400)
                self.log_msg("A<0: A=A+M")

            if signed(self.A, self.bw) >= 0:
                self.Q = mask(self.Q | 1, self.bw)
            else:
                self.Q = mask(self.Q & (~1), self.bw)

        self.step += 1
        self.render_regs()
        self.root.update()

        if self.step == self.n and self.algo == 'nonrestoring' and signed(self.A, self.bw) < 0:
            self.A = mask(self.A + self.M, self.bw)
            self.flash_label(self.labelA, '#ef4444', 400)
            self.log_msg("Final correction: A<0 -> A=A+M")

        if self.step == self.n:
            self.explain.config(text=f"Done. Q={self.Q} (decimal), A={signed(self.A, self.bw)} (remainder)")
            self.log_msg("Completed all iterations.")

    def run_all(self):
        if self.running:
            return
        self.running = True
        while self.step < self.n:
            self.step_once()
            delay = self.speed_slider.get() if self.slow_mode.get() else 0.1
            time.sleep(delay)
        self.running = False

    def reset(self):
        self.A = self.Q = self.M = self.step = self.bw = 0
        self.log.delete('1.0', 'end')
        self.explain.config(text="Reset.")
        self.render_regs()


if __name__ == "__main__":
    root = tk.Tk()
    app = DivisionSimulator(root)
    root.mainloop()
