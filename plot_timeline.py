"""Vẽ sơ đồ thời gian (sequence diagram) cho 2 kịch bản xác định.
Chạy: python plot_timeline.py   ->  results/timeline_data_lost.png, results/timeline_ack_lost.png
"""
import os
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

from sw_sim import simulate

PARAMS = dict(t_trans=0.01, t_prop=0.05, timeout=0.2)
os.makedirs("results", exist_ok=True)


def draw(events, title, path, t_trans=0.01, t_prop=0.05):
    """Vẽ trục thời gian đi xuống: cột trái = bên gửi, cột phải = bên nhận."""
    fig, ax = plt.subplots(figsize=(7, 6))
    X_S, X_R = 0, 10
    t_end = max(t for t, _, _ in events)
    ax.plot([X_S, X_S], [0, t_end * 1.05], color="k", lw=1.5)
    ax.plot([X_R, X_R], [0, t_end * 1.05], color="k", lw=1.5)
    ax.text(X_S, -0.02 * t_end, "Bên gửi", ha="center", va="bottom", weight="bold")
    ax.text(X_R, -0.02 * t_end, "Bên nhận", ha="center", va="bottom", weight="bold")

    fx = lambda frac: X_S + (X_R - X_S) * frac   # nội suy vị trí ngang theo tỉ lệ đường đi
    last_send = None
    pending_ack_start = None
    for t, kind, seq in events:
        if kind == "send":
            last_send = (t, seq)
        elif kind == "data_lost":
            t0, s = last_send
            # mũi tên đi tới giữa đường rồi dừng, đánh dấu X
            ax.annotate("", xy=(fx(0.5), t), xytext=(X_S, t0),
                        arrowprops=dict(arrowstyle="-", color="tab:blue"))
            ax.plot(fx(0.5), t, "rx", ms=12, mew=2)
            ax.text(fx(0.25) - 0.3, (t0 + t) / 2, f"DATA({s})", color="tab:blue", ha="right")
            ax.text(fx(0.5) + 0.3, t, "mất", color="red", va="center")
        elif kind in ("recv_new", "recv_dup"):
            t0, s = last_send
            ax.annotate("", xy=(X_R, t), xytext=(X_S, t0),
                        arrowprops=dict(arrowstyle="->", color="tab:blue"))
            ax.text(fx(0.5), (t0 + t) / 2 - 0.004 * t_end, f"DATA({s})", color="tab:blue",
                    ha="center", va="bottom", rotation=0)
            if kind == "recv_dup":
                ax.text(X_R + 0.3, t, "TRÙNG, bỏ đi", color="tab:orange", va="center")
            else:
                ax.text(X_R + 0.3, t, "nhận mới", color="tab:green", va="center")
            pending_ack_start = (t, s)
        elif kind == "ack_lost":
            t0, s = pending_ack_start
            ax.annotate("", xy=(fx(0.5), t), xytext=(X_R, t0),
                        arrowprops=dict(arrowstyle="-", color="tab:green"))
            ax.plot(fx(0.5), t, "rx", ms=12, mew=2)
            ax.text(fx(0.75), (t0 + t) / 2 - 0.004 * t_end, f"ACK({s})", color="tab:green",
                    ha="center", va="bottom")
            ax.text(fx(0.5) - 0.3, t, "mất", color="red", va="center", ha="right")
        elif kind == "ack_ok":
            t0, s = pending_ack_start
            ax.annotate("", xy=(X_S, t), xytext=(X_R, t0),
                        arrowprops=dict(arrowstyle="->", color="tab:green"))
            ax.text(fx(0.5), (t0 + t) / 2, f"ACK({s})", color="tab:green", ha="center", va="bottom")
        elif kind == "timeout":
            ax.plot(X_S, t, "o", color="red")
            ax.text(X_S - 0.3, t, "timeout", color="red", ha="right", va="center")
    ax.invert_yaxis()
    ax.set_xlim(-2.5, 13)
    ax.set_ylabel("Thời gian (s)")
    ax.set_xticks([])
    ax.set_title(title)
    fig.tight_layout()
    fig.savefig(path, dpi=150)
    plt.close(fig)


# Kịch bản 1: DATA(0) bị mất ở lần gửi đầu -> timeout -> gửi lại -> ACK(0) -> DATA(1)
r1 = simulate(n_packets=2, forced={0: "data"}, verbose=True, **PARAMS)
print("---")
draw(r1["events"], "Kịch bản 1: gói dữ liệu bị mất", "results/timeline_data_lost.png")

# Kịch bản 2: ACK(0) bị mất -> timeout -> gửi lại -> bên nhận thấy gói TRÙNG -> ACK(0) -> DATA(1)
r2 = simulate(n_packets=2, forced={0: "ack"}, verbose=True, **PARAMS)
draw(r2["events"], "Kịch bản 2: ACK bị mất, bên nhận nhận gói trùng", "results/timeline_ack_lost.png")
print("Đã lưu results/timeline_data_lost.png và results/timeline_ack_lost.png")
