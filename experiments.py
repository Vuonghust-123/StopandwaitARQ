"""

Thí nghiệm:
  1. Mất cả gói và ACK với cùng xác suất p (0 -> 0,5)
  A. Chỉ mất gói dữ liệu (p_ack = 0)
  B. Chỉ mất ACK         (p_data = 0)
  2. Ảnh hưởng của timeout
  3. Ảnh hưởng của trễ lan truyền (RTT) lên hiệu suất
  (đã có code vẽ đồ thị ở file riêng (make_report_figures.py), tuy vậy đoạn mã nguồn này được giữ nguyên hiện trạng (chỉ đổi thông số), giữ mã nguồn chạy ổn định chứ ko sửa thêm
"""
import csv
import os
import statistics
import matplotlib
matplotlib.use("Agg")  # vẽ ra file, không cần cửa sổ
import matplotlib.pyplot as plt

from sw_sim import simulate, theory

RUNS = 200        # số lần chạy lặp cho mỗi điểm
N = 100           # số gói mỗi lần chạy
os.makedirs("results", exist_ok=True)


def average(key, **params):
    """Chạy RUNS lần với seed khác nhau, trả về trung bình của một chỉ số."""
    vals = [simulate(n_packets=N, seed=s, **params)[key] for s in range(RUNS)]
    return statistics.mean(vals)


ps = [i / 20 for i in range(0, 11)]   # 0, 0.05, ..., 0.5

# --- Thí nghiệm 1: cùng xác suất mất cho gói và ACK ---
sim_thr = [average("throughput", p_data=p, p_ack=p) for p in ps]
th_thr = [theory(p, p)["throughput"] for p in ps]
sim_att = [average("attempts_per_packet", p_data=p, p_ack=p) for p in ps]
th_att = [theory(p, p)["attempts_per_packet"] for p in ps]
sim_time = [average("avg_time_per_packet", p_data=p, p_ack=p) for p in ps]
th_time = [theory(p, p)["time_per_packet"] for p in ps]
sim_rr = [average("retransmission_rate", p_data=p, p_ack=p) for p in ps]
th_rr = [theory(p, p)["retransmission_rate"] for p in ps]

fig, ax = plt.subplots(2, 2, figsize=(10, 7))
panels = [
    (ax[0][0], sim_thr, th_thr, "Thông lượng (gói/s)", "Thông lượng"),
    (ax[0][1], sim_att, th_att, "Số lần gửi mỗi gói", "Số lần gửi trung bình"),
    (ax[1][0], sim_time, th_time, "Thời gian TB mỗi gói (s)", "Thời gian hoàn thành một gói"),
    (ax[1][1], sim_rr, th_rr, "Tỉ lệ gửi lại (%)", "Tỉ lệ gửi lại"),
]
for a, s, t, yl, ti in panels:
    a.plot(ps, s, "o-", label="Mô phỏng")
    a.plot(ps, t, "--", label="Lý thuyết")
    a.set(xlabel="Xác suất mất (gói và ACK)", ylabel=yl, title=ti)
    a.legend()
fig.tight_layout()
fig.savefig("results/exp1_loss.png", dpi=150)
plt.close(fig)

# --- Thí nghiệm A và B: tách mất gói dữ liệu và mất ACK ---
A = {k: [average(k, p_data=p, p_ack=0) for p in ps]
     for k in ("throughput", "attempts_per_packet", "duplicates")}
B = {k: [average(k, p_data=0, p_ack=p) for p in ps]
     for k in ("throughput", "attempts_per_packet", "duplicates")}
# "duplicates" là tổng số gói trùng trong một lần chạy N gói -> chia N cho trung bình mỗi gói
A["duplicates"] = [d / N for d in A["duplicates"]]
B["duplicates"] = [d / N for d in B["duplicates"]]
thA = [theory(p, 0) for p in ps]
thB = [theory(0, p) for p in ps]

fig, ax = plt.subplots(1, 3, figsize=(14, 4))
ax[0].plot(ps, A["throughput"], "o-", label="A: chỉ mất gói dữ liệu")
ax[0].plot(ps, B["throughput"], "s-", label="B: chỉ mất ACK")
ax[0].plot(ps, [t["throughput"] for t in thA], "k--", lw=1, label="Lý thuyết A")
ax[0].plot(ps, [t["throughput"] for t in thB], "g:", lw=2, label="Lý thuyết B")
ax[0].set(xlabel="Xác suất mất", ylabel="Thông lượng (gói/s)", title="Thông lượng")
ax[0].legend(fontsize=8)

ax[1].plot(ps, A["attempts_per_packet"], "o-", label="A: chỉ mất gói dữ liệu")
ax[1].plot(ps, B["attempts_per_packet"], "s-", label="B: chỉ mất ACK")
ax[1].set(xlabel="Xác suất mất", ylabel="Số lần gửi mỗi gói", title="Số lần gửi")
ax[1].legend(fontsize=8)

ax[2].plot(ps, A["duplicates"], "o-", label="A: chỉ mất gói dữ liệu")
ax[2].plot(ps, B["duplicates"], "s-", label="B: chỉ mất ACK")
ax[2].plot(ps, [t["duplicates_per_packet"] for t in thB], "g:", lw=2, label="Lý thuyết B")
ax[2].set(xlabel="Xác suất mất", ylabel="Gói trùng ở bên nhận (mỗi gói)", title="Gói trùng lặp")
ax[2].legend(fontsize=8)
fig.tight_layout()
fig.savefig("results/exp_AB_data_vs_ack.png", dpi=150)
plt.close(fig)

# --- Thí nghiệm 2: ảnh hưởng của timeout (p cố định = 0.2) ---
timeouts = [0.12, 0.15, 0.2, 0.3, 0.4, 0.6, 0.8]
sim_t = [average("throughput", p_data=0.2, p_ack=0.2, timeout=t) for t in timeouts]
th_t = [theory(0.2, 0.2, timeout=t)["throughput"] for t in timeouts]
fig, ax = plt.subplots(figsize=(5, 4))
ax.plot(timeouts, sim_t, "o-", label="Mô phỏng")
ax.plot(timeouts, th_t, "--", label="Lý thuyết")
ax.set(xlabel="Timeout (s)", ylabel="Thông lượng (gói/s)", title="Ảnh hưởng của timeout (p=0.2)")
ax.legend()
fig.tight_layout()
fig.savefig("results/exp2_timeout.png", dpi=150)
plt.close(fig)

# --- Thí nghiệm 3: hiệu suất theo trễ lan truyền (p = 0.1) ---
props = [0.001, 0.005, 0.01, 0.05, 0.1, 0.2]
effs = [average("efficiency", p_data=0.1, p_ack=0.1, t_prop=tp, timeout=4 * tp + 0.05)
        for tp in props]
fig, ax = plt.subplots(figsize=(5, 4))
ax.plot(props, effs, "o-")
ax.set_xscale("log")
ax.set(xlabel="Trễ lan truyền một chiều (s)", ylabel="Hiệu suất", title="Hiệu suất giảm khi RTT tăng")
fig.tight_layout()
fig.savefig("results/exp3_rtt.png", dpi=150)
plt.close(fig)

# --- Bảng số liệu ---
with open("results/summary.csv", "w", newline="", encoding="utf-8") as f:
    w = csv.writer(f)
    w.writerow(["p", "attempts_sim", "attempts_theory", "time_per_packet_sim", "time_per_packet_theory",
                "retrans_rate_sim_%", "retrans_rate_theory_%", "dup_A_sim", "dup_B_sim", "dup_B_theory"])
    for i, p in enumerate(ps):
        w.writerow([p, round(sim_att[i], 4), round(th_att[i], 4),
                    round(sim_time[i], 4), round(th_time[i], 4),
                    round(sim_rr[i], 2), round(th_rr[i], 2),
                    round(A["duplicates"][i], 4), round(B["duplicates"][i], 4),
                    round(thB[i]["duplicates_per_packet"], 4)])

print(f"{'p':>5} {'số lần gửi mô phỏng':>20} {'lý thuyết':>10} {'tỉ lệ gửi lại %':>16} {'trùng (A)':>10} {'trùng (B)':>10}")
for i, p in enumerate(ps):
    print(f"{p:5.2f} {sim_att[i]:20.3f} {th_att[i]:10.3f} {sim_rr[i]:16.2f} {A['duplicates'][i]:10.3f} {B['duplicates'][i]:10.3f}")
print("Đã lưu đồ thị và results/summary.csv")
