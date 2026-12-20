import csv
import datetime
import math
import time
import tkinter as tk
from tkinter import messagebox

# ISO 9241-9 Test Ayarları (Çoğu 1080p / ölçeklenmiş laptop ekranına sığar)
NUM_TARGETS = 11  # Tek sayı olmalı (karşıdan karşıya geçiş için)
# (Mesafe D_px, Hedef Çapı W_px) kombinasyonları
CONDITIONS = [
    (280, 76),  # Kolay (ID ~ 2.2 bit)
    (280, 52),  # Orta-Kolay
    (280, 34),  # Orta
    (440, 76),  # Uzak-Geniş
    (440, 52),  # Uzak-Orta
    (440, 34),  # Zor / Küçük hedef (ID ~ 3.8 bit)
]


class FittsISO9241Test:
    def __init__(self, root: tk.Tk):
        self.root = root
        self.root.title("ISO 9241-9 Fitts Yasası Testi — Pixel Pilot Benchmark")
        self.root.state("zoomed")
        self.root.configure(bg="#111827")

        self.info_var = tk.StringVar(value="Hazırlanıyor...")
        top_bar = tk.Frame(root, bg="#1F2937", height=48)
        top_bar.pack(fill=tk.X)
        tk.Label(
            top_bar,
            textvariable=self.info_var,
            fg="#F9FAFB",
            bg="#1F2937",
            font=("Segoe UI", 12, "bold"),
            pady=10,
        ).pack()

        self.canvas = tk.Canvas(root, bg="#111827", highlightthickness=0)
        self.canvas.pack(fill=tk.BOTH, expand=True)
        self.canvas.bind("<Button-1>", self.on_click)
        self.root.bind("<Escape>", lambda _e: self.root.destroy())

        self.block_idx = 0
        self.trial_idx = 0  # 0 = başlangıç tıklaması (süre başlatır), 1..NUM_TARGETS = ölçülen tıklar
        self.order = self._build_iso_order(NUM_TARGETS)
        self.targets: list[tuple[float, float]] = []

        self.prev_time: float | None = None
        self.prev_click: tuple[float, float] | None = None
        self.prev_target: tuple[float, float] | None = None

        self.all_trials: list[dict] = []
        self.block_trials: list[dict] = []
        self.block_summaries: list[dict] = []

        self.root.after(200, self.start_block)

    @staticmethod
    def _build_iso_order(n: int) -> list[int]:
        step = (n + 1) // 2
        return [(k * step) % n for k in range(n + 1)]

    def start_block(self):
        if self.block_idx >= len(CONDITIONS):
            self.finish_test()
            return

        self.canvas.update_idletasks()
        cw = self.canvas.winfo_width()
        ch = self.canvas.winfo_height()
        cx, cy = cw / 2.0, ch / 2.0

        d_nom, w_nom = CONDITIONS[self.block_idx]
        # Ekran küçükse çemberin taşmasını engelle
        max_d = max(160.0, min(cw, ch) - w_nom - 60.0)
        self.current_d = min(float(d_nom), max_d)
        self.current_w = float(w_nom)
        self.trial_idx = 0
        self.block_trials = []
        self.prev_time = None
        self.prev_click = None
        self.prev_target = None

        radius = self.current_d / 2.0
        self.targets = []
        for i in range(NUM_TARGETS):
            angle = -math.pi / 2.0 + (2.0 * math.pi * i / NUM_TARGETS)
            tx = cx + radius * math.cos(angle)
            ty = cy + radius * math.sin(angle)
            self.targets.append((tx, ty))

        self.draw_scene()

    def draw_scene(self):
        self.canvas.delete("all")
        active_target_id = self.order[self.trial_idx]
        r = self.current_w / 2.0

        if self.trial_idx == 0:
            status = (
                f"Blok {self.block_idx + 1}/{len(CONDITIONS)}  |  D={int(self.current_d)}px, W={int(self.current_w)}px  |  "
                f"Başlamak için YEŞİL hedefe tıklayın (ESC: Çıkış)"
            )
        else:
            status = (
                f"Blok {self.block_idx + 1}/{len(CONDITIONS)}  |  Deneme {self.trial_idx}/{NUM_TARGETS}  |  "
                f"D={int(self.current_d)}px, W={int(self.current_w)}px"
            )
        self.info_var.set(status)

        for i, (tx, ty) in enumerate(self.targets):
            if i == active_target_id:
                fill = "#10B981" if self.trial_idx == 0 else "#EF4444"
                outline = "#FFFFFF"
                width = 3
            else:
                fill = "#374151"
                outline = "#6B7280"
                width = 1.5

            self.canvas.create_oval(
                tx - r, ty - r, tx + r, ty + r,
                fill=fill, outline=outline, width=width
            )

        if self.trial_idx == 0:
            tx, ty = self.targets[active_target_id]
            self.canvas.create_text(tx, ty, text="BAŞLA", fill="#FFFFFF", font=("Segoe UI", 9, "bold"))

    def on_click(self, event):
        if self.block_idx >= len(CONDITIONS):
            return

        now = time.perf_counter()
        active_id = self.order[self.trial_idx]
        tx, ty = self.targets[active_id]
        cx, cy = float(event.x), float(event.y)
        dist_to_center = math.hypot(cx - tx, cy - ty)

        # İlk tık sadece sayacı başlatır; yanlışlıkla dışarı tıklanırsa başlatma
        if self.trial_idx == 0:
            if dist_to_center <= (self.current_w / 2.0):
                self.prev_time = now
                self.prev_click = (cx, cy)
                self.prev_target = (tx, ty)
                self.trial_idx = 1
                self.draw_scene()
            return

        # ISO 9241-9 eksen projeksiyonu (dx ve etkin mesafe De)
        ptx, pty = self.prev_target
        pcx, pcy = self.prev_click
        axis_len = max(math.hypot(tx - ptx, ty - pty), 1e-6)
        ux, uy = (tx - ptx) / axis_len, (ty - pty) / axis_len

        dx = (cx - tx) * ux + (cy - ty) * uy          # Hedef merkezine göre eksen sapması (+aşma / -kısa kalma)
        de = (cx - pcx) * ux + (cy - pcy) * uy        # Gerçekleşen etkin mesafe
        mt = now - self.prev_time
        is_error = 1 if dist_to_center > (self.current_w / 2.0) else 0

        trial_record = {
            "block": self.block_idx + 1,
            "trial": self.trial_idx,
            "D_px": round(self.current_d, 1),
            "W_px": round(self.current_w, 1),
            "MT_s": round(mt, 4),
            "dx_px": round(dx, 2),
            "De_px": round(de, 2),
            "error": is_error,
        }
        self.block_trials.append(trial_record)
        self.all_trials.append(trial_record)

        self.prev_time = now
        self.prev_click = (cx, cy)
        self.prev_target = (tx, ty)
        self.trial_idx += 1

        if self.trial_idx > NUM_TARGETS:
            self._summarize_block()
            self.block_idx += 1
            self.start_block()
        else:
            self.draw_scene()

    def _summarize_block(self):
        n = len(self.block_trials)
        mts = [t["MT_s"] for t in self.block_trials]
        dxs = [t["dx_px"] for t in self.block_trials]
        des = [t["De_px"] for t in self.block_trials]
        errs = [t["error"] for t in self.block_trials]

        mean_mt = sum(mts) / n
        mean_de = sum(des) / n
        mean_dx = sum(dxs) / n
        sd_x = math.sqrt(sum((x - mean_dx) ** 2 for x in dxs) / max(n - 1, 1))
        we = max(4.133 * sd_x, 1.0)
        ide = math.log2((max(mean_de, 1.0) / we) + 1.0)
        tp = ide / max(mean_mt, 1e-6)
        err_rate = 100.0 * sum(errs) / n

        self.block_summaries.append({
            "block": self.block_idx + 1,
            "D_px": round(self.current_d, 1),
            "W_px": round(self.current_w, 1),
            "MT_s": round(mean_mt, 3),
            "SDx_px": round(sd_x, 2),
            "We_px": round(we, 2),
            "IDe_bits": round(ide, 3),
            "TP_bps": round(tp, 3),
            "Error_%": round(err_rate, 1),
        })

    def finish_test(self):
        stamp = datetime.datetime.now().strftime("%Y%m%d_%H%M%S")
        trials_file = f"fitts_trials_{stamp}.csv"
        summary_file = f"fitts_summary_{stamp}.csv"

        with open(trials_file, "w", newline="", encoding="utf-8") as f:
            writer = csv.DictWriter(f, fieldnames=self.all_trials[0].keys())
            writer.writeheader()
            writer.writerows(self.all_trials)

        with open(summary_file, "w", newline="", encoding="utf-8") as f:
            writer = csv.DictWriter(f, fieldnames=self.block_summaries[0].keys())
            writer.writeheader()
            writer.writerows(self.block_summaries)

        mean_tp = sum(b["TP_bps"] for b in self.block_summaries) / len(self.block_summaries)
        mean_mt = sum(b["MT_s"] for b in self.block_summaries) / len(self.block_summaries)
        mean_err = sum(b["Error_%"] for b in self.block_summaries) / len(self.block_summaries)

        print("\n=== ISO 9241-9 Fitts Yasası Sonuçları ===")
        for b in self.block_summaries:
            print(
                f"Blok {b['block']} (D={b['D_px']}, W={b['W_px']}): "
                f"MT={b['MT_s']}s | IDe={b['IDe_bits']} bit | TP={b['TP_bps']} bit/s | Hata={b['Error_%']}%"
            )
        print(f"\nGENEL ORTALAMA -> Throughput (TP): {mean_tp:.3f} bit/s | MT: {mean_mt:.3f} s | Hata: {mean_err:.1f}%")
        print(f"Kaydedilen dosyalar: {trials_file}, {summary_file}")

        messagebox.showinfo(
            "Test Tamamlandı",
            f"Ortalama Throughput (TP): {mean_tp:.3f} bit/s\n"
            f"Ortalama Süre (MT): {mean_mt:.3f} s\n"
            f"Ortalama Hata Oranı: {mean_err:.1f}%\n\n"
            f"CSV dosyaları kaydedildi:\n- {summary_file}\n- {trials_file}",
        )
        self.root.destroy()


if __name__ == "__main__":
    root = tk.Tk()
    FittsISO9241Test(root)
    root.mainloop()
