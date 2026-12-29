# StopandwaitARQ
# T1 – Mô phỏng Stop-and-Wait ARQ trên kênh có mất gói

Bài tập giữa kỳ môn Mạng máy tính (cá nhân). Chương trình mô phỏng giao thức Stop-and-Wait (rdt 3.0)
với kênh có thể làm mất **gói dữ liệu** và **ACK**, đo số lần truyền lại, thông lượng, hiệu suất và
so sánh với công thức lý thuyết.

- Sinh viên: `<BuiDuyVuong – 20223832>`
- Ngôn ngữ: Python 3.9+

## Cấu trúc thư mục

```
sw_sim.py          # lõi mô phỏng: simulate() và theory()
experiments.py     # các thí nghiệm, vẽ đồ thị, xuất results/summary.csv
plot_timeline.py   # vẽ sơ đồ thời gian cho 2 kịch bản xác định
test_sw.py         # kiểm thử (pytest)
requirements.txt
THEORY.md          # cơ sở lý thuyết và công thức
results/           # đồ thị và bảng số liệu sinh ra
```

## Cài đặt

```bash
python -m venv venv
source venv/bin/activate        # Windows: venv\Scripts\activate
pip install -r requirements.txt
```

## Cách chạy

| Mục đích | Lệnh |
|---|---|
| Chạy thử, in log từng bước | `python sw_sim.py` |
| Vẽ sơ đồ thời gian 2 kịch bản | `python plot_timeline.py` |
| Chạy toàn bộ thí nghiệm | `python experiments.py` |
| Chạy kiểm thử | `pytest -q` |

Dùng trong code:

```python
from sw_sim import simulate
r = simulate(n_packets=100, p_data=0.1, p_ack=0.1, seed=1)
print(r["throughput"], r["attempts_per_packet"], r["duplicates"])
```

## Tham số đầu vào của `simulate()`

| Tham số | Ý nghĩa | Điều kiện |
|---|---|---|
| `n_packets` | Số gói cần gửi thành công | số nguyên > 0 |
| `p_data` | Xác suất mất gói dữ liệu | 0 ≤ p < 1 |
| `p_ack` | Xác suất mất ACK | 0 ≤ p < 1 |
| `t_trans` | Thời gian đẩy một gói lên đường truyền (s) | > 0 |
| `t_prop` | Trễ lan truyền một chiều (s) | ≥ 0 |
| `timeout` | Thời gian chờ ACK trước khi gửi lại (s) | > `t_trans + 2*t_prop` |
| `seed` | Hạt giống ngẫu nhiên (chạy lại cho cùng kết quả) | tùy chọn |
| `verbose` | In log từng bước | tùy chọn |
| `forced` | Ép mất gói ở lần gửi thứ k: `{0: "data"}` hoặc `{0: "ack"}` (dùng cho kịch bản minh họa) | tùy chọn |

Tham số sai sẽ gây `ValueError` với thông báo rõ ràng. Giá trị trả về gồm: `data_sent`, `data_lost`,
`ack_lost`, `retransmissions`, `duplicates`, `total_time`, `throughput`, `efficiency`,
`attempts_per_packet`, `avg_time_per_packet`, `retransmission_rate` (%), `delivered`, `events`.

## Giả định đơn giản hóa

- Bỏ qua thời gian truyền ACK; chỉ có một gói trong kênh tại một thời điểm.
- Timeout cố định và luôn lớn hơn thời gian đi-về (không có timeout sớm).
- Mất gói dữ liệu và mất ACK đều làm bên gửi chờ đủ `timeout`, nên hai loại mất có cùng chi phí thời gian.
- Kênh không đổi thứ tự gói và không làm hỏng bit.

## Kết quả

Xem thư mục `results/`: `exp1_loss.png`, `exp_AB_data_vs_ack.png`, `exp2_timeout.png`, `exp3_rtt.png`,
`timeline_data_lost.png`, `timeline_ack_lost.png`, `summary.csv`.

